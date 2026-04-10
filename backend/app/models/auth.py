"""
Authentication models and schemas
"""

from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, Literal
from datetime import datetime
import re


class UserRole:
    USER = "user"
    ANALYZER = "analyzer"
    ADMIN = "admin"


class ApprovalStatus:
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class SignupRequest(BaseModel):
    """Signup request model with validation"""
    name: str = Field(..., min_length=2, max_length=100, description="User's full name")
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=8, description="User's password")
    role: Literal["user", "analyzer"] = Field(default="user", description="User role")
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password complexity"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        
        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one number')
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>\-_=+\[\]\\;\'/`~]', v):
            raise ValueError('Password must contain at least one special character')
        
        return v
    
    @validator('name')
    def validate_name(cls, v):
        """Validate name format"""
        if not re.match(r'^[a-zA-Z\s\-\'\.]+$', v):
            raise ValueError('Name can only contain letters, spaces, hyphens, apostrophes, and periods')
        return v.strip()


class LoginRequest(BaseModel):
    """Login request model"""
    username: str = Field(..., description="Username (email)")
    password: str = Field(..., description="User's password")


class OTPVerifyRequest(BaseModel):
    """OTP verification request"""
    username: str = Field(..., description="Username (email)")
    otp: str = Field(..., min_length=6, max_length=6, description="6-digit OTP code")


class UserResponse(BaseModel):
    """User response model"""
    id: int
    name: str
    email: str
    role: str
    approval_status: Optional[str] = None
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class SignupResponse(BaseModel):
    """Signup response model"""
    message: str
    user: UserResponse
    requires_approval: bool = False


class LoginResponse(BaseModel):
    """Login response model"""
    message: str
    requires_otp: bool = True
    username: str


class OTPVerifyResponse(BaseModel):
    """OTP verification response"""
    message: str
    access_token: Optional[str] = None
    token_type: str = "bearer"
    user: Optional[UserResponse] = None


class AuthErrorResponse(BaseModel):
    """Authentication error response"""
    error: str
    detail: Optional[str] = None


class PasswordValidationError(BaseModel):
    """Password validation error details"""
    field: str = "password"
    message: str
    requirements: list = [
        "Minimum 8 characters",
        "At least one uppercase letter (A-Z)",
        "At least one number (0-9)",
        "At least one special character (!@#$%^&* etc.)"
    ]


class UserInDB(BaseModel):
    """User model as stored in database"""
    id: int
    name: str
    email: str
    hashed_password: str
    role: str
    approval_status: str
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_login: Optional[datetime] = None


class OTPInDB(BaseModel):
    """OTP model as stored in database"""
    id: int
    user_id: int
    otp_code: str
    expires_at: datetime
    used: bool = False
    created_at: datetime


class ApprovalRequest(BaseModel):
    """Approval request model for analyzers"""
    user_id: int
    username: str
    name: str
    email: str
    requested_at: datetime
    status: str = ApprovalStatus.PENDING
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    notes: Optional[str] = None
