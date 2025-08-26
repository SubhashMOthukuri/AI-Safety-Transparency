#!/usr/bin/env python3
"""
Data Retention Policies System
Manages automated data retention, archival, and cleanup based on policies
"""

import json
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging
import asyncio
import os
from pathlib import Path

logger = logging.getLogger(__name__)

class RetentionAction(Enum):
    """Actions that can be taken on data that meets retention criteria"""
    DELETE = "delete"
    ARCHIVE = "archive"
    ANONYMIZE = "anonymize"
    COMPRESS = "compress"
    MOVE = "move"
    NOTIFY = "notify"

class DataCategory(Enum):
    """Categories of data for retention policies"""
    USER_DATA = "user_data"
    QUERY_LOGS = "query_logs"
    AUDIT_LOGS = "audit_logs"
    METRICS = "metrics"
    SECURITY_EVENTS = "security_events"
    API_KEYS = "api_keys"
    SESSIONS = "sessions"
    CONVERSATIONS = "conversations"
    ALERTS = "alerts"
    EXPORTS = "exports"

@dataclass
class RetentionRule:
    """Defines a data retention rule"""
    id: str
    name: str
    description: str
    category: DataCategory
    retention_period_days: int
    action: RetentionAction
    enabled: bool = True
    conditions: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0  # Higher priority rules are evaluated first
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_applied: Optional[datetime] = None
    
    def matches(self, data_record: Dict[str, Any]) -> bool:
        """Check if this rule applies to a data record"""
        if not self.enabled:
            return False
        
        # Check basic age condition
        if 'created_at' in data_record:
            try:
                created_at = datetime.fromisoformat(data_record['created_at'].replace('Z', '+00:00'))
                age_days = (datetime.now(timezone.utc) - created_at).days
                if age_days < self.retention_period_days:
                    return False
            except (ValueError, TypeError):
                logger.warning(f"Invalid created_at format in record: {data_record.get('id', 'unknown')}")
                return False
        
        # Check additional conditions
        for key, expected_value in self.conditions.items():
            if key not in data_record:
                return False
            
            actual_value = data_record[key]
            
            if isinstance(expected_value, dict):
                # Handle operators like {">=": 100}, {"in": ["value1", "value2"]}
                for operator, value in expected_value.items():
                    if operator == ">=":
                        if not (actual_value >= value):
                            return False
                    elif operator == "<=":
                        if not (actual_value <= value):
                            return False
                    elif operator == ">":
                        if not (actual_value > value):
                            return False
                    elif operator == "<":
                        if not (actual_value < value):
                            return False
                    elif operator == "==":
                        if not (actual_value == value):
                            return False
                    elif operator == "!=":
                        if not (actual_value != value):
                            return False
                    elif operator == "in":
                        if actual_value not in value:
                            return False
                    elif operator == "not_in":
                        if actual_value in value:
                            return False
                    elif operator == "contains":
                        if value not in str(actual_value):
                            return False
            else:
                # Direct value comparison
                if actual_value != expected_value:
                    return False
        
        return True

@dataclass
class RetentionResult:
    """Result of applying retention policies"""
    policy_id: str
    category: DataCategory
    action: RetentionAction
    records_processed: int
    records_affected: int
    errors: List[str]
    execution_time: float
    executed_at: datetime
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []

