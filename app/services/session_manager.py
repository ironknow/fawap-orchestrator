"""Session management service"""
import redis
import logging
from typing import Optional, Dict, Any
from datetime import datetime

from app.config import settings
from app.utils.id_generator import generate_session_id
from app.services.docker_manager import DockerManager
from app.services.node_registry import NodeRegistry

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages face-swap sessions and node allocation"""
    
    def __init__(self, docker_manager: DockerManager, node_registry: NodeRegistry):
        """
        Initialize session manager
        
        Args:
            docker_manager: Docker manager instance
            node_registry: Node registry instance
        """
        self.docker_manager = docker_manager
        self.node_registry = node_registry
        
        # Initialize Redis for session storage
        try:
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD,
                decode_responses=True
            )
        except Exception as e:
            logger.error(f"Failed to initialize Redis for sessions: {e}")
            raise
    
    def _session_key(self, session_id: str) -> str:
        """Get Redis key for a session"""
        return f"session:{session_id}"
    
    def _sessions_set_key(self) -> str:
        """Get Redis key for the set of all sessions"""
        return "sessions:all"
    
    def start_session(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Start a new face-swap session
        
        Args:
            user_id: Optional user identifier
        
        Returns:
            Dictionary with session_id, node_id, and connection details
        """
        session_id = generate_session_id()
        
        try:
            # Find an idle node or start a new one
            node_id = self.node_registry.find_idle_node()
            
            if node_id is None:
                # Check if we can start a new node
                all_nodes = self.node_registry.get_all_nodes()
                if len(all_nodes) >= settings.MAX_NODES:
                    raise ValueError(f"Maximum number of nodes ({settings.MAX_NODES}) reached")
                
                # Start a new node
                logger.info("No idle nodes available, starting new node")
                node_result = self.docker_manager.start_node()
                node_id = node_result["node_id"]
                
                # Register the new node
                self.node_registry.register_node(
                    node_id=node_id,
                    container_id=node_result["container_id"],
                    status="starting"
                )
                
                # Wait a bit for container to be ready
                import time
                time.sleep(2)  # Simple wait, could be improved with health checks
                
                # Update status to idle (ready to accept sessions)
                self.node_registry.update_node_status(node_id, "idle")
            
            # Assign session to node
            self.node_registry.assign_session(node_id, session_id)
            
            # Store session data
            session_data = {
                "session_id": session_id,
                "node_id": node_id,
                "user_id": user_id or "",
                "status": "active",
                "created_at": datetime.now().isoformat(),
            }
            
            self.redis_client.hset(
                self._session_key(session_id),
                mapping=session_data
            )
            self.redis_client.sadd(self._sessions_set_key(), session_id)
            
            # Get node info for connection details
            node = self.node_registry.get_node(node_id)
            container_id = node.container_id if node else None
            
            # Build connection URLs
            # In a real implementation, these would be actual WebRTC endpoints
            webrtc_url = f"ws://{settings.API_HOST}:{settings.SIGNALING_WS_PORT}/webrtc/{session_id}"
            signaling_url = f"ws://{settings.API_HOST}:{settings.SIGNALING_WS_PORT}/signaling/{session_id}"
            
            logger.info(f"Started session {session_id} on node {node_id}")
            
            return {
                "session_id": session_id,
                "node_id": node_id,
                "webrtc_url": webrtc_url,
                "signaling_url": signaling_url,
                "status": "active",
            }
            
        except Exception as e:
            logger.error(f"Failed to start session: {e}")
            raise
    
    def stop_session(self, session_id: str) -> Dict[str, Any]:
        """
        Stop a session and release resources
        
        Args:
            session_id: Session identifier
        
        Returns:
            Dictionary with success status and message
        """
        try:
            # Get session data
            session_data = self.redis_client.hgetall(self._session_key(session_id))
            
            if not session_data:
                return {
                    "session_id": session_id,
                    "success": False,
                    "message": "Session not found"
                }
            
            node_id = session_data.get("node_id")
            
            if node_id:
                # Release node
                self.node_registry.release_session(node_id)
                
                # Optionally shut down idle nodes after timeout
                # This could be handled by a background task
            
            # Remove session from Redis
            self.redis_client.srem(self._sessions_set_key(), session_id)
            self.redis_client.delete(self._session_key(session_id))
            
            logger.info(f"Stopped session {session_id}")
            
            return {
                "session_id": session_id,
                "success": True,
                "message": "Session stopped successfully"
            }
            
        except Exception as e:
            logger.error(f"Failed to stop session: {e}")
            return {
                "session_id": session_id,
                "success": False,
                "message": f"Error stopping session: {str(e)}"
            }
    
    def get_session_node(self, session_id: str) -> Optional[str]:
        """
        Get the node ID for a session
        
        Args:
            session_id: Session identifier
        
        Returns:
            Node ID or None if not found
        """
        try:
            session_data = self.redis_client.hgetall(self._session_key(session_id))
            return session_data.get("node_id")
        except Exception:
            return None

