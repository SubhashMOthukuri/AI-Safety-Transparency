#!/usr/bin/env python3
"""
Authentication API Module
Provides user registration, login, logout, and token refresh functionality
"""

import os
import jwt
import uuid
import hashlib
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from database.database import get_db
from database.crud import create_user, get_user_by_username, get_user_by_email, get_user_by_id
from models.models import User, UserRole, generate_salt, hash_password
from pydantic import BaseModel
from typing import Optional
import json

# JWT Configuration with persistent secret management
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

# Persistent JWT secret management
def get_or_create_jwt_secret():
    """Get JWT secret from file or create persistent one"""
    secret_file = "jwt_secret.key"
    
    # Try to load existing secret
    if os.path.exists(secret_file):
        try:
            with open(secret_file, "r") as f:
                secret = f.read().strip()
                if len(secret) >= 32:  # Ensure minimum length
                    return secret
        except Exception as e:
            print(f"Warning: Could not read JWT secret file: {e}")
    
    # Create new persistent secret
    import secrets
    new_secret = secrets.token_urlsafe(32)
    
    try:
        with open(secret_file, "w") as f:
            f.write(new_secret)
        print(f"✅ Created persistent JWT secret: {secret_file}")
        return new_secret
    except Exception as e:
        print(f"⚠️  Warning: Could not save JWT secret to file: {e}")
        print(f"⚠️  Using temporary secret (will reset on server restart)")
        return secrets.token_urlsafe(32)

# Get JWT secret from environment or create persistent one
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or get_or_create_jwt_secret()

# Security scheme
security = HTTPBearer()

# Create router
auth_router = APIRouter(prefix="/auth", tags=["Authentication"])

# Request/Response Models
class UserRegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    organization_id: Optional[str] = None

class UserLoginRequest(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    user_role: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    organization_id: Optional[str] = None
    is_active: bool
    created_at: str

class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse

class TokenRefreshRequest(BaseModel):
    refresh_token: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

# Utility Functions
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create access token with persistent secret"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict):
    """Create refresh token with longer expiry"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt

def verify_token(token: str, token_type: str = "access"):
    """Verify JWT token with proper error handling"""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        
        # Check token type
        if payload.get("type") != token_type:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token type. Expected {token_type}"
            )
        
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

# These functions are imported from models.py, so we don't need to redefine them here

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Get current authenticated user from JWT token"""
    try:
        # Verify the token
        payload = verify_token(credentials.credentials, "access")
        
        # Extract user ID
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload"
            )
        
        # Get user from database
        user = get_user_by_id(db, user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        # Check if user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is disabled"
            )
        
        return user
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        # Log unexpected errors
        print(f"Unexpected error in get_current_user: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed"
        )

# Authentication Endpoints
@auth_router.post("/register", response_model=UserResponse)
async def register_user(request: UserRegisterRequest, db = Depends(get_db)):
    """Register a new user"""
    try:
        # Check if username already exists
        existing_user = get_user_by_username(db, request.username)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered"
            )
        
        # Check if email already exists
        existing_email = get_user_by_email(db, request.email)
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Generate salt and hash password
        salt = generate_salt()
        password_hash = hash_password(request.password, salt)
        
        # Create user
        user = User(
            id=str(uuid.uuid4()),
            username=request.username,
            email=request.email,
            password_hash=password_hash,
            password_salt=salt,
            user_role=UserRole.USER,  # Regular user role
            organization_id=request.organization_id,
            is_active=True,
            is_verified=False  # Email verification can be added later
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            user_role=user.user_role.value,
            first_name=request.first_name,
            last_name=request.last_name,
            organization_id=user.organization_id,
            is_active=user.is_active,
            created_at=user.created_at.isoformat()
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )

@auth_router.post("/login", response_model=LoginResponse)
async def login_user(request: UserLoginRequest, db = Depends(get_db)):
    """Login user and return JWT tokens"""
    try:
        # Find user by username
        user = get_user_by_username(db, request.username)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Verify password
        if not user.verify_password(request.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Check if user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is disabled"
            )
        
        # Create tokens
        token_data = {
            "sub": user.id,
            "username": user.username,
            "user_role": user.user_role.value,
            "organization_id": user.organization_id
        }
        
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)
        
        # Update last login
        user.last_login = datetime.now(timezone.utc)
        
        # Log the login action
        try:
            from models.models import UserAuditLog
            audit_log = UserAuditLog(
                user_id=user.id,
                action="login",
                resource_accessed="auth/login",
                ip_address="127.0.0.1",  # TODO: Get real IP from request
                user_agent="API Client",
                session_id="login_session",
                roles_at_time=[user.user_role.value],
                permissions_used=["authentication"],
                scope_accessed="auth",
                authentication_method="password",
                security_level="medium",
                risk_score=0.0,
                timestamp=datetime.now(timezone.utc),
                success=True,
                failure_reason=None,
                audit_metadata={"login_method": "password"}
            )
            db.add(audit_log)
        except Exception as e:
            print(f"Failed to log login action: {e}")
            # Don't fail login if audit logging fails
        
        db.commit()
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse(
                id=user.id,
                username=user.username,
                email=user.email,
                user_role=user.user_role.value,
                first_name=None,  # Can be added to user profile later
                last_name=None,   # Can be added to user profile later
                organization_id=user.organization_id,
                is_active=user.is_active,
                created_at=user.created_at.isoformat()
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )

@auth_router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db)
):
    """Refresh access token using refresh token"""
    try:
        # Verify refresh token
        payload = verify_token(refresh_token, "refresh")
        
        # Extract user ID
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # Get user from database
        user = get_user_by_id(db, user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        # Create new access token
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={
                "sub": user.id,
                "username": user.username,
                "user_role": user.user_role.value,
                "organization_id": user.organization_id
            },
            expires_delta=access_token_expires
        )
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error refreshing token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token refresh failed"
        )

@auth_router.post("/logout")
async def logout_user(current_user: User = Depends(get_current_user)):
    """Logout user (token invalidation can be implemented later)"""
    return {"message": "Successfully logged out"}

@auth_router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        user_role=current_user.user_role.value,
        first_name=None,
        last_name=None,
        organization_id=current_user.organization_id,
        is_active=current_user.is_active,
        created_at=current_user.created_at.isoformat()
    )

@auth_router.get("/token-status")
async def get_token_status(current_user: User = Depends(get_current_user)):
    """Get current token status and user info"""
    return {
        "status": "valid",
        "user_id": current_user.id,
        "username": current_user.username,
        "user_role": current_user.user_role.value,
        "organization_id": current_user.organization_id,
        "is_active": current_user.is_active,
        "message": "Token is valid and active"
    }
