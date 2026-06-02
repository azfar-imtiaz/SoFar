# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SoFar is a RAG (Retrieval-Augmented Generation) application with a FastAPI backend that integrates multiple services:

- **FastAPI API Server** - REST API with health checks and CORS enabled
- **Celery Worker** - Background task processing
- **PostgreSQL** - Primary database with async support via SQLAlchemy + asyncpg
- **Redis** - Message broker for Celery and caching
- **Qdrant** - Vector database for RAG functionality
- **LLM Integration** - Google GenAI and OpenAI APIs for AI capabilities

## Architecture

The backend follows a modular structure:

```
backend/app/
├── api/           # API routes and endpoints
├── db/            # Database connections (postgres, redis, qdrant)
├── services/      # Business logic layer
└── workers/       # Celery background tasks
```

Key components:
- `app/main.py` - FastAPI application with lifespan management
- `app/config.py` - Pydantic settings with environment variable loading
- `app/workers/celery_app.py` - Celery app configuration
- `app/api/health.py` - Health check endpoint testing all services

## Development Commands

### Running the Application

**Local Development (Docker):**
```bash
docker compose up
```

Services will be available at:
- API: http://localhost:8000
- PostgreSQL: localhost:5432
- Redis: localhost:6379
- Qdrant: http://localhost:6333

**Backend Only:**
```bash
cd backend
uv sync  # Install dependencies
source .venv/bin/activate
uvicorn app.main:app --reload  # API server
# or
celery -A app.workers.celery_app worker --loglevel=info  # Worker
```

### Package Management

This project uses `uv` for Python dependency management:

```bash
uv add <package>      # Add dependency
uv remove <package>   # Remove dependency
uv sync              # Install dependencies
uv sync --dev        # Include dev dependencies
```

### Testing

The project includes pytest for testing:
```bash
cd backend
pytest                    # Run all tests
pytest -v                # Verbose output
pytest path/to/test.py   # Run specific test file
```

## Environment Configuration

Copy `.env.example` to `.env` and configure:
- Database URLs for PostgreSQL and Redis
- API keys for Google GenAI, OpenAI, and Google Books
- Qdrant connection settings

## Docker Services

The application uses Docker Compose with health checks:
- API and worker containers are built from the same Dockerfile
- Services have proper dependency chains with health checks
- Hot reload is enabled via volume mounts for development