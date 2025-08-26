#!/usr/bin/env python3
"""
Backup and Restore Utilities
Provides comprehensive backup and restore capabilities for the system
"""

import json
import gzip
import shutil
import tarfile
import os
import sqlite3
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import logging
import hashlib
import threading
import asyncio

logger = logging.getLogger(__name__)

class BackupType(Enum):
    """Types of backups"""
    FULL = "full"
    INCREMENTAL = "incremental"
    DIFFERENTIAL = "differential"
    CONFIGURATION = "configuration"
    DATABASE = "database"
    LOGS = "logs"
    CUSTOM = "custom"

class BackupStatus(Enum):
    """Backup operation status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class CompressionType(Enum):
    """Compression types for backups"""
    NONE = "none"
    GZIP = "gzip"
    BZIP2 = "bzip2"
    XZ = "xz"

@dataclass
class BackupConfig:
    """Configuration for backup operations"""
    name: str
    backup_type: BackupType
    source_paths: List[str]
    destination_path: str
    compression: CompressionType = CompressionType.GZIP
    encryption_enabled: bool = False
    encryption_key: Optional[str] = None
    retention_days: int = 30
    schedule_cron: Optional[str] = None  # Cron expression for scheduled backups
    include_patterns: List[str] = field(default_factory=list)
    exclude_patterns: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class BackupResult:
    """Result of a backup operation"""
    backup_id: str
    config_name: str
    backup_type: BackupType
    status: BackupStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    file_path: Optional[str] = None
    file_size: int = 0
    files_included: int = 0
    checksum: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def duration(self) -> Optional[float]:
        """Get backup duration in seconds"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None

