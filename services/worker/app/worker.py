"""
Worker Main Module

The worker service that polls the job queue and processes jobs.
Runs as a separate process from the API service.
"""

import json
import signal
import sys
import enum
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase

from app.core.config import get_worker_settings
from app.core.database import get_db_session
from app.core.redis import get_worker_redis
from app.jobs.job_processor import JobProcessor, JobProcessorError


settings = get_worker_settings()


# =============================================================================
# SQLAlchemy Models (mirrored from API service)
# =============================================================================

class Base(DeclarativeBase):
    """Base class for models."""
    pass


class JobStatus(str, enum.Enum):
    """Job status enumeration."""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Job(Base):
    """Job model (mirrored from API service)."""
    
    __tablename__ = "jobs"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), default=JobStatus.PENDING, nullable=False)
    input_data: Mapped[str] = mapped_column(Text, nullable=False)
    result_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


# =============================================================================
# Worker Class
# =============================================================================

class Worker:
    """
    Job processing worker.
    
    Polls the Redis queue for jobs and processes them.
    Updates job status in PostgreSQL.
    Invalidates cache after processing.
    """
    
    def __init__(self):
        """Initialize worker."""
        self.worker_id = settings.worker_id
        self.queue_name = settings.job_queue_name
        self.poll_timeout = settings.queue_poll_timeout
        self.running = False
        
        self.redis = get_worker_redis()
        self.processor = JobProcessor(self.worker_id)
        
        print(f"[{self.worker_id}] Worker initialized")
        print(f"[{self.worker_id}] Queue: {self.queue_name}")
        print(f"[{self.worker_id}] Poll timeout: {self.poll_timeout}s")
    
    def start(self) -> None:
        """Start the worker main loop."""
        self.running = True
        print(f"[{self.worker_id}] Starting worker...")
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self._run_loop()
    
    def stop(self) -> None:
        """Stop the worker gracefully."""
        print(f"[{self.worker_id}] Stopping worker...")
        self.running = False
    
    def _signal_handler(self, signum, frame) -> None:
        """Handle shutdown signals."""
        print(f"\n[{self.worker_id}] Received signal {signum}, shutting down...")
        self.stop()
    
    def _run_loop(self) -> None:
        """Main worker loop."""
        print(f"[{self.worker_id}] Worker running. Waiting for jobs...")
        
        while self.running:
            try:
                # Poll queue for job
                message = self._dequeue_job()
                
                if message is None:
                    # Timeout, continue polling
                    continue
                
                # Process the job
                job_id = message.get("job_id")
                if job_id:
                    self._process_job(job_id)
                    
            except Exception as e:
                print(f"[{self.worker_id}] Error in main loop: {e}")
                # Continue running despite errors
        
        print(f"[{self.worker_id}] Worker stopped")
    
    def _dequeue_job(self) -> Optional[dict]:
        """
        Dequeue a job from Redis.
        
        Returns:
            Job message dict or None if timeout
        """
        if not self.redis.is_available:
            print(f"[{self.worker_id}] Redis unavailable, waiting...")
            import time
            time.sleep(5)
            return None
        
        result = self.redis.brpop([self.queue_name], timeout=self.poll_timeout)
        
        if result is None:
            return None
        
        try:
            queue_name, message_str = result
            return json.loads(message_str)
        except (json.JSONDecodeError, TypeError, ValueError) as e:
            print(f"[{self.worker_id}] Failed to parse queue message: {e}")
            return None
    
    def _process_job(self, job_id: int) -> None:
        """
        Process a single job.
        
        Args:
            job_id: Job ID to process
        """
        print(f"[{self.worker_id}] Picked up job {job_id}")
        
        db = get_db_session()
        
        try:
            # Fetch job from database
            job = db.query(Job).filter(Job.id == job_id).first()
            
            if job is None:
                print(f"[{self.worker_id}] Job {job_id} not found in database")
                return
            
            # Update status to PROCESSING
            job.status = JobStatus.PROCESSING
            job.updated_at = datetime.now(timezone.utc)
            db.commit()
            
            # Process the job
            try:
                result = self.processor.process(job_id, job.input_data)
                
                # Update job as COMPLETED
                job.status = JobStatus.COMPLETED
                job.result_data = json.dumps(result)
                job.updated_at = datetime.now(timezone.utc)
                db.commit()
                
                print(f"[{self.worker_id}] Job {job_id} completed successfully")
                
            except JobProcessorError as e:
                # Update job as FAILED
                job.status = JobStatus.FAILED
                job.result_data = json.dumps({
                    "status": "failed",
                    "error": str(e),
                    "failed_at": datetime.now(timezone.utc).isoformat(),
                    "worker": self.worker_id,
                })
                job.updated_at = datetime.now(timezone.utc)
                db.commit()
                
                print(f"[{self.worker_id}] Job {job_id} failed: {e}")
            
            # Invalidate cache for this job
            self._invalidate_cache(job_id, job.user_id)
            
        except Exception as e:
            print(f"[{self.worker_id}] Error processing job {job_id}: {e}")
            db.rollback()
            
            # Try to mark job as failed
            try:
                job = db.query(Job).filter(Job.id == job_id).first()
                if job:
                    job.status = JobStatus.FAILED
                    job.result_data = json.dumps({
                        "status": "failed",
                        "error": f"Worker error: {str(e)}",
                    })
                    job.updated_at = datetime.now(timezone.utc)
                    db.commit()
            except:
                pass
        finally:
            db.close()
    
    def _invalidate_cache(self, job_id: int, user_id: int) -> None:
        """
        Invalidate cache after job processing.
        
        Args:
            job_id: Job ID
            user_id: User ID (for list cache invalidation)
        """
        if not settings.cache_enabled:
            return
        
        try:
            # Invalidate single job cache
            job_cache_key = f"cache:job:{job_id}"
            self.redis.delete(job_cache_key)
            
            print(f"[{self.worker_id}] Cache invalidated for job {job_id}")
            
        except Exception as e:
            print(f"[{self.worker_id}] Cache invalidation failed: {e}")


# =============================================================================
# Entry Point
# =============================================================================

def main():
    """Worker entry point."""
    print("=" * 60)
    print("Job Processing Worker")
    print("=" * 60)
    print(f"Database: {settings.database_url[:50]}...")
    print(f"Redis: {settings.redis_url}")
    print(f"Queue: {settings.job_queue_name}")
    print("=" * 60)
    
    worker = Worker()
    
    try:
        worker.start()
    except KeyboardInterrupt:
        print("\nShutdown requested...")
    finally:
        worker.stop()
        print("Worker shutdown complete")


if __name__ == "__main__":
    main()
