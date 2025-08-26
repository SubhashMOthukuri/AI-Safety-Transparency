#!/usr/bin/env python3
"""
User Preferences Management System
Manages user preferences, settings, and personalization options
"""

import json
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class PreferenceType(Enum):
    """Types of user preferences"""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    OBJECT = "object"
    ARRAY = "array"
    COLOR = "color"
    TIMEZONE = "timezone"
    LANGUAGE = "language"

class PreferenceCategory(Enum):
    """Categories for organizing preferences"""
    GENERAL = "general"
    APPEARANCE = "appearance"
    DASHBOARD = "dashboard"
    NOTIFICATIONS = "notifications"
    PRIVACY = "privacy"
    SECURITY = "security"
    ACCESSIBILITY = "accessibility"
    INTEGRATION = "integration"
    ADVANCED = "advanced"

@dataclass
class PreferenceDefinition:
    """Definition of a user preference"""
    key: str
    name: str
    description: str
    preference_type: PreferenceType
    category: PreferenceCategory
    default_value: Any
    allowed_values: Optional[List[Any]] = None
    min_value: Optional[Union[int, float]] = None
    max_value: Optional[Union[int, float]] = None
    validation_pattern: Optional[str] = None
    requires_restart: bool = False
    user_editable: bool = True
    admin_only: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class UserPreference:
    """User's preference value"""
    user_id: str
    key: str
    value: Any
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_by: Optional[str] = None

