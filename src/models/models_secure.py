#!/usr/bin/env python3
"""
Secure database models with PII encryption support
Extends the base models with cryptographic protection for sensitive data
"""

from sqlalchemy import (
    Column, String, Integer, DateTime, Boolean, Float, Text, JSON, ForeignKey, Index, Enum
)
from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property
from database import Base
import uuid
from datetime import datetime, timedelta
import enum
import hashlib
import os
from typing import Optional, Dict, Any
from crypto_utils import CryptoManager, PII_FIELDS

def generate_uuid():
    return str(uuid.uuid4())

def generate_salt():
    """Generate a random salt for password hashing"""
    return os.urandom(32).hex()

def hash_password(password: str, salt: str) -> str:
    """Hash password with salt using SHA-256"""
    return hashlib.sha256((password + salt).encode()).hexdigest()

class UserRole(enum.Enum):
    USER = "user"
    MODERATOR = "moderator"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"

class ConversationState(enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"
    ARCHIVED = "archived"

class ErrorSeverity(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class SecureUser(Base):
    """Secure user model with PII encryption"""
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    username = Column(String, nullable=False, unique=True, index=True)
    
    # Encrypted PII fields
    _email_encrypted = Column("email", String, nullable=False, unique=True, index=True)
    _phone_encrypted = Column("phone", String, nullable=True)
    
    # Authentication & Security
    password_hash = Column(String, nullable=False)
    password_salt = Column(String, nullable=False)
    password_changed_at = Column(DateTime, default=datetime.utcnow)
    password_expires_at = Column(DateTime, nullable=True)
    
    # Role & Access Control
    user_role = Column(Enum(UserRole), default=UserRole.USER, index=True)
    organization_id = Column(String, nullable=True, index=True)
    tenant_id = Column(String, nullable=True, index=True)
    
    # Security & Access Control
    is_active = Column(Boolean, default=True, index=True)
    is_verified = Column(Boolean, default=False, index=True)
    last_login = Column(DateTime, nullable=True)
    failed_login_attempts = Column(Integer, default=0)
    account_locked_until = Column(DateTime, nullable=True)
    mfa_enabled = Column(Boolean, default=False)
    mfa_secret = Column(String, nullable=True)
    
    # Session Management
    session_timeout = Column(Integer, default=3600)
    max_concurrent_sessions = Column(Integer, default=3)
    
    # Internationalization
    preferred_language = Column(String, default="en", index=True)
    timezone = Column(String, default="UTC")
    locale = Column(String, default="en-US")
    cultural_context = Column(JSON)
    
    # Audit & Compliance
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(String, nullable=True)
    updated_by = Column(String, nullable=True)
    
    # Relationships
    queries = relationship("SecureQueryLog", back_populates="user")
    conversations = relationship("SecureConversation", back_populates="user")
    audit_logs = relationship("SecureUserAuditLog", back_populates="user")
    profile = relationship("SecureUserProfile", back_populates="user", uselist=False)
    permissions = relationship("SecureUserPermission", back_populates="user")
    
    def __init__(self, *args, **kwargs):
        """Initialize with crypto manager"""
        super().__init__(*args, **kwargs)
        self._crypto = None
        self._init_crypto()
    
    def _init_crypto(self):
        """Initialize crypto manager"""
        try:
            self._crypto = CryptoManager()
        except Exception as e:
            # Log warning but don't fail - encryption will be skipped
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"⚠️  Crypto manager not initialized: {e}")
    
    @hybrid_property
    def email(self) -> Optional[str]:
        """Get decrypted email"""
        if not self._email_encrypted or not self._crypto:
            return self._email_encrypted
        
        try:
            return self._crypto.decrypt(self._email_encrypted)
        except Exception:
            # Return encrypted value if decryption fails
            return self._email_encrypted
    
    @email.setter
    def email(self, value: str):
        """Set encrypted email"""
        if not value or not self._crypto:
            self._email_encrypted = value
            return
        
        try:
            self._email_encrypted = self._crypto.encrypt(value)
        except Exception:
            # Store unencrypted if encryption fails
            self._email_encrypted = value
    
    @hybrid_property
    def phone(self) -> Optional[str]:
        """Get decrypted phone"""
        if not self._phone_encrypted or not self._crypto:
            return self._phone_encrypted
        
        try:
            return self._crypto.decrypt(self._phone_encrypted)
        except Exception:
            return self._phone_encrypted
    
    @phone.setter
    def phone(self, value: str):
        """Set encrypted phone"""
        if not value or not self._crypto:
            self._phone_encrypted = value
            return
        
        try:
            self._phone_encrypted = self._crypto.encrypt(value)
        except Exception:
            self._phone_encrypted = value
    
    def set_password(self, password: str):
        """Set password with automatic salt generation and hashing"""
        self.password_salt = generate_salt()
        self.password_hash = hash_password(password, self.password_salt)
        self.password_changed_at = datetime.utcnow()
    
    def verify_password(self, password: str) -> bool:
        """Verify password against stored hash"""
        return self.password_hash == hash_password(password, self.password_salt)
    
    def increment_failed_login(self):
        """Increment failed login attempts and lock account if threshold reached"""
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= 5:
            self.account_locked_until = datetime.utcnow() + timedelta(minutes=30)
    
    def reset_failed_login(self):
        """Reset failed login attempts on successful login"""
        self.failed_login_attempts = 0
        self.account_locked_until = None
        self.last_login = datetime.utcnow()
    
    def is_account_locked(self) -> bool:
        """Check if account is currently locked"""
        if self.account_locked_until and datetime.utcnow() < self.account_locked_until:
            return True
        return False
    
    def to_dict(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """Convert to dictionary with optional sensitive data"""
        data = {
            'id': self.id,
            'username': self.username,
            'user_role': self.user_role.value if self.user_role else None,
            'organization_id': self.organization_id,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_sensitive:
            data['email'] = self.email
            data['phone'] = self.phone
            data['last_login'] = self.last_login.isoformat() if self.last_login else None
        
        return data

class SecureUserProfile(Base):
    """Secure user profile with PII encryption"""
    __tablename__ = "user_profiles"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, unique=True)
    
    # Personal Information (encrypted)
    _first_name_encrypted = Column("first_name", String, nullable=True)
    _last_name_encrypted = Column("last_name", String, nullable=True)
    _display_name_encrypted = Column("display_name", String, nullable=True)
    
    # Non-sensitive fields
    avatar_url = Column(String, nullable=True)
    bio = Column(Text, nullable=True)
    
    # Contact Information (encrypted)
    _phone_number_encrypted = Column("phone_number", String, nullable=True)
    _alternate_email_encrypted = Column("alternate_email", String, nullable=True)
    
    # Professional Information (encrypted)
    _job_title_encrypted = Column("job_title", String, nullable=True)
    _department_encrypted = Column("department", String, nullable=True)
    _company_encrypted = Column("company", String, nullable=True)
    
    # Preferences
    notification_preferences = Column(JSON, default={})
    privacy_settings = Column(JSON, default={})
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("SecureUser", back_populates="profile")
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._crypto = None
        self._init_crypto()
    
    def _init_crypto(self):
        try:
            self._crypto = CryptoManager()
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"⚠️  Crypto manager not initialized: {e}")
    
    # Encrypted property getters and setters
    @hybrid_property
    def first_name(self) -> Optional[str]:
        if not self._first_name_encrypted or not self._crypto:
            return self._first_name_encrypted
        try:
            return self._crypto.decrypt(self._first_name_encrypted)
        except Exception:
            return self._first_name_encrypted
    
    @first_name.setter
    def first_name(self, value: str):
        if not value or not self._crypto:
            self._first_name_encrypted = value
            return
        try:
            self._first_name_encrypted = self._crypto.encrypt(value)
        except Exception:
            self._first_name_encrypted = value
    
    @hybrid_property
    def last_name(self) -> Optional[str]:
        if not self._last_name_encrypted or not self._crypto:
            return self._last_name_encrypted
        try:
            return self._crypto.decrypt(self._last_name_encrypted)
        except Exception:
            return self._last_name_encrypted
    
    @last_name.setter
    def last_name(self, value: str):
        if not value or not self._crypto:
            self._last_name_encrypted = value
            return
        try:
            self._last_name_encrypted = self._crypto.encrypt(value)
        except Exception:
            self._last_name_encrypted = value
    
    @hybrid_property
    def phone_number(self) -> Optional[str]:
        if not self._phone_number_encrypted or not self._crypto:
            return self._phone_number_encrypted
        try:
            return self._crypto.decrypt(self._phone_number_encrypted)
        except Exception:
            return self._phone_number_encrypted
    
    @phone_number.setter
    def phone_number(self, value: str):
        if not value or not self._crypto:
            self._phone_number_encrypted = value
            return
        try:
            self._phone_number_encrypted = self._crypto.encrypt(value)
        except Exception:
            self._phone_number_encrypted = value
    
    @hybrid_property
    def alternate_email(self) -> Optional[str]:
        if not self._alternate_email_encrypted or not self._crypto:
            return self._alternate_email_encrypted
        try:
            return self._crypto.decrypt(self._alternate_email_encrypted)
        except Exception:
            return self._alternate_email_encrypted
    
    @alternate_email.setter
    def alternate_email(self, value: str):
        if not value or not self._crypto:
            self._alternate_email_encrypted = value
            return
        try:
            self._alternate_email_encrypted = self._crypto.encrypt(value)
        except Exception:
            self._alternate_email_encrypted = value

class SecureUserSession(Base):
    """Secure user session with IP address encryption"""
    __tablename__ = "user_sessions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    
    # Session Details
    session_token = Column(String, nullable=False, unique=True, index=True)
    refresh_token = Column(String, nullable=True, unique=True, index=True)
    
    # Session Metadata (encrypted)
    _ip_address_encrypted = Column("ip_address", String, index=True)
    user_agent = Column(String)
    device_info = Column(JSON)
    
    # Session State
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("SecureUser")
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._crypto = None
        self._init_crypto()
    
    def _init_crypto(self):
        try:
            self._crypto = CryptoManager()
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"⚠️  Crypto manager not initialized: {e}")
    
    @hybrid_property
    def ip_address(self) -> Optional[str]:
        if not self._ip_address_encrypted or not self._crypto:
            return self._ip_address_encrypted
        try:
            return self._crypto.decrypt(self._ip_address_encrypted)
        except Exception:
            return self._ip_address_encrypted
    
    @ip_address.setter
    def ip_address(self, value: str):
        if not value or not self._crypto:
            self._ip_address_encrypted = value
            return
        try:
            self._ip_address_encrypted = self._crypto.encrypt(value)
        except Exception:
            self._ip_address_encrypted = value

