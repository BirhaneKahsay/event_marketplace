from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.api.v1.router import api_router
from app.config import get_settings
from app.core.middleware import SecurityHeadersMiddleware

settings = get_settings()

app = FastAPI(
    title="Event Marketplace API",
    version="1.0.0",
    docs_url="/api/v1/docs" if settings.environment != "production" else None,
    redoc_url=None,
)

# Rejects requests with a forged Host header before they reach routing —
# relevant because Host sometimes leaks into cache keys or absolute-URL
# generation.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["app.example.com", "localhost"])

app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://app.example.com"],
    allow_credentials=True,  # required for the refresh-token cookie
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(api_router)


@app.get("/api/v1/health", tags=["system"])
def health_check():
    return {"status": "ok"}
