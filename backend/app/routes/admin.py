"""
Admin routes for dashboard and management with RBAC enforcement
"""

from fastapi import APIRouter, HTTPException, Depends, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import logging

from app.models.admin import (
    UserListItem, UserListResponse, PendingAnalyzersResponse,
    ApprovalActionRequest, ApprovalActionResponse,
    ActivityLogsResponse, DetectionHistoryResponse, SecurityLogsResponse,
    AdminDashboardResponse, AdminDashboardStats,
    LogActionType, SecurityEventType
)
from app.services.admin_service import AdminService
from app.services.database_service import DatabaseService

admin_router = APIRouter()
security = HTTPBearer()

logger = logging.getLogger(__name__)


def get_admin_service() -> AdminService:
    """Dependency to get admin service"""
    from app.main import app
    if hasattr(app.state, 'admin_service'):
        return app.state.admin_service
    else:
        # Fallback for testing
        db_service = DatabaseService()
        return AdminService(db_service)


async def require_admin(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    admin_service: AdminService = Depends(get_admin_service)
) -> dict:
    """
    RBAC middleware - Require admin role
    Validates JWT token and checks admin role
    """
    try:
        token = credentials.credentials
        
        # Simple token validation for offline system
        if not token.startswith("sentinel_"):
            await admin_service.log_security_event(
                None, SecurityEventType.TOKEN_INVALID,
                "Invalid token format", False,
                request.client.host if request.client else None,
                request.headers.get("user-agent")
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token"
            )
        
        # Extract user info from token (simplified for offline)
        # In production, you'd decode JWT and verify
        user_email = request.headers.get("X-User-Email")
        
        if not user_email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User email not provided"
            )
        
        # Get user and verify admin role
        user = await admin_service.get_user_by_email(user_email)
        
        if not user:
            await admin_service.log_security_event(
                None, SecurityEventType.UNAUTHORIZED_ACCESS,
                f"User not found: {user_email}", False,
                request.client.host if request.client else None
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        if user["role"] != "admin":
            await admin_service.log_security_event(
                user["id"], SecurityEventType.UNAUTHORIZED_ACCESS,
                f"Non-admin access attempt to admin endpoint: {user_email}", False,
                request.client.host if request.client else None
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
        
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Admin authentication error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication error"
        )


@admin_router.get("/admin/dashboard",
    response_model=AdminDashboardResponse,
    summary="Get admin dashboard data")
async def get_dashboard(
    admin_user: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service)
):
    """
    Get comprehensive admin dashboard data.
    **Admin only.**
    
    Returns:
    - Statistics (users, analyzers, detections, security)
    - Recent pending approvals
    - Recent detection history
    - Recent security events
    """
    try:
        stats = await admin_service.get_dashboard_stats()
        recent_pending = await admin_service.get_pending_analyzers()
        recent_detections = await admin_service.get_detection_history(limit=10)
        recent_security = await admin_service.get_security_logs(limit=10)
        
        return AdminDashboardResponse(
            stats=stats,
            recent_pending=recent_pending[:5],
            recent_detections=recent_detections,
            recent_security=recent_security
        )
    except Exception as e:
        logger.error(f"Dashboard error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load dashboard data"
        )


@admin_router.get("/admin/users",
    response_model=list,
    summary="List all users")
async def list_users(
    admin_user: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service)
):
    """
    Get list of all users with their roles and approval status.
    **Admin only.**
    
    Returns:
    - id, name, email, role, is_approved, is_active, created_at, last_login
    """
    try:
        users = await admin_service.get_all_users()
        
        # Convert to clean JSON format
        return [
            {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role,
                "is_approved": user.is_approved,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "last_login": user.last_login.isoformat() if user.last_login else None
            }
            for user in users
        ]
    except Exception as e:
        logger.error(f"List users error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )


@admin_router.get("/admin/pending-analyzers",
    response_model=list,
    summary="Get pending analyzer approvals")
async def get_pending_analyzers(
    admin_user: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service)
):
    """
    Get all pending analyzer approval requests.
    **Admin only.**
    
    Returns list of pending requests with user details.
    """
    try:
        pending = await admin_service.get_pending_analyzers()
        
        return [
            {
                "id": req.id,
                "user_id": req.user_id,
                "name": req.name,
                "email": req.email,
                "username": req.username,
                "requested_at": req.requested_at.isoformat() if req.requested_at else None,
                "status": req.status
            }
            for req in pending
        ]
    except Exception as e:
        logger.error(f"Get pending analyzers error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve pending approvals"
        )


@admin_router.post("/admin/approve/{user_id}",
    response_model=dict,
    summary="Approve analyzer request")
