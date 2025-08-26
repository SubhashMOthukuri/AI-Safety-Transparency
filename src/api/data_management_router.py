#!/usr/bin/env python3
"""
Data Management API Router
Provides comprehensive data management endpoints for export/import, retention policies, 
anonymization, and backup/restore operations
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, timezone
import uuid
import json
import os
import logging

# Import data management modules
from data_management.export_import import ExportImportManager
from data_management.backup_restore import BackupManager, BackupRestoreManager
from data_management.retention_policies import RetentionPolicyManager
from data_management.anonymization import AnonymizationManager

# Import security and database modules
from security.access_control import get_current_user, require_admin
from database.database import get_db
from database.crud import get_all_queries
from models.models import User, QueryLog

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/data-management", tags=["Data Management"])

# Request/Response Models
class ExportRequest(BaseModel):
    data_types: List[str] = Field(..., description="Types of data to export")
    format: str = Field("json", description="Export format (json, csv, excel)")
    filters: Optional[Dict[str, Any]] = Field(None, description="Data filters")
    include_metadata: bool = Field(True, description="Include metadata")
    compression: bool = Field(False, description="Enable compression")

class ImportRequest(BaseModel):
    data_type: str = Field(..., description="Type of data being imported")
    validation_mode: str = Field("strict", description="Validation mode (strict, lenient)")
    conflict_resolution: str = Field("skip", description="Conflict resolution (skip, overwrite, merge)")
    dry_run: bool = Field(False, description="Perform dry run without saving")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Import metadata")

class RetentionPolicyRequest(BaseModel):
    name: str = Field(..., description="Policy name")
    description: str = Field(..., description="Policy description")
    data_types: List[str] = Field(..., description="Affected data types")
    retention_period_days: int = Field(..., description="Retention period in days")
    action: str = Field(..., description="Action (delete, archive, anonymize)")
    enabled: bool = Field(True, description="Enable policy")
    schedule: str = Field("daily", description="Execution schedule")
    conditions: Optional[Dict[str, Any]] = Field(None, description="Additional conditions")

class AnonymizationPolicyRequest(BaseModel):
    name: str = Field(..., description="Policy name")
    description: str = Field(..., description="Policy description")
    data_types: List[str] = Field(..., description="Affected data types")
    anonymization_method: str = Field(..., description="Method (hash, mask, generalize, synthetic)")
    fields_to_anonymize: List[str] = Field(..., description="Fields to anonymize")
    preserve_format: bool = Field(True, description="Preserve data format")
    custom_rules: Optional[Dict[str, Any]] = Field(None, description="Custom anonymization rules")

class BackupRequest(BaseModel):
    backup_type: str = Field("full", description="Backup type (full, incremental, differential)")
    description: str = Field("", description="Backup description")
    include_files: bool = Field(True, description="Include file attachments")
    include_database: bool = Field(True, description="Include database")
    compression: bool = Field(True, description="Enable compression")
    encryption: bool = Field(True, description="Enable encryption")
    retention_days: int = Field(30, description="Retention period in days")

class RestoreRequest(BaseModel):
    backup_id: str = Field(..., description="Backup ID to restore from")
    restore_type: str = Field("full", description="Restore type (full, partial)")
    target_environment: str = Field("staging", description="Target environment")
    validate_only: bool = Field(False, description="Validate without restoring")
    conflict_resolution: str = Field("backup", description="Conflict resolution strategy")

# Data Export/Import Endpoints
@router.post("/export/start")
async def start_data_export(
    request: ExportRequest,
    current_user: dict = Depends(get_current_user),
    background_tasks: BackgroundTasks = None
):
    """Start a data export operation"""
    try:
        export_id = str(uuid.uuid4())
        
        # Start export in background
        if background_tasks:
            background_tasks.add_task(
                export_import_manager.export_data,
                export_id=export_id,
                user_id=current_user["id"],
                **request.dict()
            )
        
        return {
            "success": True,
            "export_id": export_id,
            "message": "Export started successfully",
            "status": "processing"
        }
    except Exception as e:
        logger.error(f"Failed to start export: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/export/status/{export_id}")
async def get_export_status(
    export_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get the status of an export operation"""
    try:
        status = export_import_manager.get_export_status(export_id, current_user["id"])
        return {
            "success": True,
            "export_id": export_id,
            "status": status
        }
    except Exception as e:
        logger.error(f"Failed to get export status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/export/download/{export_id}")
