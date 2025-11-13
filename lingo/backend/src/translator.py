import os
import hashlib
from typing import Any
from redis import Redis
from detector import should_translate
from lingodotdev import LingoDotDevEngine

# Initialize Lingo SDK
LINGO_API_KEY = os.getenv("LINGO_API_KEY") or os.getenv("LINGODOTDEV_API_KEY")
lingo_engine = None

if LINGO_API_KEY:
    print("✓ Lingo API key found")
else:
    print("⚠ No LINGO_API_KEY found - translations will be mocked")

# Initialize Redis
redis_client = None
try:
    redis_client = Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=6379,
        decode_responses=True,
        socket_connect_timeout=2
    )
    redis_client.ping()
    print("✓ Redis connected")
except Exception as e:
    print(f"⚠ Redis unavailable: {e}")
    redis_client = None


def cache_key(text: str, lang: str) -> str:
    """Generate cache key from text and language"""
    return f"tr:{hashlib.sha256(f'{text}:{lang}'.encode()).hexdigest()[:16]}"


async def translate_text(text: str, target_lang: str) -> str:
    """
    Translate a single text string using Lingo SDK

    Uses Redis caching with fingerprinting:
    - Same text + lang = same cache key
    - Cache forever (content-based addressing)
    """
    key = cache_key(text, target_lang)

    # Check cache
    if redis_client:
        try:
            cached = redis_client.get(key)
            if cached:
                return cached
        except Exception:
            pass

    # Translate with Lingo SDK
    if LINGO_API_KEY:
        try:
            async with LingoDotDevEngine({"api_key": LINGO_API_KEY}) as engine:
                result = await engine.localize_text(
                    text,
                    {
                        "source_locale": "en",
                        "target_locale": target_lang
                    }
                )
        except Exception as e:
            print(f"⚠ Lingo translation failed: {e}")
            # Fallback to mock
            result = f"[{target_lang.upper()}] {text}"
    else:
        # Mock translation if no API key
        result = f"[{target_lang.upper()}] {text}"

    # Cache result
    if redis_client:
        try:
            redis_client.set(key, result)
        except Exception:
            pass

    return result


async def translate_object(obj: Any, lang: str, parent_key: str = "") -> Any:
    """
    Recursively translate all translatable strings in an object

    Handles:
    - Nested dictionaries
    - Lists/arrays
    - String values (checks should_translate)
    """
    if isinstance(obj, dict):
        result = {}
        for k, v in obj.items():
            result[k] = await translate_object(v, lang, k)
        return result

    elif isinstance(obj, list):
        return [await translate_object(item, lang, parent_key) for item in obj]

    elif isinstance(obj, str) and should_translate(parent_key, obj):
        return await translate_text(obj, lang)

    else:
        return obj


# Simple mock for testing without Lingo SDK
if __name__ == "__main__":
    import asyncio

    async def test():
        test_data = {
            "userId": "123",
            "name": "John Doe",
            "email": "john@example.com",
            "message": "Hello world",
            "status": "active",
            "posts": [
                {
                    "id": "1",
                    "title": "My First Post",
                    "body": "This is a great article"
                }
            ]
        }

        result = await translate_object(test_data, "es")
        import json
        print(json.dumps(result, indent=2))

    asyncio.run(test())
