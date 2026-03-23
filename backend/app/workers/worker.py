import dramatiq
from dramatiq.brokers.redis import RedisBroker

from app.core.config import settings

redis_broker = RedisBroker(url=settings.redis_url)
dramatiq.set_broker(redis_broker)

from app.workers.tasks import index_document, ping, run_request_pipeline  # noqa: E402,F401
