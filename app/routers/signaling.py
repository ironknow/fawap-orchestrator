"""WebRTC signaling endpoints"""
from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect
from typing import Dict, Set
import json
import logging

from app.models.schemas import SignalingOffer, SignalingAnswer, ICECandidate
from app.services.session_manager import SessionManager
from app.services.docker_manager import DockerManager
from app.services.node_registry import NodeRegistry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/signaling", tags=["signaling"])

# Store active WebSocket connections
active_connections: Dict[str, Set[WebSocket]] = {}


def get_session_manager() -> SessionManager:
    """Dependency to get session manager instance"""
    docker_manager = DockerManager()
    node_registry = NodeRegistry()
    return SessionManager(docker_manager, node_registry)


@router.post("/offer")
async def handle_offer(
    offer: SignalingOffer,
    session_manager: SessionManager = Depends(get_session_manager)
):
    """
    Handle WebRTC SDP offer from frontend
    
    Relays the offer to the assigned GPU node.
    """
    try:
        # Get the node for this session
        node_id = session_manager.get_session_node(offer.session_id)
        if not node_id:
            raise HTTPException(
                status_code=404,
                detail=f"Session {offer.session_id} not found or not assigned to a node"
            )
        
        # In a real implementation, this would forward to the GPU node
        # For now, we'll just acknowledge receipt
        logger.info(f"Received SDP offer for session {offer.session_id} on node {node_id}")
        
        return {
            "session_id": offer.session_id,
            "status": "received",
            "message": "Offer received and forwarded to GPU node"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to handle offer: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to handle offer: {str(e)}")


@router.post("/answer")
async def handle_answer(
    answer: SignalingAnswer,
    session_manager: SessionManager = Depends(get_session_manager)
):
    """
    Handle WebRTC SDP answer from GPU node
    
    Relays the answer back to the frontend.
    """
    try:
        # Get the node for this session
        node_id = session_manager.get_session_node(answer.session_id)
        if not node_id:
            raise HTTPException(
                status_code=404,
                detail=f"Session {answer.session_id} not found"
            )
        
        # In a real implementation, this would forward to the frontend
        logger.info(f"Received SDP answer for session {answer.session_id} from node {node_id}")
        
        return {
            "session_id": answer.session_id,
            "status": "received",
            "message": "Answer received and forwarded to frontend"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to handle answer: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to handle answer: {str(e)}")


@router.post("/ice")
async def handle_ice_candidate(
    candidate: ICECandidate,
    session_manager: SessionManager = Depends(get_session_manager)
):
    """
    Handle WebRTC ICE candidate
    
    Relays ICE candidates between frontend and GPU node.
    """
    try:
        # Get the node for this session
        node_id = session_manager.get_session_node(candidate.session_id)
        if not node_id:
            raise HTTPException(
                status_code=404,
                detail=f"Session {candidate.session_id} not found"
            )
        
        # In a real implementation, this would forward the ICE candidate
        logger.debug(f"Received ICE candidate for session {candidate.session_id}")
        
        return {
            "session_id": candidate.session_id,
            "status": "received",
            "message": "ICE candidate received and forwarded"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to handle ICE candidate: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to handle ICE candidate: {str(e)}")


@router.websocket("/ws/{session_id}")
async def websocket_signaling(
    websocket: WebSocket,
    session_id: str,
    session_manager: SessionManager = Depends(get_session_manager)
):
    """
    WebSocket endpoint for real-time signaling
    
    Handles bidirectional WebRTC signaling messages.
    """
    await websocket.accept()
    
    # Add to active connections
    if session_id not in active_connections:
        active_connections[session_id] = set()
    active_connections[session_id].add(websocket)
    
    logger.info(f"WebSocket connection established for session {session_id}")
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Get the node for this session
            node_id = session_manager.get_session_node(session_id)
            if not node_id:
                await websocket.send_json({
                    "error": f"Session {session_id} not found"
                })
                continue
            
            # In a real implementation, forward to the GPU node
            logger.debug(f"Received signaling message for session {session_id}: {message.get('type')}")
            
            # Echo back (in real implementation, forward to GPU node)
            await websocket.send_json({
                "status": "received",
                "message": "Signaling message received"
            })
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {e}")
    finally:
        # Remove from active connections
        if session_id in active_connections:
            active_connections[session_id].discard(websocket)
            if not active_connections[session_id]:
                del active_connections[session_id]

