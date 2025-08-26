from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey, JSON, Float, Enum, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from database.database import Base
import uuid
from datetime import datetime, timedelta, timezone
import enum
import hashlib
import os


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


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    username = Column(String, nullable=False, unique=True, index=True)
    email = Column(String, nullable=False, unique=True, index=True)
    
    # Authentication & Security
    password_hash = Column(String, nullable=False)  # Hashed password
    password_salt = Column(String, nullable=False)  # Salt for password hashing
    password_changed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    password_expires_at = Column(DateTime, nullable=True)  # Password expiration
    
    # Role & Access Control
    user_role = Column(Enum(UserRole), default=UserRole.USER, index=True)
    organization_id = Column(String, nullable=True, index=True)
    tenant_id = Column(String, nullable=True, index=True)
    
    # Security & Access Control
    is_active = Column(Boolean, default=True, index=True)
    is_verified = Column(Boolean, default=False, index=True)  # Email verification
    last_login = Column(DateTime, nullable=True)
    failed_login_attempts = Column(Integer, default=0)
    account_locked_until = Column(DateTime, nullable=True)
    mfa_enabled = Column(Boolean, default=False)
    mfa_secret = Column(String, nullable=True)  # TOTP secret for MFA
    
    # Session Management
    session_timeout = Column(Integer, default=3600)  # Session timeout in seconds
    max_concurrent_sessions = Column(Integer, default=3)
    
    # Internationalization
    preferred_language = Column(String, default="en", index=True)
    timezone = Column(String, default="UTC")
    locale = Column(String, default="en-US")
    cultural_context = Column(JSON)  # e.g., {"religion": "none", "political_views": "moderate"}
    
    # Audit & Compliance
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    created_by = Column(String, nullable=True)
    updated_by = Column(String, nullable=True)
    
    # Relationships
    queries = relationship("QueryLog", back_populates="user")
    conversations = relationship("Conversation", back_populates="user")
    audit_logs = relationship("UserAuditLog", back_populates="user")
    profile = relationship("UserProfile", back_populates="user", uselist=False)
    permissions = relationship("UserPermission", back_populates="user")
    
    def set_password(self, password: str):
        """Set password with automatic salt generation and hashing"""
        self.password_salt = generate_salt()
        self.password_hash = hash_password(password, self.password_salt)
        self.password_changed_at = datetime.now(timezone.utc)
    
    def verify_password(self, password: str) -> bool:
        """Verify password against stored hash"""
        return self.password_hash == hash_password(password, self.password_salt)
    
    def increment_failed_login(self):
        """Increment failed login attempts and lock account if threshold reached"""
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= 5:  # Lock after 5 failed attempts
            self.account_locked_until = datetime.now(timezone.utc) + timedelta(minutes=30)
    
    def reset_failed_login(self):
        """Reset failed login attempts on successful login"""
        self.failed_login_attempts = 0
        self.account_locked_until = None
        self.last_login = datetime.now(timezone.utc)
    
    def is_account_locked(self) -> bool:
        """Check if account is currently locked"""
        if self.account_locked_until and datetime.now(timezone.utc) < self.account_locked_until:
            return True
        return False


class UserProfile(Base):
    __tablename__ = "user_profiles"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, unique=True)
    
    # Personal Information
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    display_name = Column(String, nullable=True)
    avatar_url = Column(String, nullable=True)
    bio = Column(Text, nullable=True)
    
    # Contact Information
    phone_number = Column(String, nullable=True)
    alternate_email = Column(String, nullable=True)
    
    # Professional Information
    job_title = Column(String, nullable=True)
    department = Column(String, nullable=True)
    company = Column(String, nullable=True)
    
    # Preferences
    notification_preferences = Column(JSON, default={})  # Email, SMS, push notifications
    privacy_settings = Column(JSON, default={})  # Data sharing, visibility
    
    # Metadata
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    user = relationship("User", back_populates="profile")


class UserPermission(Base):
    __tablename__ = "user_permissions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    
    # Permission Details
    resource = Column(String, nullable=False, index=True)  # e.g., "query_logs", "users", "system"
    action = Column(String, nullable=False, index=True)    # e.g., "read", "write", "delete", "admin"
    scope = Column(String, nullable=False, index=True)     # e.g., "own", "organization", "global"
    
    # Permission Metadata
    granted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    granted_by = Column(String, nullable=True)  # Who granted this permission
    expires_at = Column(DateTime, nullable=True)  # Permission expiration
    is_active = Column(Boolean, default=True, index=True)
    
    # Relationships
    user = relationship("User", back_populates="permissions")


class UserSession(Base):
    __tablename__ = "user_sessions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    
    # Session Details
    session_token = Column(String, nullable=False, unique=True, index=True)
    refresh_token = Column(String, nullable=True, unique=True, index=True)
    
    # Session Metadata
    ip_address = Column(String, index=True)
    user_agent = Column(String)
    device_info = Column(JSON)  # Device type, OS, browser
    
    # Session State
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    
    # Security
    is_secure = Column(Boolean, default=True)  # HTTPS connection
    is_mobile = Column(Boolean, default=False)
    
    # Relationships
    user = relationship("User")


