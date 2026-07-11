# Job Processing Platform

A distributed, scalable job processing platform built with FastAPI, PostgreSQL, Redis, and Docker.

## Architecture Overview

```mermaid
flowchart TB
    Nginx["NGINX (Load Balancer)\nPort: 80"]

    subgraph Application["API Servers"]
        API1["API Server 1\nPort: 8000"]
        API2["API Server 2\nPort: 8001"]
    end

    subgraph Infrastructure["Data & Queues"]
        DB[("PostgreSQL\nPort: 5432")]
        Redis[("Redis Cache\nPort: 6379")]
        Queue[["Job Queue\nRedis LIST"]]
    end

    subgraph Processing["Background Workers"]
        Worker1["Worker 1"]
        Worker2["Worker 2"]
    end

    Nginx --> API1
    Nginx --> API2

    API1 --> DB
    API1 --> Redis
    API1 --> Queue

    API2 --> DB
    API2 --> Redis
    API2 --> Queue

    Queue --> Worker1
    Queue --> Worker2

    Worker1 -.-> DB
    Worker1 -.-> Redis
    Worker2 -.-> DB
    Worker2 -.-> Redis
    
    style Nginx fill:#f9f,stroke:#333,stroke-width:2px
    style API1 fill:#bbf,stroke:#333,stroke-width:2px
    style API2 fill:#bbf,stroke:#333,stroke-width:2px
    style DB fill:#bfb,stroke:#333,stroke-width:2px
    style Redis fill:#fbb,stroke:#333,stroke-width:2px
    style Queue fill:#ff9,stroke:#333,stroke-width:2px
    style Worker1 fill:#ddd,stroke:#333,stroke-width:2px
    style Worker2 fill:#ddd,stroke:#333,stroke-width:2px
```

## Features

### Phase 1: Core Platform
- **FastAPI** REST API with OpenAPI documentation
- **SQLAlchemy 2.0** ORM with async-ready patterns
- **JWT Authentication** with role-based access
- **PostgreSQL** database with migrations
- **Pydantic v2** for request/response validation

### Phase 2: System Features
- **Redis Integration** with connection pooling and graceful degradation
- **Rate Limiting** using Token Bucket algorithm (per-user and per-IP)
- **Caching Layer** with read-through/write-through patterns
- **Cache Invalidation** with TTL-based expiration

### Phase 3: Distributed Architecture
- **Async Job Queue** using Redis LIST (LPUSH/BRPOP)
- **Worker Service** for background job processing
- **Docker Compose** orchestration with health checks
- **Nginx Gateway** with load balancing (least_conn)

## Project Structure

```
System/
├── docs/                       # Project documentation
│   └── COMPREHENSIVE_PROJECT_GUIDE.md
├── docker-compose.yml          # Multi-service orchestration
├── gateway/
│   └── nginx.conf              # Nginx reverse proxy config
├── services/
│   ├── api/                    # API Service
│   │   ├── app/
│   │   │   ├── core/           # Configuration, Redis, Security
│   │   │   ├── middleware/     # Rate limiting, CORS
│   │   │   ├── models/         # SQLAlchemy models
│   │   │   ├── repositories/   # Data access layer
│   │   │   ├── routes/         # API endpoints
│   │   │   ├── schemas/        # Pydantic schemas
│   │   │   ├── services/       # Business logic
│   │   │   ├── queue/          # Job queue
│   │   │   ├── dependencies.py # FastAPI DI
│   │   │   └── main.py         # Application entry
│   │   ├── Dockerfile
│   │   ├── requirements.txt
│   │   └── .env.example
│   └── worker/                 # Worker Service
│       ├── app/
│       │   ├── core/           # Configuration, Database, Redis
│       │   ├── jobs/           # Job processors
│       │   └── worker.py       # Main worker loop
│       ├── Dockerfile
│       ├── requirements.txt
│       └── .env.example
└── README.md
```

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (for local development)

### Running with Docker Compose

```bash
# Clone and navigate to project
cd System

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Scale workers
docker-compose up -d --scale worker-1=3

# Stop all services
docker-compose down
```

### Local Development

```bash
# API Service
cd services/api
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload

# Worker Service (separate terminal)
cd services/worker
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env
python -m app.main
```

## Configuration

### Environment Variables

