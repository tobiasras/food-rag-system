FROM python:3.13-slim

WORKDIR /app

RUN pip install --no-cache-dir pyarrow qdrant-client

COPY load.py .

CMD ["python", "load.py"]
