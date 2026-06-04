from arq.connections import RedisSettings

from app.config import settings
from app.workers.tasks import vectorize_book


class WorkerSettings:
    functions = [vectorize_book]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)