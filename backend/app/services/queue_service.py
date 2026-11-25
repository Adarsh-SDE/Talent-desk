from redis import Redis
from rq import Queue

from app.core.config import settings

INGEST_QUEUE = "documents"
INGEST_JOB = "app.workers.document_worker.ingest_document"


def enqueue_document_ingest(document_id: int) -> str:
    connection = Redis.from_url(settings.redis_url)
    try:
        job = Queue(INGEST_QUEUE, connection=connection).enqueue(INGEST_JOB, document_id)
    finally:
        connection.close()
    return str(job.id)
