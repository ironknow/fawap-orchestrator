"""ID generation utilities"""
import uuid
import string
import random


def generate_id(prefix: str = "", length: int = 8) -> str:
    """
    Generate a unique identifier
    
    Args:
        prefix: Optional prefix for the ID
        length: Length of random suffix (default 8)
    
    Returns:
        Unique identifier string
    """
    random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))
    if prefix:
        return f"{prefix}-{random_suffix}"
    return random_suffix


def generate_session_id() -> str:
    """Generate a unique session ID"""
    return f"session-{uuid.uuid4().hex[:12]}"


def generate_node_id() -> str:
    """Generate a unique node ID"""
    return f"node-{uuid.uuid4().hex[:12]}"

