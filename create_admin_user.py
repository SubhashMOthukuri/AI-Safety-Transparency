#!/usr/bin/env python3
"""
Admin User Setup Script
Run this to create admin users for the transparency system
"""

import sys
import os
import uuid
from datetime import datetime

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Import only what we need
from src.database.database import SessionLocal
from src.models.models import User, UserRole

def create_admin_user():
    """Create an admin user with password"""
    print("🔐 Admin User Setup")
    print("=" * 50)
    
    # Create database session
    db = SessionLocal()
    try:
        # Check if admin user already exists
        existing_user = db.query(User).filter(User.username == "admin").first()
        if existing_user:
            print(f"✅ Admin user 'admin' already exists")
            return
        
        # Create admin user
        admin_user = User(
            id=str(uuid.uuid4()),
            username="admin",
            email="admin@transparency.com",
            user_role=UserRole.ADMIN,
            organization_id="admin-org",
            is_active=True,
            is_verified=True,
            created_at=datetime.utcnow()
        )
        
        # Set password
        admin_user.set_password("admin123")
        
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print(f"✅ Admin user 'admin' created successfully")
        print(f"   Username: admin")
        print(f"   Password: admin123")
        print(f"   User ID: {admin_user.id}")
        print(f"   Role: {admin_user.user_role}")
        print(f"   Email: {admin_user.email}")
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_admin_user()
