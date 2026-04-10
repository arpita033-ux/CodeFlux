"""
Admin service for dashboard, user management, and system monitoring
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import logging
import json

from app.models.admin import (
    UserListItem, PendingAnalyzer, ActivityLogEntry, DetectionHistoryEntry,
    SecurityLogEntry, AdminDashboardStats, LogActionType, SecurityEventType
)
from app.models.auth import UserRole, ApprovalStatus
from app.services.database_service import DatabaseService

logger = logging.getLogger(__name__)


class AdminService:
    """Admin service for system management and monitoring"""
    
    # Hardcoded admin credentials as specified
    HARDCODED_ADMIN = {
        "email": "snehaganganadumane@gmail.com",
        "password": "Admin@123",
        "name": "System Administrator",
        "role": UserRole.ADMIN
    }
    
    def __init__(self, db_service: DatabaseService):
        self.db = db_service
        self._admin_initialized = False
    
    async def initialize_admin(self):
        """Initialize hardcoded admin user on startup if not exists"""
        if self._admin_initialized:
            return
            
        try:
            # Check if admin exists
            admin = await self.db.execute_query(
                "SELECT id FROM users WHERE email = ? AND role = ?",
                (self.HARDCODED_ADMIN["email"], UserRole.ADMIN)
            )
            
            if not admin:
                # Import bcrypt here to avoid circular imports
                import bcrypt
                import asyncio
                
                # Create password hash - run in thread pool to avoid blocking
                password_bytes = self.HARDCODED_ADMIN["password"].encode('utf-8')
                if len(password_bytes) > 72:
                    password_bytes = password_bytes[:72]
                
                # Run CPU-intensive bcrypt in thread pool
                loop = asyncio.get_event_loop()
                salt = await loop.run_in_executor(None, bcrypt.gensalt, 12)
                hashed_password = await loop.run_in_executor(
                    None, 
                    lambda: bcrypt.hashpw(password_bytes, salt).decode('utf-8')
                )
                
                # Create admin user
                await self.db.execute_update(
                    """INSERT INTO users (name, email, hashed_password, role, approval_status, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        self.HARDCODED_ADMIN["name"],
                        self.HARDCODED_ADMIN["email"],
                        hashed_password,
                        UserRole.ADMIN,
                        ApprovalStatus.APPROVED,
                        True,
                        datetime.now()
                    )
                )
                
                logger.info(f"✅ Hardcoded admin user created: {self.HARDCODED_ADMIN['email']}")
                print(f"\n🔐 ADMIN USER CREATED:")
                print(f"   Email: {self.HARDCODED_ADMIN['email']}")
                print(f"   Password: {self.HARDCODED_ADMIN['password']}")
                print(f"   Role: {UserRole.ADMIN}\n")
            else:
                logger.info(f"Admin user already exists: {self.HARDCODED_ADMIN['email']}")
            
            self._admin_initialized = True
            
        except Exception as e:
            logger.error(f"Failed to initialize admin: {e}")
            raise
    
    async def verify_admin_credentials(self, email: str, password: str) -> bool:
        """Verify admin credentials against hardcoded values"""
        if email != self.HARDCODED_ADMIN["email"]:
            return False
        
        # Also verify against database
        try:
            import bcrypt
            user = await self.db.execute_query(
                "SELECT hashed_password FROM users WHERE email = ? AND role = ? AND is_active = 1",
                (email, UserRole.ADMIN)
            )
            
            if not user:
                return False
            
            stored_hash = user[0]["hashed_password"]
            password_bytes = password.encode('utf-8')
            if len(password_bytes) > 72:
                password_bytes = password_bytes[:72]
            
            return bcrypt.checkpw(password_bytes, stored_hash.encode('utf-8'))
            
        except Exception as e:
            logger.error(f"Admin verification failed: {e}")
            return False
    
    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email"""
        try:
            users = await self.db.execute_query(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            )
            return users[0] if users else None
        except Exception as e:
            logger.error(f"Failed to get user: {e}")
            return None
    
    async def get_all_users(self) -> List[UserListItem]:
        """Get all users for admin dashboard"""
        try:
            users = await self.db.execute_query(
                """SELECT id, name, email, role, approval_status, is_active, created_at, last_login
                FROM users ORDER BY created_at DESC"""
            )
            
            return [
                UserListItem(
                    id=user["id"],
                    name=user["name"],
                    email=user["email"],
                    role=user["role"],
                    is_approved=user["approval_status"] == ApprovalStatus.APPROVED,
                    is_active=bool(user["is_active"]),
                    created_at=user["created_at"],
                    last_login=user["last_login"]
                )
                for user in users
            ]
        except Exception as e:
            logger.error(f"Failed to get users: {e}")
            return []
    
    async def get_pending_analyzers(self) -> List[PendingAnalyzer]:
        """Get all pending analyzer approval requests"""
        try:
            requests = await self.db.execute_query(
                """SELECT ar.*, u.name, u.email
                FROM approval_requests ar
                JOIN users u ON ar.user_id = u.id
                WHERE ar.status = ?
                ORDER BY ar.requested_at DESC""",
                (ApprovalStatus.PENDING,)
            )
            
            return [
                PendingAnalyzer(
                    id=req["id"],
                    user_id=req["user_id"],
                    name=req["name"],
                    email=req["email"],
                    username=req["username"],
                    requested_at=req["requested_at"],
                    status=req["status"]
                )
                for req in requests
            ]
        except Exception as e:
            logger.error(f"Failed to get pending analyzers: {e}")
            return []
    
    async def approve_analyzer(self, user_id: int, admin_id: int, notes: Optional[str] = None) -> bool:
        """Approve an analyzer request"""
        try:
            # Update user approval status
            await self.db.execute_update(
                "UPDATE users SET approval_status = ? WHERE id = ?",
                (ApprovalStatus.APPROVED, user_id)
            )
            
            # Update approval request
            await self.db.execute_update(
                """UPDATE approval_requests 
                SET status = ?, reviewed_by = ?, reviewed_at = ?, notes = ?
                WHERE user_id = ? AND status = ?""",
                (ApprovalStatus.APPROVED, admin_id, datetime.now(), notes, 
                 user_id, ApprovalStatus.PENDING)
            )
            
            # Log the action
            await self.log_activity(
                admin_id, 
                LogActionType.APPROVAL_GRANTED,
                "user", 
                str(user_id),
                f"Analyzer approved by admin {admin_id}. Notes: {notes}"
            )
            
            logger.info(f"Analyzer {user_id} approved by admin {admin_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to approve analyzer: {e}")
            return False
    
    async def reject_analyzer(self, user_id: int, admin_id: int, notes: Optional[str] = None) -> bool:
        """Reject an analyzer request"""
        try:
            # Update user approval status
            await self.db.execute_update(
                "UPDATE users SET approval_status = ? WHERE id = ?",
                (ApprovalStatus.REJECTED, user_id)
            )
            
            # Update approval request
            await self.db.execute_update(
                """UPDATE approval_requests 
                SET status = ?, reviewed_by = ?, reviewed_at = ?, notes = ?
                WHERE user_id = ? AND status = ?""",
                (ApprovalStatus.REJECTED, admin_id, datetime.now(), notes,
                 user_id, ApprovalStatus.PENDING)
            )
            
            # Log the action
            await self.log_activity(
                admin_id,
                LogActionType.APPROVAL_REJECTED,
                "user",
                str(user_id),
                f"Analyzer rejected by admin {admin_id}. Notes: {notes}"
            )
            
            logger.info(f"Analyzer {user_id} rejected by admin {admin_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to reject analyzer: {e}")
            return False
    
    async def log_activity(
        self, 
        user_id: Optional[int], 
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[str] = None,
        ip_address: Optional[str] = None
    ):
        """Log user activity"""
        try:
            await self.db.execute_update(
                """INSERT INTO activity_logs (user_id, action, resource_type, resource_id, details, ip_address, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_id, action, resource_type, resource_id, details, ip_address, datetime.now())
            )
        except Exception as e:
            logger.error(f"Failed to log activity: {e}")
    
    async def log_detection(
        self,
        user_id: Optional[int],
        media_type: str,
        file_name: Optional[str],
        confidence: float,
        result: str,
        deepfake_score: Optional[float] = None,
        processing_time_ms: Optional[int] = None,
        metadata: Optional[Dict] = None
    ):
        """Log detection/analysis result"""
        try:
            await self.db.execute_update(
                """INSERT INTO detections (user_id, media_type, file_name, confidence, result, 
                deepfake_score, processing_time_ms, metadata, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id, media_type, file_name, confidence, result,
                    deepfake_score, processing_time_ms,
                    json.dumps(metadata) if metadata else None,
                    datetime.now()
                )
            )
        except Exception as e:
            logger.error(f"Failed to log detection: {e}")
    
    async def log_security_event(
        self,
        user_id: Optional[int],
        event_type: str,
        description: str,
        success: bool,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        additional_data: Optional[Dict] = None
    ):
        """Log security event"""
        try:
            await self.db.execute_update(
                """INSERT INTO security_logs (user_id, event_type, description, success, 
                ip_address, user_agent, additional_data, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id, event_type, description, success,
                    ip_address, user_agent,
                    json.dumps(additional_data) if additional_data else None,
                    datetime.now()
                )
            )
        except Exception as e:
            logger.error(f"Failed to log security event: {e}")
    
    async def get_activity_logs(
        self, 
        limit: int = 50, 
        offset: int = 0,
        user_id: Optional[int] = None,
        action_type: Optional[str] = None
    ) -> List[ActivityLogEntry]:
        """Get activity logs with optional filtering"""
        try:
            query = """SELECT al.*, u.email as user_email
            FROM activity_logs al
            LEFT JOIN users u ON al.user_id = u.id
            WHERE 1=1"""
            params = []
            
            if user_id:
                query += " AND al.user_id = ?"
                params.append(user_id)
            
            if action_type:
                query += " AND al.action = ?"
                params.append(action_type)
            
            query += " ORDER BY al.created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            logs = await self.db.execute_query(query, tuple(params))
            
            return [
                ActivityLogEntry(
                    id=log["id"],
                    user_id=log["user_id"],
                    user_email=log.get("user_email"),
                    action=log["action"],
                    resource_type=log.get("resource_type"),
                    resource_id=log.get("resource_id"),
                    details=log.get("details"),
                    timestamp=log["created_at"],
                    ip_address=log.get("ip_address")
                )
                for log in logs
            ]
        except Exception as e:
            logger.error(f"Failed to get activity logs: {e}")
            return []
    
    async def get_detection_history(
        self,
        limit: int = 50,
        offset: int = 0,
        user_id: Optional[int] = None,
        media_type: Optional[str] = None
    ) -> List[DetectionHistoryEntry]:
        """Get detection history with optional filtering"""
        try:
            query = """SELECT d.*, u.email as user_email
            FROM detections d
            LEFT JOIN users u ON d.user_id = u.id
            WHERE 1=1"""
            params = []
            
            if user_id:
                query += " AND d.user_id = ?"
                params.append(user_id)
            
            if media_type:
                query += " AND d.media_type = ?"
                params.append(media_type)
            
            query += " ORDER BY d.created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            detections = await self.db.execute_query(query, tuple(params))
            
            return [
                DetectionHistoryEntry(
                    id=d["id"],
                    user_id=d["user_id"],
                    user_email=d.get("user_email"),
                    media_type=d["media_type"],
                    file_name=d.get("file_name"),
                    confidence=d["confidence"],
                    result=d["result"],
                    deepfake_score=d.get("deepfake_score"),
                    processing_time_ms=d.get("processing_time_ms"),
                    timestamp=d["created_at"]
                )
                for d in detections
            ]
        except Exception as e:
            logger.error(f"Failed to get detection history: {e}")
            return []
    
    async def get_security_logs(
        self,
        limit: int = 50,
        offset: int = 0,
        event_type: Optional[str] = None,
        success_only: bool = False
    ) -> List[SecurityLogEntry]:
        """Get security logs with optional filtering"""
        try:
            query = """SELECT sl.*, u.email as user_email
            FROM security_logs sl
            LEFT JOIN users u ON sl.user_id = u.id
            WHERE 1=1"""
            params = []
            
            if event_type:
                query += " AND sl.event_type = ?"
                params.append(event_type)
            
            if success_only:
                query += " AND sl.success = 1"
            
            query += " ORDER BY sl.created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            logs = await self.db.execute_query(query, tuple(params))
            
            return [
                SecurityLogEntry(
                    id=log["id"],
                    user_id=log["user_id"],
                    user_email=log.get("user_email"),
                    event_type=log["event_type"],
                    description=log["description"],
                    ip_address=log.get("ip_address"),
                    user_agent=log.get("user_agent"),
                    success=bool(log["success"]),
                    timestamp=log["created_at"],
                    additional_data=log.get("additional_data")
                )
                for log in logs
            ]
        except Exception as e:
            logger.error(f"Failed to get security logs: {e}")
            return []
    
    async def get_dashboard_stats(self) -> AdminDashboardStats:
        """Get admin dashboard statistics"""
        try:
            # Total users
            users_result = await self.db.execute_query(
                "SELECT COUNT(*) as count FROM users"
            )
            total_users = users_result[0]["count"] if users_result else 0
            
            # Total analyzers
            analyzers_result = await self.db.execute_query(
                "SELECT COUNT(*) as count FROM users WHERE role = ?",
                (UserRole.ANALYZER,)
            )
            total_analyzers = analyzers_result[0]["count"] if analyzers_result else 0
            
            # Pending approvals
            pending_result = await self.db.execute_query(
                "SELECT COUNT(*) as count FROM approval_requests WHERE status = ?",
                (ApprovalStatus.PENDING,)
            )
            pending_approvals = pending_result[0]["count"] if pending_result else 0
            
            # Today's detections
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_detections = await self.db.execute_query(
                "SELECT COUNT(*) as count FROM detections WHERE created_at >= ?",
                (today,)
            )
            total_detections_today = today_detections[0]["count"] if today_detections else 0
            
            # Week's detections
            week_ago = datetime.now() - timedelta(days=7)
            week_detections = await self.db.execute_query(
                "SELECT COUNT(*) as count FROM detections WHERE created_at >= ?",
                (week_ago,)
            )
            total_detections_week = week_detections[0]["count"] if week_detections else 0
            
            # Today's failed logins
            today_failed = await self.db.execute_query(
                """SELECT COUNT(*) as count FROM security_logs 
                WHERE event_type = ? AND success = 0 AND created_at >= ?""",
                (SecurityEventType.LOGIN_FAILED, today)
            )
            failed_logins_today = today_failed[0]["count"] if today_failed else 0
            
            # Recent activity
            recent_activity = await self.get_activity_logs(limit=10)
            
            return AdminDashboardStats(
                total_users=total_users,
                total_analyzers=total_analyzers,
                pending_approvals=pending_approvals,
                total_detections_today=total_detections_today,
                total_detections_week=total_detections_week,
                failed_logins_today=failed_logins_today,
                recent_activity=recent_activity
            )
            
        except Exception as e:
            logger.error(f"Failed to get dashboard stats: {e}")
            return AdminDashboardStats(
                total_users=0, total_analyzers=0, pending_approvals=0,
                total_detections_today=0, total_detections_week=0,
                failed_logins_today=0, recent_activity=[]
            )
