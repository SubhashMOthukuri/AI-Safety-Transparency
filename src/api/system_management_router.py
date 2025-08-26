#!/usr/bin/env python3
"""
System Management API Router
Provides system administration, configuration management, and admin user management endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import uuid
import json
import os
import logging

# Import system management modules
from monitoring.metrics_collector import MetricsCollector
from monitoring.alerting import AlertManager
from security.access_control import get_admin_user
from security.threat_detection import threat_detector
from database.database import get_db
from models.models import User

logger = logging.getLogger(__name__)

# Create instances of imported classes
metrics_collector = MetricsCollector()
alert_manager = AlertManager(metrics_collector)

# Create router
router = APIRouter(prefix="/admin/system", tags=["System Management"])

# Request/Response Models
class SystemRestartRequest(BaseModel):
    reason: str = Field(..., description="Reason for restart")
    scheduled_time: Optional[str] = Field(None, description="Scheduled restart time")
    notify_users: bool = Field(True, description="Notify users before restart")

class ConfigurationUpdateRequest(BaseModel):
    config_key: str = Field(..., description="Configuration key to update")
    new_value: Any = Field(..., description="New configuration value")
    description: str = Field("", description="Reason for change")
    requires_restart: bool = Field(False, description="Whether restart is required")

class ConfigurationValidationRequest(BaseModel):
    config_data: Dict[str, Any] = Field(..., description="Configuration to validate")

class UserManagementRequest(BaseModel):
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")
    password: str = Field(..., description="Password")
    first_name: Optional[str] = Field(None, description="First name")
    last_name: Optional[str] = Field(None, description="Last name")
    role: str = Field("user", description="User role")
    organization_id: Optional[str] = Field(None, description="Organization ID")
    is_active: bool = Field(True, description="Whether user is active")

class UserUpdateRequest(BaseModel):
    email: Optional[str] = Field(None, description="Email address")
    first_name: Optional[str] = Field(None, description="First name")
    last_name: Optional[str] = Field(None, description="Last name")
    role: Optional[str] = Field(None, description="User role")
    organization_id: Optional[str] = Field(None, description="Organization ID")
    is_active: Optional[bool] = Field(None, description="Whether user is active")

# System Status Endpoints
@router.get("/status")
async def get_system_status(
    current_user: dict = Depends(get_admin_user)
):
    """Get comprehensive system status"""
    try:
        # Get system metrics
        system_metrics = metrics_collector.get_current_values()
        
        # Get security status
        security_status = threat_detector.get_threat_summary()
        
        # Get database status
        db_status = {
            "status": "healthy",
            "connections": 0,
            "last_backup": "N/A"
        }
        
        # Get file system status
        fs_status = {
            "status": "healthy",
            "disk_usage": "N/A",
            "free_space": "N/A"
        }
        
        status = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "overall_status": "healthy",
            "system_metrics": system_metrics,
            "security_status": security_status,
            "database_status": db_status,
            "file_system_status": fs_status,
            "recommendations": []
        }
        
        # Add recommendations based on status
        if security_status.get("threat_level", "low") == "high":
            status["recommendations"].append("High security threat level detected")
            status["overall_status"] = "warning"
        
        if system_metrics.get("cpu_usage", 0) > 80:
            status["recommendations"].append("High CPU usage detected")
            status["overall_status"] = "warning"
        
        return {
            "success": True,
            "status": status
        }
    except Exception as e:
        logger.error(f"Failed to get system status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def get_system_health(
    current_user: dict = Depends(get_admin_user)
):
    """Get system health check results"""
    try:
        health_checks = {
            "database": "healthy",
            "file_system": "healthy",
            "security_services": "healthy",
            "monitoring_services": "healthy",
            "external_services": "healthy"
        }
        
        # Perform actual health checks
        try:
            # Database health check
            pass  # Placeholder for actual DB check
        except Exception:
            health_checks["database"] = "unhealthy"
        
        try:
            # File system health check
            pass  # Placeholder for actual FS check
        except Exception:
            health_checks["file_system"] = "unhealthy"
        
        try:
            # Security services health check
            threat_detector.get_system_security_status()
        except Exception:
            health_checks["security_services"] = "unhealthy"
        
        try:
            # Monitoring services health check
            metrics_collector.get_current_values()
        except Exception:
            health_checks["monitoring_services"] = "unhealthy"
        
        overall_health = "healthy"
        if any(status == "unhealthy" for status in health_checks.values()):
            overall_health = "unhealthy"
        
        return {
            "success": True,
            "overall_health": overall_health,
            "health_checks": health_checks,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get system health: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/metrics")
async def get_system_metrics(
    current_user: dict = Depends(get_admin_user),
    time_window_hours: int = 24
):
    """Get detailed system metrics"""
    try:
        metrics = metrics_collector.get_system_metrics_detailed(time_window_hours)
        
        return {
            "success": True,
            "time_window_hours": time_window_hours,
            "metrics": metrics
        }
    except Exception as e:
        logger.error(f"Failed to get system metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# System Control Endpoints
@router.post("/restart")
async def restart_system(
    request: SystemRestartRequest,
    current_user: dict = Depends(get_admin_user),
    background_tasks: BackgroundTasks = None
):
    """Restart the system"""
    try:
        restart_id = str(uuid.uuid4())
        
        if background_tasks:
            background_tasks.add_task(
                _perform_system_restart,
                restart_id=restart_id,
                reason=request.reason,
                scheduled_time=request.scheduled_time,
                notify_users=request.notify_users,
                requested_by=current_user["id"]
            )
        
        return {
            "success": True,
            "restart_id": restart_id,
            "message": "System restart initiated",
            "scheduled_time": request.scheduled_time or "immediate"
        }
    except Exception as e:
        logger.error(f"Failed to restart system: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/backup")
async def create_system_backup(
    current_user: dict = Depends(get_admin_user),
    background_tasks: BackgroundTasks = None
):
    """Create a manual system backup"""
    try:
        backup_id = str(uuid.uuid4())
        
        if background_tasks:
            background_tasks.add_task(
                _create_system_backup,
                backup_id=backup_id,
                created_by=current_user["id"]
            )
        
        return {
            "success": True,
            "backup_id": backup_id,
            "message": "System backup started"
        }
    except Exception as e:
        logger.error(f"Failed to start system backup: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Configuration Management Endpoints
@router.get("/config/current")
async def get_current_configuration(
    current_user: dict = Depends(get_admin_user)
):
    """Get current system configuration"""
    try:
        config = {
            "security": {
                "2fa_enabled": True,
                "api_key_expiry_days": 365,
                "session_timeout_minutes": 60,
                "max_login_attempts": 5
            },
            "monitoring": {
                "metrics_collection_interval": 60,
                "alert_check_interval": 300,
                "log_retention_days": 90
            },
            "performance": {
                "max_concurrent_requests": 1000,
                "rate_limit_requests_per_minute": 100,
                "cache_ttl_seconds": 3600
            },
            "data_management": {
                "backup_retention_days": 30,
                "export_file_expiry_hours": 24,
                "max_export_size_mb": 100
            }
        }
        
        return {
            "success": True,
            "configuration": config
        }
    except Exception as e:
        logger.error(f"Failed to get current configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/config/update")
async def update_configuration(
    request: ConfigurationUpdateRequest,
    current_user: dict = Depends(get_admin_user)
):
    """Update system configuration"""
    try:
        # Validate configuration change
        if not _validate_config_change(request.config_key, request.new_value):
            raise HTTPException(status_code=400, detail="Invalid configuration value")
        
        # Apply configuration change
        success = _apply_config_change(
            config_key=request.config_key,
            new_value=request.new_value,
            changed_by=current_user["id"],
            description=request.description
        )
        
        if success:
            return {
                "success": True,
                "message": "Configuration updated successfully",
                "requires_restart": request.requires_restart
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to update configuration")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/config/validate")
async def validate_configuration(
    request: ConfigurationValidationRequest,
    current_user: dict = Depends(get_admin_user)
):
    """Validate configuration without applying"""
    try:
        validation_result = _validate_configuration(request.config_data)
        
        return {
            "success": True,
            "validation_result": validation_result
        }
    except Exception as e:
        logger.error(f"Failed to validate configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/config/history")
async def get_configuration_history(
    current_user: dict = Depends(get_admin_user),
    limit: int = 50
):
    """Get configuration change history"""
    try:
        history = _get_configuration_history(limit)
        
        return {
            "success": True,
            "history": history
        }
    except Exception as e:
        logger.error(f"Failed to get configuration history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Audit Logs Endpoints
@router.get("/audit/logs")
async def get_audit_logs(
    current_user: dict = Depends(get_admin_user),
    page: int = 1,
    page_size: int = 50,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    resource: Optional[str] = None,
    threat_level: Optional[str] = None,
    success: Optional[bool] = None
):
    """Get audit logs with filtering and pagination"""
    try:
        logs = _get_audit_logs(
            page=page,
            page_size=page_size,
            start_date=start_date,
            end_date=end_date,
            user_id=user_id,
            action=action,
            resource=resource,
            threat_level=threat_level,
            success=success
        )
        
        return {
            "success": True,
            "logs": logs["data"],
            "total": logs["total"],
            "page": page,
            "page_size": page_size
        }
    except Exception as e:
        logger.error(f"Failed to get audit logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/audit/logs/{log_id}")
async def get_audit_log_detail(
    log_id: str,
    current_user: dict = Depends(get_admin_user)
):
    """Get detailed information about a specific audit log entry"""
    try:
        log_detail = _get_audit_log_detail(log_id)
        
        if not log_detail:
            raise HTTPException(status_code=404, detail="Audit log not found")
        
        return {
            "success": True,
            "log": log_detail
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get audit log detail: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# User Management (Admin) Endpoints
@router.get("/users/list")
async def list_all_users(
    current_user: dict = Depends(get_admin_user),
    page: int = 1,
    page_size: int = 20,
    role_filter: Optional[str] = None,
    status_filter: Optional[str] = None
):
    """List all users with filtering and pagination"""
    try:
        users = _get_all_users(
            page=page,
            page_size=page_size,
            role_filter=role_filter,
            status_filter=status_filter
        )
        
        return {
            "success": True,
            "users": users["data"],
            "total": users["total"],
            "page": page,
            "page_size": page_size
        }
    except Exception as e:
        logger.error(f"Failed to list users: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# User creation endpoint removed - now handled by admin_router
# @router.post("/users/create") - This endpoint conflicts with admin_router

@router.put("/users/{user_id}/update")
async def update_user(
    user_id: str,
    request: UserUpdateRequest,
    current_user: dict = Depends(get_admin_user)
):
    """Update user information"""
    try:
        success = _update_user(
            user_id=user_id,
            updates=request.dict(exclude_unset=True),
            updated_by=current_user["id"]
        )
        
        if success:
            return {
                "success": True,
                "message": "User updated successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="User not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: dict = Depends(get_admin_user)
):
    """Delete a user"""
    try:
        success = _delete_user(user_id, current_user["id"])
        
        if success:
            return {
                "success": True,
                "message": "User deleted successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="User not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

class LockUserRequest(BaseModel):
    reason: str = Field(..., description="Reason for locking the account")

@router.post("/users/{user_id}/lock")
async def lock_user_account(
    user_id: str,
    request: LockUserRequest,
    current_user: dict = Depends(get_admin_user)
):
    """Lock a user account"""
    try:
        success = _lock_user_account(
            user_id=user_id,
            reason=request.reason,
            locked_by=current_user["id"]
        )
        
        if success:
            return {
                "success": True,
                "message": "User account locked successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="User not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to lock user account: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/users/{user_id}/unlock")
async def unlock_user_account(
    user_id: str,
    current_user: dict = Depends(get_admin_user)
):
    """Unlock a user account"""
    try:
        success = _unlock_user_account(
            user_id=user_id,
            unlocked_by=current_user["id"]
        )
        
        if success:
            return {
                "success": True,
                "message": "User account unlocked successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="User not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to unlock user account: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Helper Functions (Placeholders - implement actual logic)
async def _perform_system_restart(
    restart_id: str,
    reason: str,
    scheduled_time: Optional[str],
    notify_users: bool,
    requested_by: str
):
    """Perform system restart"""
    logger.info(f"System restart initiated by {requested_by}: {reason}")
    # Implement actual restart logic
    pass

async def _create_system_backup(backup_id: str, created_by: str):
    """Create system backup"""
    logger.info(f"System backup {backup_id} initiated by {created_by}")
    # Implement actual backup logic
    pass

def _validate_config_change(config_key: str, new_value: Any) -> bool:
    """Validate configuration change"""
    # Implement validation logic
    return True

def _apply_config_change(config_key: str, new_value: Any, changed_by: str, description: str) -> bool:
    """Apply configuration change"""
    # Implement configuration change logic
    logger.info(f"Configuration {config_key} changed by {changed_by}: {description}")
    return True

def _validate_configuration(config_data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate configuration"""
    # Implement validation logic
    return {"valid": True, "errors": []}

