FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/src
WORKDIR /app
COPY requirements-ingestion.txt requirements-serving.txt requirements-redis.txt ./
RUN pip install --no-cache-dir -r requirements-ingestion.txt -r requirements-serving.txt -r requirements-redis.txt \
    && groupadd --gid 10001 app && useradd --uid 10001 --gid 10001 --no-create-home app \
    && mkdir -p /app/data && chown 10001:10001 /app/data
COPY --chown=10001:10001 src/ /app/src/
USER 10001:10001
CMD ["python","-m","uvicorn","transitflow.serving:app","--host","0.0.0.0","--port","8000","--no-access-log"]
