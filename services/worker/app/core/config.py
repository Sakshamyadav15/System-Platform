"""
Worker Configuration Module

Handles all worker settings using Pydantic Settings.
Separate from API config to allow independent deployment.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    """
    Worker service settings loaded from environment variables.
    """
    
    # Database
    database_url: str = "postgresql://postgres:password@localhost:5432/jobsystem"
    
    # Redis Settings
    redis_url: str = "redis://localhost:6379/0"
    redis_max_connections: int = 10
    redis_socket_timeout: float = 5.0
    
    # Queue Settings
    job_queue_name: str = "job_queue"
    queue_poll_timeout: int = 5  # Seconds to wait for job
    
    # Worker Settings
    worker_id: str = "worker-1"
    max_retries: int = 3
    processing_timeout: int = 300  # 5 minutes max per job
    
    # Cache Settings (for cache invalidation)
    cache_enabled: bool = True
    cache_ttl_seconds: int = 300
    
    # Application
    debug: bool = False
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


@lru_cache
def get_worker_settings() -> WorkerSettings:
    """Returns cached worker settings instance."""
    return WorkerSettings()
