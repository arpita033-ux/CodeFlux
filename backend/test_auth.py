"""
Test script for authentication system
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

import asyncio
from app.services.database_service import DatabaseService
from app.services.auth_service import AuthService
from app.models.auth import SignupRequest, LoginRequest, OTPVerifyRequest

async def test_auth_system():
    """Test the authentication system"""
    print("Testing Authentication System...")
    
    # Initialize database
    db_service = DatabaseService()
    await db_service.initialize()
    
    # Initialize auth service
    auth_service = AuthService(db_service)
    
    print("✅ Database and auth service initialized")
    
    # Test 1: Signup as user (should succeed immediately)
    print("\n1. Testing user signup...")
    try:
        signup_data = SignupRequest(
            name="John Doe",
            email="john.doe@example.com",
            password="SecurePass123!",
            role="user"
        )
        
        result = await auth_service.signup(signup_data)
        print(f"✅ User signup successful: {result.user.email}")
        print(f"   Role: {result.user.role}")
        print(f"   Requires approval: {result.requires_approval}")
    except Exception as e:
        print(f"❌ User signup failed: {e}")
    
    # Test 2: Signup as analyzer (should require approval)
    print("\n2. Testing analyzer signup...")
    try:
        signup_data = SignupRequest(
            name="Jane Analyst",
            email="jane.analyst@example.com",
            password="SecurePass123!",
            role="analyzer"
        )
        
        result = await auth_service.signup(signup_data)
        print(f"✅ Analyzer signup successful: {result.user.email}")
        print(f"   Role: {result.user.role}")
        print(f"   Status: {result.user.approval_status}")
        print(f"   Requires approval: {result.requires_approval}")
    except Exception as e:
        print(f"❌ Analyzer signup failed: {e}")
    
    # Test 3: Login and OTP
    print("\n3. Testing login and OTP...")
    try:
        login_data = LoginRequest(
            username="john.doe@example.com",
            password="SecurePass123!"
        )
        
        login_result = await auth_service.login(login_data)
        print(f"✅ Login successful: {login_result.message}")
        print(f"   Username: {login_result.username}")
        print(f"   Requires OTP: {login_result.requires_otp}")
        
        # Get the OTP from database (in real scenario, this would be printed to terminal)
        otp_data = await db_service.execute_query(
            """SELECT otp_code FROM otps 
            JOIN users ON otps.user_id = users.id 
            WHERE users.email = ? AND otps.used = 0
            ORDER BY otps.created_at DESC LIMIT 1""",
            ("john.doe@example.com",)
        )
        
        if otp_data:
            otp_code = otp_data[0]["otp_code"]
            print(f"   Generated OTP: {otp_code}")
            
            # Test OTP verification
            verify_data = OTPVerifyRequest(
                username="john.doe@example.com",
                otp=otp_code
            )
            
            verify_result = await auth_service.verify_otp(verify_data)
            print(f"✅ OTP verification successful")
            print(f"   Access token: {verify_result.access_token[:20]}...")
            print(f"   User role: {verify_result.user.role}")
        else:
            print("❌ No OTP found in database")
            
    except Exception as e:
        print(f"❌ Login/OTP test failed: {e}")
    
    # Test 4: Password validation
    print("\n4. Testing password validation...")
    weak_passwords = [
        "short",  # Too short
        "nouppercase123!",  # No uppercase
        "NoNumber!",  # No number
        "NoSpecial123",  # No special char
    ]
    
    for pwd in weak_passwords:
        try:
            SignupRequest(
                name="Test User",
                email="test@test.com",
                password=pwd,
                role="user"
            )
            print(f"❌ Weak password accepted: {pwd}")
        except Exception as e:
            print(f"✅ Weak password rejected: {pwd[:15]}... - {str(e)[:50]}")
    
    # Test 5: Model info
    print("\n5. Testing model info...")
    try:
        model_info = auth_service.admin_credentials
        print(f"✅ Admin credentials configured")
        print(f"   Admin email: {model_info['email']}")
    except Exception as e:
        print(f"❌ Model info failed: {e}")
    
    # Cleanup
    await db_service.close()
    print("\n✅ Authentication system test completed!")

if __name__ == "__main__":
    asyncio.run(test_auth_system())
