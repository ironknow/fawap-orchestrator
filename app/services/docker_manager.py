"""Docker container management for GPU nodes"""
import docker
import logging
import os
from typing import Optional, Dict, Any
from datetime import datetime

from app.config import settings
from app.utils.id_generator import generate_node_id

logger = logging.getLogger(__name__)


class DockerManager:
    """Manages Docker containers for GPU nodes"""
    
    def __init__(self):
        """Initialize Docker client"""
        self.client: Optional[docker.DockerClient] = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Docker client with proper socket configuration"""
        try:
            # Get Docker socket from environment or config
            docker_host = os.getenv("DOCKER_HOST")
            docker_socket = settings.DOCKER_SOCKET
            
            # Validate and fix DOCKER_HOST if set
            if docker_host:
                # Check if DOCKER_HOST has invalid scheme (like "http+docker://")
                if "+" in docker_host or not docker_host.startswith(("unix://", "tcp://", "http://", "https://")):
                    logger.warning(f"Invalid DOCKER_HOST format: {docker_host}, ignoring and using socket path")
                    docker_host = None
                elif docker_host.startswith("unix://") and not docker_host.startswith("unix:///"):
                    # Fix unix://path to unix:///path (three slashes)
                    path = docker_host.replace("unix://", "")
                    docker_host = f"unix:///{path.lstrip('/')}"
            
            # Determine base_url
            if docker_host:
                base_url = docker_host
            elif docker_socket.startswith("unix://"):
                # Fix unix://path to unix:///path (three slashes required)
                if docker_socket.startswith("unix:///"):
                    base_url = docker_socket
                else:
                    # Fix missing third slash: unix://path -> unix:///path
                    path = docker_socket.replace("unix://", "")
                    base_url = f"unix:///{path.lstrip('/')}"
            elif docker_socket.startswith("/"):
                # Absolute path: /var/run/docker.sock -> unix:///var/run/docker.sock
                base_url = f"unix://{docker_socket}"
            else:
                # Relative path or just filename
                base_url = f"unix:///{docker_socket.lstrip('/')}"
            
            # Temporarily unset DOCKER_HOST to avoid interference
            # Some systems may have invalid DOCKER_HOST set
            original_docker_host = os.environ.pop("DOCKER_HOST", None)
            try:
                # Initialize client with explicit base_url
                self.client = docker.DockerClient(base_url=base_url)
                self.client.ping()  # Test connection
                logger.info(f"Docker client initialized successfully (base_url: {base_url})")
            finally:
                # Restore original DOCKER_HOST if it was set
                if original_docker_host is not None:
                    os.environ["DOCKER_HOST"] = original_docker_host
                    
        except docker.errors.DockerException as e:
            logger.error(f"Failed to initialize Docker client: {e}")
            self.client = None
            # Don't raise - allow app to start even if Docker is unavailable
            # The health check will report this
        except Exception as e:
            logger.error(f"Unexpected error initializing Docker client: {e}")
            self.client = None
    
    def _ensure_client(self):
        """Ensure Docker client is initialized"""
        if self.client is None:
            self._initialize_client()
            if self.client is None:
                raise RuntimeError("Docker client is not available. Please check Docker daemon is running.")
    
    def start_node(self, node_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Start a new GPU node container
        
        Args:
            node_id: Optional node ID, will generate if not provided
        
        Returns:
            Dictionary with node_id, container_id, and status
        """
        self._ensure_client()
        
        if node_id is None:
            node_id = generate_node_id()
        
        container_name = f"{settings.GPU_NODE_PREFIX}-{node_id}"
        
        try:
            # Check if container already exists
            try:
                existing = self.client.containers.get(container_name)
                if existing.status == "running":
                    logger.warning(f"Container {container_name} already running")
                    return {
                        "node_id": node_id,
                        "container_id": existing.id,
                        "status": "running",
                        "message": "Container already running"
                    }
            except docker.errors.NotFound:
                pass
            
            # Container configuration
            container_config = {
                "image": settings.GPU_NODE_IMAGE,
                "name": container_name,
                "detach": True,
                "restart_policy": {"Name": "unless-stopped"},
                "environment": {
                    "NODE_ID": node_id,
                    "ORCHESTRATOR_URL": f"http://{settings.API_HOST}:{settings.API_PORT}",
                },
                "network_mode": "bridge",
            }
            
            # Add GPU support if available
            try:
                # Check for NVIDIA runtime
                if self._has_nvidia_runtime():
                    container_config["runtime"] = "nvidia"
                    container_config["device_requests"] = [
                        docker.types.DeviceRequest(count=-1, capabilities=[["gpu"]])
                    ]
            except Exception as e:
                logger.warning(f"GPU support not available: {e}")
            
            # Create and start container
            container = self.client.containers.run(**container_config)
            
            logger.info(f"Started GPU node container: {container_name} ({container.id})")
            
            return {
                "node_id": node_id,
                "container_id": container.id,
                "status": "starting",
                "message": "Container started successfully"
            }
            
        except docker.errors.ImageNotFound:
            logger.error(f"Docker image not found: {settings.GPU_NODE_IMAGE}")
            raise ValueError(f"GPU node image '{settings.GPU_NODE_IMAGE}' not found")
        except Exception as e:
            logger.error(f"Failed to start container: {e}")
            raise
    
    def stop_node(self, node_id: str) -> bool:
        """
        Stop a GPU node container
        
        Args:
            node_id: Node identifier
        
        Returns:
            True if successful, False otherwise
        """
        self._ensure_client()
        container_name = f"{settings.GPU_NODE_PREFIX}-{node_id}"
        
        try:
            container = self.client.containers.get(container_name)
            container.stop(timeout=10)
            logger.info(f"Stopped container: {container_name}")
            return True
        except docker.errors.NotFound:
            logger.warning(f"Container not found: {container_name}")
            return False
        except Exception as e:
            logger.error(f"Failed to stop container: {e}")
            return False
    
    def remove_node(self, node_id: str) -> bool:
        """
        Remove a GPU node container
        
        Args:
            node_id: Node identifier
        
        Returns:
            True if successful, False otherwise
        """
        self._ensure_client()
        container_name = f"{settings.GPU_NODE_PREFIX}-{node_id}"
        
        try:
            container = self.client.containers.get(container_name)
            container.remove(force=True)
            logger.info(f"Removed container: {container_name}")
            return True
        except docker.errors.NotFound:
            logger.warning(f"Container not found: {container_name}")
            return False
        except Exception as e:
            logger.error(f"Failed to remove container: {e}")
            return False
    
    def get_container_status(self, node_id: str) -> Optional[str]:
        """
        Get container status
        
        Args:
            node_id: Node identifier
        
        Returns:
            Container status or None if not found
        """
        if self.client is None:
            return None
        
        container_name = f"{settings.GPU_NODE_PREFIX}-{node_id}"
        
        try:
            container = self.client.containers.get(container_name)
            return container.status
        except docker.errors.NotFound:
            return None
        except Exception as e:
            logger.error(f"Failed to get container status: {e}")
            return None
    
    def is_healthy(self) -> bool:
        """
        Check if Docker daemon is accessible
        
        Returns:
            True if Docker is accessible
        """
        if self.client is None:
            # Try to initialize if not already done
            try:
                self._initialize_client()
            except Exception:
                pass
        
        if self.client is None:
            return False
        
        try:
            self.client.ping()
            return True
        except Exception:
            return False
    
    def _has_nvidia_runtime(self) -> bool:
        """Check if NVIDIA runtime is available"""
        if self.client is None:
            return False
        try:
            info = self.client.info()
            runtimes = info.get("Runtimes", {})
            return "nvidia" in runtimes or "nvidia-container-runtime" in runtimes
        except Exception:
            return False

