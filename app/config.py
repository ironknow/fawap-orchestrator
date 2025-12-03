"""Configuration and environment variables"""
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings
    
    All settings can be configured via environment variables or a .env file.
    Pydantic Settings automatically reads from environment variables.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"  # Ignore extra environment variables
    )
    
    # API Settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_RELOAD: bool = False
    
    # Redis Settings
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None
    
    # Docker Settings
    DOCKER_SOCKET: str = "unix:///var/run/docker.sock"  # Note: three slashes required
    GPU_NODE_IMAGE: str = "fawap-gpu-node:latest"
    GPU_NODE_PREFIX: str = "fawap-gpu-node"
    
    # Node Management
    NODE_IDLE_TIMEOUT: int = 300  # 5 minutes
    NODE_START_TIMEOUT: int = 30  # 30 seconds
    MAX_NODES: int = 10
    MIN_NODES: int = 0
    
    # WebRTC Signaling
    SIGNALING_WS_PORT: int = 8765
    
    # Logging
    LOG_LEVEL: str = "INFO"


settings = Settings()

