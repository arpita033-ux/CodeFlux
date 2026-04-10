"""
Test script for admin system
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

import asyncio
from datetime import datetime
from app.services.database_service import DatabaseService
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.models.auth import SignupRequest, UserRole, ApprovalStatus

async def test_admin_system():
    """Test the admin system"""
    print("Testing Admin System...")
    
    # Initialize database
    db_service = DatabaseService()
    await db_service.initialize()
    
    # Initialize services
    auth_service = AuthService(db_service)
    admin_service = AdminService(db_service)
    
    # Initialize admin
    await admin_service.initialize_admin()
    
    print("✅ Database and services initialized")
    
    # Test 1: Verify hardcoded admin exists
    print("\n1. Testing hardcoded admin...")
    try:
        admin_user = await admin_service.get_user_by_email(
            admin_service.HARDCODED_ADMIN["email"]
        )
        if admin_user:
            print(f"✅ Admin user found: {admin_user['email']}")
            print(f"   Role: {admin_user['role']}")
            print(f"   Approval status: {admin_user['approval_status']}")
        else:
            print("❌ Admin user not found")
    except Exception as e:
        print(f"❌ Admin test failed: {e}")
    
    # Test 2: Verify admin credentials
    print("\n2. Testing admin credentials verification...")
    try:
        is_valid = await admin_service.verify_admin_credentials(
            admin_service.HARDCODED_ADMIN["email"],
            admin_service.HARDCODED_ADMIN["password"]
        )
        if is_valid:
            print("✅ Admin credentials verified successfully")
        else:
            print("❌ Admin credentials verification failed")
    except Exception as e:
        print(f"❌ Credentials test failed: {e}")
    
    # Test 3: Create test users
    print("\n3. Creating test users...")
    test_users = [
        {"name": "Test User", "email": "user@test.com", "role": UserRole.USER},
        {"name": "Test Analyzer", "email": "analyzer@test.com", "role": UserRole.ANALYZER},
    ]
    
    for user_data in test_users:
        try:
            signup_data = SignupRequest(
                name=user_data["name"],
                email=user_data["email"],
                password="TestPass123!",
                role=user_data["role"]
            )
            result = await auth_service.signup(signup_data)
            print(f"✅ Created {user_data['role']}: {result.user.email}")
        except Exception as e:
            print(f"⚠️  User creation skipped/failed: {e}")
    
    # Test 4: Get all users
    print("\n4. Testing user listing...")
    try:
        users = await admin_service.get_all_users()
        print(f"✅ Found {len(users)} users:")
        for user in users[:3]:  # Show first 3
            print(f"   - {user.name} ({user.email}) - {user.role} - Approved: {user.is_approved}")
    except Exception as e:
        print(f"❌ User listing failed: {e}")
    
    # Test 5: Get pending analyzers
    print("\n5. Testing pending analyzers...")
    try:
        pending = await admin_service.get_pending_analyzers()
        print(f"✅ Found {len(pending)} pending approvals")
        if pending:
            for p in pending:
                print(f"   - {p.name} ({p.email}) - Requested: {p.requested_at}")
    except Exception as e:
        print(f"❌ Pending analyzers test failed: {e}")
    
    # Test 6: Activity logging
    print("\n6. Testing activity logging...")
    try:
        from app.models.admin import LogActionType
        
        # Log some activities
        await admin_service.log_activity(
            None, LogActionType.LOGIN, "system", "1", "Test login activity"
        )
        await admin_service.log_activity(
            None, LogActionType.VIDEO_ANALYSIS, "video", "123", "Test video analysis"
        )
        
        # Retrieve logs
        logs = await admin_service.get_activity_logs(limit=5)
        print(f"✅ Activity logs working - Retrieved {len(logs)} logs")
    except Exception as e:
        print(f"❌ Activity logging failed: {e}")
    
    # Test 7: Detection logging
    print("\n7. Testing detection logging...")
    try:
        await admin_service.log_detection(
            user_id=None,
            media_type="image",
            file_name="test_image.jpg",
            confidence=0.85,
            result="fake",
            deepfake_score=0.92,
            processing_time_ms=1234
        )
        
        detections = await admin_service.get_detection_history(limit=5)
        print(f"✅ Detection logging working - Retrieved {len(detections)} detections")
    except Exception as e:
        print(f"❌ Detection logging failed: {e}")
    
    # Test 8: Security logging
    print("\n8. Testing security logging...")
    try:
        from app.models.admin import SecurityEventType
        
        await admin_service.log_security_event(
            None, SecurityEventType.LOGIN_FAILED,
            "Failed login attempt", False,
            ip_address="127.0.0.1"
        )
        
        security_logs = await admin_service.get_security_logs(limit=5)
        print(f"✅ Security logging working - Retrieved {len(security_logs)} logs")
    except Exception as e:
        print(f"❌ Security logging failed: {e}")
    
    # Test 9: Dashboard stats
    print("\n9. Testing dashboard statistics...")
    try:
        stats = await admin_service.get_dashboard_stats()
        print(f"✅ Dashboard stats retrieved:")
        print(f"   - Total users: {stats.total_users}")
        print(f"   - Total analyzers: {stats.total_analyzers}")
        print(f"   - Pending approvals: {stats.pending_approvals}")
        print(f"   - Detections today: {stats.total_detections_today}")
        print(f"   - Recent activity count: {len(stats.recent_activity)}")
    except Exception as e:
        print(f"❌ Dashboard stats failed: {e}")
    
    # Cleanup
    await db_service.close()
    print("\n✅ Admin system test completed!")
    print(f"\n🔐 Admin Credentials:")
    print(f"   Email: {admin_service.HARDCODED_ADMIN['email']}")
    print(f"   Password: {admin_service.HARDCODED_ADMIN['password']}")

if __name__ == "__main__":
    asyncio.run(test_admin_system())
