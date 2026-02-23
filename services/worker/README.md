# Worker Service

Job processing worker for the Job Processing API.

## Overview

This is a separate service that:
- Polls the Redis job queue for pending jobs
- Fetches job data from PostgreSQL
- Processes jobs asynchronously
- Updates job status and results
- Invalidates cache after processing

## Running the Worker

```bash
cd services/worker

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or .\venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Copy and configure env
cp .env.example .env

# Run the worker
python -m app.main
```

## Docker

```bash
docker build -t job-worker .
docker run --env-file .env job-worker
```

## Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection | `postgresql://postgres:password@localhost:5432/jobsystem` |
| `REDIS_URL` | Redis connection | `redis://localhost:6379/0` |
| `WORKER_ID` | Unique worker identifier | `worker-1` |
| `JOB_QUEUE_NAME` | Redis queue name | `job_queue` |
| `QUEUE_POLL_TIMEOUT` | Seconds to wait for job | `5` |
| `MAX_RETRIES` | Max retry attempts | `3` |

## Architecture

```
Worker Service
├── Poll Redis Queue (BRPOP)
├── Fetch Job from PostgreSQL
├── Process Job (JobProcessor)
├── Update Job Status in PostgreSQL
└── Invalidate Cache in Redis
```

## Scaling

Run multiple workers with different WORKER_IDs:

```bash
WORKER_ID=worker-1 python -m app.main &
WORKER_ID=worker-2 python -m app.main &
WORKER_ID=worker-3 python -m app.main &
```
