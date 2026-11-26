from redis import Redis
from rq import Queue, Retry

from app.core.config import settings

INGEST_QUEUE = "documents"
INGEST_JOB = "app.workers.document_worker.ingest_document"


def enqueue_document_ingest(document_id: int) -> None:
    connection = Redis.from_url(settings.redis_url)
    try:
        Queue(INGEST_QUEUE, connection=connection).enqueue(
            INGEST_JOB,
            document_id,
            retry=Retry(max=3, interval=[30, 60, 120]),
        )
    finally:
        connection.close()
