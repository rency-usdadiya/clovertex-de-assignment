FROM python:3.10-slim
WORKDIR /app
# Install system dependencies (safe for pandas/pyarrow)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*
# Copy project files
COPY . /app
# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt
# Ensure datalake structure exists
RUN mkdir -p datalake/raw datalake/refined datalake/consumption
# Run pipeline
CMD ["python", "run_pipeline.py"]