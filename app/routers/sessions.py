"""Session management endpoints"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional

from app.models.schemas import (
    SessionStartRequest,
    SessionStartResponse,
    SessionStopRequest,
    SessionStopResponse,
)
from app.services.session_manager import SessionManager
from app.services.docker_manager import DockerManager
from app.services.node_registry import NodeRegistry

router = APIRouter(prefix="/session", tags=["sessions"])


def get_session_manager() -> SessionManager:
    """Dependency to get session manager instance"""
    docker_manager = DockerManager()
    node_registry = NodeRegistry()
    return SessionManager(docker_manager, node_registry)


@router.post("/start", response_model=SessionStartResponse)
async def start_session(
    request: SessionStartRequest,
    session_manager: SessionManager = Depends(get_session_manager)
):
    """
    Start a new face-swap session
    
    Allocates a GPU node and returns connection details for WebRTC.
    """
    try:
        result = session_manager.start_session(user_id=request.user_id)
        return SessionStartResponse(**result)
    except RuntimeError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Docker service unavailable: {str(e)}. Please ensure Docker daemon is running."
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start session: {str(e)}")


@router.post("/stop", response_model=SessionStopResponse)
async def stop_session(
    request: SessionStopRequest,
    session_manager: SessionManager = Depends(get_session_manager)
):
    """
    Stop a face-swap session
    
    Releases the GPU node and frees resources.
    """
    result = session_manager.stop_session(request.session_id)
    return SessionStopResponse(**result)