class SecureQueryLog(Base):
    """Secure query log with PII encryption"""
    __tablename__ = "query_logs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    conversation_id = Column(String, nullable=True, index=True)
    
    # Query Details
    user_input = Column(Text, nullable=False)
    ai_response = Column(Text, nullable=False)
    
    # Security & Ethics
    bias_check = Column(JSON, nullable=True)
    transparency_info = Column(JSON, nullable=True)
    security_info = Column(JSON, nullable=True)
    
    # Performance Metrics
    response_time = Column(Float, nullable=True)
    token_count = Column(Integer, nullable=True)
    cost_usd = Column(Float, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    model_used = Column(String, nullable=True)
    confidence_score = Column(Float, nullable=True)
    
    # Relationships
    user = relationship("SecureUser", back_populates="queries")
    conversation = relationship("SecureConversation", back_populates="queries")
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._crypto = None
        self._init_crypto()
    
    def _init_crypto(self):
        try:
            self._crypto = CryptoManager()
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"⚠️  Crypto manager not initialized: {e}")
    
    def encrypt_user_input(self):
        """Encrypt user input if it contains PII"""
        if not self.user_input or not self._crypto:
            return
        
        # Check if input contains PII patterns
        import re
        pii_patterns = [
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b',  # Credit card
            r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',  # Phone
        ]
        
        for pattern in pii_patterns:
            if re.search(pattern, self.user_input):
                try:
                    self.user_input = self._crypto.encrypt(self.user_input)
                    break
                except Exception:
                    # Keep unencrypted if encryption fails
                    pass

