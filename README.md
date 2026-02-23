# Job Processing Platform

A distributed, scalable job processing platform built with FastAPI, PostgreSQL, Redis, and Docker.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                   NGINX                                       │
│                            (Load Balancer)                                    │
│                              Port: 80                                         │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                    ┌─────────────────┴─────────────────┐
                    │                                   │
           ┌────────▼────────┐                ┌────────▼────────┐
           │    API Server    │                │    API Server    │
           │    (Replica 1)   │                │    (Replica 2)   │
           │    Port: 8000    │                │    Port: 8001    │
           └────────┬────────┘                └────────┬────────┘
                    │                                   │
                    └─────────────────┬─────────────────┘
                                      │
        ┌─────────────────────────────┼─────────────────────────────┐
        │                             │                             │
┌───────▼───────┐            ┌────────▼────────┐           ┌───────▼───────┐
│   PostgreSQL   │            │      Redis       │           │   Job Queue   │
│   (Database)   │            │  (Cache/Queue)   │           │ (FIFO List)   │
│   Port: 5432   │            │   Port: 6379     │           │               │
└───────▲───────┘            └────────▲────────┘           └───────┬───────┘
        │                             │                             │
        │                             │                             │
        │         ┌───────────────────┴───────────────────┐        │
        │         │                                       │        │
        │  ┌──────▼──────┐                       ┌───────▼──────┐ │
        │  │   Worker     │                       │    Worker    │ │
        │  │  (Replica 1) │                       │  (Replica 2) │ │
        └──┤             │                       │              ├─┘
           └─────────────┘                       └──────────────┘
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
├── docker-compose.yml          # Multi-service orchestration
├── gateway/
│   └── nginx.conf              # Nginx reverse proxy config
├── services/
│   ├── api/                    # API Service
│   │   ├── app/
│   │   │   ├── core/           # Configuration, Redis, Security
│   │   │   │   ├── config.py
│   │   │   │   ├── redis.py
│   │   │   │   ├── security.py
│   │   │   │   └── database.py
│   │   │   ├── middleware/     # Rate limiting, CORS
│   │   │   │   └── rate_limiter.py
│   │   │   ├── models/         # SQLAlchemy models
│   │   │   ├── repositories/   # Data access layer
│   │   │   ├── routes/         # API endpoints
│   │   │   ├── schemas/        # Pydantic schemas
│   │   │   ├── services/       # Business logic
│   │   │   │   ├── job_service.py
│   │   │   │   └── cache_service.py
│   │   │   ├── queue/          # Job queue
│   │   │   │   └── job_queue.py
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
```
GET /health
```

### Jobs
```
POST   /api/v1/jobs          # Create a new job
GET    /api/v1/jobs          # List all jobs (with pagination)
GET    /api/v1/jobs/{id}     # Get job by ID
DELETE /api/v1/jobs/{id}     # Cancel a job
```

### Authentication
```
POST /api/v1/auth/login      # Login and get JWT
POST /api/v1/auth/register   # Register new user
GET  /api/v1/auth/me         # Get current user
```

## Rate Limiting

The API implements Token Bucket rate limiting:
- **Authenticated users**: Rate limited by user ID
- **Anonymous requests**: Rate limited by IP address
- **Default**: 100 requests per 60 seconds

Response headers:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1704067200
```

## Caching Strategy

### Read-Through Cache
1. Check Redis cache for job data
2. If cache miss, fetch from PostgreSQL
3. Store in cache with TTL
4. Return data

### Write-Through Cache
1. Write to PostgreSQL
2. Update Redis cache
3. Return confirmation

### Cache Invalidation
- Individual jobs: Invalidated on update/delete
- List caches: TTL-based expiration (60 seconds)

## Job Queue

### Workflow
1. **Job Creation**: API receives request → Creates DB record → Enqueues to Redis
2. **Queue Storage**: Redis LIST with LPUSH (producer) / BRPOP (consumer)
3. **Worker Processing**: Dequeue → Fetch job from DB → Process → Update status
4. **Cache Invalidation**: Worker invalidates cache after processing

### Job States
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

## Monitoring

### Health Checks
All services include health checks:
- **API**: `GET /health`
- **PostgreSQL**: `pg_isready`
- **Redis**: `redis-cli ping`

### Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api-1
docker-compose logs -f worker-1
```

## Scaling

### Horizontal Scaling
```bash
# Scale API servers
docker-compose up -d --scale api-1=3

# Scale workers
docker-compose up -d --scale worker-1=5
```

### Nginx Load Balancing
- Algorithm: `least_conn` (routes to server with fewest connections)
- Health checks: Automatic failover on server failure

## Development

### Code Style
- **Python**: PEP 8 + Black formatter
- **Type Hints**: Full typing with Pydantic validation
- **Architecture**: Strict layered (routes → services → repositories)

### Adding New Job Types
1. Define job schema in `services/api/app/schemas/`
2. Add processing logic in `services/worker/app/jobs/`
3. Update `JobProcessor` to handle new type

## Troubleshooting

### Common Issues

**Redis Connection Failed**
```bash
# Check Redis is running
docker-compose ps redis
# Check Redis logs
docker-compose logs redis
```

**Database Connection Error**
```bash
# Check PostgreSQL is healthy
docker-compose exec postgres pg_isready
# View database logs
docker-compose logs postgres
```

**Jobs Stuck in PENDING**
```bash
# Check worker logs
docker-compose logs worker-1 worker-2
# Verify queue has jobs
docker-compose exec redis redis-cli LLEN job_queue
```

## License

MIT License - See LICENSE file for details.
