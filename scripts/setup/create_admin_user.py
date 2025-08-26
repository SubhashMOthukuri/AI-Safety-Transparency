#!/usr/bin/env python3
"""
Admin User Setup Script
Run this to create admin users for the transparency system
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from database.database import SessionLocal, engine, Base
from models.models import User, UserRole
import uuid
import hashlib
import getpass
from datetime import datetime

def create_admin_user():
    """Create an admin user interactively"""
    print("🔐 Admin User Setup")
    print("=" * 50)
    
    # Get user input
    username = input("Enter admin username: ").strip()
    email = input("Enter admin email: ").strip()
    
    if not username or not email:
        print("❌ Username and email are required")
        return
    
    # Create database session
    db = SessionLocal()
    try:
        # Check if user already exists
        existing_user = db.query(User).filter(User.username == username).first()
        if existing_user:
            print(f"❌ User '{username}' already exists")
            return
        
        # Create admin user
        admin_user = User(
            id=str(uuid.uuid4()),
            username=username,
            email=email,
            user_role=UserRole.ADMIN,
            organization_id="admin-org",
            is_active=True,
            is_verified=True,
            created_at=datetime.utcnow()
        )
        
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print(f"✅ Admin user '{username}' created successfully")
        print(f"   User ID: {admin_user.id}")
        print(f"   Role: {admin_user.user_role}")
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_admin_user()