async def approve_analyzer(
    user_id: int,
    request_data: Optional[ApprovalActionRequest] = None,
    admin_user: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service)
):
    """
    Approve a pending analyzer registration request.
    **Admin only.**
    
    - **user_id**: ID of the analyzer to approve
    - **notes**: Optional approval notes
    """
    try:
        notes = request_data.notes if request_data else None
        success = await admin_service.approve_analyzer(
            user_id, admin_user["id"], notes
        )
        
        if success:
            return {
                "success": True,
                "message": "Analyzer approved successfully",
                "user_id": user_id,
                "action": "approved",
                "processed_at": datetime.now().isoformat()
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to approve analyzer"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Approve analyzer error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to approve analyzer"
        )


@admin_router.post("/admin/reject/{user_id}",
    response_model=dict,
    summary="Reject analyzer request")
async def reject_analyzer(
    user_id: int,
    request_data: Optional[ApprovalActionRequest] = None,
    admin_user: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service)
):
    """
    Reject a pending analyzer registration request.
    **Admin only.**
    
    - **user_id**: ID of the analyzer to reject
    - **notes**: Optional rejection reason
    """
    try:
        notes = request_data.notes if request_data else None
        success = await admin_service.reject_analyzer(
            user_id, admin_user["id"], notes
        )
        
        if success:
            return {
                "success": True,
                "message": "Analyzer rejected",
                "user_id": user_id,
                "action": "rejected",
                "processed_at": datetime.now().isoformat()
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to reject analyzer"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Reject analyzer error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reject analyzer"
        )


@admin_router.get("/admin/logs",
    response_model=list,
    summary="Get activity logs")
async def get_activity_logs(
    limit: int = 50,
    offset: int = 0,
    admin_user: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service)
):
    """
    Get system activity logs.
    **Admin only.**
    
    Shows:
    - user actions (analysis, logins, etc.)
    - timestamps
    - resource details
    """
    try:
        from datetime import datetime
        logs = await admin_service.get_activity_logs(limit=limit, offset=offset)
        
        return [
            {
                "id": log.id,
                "user_id": log.user_id,
                "user_email": log.user_email,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "details": log.details,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
                "ip_address": log.ip_address
            }
            for log in logs
        ]
    except Exception as e:
        logger.error(f"Get activity logs error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve activity logs"
        )


@admin_router.get("/admin/detections",
    response_model=list,
    summary="Get detection history")
async def get_detection_history(
    limit: int = 50,
    offset: int = 0,
    media_type: Optional[str] = None,
    admin_user: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service)
):
    """
    Get detection/analysis history.
    **Admin only.**
    
    Shows:
    - media type (video/audio/image)
    - confidence scores
    - results (real/fake/suspicious)
    - timestamps
    """
    try:
        detections = await admin_service.get_detection_history(
            limit=limit, offset=offset, media_type=media_type
        )
        
        return [
            {
                "id": d.id,
                "user_id": d.user_id,
                "user_email": d.user_email,
                "media_type": d.media_type,
                "file_name": d.file_name,
                "confidence": d.confidence,
                "result": d.result,
                "deepfake_score": d.deepfake_score,
                "processing_time_ms": d.processing_time_ms,
                "timestamp": d.timestamp.isoformat() if d.timestamp else None
            }
            for d in detections
        ]
    except Exception as e:
        logger.error(f"Get detection history error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve detection history"
        )


@admin_router.get("/admin/security",
    response_model=list,
    summary="Get security logs")
async def get_security_logs(
    limit: int = 50,
    offset: int = 0,
    event_type: Optional[str] = None,
    admin_user: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service)
):
    """
    Get security event logs.
    **Admin only.**
    
    Shows:
    - failed login attempts
    - OTP attempts
    - unauthorized access attempts
    - timestamps and details
    """
    try:
        logs = await admin_service.get_security_logs(
            limit=limit, offset=offset, event_type=event_type
        )
        
        return [
            {
                "id": log.id,
                "user_id": log.user_id,
                "user_email": log.user_email,
                "event_type": log.event_type,
                "description": log.description,
                "ip_address": log.ip_address,
                "user_agent": log.user_agent,
                "success": log.success,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
                "additional_data": log.additional_data
            }
            for log in logs
        ]
    except Exception as e:
        logger.error(f"Get security logs error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve security logs"
        )


@admin_router.get("/admin/stats",
    response_model=dict,
    summary="Get dashboard statistics")
async def get_stats(
    admin_user: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service)
):
    """
    Get dashboard statistics summary.
    **Admin only.**
    
    Returns:
    - total_users, total_analyzers, pending_approvals
    - detection counts (today, week)
    - failed login count
    """
    try:
        stats = await admin_service.get_dashboard_stats()
        
        return {
            "total_users": stats.total_users,
            "total_analyzers": stats.total_analyzers,
            "pending_approvals": stats.pending_approvals,
            "detections_today": stats.total_detections_today,
            "detections_this_week": stats.total_detections_week,
            "failed_logins_today": stats.failed_logins_today
        }
    except Exception as e:
        logger.error(f"Get stats error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve statistics"
        )