def _get_configuration_history(limit: int) -> List[Dict[str, Any]]:
    """Get configuration history"""
    # Implement history retrieval logic
    return []

def _get_all_users(page: int, page_size: int, role_filter: Optional[str], status_filter: Optional[str]) -> Dict[str, Any]:
    """Get all users with filtering"""
    try:
        from database.database import SessionLocal
        from models.models import User, UserRole
        
        db = SessionLocal()
        
        # Build query with filters
        query = db.query(User)
        
        if role_filter:
            try:
                role_enum = UserRole(role_filter.lower())
                query = query.filter(User.user_role == role_enum)
            except ValueError:
                logger.warning(f"Invalid role filter: {role_filter}")
        
        if status_filter:
            if status_filter.lower() == 'active':
                query = query.filter(User.is_active == True)
            elif status_filter.lower() == 'inactive':
                query = query.filter(User.is_active == False)
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        users = query.offset((page - 1) * page_size).limit(page_size).all()
        
        # Convert to response format
        user_data = []
        for user in users:
            # Get profile information if it exists
            first_name = None
            last_name = None
            if hasattr(user, 'profile') and user.profile:
                first_name = user.profile.first_name
                last_name = user.profile.last_name
            
            user_data.append({
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.user_role.value,
                "first_name": first_name,
                "last_name": last_name,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "last_login": user.last_login.isoformat() if user.last_login else None,
                "organization_id": user.organization_id
            })
        
        db.close()
        return {"data": user_data, "total": total}
        
    except Exception as e:
        logger.error(f"Error getting users: {e}")
        if 'db' in locals():
            db.close()
        return {"data": [], "total": 0}

