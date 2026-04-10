"""
Network blocking utilities for offline mode
"""

import socket
import logging
from typing import Optional
from app.config import Config

logger = logging.getLogger(__name__)


class NetworkBlocker:
    """Block network calls in offline mode"""
    
    _original_socket_connect = None
    _original_socket_getaddrinfo = None
    _is_blocked = False
    
    @classmethod
    def block_network(cls):
        """Block all network calls"""
        if cls._is_blocked:
            return
        
        if not Config.is_offline():
            logger.info("Online mode: Network calls allowed")
            return
        
        logger.warning("🔒 Offline mode: Blocking all network calls")
        
        # Store original functions
        cls._original_socket_connect = socket.socket.connect
        cls._original_socket_getaddrinfo = socket.getaddrinfo
        
        # Override socket.connect
        def blocked_connect(*args, **kwargs):
            raise ConnectionError("Network calls are disabled in offline mode")
        
        # Override socket.getaddrinfo
        def blocked_getaddrinfo(*args, **kwargs):
            raise ConnectionError("Network calls are disabled in offline mode")
        
        socket.socket.connect = blocked_connect
        socket.getaddrinfo = blocked_getaddrinfo
        
        cls._is_blocked = True
        logger.info("✅ Network calls blocked successfully")
    
    @classmethod
    def unblock_network(cls):
        """Restore network calls"""
        if not cls._is_blocked:
            return
        
        if cls._original_socket_connect:
            socket.socket.connect = cls._original_socket_connect
        
        if cls._original_socket_getaddrinfo:
            socket.getaddrinfo = cls._original_socket_getaddrinfo
        
        cls._is_blocked = False
        logger.info("✅ Network calls restored")
    
    @classmethod
    def is_blocked(cls) -> bool:
        """Check if network is blocked"""
        return cls._is_blocked


def enforce_offline_mode():
    """
    Enforce offline mode by blocking network calls
    Call this at application startup
    """
    if Config.is_offline():
        NetworkBlocker.block_network()
        logger.info("🔒 Offline mode enforced - all network calls blocked")
    else:
        logger.info("🌐 Online mode - network calls allowed")
