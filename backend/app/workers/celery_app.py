from celery import Celery

from app.config import settings
from app.services.pipeline import execute_scan_pipeline

celery_app = Celery(
    "web_accessor",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)


@celery_app.task(name="run_scan_task")
def run_scan_task(scan_id: int, run_lighthouse: bool = True) -> None:
    execute_scan_pipeline(scan_id, run_lighthouse=run_lighthouse)