def _create_user(username: str, email: str, password: str, first_name: Optional[str], last_name: Optional[str], 
                role: str, organization_id: Optional[str], is_active: bool, created_by: str) -> str:
    """Create user"""
    try:
        from database.database import SessionLocal
        from models.models import User, UserRole, generate_salt, hash_password
        
        db = SessionLocal()
        
        # Check if user already exists
        existing_user = db.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        
        if existing_user:
            raise ValueError(f"User with username '{username}' or email '{email}' already exists")
        
        # Convert role string to enum
        try:
            user_role = UserRole(role.lower())
        except ValueError:
            raise ValueError(f"Invalid role: {role}. Must be one of: {[r.value for r in UserRole]}")
        
        # Use the provided password
        salt = generate_salt()
        password_hash = hash_password(password, salt)
        
        # Create user
        try:
            from datetime import datetime, timezone
            user = User(
                id=str(uuid.uuid4()),
                username=username,
                email=email,
                password_hash=password_hash,
                password_salt=salt,
                user_role=user_role,
                organization_id=organization_id or "default-org",
                is_active=is_active,
                is_verified=False,
                created_by=created_by,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                password_changed_at=datetime.now(timezone.utc)
            )
            logger.info(f"User object created successfully: {user.id}")
        except Exception as e:
            logger.error(f"Error creating User object: {e}")
            raise
        
        db.add(user)
        db.flush()  # Get the user ID without committing yet
        
        # Create user profile if first_name or last_name provided
        if first_name or last_name:
            from models.models import UserProfile
            profile = UserProfile(
                id=str(uuid.uuid4()),
                user_id=user.id,
                first_name=first_name,
                last_name=last_name,
                display_name=f"{first_name or ''} {last_name or ''}".strip() or username
            )
            db.add(profile)
        
        db.commit()
        db.refresh(user)
        
        # Log the user creation
        logger.info(f"User '{username}' created successfully by {created_by}")
        
        db.close()
        return user.id
        
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        if 'db' in locals():
            db.rollback()
            db.close()
        raise

