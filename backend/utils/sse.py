import asyncio
import json
from collections.abc import AsyncGenerator
import redis
from backend.config import get_settings


def publish_progress(channel: str, payload: dict) -> None:
    settings = get_settings()
    try:
        client = redis.from_url(settings.redis_url, decode_responses=True)
        client.publish(channel, json.dumps(payload))
    except Exception:
        # Local/dev fallback when Redis is not available.
        return


async def sse_stream(channel: str) -> AsyncGenerator[str, None]:
    settings = get_settings()
    pubsub = None
    try:
        client = redis.from_url(settings.redis_url, decode_responses=True)
        pubsub = client.pubsub(ignore_subscribe_messages=True)
        pubsub.subscribe(channel)
    except Exception:
        # Degraded mode: still keep SSE stream alive with heartbeats.
        while True:
            yield 'event: heartbeat\\ndata: {"degraded":"redis_unavailable"}\\n\\n'
            await asyncio.sleep(1.0)

    try:
        while True:
            message = pubsub.get_message(timeout=1.0)
            if message and message.get('type') == 'message':
                yield f"data: {message['data']}\\n\\n"
            else:
                yield 'event: heartbeat\\ndata: {}\\n\\n'
            await asyncio.sleep(0.5)
    finally:
        if pubsub is not None:
            pubsub.close()
