"""
Profile routes for user dashboard and profile management
"""

from fastapi import APIRouter, HTTPException, Depends, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import logging

from app.models.profile import (
    ProfileResponse, ProfileUpdateRequest, EmailUpdateRequest,
    EmailUpdateVerifyRequest, PasswordChangeRequest, TokenResponse
)
from app.services.profile_service import ProfileService
from app.services.database_service import DatabaseService
from app.utils.jwt_utils import JWTUtils, get_current_user_from_token

profile_router = APIRouter()
security = HTTPBearer()

logger = logging.getLogger(__name__)


def get_profile_service() -> ProfileService:
    """Dependency to get profile service"""
    from app.main import app
    if hasattr(app.state, 'profile_service'):
        return app.state.profile_service
    else:
        # Fallback for testing
        db_service = DatabaseService()
        return ProfileService(db_service)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    JWT authentication middleware
    Validates JWT token and returns user info
    """
    try:
        token = credentials.credentials
        
        # Verify JWT token
        user_data = get_current_user_from_token(token)
        
        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return user_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication error"
        )


@profile_router.get("/profile",
    summary="Get user profile")
async def get_profile(
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """
    Get current user's profile information.
    **Requires authentication.**
    
    Returns:
    - id, name, email, role
    - approval_status, is_active
    - created_at, last_login
    """
    try:
        profile = await profile_service.get_profile(current_user["user_id"])
        
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found"
            )
        
        return {
            "id": profile.id,
            "name": profile.name,
            "email": profile.email,
            "role": profile.role,
            "approval_status": profile.approval_status,
            "is_active": profile.is_active,
            "created_at": profile.created_at.isoformat() if profile.created_at else None,
            "last_login": profile.last_login.isoformat() if profile.last_login else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get profile error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve profile"
        )


@profile_router.put("/profile/update",
    summary="Update user profile")
async def update_profile(
    update_data: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """
    Update current user's profile (name only).
    **Requires authentication.**
    
    - **name**: New full name (optional)
    
    Validation:
    - Name must be 2-100 characters
    - Only letters, spaces, hyphens, apostrophes, periods allowed
    """
    try:
        updated_profile = await profile_service.update_profile(
            current_user["user_id"], update_data
        )
        
        if not updated_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found or update failed"
            )
        
        return {
            "success": True,
            "message": "Profile updated successfully",
            "profile": {
                "id": updated_profile.id,
                "name": updated_profile.name,
                "email": updated_profile.email,
                "role": updated_profile.role,
                "approval_status": updated_profile.approval_status,
                "is_active": updated_profile.is_active,
                "created_at": updated_profile.created_at.isoformat() if updated_profile.created_at else None,
                "last_login": updated_profile.last_login.isoformat() if updated_profile.last_login else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update profile error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile"
        )


@profile_router.post("/profile/email-update/init",
    summary="Initiate email update")
async def init_email_update(
    request_data: EmailUpdateRequest,
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """
    Initiate email address update with OTP verification.
    **Requires authentication.**
    
    - **new_email**: New email address
    - **current_password**: Current password for verification
    
    Process:
    1. Verify current password
    2. Check new email availability
    3. Generate and send OTP to terminal
    4. User must verify OTP to complete update
    """
    try:
        result = await profile_service.init_email_update(
            current_user["user_id"], request_data
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["message"]
            )
        
        return {
            "success": True,
            "message": result["message"],
            "new_email": result["new_email"],
            "requires_otp": True,
            "otp_sent": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Email update initiation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initiate email update"
        )


@profile_router.post("/profile/email-update/verify",
    summary="Verify email update with OTP")
async def verify_email_update(
    verify_data: EmailUpdateVerifyRequest,
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """
    Verify OTP and complete email address update.
    **Requires authentication.**
    
    - **new_email**: New email address (must match init request)
    - **otp**: 6-digit OTP code printed to terminal
    
    Returns:
    - Success confirmation
    - New email address
    """
    try:
        result = await profile_service.verify_email_update(
            current_user["user_id"], verify_data
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["message"]
            )
        
        # Generate new JWT token with updated email
        new_token = JWTUtils.create_access_token(
            current_user["user_id"],
            verify_data.new_email,
            current_user["role"]
        )
        
        return {
            "success": True,
            "message": "Email updated successfully",
            "new_email": result["new_email"],
            "new_token": new_token,
            "token_type": "bearer"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Email update verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify email update"
        )


@profile_router.put("/profile/change-password",
    summary="Change password")
async def change_password(
    password_data: PasswordChangeRequest,
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """
    Change user password with validation.
    **Requires authentication.**
    
    - **current_password**: Current password
    - **new_password**: New password (must meet complexity requirements)
    - **confirm_password**: Confirm new password (must match)
    
    Password Requirements:
    - Minimum 8 characters
    - At least 1 uppercase letter
    - At least 1 number
    - At least 1 special character
    """
    try:
        result = await profile_service.change_password(
            current_user["user_id"], password_data
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["message"]
            )
        
        return {
            "success": True,
            "message": "Password changed successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Password change error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to change password"
        )


@profile_router.get("/dashboard",
    summary="Get user dashboard")
async def get_dashboard(
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """
    Get user dashboard with profile and statistics.
    **Requires authentication.**
    
    Returns:
    - Profile information
    - Statistics (detections, activity)
    - Recent activity history
    """
    try:
        dashboard_data = await profile_service.get_dashboard_data(
            current_user["user_id"]
        )
        
        if not dashboard_data.get("success"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=dashboard_data.get("message", "Failed to load dashboard")
            )
        
        return dashboard_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Dashboard error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load dashboard"
        )


@profile_router.post("/auth/refresh-token",
    summary="Refresh JWT token")
async def refresh_token(
    current_user: dict = Depends(get_current_user)
):
    """
    Refresh JWT access token.
    **Requires authentication.**
    
    Returns new access token with extended expiry.
    """
    try:
        # Create new token
        new_token = JWTUtils.create_access_token(
            current_user["user_id"],
            current_user["email"],
            current_user["role"]
        )
        
        return {
            "access_token": new_token,
            "token_type": "bearer",
            "expires_in": 1800  # 30 minutes
        }
        
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to refresh token"
        )