def _update_user(user_id: str, updates: Dict[str, Any], updated_by: str) -> bool:
    """Update user"""
    try:
        from database.database import SessionLocal
        from models.models import User, UserRole
        
        db = SessionLocal()
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            db.close()
            return False
        
        # Update fields if provided
        if 'email' in updates and updates['email']:
            user.email = updates['email']
        
        # Handle profile updates
        profile_updated = False
        if 'first_name' in updates or 'last_name' in updates:
            from models.models import UserProfile
            
            # Get or create profile
            profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
            if not profile:
                profile = UserProfile(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    first_name=updates.get('first_name', ''),
                    last_name=updates.get('last_name', ''),
                    display_name=f"{updates.get('first_name', '')} {updates.get('last_name', '')}".strip()
                )
                db.add(profile)
            else:
                if 'first_name' in updates:
                    profile.first_name = updates['first_name']
                if 'last_name' in updates:
                    profile.last_name = updates['last_name']
                profile.display_name = f"{profile.first_name or ''} {profile.last_name or ''}".strip()
                profile.updated_at = datetime.now(timezone.utc)
            
            profile_updated = True
        
        if 'role' in updates and updates['role']:
            try:
                new_role = UserRole(updates['role'].lower())
                user.user_role = new_role
            except ValueError:
                logger.warning(f"Invalid role: {updates['role']}")
        
        if 'organization_id' in updates:
            user.organization_id = updates['organization_id']
        
        if 'is_active' in updates:
            user.is_active = updates['is_active']
        
        user.updated_at = datetime.now(timezone.utc)
        user.updated_by = updated_by
        
        db.commit()
        db.close()
        
        logger.info(f"User '{user.username}' updated by {updated_by}")
        return True
        
    except Exception as e:
        logger.error(f"Error updating user: {e}")
        if 'db' in locals():
            db.rollback()
            db.close()
        return False

