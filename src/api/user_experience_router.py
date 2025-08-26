#!/usr/bin/env python3
"""
User Experience API Router
Provides endpoints for user dashboard, bulk operations, search/filtering, and preferences
"""

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks, Body
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, timedelta, timezone
import uuid
import json
import os
import logging

# Import user experience modules
from user_experience.dashboard import DashboardManager, UserDashboardManager
from user_experience.preferences import PreferencesManager, PreferenceType, PreferenceCategory
from user_experience.search_filtering import SearchFilterManager
from user_experience.bulk_operations import BulkOperationsManager

# Import security and database modules
from security.access_control import get_current_user
from database.database import get_db
from models.models import User, UserProfile

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/user-experience", tags=["User Experience"])

# Request/Response Models
class DashboardConfigRequest(BaseModel):
    layout: str = Field(..., description="Dashboard layout configuration")
    widgets: List[Dict[str, Any]] = Field(..., description="Widget configurations")
    refresh_interval: Optional[int] = Field(None, description="Auto-refresh interval in seconds")

class BulkOperationRequest(BaseModel):
    operation_type: str = Field(..., description="Type of bulk operation")
    target_ids: List[str] = Field(..., description="List of target IDs")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Operation parameters")
    
class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    filters: Dict[str, Any] = Field(default_factory=dict, description="Search filters")
    sort_by: Optional[str] = Field(None, description="Sort field")
    sort_order: str = Field("asc", description="Sort order (asc/desc)")
    page: int = Field(1, description="Page number")
    page_size: int = Field(20, description="Items per page")

class PreferenceRequest(BaseModel):
    key: str = Field(..., description="Preference key")
    value: Any = Field(..., description="Preference value")

class PreferenceDefinitionRequest(BaseModel):
    key: str = Field(..., description="Preference key")
    name: str = Field(..., description="Display name")
    description: str = Field(..., description="Description")
    preference_type: PreferenceType = Field(..., description="Preference type")
    category: PreferenceCategory = Field(..., description="Preference category")
    default_value: Any = Field(..., description="Default value")
    allowed_values: Optional[List[Any]] = Field(None, description="Allowed values")
    min_value: Optional[Union[int, float]] = Field(None, description="Minimum value")
    max_value: Optional[Union[int, float]] = Field(None, description="Maximum value")
    validation_pattern: Optional[str] = Field(None, description="Validation regex pattern")
    requires_restart: bool = Field(False, description="Requires application restart")
    user_editable: bool = Field(True, description="User can edit this preference")
    admin_only: bool = Field(False, description="Only admins can modify")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

