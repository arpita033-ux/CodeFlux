"""
Custom exceptions for the application
"""


class SentinelException(Exception):
    """Base exception for Sentinel X Omega"""
    pass


class ModelNotFoundError(SentinelException):
    """Raised when a model is not found"""
    pass


class ModelLoadError(SentinelException):
    """Raised when a model fails to load"""
    pass


class AgentNotFoundError(SentinelException):
    """Raised when an agent is not found"""
    pass


class AgentExecutionError(SentinelException):
    """Raised when agent execution fails"""
    pass


class DatabaseError(SentinelException):
    """Raised when database operations fail"""
    pass


class ValidationError(SentinelException):
    """Raised when input validation fails"""
    pass


class ConfigurationError(SentinelException):
    """Raised when configuration is invalid"""
    pass
