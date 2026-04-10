"""
Authentication routes for signup, login, and OTP verification
"""

from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import logging

from app.models.auth import (
    SignupRequest, LoginRequest, OTPVerifyRequest,
    SignupResponse, LoginResponse, OTPVerifyResponse,
    AuthErrorResponse
)
from app.services.auth_service import AuthService
from app.services.database_service import DatabaseService

auth_router = APIRouter()
security = HTTPBearer()

logger = logging.getLogger(__name__)


def get_auth_service() -> AuthService:
    """Dependency to get auth service"""
    # This will be properly initialized in main.py with app state
    from app.main import app
    if hasattr(app.state, 'auth_service'):
        return app.state.auth_service
    else:
        # Fallback for testing
        db_service = DatabaseService()
        return AuthService(db_service)


@auth_router.post("/auth/signup", 
    response_model=SignupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register new user",
    responses={
        400: {"model": AuthErrorResponse, "description": "Validation error"},
        409: {"model": AuthErrorResponse, "description": "User already exists"}
    }
)
async def signup(
    signup_data: SignupRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Register a new user with email and password.
    
    - **name**: Full name (2-100 characters, letters only)
    - **email**: Valid email address
    - **password**: Password with complexity requirements:
      - Minimum 8 characters
      - At least 1 uppercase letter
      - At least 1 number
      - At least 1 special character
    - **role**: "user" (immediate access) or "analyzer" (requires admin approval)
    
    Returns user details and approval status.
    """
    try:
        result = await auth_service.signup(signup_data)
        return result
    except ValueError as e:
        if "already exists" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "User already exists", "detail": str(e)}
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "Validation error", "detail": str(e)}
        )
    except Exception as e:
        logger.error(f"Signup error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Registration failed", "detail": "Internal server error"}
        )


@auth_router.post("/auth/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="User login",
    responses={
        401: {"model": AuthErrorResponse, "description": "Invalid credentials"},
        403: {"model": AuthErrorResponse, "description": "Account pending approval"}
    }
)
async def login(
    login_data: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Authenticate user and generate OTP.
    
    - **username**: Email address
    - **password**: User's password
    
    Returns OTP requirement status. OTP will be printed to terminal.
    """
    try:
        result = await auth_service.login(login_data)
        return result
    except ValueError as e:
        error_msg = str(e)
        if "pending approval" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "Account pending approval", "detail": error_msg}
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Invalid credentials", "detail": error_msg}
        )
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Authentication failed", "detail": "Internal server error"}
        )


@auth_router.post("/auth/verify-otp",
    response_model=OTPVerifyResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify OTP and complete login",
    responses={
        401: {"model": AuthErrorResponse, "description": "Invalid or expired OTP"}
    }
)
async def verify_otp(
    verify_data: OTPVerifyRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Verify OTP code and complete authentication.
    
    - **username**: Email address (same as login)
    - **otp**: 6-digit OTP code printed to terminal
    
    Returns access token and user details upon successful verification.
    """
    try:
        result = await auth_service.verify_otp(verify_data)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Invalid or expired OTP", "detail": str(e)}
        )
    except Exception as e:
        logger.error(f"OTP verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Verification failed", "detail": "Internal server error"}
        )


@auth_router.get("/auth/approvals/pending",
    summary="Get pending approval requests (Admin only)")
async def get_pending_approvals(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Get all pending analyzer approval requests.
    **Admin access only.**
    """
    try:
        # TODO: Add admin authentication check
        approvals = await auth_service.get_pending_approvals()
        return {
            "pending_approvals": approvals,
            "count": len(approvals)
        }
    except Exception as e:
        logger.error(f"Failed to get pending approvals: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve approval requests"
        )


@auth_router.post("/auth/approvals/{user_id}/approve",
    summary="Approve analyzer request (Admin only)")
async def approve_analyzer(
    user_id: int,
    notes: Optional[str] = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Approve a pending analyzer registration request.
    **Admin access only.**
    
    - **user_id**: ID of the user to approve
    - **notes**: Optional approval notes
    """
    try:
        # TODO: Add admin authentication check
        success = await auth_service.approve_analyzer(user_id, 1, notes)  # admin_id=1 for now
        
        if success:
            return {"message": "User approved successfully", "user_id": user_id}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to approve user"
            )
    except Exception as e:
        logger.error(f"Failed to approve user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to approve user"
        )


@auth_router.get("/auth/me",
    summary="Get current user info")
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Get current authenticated user's information.
    Requires valid access token.
    """
    try:
        token = credentials.credentials
        # TODO: Implement proper token validation and user retrieval
        return {"message": "User info endpoint", "token_received": True}
    except Exception as e:
        logger.error(f"Failed to get user info: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