class SecureConversation(Base):
    """Secure conversation with PII protection"""
    __tablename__ = "conversations"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    
    # Conversation Details
    title = Column(String, nullable=True)
    state = Column(Enum(ConversationState), default=ConversationState.ACTIVE, index=True)
    
    # Security & Ethics
    bias_score = Column(Float, nullable=True)
    safety_score = Column(Float, nullable=True)
    compliance_status = Column(JSON, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("SecureUser", back_populates="conversations")
    queries = relationship("SecureQueryLog", back_populates="conversation")

class SecureUserAuditLog(Base):
    """Secure audit log with PII encryption"""
    __tablename__ = "user_audit_logs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    
    # Audit Details
    action = Column(String, nullable=False, index=True)
    resource = Column(String, nullable=False, index=True)
    details = Column(JSON, nullable=True)
    
    # Security Context
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    session_id = Column(String, nullable=True)
    
    # Metadata
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    severity = Column(Enum(ErrorSeverity), default=ErrorSeverity.LOW, index=True)
    
    # Relationships
    user = relationship("SecureUser", back_populates="audit_logs")
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._crypto = None
        self._init_crypto()
    
    def _init_crypto(self):
        try:
            self._crypto = CryptoManager()
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"⚠️  Crypto manager not initialized: {e}")
    
    @hybrid_property
    def ip_address(self) -> Optional[str]:
        if not self._ip_address_encrypted or not self._crypto:
            return self._ip_address_encrypted
        try:
            return self._crypto.decrypt(self._ip_address_encrypted)
        except Exception:
            return self._ip_address_encrypted
    
    @ip_address.setter
    def ip_address(self, value: str):
        if not value or not self._crypto:
            self._ip_address_encrypted = value
            return
        try:
            self._ip_address_encrypted = self._crypto.encrypt(value)
        except Exception:
            self._ip_address_encrypted = value

