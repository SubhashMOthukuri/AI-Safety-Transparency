#!/usr/bin/env python3
"""
Create Sample Users Script
Creates the specific users requested: admin 'subbu' and user 'ram'
"""

import sys
import os

# Add the src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from api.user_management import UserManagementService
from models.models import UserRole
from database.database import Base, engine, SessionLocal


def create_sample_users():
    """Create the specific sample users requested"""
    print("🚀 Creating Sample Users for Transparency System")
    print("="*60)
    
    try:
        # Create database tables if they don't exist
        print("📊 Setting up database...")
        Base.metadata.create_all(engine)
        print("✅ Database tables created successfully!")
        
        # Get database session
        db = SessionLocal()
        user_service = UserManagementService(db)
        
        print("\n👤 Creating Admin User...")
        print("Username: subbu")
        print("Password: Leon")
        print("Role: SUPER_ADMIN")
        
        try:
            admin_user = user_service.create_user(
                username="subbu",
                email="subbu@example.com",
                password="Leon",
                first_name="Subbu",
                last_name="Admin",
                user_role=UserRole.SUPER_ADMIN,
                organization_id="main_org"
            )
            print("✅ Admin user 'subbu' created successfully!")
            print(f"   User ID: {admin_user.id}")
            print(f"   Role: {admin_user.user_role.value}")
            print(f"   Email: {admin_user.email}")
            
        except Exception as e:
            print(f"❌ Failed to create admin user: {str(e)}")
            if "already exists" in str(e).lower():
                print("   User 'subbu' already exists, skipping...")
                admin_user = user_service.get_user_by_username("subbu")
            else:
                db.close()
                return False
        
        print("\n👤 Creating Regular User...")
        print("Username: ram")
        print("Password: Rama")
        print("Role: USER")
        
        try:
            regular_user = user_service.create_user(
                username="ram",
                email="ram@example.com",
                password="Rama",
                first_name="Ram",
                last_name="User",
                user_role=UserRole.USER,
                organization_id="main_org"
            )
            print("✅ Regular user 'ram' created successfully!")
            print(f"   User ID: {regular_user.id}")
            print(f"   Role: {regular_user.user_role.value}")
            print(f"   Email: {regular_user.email}")
            
        except Exception as e:
            print(f"❌ Failed to create regular user: {str(e)}")
            if "already exists" in str(e).lower():
                print("   User 'ram' already exists, skipping...")
                regular_user = user_service.get_user_by_username("ram")
            else:
                db.close()
                return False
        
        print("\n" + "="*60)
        print("🧪 TESTING USER AUTHENTICATION")
        print("="*60)
        
        # Test admin authentication
        print("\n🔐 Testing Admin Login (subbu/Leon)...")
        admin_result = user_service.authenticate_user("subbu", "Leon")
        if admin_result:
            print("✅ Admin login successful!")
            print(f"   Session ID: {admin_result['session_id']}")
            print(f"   Token expires: {admin_result['expires_at']}")
            
            # Test admin permissions
            print(f"\n🔑 Testing Admin Permissions:")
            print(f"   Can read all users: {user_service.check_permission(admin_user.id, 'users', 'read', 'global')}")
            print(f"   Can write system: {user_service.check_permission(admin_user.id, 'system', 'write', 'global')}")
            print(f"   Can manage all resources: {user_service.check_permission(admin_user.id, '*', '*', 'global')}")
        else:
            print("❌ Admin login failed!")
        
        # Test regular user authentication
        print("\n🔐 Testing Regular User Login (ram/Rama)...")
        user_result = user_service.authenticate_user("ram", "Rama")
        if user_result:
            print("✅ Regular user login successful!")
            print(f"   Session ID: {user_result['session_id']}")
            print(f"   Token expires: {user_result['expires_at']}")
            
            # Test user permissions
            print(f"\n🔑 Testing User Permissions:")
            print(f"   Can read own profile: {user_service.check_permission(regular_user.id, 'profile', 'read', 'own')}")
            print(f"   Can read all users: {user_service.check_permission(regular_user.id, 'users', 'read', 'organization')}")
            print(f"   Can write system: {user_service.check_permission(regular_user.id, 'system', 'write', 'global')}")
        else:
            print("❌ Regular user login failed!")
        
        print("\n" + "="*60)
        print("📋 USER SUMMARY")
        print("="*60)
        
        # List all users
        all_users = db.query(admin_user.__class__).all()
        for user in all_users:
            print(f"   {user.username} ({user.email}) - {user.user_role.value}")
        
        print(f"\n✅ Successfully created and tested {len(all_users)} users!")
        print("\n🎯 You can now use these credentials:")
        print("   Admin: subbu / Leon")
        print("   User:  ram   / Rama")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"\n❌ Setup failed: {str(e)}")
        return False


def test_user_management():
    """Test additional user management features"""
    print("\n" + "="*60)
    print("🧪 TESTING ADDITIONAL FEATURES")
    print("="*60)
    
    try:
        db = SessionLocal()
        user_service = UserManagementService(db)
        
        # Test role promotion
        print("\n🔄 Testing Role Promotion...")
        ram_user = user_service.get_user_by_username("ram")
        if ram_user:
            print(f"Current role of 'ram': {ram_user.user_role.value}")
            
            # Promote to moderator
            success = user_service.update_user_role(
                user_id=ram_user.id,
                new_role=UserRole.MODERATOR,
                updated_by="subbu"
            )
            
            if success:
                print("✅ Successfully promoted 'ram' to MODERATOR!")
                
                # Verify new permissions
                print(f"🔑 New permissions for MODERATOR role:")
                print(f"   Can read audit trails: {user_service.check_permission(ram_user.id, 'audit_trails', 'read', 'organization')}")
                print(f"   Can write audit trails: {user_service.check_permission(ram_user.id, 'audit_trails', 'write', 'organization')}")
                print(f"   Can read bias taxonomy: {user_service.check_permission(ram_user.id, 'bias_taxonomy', 'read', 'organization')}")
                
                # Demote back to user
                user_service.update_user_role(
                    user_id=ram_user.id,
                    new_role=UserRole.USER,
                    updated_by="subbu"
                )
                print("✅ Demoted 'ram' back to USER role")
            else:
                print("❌ Failed to promote user role")
        
        db.close()
        
    except Exception as e:
        print(f"❌ Feature testing failed: {str(e)}")


if __name__ == "__main__":
    print("🚀 Transparency System - Sample User Creation")
    print("="*60)
    
    # Create the sample users
    if create_sample_users():
        print("\n🎉 Sample users created successfully!")
        
        # Ask if user wants to test additional features
        try:
            test_choice = input("\nWould you like to test additional features? (y/n): ").lower().strip()
            if test_choice in ['y', 'yes']:
                test_user_management()
        except KeyboardInterrupt:
            print("\n\n👋 Setup completed!")
        
        print("\n✨ Setup complete! You can now:")
        print("   1. Use the admin account (subbu/Leon) for system administration")
        print("   2. Use the user account (ram/Rama) for regular operations")
        print("   3. Run 'python setup_users.py' for interactive management")
        print("   4. Import and use UserManagementService in your code")
        
    else:
        print("\n❌ Failed to create sample users!")
        sys.exit(1)
