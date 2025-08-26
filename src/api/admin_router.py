#!/usr/bin/env python3
"""
Admin Router Module
Provides admin-only endpoints for system management
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from database.database import get_db
from models.models import User, UserRole
from api.auth import get_current_user
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Create admin router
admin_router = APIRouter(prefix="/admin", tags=["Admin"])

# Response Models
class UserListResponse(BaseModel):
    id: str
    username: str
    email: str
    user_role: str
    is_active: bool
    created_at: str
    last_login: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    organization_id: Optional[str] = None

class UserListPaginatedResponse(BaseModel):
    users: List[UserListResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

# Request Models
class UserCreateRequest(BaseModel):
    username: str
    email: str
    password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: str = "user"
    organization_id: Optional[str] = None
    is_active: bool = True

# Helper function to check if user is admin
async def require_admin_role(current_user: User = Depends(get_current_user)):
    """Dependency to ensure user has admin or super admin role"""
    if current_user.user_role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required. Only ADMIN and SUPER_ADMIN users can access this endpoint."
        )
    return current_user

def log_admin_action(db: Session, user_id: str, action: str, resource: str, success: bool, details: str = None):
    """Log admin action for audit trail"""
    try:
        from models.models import UserAuditLog
        from datetime import datetime
        
        audit_log = UserAuditLog(
            user_id=user_id,
            action=action,
            resource_accessed=resource,
            ip_address="127.0.0.1",  # TODO: Get real IP from request
            user_agent="Admin API",
            session_id="admin_session",
            roles_at_time=["admin"],
            permissions_used=["admin_access"],
            scope_accessed="system",
            authentication_method="jwt",
            security_level="high",
            risk_score=0.1,
            timestamp=datetime.utcnow(),
            success=success,
            failure_reason=None if success else details,
            audit_metadata={"details": details} if details else {}
        )
        
        db.add(audit_log)
        db.flush()  # Flush to ensure the audit log is saved in the current transaction
        
    except Exception as e:
        logger.error(f"Failed to log admin action: {str(e)}")
        # Don't fail the main operation if audit logging fails

@admin_router.get("/system/users/list", response_model=UserListPaginatedResponse)
async def list_all_users(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Number of users per page"),
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """
    List all users with pagination (Admin only)
    
    This endpoint returns a paginated list of all users in the system.
    Only ADMIN and SUPER_ADMIN users can access this endpoint.
    """
    try:
        # Calculate offset for pagination
        offset = (page - 1) * page_size
        
        # Get total count of users
        total_users = db.query(User).count()
        
        # Get users with pagination
        users = db.query(User).offset(offset).limit(page_size).all()
        
        # Calculate total pages
        total_pages = (total_users + page_size - 1) // page_size
        
        # Log the admin action directly in the same function
        logger.info(f"About to log admin action: list_users for user {current_user.username}")
        try:
            from models.models import UserAuditLog
            from datetime import datetime
            
            audit_log = UserAuditLog(
                user_id=current_user.id,
                action="list_users",
                resource_accessed="admin/users",
                ip_address="127.0.0.1",
                user_agent="Admin API",
                session_id="admin_session",
                roles_at_time=["admin"],
                permissions_used=["admin_access"],
                scope_accessed="system",
                authentication_method="jwt",
                security_level="high",
                risk_score=0.1,
                timestamp=datetime.utcnow(),
                success=True,
                failure_reason=None,
                audit_metadata={"details": f"Listed {len(users)} users (page {page}, total {total_users})"}
            )
            
            db.add(audit_log)
            logger.info(f"Audit log added to session")
            
        except Exception as e:
            logger.error(f"Failed to log admin action: {str(e)}")
            # Don't fail the main operation if audit logging fails
        
        # Convert to response format
        user_responses = []
        for user in users:
            # Get profile information if available
            profile = None
            if hasattr(user, 'profile') and user.profile:
                profile = {
                    "first_name": user.profile.first_name,
                    "last_name": user.profile.last_name
                }
            
            user_response = UserListResponse(
                id=user.id,
                username=user.username,
                email=user.email,
                user_role=user.user_role.value,
                is_active=user.is_active,
                created_at=user.created_at.isoformat() if user.created_at else None,
                last_login=user.last_login.isoformat() if user.last_login else None,
                first_name=profile.get("first_name") if profile else None,
                last_name=profile.get("last_name") if profile else None,
                organization_id=user.organization_id
            )
            user_responses.append(user_response)
        
        return UserListPaginatedResponse(
            users=user_responses,
            total=total_users,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )
        
    except Exception as e:
        logger.error(f"Failed to list users: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve user list: {str(e)}"
        )

@admin_router.post("/system/users/create")
async def create_user(
    user_data: UserCreateRequest,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """
    Create a new user (Admin only)
    """
    try:
        # Check if username already exists
        existing_user = db.query(User).filter(User.username == user_data.username).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists"
            )
        
        # Check if email already exists
        existing_email = db.query(User).filter(User.email == user_data.email).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists"
            )
        
        # Create new user
        # Convert role to lowercase to match UserRole enum values
        role_lower = user_data.role.lower()
        try:
            user_role = UserRole(role_lower)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role '{user_data.role}'. Must be one of: {[r.value for r in UserRole]}"
            )
        
        new_user = User(
            username=user_data.username,
            email=user_data.email,
            user_role=user_role,
            organization_id=user_data.organization_id,
            is_active=user_data.is_active,
            created_at=datetime.utcnow()
        )
        
        # Hash password
        from models.models import generate_salt, hash_password
        salt = generate_salt()
        new_user.password_hash = hash_password(user_data.password, salt)
        new_user.password_salt = salt
        
        # Add user first to get the ID
        db.add(new_user)
        db.flush()  # This will generate the ID without committing
        
        # Create user profile if first_name or last_name provided
        if user_data.first_name or user_data.last_name:
            from models.models import UserProfile
            profile = UserProfile(
                user_id=new_user.id,
                first_name=user_data.first_name,
                last_name=user_data.last_name
            )
            db.add(profile)
        
        # Log the admin action
        log_admin_action(
            db=db,
            user_id=current_user.id,
            action="create_user",
            resource="admin/users",
            success=True,
            details=f"Created user {user_data.username} with role {user_data.role}"
        )
        
        db.commit()
        
        logger.info(f"User {user_data.username} created by {current_user.username}")
        
        return {
            "message": "User created successfully",
            "user_id": new_user.id,
            "username": new_user.username,
            "email": new_user.email,
            "role": new_user.user_role.value,
            "organization_id": new_user.organization_id,
            "is_active": new_user.is_active,
            "created_at": new_user.created_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {str(e)}"
        )

@admin_router.get("/system/users/{user_id}", response_model=UserListResponse)
async def get_user_details(
    user_id: str,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific user (Admin only)
    """
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Get profile information if available
        profile = None
        if hasattr(user, 'profile') and user.profile:
            profile = {
                "first_name": user.profile.first_name,
                "last_name": user.profile.last_name
            }
        
        return UserListResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            user_role=user.user_role.value,
            is_active=user.is_active,
            created_at=user.created_at.isoformat() if user.created_at else None,
            last_login=user.last_login.isoformat() if user.last_login else None,
            first_name=profile.get("first_name") if profile else None,
            last_name=profile.get("last_name") if profile else None,
            organization_id=user.organization_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get user details: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve user details: {str(e)}"
        )