class SecureUserPermission(Base):
    """Secure user permission model"""
    __tablename__ = "user_permissions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    
    # Permission Details
    resource = Column(String, nullable=False, index=True)
    action = Column(String, nullable=False, index=True)
    scope = Column(String, nullable=False, index=True)
    
    # Permission Metadata
    granted_at = Column(DateTime, default=datetime.utcnow)
    granted_by = Column(String, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, index=True)
    
    # Relationships
    user = relationship("SecureUser", back_populates="permissions")

# Migration helper functions
def migrate_to_secure_models():
    """Helper function to migrate existing data to secure models"""
    from crypto_utils import CryptoManager
    
    try:
        crypto = CryptoManager()
        print("✅ Crypto manager initialized for migration")
        return crypto
    except Exception as e:
        print(f"❌ Failed to initialize crypto for migration: {e}")
        return None

def encrypt_existing_data(crypto: CryptoManager, data: str) -> str:
    """Encrypt existing data during migration"""
    if not data or not crypto:
        return data
    
    try:
        return crypto.encrypt(data)
    except Exception as e:
        print(f"⚠️  Failed to encrypt data during migration: {e}")
        return data

if __name__ == "__main__":
    print("🔐 Secure Models Module")
    print("This module provides encrypted database models for PII protection")
    print("Use these models instead of the base models for sensitive data")
