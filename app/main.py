"""FastAPI entry point for Orchestrator API"""
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

from app.config import settings
from app.models.schemas import HealthResponse
from app.routers import sessions_router, nodes_router, signaling_router
from app.services.docker_manager import DockerManager
from app.services.node_registry import NodeRegistry

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="FAWAP Orchestrator API",
    description="Central controller for real-time face-swapping platform",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(sessions_router)
app.include_router(nodes_router)
app.include_router(signaling_router)


@app.get("/", tags=["root"])
async def root():
    """Root endpoint"""
    return {
        "service": "FAWAP Orchestrator API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check():
    """
    Health check endpoint
    
    Checks the health of:
    - Orchestrator service
    - Redis connection
    - Docker connection
    """
    health_status = {
        "orchestrator": True,
        "redis": False,
        "docker": False,
    }
    
    # Check Redis
    try:
        node_registry = NodeRegistry()
        health_status["redis"] = node_registry.is_healthy()
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        health_status["redis"] = False
    
    # Check Docker
    try:
        docker_manager = DockerManager()
        health_status["docker"] = docker_manager.is_healthy()
    except Exception as e:
        logger.error(f"Docker health check failed: {e}")
        health_status["docker"] = False
    
    # Overall status
    overall_status = "healthy" if all(health_status.values()) else "degraded"
    if not health_status["orchestrator"]:
        overall_status = "unhealthy"
    
    return HealthResponse(
        status=overall_status,
        orchestrator=health_status["orchestrator"],
        redis=health_status["redis"],
        docker=health_status["docker"],
        timestamp=datetime.now()
    )


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting FAWAP Orchestrator API...")
    
    # Test connections
    try:
        node_registry = NodeRegistry()
        if node_registry.is_healthy():
            logger.info("✓ Redis connection established")
        else:
            logger.warning("✗ Redis connection failed")
    except Exception as e:
        logger.error(f"✗ Redis initialization failed: {e}")
    
    try:
        docker_manager = DockerManager()
        if docker_manager.is_healthy():
            logger.info("✓ Docker connection established")
        else:
            logger.warning("✗ Docker connection failed")
    except Exception as e:
        logger.error(f"✗ Docker initialization failed: {e}")
    
    logger.info("FAWAP Orchestrator API started successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down FAWAP Orchestrator API...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_RELOAD,
    )

