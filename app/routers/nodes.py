"""GPU node management endpoints"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional

from app.models.schemas import (
    NodeListResponse,
    NodeStartResponse,
    NodeStopResponse,
    NodeInfo,
)
from app.services.docker_manager import DockerManager
from app.services.node_registry import NodeRegistry

router = APIRouter(prefix="/nodes", tags=["nodes"])


def get_docker_manager() -> DockerManager:
    """Dependency to get Docker manager instance"""
    return DockerManager()


def get_node_registry() -> NodeRegistry:
    """Dependency to get node registry instance"""
    return NodeRegistry()


@router.post("/start", response_model=NodeStartResponse)
async def start_node(
    docker_manager: DockerManager = Depends(get_docker_manager),
    node_registry: NodeRegistry = Depends(get_node_registry)
):
    """
    Manually start a GPU node
    
    Creates a new Docker container for a GPU node.
    """
    try:
        # Check max nodes limit
        all_nodes = node_registry.get_all_nodes()
        from app.config import settings
        if len(all_nodes) >= settings.MAX_NODES:
            raise HTTPException(
                status_code=400,
                detail=f"Maximum number of nodes ({settings.MAX_NODES}) reached"
            )
        
        # Start node
        result = docker_manager.start_node()
        
        # Register in registry
        node_registry.register_node(
            node_id=result["node_id"],
            container_id=result["container_id"],
            status=result["status"]
        )
        
        return NodeStartResponse(
            node_id=result["node_id"],
            container_id=result["container_id"],
            status=result["status"],
            message=result.get("message", "Node started successfully")
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Docker service unavailable: {str(e)}. Please ensure Docker daemon is running."
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start node: {str(e)}")


@router.post("/stop/{node_id}", response_model=NodeStopResponse)
async def stop_node(
    node_id: str,
    docker_manager: DockerManager = Depends(get_docker_manager),
    node_registry: NodeRegistry = Depends(get_node_registry)
):
    """
    Stop a GPU node
    
    Stops the Docker container and removes it from the registry.
    """
    try:
        # Check if node exists
        node = node_registry.get_node(node_id)
        if not node:
            raise HTTPException(status_code=404, detail=f"Node {node_id} not found")
        
        # Stop container
        success = docker_manager.stop_node(node_id)
        
        if success:
            # Remove from registry
            node_registry.remove_node(node_id)
            return NodeStopResponse(
                node_id=node_id,
                success=True,
                message="Node stopped successfully"
            )
        else:
            return NodeStopResponse(
                node_id=node_id,
                success=False,
                message="Failed to stop node container"
            )
    except RuntimeError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Docker service unavailable: {str(e)}. Please ensure Docker daemon is running."
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop node: {str(e)}")


@router.get("", response_model=NodeListResponse)
async def list_nodes(
    node_registry: NodeRegistry = Depends(get_node_registry)
):
    """
    List all GPU nodes and their status
    
    Returns information about all registered nodes.
    """
    try:
        nodes = node_registry.get_all_nodes()
        
        idle_count = sum(1 for node in nodes if node.status == "idle")
        busy_count = sum(1 for node in nodes if node.status == "busy")
        
        return NodeListResponse(
            nodes=nodes,
            total=len(nodes),
            idle=idle_count,
            busy=busy_count
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list nodes: {str(e)}")


@router.get("/{node_id}", response_model=NodeInfo)
async def get_node(
    node_id: str,
    node_registry: NodeRegistry = Depends(get_node_registry)
):
    """
    Get information about a specific node
    """
    node = node_registry.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail=f"Node {node_id} not found")
    return node

