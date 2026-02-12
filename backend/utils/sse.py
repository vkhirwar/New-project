import asyncio
import json
from collections.abc import AsyncGenerator
import redis
from backend.config import get_settings


def publish_progress(channel: str, payload: dict) -> None:
    settings = get_settings()
    client = redis.from_url(settings.redis_url, decode_responses=True)
    client.publish(channel, json.dumps(payload))


async def sse_stream(channel: str) -> AsyncGenerator[str, None]:
    settings = get_settings()
    client = redis.from_url(settings.redis_url, decode_responses=True)
    pubsub = client.pubsub(ignore_subscribe_messages=True)
    pubsub.subscribe(channel)
    try:
        while True:
            message = pubsub.get_message(timeout=1.0)
            if message and message.get('type') == 'message':
                yield f"data: {message['data']}\\n\\n"
            else:
                yield 'event: heartbeat\\ndata: {}\\n\\n'
            await asyncio.sleep(0.5)
    finally:
        pubsub.close()
