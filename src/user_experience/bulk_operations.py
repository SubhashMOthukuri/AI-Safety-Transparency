#!/usr/bin/env python3
"""
Bulk Operations System
Provides efficient bulk operations for user management and data processing
"""

import asyncio
import json
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

class BulkOperationType(Enum):
    """Types of bulk operations"""
    USER_CREATE = "user_create"
    USER_UPDATE = "user_update"
    USER_DELETE = "user_delete"
    USER_ROLE_UPDATE = "user_role_update"
    USER_STATUS_UPDATE = "user_status_update"
    API_KEY_CREATE = "api_key_create"
    API_KEY_REVOKE = "api_key_revoke"
    PERMISSION_GRANT = "permission_grant"
    PERMISSION_REVOKE = "permission_revoke"
    DATA_EXPORT = "data_export"
    DATA_IMPORT = "data_import"
    DATA_ANONYMIZE = "data_anonymize"
    BACKUP_CREATE = "backup_create"
    ALERT_ACKNOWLEDGE = "alert_acknowledge"
    QUERY_PROCESS = "query_process"
    CUSTOM = "custom"

class BulkOperationStatus(Enum):
    """Status of bulk operations"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    PARTIAL = "partial"  # Some items succeeded, some failed
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class BulkOperationItem:
    """Individual item in a bulk operation"""
    id: str
    data: Dict[str, Any]
    status: str = "pending"
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    processed_at: Optional[datetime] = None

@dataclass
class BulkOperation:
    """Bulk operation definition and tracking"""
    id: str
    name: str
    operation_type: BulkOperationType
    items: List[BulkOperationItem]
    status: BulkOperationStatus = BulkOperationStatus.PENDING
    created_by: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    total_items: int = 0
    processed_items: int = 0
    successful_items: int = 0
    failed_items: int = 0
    progress_percentage: float = 0.0
    configuration: Dict[str, Any] = field(default_factory=dict)
    results_summary: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        self.total_items = len(self.items)
    
    def update_progress(self):
        """Update progress statistics"""
        self.processed_items = len([item for item in self.items if item.status in ["success", "failed"]])
        self.successful_items = len([item for item in self.items if item.status == "success"])
        self.failed_items = len([item for item in self.items if item.status == "failed"])
        
        if self.total_items > 0:
            self.progress_percentage = (self.processed_items / self.total_items) * 100
        
        # Update overall status
        if self.processed_items == 0:
            self.status = BulkOperationStatus.PENDING
        elif self.processed_items < self.total_items:
            self.status = BulkOperationStatus.RUNNING
        elif self.failed_items == 0:
            self.status = BulkOperationStatus.COMPLETED
        elif self.successful_items == 0:
            self.status = BulkOperationStatus.FAILED
        else:
            self.status = BulkOperationStatus.PARTIAL

class BulkOperationManager:
    """Manages bulk operations with progress tracking and error handling"""
    
    def __init__(self, max_workers: int = 10):
        self.operations: Dict[str, BulkOperation] = {}
        self.active_operations: Dict[str, threading.Thread] = {}
        self.max_workers = max_workers
        self.operation_handlers: Dict[BulkOperationType, Callable] = {}
        
        # Register default operation handlers
        self._register_default_handlers()
    
    def _register_default_handlers(self):
        """Register default operation handlers"""
        self.operation_handlers[BulkOperationType.USER_CREATE] = self._handle_user_create
        self.operation_handlers[BulkOperationType.USER_UPDATE] = self._handle_user_update
        self.operation_handlers[BulkOperationType.USER_DELETE] = self._handle_user_delete
        self.operation_handlers[BulkOperationType.USER_ROLE_UPDATE] = self._handle_user_role_update
        self.operation_handlers[BulkOperationType.API_KEY_CREATE] = self._handle_api_key_create
        self.operation_handlers[BulkOperationType.API_KEY_REVOKE] = self._handle_api_key_revoke
        self.operation_handlers[BulkOperationType.PERMISSION_GRANT] = self._handle_permission_grant
        self.operation_handlers[BulkOperationType.PERMISSION_REVOKE] = self._handle_permission_revoke
        self.operation_handlers[BulkOperationType.DATA_EXPORT] = self._handle_data_export
        self.operation_handlers[BulkOperationType.DATA_ANONYMIZE] = self._handle_data_anonymize
        self.operation_handlers[BulkOperationType.ALERT_ACKNOWLEDGE] = self._handle_alert_acknowledge
    
    def register_handler(self, operation_type: BulkOperationType, handler: Callable):
        """Register a custom handler for an operation type"""
        self.operation_handlers[operation_type] = handler
        logger.info(f"Registered custom handler for {operation_type.value}")
    
    def create_bulk_operation(self, name: str, operation_type: BulkOperationType, 
                            items_data: List[Dict[str, Any]], created_by: str,
                            configuration: Optional[Dict[str, Any]] = None) -> BulkOperation:
        """Create a new bulk operation"""
        
        # Generate operation ID
        operation_id = f"bulk_{int(datetime.now().timestamp())}_{operation_type.value}"
        
        # Create operation items
        items = []
        for i, item_data in enumerate(items_data):
            item = BulkOperationItem(
                id=f"{operation_id}_item_{i}",
                data=item_data
            )
            items.append(item)
        
        # Create bulk operation
        operation = BulkOperation(
            id=operation_id,
            name=name,
            operation_type=operation_type,
            items=items,
            created_by=created_by,
            configuration=configuration or {}
        )
        
        self.operations[operation_id] = operation
        
        logger.info(f"Created bulk operation: {name} ({len(items)} items)")
        return operation
    
    def execute_bulk_operation(self, operation_id: str, async_execution: bool = True) -> bool:
        """Execute a bulk operation"""
        operation = self.operations.get(operation_id)
        if not operation:
            logger.error(f"Bulk operation not found: {operation_id}")
            return False
        
        if operation.status != BulkOperationStatus.PENDING:
            logger.error(f"Bulk operation {operation_id} is not in pending status")
            return False
        
        handler = self.operation_handlers.get(operation.operation_type)
        if not handler:
            logger.error(f"No handler registered for operation type: {operation.operation_type.value}")
            return False
        
        if async_execution:
            # Execute in background thread
            execution_thread = threading.Thread(
                target=self._execute_operation_thread,
                args=(operation, handler),
                name=f"bulk_op_{operation_id}"
            )
            
            self.active_operations[operation_id] = execution_thread
            execution_thread.start()
        else:
            # Execute synchronously
            self._execute_operation(operation, handler)
        
        return True
    
    def _execute_operation_thread(self, operation: BulkOperation, handler: Callable):
        """Execute operation in a separate thread"""
        try:
            self._execute_operation(operation, handler)
        finally:
            # Remove from active operations
            if operation.id in self.active_operations:
                del self.active_operations[operation.id]
    
    def _execute_operation(self, operation: BulkOperation, handler: Callable):
        """Execute the bulk operation"""
        try:
            operation.status = BulkOperationStatus.RUNNING
            operation.started_at = datetime.now(timezone.utc)
            
            logger.info(f"Starting bulk operation: {operation.name}")
            
            # Process items in parallel using ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit all items for processing
                future_to_item = {
                    executor.submit(self._process_item, item, handler, operation): item
                    for item in operation.items
                }
                
                # Process completed items as they finish
                for future in as_completed(future_to_item):
                    item = future_to_item[future]
                    try:
                        result = future.result()
                        if result["success"]:
                            item.status = "success"
                            item.result = result.get("data", {})
                        else:
                            item.status = "failed"
                            item.error = result.get("error", "Unknown error")
                    except Exception as e:
                        item.status = "failed"
                        item.error = str(e)
                        logger.error(f"Error processing item {item.id}: {e}")
                    
                    item.processed_at = datetime.now(timezone.utc)
                    operation.update_progress()
            
            # Finalize operation
            operation.completed_at = datetime.now(timezone.utc)
            operation.update_progress()
            
            # Generate results summary
            operation.results_summary = self._generate_results_summary(operation)
            
            logger.info(f"Completed bulk operation: {operation.name} "
                       f"({operation.successful_items}/{operation.total_items} successful)")
        
        except Exception as e:
            operation.status = BulkOperationStatus.FAILED
            operation.completed_at = datetime.now(timezone.utc)
            logger.error(f"Bulk operation failed: {operation.name} - {e}")
    
    def _process_item(self, item: BulkOperationItem, handler: Callable, 
                     operation: BulkOperation) -> Dict[str, Any]:
        """Process a single item"""
        try:
            return handler(item, operation)
        except Exception as e:
            logger.error(f"Handler failed for item {item.id}: {e}")
            return {"success": False, "error": str(e)}
    
    def _generate_results_summary(self, operation: BulkOperation) -> Dict[str, Any]:
        """Generate a summary of operation results"""
        summary = {
            "total_items": operation.total_items,
            "successful_items": operation.successful_items,
            "failed_items": operation.failed_items,
            "success_rate": (operation.successful_items / operation.total_items * 100) if operation.total_items > 0 else 0,
            "execution_time": None,
            "errors": []
        }
        
        if operation.started_at and operation.completed_at:
            execution_time = (operation.completed_at - operation.started_at).total_seconds()
            summary["execution_time"] = execution_time
            summary["items_per_second"] = operation.total_items / execution_time if execution_time > 0 else 0
        
        # Collect unique errors
        errors = {}
        for item in operation.items:
            if item.error:
                if item.error not in errors:
                    errors[item.error] = 0
                errors[item.error] += 1
        
        summary["errors"] = [{"error": error, "count": count} for error, count in errors.items()]
        
        return summary
    
    # Default operation handlers
    def _handle_user_create(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk user creation"""
        try:
            user_data = item.data
            
            # Validate required fields
            required_fields = ["username", "email", "role"]
            for field in required_fields:
                if field not in user_data:
                    return {"success": False, "error": f"Missing required field: {field}"}
            
            # Simulate user creation (replace with actual user creation logic)
            new_user = {
                "id": f"user_{int(datetime.now().timestamp())}_{hash(user_data['email']) % 10000}",
                "username": user_data["username"],
                "email": user_data["email"],
                "role": user_data["role"],
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            
            return {"success": True, "data": new_user}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_user_update(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk user updates"""
        try:
            update_data = item.data
            
            if "user_id" not in update_data:
                return {"success": False, "error": "Missing user_id"}
            
            # Simulate user update (replace with actual user update logic)
            updated_user = {
                "id": update_data["user_id"],
                "updated_fields": {k: v for k, v in update_data.items() if k != "user_id"},
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            
            return {"success": True, "data": updated_user}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_user_delete(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk user deletion"""
        try:
            delete_data = item.data
            
            if "user_id" not in delete_data:
                return {"success": False, "error": "Missing user_id"}
            
            # Simulate user deletion (replace with actual user deletion logic)
            return {"success": True, "data": {"deleted_user_id": delete_data["user_id"]}}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_user_role_update(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk user role updates"""
        try:
            role_data = item.data
            
            required_fields = ["user_id", "new_role"]
            for field in required_fields:
                if field not in role_data:
                    return {"success": False, "error": f"Missing required field: {field}"}
            
            # Simulate role update (replace with actual role update logic)
            return {
                "success": True, 
                "data": {
                    "user_id": role_data["user_id"],
                    "old_role": role_data.get("old_role", "unknown"),
                    "new_role": role_data["new_role"],
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_api_key_create(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk API key creation"""
        try:
            key_data = item.data
            
            required_fields = ["user_id", "name", "scopes"]
            for field in required_fields:
                if field not in key_data:
                    return {"success": False, "error": f"Missing required field: {field}"}
            
            # Simulate API key creation (replace with actual API key creation logic)
            new_key = {
                "key_id": f"key_{int(datetime.now().timestamp())}_{hash(key_data['name']) % 10000}",
                "user_id": key_data["user_id"],
                "name": key_data["name"],
                "scopes": key_data["scopes"],
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            
            return {"success": True, "data": new_key}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_api_key_revoke(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk API key revocation"""
        try:
            revoke_data = item.data
            
            if "key_id" not in revoke_data:
                return {"success": False, "error": "Missing key_id"}
            
            # Simulate API key revocation (replace with actual revocation logic)
            return {
                "success": True,
                "data": {
                    "key_id": revoke_data["key_id"],
                    "revoked_at": datetime.now(timezone.utc).isoformat(),
                    "reason": revoke_data.get("reason", "Bulk revocation")
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_permission_grant(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk permission grants"""
        try:
            perm_data = item.data
            
            required_fields = ["user_id", "resource", "action"]
            for field in required_fields:
                if field not in perm_data:
                    return {"success": False, "error": f"Missing required field: {field}"}
            
            # Simulate permission grant (replace with actual permission logic)
            return {
                "success": True,
                "data": {
                    "user_id": perm_data["user_id"],
                    "resource": perm_data["resource"],
                    "action": perm_data["action"],
                    "granted_at": datetime.now(timezone.utc).isoformat()
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_permission_revoke(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk permission revocation"""
        try:
            perm_data = item.data
            
            required_fields = ["user_id", "resource", "action"]
            for field in required_fields:
                if field not in perm_data:
                    return {"success": False, "error": f"Missing required field: {field}"}
            
            # Simulate permission revocation (replace with actual permission logic)
            return {
                "success": True,
                "data": {
                    "user_id": perm_data["user_id"],
                    "resource": perm_data["resource"],
                    "action": perm_data["action"],
                    "revoked_at": datetime.now(timezone.utc).isoformat()
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_data_export(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk data export"""
        try:
            export_data = item.data
            
            # Simulate data export (replace with actual export logic)
            return {
                "success": True,
                "data": {
                    "export_id": f"export_{int(datetime.now().timestamp())}",
                    "data_type": export_data.get("data_type", "unknown"),
                    "format": export_data.get("format", "json"),
                    "exported_at": datetime.now(timezone.utc).isoformat()
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_data_anonymize(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk data anonymization"""
        try:
            anon_data = item.data
            
            # Simulate data anonymization (replace with actual anonymization logic)
            return {
                "success": True,
                "data": {
                    "record_id": anon_data.get("record_id", "unknown"),
                    "fields_anonymized": anon_data.get("fields", []),
                    "anonymized_at": datetime.now(timezone.utc).isoformat()
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _handle_alert_acknowledge(self, item: BulkOperationItem, operation: BulkOperation) -> Dict[str, Any]:
        """Handle bulk alert acknowledgment"""
        try:
            alert_data = item.data
            
            if "alert_id" not in alert_data:
                return {"success": False, "error": "Missing alert_id"}
            
            # Simulate alert acknowledgment (replace with actual alert logic)
            return {
                "success": True,
                "data": {
                    "alert_id": alert_data["alert_id"],
                    "acknowledged_by": alert_data.get("acknowledged_by", "system"),
                    "acknowledged_at": datetime.now(timezone.utc).isoformat()
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_operation(self, operation_id: str) -> Optional[BulkOperation]:
        """Get a bulk operation by ID"""
        return self.operations.get(operation_id)
    
    def list_operations(self, created_by: Optional[str] = None, 
                       status: Optional[BulkOperationStatus] = None,
                       operation_type: Optional[BulkOperationType] = None) -> List[BulkOperation]:
        """List bulk operations with optional filtering"""
        operations = list(self.operations.values())
        
        if created_by:
            operations = [op for op in operations if op.created_by == created_by]
        
        if status:
            operations = [op for op in operations if op.status == status]
        
        if operation_type:
            operations = [op for op in operations if op.operation_type == operation_type]
        
        return sorted(operations, key=lambda op: op.created_at, reverse=True)
    
    def cancel_operation(self, operation_id: str) -> bool:
        """Cancel a running bulk operation"""
        operation = self.operations.get(operation_id)
        if not operation or operation.status not in [BulkOperationStatus.PENDING, BulkOperationStatus.RUNNING]:
            return False
        
        operation.status = BulkOperationStatus.CANCELLED
        operation.completed_at = datetime.now(timezone.utc)
        
        # Note: Actual thread cancellation is complex in Python
        # This sets the status but doesn't forcibly stop the thread
        logger.info(f"Cancelled bulk operation: {operation.name}")
        return True
    
    def get_operation_statistics(self) -> Dict[str, Any]:
        """Get statistics about bulk operations"""
        total_operations = len(self.operations)
        active_operations = len(self.active_operations)
        
        status_counts = {}
        type_counts = {}
        
        for operation in self.operations.values():
            # Count by status
            status = operation.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
            
            # Count by type
            op_type = operation.operation_type.value
            type_counts[op_type] = type_counts.get(op_type, 0) + 1
        
        return {
            "total_operations": total_operations,
            "active_operations": active_operations,
            "operations_by_status": status_counts,
            "operations_by_type": type_counts,
            "registered_handlers": len(self.operation_handlers)
        }

# Global bulk operation manager
bulk_operation_manager = BulkOperationManager()

# Convenience functions
def create_bulk_user_creation(users_data: List[Dict[str, Any]], created_by: str) -> BulkOperation:
    """Create a bulk user creation operation"""
    return bulk_operation_manager.create_bulk_operation(
        "Bulk User Creation",
        BulkOperationType.USER_CREATE,
        users_data,
        created_by
    )

def create_bulk_user_role_update(role_updates: List[Dict[str, Any]], created_by: str) -> BulkOperation:
    """Create a bulk user role update operation"""
    return bulk_operation_manager.create_bulk_operation(
        "Bulk User Role Update",
        BulkOperationType.USER_ROLE_UPDATE,
        role_updates,
        created_by
    )

def execute_bulk_operation(operation_id: str) -> bool:
    """Execute a bulk operation"""
    return bulk_operation_manager.execute_bulk_operation(operation_id)

# Manager class for API integration
class BulkOperationsManager:
    """Manager class for bulk operations API integration"""
    
    def __init__(self):
        self.bulk_manager = bulk_operation_manager
    
    def execute_bulk_operation(self, operation_config: Dict[str, Any], user_id: str):
        """Execute a bulk operation from API request"""
        operation_type = BulkOperationType(operation_config.get("operation_type", "custom"))
        items_data = operation_config.get("items", [])
        name = operation_config.get("name", f"Bulk {operation_type.value}")
        
        # Create the operation
        operation = self.bulk_manager.create_bulk_operation(
            name=name,
            operation_type=operation_type,
            items_data=items_data,
            created_by=user_id,
            configuration=operation_config.get("configuration", {})
        )
        
        # Execute the operation
        success = self.bulk_manager.execute_bulk_operation(operation.id, async_execution=True)
        
        return {
            "operation_id": operation.id,
            "success": success,
            "message": "Bulk operation started" if success else "Failed to start bulk operation"
        }
    
    def get_operation_status(self, operation_id: str):
        """Get the status of a bulk operation"""
        operation = self.bulk_manager.get_operation(operation_id)
        if not operation:
            return None
        
        return {
            "operation_id": operation.id,
            "name": operation.name,
            "status": operation.status.value,
            "progress_percentage": operation.progress_percentage,
            "total_items": operation.total_items,
            "processed_items": operation.processed_items,
            "successful_items": operation.successful_items,
            "failed_items": operation.failed_items,
            "created_at": operation.created_at.isoformat(),
            "started_at": operation.started_at.isoformat() if operation.started_at else None,
            "completed_at": operation.completed_at.isoformat() if operation.completed_at else None,
            "results_summary": operation.results_summary
        }
    
    def get_operations_history(self, user_id: str, limit: int = 50):
        """Get user's bulk operations history"""
        operations = self.bulk_manager.list_operations(created_by=user_id)
        operations = operations[:limit]  # Limit results
        
        return {
            "operations": [
                {
                    "operation_id": op.id,
                    "name": op.name,
                    "operation_type": op.operation_type.value,
                    "status": op.status.value,
                    "total_items": op.total_items,
                    "successful_items": op.successful_items,
                    "failed_items": op.failed_items,
                    "created_at": op.created_at.isoformat(),
                    "completed_at": op.completed_at.isoformat() if op.completed_at else None
                }
                for op in operations
            ],
            "total": len(operations)
        }
    
    def cancel_operation(self, operation_id: str):
        """Cancel a bulk operation"""
        success = self.bulk_manager.cancel_operation(operation_id)
        return {
            "success": success,
            "message": "Operation cancelled" if success else "Failed to cancel operation"
        }

# Create the manager instance
bulk_operations_manager = BulkOperationsManager()
