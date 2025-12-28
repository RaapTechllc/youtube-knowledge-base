"""FastAPI application for YouTube Knowledge Base.

Provides REST API endpoints for searching, retrieving nuggets, generating digests,
and webhook integrations.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import time
import os
import logging
from typing import Dict, Any

from src.api.middleware import RateLimitMiddleware
from src.api.routes import search, nuggets, digest, webhooks, claims, trends, niches

logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="YouTube Knowledge Base API",
    description="Extract and search insights from YouTube transcripts",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS origins from environment
def get_cors_origins() -> list:
    """Get allowed CORS origins from environment or use secure defaults."""
    env_origins = os.getenv("CORS_ORIGINS", "")
    if env_origins:
        # Parse comma-separated origins
        return [origin.strip() for origin in env_origins.split(",") if origin.strip()]
    else:
        # Default: only allow same-origin in production
        # For development, you can set CORS_ORIGINS=http://localhost:3000,http://localhost:8080
        return []

# CORS middleware with security-first configuration
cors_origins = get_cors_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins if cors_origins else ["*"],  # Restrict in production via CORS_ORIGINS
    allow_credentials=False,  # Disabled for security with wildcard origins
    allow_methods=["GET", "POST", "PUT", "DELETE"],  # Explicit methods only
    allow_headers=["Content-Type", "X-API-Key"],  # Explicit headers only
    max_age=3600,  # Cache preflight requests for 1 hour
)

# Log CORS configuration at startup
if cors_origins:
    logger.info(f"CORS enabled for origins: {cors_origins}")
else:
    logger.warning("CORS allowing all origins (*). Set CORS_ORIGINS in .env for production.")

# Rate limiting middleware
app.add_middleware(RateLimitMiddleware)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add processing time to response headers."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Include routers
app.include_router(search.router, prefix="/api", tags=["search"])
app.include_router(nuggets.router, prefix="/api", tags=["nuggets"])
app.include_router(digest.router, prefix="/api", tags=["digest"])
app.include_router(claims.router, prefix="/api", tags=["claims"])
app.include_router(trends.router, prefix="/api", tags=["trends"])
app.include_router(niches.router, prefix="/api", tags=["niches"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["webhooks"])


# Root endpoint
@app.get("/")
async def root() -> Dict[str, Any]:
    """API root endpoint."""
    return {
        "name": "YouTube Knowledge Base API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "search": "/api/search",
            "nuggets": "/api/nuggets",
            "digest": "/api/digest",
            "claims": "/api/claims",
            "trends": "/api/trends",
            "niches": "/api/niches",
            "webhooks": "/api/webhooks",
        }
    }


# Health check
@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    from src.db import get_client

    try:
        # Test database connection
        supabase = get_client()
        supabase.table('niches').select('count').limit(1).execute()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        return {"status": "unhealthy", "database": "connection_failed"}


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """Handle 404 errors."""
    logger.warning(f"404 Not Found: {request.method} {request.url.path}")
    return JSONResponse(
        status_code=404,
        content={
            "error": "Not found",
            "path": request.url.path,
            "message": "The requested resource was not found"
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    """Handle 500 errors without leaking implementation details."""
    # Log the full error for debugging
    logger.error(f"Internal server error: {exc}", exc_info=True)

    # Return generic error message to client (don't expose internals)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred. Please try again later."
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for uncaught exceptions."""
    # Log the full error
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    # Return generic error (don't leak stack traces or db errors to clients)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred. Please contact support if this persists."
        }
    )
