FROM python:3.9-slim-buster

# Required packages
RUN pip install rpyc
WORKDIR /app
COPY client.py .
COPY test_caching.py .
COPY test_execution_latency.py .
RUN pip install redis
CMD ["python", "client.py"]
