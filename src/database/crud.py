import logging
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from typing import List, Optional, Dict, Any
from models.models import QueryLog, User, AuditTrail, CostUsageLog
from datetime import datetime

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def create_query(
    db: Session,
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    user_query: str = "",
    ai_response: str = "",
    model_used: str = "gpt-4",
    temperature: float = 0.0,
    confidence_score: Optional[float] = None,
    reasoning_summary: Optional[str] = None,
    reasoning_trace: Optional[Dict[str, Any]] = None,
    bias_flagged: bool = False,
    bias_notes: Optional[str] = None,
    bias_categories: Optional[List[str]] = None,
    bias_triggers: Optional[List[str]] = None,
    bias_severity: Optional[str] = None,
    bias_mitigation: Optional[str] = None,
    user_intent: str = "neutral",
    safety_outcome: str = "clean",
    escalation_required: bool = False,
    moderation_status: str = "auto",
    moderation_notes: Optional[str] = None,
    processing_time: Optional[float] = None,
    tokens_used: Optional[int] = None,
    cost_usd: Optional[float] = None,
    server_region: Optional[str] = None,
    retention_policy: str = "90_days"
) -> QueryLog:
    """
    Create a new QueryLog record with full bias and ethics tracking.
    """
    db_query = QueryLog(
        user_id=user_id,
        session_id=session_id,
        conversation_id=conversation_id,
        user_query=user_query,
        ai_response=ai_response,
        model_used=model_used,
        temperature=temperature,
        confidence_score=confidence_score,
        reasoning_summary=reasoning_summary,
        reasoning_trace=reasoning_trace or {},
        bias_flagged=bias_flagged,
        bias_notes=bias_notes,
        bias_categories=bias_categories or [],
        bias_triggers=bias_triggers or [],
        bias_severity=bias_severity,
        bias_mitigation=bias_mitigation,
        user_intent=user_intent,
        safety_outcome=safety_outcome,
        escalation_required=escalation_required,
        moderation_status=moderation_status,
        moderation_notes=moderation_notes,
        processing_time=processing_time,
        tokens_used=tokens_used,
        cost_usd=cost_usd,
        server_region=server_region,
        retention_policy=retention_policy,
        detected_at=datetime.utcnow(),
        timestamp=datetime.utcnow()
    )

    try:
        db.add(db_query)
        db.commit()
        db.refresh(db_query)
        logger.info(f"Created QueryLog id={db_query.id} successfully")
        return db_query
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to create QueryLog: {str(e)}", exc_info=True)
        raise

def get_query_by_id(db: Session, query_id: str) -> Optional[QueryLog]:
    """Retrieve a query by ID."""
    try:
        return db.query(QueryLog).filter(QueryLog.id == query_id).first()
    except SQLAlchemyError as e:
        logger.error(f"Failed to fetch QueryLog id={query_id}: {str(e)}", exc_info=True)
        return None

def get_all_queries(db: Session, skip: int = 0, limit: int = 100) -> List[QueryLog]:
    """Retrieve all queries with pagination."""
    try:
        return db.query(QueryLog).offset(skip).limit(limit).all()
    except SQLAlchemyError as e:
        logger.error(f"Failed to fetch queries: {str(e)}", exc_info=True)
        return []

def get_queries_by_bias_flag(db: Session, bias_flagged: bool) -> List[QueryLog]:
    """Retrieve queries filtered by bias flag."""
    try:
        return db.query(QueryLog).filter(QueryLog.bias_flagged == bias_flagged).all()
    except SQLAlchemyError as e:
        logger.error(f"Failed to fetch queries by bias_flagged={bias_flagged}: {str(e)}", exc_info=True)
        return []

def get_queries_by_severity(db: Session, severity: str) -> List[QueryLog]:
    """Retrieve queries filtered by bias severity."""
    try:
        return db.query(QueryLog).filter(QueryLog.bias_severity == severity).all()
    except SQLAlchemyError as e:
        logger.error(f"Failed to fetch queries by severity={severity}: {str(e)}", exc_info=True)
        return []

def get_queries_by_ai_response_length(db: Session, min_length: int = 0, max_length: int = None) -> List[QueryLog]:
    """Retrieve queries filtered by AI response length."""
    try:
        query = db.query(QueryLog).filter(QueryLog.response_length >= min_length)
        if max_length:
            query = query.filter(QueryLog.response_length <= max_length)
        return query.all()
    except SQLAlchemyError as e:
        logger.error(f"Failed to fetch queries by response length: {str(e)}", exc_info=True)
        return []

