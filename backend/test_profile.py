"""
Test script for profile and dashboard system
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

import asyncio
from datetime import datetime
from app.services.database_service import DatabaseService
from app.services.profile_service import ProfileService
from app.services.auth_service import AuthService
from app.models.auth import SignupRequest, UserRole, LoginRequest
from app.models.profile import ProfileUpdateRequest, EmailUpdateRequest, PasswordChangeRequest
from app.utils.jwt_utils import JWTUtils

async def test_profile_system():
    """Test the profile system"""
    print("Testing Profile & Dashboard System...")
    
    # Initialize database
    db_service = DatabaseService()
    await db_service.initialize()
    
    # Initialize services
    auth_service = AuthService(db_service)
    profile_service = ProfileService(db_service)
    
    print("✅ Database and services initialized")
    
    # Test 1: Create test user
    print("\n1. Creating test user...")
    test_email = "profile_test@example.com"
    try:
        signup_data = SignupRequest(
            name="Profile Test User",
            email=test_email,
            password="TestPass123!",
            role=UserRole.USER
        )
        result = await auth_service.signup(signup_data)
        user_id = result.user.id
        print(f"✅ Created test user: {result.user.email} (ID: {user_id})")
    except Exception as e:
        # Try to get existing user
        print(f"⚠️  User may exist, trying to find...")
        user_data = await db_service.execute_query(
            "SELECT id FROM users WHERE email = ?", (test_email,)
        )
        if user_data:
            user_id = user_data[0]["id"]
            print(f"✅ Found existing user: {test_email} (ID: {user_id})")
        else:
            print(f"❌ Failed to create/find user: {e}")
            return
    
    # Test 2: Get profile
    print("\n2. Testing get profile...")
    try:
        profile = await profile_service.get_profile(user_id)
        if profile:
            print(f"✅ Profile retrieved:")
            print(f"   Name: {profile.name}")
            print(f"   Email: {profile.email}")
            print(f"   Role: {profile.role}")
        else:
            print("❌ Profile not found")
    except Exception as e:
        print(f"❌ Get profile failed: {e}")
    
    # Test 3: Update profile
    print("\n3. Testing profile update...")
    try:
        update_data = ProfileUpdateRequest(name="Updated Test User")
        updated = await profile_service.update_profile(user_id, update_data)
        if updated:
            print(f"✅ Profile updated: {updated.name}")
        else:
            print("❌ Profile update failed")
    except Exception as e:
        print(f"❌ Update profile failed: {e}")
    
    # Test 4: Create JWT token
    print("\n4. Testing JWT token creation...")
    try:
        token = JWTUtils.create_access_token(
            user_id=user_id,
            email=test_email,
            role=UserRole.USER
        )
        print(f"✅ JWT token created: {token[:50]}...")
        
        # Verify token
        verified = JWTUtils.verify_token(token)
        if verified:
            print(f"✅ Token verified:")
            print(f"   User ID: {verified['user_id']}")
            print(f"   Email: {verified['email']}")
            print(f"   Role: {verified['role']}")
        else:
            print("❌ Token verification failed")
    except Exception as e:
        print(f"❌ JWT test failed: {e}")
    
    # Test 5: Dashboard data
    print("\n5. Testing dashboard data...")
    try:
        dashboard = await profile_service.get_dashboard_data(user_id)
        if dashboard.get("success"):
            print(f"✅ Dashboard loaded:")
            print(f"   Profile: {dashboard['profile']['name']}")
            print(f"   Total detections: {dashboard['stats']['total_detections']}")
            print(f"   Account age: {dashboard['stats']['account_age_days']} days")
        else:
            print(f"❌ Dashboard failed: {dashboard.get('message')}")
    except Exception as e:
        print(f"❌ Dashboard test failed: {e}")
    
    # Test 6: Password change
    print("\n6. Testing password change...")
    try:
        password_data = PasswordChangeRequest(
            current_password="TestPass123!",
            new_password="NewPass123!",
            confirm_password="NewPass123!"
        )
        result = await profile_service.change_password(user_id, password_data)
        if result["success"]:
            print(f"✅ Password changed: {result['message']}")
        else:
            print(f"❌ Password change failed: {result['message']}")
    except Exception as e:
        print(f"❌ Password change failed: {e}")
    
    # Test 7: Password validation
    print("\n7. Testing password validation...")
    weak_passwords = [
        ("short1!", "Too short"),
        ("nouppercase123!", "No uppercase"),
        ("NoNumber!", "No number"),
        ("NoSpecial123", "No special char"),
    ]
    
    for pwd, reason in weak_passwords:
        try:
            PasswordChangeRequest(
                current_password="TestPass123!",
                new_password=pwd,
                confirm_password=pwd
            )
            print(f"❌ Weak password accepted ({reason}): {pwd}")
        except Exception as e:
            print(f"✅ Weak password rejected ({reason}): {pwd[:15]}...")
    
    # Test 8: Email update initiation
    print("\n8. Testing email update initiation...")
    try:
        email_request = EmailUpdateRequest(
            new_email="newemail@example.com",
            current_password="NewPass123!"  # Using new password from test 6
        )
        result = await profile_service.init_email_update(user_id, email_request)
        print(f"✅ Email update initiated: {result['message']}")
        if result.get("success"):
            print(f"   New email: {result['new_email']}")
    except Exception as e:
        print(f"❌ Email update initiation failed: {e}")
    
    # Cleanup
    await db_service.close()
    print("\n✅ Profile & dashboard system test completed!")

if __name__ == "__main__":
    asyncio.run(test_profile_system())
