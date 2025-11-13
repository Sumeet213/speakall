# Babel Fish API Gateway - Technical Plan

## What It Does
Transparent reverse proxy that translates ANY REST API responses based on `Accept-Language` header.

```
Client (Spanish) → Proxy → GitHub API (English) → Proxy translates → Client gets Spanish
```

## Stack
- **Backend:** FastAPI + httpx + Lingo SDK + Redis
- **Frontend:** Next.js 14 + TailwindCSS (split-screen demo)
- **Deploy:** Docker Compose

## Architecture

```
┌─────────┐
│ Client  │ Accept-Language: es
└────┬────┘
     │
┌────▼─────────────────────┐
│   FastAPI Proxy          │
│  ┌────────────────────┐  │
│  │ Request Forwarder  │  │
│  └─────────┬──────────┘  │
│            │              │
│  ┌─────────▼──────────┐  │
│  │ Response Detector  │  │  ← Identify translatable fields
│  └─────────┬──────────┘  │
│            │              │
│  ┌─────────▼──────────┐  │
│  │ Lingo SDK + Redis  │  │  ← Translate + cache
│  └────────────────────┘  │
└──────────────────────────┘
     │
┌────▼────────┐
│ Target API  │ (English only)
└─────────────┘
```

## Core Implementation

### 1. Proxy Server (`backend/src/proxy.py`)
```python
from fastapi import FastAPI, Request
from httpx import AsyncClient

app = FastAPI()
client = AsyncClient()

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_request(request: Request, path: str):
    target_url = f"{config.target_api}/{path}"

    # Forward request
    response = await client.request(
        method=request.method,
        url=target_url,
        headers=dict(request.headers),
        params=request.query_params,
        content=await request.body()
    )

    # Translate if JSON
    if "application/json" in response.headers.get("content-type", ""):
        data = response.json()
        target_lang = request.headers.get("accept-language", "en").split(",")[0]

        if target_lang != "en":
            data = await translate_object(data, target_lang)

        return data

    return Response(content=response.content, headers=dict(response.headers))
```

### 2. Smart Field Detector (`backend/src/detector.py`)
```python
import re

# Skip patterns
ID_PATTERNS = [r".*[Ii]d$", r".*[Uu]uid$", r"^key$", r"^token$"]
ENUM_KEYS = {"status", "type", "category", "role", "currency", "method"}
EMAIL_REGEX = r"^[\w\.-]+@[\w\.-]+\.\w+$"
URL_REGEX = r"^https?://"

def should_translate(key: str, value: str) -> bool:
    if not isinstance(value, str) or len(value) == 0:
        return False

    # Skip IDs
    if any(re.match(p, key) for p in ID_PATTERNS):
        return False

    # Skip enums
    if key in ENUM_KEYS:
        return False

    # Skip emails/URLs
    if re.match(EMAIL_REGEX, value) or re.match(URL_REGEX, value):
        return False

    # Skip single words that look like codes
    if len(value.split()) == 1 and value.isupper():
        return False

    # Translate natural language (multiple words or common message fields)
    return len(value.split()) > 1 or key in ["message", "description", "title", "content", "text", "comment", "body"]
```

### 3. Translation Engine (`backend/src/translator.py`)
```python
from lingo_sdk import Lingo
import hashlib
from redis import Redis

lingo = Lingo(api_key=os.getenv("LINGO_API_KEY"))
redis_client = Redis(host="redis", port=6379, decode_responses=True)

def cache_key(text: str, lang: str) -> str:
    return f"tr:{hashlib.sha256(f'{text}:{lang}'.encode()).hexdigest()[:16]}"

async def translate_text(text: str, target_lang: str) -> str:
    key = cache_key(text, target_lang)

    # Check cache
    cached = redis_client.get(key)
    if cached:
        return cached

    # Translate
    result = await lingo.translate(text=text, target=target_lang, source="en")

    # Cache forever (content-based caching)
    redis_client.set(key, result)

    return result

async def translate_object(obj, lang: str, parent_key: str = ""):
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
```