@admin_router.put("/system/users/{user_id}/role")
async def update_user_role(
    user_id: str,
    role_data: dict,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """
    Update user role (Admin only)
    """
    try:
        new_role = role_data.get("role")
        if not new_role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Role is required"
            )
        
        # Validate role
        try:
            user_role = UserRole(new_role)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role. Must be one of: {[role.value for role in UserRole]}"
            )
        
        # Get user to update
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent admin from changing their own role to non-admin
        if user_id == current_user.id and user_role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot change your own role to non-admin"
            )
        
        # Update role
        old_role = user.user_role
        user.user_role = user_role
        user.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f"User {user.username} role changed from {old_role.value} to {user_role.value} by {current_user.username}")
        
        return {
            "message": "User role updated successfully",
            "user_id": user_id,
            "old_role": old_role.value,
            "new_role": user_role.value,
            "updated_by": current_user.username
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update user role: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update user role: {str(e)}"
        )

@admin_router.put("/system/users/{user_id}/status")
async def update_user_status(
    user_id: str,
    status_data: dict,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """
    Update user status (active/inactive) (Admin only)
    """
    try:
        is_active = status_data.get("is_active")
        if is_active is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="is_active status is required"
            )
        
        # Get user to update
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent admin from deactivating themselves
        if user_id == current_user.id and not is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate your own account"
            )
        
        # Update status
        old_status = user.is_active
        user.is_active = is_active
        user.updated_at = datetime.utcnow()
        
        db.commit()
        
        status_text = "activated" if is_active else "deactivated"
        logger.info(f"User {user.username} {status_text} by {current_user.username}")
        
        return {
            "message": f"User {status_text} successfully",
            "user_id": user_id,
            "username": user.username,
            "old_status": old_status,
            "new_status": is_active,
            "updated_by": current_user.username
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update user status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update user status: {str(e)}"
        )

@admin_router.get("/system/overview")
async def get_system_overview(
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """
    Get system overview statistics (Admin only)
    """
    try:
        # Count users by role
        total_users = db.query(User).count()
        active_users = db.query(User).filter(User.is_active == True).count()
        admin_users = db.query(User).filter(User.user_role.in_([UserRole.ADMIN, UserRole.SUPER_ADMIN])).count()
        
        # Count users by specific roles
        user_counts = {}
        for role in UserRole:
            count = db.query(User).filter(User.user_role == role).count()
            user_counts[role.value] = count
        
        return {
            "total_users": total_users,
            "active_users": active_users,
            "admin_users": admin_users,
            "user_counts_by_role": user_counts,
            "system_info": {
                "current_admin": current_user.username,
                "admin_role": current_user.user_role.value,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get system overview: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve system overview: {str(e)}"
        )
