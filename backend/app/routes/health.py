"""
Health check routes
"""

from fastapi import APIRouter, Depends
from typing import Dict, Any
import psutil
import time

from app.services.database_service import DatabaseService

health_router = APIRouter()


@health_router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "service": "sentinel_x_omega",
        "version": "1.0.0"
    }


@health_router.get("/health/detailed")
async def detailed_health_check(db: DatabaseService = Depends(DatabaseService)) -> Dict[str, Any]:
    """Detailed health check with system metrics"""
    try:
        # System metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Database health
        db_status = await db.health_check()
        
        return {
            "status": "healthy",
            "timestamp": time.time(),
            "service": "sentinel_x_omega",
            "version": "1.0.0",
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3)
            },
            "database": db_status
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": time.time(),
            "service": "sentinel_x_omega",
            "error": str(e)
        }
