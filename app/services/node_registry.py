"""Redis-based node registry for tracking GPU nodes"""
import redis
import json
import logging
from typing import Optional, Dict, List, Any
from datetime import datetime

from app.config import settings
from app.models.schemas import NodeInfo

logger = logging.getLogger(__name__)


class NodeRegistry:
    """Manages GPU node state in Redis"""
    
    def __init__(self):
        """Initialize Redis connection"""
        try:
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD,
                decode_responses=True
            )
            self.redis_client.ping()  # Test connection
            logger.info("Redis client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Redis client: {e}")
            raise
    
    def _node_key(self, node_id: str) -> str:
        """Get Redis key for a node"""
        return f"node:{node_id}"
    
    def _nodes_set_key(self) -> str:
        """Get Redis key for the set of all nodes"""
        return "nodes:all"
    
    def register_node(
        self,
        node_id: str,
        container_id: str,
        status: str = "starting"
    ) -> None:
        """
        Register a new node in the registry
        
        Args:
            node_id: Node identifier
            container_id: Docker container ID
            status: Initial status (default: "starting")
        """
        node_data = {
            "node_id": node_id,
            "container_id": container_id,
            "status": status,
            "created_at": datetime.now().isoformat(),
            "last_activity": None,
            "session_id": None,
        }
        
        try:
            # Store node data
            self.redis_client.hset(
                self._node_key(node_id),
                mapping=node_data
            )
            
            # Add to nodes set
            self.redis_client.sadd(self._nodes_set_key(), node_id)
            
            logger.info(f"Registered node: {node_id}")
        except Exception as e:
            logger.error(f"Failed to register node: {e}")
            raise
    
    def update_node_status(self, node_id: str, status: str) -> None:
        """
        Update node status
        
        Args:
            node_id: Node identifier
            status: New status (idle, busy, starting, error)
        """
        try:
            self.redis_client.hset(
                self._node_key(node_id),
                "status",
                status
            )
            self._update_activity(node_id)
            logger.debug(f"Updated node {node_id} status to {status}")
        except Exception as e:
            logger.error(f"Failed to update node status: {e}")
            raise
    
    def assign_session(self, node_id: str, session_id: str) -> None:
        """
        Assign a session to a node
        
        Args:
            node_id: Node identifier
            session_id: Session identifier
        """
        try:
            self.redis_client.hset(
                self._node_key(node_id),
                mapping={
                    "session_id": session_id,
                    "status": "busy",
                }
            )
            self._update_activity(node_id)
            logger.info(f"Assigned session {session_id} to node {node_id}")
        except Exception as e:
            logger.error(f"Failed to assign session: {e}")
            raise
    
    def release_session(self, node_id: str) -> None:
        """
        Release a session from a node
        
        Args:
            node_id: Node identifier
        """
        try:
            self.redis_client.hset(
                self._node_key(node_id),
                mapping={
                    "session_id": None,
                    "status": "idle",
                }
            )
            self._update_activity(node_id)
            logger.info(f"Released session from node {node_id}")
        except Exception as e:
            logger.error(f"Failed to release session: {e}")
            raise
    
    def get_node(self, node_id: str) -> Optional[NodeInfo]:
        """
        Get node information
        
        Args:
            node_id: Node identifier
        
        Returns:
            NodeInfo or None if not found
        """
        try:
            data = self.redis_client.hgetall(self._node_key(node_id))
            if not data:
                return None
            
            return NodeInfo(
                node_id=data["node_id"],
                status=data.get("status", "unknown"),
                container_id=data.get("container_id"),
                created_at=datetime.fromisoformat(data["created_at"]),
                last_activity=datetime.fromisoformat(data["last_activity"]) if data.get("last_activity") else None,
                session_id=data.get("session_id") if data.get("session_id") else None,
            )
        except Exception as e:
            logger.error(f"Failed to get node: {e}")
            return None
    
    def get_all_nodes(self) -> List[NodeInfo]:
        """
        Get all registered nodes
        
        Returns:
            List of NodeInfo objects
        """
        nodes = []
        try:
            node_ids = self.redis_client.smembers(self._nodes_set_key())
            for node_id in node_ids:
                node = self.get_node(node_id)
                if node:
                    nodes.append(node)
        except Exception as e:
            logger.error(f"Failed to get all nodes: {e}")
        
        return nodes
    
    def find_idle_node(self) -> Optional[str]:
        """
        Find an idle node
        
        Returns:
            Node ID if found, None otherwise
        """
        try:
            node_ids = self.redis_client.smembers(self._nodes_set_key())
            for node_id in node_ids:
                data = self.redis_client.hgetall(self._node_key(node_id))
                if data.get("status") == "idle":
                    return node_id
        except Exception as e:
            logger.error(f"Failed to find idle node: {e}")
        
        return None
    
    def remove_node(self, node_id: str) -> None:
        """
        Remove a node from the registry
        
        Args:
            node_id: Node identifier
        """
        try:
            # Remove from set
            self.redis_client.srem(self._nodes_set_key(), node_id)
            
            # Delete node data
            self.redis_client.delete(self._node_key(node_id))
            
            logger.info(f"Removed node from registry: {node_id}")
        except Exception as e:
            logger.error(f"Failed to remove node: {e}")
    
    def _update_activity(self, node_id: str) -> None:
        """Update last activity timestamp"""
        try:
            self.redis_client.hset(
                self._node_key(node_id),
                "last_activity",
                datetime.now().isoformat()
            )
        except Exception as e:
            logger.error(f"Failed to update activity: {e}")
    
    def is_healthy(self) -> bool:
        """
        Check if Redis is accessible
        
        Returns:
            True if Redis is accessible
        """
        try:
            self.redis_client.ping()
            return True
        except Exception:
            return False

