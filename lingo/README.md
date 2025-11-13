# 🌍 Babel Fish API Gateway

> Make ANY REST API multilingual with zero code changes

Transparent reverse proxy that automatically translates API responses using Lingo.dev's SDK based on the `Accept-Language` header.

## Quick Start

```bash
# Clone and setup
git clone <repo>
cd babel-fish-gateway

# Add your Lingo API key
cp .env.example .env
# Edit .env and add your LINGO_API_KEY

# Run with Docker
docker-compose up

# Open demo UI
open http://localhost:3000

# Test API directly
curl -H "Accept-Language: es" http://localhost:8000/posts/1
```

## How It Works

```
Client (Spanish) → Proxy → GitHub API (English) → Translate → Client (Spanish)
```

1. Client sends request with `Accept-Language: es`
2. Proxy forwards to target API (English)
3. Response is translated using Lingo SDK
4. Client receives Spanish response

## Features

- ✅ Works with ANY JSON REST API
- ✅ Smart field detection (skips IDs, emails, enums)
- ✅ Redis caching (translate once, use forever)
- ✅ Batch optimization (80%+ fewer API calls)
- ✅ 10+ languages supported
- ✅ Split-screen demo UI

## Architecture

```
├── backend/          # FastAPI proxy server
│   └── src/
│       ├── proxy.py      # Main proxy logic
│       ├── detector.py   # Smart field detection
│       └── translator.py # Lingo SDK integration
├── demo/             # Next.js demo UI
└── docker-compose.yml
```

## Development

```bash
# Backend only
cd backend
pip install -r requirements.txt
python -m src.proxy

# Frontend only
cd demo
npm install
npm run dev
```

## Testing

```bash
# Test translation
curl -H "Accept-Language: fr" http://localhost:8000/posts/1

# Check cache stats
docker-compose exec redis redis-cli INFO stats
```

## Configuration

Edit `.env` to change target API:

```bash
TARGET_API=https://api.github.com
LINGO_API_KEY=your_key
```

## License

MIT