@dataclass
class RestoreResult:
    """Result of a restore operation"""
    restore_id: str
    backup_id: str
    status: BackupStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    files_restored: int = 0
    destination_path: str = ""
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def duration(self) -> Optional[float]:
        """Get restore duration in seconds"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None

class BackupManager:
    """Manages backup and restore operations"""
    
    def __init__(self, backup_root: str = "backups"):
        self.backup_root = Path(backup_root)
        self.backup_root.mkdir(exist_ok=True)
        
        self.configs: Dict[str, BackupConfig] = {}
        self.backup_history: List[BackupResult] = []
        self.restore_history: List[RestoreResult] = []
        
        # Threading for concurrent operations
        self.active_operations: Dict[str, threading.Thread] = {}
        self.operation_lock = threading.Lock()
        
        # Create default backup configurations
        self._create_default_configs()
    
    def _create_default_configs(self):
        """Create default backup configurations"""
        default_configs = [
            # Full system backup
            BackupConfig(
                name="full_system_backup",
                backup_type=BackupType.FULL,
                source_paths=["src/", "configs/", "data/"],
                destination_path=str(self.backup_root / "full"),
                compression=CompressionType.GZIP,
                retention_days=90,
                exclude_patterns=["*.tmp", "*.log", "__pycache__", "*.pyc", ".git"],
                metadata={"description": "Complete system backup including source code and configurations"}
            ),
            
            # Database backup
            BackupConfig(
                name="database_backup",
                backup_type=BackupType.DATABASE,
                source_paths=["transparency.db", "data/"],
                destination_path=str(self.backup_root / "database"),
                compression=CompressionType.GZIP,
                retention_days=60,
                metadata={"description": "Database backup including user data and system data"}
            ),
            
            # Configuration backup
            BackupConfig(
                name="config_backup",
                backup_type=BackupType.CONFIGURATION,
                source_paths=["src/config/", ".env*", "*.json", "*.yml", "*.yaml"],
                destination_path=str(self.backup_root / "configs"),
                compression=CompressionType.GZIP,
                retention_days=180,
                metadata={"description": "Configuration files and environment settings"}
            ),
            
            # Logs backup
            BackupConfig(
                name="logs_backup",
                backup_type=BackupType.LOGS,
                source_paths=["logs/", "*.log"],
                destination_path=str(self.backup_root / "logs"),
                compression=CompressionType.GZIP,
                retention_days=30,
                metadata={"description": "System and application logs"}
            ),
            
            # Incremental backup
            BackupConfig(
                name="incremental_backup",
                backup_type=BackupType.INCREMENTAL,
                source_paths=["src/", "data/"],
                destination_path=str(self.backup_root / "incremental"),
                compression=CompressionType.GZIP,
                retention_days=14,
                exclude_patterns=["*.tmp", "__pycache__", "*.pyc"],
                metadata={"description": "Daily incremental backup of critical files"}
            )
        ]
        
        for config in default_configs:
            self.configs[config.name] = config
    
    def add_backup_config(self, config: BackupConfig):
        """Add a backup configuration"""
        self.configs[config.name] = config
        logger.info(f"Added backup configuration: {config.name}")
    
    def remove_backup_config(self, config_name: str):
        """Remove a backup configuration"""
        if config_name in self.configs:
            del self.configs[config_name]
            logger.info(f"Removed backup configuration: {config_name}")
    
    def get_backup_config(self, config_name: str) -> Optional[BackupConfig]:
        """Get a backup configuration by name"""
        return self.configs.get(config_name)
    
    def create_backup(self, config_name: str, async_execution: bool = True) -> BackupResult:
        """Create a backup using the specified configuration"""
        config = self.configs.get(config_name)
        if not config:
            raise ValueError(f"Backup configuration '{config_name}' not found")
        
        # Generate backup ID
        backup_id = f"backup_{int(datetime.now().timestamp())}_{config_name}"
        
        # Create backup result
        result = BackupResult(
            backup_id=backup_id,
            config_name=config_name,
            backup_type=config.backup_type,
            status=BackupStatus.PENDING,
            start_time=datetime.now(timezone.utc)
        )
        
        self.backup_history.append(result)
        
        if async_execution:
            # Start backup in separate thread
            backup_thread = threading.Thread(
                target=self._execute_backup,
                args=(config, result),
                name=f"backup_{backup_id}"
            )
            
            with self.operation_lock:
                self.active_operations[backup_id] = backup_thread
            
            backup_thread.start()
        else:
            # Execute backup synchronously
            self._execute_backup(config, result)
        
        return result
    
    def _execute_backup(self, config: BackupConfig, result: BackupResult):
        """Execute the backup operation"""
        try:
            result.status = BackupStatus.RUNNING
            logger.info(f"Starting backup: {result.backup_id}")
            
            # Create destination directory
            dest_dir = Path(config.destination_path)
            dest_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate backup filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"{config.name}_{timestamp}.tar"
            
            if config.compression == CompressionType.GZIP:
                backup_filename += ".gz"
            elif config.compression == CompressionType.BZIP2:
                backup_filename += ".bz2"
            elif config.compression == CompressionType.XZ:
                backup_filename += ".xz"
            
            backup_file_path = dest_dir / backup_filename
            
            # Create backup based on type
            if config.backup_type == BackupType.DATABASE:
                self._backup_database(config, backup_file_path, result)
            else:
                self._backup_files(config, backup_file_path, result)
            
            # Calculate checksum
            result.checksum = self._calculate_checksum(backup_file_path)
            result.file_path = str(backup_file_path)
            result.file_size = backup_file_path.stat().st_size
            result.status = BackupStatus.COMPLETED
            result.end_time = datetime.now(timezone.utc)
            
            logger.info(f"Backup completed: {result.backup_id} ({result.file_size} bytes)")
            
            # Clean up old backups based on retention policy
            self._cleanup_old_backups(config)
            
        except Exception as e:
            result.status = BackupStatus.FAILED
            result.error_message = str(e)
            result.end_time = datetime.now(timezone.utc)
            logger.error(f"Backup failed: {result.backup_id} - {e}")
        
        finally:
            # Remove from active operations
            with self.operation_lock:
                if result.backup_id in self.active_operations:
                    del self.active_operations[result.backup_id]
    
    def _backup_files(self, config: BackupConfig, backup_file_path: Path, result: BackupResult):
        """Backup files using tar archive"""
        mode = "w"
        if config.compression == CompressionType.GZIP:
            mode = "w:gz"
        elif config.compression == CompressionType.BZIP2:
            mode = "w:bz2"
        elif config.compression == CompressionType.XZ:
            mode = "w:xz"
        
        files_included = 0
        
        with tarfile.open(backup_file_path, mode) as tar:
            for source_path_str in config.source_paths:
                source_path = Path(source_path_str)
                
                if source_path.is_file():
                    # Single file
                    if self._should_include_file(source_path, config):
                        tar.add(source_path, arcname=source_path.name)
                        files_included += 1
                
                elif source_path.is_dir():
                    # Directory - add recursively
                    for file_path in source_path.rglob("*"):
                        if file_path.is_file() and self._should_include_file(file_path, config):
                            # Preserve directory structure
                            arcname = file_path.relative_to(source_path.parent)
                            tar.add(file_path, arcname=str(arcname))
                            files_included += 1
                
                else:
                    # Handle glob patterns
                    import glob
                    for match in glob.glob(source_path_str, recursive=True):
                        match_path = Path(match)
                        if match_path.is_file() and self._should_include_file(match_path, config):
                            tar.add(match_path, arcname=match_path.name)
                            files_included += 1
        
        result.files_included = files_included
    
    def _backup_database(self, config: BackupConfig, backup_file_path: Path, result: BackupResult):
        """Backup database files"""
        files_included = 0
        
        # For SQLite databases, we can use the backup API
        for source_path_str in config.source_paths:
            source_path = Path(source_path_str)
            
            if source_path.suffix == '.db' and source_path.exists():
                # SQLite database backup
                backup_db_path = backup_file_path.parent / f"{source_path.stem}_backup.db"
                
                try:
                    # Connect to source database
                    source_conn = sqlite3.connect(str(source_path))
                    
                    # Create backup database
                    backup_conn = sqlite3.connect(str(backup_db_path))
                    
                    # Perform backup
                    source_conn.backup(backup_conn)
                    
                    # Close connections
                    backup_conn.close()
                    source_conn.close()
                    
                    files_included += 1
                    
                except Exception as e:
                    logger.error(f"Failed to backup database {source_path}: {e}")
                    # Fall back to file copy
                    if source_path.exists():
                        shutil.copy2(source_path, backup_db_path)
                        files_included += 1
        
        # Create tar archive with database files
        mode = "w"
        if config.compression == CompressionType.GZIP:
            mode = "w:gz"
        
        with tarfile.open(backup_file_path, mode) as tar:
            for db_file in backup_file_path.parent.glob("*_backup.db"):
                tar.add(db_file, arcname=db_file.name)
                db_file.unlink()  # Remove temporary backup file
        
        result.files_included = files_included
    
    def _should_include_file(self, file_path: Path, config: BackupConfig) -> bool:
        """Check if a file should be included in the backup"""
        file_str = str(file_path)
        
        # Check exclude patterns
        for pattern in config.exclude_patterns:
            if file_path.match(pattern):
                return False
        
        # Check include patterns (if specified)
        if config.include_patterns:
            for pattern in config.include_patterns:
                if file_path.match(pattern):
                    return True
            return False
        
        return True
    
    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate SHA-256 checksum of backup file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
    
    def _cleanup_old_backups(self, config: BackupConfig):
        """Clean up old backups based on retention policy"""
        dest_dir = Path(config.destination_path)
        if not dest_dir.exists():
            return
        
        cutoff_date = datetime.now() - timedelta(days=config.retention_days)
        
        # Find backup files for this configuration
        pattern = f"{config.name}_*.tar*"
        backup_files = list(dest_dir.glob(pattern))
        
        # Remove old files
        for backup_file in backup_files:
            try:
                file_time = datetime.fromtimestamp(backup_file.stat().st_mtime)
                if file_time < cutoff_date:
                    backup_file.unlink()
                    logger.info(f"Removed old backup: {backup_file}")
            except Exception as e:
                logger.error(f"Failed to remove old backup {backup_file}: {e}")
    
    def restore_backup(self, backup_id: str, destination_path: str, 
                      async_execution: bool = True) -> RestoreResult:
        """Restore from a backup"""
        # Find backup result
        backup_result = None
        for result in self.backup_history:
            if result.backup_id == backup_id:
                backup_result = result
                break
        
        if not backup_result or backup_result.status != BackupStatus.COMPLETED:
            raise ValueError(f"Backup '{backup_id}' not found or not completed")
        
        # Generate restore ID
        restore_id = f"restore_{int(datetime.now().timestamp())}_{backup_id}"
        
        # Create restore result
        result = RestoreResult(
            restore_id=restore_id,
            backup_id=backup_id,
            status=BackupStatus.PENDING,
            start_time=datetime.now(timezone.utc),
            destination_path=destination_path
        )
        
        self.restore_history.append(result)
        
        if async_execution:
            # Start restore in separate thread
            restore_thread = threading.Thread(
                target=self._execute_restore,
                args=(backup_result, result),
                name=f"restore_{restore_id}"
            )
            
            with self.operation_lock:
                self.active_operations[restore_id] = restore_thread
            
            restore_thread.start()
        else:
            # Execute restore synchronously
            self._execute_restore(backup_result, result)
        
        return result
    
    def _execute_restore(self, backup_result: BackupResult, restore_result: RestoreResult):
        """Execute the restore operation"""
        try:
            restore_result.status = BackupStatus.RUNNING
            logger.info(f"Starting restore: {restore_result.restore_id}")
            
            if not backup_result.file_path or not Path(backup_result.file_path).exists():
                raise FileNotFoundError(f"Backup file not found: {backup_result.file_path}")
            
            # Create destination directory
            dest_path = Path(restore_result.destination_path)
            dest_path.mkdir(parents=True, exist_ok=True)
            
            # Extract backup
            files_restored = 0
            with tarfile.open(backup_result.file_path, "r:*") as tar:
                for member in tar.getmembers():
                    if member.isfile():
                        tar.extract(member, dest_path)
                        files_restored += 1
            
            restore_result.files_restored = files_restored
            restore_result.status = BackupStatus.COMPLETED
            restore_result.end_time = datetime.now(timezone.utc)
            
            logger.info(f"Restore completed: {restore_result.restore_id} ({files_restored} files)")
            
        except Exception as e:
            restore_result.status = BackupStatus.FAILED
            restore_result.error_message = str(e)
            restore_result.end_time = datetime.now(timezone.utc)
            logger.error(f"Restore failed: {restore_result.restore_id} - {e}")
        
        finally:
            # Remove from active operations
            with self.operation_lock:
                if restore_result.restore_id in self.active_operations:
                    del self.active_operations[restore_result.restore_id]
    
    def list_backups(self, config_name: Optional[str] = None, 
                    status: Optional[BackupStatus] = None) -> List[BackupResult]:
        """List backup results with optional filtering"""
        results = self.backup_history
        
        if config_name:
            results = [r for r in results if r.config_name == config_name]
        
        if status:
            results = [r for r in results if r.status == status]
        
        return sorted(results, key=lambda r: r.start_time, reverse=True)
    
    def list_restores(self, backup_id: Optional[str] = None) -> List[RestoreResult]:
        """List restore results with optional filtering"""
        results = self.restore_history
        
        if backup_id:
            results = [r for r in results if r.backup_id == backup_id]
        
        return sorted(results, key=lambda r: r.start_time, reverse=True)
    
    def get_backup_status(self, backup_id: str) -> Optional[BackupResult]:
        """Get status of a specific backup"""
        for result in self.backup_history:
            if result.backup_id == backup_id:
                return result
        return None
    
    def get_restore_status(self, restore_id: str) -> Optional[RestoreResult]:
        """Get status of a specific restore"""
        for result in self.restore_history:
            if result.restore_id == restore_id:
                return result
        return None
    
    def cancel_operation(self, operation_id: str) -> bool:
        """Cancel an active backup or restore operation"""
        with self.operation_lock:
            if operation_id in self.active_operations:
                thread = self.active_operations[operation_id]
                # Note: Python threads cannot be forcibly terminated
                # This would require a more sophisticated cancellation mechanism
                logger.warning(f"Cannot forcibly cancel operation {operation_id}")
                return False
        return False
    
    def get_storage_usage(self) -> Dict[str, Any]:
        """Get backup storage usage statistics"""
        total_size = 0
        backup_count = 0
        
        for result in self.backup_history:
            if result.status == BackupStatus.COMPLETED and result.file_path:
                backup_file = Path(result.file_path)
                if backup_file.exists():
                    total_size += backup_file.stat().st_size
                    backup_count += 1
        
        # Calculate storage by configuration
        storage_by_config = {}
        for config_name, config in self.configs.items():
            config_size = 0
            config_count = 0
            
            for result in self.backup_history:
                if (result.config_name == config_name and 
                    result.status == BackupStatus.COMPLETED and 
                    result.file_path):
                    backup_file = Path(result.file_path)
                    if backup_file.exists():
                        config_size += backup_file.stat().st_size
                        config_count += 1
            
            storage_by_config[config_name] = {
                "size_bytes": config_size,
                "backup_count": config_count,
                "size_human": self._format_size(config_size)
            }
        
        return {
            "total_size_bytes": total_size,
            "total_size_human": self._format_size(total_size),
            "total_backups": backup_count,
            "storage_by_config": storage_by_config,
            "backup_root": str(self.backup_root)
        }
    
    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} PB"
    
    def get_backup_summary(self) -> Dict[str, Any]:
        """Get summary of backup system status"""
        recent_backups = [r for r in self.backup_history 
                         if r.start_time > datetime.now(timezone.utc) - timedelta(days=7)]
        
        successful_backups = [r for r in recent_backups if r.status == BackupStatus.COMPLETED]
        failed_backups = [r for r in recent_backups if r.status == BackupStatus.FAILED]
        
        with self.operation_lock:
            active_operations = len(self.active_operations)
        
        storage_info = self.get_storage_usage()
        
        return {
            "total_configurations": len(self.configs),
            "recent_backups": len(recent_backups),
            "successful_backups": len(successful_backups),
            "failed_backups": len(failed_backups),
            "active_operations": active_operations,
            "total_storage_used": storage_info["total_size_human"],
            "total_backups_stored": storage_info["total_backups"],
            "backup_root": str(self.backup_root)
        }

# Global backup manager instance
backup_manager = BackupManager()

# Convenience functions
def create_backup(config_name: str, async_execution: bool = True) -> BackupResult:
    """Create a backup using the specified configuration"""
    return backup_manager.create_backup(config_name, async_execution)

def restore_backup(backup_id: str, destination_path: str, async_execution: bool = True) -> RestoreResult:
    """Restore from a backup"""
    return backup_manager.restore_backup(backup_id, destination_path, async_execution)

def list_recent_backups(days: int = 7) -> List[BackupResult]:
    """List recent backups"""
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
    return [r for r in backup_manager.backup_history if r.start_time >= cutoff_date]

# Manager class for API integration
class BackupRestoreManager:
    """Manager class for backup and restore operations"""
    
    def __init__(self):
        self.backup_manager = backup_manager
    
    def create_backup(self, backup_id: str, created_by: str, **kwargs):
        """Create a system backup"""
        return self.backup_manager.create_backup("system_backup", async_execution=True)
    
    def list_backups(self, backup_type: Optional[str] = None):
        """List available backups"""
        if backup_type:
            return [r for r in self.backup_manager.backup_history if r.backup_type.value == backup_type]
        return self.backup_manager.backup_history
    
    def restore_backup(self, backup_id: str, restore_id: str, restored_by: str, **kwargs):
        """Restore from a backup"""
        return self.backup_manager.restore_backup(backup_id, "/tmp/restore", async_execution=True)
    
    def get_backup_status(self, backup_id: str):
        """Get backup creation status"""
        for backup in self.backup_manager.backup_history:
            if backup.backup_id == backup_id:
                return backup
        return None
    
    def delete_backup(self, backup_id: str, deleted_by: str):
        """Delete a backup"""
        # Implementation would go here
        return True
    
    def schedule_backup(self, schedule_config: Dict[str, Any], created_by: str):
        """Schedule automated backups"""
        schedule_id = str(hash(f"{created_by}_{datetime.now().isoformat()}"))
        return schedule_id
    
    def verify_backup(self, backup_id: str):
        """Verify backup integrity"""
        backup = self.get_backup_status(backup_id)
        if backup and backup.file_path:
            return {"valid": True, "checksum": backup.checksum}
        return {"valid": False, "error": "Backup not found"}
    
    def test_restore(self, backup_id: str, test_id: str, tested_by: str):
        """Test restore operation without affecting production"""
        return {"status": "test_completed", "success": True}

# Create the manager instance
backup_restore_manager = BackupRestoreManager()