def _delete_user(user_id: str, deleted_by: str) -> bool:
    """Delete user"""
    try:
        from database.database import SessionLocal
        from models.models import User
        
        db = SessionLocal()
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            db.close()
            return False
        
        # Don't allow deletion of admin users
        if user.user_role.value == 'admin':
            logger.warning(f"Attempt to delete admin user '{user.username}' blocked by {deleted_by}")
            db.close()
            return False
        
        username = user.username
        db.delete(user)
        db.commit()
        db.close()
        
        logger.info(f"User '{username}' deleted by {deleted_by}")
        return True
        
    except Exception as e:
        logger.error(f"Error deleting user: {e}")
        if 'db' in locals():
            db.rollback()
            db.close()
        return False

def _lock_user_account(user_id: str, reason: str, locked_by: str) -> bool:
    """Lock user account"""
    try:
        from database.database import SessionLocal
        from models.models import User
        
        db = SessionLocal()
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            db.close()
            return False
        
        user.is_active = False
        user.updated_at = datetime.now(timezone.utc)
        user.updated_by = locked_by
        
        db.commit()
        db.close()
        
        logger.info(f"User '{user.username}' account locked by {locked_by}. Reason: {reason}")
        return True
        
    except Exception as e:
        logger.error(f"Error locking user account: {e}")
        if 'db' in locals():
            db.rollback()
            db.close()
        return False

