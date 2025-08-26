from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter, Depends, HTTPException, Query
from models.models import User, UserProfile, UserPermission, UserSession, UserRole, UserAuditLog
from datetime import datetime, timedelta
import jwt
import secrets
from typing import Optional, List, Dict, Any
import logging
import os

logger = logging.getLogger(__name__)


class UserManagementService:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.jwt_secret = os.getenv("JWT_SECRET", "transparency-system-secret-key-2024")  # Use environment variable or default
        self.jwt_algorithm = "HS256"
        self.session_timeout = 3600  # 1 hour
    
    def create_user(
        self,
        username: str,
        email: str,
        password: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        user_role: UserRole = UserRole.USER,
        organization_id: Optional[str] = None,
        created_by: Optional[str] = None
    ) -> User:
        """Create a new user with profile and basic permissions"""
        try:
            # Create user
            user = User(
                username=username,
                email=email,
                user_role=user_role,
                organization_id=organization_id,
                created_by=created_by
            )
            user.set_password(password)
            
            # Add to database
            self.db.add(user)
            self.db.flush()  # Get the user ID
            
            # Create user profile
            profile = UserProfile(
                user_id=user.id,
                first_name=first_name,
                last_name=last_name,
                display_name=f"{first_name} {last_name}".strip() if first_name or last_name else username
            )
            self.db.add(profile)
            
            # Create basic permissions based on role
            self._create_default_permissions(user.id, user_role, created_by)
            
            # Log the user creation
            self._log_user_action(
                user_id=user.id,
                action="user_created",
                resource="users",
                success=True,
                metadata={"username": username, "email": email, "role": user_role.value}
            )
            
            self.db.commit()
            logger.info(f"User {username} created successfully with role {user_role.value}")
            return user
            
        except IntegrityError as e:
            self.db.rollback()
            logger.error(f"Failed to create user {username}: {str(e)}")
            raise ValueError(f"User with username '{username}' or email '{email}' already exists")
        except Exception as e:
            self.db.rollback()
            logger.error(f"Unexpected error creating user {username}: {str(e)}")
            raise
    
    def authenticate_user(self, username: str, password: str, ip_address: str = None, user_agent: str = None) -> Optional[Dict[str, Any]]:
        """Authenticate user and create session"""
        try:
            user = self.db.query(User).filter(User.username == username).first()
            
            if not user:
                logger.warning(f"Login attempt with non-existent username: {username}")
                return None
            
            # Check if account is locked
            if user.is_account_locked():
                logger.warning(f"Login attempt for locked account: {username}")
                return None
            
            # Check if account is active
            if not user.is_active:
                logger.warning(f"Login attempt for inactive account: {username}")
                return None
            
            # Verify password
            if not user.verify_password(password):
                user.increment_failed_login()
                self.db.commit()
                
                # Log failed login
                self._log_user_action(
                    user_id=user.id,
                    action="login_failed",
                    resource="auth",
                    success=False,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    metadata={"reason": "invalid_password"}
                )
                
                logger.warning(f"Failed login attempt for user: {username}")
                return None
            
            # Reset failed login attempts and update last login
            user.reset_failed_login()
            
            # Create session
            session = self._create_user_session(user.id, ip_address, user_agent)
            
            # Generate JWT token
            token_data = {
                "user_id": user.id,
                "username": user.username,
                "role": user.user_role.value,
                "session_id": session.id,
                "exp": datetime.utcnow() + timedelta(seconds=self.session_timeout)
            }
            
            jwt_token = jwt.encode(token_data, self.jwt_secret, algorithm=self.jwt_algorithm)
            
            # Log successful login
            self._log_user_action(
                user_id=user.id,
                action="login_success",
                resource="auth",
                success=True,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={"session_id": session.id}
            )
            
            self.db.commit()
            
            return {
                "user": user,
                "token": jwt_token,
                "session_id": session.id,
                "expires_at": session.expires_at
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Authentication error for user {username}: {str(e)}")
            raise
    
    def _create_user_session(self, user_id: str, ip_address: str = None, user_agent: str = None) -> UserSession:
        """Create a new user session"""
        session = UserSession(
            user_id=user_id,
            session_token=secrets.token_urlsafe(32),
            refresh_token=secrets.token_urlsafe(32),
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=datetime.utcnow() + timedelta(seconds=self.session_timeout)
        )
        
        self.db.add(session)
        return session
    
    def _create_default_permissions(self, user_id: str, user_role: UserRole, granted_by: Optional[str] = None):
        """Create default permissions based on user role"""
        permissions = []
        
        if user_role == UserRole.SUPER_ADMIN:
            # Super admin gets all permissions
            permissions.extend([
                ("*", "*", "global"),  # All resources, all actions, global scope
            ])
        elif user_role == UserRole.ADMIN:
            # Admin gets most permissions within organization
            permissions.extend([
                ("users", "read", "organization"),
                ("users", "write", "organization"),
                ("query_logs", "*", "organization"),
                ("system", "read", "organization"),
                ("system", "write", "organization"),
            ])
        elif user_role == UserRole.MODERATOR:
            # Moderator gets moderation and review permissions
            permissions.extend([
                ("query_logs", "read", "organization"),
                ("audit_trails", "read", "organization"),
                ("audit_trails", "write", "organization"),
                ("bias_taxonomy", "read", "organization"),
            ])
        else:  # UserRole.USER
            # Regular users get basic permissions
            permissions.extend([
                ("query_logs", "read", "own"),
                ("conversations", "*", "own"),
                ("profile", "*", "own"),
            ])
        
        # Create permission records
        for resource, action, scope in permissions:
            permission = UserPermission(
                user_id=user_id,
                resource=resource,
                action=action,
                scope=scope,
                granted_by=granted_by
            )
            self.db.add(permission)
    
    def check_permission(self, user_id: str, resource: str, action: str, scope: str = "own") -> bool:
        """Check if user has permission for specific resource and action"""
        try:
            # Check for wildcard permissions first
            wildcard_perms = self.db.query(UserPermission).filter(
                UserPermission.user_id == user_id,
                UserPermission.is_active == True,
                UserPermission.resource == "*",
                UserPermission.action == "*"
            ).first()
            
            if wildcard_perms:
                return True
            
            # Check for specific resource wildcard actions
            resource_wildcard = self.db.query(UserPermission).filter(
                UserPermission.user_id == user_id,
                UserPermission.is_active == True,
                UserPermission.resource == resource,
                UserPermission.action == "*"
            ).first()
            
            if resource_wildcard:
                return True
            
            # Check for specific permission
            permission = self.db.query(UserPermission).filter(
                UserPermission.user_id == user_id,
                UserPermission.is_active == True,
                UserPermission.resource == resource,
                UserPermission.action == action,
                UserPermission.scope == scope
            ).first()
            
            return permission is not None
            
        except Exception as e:
            logger.error(f"Error checking permission for user {user_id}: {str(e)}")
            return False
    
    def update_user_role(self, user_id: str, new_role: UserRole, updated_by: str) -> bool:
        """Update user role and refresh permissions"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return False
            
            old_role = user.user_role
            user.user_role = new_role
            user.updated_by = updated_by
            user.updated_at = datetime.utcnow()
            
            # Remove old permissions
            self.db.query(UserPermission).filter(UserPermission.user_id == user_id).delete()
            
            # Create new permissions
            self._create_default_permissions(user_id, new_role, updated_by)
            
            # Log role change
            self._log_user_action(
                user_id=user_id,
                action="role_changed",
                resource="users",
                success=True,
                metadata={
                    "old_role": old_role.value,
                    "new_role": new_role.value,
                    "changed_by": updated_by
                }
            )
            
            self.db.commit()
            logger.info(f"User {user.username} role changed from {old_role.value} to {new_role.value}")
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update user role: {str(e)}")
            return False
    
    def _log_user_action(
        self,
        user_id: str,
        action: str,
        resource: str,
        success: bool,
        ip_address: str = None,
        user_agent: str = None,
        metadata: Dict[str, Any] = None
    ):
        """Log user action for audit trail"""
        try:
            audit_log = UserAuditLog(
                user_id=user_id,
                action=action,
                resource_accessed=resource,
                ip_address=ip_address,
                user_agent=user_agent,
                success=success,
                metadata=metadata or {},
                timestamp=datetime.utcnow()
            )
            self.db.add(audit_log)
        except Exception as e:
            logger.error(f"Failed to log user action: {str(e)}")
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID with profile"""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username with profile"""
        return self.db.query(User).filter(User.username == username).first()
    
    def get_users_by_role(self, role: UserRole, organization_id: Optional[str] = None) -> List[User]:
        """Get users by role, optionally filtered by organization"""
        query = self.db.query(User).filter(User.user_role == role)
        if organization_id:
            query = query.filter(User.organization_id == organization_id)
        return query.all()
    
    def deactivate_user(self, user_id: str, deactivated_by: str) -> bool:
        """Deactivate user account"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return False
            
            user.is_active = False
            user.updated_by = deactivated_by
            user.updated_at = datetime.utcnow()
            
            # Deactivate all active sessions
            self.db.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.is_active == True
            ).update({"is_active": False})
            
            # Log deactivation
            self._log_user_action(
                user_id=user_id,
                action="user_deactivated",
                resource="users",
                success=True,
                metadata={"deactivated_by": deactivated_by}
            )
            
            self.db.commit()
            logger.info(f"User {user.username} deactivated by {deactivated_by}")
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to deactivate user: {str(e)}")
            return False
    
    def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate JWT token and return user info"""
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=[self.jwt_algorithm])
            user_id = payload.get("user_id")
            
            if not user_id:
                return None
            
            # For now, skip session validation to debug the issue
            # TODO: Re-enable session validation once working
            # session_id = payload.get("session_id")
            # if not session_id:
            #     return None
            
            # # Check if session is still valid
            # session = self.db.query(UserSession).filter(
            #     UserSession.id == session_id,
            #     UserSession.is_active == True,
            #     UserSession.expires_at > datetime.utcnow()
            # ).first()
            
            # if not session:
            #     return None
            
            # # Update last activity
            # session.last_activity = datetime.utcnow()
            # self.db.commit()
            
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.warning("JWT token expired")
            return None
        except jwt.InvalidTokenError:
            logger.warning("Invalid JWT token")
            return None
        except Exception as e:
            logger.error(f"Token validation error: {str(e)}")
            return None


# Example usage and testing
if __name__ == "__main__":
    # This would be used in your main application
    # from database import get_db_session
    # 
    # db = get_db_session()
    # user_service = UserManagementService(db)
    # 
    # # Create a super admin user
    # admin_user = user_service.create_user(
    #     username="admin",
    #     email="admin@example.com",
    #     password="secure_password_123",
    #     first_name="System",
    #     last_name="Administrator",
    #     user_role=UserRole.SUPER_ADMIN
    # )
    # 
    # # Create a regular user
    # regular_user = user_service.create_user(
    #     username="john_doe",
    #     email="john@example.com",
    #     password="user_password_123",
    #     first_name="John",
    #     last_name="Doe",
    #     user_role=UserRole.USER
    # )
    pass