async def download_export(
    export_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Download a completed export"""
    try:
        download_info = export_import_manager.get_download_info(export_id, current_user["id"])
        if not download_info:
            raise HTTPException(status_code=404, detail="Export not found or not ready")
        
        return {
            "success": True,
            "download_url": download_info["download_url"],
            "expires_at": download_info["expires_at"],
            "file_size": download_info["file_size"]
        }
    except Exception as e:
        logger.error(f"Failed to get download info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/import/start")
async def start_data_import(
    file: UploadFile = File(...),
    request: ImportRequest = None,
    current_user: dict = Depends(get_current_user),
    background_tasks: BackgroundTasks = None
):
    """Start a data import operation"""
    try:
        import_id = str(uuid.uuid4())
        
        # Start import in background
        if background_tasks:
            background_tasks.add_task(
                export_import_manager.import_data,
                import_id=import_id,
                user_id=current_user["id"],
                file_path=file.filename,
                **request.dict() if request else {}
            )
        
        return {
            "success": True,
            "import_id": import_id,
            "message": "Import started successfully",
            "status": "processing"
        }
    except Exception as e:
        logger.error(f"Failed to start import: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/import/status/{import_id}")
async def get_import_status(
    import_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get the status of an import operation"""
    try:
        status = export_import_manager.get_import_status(import_id, current_user["id"])
        return {
            "success": True,
            "import_id": import_id,
            "status": status
        }
    except Exception as e:
        logger.error(f"Failed to get import status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/import/validate")
async def validate_import_data(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Validate import data without importing"""
    try:
        validation_result = export_import_manager.validate_import_data(
            file_path=file.filename,
            user_id=current_user["id"]
        )
        return {
            "success": True,
            "validation_result": validation_result
        }
    except Exception as e:
        logger.error(f"Failed to validate import data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/export/history")
async def get_export_history(
    current_user: dict = Depends(get_current_user),
    page: int = 1,
    page_size: int = 20
):
    """Get user's export history"""
    try:
        history = export_import_manager.get_export_history(
            user_id=current_user["id"],
            page=page,
            page_size=page_size
        )
        return {
            "success": True,
            "history": history["exports"],
            "total": history["total"],
            "page": page,
            "page_size": page_size
        }
    except Exception as e:
        logger.error(f"Failed to get export history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/export/cleanup/{export_id}")
async def cleanup_export(
    export_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Clean up an export file"""
    try:
        success = export_import_manager.cleanup_export(export_id, current_user["id"])
        if success:
            return {
                "success": True,
                "message": "Export cleaned up successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="Export not found")
    except Exception as e:
        logger.error(f"Failed to cleanup export: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Data Retention Policy Endpoints
@router.post("/retention/policies/create")
async def create_retention_policy(
    request: RetentionPolicyRequest,
    current_user: dict = Depends(require_admin)
):
    """Create a new data retention policy"""
    try:
        policy_id = retention_manager.create_policy(
            created_by=current_user["id"],
            **request.dict()
        )
        return {
            "success": True,
            "policy_id": policy_id,
            "message": "Retention policy created successfully"
        }
    except Exception as e:
        logger.error(f"Failed to create retention policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/retention/policies/list")
async def list_retention_policies(
    current_user: dict = Depends(get_current_user),
    enabled_only: bool = False
):
    """List data retention policies"""
    try:
        policies = retention_manager.list_policies(enabled_only=enabled_only)
        return {
            "success": True,
            "policies": policies
        }
    except Exception as e:
        logger.error(f"Failed to list retention policies: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/retention/policies/{policy_id}")
async def update_retention_policy(
    policy_id: str,
    request: RetentionPolicyRequest,
    current_user: dict = Depends(require_admin)
):
    """Update a data retention policy"""
    try:
        success = retention_manager.update_policy(
            policy_id=policy_id,
            updated_by=current_user["id"],
            **request.dict()
        )
        if success:
            return {
                "success": True,
                "message": "Retention policy updated successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="Policy not found")
    except Exception as e:
        logger.error(f"Failed to update retention policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/retention/policies/{policy_id}")
async def delete_retention_policy(
    policy_id: str,
    current_user: dict = Depends(require_admin)
):
    """Delete a data retention policy"""
    try:
        success = retention_manager.delete_policy(policy_id, current_user["id"])
        if success:
            return {
                "success": True,
                "message": "Retention policy deleted successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="Policy not found")
    except Exception as e:
        logger.error(f"Failed to delete retention policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/retention/apply/{policy_id}")
async def apply_retention_policy(
    policy_id: str,
    current_user: dict = Depends(require_admin),
    background_tasks: BackgroundTasks = None
):
    """Apply a retention policy to data"""
    try:
        job_id = str(uuid.uuid4())
        
        if background_tasks:
            background_tasks.add_task(
                retention_manager.apply_policy,
                policy_id=policy_id,
                job_id=job_id,
                applied_by=current_user["id"]
            )
        
        return {
            "success": True,
            "job_id": job_id,
            "message": "Retention policy application started"
        }
    except Exception as e:
        logger.error(f"Failed to apply retention policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/retention/status")
async def get_retention_status(
    current_user: dict = Depends(get_current_user)
):
    """Get data retention status and compliance"""
    try:
        status = retention_manager.get_retention_status()
        return {
            "success": True,
            "status": status
        }
    except Exception as e:
        logger.error(f"Failed to get retention status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/retention/compliance-report")
async def get_compliance_report(
    current_user: dict = Depends(require_admin),
    format: str = "json"
):
    """Get data retention compliance report"""
    try:
        report = retention_manager.generate_compliance_report(format=format)
        return {
            "success": True,
            "report": report
        }
    except Exception as e:
        logger.error(f"Failed to generate compliance report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Data Anonymization Endpoints
@router.post("/anonymization/policies/create")
async def create_anonymization_policy(
    request: AnonymizationPolicyRequest,
    current_user: dict = Depends(require_admin)
):
    """Create a new data anonymization policy"""
    try:
        policy_id = anonymization_manager.create_policy(
            created_by=current_user["id"],
            **request.dict()
        )
        return {
            "success": True,
            "policy_id": policy_id,
            "message": "Anonymization policy created successfully"
        }
    except Exception as e:
        logger.error(f"Failed to create anonymization policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/anonymization/policies/list")
async def list_anonymization_policies(
    current_user: dict = Depends(get_current_user)
):
    """List data anonymization policies"""
    try:
        policies = anonymization_manager.list_policies()
        return {
            "success": True,
            "policies": policies
        }
    except Exception as e:
        logger.error(f"Failed to list anonymization policies: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/anonymization/apply/{policy_id}")
async def apply_anonymization(
    policy_id: str,
    current_user: dict = Depends(require_admin),
    background_tasks: BackgroundTasks = None
):
    """Apply anonymization policy to data"""
    try:
        job_id = str(uuid.uuid4())
        
        if background_tasks:
            background_tasks.add_task(
                anonymization_manager.apply_policy,
                policy_id=policy_id,
                job_id=job_id,
                applied_by=current_user["id"]
            )
        
        return {
            "success": True,
            "job_id": job_id,
            "message": "Anonymization started"
        }
    except Exception as e:
        logger.error(f"Failed to start anonymization: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/anonymization/status/{job_id}")
async def get_anonymization_status(
    job_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get anonymization job status"""
    try:
        status = anonymization_manager.get_job_status(job_id)
        return {
            "success": True,
            "job_id": job_id,
            "status": status
        }
    except Exception as e:
        logger.error(f"Failed to get anonymization status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/anonymization/detect-pii")
async def detect_pii(
    data_sample: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """Detect PII in data sample"""
    try:
        pii_detection = anonymization_manager.detect_pii(data_sample)
        return {
            "success": True,
            "pii_detection": pii_detection
        }
    except Exception as e:
        logger.error(f"Failed to detect PII: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/anonymization/preview")
async def preview_anonymization(
    data_sample: Dict[str, Any],
    policy_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Preview anonymization results"""
    try:
        preview = anonymization_manager.preview_anonymization(data_sample, policy_id)
        return {
            "success": True,
            "preview": preview
        }
    except Exception as e:
        logger.error(f"Failed to preview anonymization: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/anonymization/validate")
async def validate_anonymization(
    current_user: dict = Depends(get_current_user)
):
    """Validate anonymization effectiveness"""
    try:
        validation = anonymization_manager.validate_anonymization()
        return {
            "success": True,
            "validation": validation
        }
    except Exception as e:
        logger.error(f"Failed to validate anonymization: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Backup & Restore Endpoints
@router.post("/backup/create")
async def create_backup(
    request: BackupRequest,
    current_user: dict = Depends(require_admin),
    background_tasks: BackgroundTasks = None
):
    """Create a system backup"""
    try:
        backup_id = str(uuid.uuid4())
        
        if background_tasks:
            background_tasks.add_task(
                backup_restore_manager.create_backup,
                backup_id=backup_id,
                created_by=current_user["id"],
                **request.dict()
            )
        
        return {
            "success": True,
            "backup_id": backup_id,
            "message": "Backup creation started"
        }
    except Exception as e:
        logger.error(f"Failed to start backup: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/backup/list")
async def list_backups(
    current_user: dict = Depends(require_admin),
    backup_type: Optional[str] = None
):
    """List available backups"""
    try:
        backups = backup_restore_manager.list_backups(backup_type=backup_type)
        return {
            "success": True,
            "backups": backups
        }
    except Exception as e:
        logger.error(f"Failed to list backups: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/backup/restore/{backup_id}")
async def restore_backup(
    backup_id: str,
    request: RestoreRequest,
    current_user: dict = Depends(require_admin),
    background_tasks: BackgroundTasks = None
):
    """Restore from a backup"""
    try:
        restore_id = str(uuid.uuid4())
        
        if background_tasks:
            background_tasks.add_task(
                backup_restore_manager.restore_backup,
                backup_id=backup_id,
                restore_id=restore_id,
                restored_by=current_user["id"],
                **request.dict()
            )
        
        return {
            "success": True,
            "restore_id": restore_id,
            "message": "Restore operation started"
        }
    except Exception as e:
        logger.error(f"Failed to start restore: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/backup/status/{backup_id}")
async def get_backup_status(
    backup_id: str,
    current_user: dict = Depends(require_admin)
):
    """Get backup creation status"""
    try:
        status = backup_restore_manager.get_backup_status(backup_id)
        return {
            "success": True,
            "backup_id": backup_id,
            "status": status
        }
    except Exception as e:
        logger.error(f"Failed to get backup status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/backup/delete/{backup_id}")
async def delete_backup(
    backup_id: str,
    current_user: dict = Depends(require_admin)
):
    """Delete a backup"""
    try:
        success = backup_restore_manager.delete_backup(backup_id, current_user["id"])
        if success:
            return {
                "success": True,
                "message": "Backup deleted successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="Backup not found")
    except Exception as e:
        logger.error(f"Failed to delete backup: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/backup/schedule")
async def schedule_backup(
    schedule_config: Dict[str, Any],
    current_user: dict = Depends(require_admin)
):
    """Schedule automated backups"""
    try:
        schedule_id = backup_restore_manager.schedule_backup(
            schedule_config=schedule_config,
            created_by=current_user["id"]
        )
        return {
            "success": True,
            "schedule_id": schedule_id,
            "message": "Backup schedule created successfully"
        }
    except Exception as e:
        logger.error(f"Failed to schedule backup: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/backup/verify/{backup_id}")
async def verify_backup(
    backup_id: str,
    current_user: dict = Depends(require_admin)
):
    """Verify backup integrity"""
    try:
        verification = backup_restore_manager.verify_backup(backup_id)
        return {
            "success": True,
            "backup_id": backup_id,
            "verification": verification
        }
    except Exception as e:
        logger.error(f"Failed to verify backup: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/backup/test-restore")
async def test_restore(
    backup_id: str,
    current_user: dict = Depends(require_admin),
    background_tasks: BackgroundTasks = None
):
    """Test restore operation without affecting production"""
    try:
        test_id = str(uuid.uuid4())
        
        if background_tasks:
            background_tasks.add_task(
                backup_restore_manager.test_restore,
                backup_id=backup_id,
                test_id=test_id,
                tested_by=current_user["id"]
            )
        
        return {
            "success": True,
            "test_id": test_id,
            "message": "Test restore started"
        }
    except Exception as e:
        logger.error(f"Failed to start test restore: {e}")
        raise HTTPException(status_code=500, detail=str(e))
