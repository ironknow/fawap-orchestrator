"""Timer utilities"""
import time
from typing import Optional


class Timer:
    """Simple timer for tracking elapsed time"""
    
    def __init__(self):
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
    
    def start(self) -> None:
        """Start the timer"""
        self.start_time = time.time()
        self.end_time = None
    
    def stop(self) -> float:
        """
        Stop the timer and return elapsed time
        
        Returns:
            Elapsed time in seconds
        """
        if self.start_time is None:
            raise ValueError("Timer not started")
        self.end_time = time.time()
        return self.elapsed()
    
    def elapsed(self) -> float:
        """
        Get elapsed time without stopping
        
        Returns:
            Elapsed time in seconds
        """
        if self.start_time is None:
            return 0.0
        end = self.end_time if self.end_time else time.time()
        return end - self.start_time
    
    def reset(self) -> None:
        """Reset the timer"""
        self.start_time = None
        self.end_time = None

