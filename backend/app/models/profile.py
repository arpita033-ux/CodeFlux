"""
Profile models and schemas for user dashboard
"""

from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime
import re


class ProfileResponse(BaseModel):
    """User profile response"""
    id: int
    name: str
    email: str
    role: str
    approval_status: Optional[str] = None
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class ProfileUpdateRequest(BaseModel):
    """Profile update request"""
    name: Optional[str] = Field(None, min_length=2, max_length=100, description="User's full name")
    
    @validator('name')
    def validate_name(cls, v):
        """Validate name format"""
        if v is None:
            return v
        if not re.match(r'^[a-zA-Z\s\-\'\.]+$', v):
            raise ValueError('Name can only contain letters, spaces, hyphens, apostrophes, and periods')
        return v.strip()


class EmailUpdateRequest(BaseModel):
    """Email update request - initiates OTP verification"""
    new_email: EmailStr = Field(..., description="New email address")
    current_password: str = Field(..., min_length=1, description="Current password for verification")


class EmailUpdateVerifyRequest(BaseModel):
    """Email update verification with OTP"""
    new_email: EmailStr = Field(..., description="New email address")
    otp: str = Field(..., min_length=6, max_length=6, description="6-digit OTP code")


class PasswordChangeRequest(BaseModel):
    """Password change request with validation"""
    current_password: str = Field(..., min_length=1, description="Current password")
    new_password: str = Field(..., min_length=8, description="New password")
    confirm_password: str = Field(..., min_length=8, description="Confirm new password")
    
    @validator('new_password')
    def validate_new_password(cls, v):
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
    
    @validator('confirm_password')
    def passwords_match(cls, v, values):
        """Ensure passwords match"""
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v


class ProfileUpdateResponse(BaseModel):
    """Profile update response"""
    success: bool
    message: str
    profile: Optional[ProfileResponse] = None


class EmailUpdateInitResponse(BaseModel):
    """Email update initiation response"""
    success: bool
    message: str
    new_email: str
    requires_otp: bool = True
    otp_sent: bool = True


class EmailUpdateVerifyResponse(BaseModel):
    """Email update verification response"""
    success: bool
    message: str
    new_email: str


class PasswordChangeResponse(BaseModel):
    """Password change response"""
    success: bool
    message: str


class DashboardStats(BaseModel):
    """Dashboard statistics for user"""
    total_detections: int
    detections_this_week: int
    last_activity: Optional[datetime] = None
    account_age_days: int


class DashboardResponse(BaseModel):
    """Complete dashboard response"""
    profile: ProfileResponse
    stats: DashboardStats
    recent_activity: list  # Recent detections/analysis


# JWT Token models
class TokenData(BaseModel):
    """JWT token data"""
    user_id: int
    email: str
    role: str
    exp: Optional[datetime] = None


class TokenResponse(BaseModel):
    """Token response"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
