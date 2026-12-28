FROM python:3.12-slim
WORKDIR /opt/portal
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/data \
    PORT=5000
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10001 portal \
    && useradd --uid 10001 --gid portal --create-home portal \
    && mkdir -p /data && chown portal:portal /data
COPY app.py healthcheck.py ./
COPY templates/index.html ./templates/
COPY tests/test_app.py ./tests/
USER portal
EXPOSE 5000
CMD ["python", "app.py"]