def _unlock_user_account(user_id: str, unlocked_by: str) -> bool:
    """Unlock user account"""
    try:
        from database.database import SessionLocal
        from models.models import User
        
        db = SessionLocal()
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            db.close()
            return False
        
        user.is_active = True
        user.updated_at = datetime.now(timezone.utc)
        user.updated_by = unlocked_by
        
        db.commit()
        db.close()
        
        logger.info(f"User '{user.username}' account unlocked by {unlocked_by}")
        return True
        
    except Exception as e:
        logger.error(f"Error unlocking user account: {e}")
        if 'db' in locals():
            db.rollback()
            db.close()
        return False

def _get_audit_logs(
    page: int,
    page_size: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    resource: Optional[str] = None,
    threat_level: Optional[str] = None,
    success: Optional[bool] = None
) -> Dict[str, Any]:
    """Get audit logs with filtering and pagination"""
    try:
        from database.database import SessionLocal
        from models.models import UserAuditLog, User
        
        db = SessionLocal()
        
        # Build query with filters
        query = db.query(UserAuditLog)
        
        if start_date:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            query = query.filter(UserAuditLog.timestamp >= start_dt)
        
        if end_date:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            query = query.filter(UserAuditLog.timestamp <= end_dt)
        
        if user_id:
            query = query.filter(UserAuditLog.user_id == user_id)
        
        if action:
            query = query.filter(UserAuditLog.action.contains(action))
        
        if resource:
            query = query.filter(UserAuditLog.resource_accessed.contains(resource))
        
        if threat_level:
            query = query.filter(UserAuditLog.security_level == threat_level)
        
        if success is not None:
            query = query.filter(UserAuditLog.success == success)
        
        # Get total count
        total = query.count()
        
        # Apply pagination and ordering
        logs = query.order_by(UserAuditLog.timestamp.desc()).offset((page - 1) * page_size).limit(page_size).all()
        
        # Convert to response format
        log_data = []
        for log in logs:
            # Get user information
            user = db.query(User).filter(User.id == log.user_id).first()
            username = user.username if user else "Unknown User"
            
            log_data.append({
                "id": log.id,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
                "user_id": log.user_id,
                "username": username,
                "action": log.action,
                "resource": log.resource_accessed,
                "details": f"{log.action} on {log.resource_accessed}",
                "ip_address": log.ip_address,
                "threat_level": log.security_level or "low",
                "bias_detected": False,  # Not applicable for user audit logs
                "session_id": log.session_id,
                "user_agent": log.user_agent,
                "success": log.success,
                "risk_score": log.risk_score,
                "authentication_method": log.authentication_method
            })
        
        db.close()
        return {"data": log_data, "total": total}
        
    except Exception as e:
        logger.error(f"Error getting audit logs: {e}")
        if 'db' in locals():
            db.close()
        return {"data": [], "total": 0}

def _get_audit_log_detail(log_id: str) -> Optional[Dict[str, Any]]:
    """Get detailed audit log information"""
    try:
        from database.database import SessionLocal
        from models.models import UserAuditLog, User
        
        db = SessionLocal()
        
        log = db.query(UserAuditLog).filter(UserAuditLog.id == log_id).first()
        if not log:
            db.close()
            return None
        
        # Get user information
        user = db.query(User).filter(User.id == log.user_id).first()
        username = user.username if user else "Unknown User"
        
        log_detail = {
            "id": log.id,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            "user_id": log.user_id,
            "username": username,
            "action": log.action,
            "resource": log.resource_accessed,
            "ip_address": log.ip_address,
            "user_agent": log.user_agent,
            "session_id": log.session_id,
            "roles_at_time": log.roles_at_time,
            "permissions_used": log.permissions_used,
            "scope_accessed": log.scope_accessed,
            "authentication_method": log.authentication_method,
            "security_level": log.security_level,
            "risk_score": log.risk_score,
            "success": log.success,
            "failure_reason": log.failure_reason,
            "audit_metadata": log.audit_metadata
        }
        
        db.close()
        return log_detail
        
    except Exception as e:
        logger.error(f"Error getting audit log detail: {e}")
        if 'db' in locals():
            db.close()
        return None