#### API Service
| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://...` |
| `SECRET_KEY` | JWT signing key | - |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `REDIS_MAX_CONNECTIONS` | Connection pool size | `10` |
| `RATE_LIMIT_REQUESTS` | Requests per window | `100` |
| `RATE_LIMIT_WINDOW_SECONDS` | Rate limit window | `60` |
| `CACHE_DEFAULT_TTL` | Default cache TTL | `300` |
| `JOB_QUEUE_NAME` | Redis queue key | `job_queue` |

#### Worker Service
| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://...` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `JOB_QUEUE_NAME` | Redis queue key | `job_queue` |
| `WORKER_ID` | Unique worker identifier | `worker-1` |
| `POLL_INTERVAL` | Queue poll interval (seconds) | `1.0` |
| `MAX_RETRIES` | Max job retries | `3` |

## API Endpoints

### Health Check
```http
GET /health
```

### Jobs
```http
POST   /api/v1/jobs          # Create a new job
GET    /api/v1/jobs          # List all jobs (with pagination)
GET    /api/v1/jobs/{id}     # Get job by ID
DELETE /api/v1/jobs/{id}     # Cancel a job
```

### Authentication
```http
POST /api/v1/auth/login      # Login and get JWT
POST /api/v1/auth/register   # Register new user
GET  /api/v1/auth/me         # Get current user
```

## System Mechanisms

### Rate Limiting

The API implements Token Bucket rate limiting:
- **Authenticated users**: Rate limited by user ID
- **Anonymous requests**: Rate limited by IP address
- **Default**: 100 requests per 60 seconds

Response headers:
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1704067200
```

### Caching Strategy

- **Read-Through Cache**: Check Redis cache for job data. If cache miss, fetch from PostgreSQL, store in cache with TTL, return data.
- **Write-Through Cache**: Write to PostgreSQL, update Redis cache, return confirmation.
- **Cache Invalidation**: Individual jobs are invalidated on update/delete. List caches use TTL-based expiration (60 seconds).

### Job Queue

1. **Job Creation**: API receives request, creates DB record, enqueues to Redis.
2. **Queue Storage**: Redis LIST with LPUSH (producer) / BRPOP (consumer).
3. **Worker Processing**: Dequeue, fetch job from DB, process, update status.
4. **Cache Invalidation**: Worker invalidates cache after processing.

**Job States**:
- `PENDING` - Job created, waiting in queue
- `PROCESSING` - Worker actively processing
- `COMPLETED` - Successfully completed
- `FAILED` - Processing failed

## Docker Services

| Service | Port | Description |
|---------|------|-------------|
| `nginx` | 80 | Load balancer / reverse proxy |
| `api-1` | 8000 | API server replica 1 |
| `api-2` | 8001 | API server replica 2 |
| `worker-1` | - | Background worker replica 1 |
| `worker-2` | - | Background worker replica 2 |
| `postgres` | 5432 | PostgreSQL database |
| `redis` | 6379 | Redis cache/queue |

## Operations

### Scaling

**Horizontal Scaling**
```bash
# Scale API servers
docker-compose up -d --scale api-1=3

# Scale workers
docker-compose up -d --scale worker-1=5
```

**Nginx Load Balancing**
- Algorithm: `least_conn` (routes to server with fewest connections)
- Health checks: Automatic failover on server failure

### Monitoring

All services include health checks:
- **API**: `GET /health`
- **PostgreSQL**: `pg_isready`
- **Redis**: `redis-cli ping`

```bash
# View logs for all services
docker-compose logs -f

# View logs for specific service
docker-compose logs -f api-1
```

### Troubleshooting

**Redis Connection Failed**
```bash
docker-compose ps redis
docker-compose logs redis
```

**Database Connection Error**
```bash
docker-compose exec postgres pg_isready
docker-compose logs postgres
```

**Jobs Stuck in PENDING**
```bash
docker-compose logs worker-1 worker-2
docker-compose exec redis redis-cli LLEN job_queue
```

## Development

- **Code Style**: PEP 8 + Black formatter
- **Type Hints**: Full typing with Pydantic validation
- **Architecture**: Strict layered (routes → services → repositories)

### Adding New Job Types
1. Define job schema in `services/api/app/schemas/`
2. Add processing logic in `services/worker/app/jobs/`
3. Update `JobProcessor` to handle new type

## License

MIT License - See LICENSE file for details.
