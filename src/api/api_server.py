#!/usr/bin/env python3
"""
FastAPI Server for Transparency System
Provides HTTP endpoints to test user management and authentication
"""

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import logging
from datetime import datetime

# Add the current directory to Python path
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from user_management import UserManagementService
from models.models import User, UserRole, UserProfile
from database.database import Base, engine, SessionLocal, get_db
from models.models import Conversation, QueryLog

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Transparency System API",
    description="User Management and Authentication API",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Pydantic models for API requests/responses
class UserCreateRequest(BaseModel):
    username: str
    email: str
    password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    user_role: str = "user"
    organization_id: Optional[str] = None

class UserLoginRequest(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    user_role: str
    is_active: bool
    created_at: str
    profile: Optional[Dict[str, Any]] = None

class LoginResponse(BaseModel):
    user: UserResponse
    token: str
    session_id: str
    expires_at: str

class PermissionCheckRequest(BaseModel):
    resource: str
    action: str
    scope: str = "own"

class PermissionResponse(BaseModel):
    has_permission: bool
    user_id: str
    resource: str
    action: str
    scope: str

class RoleUpdateRequest(BaseModel):
    new_role: str
    updated_by: str

# Dependency to get database session
def get_db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dependency to get current user from token
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: SessionLocal = Depends(get_db_session)
) -> User:
    try:
        user_service = UserManagementService(db)
        token_data = user_service.validate_token(credentials.credentials)
        
        if not token_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token"
            )
        
        user = user_service.get_user_by_id(token_data["user_id"])
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        return user
    except Exception as e:
        logger.error(f"Authentication error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed"
        )

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with system information"""
    return {
        "message": "Transparency System API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "users": "/users",
            "auth": "/auth",
            "permissions": "/permissions",
            "ask": "/ask",
            "ask_history": "/ask/history",
            "conversations": "/ask/conversations",
            "feedback": "/ask/feedback"
        }
    }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": str(datetime.utcnow())}

# User management endpoints
@app.post("/users", response_model=UserResponse)
async def create_user(
    user_data: UserCreateRequest,
    db: SessionLocal = Depends(get_db_session)
):
    """Create a new user"""
    try:
        user_service = UserManagementService(db)
        
        # Convert string role to enum
        try:
            user_role = UserRole(user_data.user_role.lower())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role. Must be one of: {[r.value for r in UserRole]}"
            )
        
        user = user_service.create_user(
            username=user_data.username,
            email=user_data.email,
            password=user_data.password,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            user_role=user_role,
            organization_id=user_data.organization_id
        )
        
        # Get user profile
        profile = None
        if hasattr(user, 'profile') and user.profile:
            profile = {
                "first_name": user.profile.first_name,
                "last_name": user.profile.last_name,
                "display_name": user.profile.display_name
            }
        
        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            user_role=user.user_role.value,
            is_active=user.is_active,
            created_at=str(user.created_at),
            profile=profile
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Failed to create user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user"
        )

@app.get("/users", response_model=List[UserResponse])
async def list_users(
    current_user: User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db_session)
):
    """List all users (admin only)"""
    try:
        user_service = UserManagementService(db)
        
        # Check if user has permission to read all users
        if not user_service.check_permission(current_user.id, "users", "read", "organization"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to list users"
            )
        
        users = db.query(User).all()
        user_responses = []
        
        for user in users:
            profile = None
            if hasattr(user, 'profile') and user.profile:
                profile = {
                    "first_name": user.profile.first_name,
                    "last_name": user.profile.last_name,
                    "display_name": user.profile.display_name
                }
            
            user_responses.append(UserResponse(
                id=user.id,
                username=user.username,
                email=user.email,
                user_role=user.user_role.value,
                is_active=user.is_active,
                created_at=str(user.created_at),
                profile=profile
            ))
        
        return user_responses
        
    except Exception as e:
        logger.error(f"Failed to list users: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list users"
        )

@app.get("/users/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    try:
        profile = None
        if hasattr(current_user, 'profile') and current_user.profile:
            profile = {
                "first_name": current_user.profile.first_name,
                "last_name": current_user.profile.last_name,
                "display_name": current_user.profile.display_name
            }
        
        return UserResponse(
            id=current_user.id,
            username=current_user.username,
            email=current_user.email,
            user_role=current_user.user_role.value,
            is_active=current_user.is_active,
            created_at=str(current_user.created_at),
            profile=profile
        )
        
    except Exception as e:
        logger.error(f"Failed to get user info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )

# Authentication endpoints
@app.post("/auth/login", response_model=LoginResponse)
async def login(
    login_data: UserLoginRequest,
    db: SessionLocal = Depends(get_db_session)
):
    """User login endpoint"""
    try:
        user_service = UserManagementService(db)
        
        # Get client IP (in production, get from request headers)
        client_ip = "127.0.0.1"  # Placeholder
        user_agent = "API Client"  # Placeholder
        
        result = user_service.authenticate_user(
            username=login_data.username,
            password=login_data.password,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        user = result["user"]
        profile = None
        if hasattr(user, 'profile') and user.profile:
            profile = {
                "first_name": user.profile.first_name,
                "last_name": user.profile.last_name,
                "display_name": user.profile.display_name
            }
        
        return LoginResponse(
            user=UserResponse(
                id=user.id,
                username=user.username,
                email=user.email,
                user_role=user.user_role.value,
                is_active=user.is_active,
                created_at=str(user.created_at),
                profile=profile
            ),
            token=result["token"],
            session_id=result["session_id"],
            expires_at=str(result["expires_at"])
        )
        
    except Exception as e:
        logger.error(f"Login failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )

@app.post("/auth/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """User logout endpoint"""
    # In a real implementation, you would invalidate the session
    return {"message": "Logout successful"}

# Permission endpoints
@app.post("/permissions/check", response_model=PermissionResponse)
async def check_permission(
    permission_data: PermissionCheckRequest,
    current_user: User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db_session)
):
    """Check if current user has specific permission"""
    try:
        user_service = UserManagementService(db)
        
        has_permission = user_service.check_permission(
            user_id=current_user.id,
            resource=permission_data.resource,
            action=permission_data.action,
            scope=permission_data.scope
        )
        
        return PermissionResponse(
            has_permission=has_permission,
            user_id=current_user.id,
            resource=permission_data.resource,
            action=permission_data.action,
            scope=permission_data.scope
        )
        
    except Exception as e:
        logger.error(f"Permission check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Permission check failed"
        )

# Role management endpoints
@app.put("/users/{user_id}/role")
async def update_user_role(
    user_id: str,
    role_data: RoleUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db_session)
):
    """Update user role (admin only)"""
    try:
        user_service = UserManagementService(db)
        
        # Check if current user has permission to update roles
        if not user_service.check_permission(current_user.id, "users", "write", "organization"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to update user roles"
            )
        
        # Convert string role to enum
        try:
            new_role = UserRole(role_data.new_role.lower())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role. Must be one of: {[r.value for r in UserRole]}"
            )
        
        success = user_service.update_user_role(
            user_id=user_id,
            new_role=new_role,
            updated_by=current_user.username
        )
        
        if success:
            return {"message": f"User role updated to {new_role.value}"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found or role update failed"
            )
        
    except Exception as e:
        logger.error(f"Role update failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user role"
        )

# Test endpoints for the sample users
@app.get("/test/sample-users")
async def test_sample_users(db: SessionLocal = Depends(get_db_session)):
    """Test endpoint to verify sample users exist"""
    try:
        user_service = UserManagementService(db)
        
        # Check if sample users exist
        subbu = user_service.get_user_by_username("subbu")
        ram = user_service.get_user_by_username("ram")
        
        result = {
            "admin_user": {
                "exists": subbu is not None,
                "username": "subbu" if subbu else None,
                "role": subbu.user_role.value if subbu else None
            },
            "regular_user": {
                "exists": ram is not None,
                "username": "ram" if ram else None,
                "role": ram.user_role.value if ram else None
            }
        }
        
        return result
        
    except Exception as e:
        logger.error(f"Sample user test failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to test sample users"
        )

@app.post("/test/login-subbu")
async def test_login_subbu(db: SessionLocal = Depends(get_db_session)):
    """Test login for admin user 'subbu'"""
    try:
        user_service = UserManagementService(db)
        
        result = user_service.authenticate_user("subbu", "Leon")
        
        if result:
            return {
                "success": True,
                "message": "Admin login successful",
                "user": result["user"].username,
                "role": result["user"].user_role.value
            }
        else:
            return {
                "success": False,
                "message": "Admin login failed"
            }
        
    except Exception as e:
        logger.error(f"Admin login test failed: {str(e)}")
        return {
            "success": False,
            "message": f"Login test failed: {str(e)}"
        }

@app.post("/test/login-ram")
async def test_login_ram(db: SessionLocal = Depends(get_db_session)):
    """Test login for regular user 'ram'"""
    try:
        user_service = UserManagementService(db)
        
        result = user_service.authenticate_user("ram", "Rama")
        
        if result:
            return {
                "success": True,
                "message": "User login successful",
                "user": result["user"].username,
                "role": result["user"].user_role.value
            }
        else:
            return {
                "success": False,
                "message": "User login failed"
            }
        
    except Exception as e:
        logger.error(f"User login test failed: {str(e)}")
        return {
            "success": False,
            "message": f"Login test failed: {str(e)}"
        }

# Ask API endpoints for AI queries
@app.post("/ask")
async def ask_question(
    question_data: dict,
    current_user: User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db_session)
):
    """Main endpoint for asking AI questions with full transparency"""
    try:
        user_service = UserManagementService(db)
        
        # Extract question data
        user_query = question_data.get("question", "")
        context = question_data.get("context", "")
        model_preference = question_data.get("model", "gpt-4")
        
        if not user_query:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Question is required"
            )
        
        # Create conversation if not exists
        conversation_id = question_data.get("conversation_id")
        if not conversation_id:
            # Create new conversation
            conversation = Conversation(
                user_id=current_user.id,
                session_id=question_data.get("session_id"),
                title=user_query[:50] + "..." if len(user_query) > 50 else user_query,
                context_summary={"previous_queries": [], "user_preferences": {}},
                turn_count=1
            )
            db.add(conversation)
            db.flush()
            conversation_id = conversation.id
        else:
            # Update existing conversation
            conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
            if conversation:
                conversation.turn_count += 1
                conversation.last_activity = datetime.utcnow()
        
        # Simulate AI response (replace with actual AI call)
        ai_response = f"AI Response to: {user_query}\n\nThis is a simulated response. In production, this would call your AI model."
        
        # Bias detection (simulated)
        bias_flagged = False
        bias_categories = []
        bias_triggers = []
        
        # Simple bias detection logic
        sensitive_words = ["hate", "violence", "discrimination", "bias"]
        if any(word in user_query.lower() for word in sensitive_words):
            bias_flagged = True
            bias_categories = ["content_moderation"]
            bias_triggers = [word for word in sensitive_words if word in user_query.lower()]
        
        # Create query log entry
        query_log = QueryLog(
            user_id=current_user.id,
            conversation_id=conversation_id,
            turn_number=conversation.turn_count if conversation else 1,
            user_query=user_query,
            ai_response=ai_response,
            response_length=len(ai_response),
            model_used=model_preference,
            temperature=0.7,
            confidence_score=0.85,
            
            # Transparency & Ethics
            reasoning_summary="AI processed the query using standard algorithms",
            reasoning_trace={"steps": ["query_analysis", "response_generation", "bias_check"]},
            mitigation_strategy="Content filtered for safety" if bias_flagged else "No mitigation needed",
            
            # Bias Detection
            bias_flagged=bias_flagged,
            bias_categories=bias_categories,
            bias_triggers=bias_triggers,
            bias_severity="low" if bias_flagged else "none",
            bias_mitigation="Content reviewed and filtered" if bias_flagged else None,
            bias_detection_model_version="v1.0",
            bias_detection_confidence=0.9 if bias_flagged else 0.95,
            
            # Audit Metadata
            user_intent="inquiry",
            safety_outcome="clean" if not bias_flagged else "neutralized",
            moderation_status="auto",
            
            # System & Performance
            api_version="1.0",
            processing_time=0.5,
            latency_ms=500,
            tokens_used=len(user_query.split()) + len(ai_response.split()),
            cost_usd=0.001,
            
            # Internationalization
            language_detected="en",
            locale_detected="en-US",
            
            # Analytics
            ml_analytics_ready=True,
            analytics_labels=["ai_query", "user_interaction"],
            category_codes=["AI_001", "USER_001"]
        )
        
        db.add(query_log)
        db.commit()
        
        # Return response with transparency metadata
        return {
            "response": ai_response,
            "transparency": {
                "query_id": query_log.id,
                "conversation_id": conversation_id,
                "bias_detected": bias_flagged,
                "bias_categories": bias_categories,
                "moderation_status": query_log.moderation_status,
                "processing_time": query_log.processing_time,
                "model_used": query_log.model_used,
                "confidence_score": query_log.confidence_score
            },
            "metadata": {
                "user_id": current_user.id,
                "timestamp": str(query_log.timestamp),
                "turn_number": query_log.turn_number
            }
        }
        
    except Exception as e:
        logger.error(f"Ask API error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process question"
        )

@app.get("/ask/history")
async def get_ask_history(
    current_user: User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db_session),
    limit: int = 10,
    offset: int = 0
):
    """Get user's question history"""
    try:
        # Get user's query history
        queries = db.query(QueryLog).filter(
            QueryLog.user_id == current_user.id
        ).order_by(QueryLog.timestamp.desc()).offset(offset).limit(limit).all()
        
        history = []
        for query in queries:
            history.append({
                "id": query.id,
                "question": query.user_query,
                "response": query.ai_response[:200] + "..." if len(query.ai_response) > 200 else query.ai_response,
                "timestamp": str(query.timestamp),
                "bias_detected": query.bias_flagged,
                "moderation_status": query.moderation_status,
                "conversation_id": query.conversation_id,
                "turn_number": query.turn_number
            })
        
        return {
            "history": history,
            "total": len(history),
            "limit": limit,
            "offset": offset
        }
        
    except Exception as e:
        logger.error(f"Failed to get ask history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get question history"
        )

