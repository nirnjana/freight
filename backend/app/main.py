import logging
import uuid
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from asgi_correlation_id import CorrelationIdMiddleware, correlation_id
from .api import auth, shipments, stream
from .core.logging import setup_logging
from .db.database import DatabaseSingleton, Base

# Setup foundational structured logging tailored for Loki
logger = setup_logging()

app = FastAPI(title="FreightSentinel API", description="Enterprise AI Logistics Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inject X-Request-ID for tracing across FastAPI & Workers
app.add_middleware(CorrelationIdMiddleware)

# Initialize Database on startup
@app.on_event("startup")
def startup_db():
    """Initialize database tables on startup"""
    try:
        db_singleton = DatabaseSingleton()
        # Create all tables defined in Base
        Base.metadata.create_all(bind=db_singleton.engine)
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

# Global Exception Handler targeting proper structure & Loki ingestion
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    error_msg = f"Unhandled Exception: {str(exc)}"
    logger.error(error_msg, exc_info=True, extra={"path": request.url.path})
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "trace_id": correlation_id.get()}
    )

# Include Routers
app.include_router(auth.router)
app.include_router(shipments.router)
app.include_router(stream.router)

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "FreightSentinel Backend", "queue_workers": "ready"}
