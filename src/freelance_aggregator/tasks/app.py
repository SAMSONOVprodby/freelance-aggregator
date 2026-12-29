from celery import Celery
from kombu.entity import Exchange, Queue

from freelance_aggregator.core.config import Settings, get_settings
from freelance_aggregator.tasks import lifecycle as _lifecycle  # noqa: F401


def create_celery_app(settings: Settings) -> Celery:
    app = Celery("freelance_aggregator", broker=settings.redis_url)

    ingestion_exchange = Exchange("ingestion", type="direct")
    processing_exchange = Exchange("processing", type="direct")
    delivery_exchange = Exchange("delivery", type="direct")

    app.conf.update(
        task_ignore_result=True,
        task_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
        broker_connection_retry_on_startup=True,
        worker_concurrency=settings.celery_worker_concurrency,
        worker_prefetch_multiplier=settings.celery_worker_prefetch_multiplier,
        task_soft_time_limit=settings.celery_task_soft_time_limit,
        task_time_limit=settings.celery_task_time_limit,
        task_queues=(
            Queue("ingestion", exchange=ingestion_exchange, routing_key="ingestion"),
            Queue("processing", exchange=processing_exchange, routing_key="processing"),
            Queue("delivery", exchange=delivery_exchange, routing_key="delivery"),
        ),
        task_default_queue="processing",
        task_default_exchange="processing",
        task_default_exchange_type="direct",
        task_default_routing_key="processing",
        task_routes={
            "freelance_aggregator.tasks.ingestion.*": {"queue": "ingestion"},
            "freelance_aggregator.tasks.processing.*": {"queue": "processing"},
            "freelance_aggregator.tasks.delivery.*": {"queue": "delivery"},
        },
        broker_transport_options={
            "visibility_timeout": settings.celery_broker_visibility_timeout
        },
        beat_schedule={
            "schedule-due-sources": {
                "task": ("freelance_aggregator.tasks.ingestion.schedule_sources"),
                "schedule": 30.0,
            },
        },
        result_backend=None,
        task_acks_late=False,
        task_reject_on_worker_lost=False,
        task_track_started=False,
        task_create_missing_queues=False,
        imports=("freelance_aggregator.tasks.ingestion",),
    )

    return app


celery_app = create_celery_app(get_settings())
