from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from httpx import AsyncClient
import os
import sys
from dotenv import load_dotenv

# Add src directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from translator import translate_object

load_dotenv()

app = FastAPI(title="Babel Fish API Gateway")

# CORS for demo UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = AsyncClient(
    timeout=30.0,
    follow_redirects=True,
    verify=False  # For development, remove in production
)

# Default target API
TARGET_API = os.getenv("TARGET_API", "https://jsonplaceholder.typicode.com")


@app.get("/")
async def root():
    return {
        "name": "Babel Fish API Gateway",
        "version": "1.0.0",
        "description": "Transparent multilingual proxy for any REST API"
    }


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_request(request: Request, path: str):
    """
    Proxy requests to target API and translate responses
    """
    target_url = f"{TARGET_API}/{path}"

    # Get query params
    query_string = str(request.query_params)
    if query_string:
        target_url = f"{target_url}?{query_string}"

    # Forward request
    try:
        # Build clean headers (exclude problematic ones)
        forward_headers = {
            k: v for k, v in request.headers.items()
            if k.lower() not in [
                "host", "connection", "content-length",
                "accept-encoding", "origin", "referer"
            ]
        }

        response = await client.request(
            method=request.method,
            url=target_url,
            headers=forward_headers,
            content=await request.body() if request.method != "GET" else None
        )

        # Check if JSON response
        content_type = response.headers.get("content-type", "")

        if "application/json" in content_type:
            try:
                data = response.json()
            except Exception as json_err:
                return {
                    "error": f"Failed to parse JSON: {json_err}",
                    "target_url": target_url,
                    "response_text": response.text[:500]
                }

            # Get target language from Accept-Language header
            accept_lang = request.headers.get("accept-language", "en")
            target_lang = accept_lang.split(",")[0].split("-")[0].strip()

            # Translate if not English
            if target_lang != "en":
                data = await translate_object(data, target_lang)

            return data

        # Return non-JSON as-is
        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=dict(response.headers)
        )

    except Exception as e:
        import traceback
        return {
            "error": str(e),
            "target_url": target_url,
            "traceback": traceback.format_exc()
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
