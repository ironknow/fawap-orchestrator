"""Request and response schemas"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class SessionStartRequest(BaseModel):
    """Request to start a face-swap session"""
    user_id: Optional[str] = Field(None, description="Optional user identifier")


class SessionStartResponse(BaseModel):
    """Response when starting a session"""
    session_id: str = Field(..., description="Unique session identifier")
    node_id: str = Field(..., description="GPU node assigned to this session")
    webrtc_url: str = Field(..., description="WebRTC endpoint URL")
    signaling_url: str = Field(..., description="WebRTC signaling endpoint URL")
    status: str = Field("active", description="Session status")


class SessionStopRequest(BaseModel):
    """Request to stop a session"""
    session_id: str = Field(..., description="Session identifier to stop")


class SessionStopResponse(BaseModel):
    """Response when stopping a session"""
    session_id: str = Field(..., description="Stopped session identifier")
    success: bool = Field(..., description="Whether the stop was successful")
    message: Optional[str] = Field(None, description="Optional status message")


class NodeInfo(BaseModel):
    """Information about a GPU node"""
    node_id: str = Field(..., description="Unique node identifier")
    status: str = Field(..., description="Node status: idle, busy, starting, error")
    container_id: Optional[str] = Field(None, description="Docker container ID")
    created_at: datetime = Field(..., description="When the node was created")
    last_activity: Optional[datetime] = Field(None, description="Last activity timestamp")
    session_id: Optional[str] = Field(None, description="Current session ID if busy")


class NodeListResponse(BaseModel):
    """Response listing all nodes"""
    nodes: list[NodeInfo] = Field(..., description="List of all GPU nodes")
    total: int = Field(..., description="Total number of nodes")
    idle: int = Field(..., description="Number of idle nodes")
    busy: int = Field(..., description="Number of busy nodes")


class NodeStartResponse(BaseModel):
    """Response when starting a node"""
    node_id: str = Field(..., description="Started node identifier")
    container_id: str = Field(..., description="Docker container ID")
    status: str = Field(..., description="Node status")
    message: str = Field(..., description="Status message")


class NodeStopResponse(BaseModel):
    """Response when stopping a node"""
    node_id: str = Field(..., description="Stopped node identifier")
    success: bool = Field(..., description="Whether the stop was successful")
    message: str = Field(..., description="Status message")


class SignalingOffer(BaseModel):
    """WebRTC SDP offer"""
    session_id: str = Field(..., description="Session identifier")
    sdp: str = Field(..., description="SDP offer string")
    type: str = Field("offer", description="SDP type")


class SignalingAnswer(BaseModel):
    """WebRTC SDP answer"""
    session_id: str = Field(..., description="Session identifier")
    sdp: str = Field(..., description="SDP answer string")
    type: str = Field("answer", description="SDP type")


class ICECandidate(BaseModel):
    """WebRTC ICE candidate"""
    session_id: str = Field(..., description="Session identifier")
    candidate: str = Field(..., description="ICE candidate string")
    sdp_mid: Optional[str] = Field(None, description="SDP media stream identification")
    sdp_mline_index: Optional[int] = Field(None, description="SDP media line index")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Overall health status")
    orchestrator: bool = Field(..., description="Orchestrator service health")
    redis: bool = Field(..., description="Redis connection health")
    docker: bool = Field(..., description="Docker connection health")
    timestamp: datetime = Field(default_factory=datetime.now, description="Health check timestamp")

