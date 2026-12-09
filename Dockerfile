FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/src
WORKDIR /app
COPY locks/runtime-linux-x86_64-py311.txt ./runtime-lock.txt
RUN pip install --no-cache-dir --require-hashes --only-binary=:all: -r runtime-lock.txt && pip check \
    && groupadd --gid 10001 app && useradd --uid 10001 --gid 10001 --no-create-home app \
    && mkdir -p /app/data && chown 10001:10001 /app/data
COPY --chown=10001:10001 src/ /app/src/
USER 10001:10001
CMD ["python","-m","uvicorn","transitflow.serving:app","--host","0.0.0.0","--port","8000","--no-access-log"]
