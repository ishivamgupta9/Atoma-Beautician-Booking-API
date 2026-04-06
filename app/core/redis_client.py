import logging

try:
    from redis.asyncio import Redis
    from redis.exceptions import RedisError
except ModuleNotFoundError:
    Redis = None  # type: ignore[assignment]

    class RedisError(Exception):
        pass

from app.core.config import settings

logger = logging.getLogger(__name__)


def create_redis_client():
    if Redis is None:
        return None

    if not settings.redis_url:
        return None

    return Redis.from_url(settings.redis_url, decode_responses=True)


async def lock_slot(lock_key: str, ttl_seconds: int) -> bool:
    client = create_redis_client()
    if client is None:
        return True

    try:
        is_locked = await client.set(lock_key, "1", ex=ttl_seconds, nx=True)
        return bool(is_locked)
    except RedisError as error:
        logger.warning("Redis lock skipped for %s: %s", lock_key, error)
        return True
    finally:
        await client.aclose()


async def unlock_slot(lock_key: str) -> None:
    client = create_redis_client()
    if client is None:
        return

    try:
        await client.delete(lock_key)
    except RedisError as error:
        logger.warning("Redis lock release failed for %s: %s", lock_key, error)
    finally:
        await client.aclose()