### 4. Batch Optimization (`backend/src/batch.py`)
```python
async def collect_translatable_strings(obj, parent_key="", collected=None):
    """Recursively collect all strings that need translation"""
    if collected is None:
        collected = []

    if isinstance(obj, dict):
        for k, v in obj.items():
            collect_translatable_strings(v, k, collected)
    elif isinstance(obj, list):
        for item in obj:
            collect_translatable_strings(item, parent_key, collected)
    elif isinstance(obj, str) and should_translate(parent_key, obj):
        collected.append(obj)

    return collected

async def translate_batch(texts: list[str], lang: str) -> dict[str, str]:
    """Batch translate with caching"""
    uncached = []
    results = {}

    # Check cache
    for text in texts:
        key = cache_key(text, lang)
        cached = redis_client.get(key)
        if cached:
            results[text] = cached
        else:
            uncached.append(text)

    # Batch translate uncached
    if uncached:
        translations = await lingo.translate_batch(texts=uncached, target=lang)
        for text, translation in zip(uncached, translations):
            key = cache_key(text, lang)
            redis_client.set(key, translation)
            results[text] = translation

    return results

async def translate_object_batched(obj, lang: str):
    """Translate entire object in one batch call"""
    # 1. Collect all strings
    strings = await collect_translatable_strings(obj)

    # 2. Batch translate
    translations = await translate_batch(strings, lang)

    # 3. Replace in object
    return replace_strings_in_object(obj, translations)
```

### 5. Config System (`config.yaml`)
```yaml
target_api: https://jsonplaceholder.typicode.com

# Translation rules
rules:
  - paths: ["/*"]
    translate_keys: ["title", "body", "name", "email", "message", "description"]
    skip_keys: ["id", "userId", "username", "website"]

# Technical terms to preserve
glossary:
  - API
  - JSON
  - HTTP
  - REST
  - OAuth
  - JWT
```

## Demo UI (Next.js)

### Split-Screen Demo (`demo/app/page.tsx`)
```typescript
"use client";
import { useState } from "react";

export default function Demo() {
  const [apiUrl, setApiUrl] = useState("https://jsonplaceholder.typicode.com/posts/1");
  const [language, setLanguage] = useState("es");
  const [englishData, setEnglishData] = useState(null);
  const [translatedData, setTranslatedData] = useState(null);

  const fetchBoth = async () => {
    // Fetch English version
    const enRes = await fetch(`http://localhost:8000/proxy?url=${apiUrl}`, {
      headers: { "Accept-Language": "en" }
    });
    setEnglishData(await enRes.json());

    // Fetch translated version
    const trRes = await fetch(`http://localhost:8000/proxy?url=${apiUrl}`, {
      headers: { "Accept-Language": language }
    });
    setTranslatedData(await trRes.json());
  };

  return (
    <div className="min-h-screen bg-gray-900 text-white p-8">
      <h1 className="text-4xl font-bold mb-8">Babel Fish API Gateway</h1>

      {/* Controls */}
      <div className="flex gap-4 mb-8">
        <input
          value={apiUrl}
          onChange={(e) => setApiUrl(e.target.value)}
          className="flex-1 bg-gray-800 p-3 rounded"
          placeholder="API URL"
        />
        <select
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          className="bg-gray-800 p-3 rounded"
        >
          <option value="es">Spanish</option>
          <option value="fr">French</option>
          <option value="de">German</option>
          <option value="ja">Japanese</option>
          <option value="zh">Chinese</option>
          <option value="ar">Arabic</option>
        </select>
        <button
          onClick={fetchBoth}
          className="bg-blue-600 px-6 py-3 rounded hover:bg-blue-700"
        >
          Translate
        </button>
      </div>

      {/* Split Screen */}
      <div className="grid grid-cols-2 gap-4">
        <Panel title="English (Original)" data={englishData} />
        <Panel title={`${language.toUpperCase()} (Translated)`} data={translatedData} />
      </div>
    </div>
  );
}