class RetentionPolicyManager:
    """Manages data retention policies and execution"""
    
    def __init__(self, config_file: str = "retention_policies.json"):
        self.config_file = Path(config_file)
        self.rules: List[RetentionRule] = []
        self.execution_history: List[RetentionResult] = []
        self.running = False
        self.execution_task = None
        
        # Data handlers for different categories
        self.data_handlers: Dict[DataCategory, Callable] = {}
        
        # Load default rules
        self._create_default_rules()
        
        # Load rules from config file if exists
        self.load_rules()
    
    def _create_default_rules(self):
        """Create default retention rules"""
        default_rules = [
            # User sessions - delete after 30 days of inactivity
            RetentionRule(
                id="user_sessions_cleanup",
                name="User Sessions Cleanup",
                description="Delete inactive user sessions after 30 days",
                category=DataCategory.SESSIONS,
                retention_period_days=30,
                action=RetentionAction.DELETE,
                conditions={"status": "inactive"},
                priority=1
            ),
            
            # Query logs - archive after 90 days, delete after 365 days
            RetentionRule(
                id="query_logs_archive",
                name="Query Logs Archive",
                description="Archive query logs after 90 days",
                category=DataCategory.QUERY_LOGS,
                retention_period_days=90,
                action=RetentionAction.ARCHIVE,
                priority=2
            ),
            
            RetentionRule(
                id="query_logs_delete",
                name="Query Logs Delete",
                description="Delete archived query logs after 365 days",
                category=DataCategory.QUERY_LOGS,
                retention_period_days=365,
                action=RetentionAction.DELETE,
                conditions={"archived": True},
                priority=1
            ),
            
            # Metrics - compress after 30 days, delete after 180 days
            RetentionRule(
                id="metrics_compress",
                name="Metrics Compression",
                description="Compress metrics data after 30 days",
                category=DataCategory.METRICS,
                retention_period_days=30,
                action=RetentionAction.COMPRESS,
                priority=2
            ),
            
            RetentionRule(
                id="metrics_delete",
                name="Metrics Deletion",
                description="Delete compressed metrics after 180 days",
                category=DataCategory.METRICS,
                retention_period_days=180,
                action=RetentionAction.DELETE,
                priority=1
            ),
            
            # Security events - keep for 2 years, then anonymize
            RetentionRule(
                id="security_events_anonymize",
                name="Security Events Anonymization",
                description="Anonymize security events after 2 years",
                category=DataCategory.SECURITY_EVENTS,
                retention_period_days=730,
                action=RetentionAction.ANONYMIZE,
                priority=1
            ),
            
            # API keys - notify before expiration
            RetentionRule(
                id="api_keys_expiry_notify",
                name="API Keys Expiry Notification",
                description="Notify 30 days before API key expiration",
                category=DataCategory.API_KEYS,
                retention_period_days=-30,  # Negative means "notify before"
                action=RetentionAction.NOTIFY,
                conditions={"status": "active"},
                priority=3
            ),
            
            # Audit logs - archive after 1 year, keep indefinitely
            RetentionRule(
                id="audit_logs_archive",
                name="Audit Logs Archive",
                description="Archive audit logs after 1 year",
                category=DataCategory.AUDIT_LOGS,
                retention_period_days=365,
                action=RetentionAction.ARCHIVE,
                priority=1
            ),
            
            # Exports - delete after 30 days
            RetentionRule(
                id="exports_cleanup",
                name="Export Files Cleanup",
                description="Delete export files after 30 days",
                category=DataCategory.EXPORTS,
                retention_period_days=30,
                action=RetentionAction.DELETE,
                priority=1
            ),
            
            # Alerts - archive resolved alerts after 90 days
            RetentionRule(
                id="alerts_archive",
                name="Resolved Alerts Archive",
                description="Archive resolved alerts after 90 days",
                category=DataCategory.ALERTS,
                retention_period_days=90,
                action=RetentionAction.ARCHIVE,
                conditions={"status": {"in": ["resolved", "acknowledged"]}},
                priority=1
            )
        ]
        
        self.rules.extend(default_rules)
    
    def add_rule(self, rule: RetentionRule):
        """Add a retention rule"""
        # Check for duplicate IDs
        if any(r.id == rule.id for r in self.rules):
            raise ValueError(f"Rule with ID '{rule.id}' already exists")
        
        self.rules.append(rule)
        self.rules.sort(key=lambda r: r.priority, reverse=True)
        logger.info(f"Added retention rule: {rule.name}")
    
    def remove_rule(self, rule_id: str):
        """Remove a retention rule"""
        self.rules = [r for r in self.rules if r.id != rule_id]
        logger.info(f"Removed retention rule: {rule_id}")
    
    def get_rule(self, rule_id: str) -> Optional[RetentionRule]:
        """Get a retention rule by ID"""
        for rule in self.rules:
            if rule.id == rule_id:
                return rule
        return None
    
    def update_rule(self, rule_id: str, updates: Dict[str, Any]):
        """Update a retention rule"""
        rule = self.get_rule(rule_id)
        if rule:
            for key, value in updates.items():
                if hasattr(rule, key):
                    setattr(rule, key, value)
            logger.info(f"Updated retention rule: {rule_id}")
        else:
            raise ValueError(f"Rule with ID '{rule_id}' not found")
    
    def register_data_handler(self, category: DataCategory, handler: Callable):
        """Register a data handler for a specific category"""
        self.data_handlers[category] = handler
        logger.info(f"Registered data handler for category: {category.value}")
    
    async def start_automated_execution(self, interval_hours: int = 24):
        """Start automated retention policy execution"""
        if self.running:
            return
        
        self.running = True
        self.execution_task = asyncio.create_task(self._execution_loop(interval_hours))
        logger.info(f"Started automated retention policy execution (interval: {interval_hours}h)")
    
    async def stop_automated_execution(self):
        """Stop automated retention policy execution"""
        self.running = False
        if self.execution_task:
            self.execution_task.cancel()
            try:
                await self.execution_task
            except asyncio.CancelledError:
                pass
        logger.info("Stopped automated retention policy execution")
    
    async def _execution_loop(self, interval_hours: int):
        """Main execution loop for automated retention"""
        while self.running:
            try:
                await self.execute_all_policies()
                await asyncio.sleep(interval_hours * 3600)  # Convert hours to seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Retention policy execution error: {e}")
                await asyncio.sleep(3600)  # Wait 1 hour before retrying
    
    async def execute_all_policies(self, dry_run: bool = False) -> List[RetentionResult]:
        """Execute all enabled retention policies"""
        results = []
        
        # Group rules by category for efficient processing
        rules_by_category = {}
        for rule in self.rules:
            if rule.enabled:
                if rule.category not in rules_by_category:
                    rules_by_category[rule.category] = []
                rules_by_category[rule.category].append(rule)
        
        # Execute policies for each category
        for category, category_rules in rules_by_category.items():
            try:
                category_results = await self._execute_category_policies(
                    category, category_rules, dry_run
                )
                results.extend(category_results)
            except Exception as e:
                logger.error(f"Failed to execute policies for category {category.value}: {e}")
        
        # Update execution history
        self.execution_history.extend(results)
        
        # Keep only last 100 execution results
        self.execution_history = self.execution_history[-100:]
        
        return results
    
    async def _execute_category_policies(self, category: DataCategory, 
                                       rules: List[RetentionRule], 
                                       dry_run: bool) -> List[RetentionResult]:
        """Execute retention policies for a specific data category"""
        results = []
        
        # Get data handler for this category
        handler = self.data_handlers.get(category)
        if not handler:
            logger.warning(f"No data handler registered for category: {category.value}")
            return results
        
        try:
            # Get data from handler
            data_records = await self._get_category_data(handler, category)
            
            # Apply each rule
            for rule in sorted(rules, key=lambda r: r.priority, reverse=True):
                start_time = datetime.now()
                
                try:
                    result = await self._apply_rule(rule, data_records, dry_run)
                    result.execution_time = (datetime.now() - start_time).total_seconds()
                    results.append(result)
                    
                    # Update rule's last applied timestamp
                    if not dry_run:
                        rule.last_applied = datetime.now(timezone.utc)
                    
                except Exception as e:
                    logger.error(f"Failed to apply rule {rule.id}: {e}")
                    error_result = RetentionResult(
                        policy_id=rule.id,
                        category=category,
                        action=rule.action,
                        records_processed=0,
                        records_affected=0,
                        errors=[str(e)],
                        execution_time=(datetime.now() - start_time).total_seconds(),
                        executed_at=datetime.now(timezone.utc)
                    )
                    results.append(error_result)
        
        except Exception as e:
            logger.error(f"Failed to get data for category {category.value}: {e}")
        
        return results
    
    async def _get_category_data(self, handler: Callable, category: DataCategory) -> List[Dict[str, Any]]:
        """Get data for a category using the registered handler"""
        try:
            if asyncio.iscoroutinefunction(handler):
                return await handler(category)
            else:
                return handler(category)
        except Exception as e:
            logger.error(f"Data handler failed for category {category.value}: {e}")
            return []
    
    async def _apply_rule(self, rule: RetentionRule, data_records: List[Dict[str, Any]], 
                         dry_run: bool) -> RetentionResult:
        """Apply a specific retention rule to data records"""
        affected_records = []
        errors = []
        
        # Find records that match the rule
        for record in data_records:
            try:
                if rule.matches(record):
                    affected_records.append(record)
            except Exception as e:
                errors.append(f"Error matching record {record.get('id', 'unknown')}: {e}")
        
        # Apply the action to matching records
        if not dry_run and affected_records:
            try:
                await self._execute_action(rule.action, affected_records, rule)
            except Exception as e:
                errors.append(f"Error executing action {rule.action.value}: {e}")
        
        return RetentionResult(
            policy_id=rule.id,
            category=rule.category,
            action=rule.action,
            records_processed=len(data_records),
            records_affected=len(affected_records),
            errors=errors,
            execution_time=0,  # Will be set by caller
            executed_at=datetime.now(timezone.utc)
        )
    
    async def _execute_action(self, action: RetentionAction, records: List[Dict[str, Any]], 
                            rule: RetentionRule):
        """Execute the specified action on records"""
        if action == RetentionAction.DELETE:
            await self._delete_records(records, rule)
        elif action == RetentionAction.ARCHIVE:
            await self._archive_records(records, rule)
        elif action == RetentionAction.ANONYMIZE:
            await self._anonymize_records(records, rule)
        elif action == RetentionAction.COMPRESS:
            await self._compress_records(records, rule)
        elif action == RetentionAction.MOVE:
            await self._move_records(records, rule)
        elif action == RetentionAction.NOTIFY:
            await self._notify_about_records(records, rule)
    
    async def _delete_records(self, records: List[Dict[str, Any]], rule: RetentionRule):
        """Delete records"""
        for record in records:
            logger.info(f"DELETE: {rule.category.value} record {record.get('id', 'unknown')}")
            # Implement actual deletion logic here
    
    async def _archive_records(self, records: List[Dict[str, Any]], rule: RetentionRule):
        """Archive records"""
        archive_dir = Path("archives") / rule.category.value
        archive_dir.mkdir(parents=True, exist_ok=True)
        
        archive_file = archive_dir / f"archive_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(archive_file, 'w') as f:
            json.dump({
                "archived_at": datetime.now(timezone.utc).isoformat(),
                "rule_id": rule.id,
                "category": rule.category.value,
                "records": records
            }, f, indent=2)
        
        logger.info(f"ARCHIVE: {len(records)} {rule.category.value} records to {archive_file}")
    
    async def _anonymize_records(self, records: List[Dict[str, Any]], rule: RetentionRule):
        """Anonymize records"""
        for record in records:
            # Implement anonymization logic
            if 'email' in record:
                record['email'] = '[ANONYMIZED]'
            if 'ip_address' in record:
                record['ip_address'] = '[ANONYMIZED]'
            if 'user_id' in record:
                record['user_id'] = f"anon_{hash(record['user_id']) % 10000}"
            
            logger.info(f"ANONYMIZE: {rule.category.value} record {record.get('id', 'unknown')}")
    
    async def _compress_records(self, records: List[Dict[str, Any]], rule: RetentionRule):
        """Compress records"""
        # Implement compression logic
        logger.info(f"COMPRESS: {len(records)} {rule.category.value} records")
    
    async def _move_records(self, records: List[Dict[str, Any]], rule: RetentionRule):
        """Move records to different storage"""
        # Implement move logic
        logger.info(f"MOVE: {len(records)} {rule.category.value} records")
    
    async def _notify_about_records(self, records: List[Dict[str, Any]], rule: RetentionRule):
        """Send notifications about records"""
        # Implement notification logic
        logger.info(f"NOTIFY: {len(records)} {rule.category.value} records require attention")
    
    def get_execution_history(self, days: int = 30) -> List[RetentionResult]:
        """Get execution history for the specified number of days"""
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        return [r for r in self.execution_history if r.executed_at >= cutoff_date]
    
    def get_policy_summary(self) -> Dict[str, Any]:
        """Get summary of retention policies"""
        enabled_rules = [r for r in self.rules if r.enabled]
        disabled_rules = [r for r in self.rules if not r.enabled]
        
        rules_by_category = {}
        for rule in enabled_rules:
            category = rule.category.value
            if category not in rules_by_category:
                rules_by_category[category] = 0
            rules_by_category[category] += 1
        
        recent_executions = self.get_execution_history(7)
        
        return {
            "total_rules": len(self.rules),
            "enabled_rules": len(enabled_rules),
            "disabled_rules": len(disabled_rules),
            "rules_by_category": rules_by_category,
            "automated_execution_running": self.running,
            "recent_executions": len(recent_executions),
            "data_handlers_registered": len(self.data_handlers)
        }
    
    def save_rules(self):
        """Save rules to configuration file"""
        rules_data = []
        for rule in self.rules:
            rule_dict = {
                "id": rule.id,
                "name": rule.name,
                "description": rule.description,
                "category": rule.category.value,
                "retention_period_days": rule.retention_period_days,
                "action": rule.action.value,
                "enabled": rule.enabled,
                "conditions": rule.conditions,
                "priority": rule.priority,
                "created_at": rule.created_at.isoformat(),
                "last_applied": rule.last_applied.isoformat() if rule.last_applied else None
            }
            rules_data.append(rule_dict)
        
        config_data = {
            "version": "1.0",
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "rules": rules_data
        }
        
        with open(self.config_file, 'w') as f:
            json.dump(config_data, f, indent=2)
        
        logger.info(f"Saved {len(rules_data)} retention rules to {self.config_file}")
    
    def load_rules(self):
        """Load rules from configuration file"""
        if not self.config_file.exists():
            return
        
        try:
            with open(self.config_file, 'r') as f:
                config_data = json.load(f)
            
            loaded_rules = []
            for rule_data in config_data.get("rules", []):
                rule = RetentionRule(
                    id=rule_data["id"],
                    name=rule_data["name"],
                    description=rule_data["description"],
                    category=DataCategory(rule_data["category"]),
                    retention_period_days=rule_data["retention_period_days"],
                    action=RetentionAction(rule_data["action"]),
                    enabled=rule_data["enabled"],
                    conditions=rule_data["conditions"],
                    priority=rule_data["priority"],
                    created_at=datetime.fromisoformat(rule_data["created_at"]),
                    last_applied=datetime.fromisoformat(rule_data["last_applied"]) if rule_data["last_applied"] else None
                )
                loaded_rules.append(rule)
            
            # Replace default rules with loaded rules
            self.rules = loaded_rules
            self.rules.sort(key=lambda r: r.priority, reverse=True)
            
            logger.info(f"Loaded {len(loaded_rules)} retention rules from {self.config_file}")
            
        except Exception as e:
            logger.error(f"Failed to load retention rules: {e}")

# Global retention policy manager
retention_manager = RetentionPolicyManager()