class PreferencesManager:
    """Manages user preferences and settings"""
    
    def __init__(self):
        self.preference_definitions: Dict[str, PreferenceDefinition] = {}
        self.user_preferences: Dict[str, Dict[str, UserPreference]] = {}  # user_id -> preferences
        
        # Create default preference definitions
        self._create_default_preferences()
    
    def _create_default_preferences(self):
        """Create default preference definitions"""
        default_preferences = [
            # General Preferences
            PreferenceDefinition(
                key="language",
                name="Language",
                description="Preferred language for the interface",
                preference_type=PreferenceType.LANGUAGE,
                category=PreferenceCategory.GENERAL,
                default_value="en",
                allowed_values=["en", "es", "fr", "de", "zh", "ja", "ko"],
                metadata={"requires_reload": True}
            ),
            
            PreferenceDefinition(
                key="timezone",
                name="Timezone",
                description="Preferred timezone for date/time display",
                preference_type=PreferenceType.TIMEZONE,
                category=PreferenceCategory.GENERAL,
                default_value="UTC",
                metadata={"format_hint": "IANA timezone identifier"}
            ),
            
            PreferenceDefinition(
                key="date_format",
                name="Date Format",
                description="Preferred date format",
                preference_type=PreferenceType.STRING,
                category=PreferenceCategory.GENERAL,
                default_value="YYYY-MM-DD",
                allowed_values=["YYYY-MM-DD", "MM/DD/YYYY", "DD/MM/YYYY", "DD.MM.YYYY"]
            ),
            
            PreferenceDefinition(
                key="time_format",
                name="Time Format",
                description="Preferred time format",
                preference_type=PreferenceType.STRING,
                category=PreferenceCategory.GENERAL,
                default_value="24h",
                allowed_values=["12h", "24h"]
            ),
            
            # Appearance Preferences
            PreferenceDefinition(
                key="theme",
                name="Theme",
                description="Visual theme for the interface",
                preference_type=PreferenceType.STRING,
                category=PreferenceCategory.APPEARANCE,
                default_value="light",
                allowed_values=["light", "dark", "auto"]
            ),
            
            PreferenceDefinition(
                key="color_scheme",
                name="Color Scheme",
                description="Color scheme for the interface",
                preference_type=PreferenceType.STRING,
                category=PreferenceCategory.APPEARANCE,
                default_value="default",
                allowed_values=["default", "blue", "green", "purple", "orange", "red"]
            ),
            
            PreferenceDefinition(
                key="font_size",
                name="Font Size",
                description="Base font size for the interface",
                preference_type=PreferenceType.INTEGER,
                category=PreferenceCategory.APPEARANCE,
                default_value=14,
                min_value=10,
                max_value=24
            ),
            
            PreferenceDefinition(
                key="density",
                name="Interface Density",
                description="Spacing density of interface elements",
                preference_type=PreferenceType.STRING,
                category=PreferenceCategory.APPEARANCE,
                default_value="normal",
                allowed_values=["compact", "normal", "comfortable"]
            ),
            
            # Dashboard Preferences
            PreferenceDefinition(
                key="default_dashboard",
                name="Default Dashboard",
                description="Dashboard to show on login",
                preference_type=PreferenceType.STRING,
                category=PreferenceCategory.DASHBOARD,
                default_value="user_dashboard"
            ),
            
            PreferenceDefinition(
                key="dashboard_auto_refresh",
                name="Auto Refresh Dashboard",
                description="Automatically refresh dashboard data",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.DASHBOARD,
                default_value=True
            ),
            
            PreferenceDefinition(
                key="dashboard_refresh_interval",
                name="Refresh Interval",
                description="Dashboard auto-refresh interval in seconds",
                preference_type=PreferenceType.INTEGER,
                category=PreferenceCategory.DASHBOARD,
                default_value=30,
                min_value=5,
                max_value=300
            ),
            
            PreferenceDefinition(
                key="widgets_per_row",
                name="Widgets Per Row",
                description="Number of widgets per row in dashboard",
                preference_type=PreferenceType.INTEGER,
                category=PreferenceCategory.DASHBOARD,
                default_value=3,
                min_value=1,
                max_value=6
            ),
            
            # Notification Preferences
            PreferenceDefinition(
                key="email_notifications",
                name="Email Notifications",
                description="Receive notifications via email",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.NOTIFICATIONS,
                default_value=True
            ),
            
            PreferenceDefinition(
                key="browser_notifications",
                name="Browser Notifications",
                description="Show browser push notifications",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.NOTIFICATIONS,
                default_value=False
            ),
            
            PreferenceDefinition(
                key="notification_sound",
                name="Notification Sound",
                description="Play sound for notifications",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.NOTIFICATIONS,
                default_value=True
            ),
            
            PreferenceDefinition(
                key="alert_notifications",
                name="Alert Notifications",
                description="Receive notifications for system alerts",
                preference_type=PreferenceType.OBJECT,
                category=PreferenceCategory.NOTIFICATIONS,
                default_value={
                    "critical": True,
                    "high": True,
                    "medium": False,
                    "low": False
                }
            ),
            
            # Privacy Preferences
            PreferenceDefinition(
                key="analytics_tracking",
                name="Analytics Tracking",
                description="Allow anonymous usage analytics",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.PRIVACY,
                default_value=True
            ),
            
            PreferenceDefinition(
                key="query_history_retention",
                name="Query History Retention",
                description="How long to keep query history (days)",
                preference_type=PreferenceType.INTEGER,
                category=PreferenceCategory.PRIVACY,
                default_value=90,
                min_value=1,
                max_value=365
            ),
            
            PreferenceDefinition(
                key="data_sharing",
                name="Data Sharing",
                description="Share anonymized data for improvements",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.PRIVACY,
                default_value=False
            ),
            
            # Security Preferences
            PreferenceDefinition(
                key="session_timeout",
                name="Session Timeout",
                description="Automatic logout time in minutes",
                preference_type=PreferenceType.INTEGER,
                category=PreferenceCategory.SECURITY,
                default_value=60,
                min_value=5,
                max_value=480
            ),
            
            PreferenceDefinition(
                key="require_2fa_reminder",
                name="2FA Reminder",
                description="Show reminders to enable 2FA",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.SECURITY,
                default_value=True
            ),
            
            PreferenceDefinition(
                key="login_notifications",
                name="Login Notifications",
                description="Notify on new login from unknown device",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.SECURITY,
                default_value=True
            ),
            
            # Accessibility Preferences
            PreferenceDefinition(
                key="high_contrast",
                name="High Contrast",
                description="Use high contrast colors",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.ACCESSIBILITY,
                default_value=False
            ),
            
            PreferenceDefinition(
                key="reduced_motion",
                name="Reduced Motion",
                description="Reduce animations and transitions",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.ACCESSIBILITY,
                default_value=False
            ),
            
            PreferenceDefinition(
                key="keyboard_navigation",
                name="Enhanced Keyboard Navigation",
                description="Enable enhanced keyboard shortcuts",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.ACCESSIBILITY,
                default_value=False
            ),
            
            PreferenceDefinition(
                key="screen_reader_support",
                name="Screen Reader Support",
                description="Optimize for screen readers",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.ACCESSIBILITY,
                default_value=False
            ),
            
            # Integration Preferences
            PreferenceDefinition(
                key="api_rate_limit",
                name="API Rate Limit Preference",
                description="Preferred API rate limit tier",
                preference_type=PreferenceType.STRING,
                category=PreferenceCategory.INTEGRATION,
                default_value="standard",
                allowed_values=["basic", "standard", "premium"]
            ),
            
            PreferenceDefinition(
                key="export_format",
                name="Default Export Format",
                description="Preferred format for data exports",
                preference_type=PreferenceType.STRING,
                category=PreferenceCategory.INTEGRATION,
                default_value="json",
                allowed_values=["json", "csv", "excel", "xml"]
            ),
            
            # Advanced Preferences
            PreferenceDefinition(
                key="debug_mode",
                name="Debug Mode",
                description="Enable debug information display",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.ADVANCED,
                default_value=False,
                admin_only=True
            ),
            
            PreferenceDefinition(
                key="beta_features",
                name="Beta Features",
                description="Enable experimental beta features",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.ADVANCED,
                default_value=False
            ),
            
            PreferenceDefinition(
                key="performance_monitoring",
                name="Performance Monitoring",
                description="Enable detailed performance monitoring",
                preference_type=PreferenceType.BOOLEAN,
                category=PreferenceCategory.ADVANCED,
                default_value=False,
                metadata={"performance_impact": "low"}
            )
        ]
        
        # Register all default preferences
        for pref in default_preferences:
            self.preference_definitions[pref.key] = pref
    
    def register_preference(self, preference: PreferenceDefinition):
        """Register a new preference definition"""
        self.preference_definitions[preference.key] = preference
        logger.info(f"Registered preference: {preference.key}")
    
    def get_preference_definition(self, key: str) -> Optional[PreferenceDefinition]:
        """Get preference definition by key"""
        return self.preference_definitions.get(key)
    
    def list_preference_definitions(self, category: Optional[PreferenceCategory] = None,
                                  user_editable_only: bool = False,
                                  admin_only: bool = False) -> List[PreferenceDefinition]:
        """List preference definitions with optional filtering"""
        definitions = list(self.preference_definitions.values())
        
        if category:
            definitions = [d for d in definitions if d.category == category]
        
        if user_editable_only:
            definitions = [d for d in definitions if d.user_editable]
        
        if admin_only:
            definitions = [d for d in definitions if d.admin_only]
        
        return sorted(definitions, key=lambda d: (d.category.value, d.name))
    
    def set_user_preference(self, user_id: str, key: str, value: Any, 
                          updated_by: Optional[str] = None) -> bool:
        """Set a user preference value"""
        # Validate preference exists
        definition = self.preference_definitions.get(key)
        if not definition:
            logger.error(f"Unknown preference key: {key}")
            return False
        
        # Validate value
        if not self._validate_preference_value(definition, value):
            logger.error(f"Invalid value for preference {key}: {value}")
            return False
        
        # Initialize user preferences if needed
        if user_id not in self.user_preferences:
            self.user_preferences[user_id] = {}
        
        # Set preference
        preference = UserPreference(
            user_id=user_id,
            key=key,
            value=value,
            updated_by=updated_by
        )
        
        self.user_preferences[user_id][key] = preference
        
        logger.info(f"Set preference {key} for user {user_id}")
        return True
    
    def get_user_preference(self, user_id: str, key: str) -> Any:
        """Get a user preference value"""
        # Check if user has custom value
        if (user_id in self.user_preferences and 
            key in self.user_preferences[user_id]):
            return self.user_preferences[user_id][key].value
        
        # Return default value
        definition = self.preference_definitions.get(key)
        if definition:
            return definition.default_value
        
        return None
    
    def get_all_user_preferences(self, user_id: str, 
                               include_defaults: bool = True) -> Dict[str, Any]:
        """Get all preferences for a user"""
        preferences = {}
        
        if include_defaults:
            # Start with all defaults
            for key, definition in self.preference_definitions.items():
                preferences[key] = definition.default_value
        
        # Override with user-specific values
        if user_id in self.user_preferences:
            for key, preference in self.user_preferences[user_id].items():
                preferences[key] = preference.value
        
        return preferences
    
    def delete_user_preference(self, user_id: str, key: str) -> bool:
        """Delete a user preference (revert to default)"""
        if (user_id in self.user_preferences and 
            key in self.user_preferences[user_id]):
            del self.user_preferences[user_id][key]
            logger.info(f"Deleted preference {key} for user {user_id}")
            return True
        
        return False
    
    def reset_user_preferences(self, user_id: str, 
                             category: Optional[PreferenceCategory] = None) -> int:
        """Reset user preferences to defaults"""
        if user_id not in self.user_preferences:
            return 0
        
        reset_count = 0
        
        if category:
            # Reset specific category
            keys_to_remove = []
            for key in self.user_preferences[user_id].keys():
                definition = self.preference_definitions.get(key)
                if definition and definition.category == category:
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self.user_preferences[user_id][key]
                reset_count += 1
        else:
            # Reset all preferences
            reset_count = len(self.user_preferences[user_id])
            self.user_preferences[user_id] = {}
        
        logger.info(f"Reset {reset_count} preferences for user {user_id}")
        return reset_count
    
    def _validate_preference_value(self, definition: PreferenceDefinition, value: Any) -> bool:
        """Validate a preference value against its definition"""
        try:
            # Type validation
            if definition.preference_type == PreferenceType.STRING:
                if not isinstance(value, str):
                    return False
            elif definition.preference_type == PreferenceType.INTEGER:
                if not isinstance(value, int):
                    return False
            elif definition.preference_type == PreferenceType.FLOAT:
                if not isinstance(value, (int, float)):
                    return False
            elif definition.preference_type == PreferenceType.BOOLEAN:
                if not isinstance(value, bool):
                    return False
            elif definition.preference_type == PreferenceType.OBJECT:
                if not isinstance(value, dict):
                    return False
            elif definition.preference_type == PreferenceType.ARRAY:
                if not isinstance(value, list):
                    return False
            
            # Allowed values validation
            if definition.allowed_values and value not in definition.allowed_values:
                return False
            
            # Range validation for numeric types
            if definition.preference_type in [PreferenceType.INTEGER, PreferenceType.FLOAT]:
                if definition.min_value is not None and value < definition.min_value:
                    return False
                if definition.max_value is not None and value > definition.max_value:
                    return False
            
            # Pattern validation for strings
            if (definition.preference_type == PreferenceType.STRING and 
                definition.validation_pattern):
                import re
                if not re.match(definition.validation_pattern, value):
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Preference validation error: {e}")
            return False
    
    def export_user_preferences(self, user_id: str) -> Dict[str, Any]:
        """Export user preferences for backup or transfer"""
        preferences = self.get_all_user_preferences(user_id, include_defaults=False)
        
        export_data = {
            "user_id": user_id,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "preferences": {}
        }
        
        # Include metadata for each preference
        for key, value in preferences.items():
            if user_id in self.user_preferences and key in self.user_preferences[user_id]:
                pref = self.user_preferences[user_id][key]
                export_data["preferences"][key] = {
                    "value": value,
                    "updated_at": pref.updated_at.isoformat(),
                    "updated_by": pref.updated_by
                }
        
        return export_data
    
    def import_user_preferences(self, user_id: str, import_data: Dict[str, Any],
                              overwrite_existing: bool = False) -> Dict[str, Any]:
        """Import user preferences from backup data"""
        imported_count = 0
        skipped_count = 0
        errors = []
        
        preferences_data = import_data.get("preferences", {})
        
        for key, pref_data in preferences_data.items():
            try:
                # Check if preference already exists
                if (not overwrite_existing and user_id in self.user_preferences and 
                    key in self.user_preferences[user_id]):
                    skipped_count += 1
                    continue
                
                # Import preference
                value = pref_data.get("value")
                updated_by = pref_data.get("updated_by")
                
                if self.set_user_preference(user_id, key, value, updated_by):
                    imported_count += 1
                else:
                    errors.append(f"Failed to set preference {key}")
                    
            except Exception as e:
                errors.append(f"Error importing preference {key}: {e}")
        
        return {
            "imported_count": imported_count,
            "skipped_count": skipped_count,
            "errors": errors
        }
    
    def get_preference_categories(self) -> List[Dict[str, Any]]:
        """Get all preference categories with counts"""
        categories = {}
        
        for definition in self.preference_definitions.values():
            category = definition.category.value
            if category not in categories:
                categories[category] = {
                    "name": category.title(),
                    "count": 0,
                    "user_editable_count": 0,
                    "admin_only_count": 0
                }
            
            categories[category]["count"] += 1
            if definition.user_editable:
                categories[category]["user_editable_count"] += 1
            if definition.admin_only:
                categories[category]["admin_only_count"] += 1
        
        return list(categories.values())
    
    def get_preferences_summary(self, user_id: str) -> Dict[str, Any]:
        """Get summary of user's preference usage"""
        total_preferences = len(self.preference_definitions)
        custom_preferences = len(self.user_preferences.get(user_id, {}))
        
        # Count by category
        category_counts = {}
        for key, preference in self.user_preferences.get(user_id, {}).items():
            definition = self.preference_definitions.get(key)
            if definition:
                category = definition.category.value
                category_counts[category] = category_counts.get(category, 0) + 1
        
        return {
            "user_id": user_id,
            "total_available_preferences": total_preferences,
            "custom_preferences_set": custom_preferences,
            "customization_percentage": (custom_preferences / total_preferences * 100) if total_preferences > 0 else 0,
            "custom_preferences_by_category": category_counts
        }

# Global preferences manager instance
preferences_manager = PreferencesManager()

# Convenience functions
def get_user_preference(user_id: str, key: str, default: Any = None) -> Any:
    """Get a user preference value with optional default"""
    value = preferences_manager.get_user_preference(user_id, key)
    return value if value is not None else default

def set_user_preference(user_id: str, key: str, value: Any) -> bool:
    """Set a user preference value"""
    return preferences_manager.set_user_preference(user_id, key, value)

def get_user_theme(user_id: str) -> str:
    """Get user's theme preference"""
    return get_user_preference(user_id, "theme", "light")

def get_user_language(user_id: str) -> str:
    """Get user's language preference"""
    return get_user_preference(user_id, "language", "en")
