FROM python:3.9-slim-buster

# Required packages
RUN pip install rpyc
WORKDIR /app
COPY client.py .
COPY test_stress.py .
COPY test_execution_latency.py .
COPY test_comparison.py .
RUN pip install redis
CMD ["python", "client.py"]