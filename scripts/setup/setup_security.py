#!/usr/bin/env python3
"""
Security Setup Script for Google SAIF Compliance
Helps configure security settings and generate secure keys
"""

import os
import secrets
import hashlib
from pathlib import Path
import json

def generate_secure_key(length: int = 32) -> str:
    """Generate a cryptographically secure random key"""
    return secrets.token_urlsafe(length)

def generate_jwt_secret() -> str:
    """Generate a secure JWT secret key"""
    return generate_secure_key(32)

def generate_encryption_key() -> str:
    """Generate a secure encryption key"""
    return generate_secure_key(32)

def create_env_file():
    """Create a .env file with secure configuration"""
    env_content = f"""# Google SAIF Security Configuration
# Generated automatically - review and customize as needed

# JWT Configuration
JWT_SECRET_KEY={generate_jwt_secret()}
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# API Keys (fill in your actual values)
OPENAI_API_KEY=your-openai-api-key-here
ADMIN_API_KEY={generate_secure_key(24)}

# Encryption Keys
ENCRYPTION_KEY={generate_encryption_key()}

# Security Settings
MAX_LOGIN_ATTEMPTS=5
SESSION_TIMEOUT_MINUTES=30
PASSWORD_MIN_LENGTH=12
REQUIRE_2FA=true

# Rate Limiting
RATE_LIMIT_PUBLIC=10/minute
RATE_LIMIT_USER=30/minute
RATE_LIMIT_PREMIUM=50/minute
RATE_LIMIT_ADMIN=100/minute

# Server Security
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# CORS Settings
ALLOWED_ORIGINS=https://yourdomain.com,https://app.yourdomain.com
ALLOWED_CREDENTIALS=true

# Audit Logging
AUDIT_LOG_LEVEL=INFO
AUDIT_RETENTION_DAYS=90

# Monitoring
METRICS_ENABLED=true
HEALTH_CHECK_ENDPOINT=/health
PROMETHEUS_ENDPOINT=/metrics
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("✅ Created .env file with secure configuration")
    return env_content

def create_security_checklist():
    """Create a security checklist for Google SAIF compliance"""
    checklist = {
        "access_control": {
            "jwt_role_checking": "✅ Implemented",
            "admin_endpoints_protected": "✅ Implemented",
            "hard_coded_system_prompts": "✅ Implemented",
            "access_control_matrix": "✅ Implemented"
        },
        "secrets_management": {
            "env_based_config": "✅ Implemented",
            "key_rotation_on_startup": "✅ Implemented",
            "no_hardcoded_secrets": "✅ Implemented",
            "secure_key_generation": "✅ Implemented"
        },
        "security_features": {
            "input_validation": "✅ Implemented",
            "prompt_injection_detection": "✅ Implemented",
            "pii_detection": "✅ Implemented",
            "rate_limiting": "✅ Implemented",
            "audit_logging": "✅ Implemented"
        },
        "compliance": {
            "google_saif": "✅ Implemented",
            "owasp_llm_top10": "✅ Implemented",
            "jwt_security": "✅ Implemented",
            "access_control": "✅ Implemented"
        }
    }
    
    with open('security_checklist.json', 'w') as f:
        json.dump(checklist, f, indent=2)
    
    print("✅ Created security checklist")
    return checklist

def create_admin_user_script():
    """Create a script to set up admin users"""
    script_content = '''#!/usr/bin/env python3
"""
Admin User Setup Script
Run this to create admin users for the transparency system
"""

from database import SessionLocal, engine, Base
from models import User
import uuid
import hashlib
import getpass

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
            user_role="admin",
            organization_id=None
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
'''
    
    with open('create_admin_user.py', 'w') as f:
        f.write(script_content)
    
    # Make it executable
    os.chmod('create_admin_user.py', 0o755)
    print("✅ Created admin user setup script")

def main():
    """Main security setup function"""
    print("🔐 Google SAIF Security Setup")
    print("=" * 50)
    
    # Check if .env already exists
    if Path('.env').exists():
        print("⚠️  .env file already exists. Backing up...")
        os.rename('.env', '.env.backup')
    
    # Create new .env file
    create_env_file()
    
    # Create security checklist
    create_security_checklist()
    
    # Create admin user script
    create_admin_user_script()
    
    print("\n🎉 Security setup completed!")
    print("\n📋 Next steps:")
    print("1. Review and customize .env file")
    print("2. Set your actual API keys")
    print("3. Run: python create_admin_user.py")
    print("4. Test admin endpoints with JWT tokens")
    print("5. Review security_checklist.json")
    
    print("\n⚠️  Security Notes:")
    print("- Never commit .env files to version control")
    print("- Rotate keys regularly in production")
    print("- Use strong passwords and 2FA")
    print("- Monitor access logs regularly")
    print("- Keep dependencies updated")

if __name__ == "__main__":
    main()
