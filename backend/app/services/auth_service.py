"""
Authentication service with password hashing, OTP generation, and RBAC
"""

import bcrypt
import re
import random
import string
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
import logging
from pathlib import Path

from app.models.auth import (
    UserRole, ApprovalStatus, SignupRequest, LoginRequest, 
    OTPVerifyRequest, UserResponse, SignupResponse, LoginResponse,
    OTPVerifyResponse, UserInDB, OTPInDB, ApprovalRequest
)
from app.services.database_service import DatabaseService

logger = logging.getLogger(__name__)


class AuthService:
    """Authentication service with offline capabilities"""
    
    def __init__(self, db_service: DatabaseService):
        self.db = db_service
        self.otp_expiry_minutes = 5
        
        # Hardcoded admin credentials (for offline system)
        self.admin_credentials = {
            "email": "admin@sentinel-x.com",
            "password_hash": self._hash_password("Admin@123!")  # Default admin password
        }
    
    def _hash_password(self, password: str) -> str:
        """Hash password using bcrypt with 72 byte limit handling"""
        # bcrypt has a 72 byte limit, truncate if necessary
        password_bytes = password.encode('utf-8')
        if len(password_bytes) > 72:
            password_bytes = password_bytes[:72]
        
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password_bytes, salt)
        return hashed.decode('utf-8')
    
    def _verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        password_bytes = plain_password.encode('utf-8')
        if len(password_bytes) > 72:
            password_bytes = password_bytes[:72]
        
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    
    def _generate_otp(self) -> str:
        """Generate 6-digit OTP"""
        return ''.join(random.choices(string.digits, k=6))
    
    async def _ensure_admin_exists(self):
        """Ensure admin user exists in database"""
        try:
            # Check if admin exists
            admin = await self.db.execute_query(
                "SELECT id FROM users WHERE email = ? AND role = ?",
                (self.admin_credentials["email"], UserRole.ADMIN)
            )
            
            if not admin:
                # Create admin user
                await self.db.execute_update(
                    """INSERT INTO users (name, email, hashed_password, role, approval_status, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    ("System Admin", self.admin_credentials["email"], 
                     self.admin_credentials["password_hash"], UserRole.ADMIN, 
                     ApprovalStatus.APPROVED, True, datetime.now())
                )
                logger.info("Admin user created successfully")
        except Exception as e:
            logger.error(f"Failed to ensure admin exists: {e}")
    
    async def signup(self, signup_data: SignupRequest) -> SignupResponse:
        """Register new user with role-based logic"""
        try:
            # Check if user already exists
            existing_user = await self.db.execute_query(
                "SELECT id FROM users WHERE email = ?",
                (signup_data.email,)
            )
            
            if existing_user:
                raise ValueError("User with this email already exists")
            
            # Hash password
            hashed_password = self._hash_password(signup_data.password)
            
            # Determine approval status based on role
            if signup_data.role == UserRole.ANALYZER:
                approval_status = ApprovalStatus.PENDING
                requires_approval = True
            else:
                approval_status = ApprovalStatus.APPROVED
                requires_approval = False
            
            # Insert user into database
            user_id = await self.db.execute_update(
                """INSERT INTO users (name, email, hashed_password, role, approval_status, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (signup_data.name, signup_data.email, hashed_password, 
                 signup_data.role, approval_status, True, datetime.now())
            )
            
            # If analyzer, create approval request
            if signup_data.role == UserRole.ANALYZER:
                await self.db.execute_update(
                    """INSERT INTO approval_requests (user_id, username, name, email, requested_at, status)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (user_id, signup_data.email, signup_data.name, 
                     signup_data.email, datetime.now(), ApprovalStatus.PENDING)
                )
                
                # Log approval request for admin
                logger.info(f"🚨 APPROVAL REQUEST: New analyzer '{signup_data.name}' ({signup_data.email}) requires admin approval")
                print(f"\n🔔 APPROVAL REQUEST PENDING:")
                print(f"   User: {signup_data.name} ({signup_data.email})")
                print(f"   Role: {signup_data.role}")
                print(f"   Action: Admin approval required\n")
            
            # Get created user
            user_data = await self.db.execute_query(
                "SELECT * FROM users WHERE id = ?",
                (user_id,)
            )
            
            if not user_data:
                raise ValueError("Failed to create user")
            
            user = user_data[0]
            
            return SignupResponse(
                message="User registered successfully" + (". Awaiting admin approval." if requires_approval else ""),
                user=UserResponse(
                    id=user["id"],
                    name=user["name"],
                    email=user["email"],
                    role=user["role"],
                    approval_status=user["approval_status"],
                    is_active=user["is_active"],
                    created_at=user["created_at"]
                ),
                requires_approval=requires_approval
            )
            
        except ValueError as e:
            raise e
        except Exception as e:
            logger.error(f"Signup failed: {e}")
            raise ValueError(f"Registration failed: {str(e)}")
    
    async def login(self, login_data: LoginRequest) -> LoginResponse:
        """Authenticate user and generate OTP"""
        try:
            # Find user by email
            user_data = await self.db.execute_query(
                "SELECT * FROM users WHERE email = ? AND is_active = 1",
                (login_data.username,)
            )
            
            if not user_data:
                raise ValueError("Invalid credentials")
            
            user = user_data[0]
            
            # Verify password
            if not self._verify_password(login_data.password, user["hashed_password"]):
                raise ValueError("Invalid credentials")
            
            # Check approval status for analyzers
            if user["role"] == UserRole.ANALYZER and user["approval_status"] != ApprovalStatus.APPROVED:
                raise ValueError(f"Account pending approval. Status: {user['approval_status']}")
            
            # Generate OTP
            otp_code = self._generate_otp()
            expires_at = datetime.now() + timedelta(minutes=self.otp_expiry_minutes)
            
            # Store OTP in database
            await self.db.execute_update(
                """INSERT INTO otps (user_id, otp_code, expires_at, used, created_at)
                VALUES (?, ?, ?, ?, ?)""",
                (user["id"], otp_code, expires_at, False, datetime.now())
            )
            
            # Print OTP to terminal (offline simulation)
            logger.info(f"OTP generated for user {user['email']}")
            print(f"\n📱 OTP FOR {user['email']}:")
            print(f"   Code: {otp_code}")
            print(f"   Expires: {expires_at.strftime('%H:%M:%S')}")
            print(f"   Valid for: {self.otp_expiry_minutes} minutes\n")
            
            return LoginResponse(
                message="OTP sent successfully. Please verify to complete login.",
                requires_otp=True,
                username=user["email"]
            )
            
        except ValueError as e:
            raise e
        except Exception as e:
            logger.error(f"Login failed: {e}")
            raise ValueError(f"Authentication failed: {str(e)}")
    
    async def verify_otp(self, verify_data: OTPVerifyRequest) -> OTPVerifyResponse:
        """Verify OTP and complete authentication"""
        try:
            # Find user
            user_data = await self.db.execute_query(
                "SELECT * FROM users WHERE email = ? AND is_active = 1",
                (verify_data.username,)
            )
            
            if not user_data:
                raise ValueError("User not found")
            
            user = user_data[0]
            
            # Find valid OTP
            otp_data = await self.db.execute_query(
                """SELECT * FROM otps 
                WHERE user_id = ? AND otp_code = ? AND used = 0 AND expires_at > ?
                ORDER BY created_at DESC LIMIT 1""",
                (user["id"], verify_data.otp, datetime.now())
            )
            
            if not otp_data:
                raise ValueError("Invalid or expired OTP")
            
            otp_record = otp_data[0]
            
            # Mark OTP as used
            await self.db.execute_update(
                "UPDATE otps SET used = 1 WHERE id = ?",
                (otp_record["id"],)
            )
            
            # Update last login
            await self.db.execute_update(
                "UPDATE users SET last_login = ? WHERE id = ?",
                (datetime.now(), user["id"])
            )
            
            # Generate access token (simple implementation for offline)
            access_token = self._generate_access_token(user["id"], user["email"], user["role"])
            
            logger.info(f"User {user['email']} logged in successfully")
            
            return OTPVerifyResponse(
                message="Login successful",
                access_token=access_token,
                token_type="bearer",
                user=UserResponse(
                    id=user["id"],
                    name=user["name"],
                    email=user["email"],
                    role=user["role"],
                    approval_status=user["approval_status"],
                    is_active=user["is_active"],
                    created_at=user["created_at"]
                )
            )
            
        except ValueError as e:
            raise e
        except Exception as e:
            logger.error(f"OTP verification failed: {e}")
            raise ValueError(f"Verification failed: {str(e)}")
    
    def _generate_access_token(self, user_id: int, email: str, role: str) -> str:
        """Generate simple access token for offline use"""
        import hashlib
        import secrets
        
        # Create token with user info and random component
        token_data = f"{user_id}:{email}:{role}:{secrets.token_urlsafe(32)}:{datetime.now().timestamp()}"
        token_hash = hashlib.sha256(token_data.encode()).hexdigest()
        
        return f"sentinel_{token_hash[:32]}"
    
    async def get_pending_approvals(self) -> list:
        """Get all pending approval requests (admin only)"""
        try:
            approvals = await self.db.execute_query(
                """SELECT ar.*, u.name as user_name, u.email as user_email
                FROM approval_requests ar
                JOIN users u ON ar.user_id = u.id
                WHERE ar.status = ?
                ORDER BY ar.requested_at DESC""",
                (ApprovalStatus.PENDING,)
            )
            return approvals
        except Exception as e:
            logger.error(f"Failed to get pending approvals: {e}")
            return []
    
    async def approve_analyzer(self, user_id: int, admin_id: int, notes: Optional[str] = None) -> bool:
        """Approve an analyzer request (admin only)"""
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
            
            logger.info(f"Analyzer {user_id} approved by admin {admin_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to approve analyzer: {e}")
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
    
    async def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate access token and return user info"""
        # Simple token validation for offline use
        if not token.startswith("sentinel_"):
            return None
        
        # In a real implementation, you'd decode and verify the token
        # For offline system, we keep it simple
        return {"valid": True}