def get_queries_by_model(db: Session, model_used: str) -> List[QueryLog]:
    """Retrieve queries filtered by AI model used."""
    try:
        return db.query(QueryLog).filter(QueryLog.model_used == model_used).all()
    except SQLAlchemyError as e:
        logger.error(f"Failed to fetch queries by model={model_used}: {str(e)}", exc_info=True)
        return []

def update_query(db: Session, query_id: str, **kwargs) -> Optional[QueryLog]:
    """Update a QueryLog with new values."""
    query = get_query_by_id(db, query_id)
    if not query:
        logger.warning(f"QueryLog id={query_id} not found for update")
        return None

    for key, value in kwargs.items():
        if hasattr(query, key):
            setattr(query, key, value)

    try:
        db.commit()
        db.refresh(query)
        logger.info(f"Updated QueryLog id={query_id} successfully")
        return query
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to update QueryLog id={query_id}: {str(e)}", exc_info=True)
        raise

def delete_query(db: Session, query_id: str) -> bool:
    """Delete a query by ID."""
    query = get_query_by_id(db, query_id)
    if not query:
        logger.warning(f"QueryLog id={query_id} not found for deletion")
        return False

    try:
        db.delete(query)
        db.commit()
        logger.info(f"Deleted QueryLog id={query_id} successfully")
        return True
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to delete QueryLog id={query_id}: {str(e)}", exc_info=True)
        raise

def create_audit_trail(
    db: Session,
    query_id: str,
    user_intent: str,
    safety_outcome: str,
    escalation_required: bool = False,
    notes: Optional[Dict[str, Any]] = None,
    reviewed_by: Optional[str] = None
) -> AuditTrail:
    """Create an audit trail entry for a query."""
    audit_trail = AuditTrail(
        query_id=query_id,
        user_intent=user_intent,
        safety_outcome=safety_outcome,
        escalation_required=escalation_required,
        notes=notes or {},
        reviewed_by=reviewed_by,
        reviewed_at=datetime.utcnow() if reviewed_by else None
    )
    
    try:
        db.add(audit_trail)
        db.commit()
        db.refresh(audit_trail)
        logger.info(f"Created AuditTrail for query_id={query_id} successfully")
        return audit_trail
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to create AuditTrail: {str(e)}", exc_info=True)
        raise

def create_cost_usage_log(
    db: Session,
    query_id: str,
    model_used: str,
    tokens_prompt: int,
    tokens_completion: int,
    cost_usd: float,
    processing_time: float,
    server_region: Optional[str] = None
) -> CostUsageLog:
    """Create a cost usage log entry for a query."""
    cost_log = CostUsageLog(
        query_id=query_id,
        model_used=model_used,
        tokens_prompt=tokens_prompt,
        tokens_completion=tokens_completion,
        tokens_total=tokens_prompt + tokens_completion,
        cost_usd=cost_usd,
        processing_time=processing_time,
        server_region=server_region
    )
    
    try:
        db.add(cost_log)
        db.commit()
        db.refresh(cost_log)
        logger.info(f"Created CostUsageLog for query_id={query_id} successfully")
        return cost_log
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to create CostUsageLog: {str(e)}", exc_info=True)
        raise

def create_user(db: Session, user: User) -> User:
    """Create a new user"""
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info(f"Created User id={user.id} successfully")
        return user
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to create User: {str(e)}", exc_info=True)
        raise

def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """Get user by username"""
    try:
        return db.query(User).filter(User.username == username).first()
    except SQLAlchemyError as e:
        logger.error(f"Failed to fetch User by username={username}: {str(e)}", exc_info=True)
        return None

def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Get user by email"""
    try:
        return db.query(User).filter(User.email == email).first()
    except SQLAlchemyError as e:
        logger.error(f"Failed to fetch User by email={email}: {str(e)}", exc_info=True)
        return None

def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
    """Get user by ID"""
    try:
        return db.query(User).filter(User.id == user_id).first()
    except SQLAlchemyError as e:
        logger.error(f"Failed to fetch User id={user_id}: {str(e)}", exc_info=True)
        return None