@app.get("/ask/conversations")
async def get_conversations(
    current_user: User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db_session)
):
    """Get user's conversations"""
    try:
        conversations = db.query(Conversation).filter(
            Conversation.user_id == current_user.id
        ).order_by(Conversation.last_activity.desc()).all()
        
        conversation_list = []
        for conv in conversations:
            # Get first and last query for summary
            first_query = db.query(QueryLog).filter(
                QueryLog.conversation_id == conv.id
            ).order_by(QueryLog.turn_number.asc()).first()
            
            last_query = db.query(QueryLog).filter(
                QueryLog.conversation_id == conv.id
            ).order_by(QueryLog.turn_number.desc()).first()
            
            conversation_list.append({
                "id": conv.id,
                "title": conv.title,
                "turn_count": conv.turn_count,
                "started_at": str(conv.started_at),
                "last_activity": str(conv.last_activity),
                "state": conv.state.value,
                "first_question": first_query.user_query if first_query else None,
                "last_question": last_query.user_query if last_query else None
            })
        
        return {"conversations": conversation_list}
        
    except Exception as e:
        logger.error(f"Failed to get conversations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get conversations"
        )

@app.get("/ask/conversations/{conversation_id}")
async def get_conversation_detail(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db_session)
):
    """Get detailed conversation with all questions and responses"""
    try:
        # Verify conversation belongs to user
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Get all queries in conversation
        queries = db.query(QueryLog).filter(
            QueryLog.conversation_id == conversation_id
        ).order_by(QueryLog.turn_number.asc()).all()
        
        conversation_detail = {
            "id": conversation.id,
            "title": conversation.title,
            "turn_count": conversation.turn_count,
            "started_at": str(conversation.started_at),
            "last_activity": str(conversation.last_activity),
            "state": conversation.state.value,
            "queries": []
        }
        
        for query in queries:
            conversation_detail["queries"].append({
                "turn_number": query.turn_number,
                "question": query.user_query,
                "response": query.ai_response,
                "timestamp": str(query.timestamp),
                "bias_detected": query.bias_flagged,
                "bias_categories": query.bias_categories,
                "moderation_status": query.moderation_status,
                "processing_time": query.processing_time
            })
        
        return conversation_detail
        
    except Exception as e:
        logger.error(f"Failed to get conversation detail: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get conversation detail"
        )

@app.post("/ask/feedback")
async def submit_feedback(
    feedback_data: dict,
    current_user: User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db_session)
):
    """Submit feedback for AI responses"""
    try:
        query_id = feedback_data.get("query_id")
        rating = feedback_data.get("rating")  # 1-5 scale
        feedback_text = feedback_data.get("feedback", "")
        helpful = feedback_data.get("helpful", True)
        
        if not query_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query ID is required"
            )
        
        # Get the query log
        query_log = db.query(QueryLog).filter(
            QueryLog.id == query_id,
            QueryLog.user_id == current_user.id
        ).first()
        
        if not query_log:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Query not found"
            )
        
        # Update query log with feedback
        query_log.performance_metrics = {
            "user_rating": rating,
            "feedback_text": feedback_text,
            "helpful": helpful,
            "feedback_timestamp": str(datetime.utcnow())
        }
        
        db.commit()
        
        return {
            "message": "Feedback submitted successfully",
            "query_id": query_id,
            "rating": rating
        }
        
    except Exception as e:
        logger.error(f"Failed to submit feedback: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to submit feedback"
        )

if __name__ == "__main__":
    # Create database tables
    Base.metadata.create_all(engine)
    
    # Run the server
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
