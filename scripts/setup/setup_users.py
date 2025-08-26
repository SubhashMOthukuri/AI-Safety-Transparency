#!/usr/bin/env python3
"""
User Setup Script for Transparency System
This script helps you create initial users and test the user management system.
"""

import sys
import os
import getpass
from typing import Optional

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from user_management import UserManagementService
from models import UserRole
from database import Base, engine, SessionLocal


def create_database_tables():
    """Create all database tables"""
    print("Creating database tables...")
    Base.metadata.create_all(engine)
    print("✅ Database tables created successfully!")


def get_user_input(prompt: str, required: bool = True, password: bool = False) -> Optional[str]:
    """Get user input with validation"""
    while True:
        if password:
            value = getpass.getpass(prompt)
        else:
            value = input(prompt).strip()
        
        if not value and required:
            print("❌ This field is required. Please try again.")
            continue
        
        return value if value else None


def create_initial_users(user_service: UserManagementService):
    """Create initial users for the system"""
    print("\n" + "="*50)
    print("SETTING UP INITIAL USERS")
    print("="*50)
    
    # Create Super Admin
    print("\n1. Creating Super Administrator...")
    admin_username = get_user_input("Enter admin username: ")
    admin_email = get_user_input("Enter admin email: ")
    admin_password = get_user_input("Enter admin password: ", password=True)
    admin_first_name = get_user_input("Enter admin first name: ")
    admin_last_name = get_user_input("Enter admin last name: ")
    
    try:
        admin_user = user_service.create_user(
            username=admin_username,
            email=admin_email,
            password=admin_password,
            first_name=admin_first_name,
            last_name=admin_last_name,
            user_role=UserRole.SUPER_ADMIN
        )
        print(f"✅ Super Admin '{admin_username}' created successfully!")
        print(f"   User ID: {admin_user.id}")
        print(f"   Role: {admin_user.user_role.value}")
    except Exception as e:
        print(f"❌ Failed to create admin user: {str(e)}")
        return False
    
    # Create Regular User
    print("\n2. Creating Regular User...")
    user_username = get_user_input("Enter regular user username: ")
    user_email = get_user_input("Enter regular user email: ")
    user_password = get_user_input("Enter regular user password: ", password=True)
    user_first_name = get_user_input("Enter regular user first name: ")
    user_last_name = get_user_input("Enter regular user last name: ")
    
    try:
        regular_user = user_service.create_user(
            username=user_username,
            email=user_email,
            password=user_password,
            first_name=user_first_name,
            last_name=user_last_name,
            user_role=UserRole.USER
        )
        print(f"✅ Regular User '{user_username}' created successfully!")
        print(f"   User ID: {regular_user.id}")
        print(f"   Role: {regular_user.user_role.value}")
    except Exception as e:
        print(f"❌ Failed to create regular user: {str(e)}")
        return False
    
    return True


def test_authentication(user_service: UserManagementService):
    """Test user authentication"""
    print("\n" + "="*50)
    print("TESTING AUTHENTICATION")
    print("="*50)
    
    username = get_user_input("Enter username to test login: ")
    password = get_user_input("Enter password: ", password=True)
    
    try:
        result = user_service.authenticate_user(username, password)
        if result:
            user = result["user"]
            print(f"✅ Login successful!")
            print(f"   Username: {user.username}")
            print(f"   Role: {user.user_role.value}")
            print(f"   Session ID: {result['session_id']}")
            print(f"   Token expires: {result['expires_at']}")
            
            # Test permission checking
            print(f"\n🔐 Testing permissions for {user.username}:")
            print(f"   Can read own profile: {user_service.check_permission(user.id, 'profile', 'read', 'own')}")
            print(f"   Can read all users: {user_service.check_permission(user.id, 'users', 'read', 'organization')}")
            print(f"   Can read system: {user_service.check_permission(user.id, 'system', 'read', 'global')}")
            
        else:
            print("❌ Login failed!")
            
    except Exception as e:
        print(f"❌ Authentication error: {str(e)}")


def test_role_management(user_service: UserManagementService):
    """Test role management functionality"""
    print("\n" + "="*50)
    print("TESTING ROLE MANAGEMENT")
    print("="*50)
    
    username = get_user_input("Enter username to change role: ")
    user = user_service.get_user_by_username(username)
    
    if not user:
        print(f"❌ User '{username}' not found!")
        return
    
    print(f"Current role: {user.user_role.value}")
    print("Available roles:")
    for i, role in enumerate(UserRole, 1):
        print(f"   {i}. {role.value}")
    
    try:
        role_choice = int(get_user_input("Select new role (1-4): "))
        if 1 <= role_choice <= 4:
            new_role = list(UserRole)[role_choice - 1]
            
            if user_service.update_user_role(user.id, new_role, "system"):
                print(f"✅ Role updated successfully to {new_role.value}!")
                
                # Verify permissions were updated
                print(f"🔐 New permissions for {new_role.value}:")
                print(f"   Can read all users: {user_service.check_permission(user.id, 'users', 'read', 'organization')}")
                print(f"   Can write system: {user_service.check_permission(user.id, 'system', 'write', 'global')}")
            else:
                print("❌ Failed to update role!")
        else:
            print("❌ Invalid role choice!")
    except ValueError:
        print("❌ Please enter a valid number!")


def main():
    """Main function"""
    print("🚀 Transparency System - User Setup")
    print("="*50)
    
    try:
        # Create database tables
        create_database_tables()
        
        # Get database session
        db = SessionLocal()
        user_service = UserManagementService(db)
        
        while True:
            print("\n" + "="*50)
            print("MAIN MENU")
            print("="*50)
            print("1. Create Initial Users")
            print("2. Test Authentication")
            print("3. Test Role Management")
            print("4. List All Users")
            print("5. Exit")
            
            choice = get_user_input("\nSelect option (1-5): ")
            
            if choice == "1":
                create_initial_users(user_service)
            elif choice == "2":
                test_authentication(user_service)
            elif choice == "3":
                test_role_management(user_service)
            elif choice == "4":
                print("\n" + "="*50)
                print("ALL USERS")
                print("="*50)
                users = db.query(user_service.db.query(User).all())
                for user in users:
                    print(f"   {user.username} ({user.email}) - {user.user_role.value}")
            elif choice == "5":
                print("👋 Goodbye!")
                break
            else:
                print("❌ Invalid choice. Please select 1-5.")
        
        db.close()
        
    except KeyboardInterrupt:
        print("\n\n👋 Setup interrupted by user.")
    except Exception as e:
        print(f"\n❌ Setup failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
