# Job Processing API - Phase 1

A scalable backend platform foundation built with FastAPI, PostgreSQL, SQLAlchemy 2.0, and JWT authentication.

## 📁 Project Structure

```
services/api/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── dependencies.py      # Dependency injection configuration
│   ├── core/
│   │   ├── config.py        # Application settings (Pydantic Settings)
│   │   ├── database.py      # SQLAlchemy engine and session
│   │   ├── security.py      # Password hashing and JWT utilities
│   │   └── logging.py       # Logging configuration
│   ├── models/
│   │   ├── base.py          # SQLAlchemy declarative base
│   │   ├── user.py          # User ORM model
│   │   └── job.py           # Job ORM model
│   ├── schemas/
│   │   ├── auth.py          # Auth request/response DTOs
│   │   ├── user.py          # User DTOs
│   │   └── job.py           # Job DTOs
│   ├── repositories/
│   │   ├── user_repository.py  # User database operations
│   │   └── job_repository.py   # Job database operations
│   ├── services/
│   │   ├── auth_service.py  # Auth business logic
│   │   └── job_service.py   # Job business logic
│   └── api/
│       ├── router.py        # Main API router
│       └── routes/
│           ├── auth.py      # Auth endpoints
│           ├── jobs.py      # Job endpoints
│           └── health.py    # Health check endpoint
├── tests/                   # Test files (to be added)
├── requirements.txt         # Python dependencies
├── .env.example            # Environment variables template
└── README.md               # This file
```

## 🏗️ Architecture

This project follows a strict layered architecture:

```
┌─────────────────────────────────────────────────────────┐
│                    API Layer (Routes)                    │
│         HTTP parsing, validation, response formatting    │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                    Service Layer                         │
│              Business logic, orchestration               │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                  Repository Layer                        │
│                   Database queries                       │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                    Models Layer                          │
│                  SQLAlchemy ORM models                   │
└─────────────────────────────────────────────────────────┘
```

**Rules:**
- API routes → only call services
- Services → only call repositories
- Repositories → only talk to database
- No circular imports
- No layer skipping

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 13+

### 1. Clone and Setup

```bash
cd services/api

# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your settings
```

Required environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://postgres:password@localhost:5432/jobsystem` |
| `SECRET_KEY` | JWT signing key (change in production!) | `your-super-secret-key-change-in-production` |
| `ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiration | `30` |
| `DEBUG` | Enable debug mode | `false` |

### 3. Setup Database

```bash
# Create PostgreSQL database
psql -U postgres -c "CREATE DATABASE jobsystem;"
```

### 4. Run the Application

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 📡 API Endpoints

### System

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/health` | Health check | No |

### Authentication

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/auth/register` | Register new user | No |
| POST | `/auth/login` | Login and get JWT | No |

### Jobs

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/jobs` | Create a job | Yes |
| GET | `/jobs` | List my jobs | Yes |
| GET | `/jobs/{id}` | Get job by ID | Yes |

## 🔒 Authentication

This API uses JWT (JSON Web Token) for authentication.

### Register
```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "securepassword123"}'
```

### Login
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "securepassword123"}'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### Use Token
```bash
curl -X GET http://localhost:8000/jobs \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

## 📋 Example Usage

### Create a Job
```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{"input_data": {"task": "process", "params": {"key": "value"}}}'
```

### List Jobs
```bash
curl -X GET "http://localhost:8000/jobs?skip=0&limit=10" \
  -H "Authorization: Bearer <your_token>"
```

### Get Job by ID
```bash
curl -X GET http://localhost:8000/jobs/1 \
  -H "Authorization: Bearer <your_token>"
```

## 🧪 Testing

```bash
# Run tests (after adding test files)
pytest tests/ -v
```

## 🔮 Future Phases

This Phase 1 foundation is designed to be extended with:

- **Phase 2**: Redis caching, rate limiting
- **Phase 3**: Message queue (RabbitMQ/Celery)
- **Phase 4**: Background workers for async job processing
- **Phase 5**: Nginx reverse proxy, load balancing

## 📝 Development Notes

### Adding New Features

1. **New Model**: Add to `models/`, update `models/__init__.py`
2. **New Schema**: Add to `schemas/`, update `schemas/__init__.py`
3. **New Repository**: Add to `repositories/`, update DI in `dependencies.py`
4. **New Service**: Add to `services/`, update DI in `dependencies.py`
5. **New Routes**: Add to `api/routes/`, include in `api/router.py`

### Database Migrations

For production, use Alembic:

```bash
# Initialize Alembic (one time)
alembic init alembic

# Create migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head
```

## 📄 License

MIT License