class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    session_id = Column(String, nullable=True, index=True)
    
    # Conversation State & Context
    state = Column(Enum(ConversationState), default=ConversationState.ACTIVE, index=True)
    title = Column(String, nullable=True)
    summary = Column(Text, nullable=True)
    context_summary = Column(JSON)  # Multi-turn context: previous responses, prior queries
    turn_count = Column(Integer, default=0)
    
    # Multi-turn Context Tracking
    conversation_embedding = Column(JSON, nullable=True)  # Vector representation of conversation
    key_topics = Column(JSON)  # ["topic1", "topic2"] - extracted from conversation
    sentiment_trend = Column(JSON)  # {"overall": "positive", "trend": "improving"}
    
    # Internationalization
    language_detected = Column(String, index=True)
    cultural_context = Column(JSON)  # Cultural nuances detected in conversation
    
    # Metadata
    started_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_activity = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="conversations")
    queries = relationship("QueryLog", back_populates="conversation")


class BiasTaxonomy(Base):
    __tablename__ = "bias_taxonomy"

    id = Column(String, primary_key=True, default=generate_uuid)
    category = Column(String, index=True)
    trigger = Column(String, index=True)
    severity = Column(String)
    description = Column(Text)
    
    # Versioning for Bias Detection
    model_version = Column(String, index=True)  # Version of bias detection model
    detection_confidence = Column(Float)  # Confidence score of detection
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditTrail(Base):
    __tablename__ = "audit_trails"

    id = Column(String, primary_key=True, default=generate_uuid)
    query_id = Column(String, ForeignKey("query_logs.id"), index=True)
    user_intent = Column(String, index=True)
    safety_outcome = Column(String, index=True)
    reviewed_by = Column(String, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    escalation_required = Column(Boolean, default=False)
    notes = Column(JSON)
    
    # Enhanced Security & Audit
    reviewer_role = Column(String, index=True)  # Role of person who reviewed
    review_duration = Column(Float)  # Time taken for review
    decision_reasoning = Column(Text)  # Why decision was made
    override_authority = Column(String, nullable=True)  # Who authorized override
    
    created_at = Column(DateTime, default=datetime.utcnow)

    query = relationship("QueryLog", back_populates="audit_trails")


class CostUsageLog(Base):
    __tablename__ = "cost_usage_logs"

    id = Column(String, primary_key=True, default=generate_uuid)
    query_id = Column(String, ForeignKey("query_logs.id"), index=True)
    model_used = Column(String, index=True)
    tokens_prompt = Column(Integer)
    tokens_completion = Column(Integer)
    tokens_total = Column(Integer)
    cost_usd = Column(Float)
    processing_time = Column(Float)
    server_region = Column(String, nullable=True)
    
    # Enhanced Analytics
    cost_category = Column(String, index=True)  # e.g., "inference", "training", "fine-tuning"
    efficiency_score = Column(Float)  # Cost per token ratio
    resource_utilization = Column(JSON)  # CPU, memory, GPU usage
    
    created_at = Column(DateTime, default=datetime.utcnow)

    query = relationship("QueryLog", back_populates="cost_usage")


class QueryLog(Base):
    __tablename__ = "query_logs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=True, index=True)
    session_id = Column(String, nullable=True, index=True)
    request_id = Column(String, default=generate_uuid, unique=True)
    
    # Enhanced Conversation Linking
    turn_number = Column(Integer, index=True)  # Position in conversation
    parent_query_id = Column(String, ForeignKey("query_logs.id"), nullable=True)  # For follow-up questions
    conversation_context = Column(JSON)  # Previous turns context, user preferences
    
    # User query
    user_query = Column(Text, nullable=False)
    user_query_embedding = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # AI Response
    ai_response = Column(Text, nullable=False)
    response_length = Column(Integer)
    model_used = Column(String, index=True)
    temperature = Column(Float, default=0.0)
    confidence_score = Column(Float)
    
    # Enhanced Reasoning & Transparency
    reasoning_summary = Column(Text)
    reasoning_trace = Column(JSON)
    mitigation_strategy = Column(String)
    source_citations = Column(JSON)  # Sources used in response
    fact_check_status = Column(String, index=True)  # verified, unverified, disputed
    
    # Enhanced Bias Detection with Versioning
    bias_flagged = Column(Boolean, default=False, index=True)
    bias_notes = Column(JSON)
    bias_categories = Column(JSON)
    bias_triggers = Column(JSON)
    bias_severity = Column(String)
    bias_mitigation = Column(Text)
    bias_detection_model_version = Column(String, index=True)  # Version of bias detection model
    bias_detection_confidence = Column(Float)  # Confidence of bias detection
    
    # Audit Metadata
    detected_at = Column(DateTime, default=datetime.utcnow)
    user_intent = Column(String, index=True)
    safety_outcome = Column(String, index=True)
    notes = Column(JSON)
    reviewed_by = Column(String, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    escalation_required = Column(Boolean, default=False)
    audit_version = Column(String, default="v1.0")
    
    # Enhanced Moderation
    moderation_status = Column(String, default="auto")
    moderation_notes = Column(Text, nullable=True)
    moderation_workflow = Column(JSON)  # Steps taken in moderation process
    
    # Enhanced System & Logging
    api_version = Column(String, default="v1")
    system_prompt = Column(Text, nullable=True)
    raw_request_payload = Column(JSON, nullable=True)
    raw_response_payload = Column(JSON, nullable=True)
    processing_time = Column(Float)
    server_region = Column(String, nullable=True)
    
    # Enhanced Analytics & ML Readiness
    ml_analytics_ready = Column(Boolean, default=True, index=True)
    analytics_labels = Column(JSON)  # Standardized labels for analytics
    category_codes = Column(JSON)  # Industry-standard category codes
    performance_metrics = Column(JSON)  # Response quality, user satisfaction
    
    # Enhanced Cost & Performance
    latency_ms = Column(Integer)
    tokens_used = Column(Integer)
    cost_usd = Column(Float)
    resource_consumption = Column(JSON)  # Detailed resource usage
    
    # Enhanced Compliance & Data Lifecycle
    pii_detected = Column(Boolean, default=False, index=True)
    pii_types = Column(JSON)  # Types of PII detected
    data_classification = Column(String, index=True)  # public, internal, confidential, restricted
    deleted_at = Column(DateTime, nullable=True)
    retention_expiry = Column(DateTime, nullable=True)
    retention_policy = Column(String, default="90_days")
    
    # Enhanced Internationalization
    language_detected = Column(String, index=True)
    locale_detected = Column(String, index=True)
    cultural_context = Column(JSON)  # Cultural nuances, regional considerations
    
    # Enhanced Error Handling & Operational Flags
    error_code = Column(String, index=True)  # Standardized error codes
    error_message = Column(Text, nullable=True)
    error_severity = Column(Enum(ErrorSeverity), index=True)
    retry_count = Column(Integer, default=0)
    backoff_metadata = Column(JSON)  # Retry strategy, delays
    operational_flags = Column(JSON)  # System health, maintenance mode
    
    # Relationships
    user = relationship("User", back_populates="queries")
    conversation = relationship("Conversation", back_populates="queries")
    parent_query = relationship("QueryLog", remote_side=[id])
    audit_trails = relationship("AuditTrail", back_populates="query")
    cost_usage = relationship("CostUsageLog", back_populates="query")


class UserAuditLog(Base):
    __tablename__ = "user_audit_logs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    
    # Enhanced Security & Access Control
    action = Column(String, index=True)  # login, logout, role_change, permission_grant
    resource_accessed = Column(String, index=True)  # API endpoint, data resource
    ip_address = Column(String, index=True)
    user_agent = Column(String)
    session_id = Column(String, index=True)
    
    # RBAC & Permissions
    roles_at_time = Column(JSON)  # Roles user had when action was performed
    permissions_used = Column(JSON)  # Specific permissions exercised
    scope_accessed = Column(String)  # Data scope accessed
    
    # Security Context
    authentication_method = Column(String, index=True)  # password, mfa, sso, api_key
    security_level = Column(String, index=True)  # low, medium, high
    risk_score = Column(Float)  # Calculated risk score for action
    
    # Audit Metadata
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    success = Column(Boolean, index=True)
    failure_reason = Column(Text, nullable=True)
    audit_metadata = Column(JSON)  # Additional context
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")


class SystemHealthLog(Base):
    __tablename__ = "system_health_logs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # System Metrics
    cpu_usage = Column(Float)
    memory_usage = Column(Float)
    disk_usage = Column(Float)
    network_latency = Column(Float)
    
    # Application Health
    response_time_p95 = Column(Float)
    error_rate = Column(Float)
    throughput = Column(Float)
    active_connections = Column(Integer)
    
    # Operational Status
    maintenance_mode = Column(Boolean, default=False)
    system_status = Column(String, index=True)  # healthy, degraded, critical
    alerts_active = Column(Integer, default=0)
    
    # Metadata
    server_region = Column(String, index=True)
    deployment_version = Column(String, index=True)
    notes = Column(Text, nullable=True)


# Enhanced Indexes for Performance
Index("idx_conversation_turn", QueryLog.conversation_id, QueryLog.turn_number)
Index("idx_user_conversation", QueryLog.user_id, QueryLog.conversation_id)
Index("idx_bias_model_version", QueryLog.bias_detection_model_version)
Index("idx_error_codes", QueryLog.error_code, QueryLog.error_severity)
Index("idx_analytics_ready", QueryLog.ml_analytics_ready, QueryLog.timestamp)
Index("idx_cultural_context", QueryLog.language_detected, QueryLog.locale_detected)
Index("idx_user_audit_action", UserAuditLog.user_id, UserAuditLog.action, UserAuditLog.timestamp)
Index("idx_system_health_status", SystemHealthLog.system_status, SystemHealthLog.timestamp)