function Panel({ title, data }) {
  return (
    <div className="bg-gray-800 rounded-lg p-6">
      <h2 className="text-xl font-semibold mb-4">{title}</h2>
      <pre className="text-sm overflow-auto max-h-96 bg-gray-900 p-4 rounded">
        {JSON.stringify(data, null, 2)}
      </pre>
    </div>
  );
}
```

## Project Structure

```
babel-fish-gateway/
├── backend/
│   ├── src/
│   │   ├── proxy.py          # Main FastAPI app
│   │   ├── translator.py     # Lingo SDK wrapper + caching
│   │   ├── detector.py       # Smart field detection
│   │   ├── batch.py          # Batch optimization
│   │   └── config.py         # Config loader
│   ├── requirements.txt
│   └── Dockerfile
├── demo/                      # Next.js UI
│   ├── app/
│   │   ├── page.tsx          # Split-screen demo
│   │   └── layout.tsx
│   ├── package.json
│   └── tailwind.config.js
├── config.yaml                # Translation rules
├── docker-compose.yml
└── README.md
```

## Dependencies

### Backend (`backend/requirements.txt`)
```
fastapi==0.104.1
uvicorn[standard]==0.24.0
httpx==0.25.1
redis==5.0.1
pyyaml==6.0.1
python-dotenv==1.0.0
```

### Frontend (`demo/package.json`)
```json
{
  "dependencies": {
    "next": "14.0.3",
    "react": "18.2.0",
    "react-dom": "18.2.0",
    "tailwindcss": "3.3.5"
  }
}
```

## Deployment

### `docker-compose.yml`
```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - LINGO_API_KEY=${LINGO_API_KEY}
      - REDIS_HOST=redis
    depends_on:
      - redis

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  demo:
    build: ./demo
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Backend Dockerfile
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
CMD ["uvicorn", "src.proxy:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Performance Targets

| Metric | Target |
|--------|--------|
| Cold translation | <500ms |
| Cached hit | <10ms |
| Cache hit rate | >90% |
| Throughput | 100+ req/s |

## Implementation Timeline

### Day 1 (4-5 hours)
- [ ] Setup project structure
- [ ] FastAPI proxy basics
- [ ] Smart detector
- [ ] Lingo SDK integration
- [ ] Test with JSONPlaceholder

### Day 2 (4-5 hours)
- [ ] Redis caching
- [ ] Batch optimization
- [ ] Config system
- [ ] Next.js demo UI

### Day 3 (3-4 hours)
- [ ] Error handling
- [ ] Performance tuning
- [ ] Docker setup
- [ ] Documentation

### Day 4 (2-3 hours)
- [ ] Final testing
- [ ] Video demo
- [ ] Deploy

## Quick Start

```bash
# Setup
git clone <repo>
cd babel-fish-gateway
echo "LINGO_API_KEY=your_key" > .env

# Run
docker-compose up

# Test
curl -H "Accept-Language: es" http://localhost:8000/posts/1

# Demo UI
open http://localhost:3000
```

## Testing

```bash
# Test basic translation
curl -H "Accept-Language: fr" http://localhost:8000/posts/1

# Test caching (should be much faster)
time curl -H "Accept-Language: fr" http://localhost:8000/posts/1

# Check cache stats
docker-compose exec redis redis-cli INFO stats
```

## Key Features

1. **Zero configuration** - Works with any JSON API
2. **Smart detection** - Auto-identifies translatable fields
3. **Aggressive caching** - Translate once, use forever
4. **Batch optimization** - Reduce API calls by 80%+
5. **Live demo** - Visual proof with split-screen UI

## Why It Wins

- **Novel:** Infrastructure-level solution, not another CRUD app
- **Practical:** Solves real problem (95% of APIs are English-only)
- **Technical:** Deep understanding of proxies, caching, optimization
- **Showcase:** Perfect use case for Lingo SDK's strengths
- **Open source:** Actual utility for developer community
