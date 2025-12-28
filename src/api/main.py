"""FastAPI application for YouTube Knowledge Base.

Provides REST API endpoints for searching, retrieving nuggets, generating digests,
and webhook integrations.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import time
from typing import Dict, Any

from src.api.middleware import RateLimitMiddleware
from src.api.routes import search, nuggets, digest, webhooks, claims, trends, niches

# Initialize FastAPI app
app = FastAPI(
    title="YouTube Knowledge Base API",
    description="Extract and search insights from YouTube transcripts",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
        return {"status": "unhealthy", "database": str(e)}


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """Handle 404 errors."""
    return JSONResponse(
        status_code=404,
        content={"error": "Not found", "path": str(request.url)}
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    """Handle 500 errors."""
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)}
    )
