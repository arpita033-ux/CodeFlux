"""
Admin models and schemas for dashboard and management
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime
from enum import Enum


class LogActionType(str, Enum):
    """Types of actions to log"""
    VIDEO_ANALYSIS = "video_analysis"
    AUDIO_ANALYSIS = "audio_analysis"
    IMAGE_ANALYSIS = "image_analysis"
    LOGIN = "login"
    LOGOUT = "logout"
    SIGNUP = "signup"
    APPROVAL_REQUEST = "approval_request"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_REJECTED = "approval_rejected"
    USER_UPDATE = "user_update"
    USER_DELETE = "user_delete"


class SecurityEventType(str, Enum):
    """Types of security events"""
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILED = "login_failed"
    OTP_SENT = "otp_sent"
    OTP_VERIFIED = "otp_verified"
    OTP_FAILED = "otp_failed"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    TOKEN_INVALID = "token_invalid"
    PASSWORD_RESET = "password_reset"


class UserListItem(BaseModel):
    """User item for admin user list"""
    id: int
    name: str
    email: str
    role: str
    is_approved: bool
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None


class UserListResponse(BaseModel):
    """Response for user list API"""
    users: List[UserListItem]
    total: int


class PendingAnalyzer(BaseModel):
    """Pending analyzer approval request"""
    id: int
    user_id: int
    name: str
    email: str
    username: str
    requested_at: datetime
    status: str = "pending"


class PendingAnalyzersResponse(BaseModel):
    """Response for pending analyzers API"""
    pending_requests: List[PendingAnalyzer]
    total: int


class ApprovalActionRequest(BaseModel):
    """Request to approve or reject an analyzer"""
    notes: Optional[str] = Field(None, description="Optional notes about the decision")


class ApprovalActionResponse(BaseModel):
    """Response for approval/rejection action"""
    success: bool
    message: str
    user_id: int
    action: str  # "approved" or "rejected"
    processed_at: datetime


class ActivityLogEntry(BaseModel):
    """Single activity log entry"""
    id: int
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    details: Optional[str] = None
    timestamp: datetime
    ip_address: Optional[str] = None


class ActivityLogsResponse(BaseModel):
    """Response for activity logs API"""
    logs: List[ActivityLogEntry]
    total: int
    page: int = 1
    per_page: int = 20


class DetectionHistoryEntry(BaseModel):
    """Single detection history entry"""
    id: int
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    media_type: str  # "image", "video", "audio"
    file_name: Optional[str] = None
    confidence: float
    result: str  # "real", "fake", "suspicious"
    deepfake_score: Optional[float] = None
    processing_time_ms: Optional[int] = None
    timestamp: datetime


class DetectionHistoryResponse(BaseModel):
    """Response for detection history API"""
    detections: List[DetectionHistoryEntry]
    total: int
    page: int = 1
    per_page: int = 20
    summary: dict  # Statistics about detections


class SecurityLogEntry(BaseModel):
    """Single security log entry"""
    id: int
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    event_type: str
    description: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    success: bool
    timestamp: datetime
    additional_data: Optional[str] = None


class SecurityLogsResponse(BaseModel):
    """Response for security logs API"""
    logs: List[SecurityLogEntry]
    total: int
    page: int = 1
    per_page: int = 20
    summary: dict  # Statistics about security events


class AdminDashboardStats(BaseModel):
    """Dashboard statistics for admin"""
    total_users: int
    total_analyzers: int
    pending_approvals: int
    total_detections_today: int
    total_detections_week: int
    failed_logins_today: int
    recent_activity: List[ActivityLogEntry]


class AdminDashboardResponse(BaseModel):
    """Complete admin dashboard response"""
    stats: AdminDashboardStats
    recent_pending: List[PendingAnalyzer]
    recent_detections: List[DetectionHistoryEntry]
    recent_security: List[SecurityLogEntry]


# Database models for logging
class ActivityLogInDB(BaseModel):
    """Activity log as stored in database"""
    id: int
    user_id: Optional[int] = None
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    details: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime


class DetectionInDB(BaseModel):
    """Detection record as stored in database"""
    id: int
    user_id: Optional[int] = None
    media_type: str
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    confidence: float
    result: str
    deepfake_score: Optional[float] = None
    processing_time_ms: Optional[int] = None
    metadata: Optional[str] = None  # JSON string
    created_at: datetime


class SecurityLogInDB(BaseModel):
    """Security log as stored in database"""
    id: int
    user_id: Optional[int] = None
    event_type: str
    description: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    success: bool
    additional_data: Optional[str] = None  # JSON string
    created_at: datetime
