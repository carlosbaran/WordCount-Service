FROM python:3.9-slim-buster

WORKDIR /app

# Install runtime dependencies
RUN pip install --no-cache-dir rpyc

COPY load_balancer.py .
EXPOSE 8000

CMD ["python", "load_balancer.py"]