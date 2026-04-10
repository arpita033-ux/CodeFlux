"""
Profile service for user dashboard and profile management
"""

import bcrypt
import random
import string
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import logging

from app.models.profile import (
    ProfileResponse, ProfileUpdateRequest, EmailUpdateRequest,
    EmailUpdateVerifyRequest, PasswordChangeRequest, DashboardStats
)
from app.services.database_service import DatabaseService
from app.utils.jwt_utils import JWTUtils

logger = logging.getLogger(__name__)


class ProfileService:
    """Service for user profile management"""
    
    def __init__(self, db_service: DatabaseService):
        self.db = db_service
        self.otp_expiry_minutes = 5
    
    async def get_profile(self, user_id: int) -> Optional[ProfileResponse]:
        """Get user profile by ID"""
        try:
            users = await self.db.execute_query(
                """SELECT id, name, email, role, approval_status, is_active, 
                created_at, last_login FROM users WHERE id = ?""",
                (user_id,)
            )
            
            if not users:
                return None
            
            user = users[0]
            return ProfileResponse(
                id=user["id"],
                name=user["name"],
                email=user["email"],
                role=user["role"],
                approval_status=user["approval_status"],
                is_active=bool(user["is_active"]),
                created_at=user["created_at"],
                last_login=user["last_login"]
            )
        except Exception as e:
            logger.error(f"Failed to get profile: {e}")
            return None
    
    async def update_profile(
        self, 
        user_id: int, 
        update_data: ProfileUpdateRequest
    ) -> Optional[ProfileResponse]:
        """Update user profile (name only)"""
        try:
            # Check if user exists
            user = await self.get_profile(user_id)
            if not user:
                return None
            
            # Build update query dynamically
            updates = []
            params = []
            
            if update_data.name is not None:
                updates.append("name = ?")
                params.append(update_data.name)
            
            if not updates:
                return user  # Nothing to update
            
            # Add updated_at and user_id
            updates.append("updated_at = ?")
            params.append(datetime.now())
            params.append(user_id)
            
            query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
            await self.db.execute_update(query, tuple(params))
            
            # Return updated profile
            return await self.get_profile(user_id)
            
        except Exception as e:
            logger.error(f"Failed to update profile: {e}")
            return None
    
    async def init_email_update(
        self, 
        user_id: int, 
        request_data: EmailUpdateRequest
    ) -> Dict[str, Any]:
        """Initiate email update with OTP verification"""
        try:
            # Get current user
            user = await self.get_profile(user_id)
            if not user:
                return {"success": False, "message": "User not found"}
            
            # Verify current password
            user_data = await self.db.execute_query(
                "SELECT hashed_password FROM users WHERE id = ?",
                (user_id,)
            )
            
            if not user_data:
                return {"success": False, "message": "User not found"}
            
            stored_hash = user_data[0]["hashed_password"]
            password_bytes = request_data.current_password.encode('utf-8')
            if len(password_bytes) > 72:
                password_bytes = password_bytes[:72]
            
            if not bcrypt.checkpw(password_bytes, stored_hash.encode('utf-8')):
                return {"success": False, "message": "Current password is incorrect"}
            
            # Check if new email already exists
            existing = await self.db.execute_query(
                "SELECT id FROM users WHERE email = ? AND id != ?",
                (request_data.new_email, user_id)
            )
            
            if existing:
                return {"success": False, "message": "Email address already in use"}
            
            # Generate OTP
            otp_code = self._generate_otp()
            expires_at = datetime.now() + timedelta(minutes=self.otp_expiry_minutes)
            
            # Store OTP for email update
            await self.db.execute_update(
                """INSERT INTO otps (user_id, otp_code, expires_at, used, created_at)
                VALUES (?, ?, ?, ?, ?)""",
                (user_id, otp_code, expires_at, False, datetime.now())
            )
            
            # Log OTP to terminal (offline simulation)
            logger.info(f"Email update OTP for user {user_id}: {otp_code}")
            print(f"\n📧 EMAIL UPDATE OTP for {request_data.new_email}:")
            print(f"   User: {user.email}")
            print(f"   OTP: {otp_code}")
            print(f"   Expires: {expires_at.strftime('%H:%M:%S')}\n")
            
            return {
                "success": True,
                "message": "OTP sent successfully. Please verify to complete email update.",
                "new_email": request_data.new_email,
                "requires_otp": True,
                "otp_sent": True
            }
            
        except Exception as e:
            logger.error(f"Email update initiation failed: {e}")
            return {"success": False, "message": f"Failed to initiate email update: {str(e)}"}
    
    async def verify_email_update(
        self, 
        user_id: int, 
        verify_data: EmailUpdateVerifyRequest
    ) -> Dict[str, Any]:
        """Verify OTP and complete email update"""
        try:
            # Verify OTP
            otp_data = await self.db.execute_query(
                """SELECT * FROM otps 
                WHERE user_id = ? AND otp_code = ? AND used = 0 AND expires_at > ?
                ORDER BY created_at DESC LIMIT 1""",
                (user_id, verify_data.otp, datetime.now())
            )
            
            if not otp_data:
                return {"success": False, "message": "Invalid or expired OTP"}
            
            otp_record = otp_data[0]
            
            # Mark OTP as used
            await self.db.execute_update(
                "UPDATE otps SET used = 1 WHERE id = ?",
                (otp_record["id"],)
            )
            
            # Update email
            await self.db.execute_update(
                """UPDATE users SET email = ?, updated_at = ? WHERE id = ?""",
                (verify_data.new_email, datetime.now(), user_id)
            )
            
            logger.info(f"Email updated for user {user_id}: {verify_data.new_email}")
            
            return {
                "success": True,
                "message": "Email updated successfully",
                "new_email": verify_data.new_email
            }
            
        except Exception as e:
            logger.error(f"Email update verification failed: {e}")
            return {"success": False, "message": f"Failed to verify email update: {str(e)}"}
    
    async def change_password(
        self, 
        user_id: int, 
        password_data: PasswordChangeRequest
    ) -> Dict[str, Any]:
        """Change user password with validation"""
        try:
            # Get current password hash
            user_data = await self.db.execute_query(
                "SELECT hashed_password FROM users WHERE id = ?",
                (user_id,)
            )
            
            if not user_data:
                return {"success": False, "message": "User not found"}
            
            stored_hash = user_data[0]["hashed_password"]
            
            # Verify current password
            current_password_bytes = password_data.current_password.encode('utf-8')
            if len(current_password_bytes) > 72:
                current_password_bytes = current_password_bytes[:72]
            
            if not bcrypt.checkpw(current_password_bytes, stored_hash.encode('utf-8')):
                return {"success": False, "message": "Current password is incorrect"}
            
            # Hash new password
            new_password_bytes = password_data.new_password.encode('utf-8')
            if len(new_password_bytes) > 72:
                new_password_bytes = new_password_bytes[:72]
            
            salt = bcrypt.gensalt(rounds=12)
            new_hash = bcrypt.hashpw(new_password_bytes, salt).decode('utf-8')
            
            # Update password
            await self.db.execute_update(
                """UPDATE users SET hashed_password = ?, updated_at = ? WHERE id = ?""",
                (new_hash, datetime.now(), user_id)
            )
            
            logger.info(f"Password changed for user {user_id}")
            
            return {
                "success": True,
                "message": "Password changed successfully"
            }
            
        except Exception as e:
            logger.error(f"Password change failed: {e}")
            return {"success": False, "message": f"Failed to change password: {str(e)}"}
    
    async def get_dashboard_data(self, user_id: int) -> Dict[str, Any]:
        """Get dashboard data for user"""
        try:
            # Get profile
            profile = await self.get_profile(user_id)
            if not profile:
                return {"success": False, "message": "User not found"}
            
            # Calculate stats
            stats = await self._calculate_user_stats(user_id)
            
            # Get recent detections
            recent_detections = await self._get_recent_detections(user_id, limit=10)
            
            return {
                "success": True,
                "profile": {
                    "id": profile.id,
                    "name": profile.name,
                    "email": profile.email,
                    "role": profile.role,
                    "approval_status": profile.approval_status,
                    "is_active": profile.is_active,
                    "created_at": profile.created_at.isoformat() if profile.created_at else None,
                    "last_login": profile.last_login.isoformat() if profile.last_login else None
                },
                "stats": {
                    "total_detections": stats["total_detections"],
                    "detections_this_week": stats["detections_this_week"],
                    "last_activity": stats["last_activity"].isoformat() if stats["last_activity"] else None,
                    "account_age_days": stats["account_age_days"]
                },
                "recent_activity": recent_detections
            }
            
        except Exception as e:
            logger.error(f"Failed to get dashboard data: {e}")
            return {"success": False, "message": f"Failed to load dashboard: {str(e)}"}
    
    async def _calculate_user_stats(self, user_id: int) -> Dict[str, Any]:
        """Calculate user statistics"""
        try:
            # Total detections
            total_result = await self.db.execute_query(
                "SELECT COUNT(*) as count FROM detections WHERE user_id = ?",
                (user_id,)
            )
            total_detections = total_result[0]["count"] if total_result else 0
            
            # Detections this week
            from datetime import datetime, timedelta
            week_ago = datetime.now() - timedelta(days=7)
            week_result = await self.db.execute_query(
                "SELECT COUNT(*) as count FROM detections WHERE user_id = ? AND created_at >= ?",
                (user_id, week_ago)
            )
            detections_this_week = week_result[0]["count"] if week_result else 0
            
            # Last activity
            last_activity_result = await self.db.execute_query(
                """SELECT MAX(created_at) as last_activity FROM detections 
                WHERE user_id = ?""",
                (user_id,)
            )
            last_activity = last_activity_result[0]["last_activity"] if last_activity_result else None
            
            # Account age
            user_created = await self.db.execute_query(
                "SELECT created_at FROM users WHERE id = ?",
                (user_id,)
            )
            account_age_days = 0
            if user_created:
                created_date = user_created[0]["created_at"]
                if isinstance(created_date, str):
                    created_date = datetime.fromisoformat(created_date)
                account_age_days = (datetime.now() - created_date).days
            
            return {
                "total_detections": total_detections,
                "detections_this_week": detections_this_week,
                "last_activity": last_activity,
                "account_age_days": account_age_days
            }
            
        except Exception as e:
            logger.error(f"Failed to calculate stats: {e}")
            return {
                "total_detections": 0,
                "detections_this_week": 0,
                "last_activity": None,
                "account_age_days": 0
            }
    
    async def _get_recent_detections(self, user_id: int, limit: int = 10) -> List[Dict]:
        """Get recent detections for user"""
        try:
            detections = await self.db.execute_query(
                """SELECT media_type, file_name, confidence, result, deepfake_score, 
                processing_time_ms, created_at FROM detections 
                WHERE user_id = ? ORDER BY created_at DESC LIMIT ?""",
                (user_id, limit)
            )
            
            return [
                {
                    "media_type": d["media_type"],
                    "file_name": d["file_name"],
                    "confidence": d["confidence"],
                    "result": d["result"],
                    "deepfake_score": d["deepfake_score"],
                    "processing_time_ms": d["processing_time_ms"],
                    "timestamp": d["created_at"].isoformat() if d["created_at"] else None
                }
                for d in detections
            ]
        except Exception as e:
            logger.error(f"Failed to get recent detections: {e}")
            return []
    
    def _generate_otp(self) -> str:
        """Generate 6-digit OTP"""
        return ''.join(random.choices(string.digits, k=6))
