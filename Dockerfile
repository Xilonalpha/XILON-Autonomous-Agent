FROM python:3.11-slim
WORKDIR /app
COPY requirements-core.txt .
RUN pip install --no-cache-dir -r requirements-core.txt && useradd --uid 10001 --create-home xilon && mkdir /data && chown xilon:xilon /data
COPY xilon ./xilon
USER xilon
ENV XILON_DB=/data/xilon.sqlite PYTHONUNBUFFERED=1
CMD ["python", "-m", "xilon.worker"]