# Dashboard Endpoints
@router.get("/dashboard/layout/{user_id}")
async def get_dashboard_layout(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get user's dashboard layout configuration"""
    try:
        layout = user_dashboard_manager.get_user_dashboard_layout(user_id)
        return {
            "success": True,
            "layout": layout
        }
    except Exception as e:
        logger.error(f"Error getting dashboard layout: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/dashboard/layout/{user_id}")
async def save_dashboard_layout(
    user_id: str,
    config: DashboardConfigRequest,
    current_user: dict = Depends(get_current_user)
):
    """Save user's dashboard layout configuration"""
    try:
        success = user_dashboard_manager.save_user_dashboard_layout(
            user_id, config.layout, config.widgets, config.refresh_interval
        )
        
        if success:
            return {
                "success": True,
                "message": "Dashboard layout saved successfully"
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to save dashboard layout")
            
    except Exception as e:
        logger.error(f"Error saving dashboard layout: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard/widgets/{user_id}")
async def get_available_widgets(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get list of available dashboard widgets"""
    try:
        widgets = user_dashboard_manager.get_available_widgets()
        return {
            "success": True,
            "widgets": widgets
        }
    except Exception as e:
        logger.error(f"Error getting available widgets: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard/data/{user_id}")
async def get_dashboard_data(
    user_id: str,
    widget_ids: List[str] = Query(..., description="Widget IDs to fetch data for"),
    current_user: dict = Depends(get_current_user)
):
    """Get dashboard data for specified widgets"""
    try:
        data = user_dashboard_manager.get_dashboard_data(user_id, widget_ids)
        return {
            "success": True,
            "data": data
        }
    except Exception as e:
        logger.error(f"Error getting dashboard data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Bulk Operations Endpoints
@router.post("/bulk-operations/execute")
async def execute_bulk_operation(
    operation: BulkOperationRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Execute a bulk operation"""
    try:
        # Start bulk operation
        operation_id = bulk_operations_manager.start_bulk_operation(
            operation.operation_type,
            operation.target_ids,
            operation.parameters,
            current_user.get("user_id")
        )
        
        # Execute in background
        background_tasks.add_task(
            bulk_operations_manager.execute_bulk_operation,
            operation_id
        )
        
        return {
            "success": True,
            "operation_id": operation_id,
            "message": "Bulk operation started"
        }
        
    except Exception as e:
        logger.error(f"Error executing bulk operation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/bulk-operations/status/{operation_id}")
async def get_bulk_operation_status(
    operation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get status of a bulk operation"""
    try:
        status = bulk_operations_manager.get_operation_status(operation_id)
        if not status:
            raise HTTPException(status_code=404, detail="Operation not found")
            
        return {
            "success": True,
            "status": status
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting bulk operation status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/bulk-operations/history")
async def get_bulk_operations_history(
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    operation_type: Optional[str] = Query(None, description="Filter by operation type"),
    limit: int = Query(50, description="Maximum number of operations to return"),
    current_user: dict = Depends(get_current_user)
):
    """Get bulk operations history"""
    try:
        history = bulk_operations_manager.get_operations_history(
            user_id, operation_type, limit
        )
        
        return {
            "success": True,
            "history": history
        }
        
    except Exception as e:
        logger.error(f"Error getting bulk operations history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/bulk-operations/{operation_id}")
async def cancel_bulk_operation(
    operation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Cancel a running bulk operation"""
    try:
        success = bulk_operations_manager.cancel_operation(operation_id)
        
        if success:
            return {
                "success": True,
                "message": "Operation cancelled successfully"
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to cancel operation")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling bulk operation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Search and Filtering Endpoints
@router.post("/search")
async def search_data(
    search_request: SearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """Perform advanced search with filtering"""
    try:
        results = search_filter_manager.search(
            query=search_request.query,
            filters=search_request.filters,
            sort_by=search_request.sort_by,
            sort_order=search_request.sort_order,
            page=search_request.page,
            page_size=search_request.page_size,
            user_id=current_user.get("user_id")
        )
        
        return {
            "success": True,
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Error performing search: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search/filters")
async def get_available_filters(
    current_user: dict = Depends(get_current_user)
):
    """Get available search filters"""
    try:
        filters = search_filter_manager.get_available_filters()
        return {
            "success": True,
            "filters": filters
        }
    except Exception as e:
        logger.error(f"Error getting available filters: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/search/filters/save")
async def save_search_filter(
    name: str = Body(..., description="Filter name"),
    filters: Dict[str, Any] = Body(..., description="Filter configuration"),
    current_user: dict = Depends(get_current_user)
):
    """Save a custom search filter"""
    try:
        success = search_filter_manager.save_custom_filter(
            current_user.get("user_id"), name, filters
        )
        
        if success:
            return {
                "success": True,
                "message": "Filter saved successfully"
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to save filter")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error saving search filter: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search/filters/custom")
async def get_custom_filters(
    current_user: dict = Depends(get_current_user)
):
    """Get user's custom search filters"""
    try:
        filters = search_filter_manager.get_user_custom_filters(
            current_user.get("user_id")
        )
        
        return {
            "success": True,
            "filters": filters
        }
        
    except Exception as e:
        logger.error(f"Error getting custom filters: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Preferences Endpoints
@router.get("/preferences/{user_id}")
async def get_user_preferences(
    user_id: str,
    include_defaults: bool = Query(True, description="Include default values"),
    current_user: dict = Depends(get_current_user)
):
    """Get all user preferences"""
    try:
        preferences = preferences_manager.get_all_user_preferences(
            user_id, include_defaults
        )
        
        return {
            "success": True,
            "preferences": preferences
        }
        
    except Exception as e:
        logger.error(f"Error getting user preferences: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/preferences/{user_id}")
async def set_user_preference(
    user_id: str,
    preference: PreferenceRequest,
    current_user: dict = Depends(get_current_user)
):
    """Set a user preference"""
    try:
        success = preferences_manager.set_user_preference(
            user_id, preference.key, preference.value, current_user.get("user_id")
        )
        
        if success:
            return {
                "success": True,
                "message": "Preference updated successfully"
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to update preference")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error setting user preference: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/preferences/{user_id}/{key}")
async def delete_user_preference(
    user_id: str,
    key: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a user preference (revert to default)"""
    try:
        success = preferences_manager.delete_user_preference(user_id, key)
        
        if success:
            return {
                "success": True,
                "message": "Preference reset to default"
            }
        else:
            raise HTTPException(status_code=404, detail="Preference not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user preference: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/preferences/{user_id}/reset")
async def reset_user_preferences(
    user_id: str,
    category: Optional[PreferenceCategory] = Body(None, description="Category to reset"),
    current_user: dict = Depends(get_current_user)
):
    """Reset user preferences to defaults"""
    try:
        reset_count = preferences_manager.reset_user_preferences(user_id, category)
        
        return {
            "success": True,
            "message": f"Reset {reset_count} preferences to defaults"
        }
        
    except Exception as e:
        logger.error(f"Error resetting user preferences: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/preferences/definitions")
async def get_preference_definitions(
    category: Optional[PreferenceCategory] = Query(None, description="Filter by category"),
    user_editable_only: bool = Query(False, description="Only user-editable preferences"),
    admin_only: bool = Query(False, description="Only admin preferences"),
    current_user: dict = Depends(get_current_user)
):
    """Get preference definitions"""
    try:
        definitions = preferences_manager.list_preference_definitions(
            category, user_editable_only, admin_only
        )
        
        # Convert to dict format
        definitions_dict = []
        for definition in definitions:
            definitions_dict.append({
                "key": definition.key,
                "name": definition.name,
                "description": definition.description,
                "type": definition.preference_type.value,
                "category": definition.category.value,
                "default_value": definition.default_value,
                "allowed_values": definition.allowed_values,
                "min_value": definition.min_value,
                "max_value": definition.max_value,
                "validation_pattern": definition.validation_pattern,
                "requires_restart": definition.requires_restart,
                "user_editable": definition.user_editable,
                "admin_only": definition.admin_only,
                "metadata": definition.metadata
            })
        
        return {
            "success": True,
            "definitions": definitions_dict
        }
        
    except Exception as e:
        logger.error(f"Error getting preference definitions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/preferences/definitions")
async def register_preference_definition(
    definition_request: PreferenceDefinitionRequest,
    current_user: dict = Depends(get_current_user)
):
    """Register a new preference definition (admin only)"""
    try:
        # Check if user is admin
        if not current_user.get("is_admin", False):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        definition = PreferenceDefinition(
            key=definition_request.key,
            name=definition_request.name,
            description=definition_request.description,
            preference_type=definition_request.preference_type,
            category=definition_request.category,
            default_value=definition_request.default_value,
            allowed_values=definition_request.allowed_values,
            min_value=definition_request.min_value,
            max_value=definition_request.max_value,
            validation_pattern=definition_request.validation_pattern,
            requires_restart=definition_request.requires_restart,
            user_editable=definition_request.user_editable,
            admin_only=definition_request.admin_only,
            metadata=definition_request.metadata
        )
        
        preferences_manager.register_preference(definition)
        
        return {
            "success": True,
            "message": "Preference definition registered successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error registering preference definition: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/preferences/{user_id}/export")
async def export_user_preferences(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Export user preferences for backup"""
    try:
        export_data = preferences_manager.export_user_preferences(user_id)
        
        return {
            "success": True,
            "export_data": export_data
        }
        
    except Exception as e:
        logger.error(f"Error exporting user preferences: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/preferences/{user_id}/import")
async def import_user_preferences(
    user_id: str,
    import_data: Dict[str, Any] = Body(..., description="Preferences export data"),
    overwrite_existing: bool = Body(False, description="Overwrite existing preferences"),
    current_user: dict = Depends(get_current_user)
):
    """Import user preferences from backup"""
    try:
        result = preferences_manager.import_user_preferences(
            user_id, import_data, overwrite_existing
        )
        
        return {
            "success": True,
            "result": result
        }
        
    except Exception as e:
        logger.error(f"Error importing user preferences: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/preferences/{user_id}/summary")
async def get_preferences_summary(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get summary of user's preference usage"""
    try:
        summary = preferences_manager.get_preferences_summary(user_id)
        
        return {
            "success": True,
            "summary": summary
        }
        
    except Exception as e:
        logger.error(f"Error getting preferences summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/preferences/categories")
async def get_preference_categories(
    current_user: dict = Depends(get_current_user)
):
    """Get all preference categories with counts"""
    try:
        categories = preferences_manager.get_preference_categories()
        
        return {
            "success": True,
            "categories": categories
        }
        
    except Exception as e:
        logger.error(f"Error getting preference categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Advanced Search APIs
@router.post("/search/advanced")
async def advanced_search(
    request: SearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """Perform advanced search with complex filters and sorting"""
    try:
        results = search_filter_manager.advanced_search(
            user_id=current_user["id"],
            query=request.query,
            filters=request.filters,
            sort_by=request.sort_by,
            sort_order=request.sort_order,
            page=request.page,
            page_size=request.page_size
        )
        
        return {
            "success": True,
            "results": results["data"],
            "total": results["total"],
            "page": request.page,
            "page_size": request.page_size,
            "total_pages": results["total_pages"]
        }
        
    except Exception as e:
        logger.error(f"Error performing advanced search: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search/suggestions")
async def get_search_suggestions(
    query: str,
    limit: int = 10,
    current_user: dict = Depends(get_current_user)
):
    """Get search suggestions based on query"""
    try:
        suggestions = search_filter_manager.get_search_suggestions(
            user_id=current_user["id"],
            query=query,
            limit=limit
        )
        
        return {
            "success": True,
            "suggestions": suggestions
        }
        
    except Exception as e:
        logger.error(f"Error getting search suggestions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search/history/{user_id}")
async def get_search_history(
    user_id: str,
    page: int = 1,
    page_size: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Get user's search history"""
    try:
        history = search_filter_manager.get_search_history(
            user_id=user_id,
            page=page,
            page_size=page_size
        )
        
        return {
            "success": True,
            "history": history["searches"],
            "total": history["total"],
            "page": page,
            "page_size": page_size
        }
        
    except Exception as e:
        logger.error(f"Error getting search history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search/analytics")
async def get_search_analytics(
    time_window_days: int = 30,
    current_user: dict = Depends(get_current_user)
):
    """Get search analytics and insights"""
    try:
        analytics = search_filter_manager.get_search_analytics(
            user_id=current_user["id"],
            time_window_days=time_window_days
        )
        
        return {
            "success": True,
            "analytics": analytics
        }
        
    except Exception as e:
        logger.error(f"Error getting search analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/search/filters/save")
async def save_search_filter(
    filter_config: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """Save a custom search filter for reuse"""
    try:
        filter_id = search_filter_manager.save_custom_filter(
            user_id=current_user["id"],
            filter_config=filter_config
        )
        
        return {
            "success": True,
            "filter_id": filter_id,
            "message": "Search filter saved successfully"
        }
        
    except Exception as e:
        logger.error(f"Error saving search filter: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search/filters/custom")
async def get_custom_filters(
    current_user: dict = Depends(get_current_user)
):
    """Get user's custom search filters"""
    try:
        filters = search_filter_manager.get_custom_filters(current_user["id"])
        
        return {
            "success": True,
            "filters": filters
        }
        
    except Exception as e:
        logger.error(f"Error getting custom filters: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/search/filters/{filter_id}")
async def delete_custom_filter(
    filter_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a custom search filter"""
    try:
        success = search_filter_manager.delete_custom_filter(
            filter_id=filter_id,
            user_id=current_user["id"]
        )
        
        if success:
            return {
                "success": True,
                "message": "Search filter deleted successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="Filter not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting search filter: {e}")
        raise HTTPException(status_code=500, detail=str(e))
