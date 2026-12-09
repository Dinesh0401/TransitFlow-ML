"""Local Spark microbatch pipeline with explicit Bronze and Silver checkpoints."""
import argparse
from pathlib import Path

def session(storage="parquet", *, kafka=False):
    from pyspark.sql import SparkSession
    builder=(SparkSession.builder.appName("TransitFlow").config("spark.sql.session.timeZone","UTC")
             .config("spark.sql.shuffle.partitions","2"))
    if storage=="delta":
        from delta import configure_spark_with_delta_pip
        builder=builder.config("spark.sql.extensions","io.delta.sql.DeltaSparkSessionExtension").config(
            "spark.sql.catalog.spark_catalog","org.apache.spark.sql.delta.catalog.DeltaCatalog")
        extra=["org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.6"] if kafka else []
        return configure_spark_with_delta_pip(builder,extra_packages=extra).getOrCreate()
    if storage!="parquet":
        raise ValueError("unsupported storage")
    if kafka:
        builder=builder.config("spark.jars.packages","org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.6")
    return builder.getOrCreate()

def ensure_storage(root,storage):
    """Prevent reuse of checkpoints across different storage formats."""
    if storage not in {"parquet","delta"}:
        raise ValueError("unsupported storage")
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    marker=root/"storage-format.txt"
    try:
        with marker.open("x",encoding="utf-8") as f:
            f.write(storage)
    except FileExistsError:
        if marker.read_text()!=storage:
            raise ValueError("storage format mismatch: use separate root")

def bronze(spark, root, *, brokers=None, topic=None, input_dir=None, storage="parquet"):
    from pyspark.sql import functions as F
    ensure_storage(root,storage)
    if (brokers is None) == (input_dir is None):
        raise ValueError("select exactly one Kafka or file source")
    if brokers:
        if not topic:
            raise ValueError("Kafka topic required")
        stream = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", brokers)
                  .option("subscribe", topic).option("startingOffsets", "earliest")
                  .option("failOnDataLoss", "true").load()
                  .select(F.col("value").cast("string").alias("raw"), "topic", "partition", "offset"))
    else:
        stream = (spark.readStream.format("text").load(str(input_dir))
                  .select(F.col("value").alias("raw"), F.lit(None).cast("string").alias("topic"),
                          F.lit(None).cast("int").alias("partition"), F.lit(None).cast("long").alias("offset")))
    root = Path(root)
    query = (stream.writeStream.format(storage).outputMode("append")
             .option("checkpointLocation", str(root / "checkpoints/bronze"))
             .trigger(availableNow=True).start(str(root / "bronze")))
    query.awaitTermination()

def silver(spark, root, watermark="10 minutes", *, storage="parquet"):
    from pyspark.sql import functions as F, types as T
    ensure_storage(root,storage)
    root = Path(root)
    schema = T.StructType([T.StructField("raw", T.StringType()), T.StructField("topic", T.StringType()),
                           T.StructField("partition", T.IntegerType()), T.StructField("offset", T.LongType())])
    event_schema = "schema_version INT, source STRING, vehicle_id STRING, route_id STRING, trip_id STRING, observed_at STRING, available_at STRING, latitude DOUBLE, longitude DOUBLE, event_id STRING, mode STRING"
    raw = (spark.readStream.format("delta").load(str(root/"bronze")) if storage=="delta"
           else spark.readStream.schema(schema).parquet(str(root/"bronze")))
    parsed = (raw.select("raw", "topic", "partition", "offset", F.from_json("raw", event_schema).alias("e"))
              .select("raw", "topic", "partition", "offset", "e.*")
              .withColumn("event_time", F.to_timestamp("observed_at"))
              .withColumn("availability_time", F.to_timestamp("available_at")))
    valid = ((F.col("schema_version") == 1) & F.col("source").rlike(r"\S") &
             F.col("vehicle_id").rlike(r"\S") & F.col("route_id").rlike(r"\S") &
             F.col("event_id").rlike("^[0-9a-f]{64}$") & F.col("latitude").between(-90,90) &
             F.col("longitude").between(-180,180) & F.col("event_time").isNotNull() &
             F.col("availability_time").isNotNull() &
             F.col("observed_at").rlike(r"(Z|[+-]\d{2}:\d{2})$") &
             F.col("available_at").rlike(r"(Z|[+-]\d{2}:\d{2})$") &
             (F.col("availability_time") >= F.col("event_time")) & F.col("mode").isin("REPLAY","SYNTHETIC","LIVE"))
    valid = F.coalesce(valid, F.lit(False))
    # Bronze retains all raw messages; quarantine invalid messages independently.
    bad = (parsed.where(~valid).select("raw","topic","partition","offset")
           .withColumn("reason", F.lit("invalid_event_contract")))
    q = (bad.writeStream.format(storage).outputMode("append")
         .option("checkpointLocation", str(root / "checkpoints/quarantine"))
         .trigger(availableNow=True).start(str(root / "quarantine")))
    q.awaitTermination()
    clean = (parsed.where(valid).drop("raw").withWatermark("event_time", watermark)
             .dropDuplicatesWithinWatermark(["event_id"]))
    q = (clean.writeStream.format(storage).outputMode("append")
         .option("checkpointLocation", str(root / "checkpoints/silver"))
         .trigger(availableNow=True).start(str(root / "silver")))
    q.awaitTermination()

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True)
    p.add_argument("--input-dir")
    p.add_argument("--brokers")
    p.add_argument("--topic",default="transitflow.observations")
    p.add_argument("--storage",choices=("parquet","delta"),default="parquet")
    args = p.parse_args(argv)
    spark = session(args.storage,kafka=bool(args.brokers))
    try:
        bronze(spark,args.root,brokers=args.brokers,topic=args.topic,input_dir=args.input_dir,storage=args.storage)
        silver(spark,args.root,storage=args.storage)
    finally:
        spark.stop()

if __name__ == "__main__":
    main()
