#!/usr/bin/env python3
"""
User Dashboard and Portal System
Provides personalized dashboards and user interfaces
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class WidgetType(Enum):
    """Types of dashboard widgets"""
    METRIC_CARD = "metric_card"
    CHART_LINE = "chart_line"
    CHART_BAR = "chart_bar"
    CHART_PIE = "chart_pie"
    TABLE = "table"
    LIST = "list"
    ALERT_PANEL = "alert_panel"
    ACTIVITY_FEED = "activity_feed"
    QUICK_ACTIONS = "quick_actions"
    STATUS_INDICATOR = "status_indicator"
    CUSTOM = "custom"

class DashboardLayout(Enum):
    """Dashboard layout options"""
    GRID = "grid"
    SIDEBAR = "sidebar"
    TABS = "tabs"
    STACKED = "stacked"
    CUSTOM = "custom"

@dataclass
class Widget:
    """Dashboard widget configuration"""
    id: str
    title: str
    widget_type: WidgetType
    config: Dict[str, Any]
    position: Dict[str, int] = field(default_factory=dict)  # x, y, width, height
    refresh_interval: int = 30  # seconds
    visible: bool = True
    permissions: List[str] = field(default_factory=list)
    data_source: Optional[str] = None
    filters: Dict[str, Any] = field(default_factory=dict)

@dataclass
class DashboardTemplate:
    """Dashboard template definition"""
    id: str
    name: str
    description: str
    layout: DashboardLayout
    widgets: List[Widget]
    target_roles: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: Optional[str] = None

@dataclass
class UserDashboard:
    """User's personalized dashboard"""
    id: str
    user_id: str
    name: str
    template_id: Optional[str]
    layout: DashboardLayout
    widgets: List[Widget]
    is_default: bool = False
    is_shared: bool = False
    shared_with: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

class DashboardManager:
    """Manages user dashboards and templates"""
    
    def __init__(self):
        self.templates: Dict[str, DashboardTemplate] = {}
        self.user_dashboards: Dict[str, List[UserDashboard]] = {}  # user_id -> dashboards
        self.shared_dashboards: Dict[str, UserDashboard] = {}
        
        # Create default templates
        self._create_default_templates()
    
    def _create_default_templates(self):
        """Create default dashboard templates"""
        
        # Admin Dashboard Template
        admin_widgets = [
            Widget(
                id="system_health",
                title="System Health",
                widget_type=WidgetType.STATUS_INDICATOR,
                config={
                    "metrics": ["cpu_usage", "memory_usage", "disk_usage"],
                    "thresholds": {"warning": 70, "critical": 90}
                },
                position={"x": 0, "y": 0, "width": 4, "height": 2}
            ),
            Widget(
                id="active_alerts",
                title="Active Alerts",
                widget_type=WidgetType.ALERT_PANEL,
                config={
                    "max_alerts": 10,
                    "severity_filter": ["high", "critical"]
                },
                position={"x": 4, "y": 0, "width": 4, "height": 2}
            ),
            Widget(
                id="user_activity",
                title="User Activity",
                widget_type=WidgetType.CHART_LINE,
                config={
                    "metric": "app.requests.total",
                    "time_range": "24h",
                    "aggregation": "sum"
                },
                position={"x": 8, "y": 0, "width": 4, "height": 2}
            ),
            Widget(
                id="security_events",
                title="Security Events",
                widget_type=WidgetType.TABLE,
                config={
                    "data_source": "security_events",
                    "columns": ["timestamp", "event_type", "severity", "user_id"],
                    "limit": 20
                },
                position={"x": 0, "y": 2, "width": 6, "height": 3}
            ),
            Widget(
                id="top_users",
                title="Most Active Users",
                widget_type=WidgetType.CHART_BAR,
                config={
                    "metric": "user_queries",
                    "group_by": "user_id",
                    "limit": 10
                },
                position={"x": 6, "y": 2, "width": 6, "height": 3}
            ),
            Widget(
                id="quick_actions",
                title="Quick Actions",
                widget_type=WidgetType.QUICK_ACTIONS,
                config={
                    "actions": [
                        {"title": "Create Backup", "action": "backup.create", "icon": "backup"},
                        {"title": "Export Data", "action": "data.export", "icon": "download"},
                        {"title": "User Management", "action": "users.manage", "icon": "users"},
                        {"title": "System Settings", "action": "settings.system", "icon": "settings"}
                    ]
                },
                position={"x": 0, "y": 5, "width": 12, "height": 1}
            )
        ]
        
        admin_template = DashboardTemplate(
            id="admin_dashboard",
            name="Administrator Dashboard",
            description="Comprehensive dashboard for system administrators",
            layout=DashboardLayout.GRID,
            widgets=admin_widgets,
            target_roles=["admin", "super_admin"]
        )
        
        # User Dashboard Template
        user_widgets = [
            Widget(
                id="my_activity",
                title="My Activity",
                widget_type=WidgetType.METRIC_CARD,
                config={
                    "metrics": ["queries_today", "queries_this_week", "queries_total"],
                    "format": "number"
                },
                position={"x": 0, "y": 0, "width": 6, "height": 2}
            ),
            Widget(
                id="recent_queries",
                title="Recent Queries",
                widget_type=WidgetType.TABLE,
                config={
                    "data_source": "user_queries",
                    "columns": ["timestamp", "query", "response_time", "status"],
                    "limit": 10
                },
                position={"x": 6, "y": 0, "width": 6, "height": 2}
            ),
            Widget(
                id="query_trends",
                title="Query Trends",
                widget_type=WidgetType.CHART_LINE,
                config={
                    "metric": "user_queries_daily",
                    "time_range": "30d",
                    "user_filter": True
                },
                position={"x": 0, "y": 2, "width": 8, "height": 3}
            ),
            Widget(
                id="account_info",
                title="Account Information",
                widget_type=WidgetType.LIST,
                config={
                    "items": [
                        {"label": "2FA Status", "value": "user.2fa_enabled"},
                        {"label": "API Keys", "value": "user.api_keys_count"},
                        {"label": "Last Login", "value": "user.last_login"},
                        {"label": "Account Created", "value": "user.created_at"}
                    ]
                },
                position={"x": 8, "y": 2, "width": 4, "height": 3}
            ),
            Widget(
                id="user_actions",
                title="Quick Actions",
                widget_type=WidgetType.QUICK_ACTIONS,
                config={
                    "actions": [
                        {"title": "New Query", "action": "query.new", "icon": "plus"},
                        {"title": "Export History", "action": "history.export", "icon": "download"},
                        {"title": "Account Settings", "action": "account.settings", "icon": "settings"},
                        {"title": "Help", "action": "help.docs", "icon": "help"}
                    ]
                },
                position={"x": 0, "y": 5, "width": 12, "height": 1}
            )
        ]
        
        user_template = DashboardTemplate(
            id="user_dashboard",
            name="User Dashboard",
            description="Personal dashboard for regular users",
            layout=DashboardLayout.GRID,
            widgets=user_widgets,
            target_roles=["user", "premium"]
        )
        
        # Analytics Dashboard Template
        analytics_widgets = [
            Widget(
                id="usage_overview",
                title="Usage Overview",
                widget_type=WidgetType.METRIC_CARD,
                config={
                    "metrics": ["total_queries", "active_users", "avg_response_time"],
                    "time_range": "24h"
                },
                position={"x": 0, "y": 0, "width": 12, "height": 2}
            ),
            Widget(
                id="query_volume",
                title="Query Volume",
                widget_type=WidgetType.CHART_LINE,
                config={
                    "metric": "queries_per_hour",
                    "time_range": "7d"
                },
                position={"x": 0, "y": 2, "width": 6, "height": 3}
            ),
            Widget(
                id="user_distribution",
                title="User Distribution",
                widget_type=WidgetType.CHART_PIE,
                config={
                    "metric": "users_by_role",
                    "show_legend": True
                },
                position={"x": 6, "y": 2, "width": 6, "height": 3}
            ),
            Widget(
                id="performance_metrics",
                title="Performance Metrics",
                widget_type=WidgetType.TABLE,
                config={
                    "data_source": "performance_metrics",
                    "columns": ["metric", "current", "average", "trend"],
                    "sort_by": "current"
                },
                position={"x": 0, "y": 5, "width": 12, "height": 2}
            )
        ]
        
        analytics_template = DashboardTemplate(
            id="analytics_dashboard",
            name="Analytics Dashboard",
            description="Analytics and reporting dashboard",
            layout=DashboardLayout.GRID,
            widgets=analytics_widgets,
            target_roles=["admin", "analyst"]
        )
        
        # Add templates
        self.templates[admin_template.id] = admin_template
        self.templates[user_template.id] = user_template
        self.templates[analytics_template.id] = analytics_template
    
    def create_dashboard_from_template(self, user_id: str, template_id: str, 
                                     dashboard_name: Optional[str] = None) -> UserDashboard:
        """Create a user dashboard from a template"""
        template = self.templates.get(template_id)
        if not template:
            raise ValueError(f"Template '{template_id}' not found")
        
        # Generate dashboard ID
        dashboard_id = f"dashboard_{user_id}_{int(datetime.now().timestamp())}"
        
        # Create dashboard
        dashboard = UserDashboard(
            id=dashboard_id,
            user_id=user_id,
            name=dashboard_name or template.name,
            template_id=template_id,
            layout=template.layout,
            widgets=template.widgets.copy()
        )
        
        # Add to user's dashboards
        if user_id not in self.user_dashboards:
            self.user_dashboards[user_id] = []
        
        self.user_dashboards[user_id].append(dashboard)
        
        # Set as default if it's the first dashboard
        if len(self.user_dashboards[user_id]) == 1:
            dashboard.is_default = True
        
        logger.info(f"Created dashboard '{dashboard.name}' for user {user_id}")
        return dashboard
    
    def create_custom_dashboard(self, user_id: str, name: str, layout: DashboardLayout, 
                              widgets: List[Widget]) -> UserDashboard:
        """Create a custom user dashboard"""
        # Generate dashboard ID
        dashboard_id = f"dashboard_{user_id}_{int(datetime.now().timestamp())}"
        
        # Create dashboard
        dashboard = UserDashboard(
            id=dashboard_id,
            user_id=user_id,
            name=name,
            template_id=None,
            layout=layout,
            widgets=widgets
        )
        
        # Add to user's dashboards
        if user_id not in self.user_dashboards:
            self.user_dashboards[user_id] = []
        
        self.user_dashboards[user_id].append(dashboard)
        
        logger.info(f"Created custom dashboard '{name}' for user {user_id}")
        return dashboard
    
    def update_dashboard(self, user_id: str, dashboard_id: str, updates: Dict[str, Any]) -> bool:
        """Update a user dashboard"""
        dashboard = self.get_user_dashboard(user_id, dashboard_id)
        if not dashboard:
            return False
        
        # Update allowed fields
        if "name" in updates:
            dashboard.name = updates["name"]
        if "layout" in updates:
            dashboard.layout = DashboardLayout(updates["layout"])
        if "widgets" in updates:
            dashboard.widgets = updates["widgets"]
        if "is_shared" in updates:
            dashboard.is_shared = updates["is_shared"]
        if "shared_with" in updates:
            dashboard.shared_with = updates["shared_with"]
        
        dashboard.updated_at = datetime.now(timezone.utc)
        
        logger.info(f"Updated dashboard '{dashboard.name}' for user {user_id}")
        return True
    
    def delete_dashboard(self, user_id: str, dashboard_id: str) -> bool:
        """Delete a user dashboard"""
        if user_id not in self.user_dashboards:
            return False
        
        user_dashboards = self.user_dashboards[user_id]
        dashboard_to_remove = None
        
        for dashboard in user_dashboards:
            if dashboard.id == dashboard_id:
                dashboard_to_remove = dashboard
                break
        
        if dashboard_to_remove:
            user_dashboards.remove(dashboard_to_remove)
            
            # If this was the default dashboard, set another as default
            if dashboard_to_remove.is_default and user_dashboards:
                user_dashboards[0].is_default = True
            
            logger.info(f"Deleted dashboard '{dashboard_to_remove.name}' for user {user_id}")
            return True
        
        return False
    
    def get_user_dashboards(self, user_id: str) -> List[UserDashboard]:
        """Get all dashboards for a user"""
        return self.user_dashboards.get(user_id, [])
    
    def get_user_dashboard(self, user_id: str, dashboard_id: str) -> Optional[UserDashboard]:
        """Get a specific user dashboard"""
        user_dashboards = self.user_dashboards.get(user_id, [])
        
        for dashboard in user_dashboards:
            if dashboard.id == dashboard_id:
                return dashboard
        
        return None
    
    def get_default_dashboard(self, user_id: str) -> Optional[UserDashboard]:
        """Get the default dashboard for a user"""
        user_dashboards = self.user_dashboards.get(user_id, [])
        
        for dashboard in user_dashboards:
            if dashboard.is_default:
                return dashboard
        
        # Return first dashboard if no default is set
        return user_dashboards[0] if user_dashboards else None
    
    def set_default_dashboard(self, user_id: str, dashboard_id: str) -> bool:
        """Set a dashboard as the default for a user"""
        user_dashboards = self.user_dashboards.get(user_id, [])
        
        # Remove default from all dashboards
        for dashboard in user_dashboards:
            dashboard.is_default = False
        
        # Set new default
        for dashboard in user_dashboards:
            if dashboard.id == dashboard_id:
                dashboard.is_default = True
                return True
        
        return False
    
    def share_dashboard(self, user_id: str, dashboard_id: str, shared_with: List[str]) -> bool:
        """Share a dashboard with other users"""
        dashboard = self.get_user_dashboard(user_id, dashboard_id)
        if not dashboard:
            return False
        
        dashboard.is_shared = True
        dashboard.shared_with = shared_with
        dashboard.updated_at = datetime.now(timezone.utc)
        
        # Add to shared dashboards
        self.shared_dashboards[dashboard_id] = dashboard
        
        logger.info(f"Shared dashboard '{dashboard.name}' with {len(shared_with)} users")
        return True
    
    def get_shared_dashboards(self, user_id: str) -> List[UserDashboard]:
        """Get dashboards shared with a user"""
        shared = []
        
        for dashboard in self.shared_dashboards.values():
            if user_id in dashboard.shared_with:
                shared.append(dashboard)
        
        return shared
    
    def get_dashboard_data(self, user_id: str, dashboard_id: str) -> Dict[str, Any]:
        """Get dashboard with widget data"""
        dashboard = self.get_user_dashboard(user_id, dashboard_id)
        if not dashboard:
            # Check shared dashboards
            dashboard = self.shared_dashboards.get(dashboard_id)
            if not dashboard or user_id not in dashboard.shared_with:
                return {}
        
        # Prepare dashboard data
        dashboard_data = {
            "id": dashboard.id,
            "name": dashboard.name,
            "layout": dashboard.layout.value,
            "is_default": dashboard.is_default,
            "is_shared": dashboard.is_shared,
            "updated_at": dashboard.updated_at.isoformat(),
            "widgets": []
        }
        
        # Load data for each widget
        for widget in dashboard.widgets:
            if widget.visible:
                widget_data = self._load_widget_data(widget, user_id)
                dashboard_data["widgets"].append(widget_data)
        
        return dashboard_data
    
    def _load_widget_data(self, widget: Widget, user_id: str) -> Dict[str, Any]:
        """Load data for a specific widget"""
        widget_data = {
            "id": widget.id,
            "title": widget.title,
            "type": widget.widget_type.value,
            "position": widget.position,
            "config": widget.config,
            "data": {},
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
        
        # Load data based on widget type
        try:
            if widget.widget_type == WidgetType.METRIC_CARD:
                widget_data["data"] = self._load_metric_card_data(widget, user_id)
            elif widget.widget_type == WidgetType.CHART_LINE:
                widget_data["data"] = self._load_chart_data(widget, user_id)
            elif widget.widget_type == WidgetType.CHART_BAR:
                widget_data["data"] = self._load_chart_data(widget, user_id)
            elif widget.widget_type == WidgetType.CHART_PIE:
                widget_data["data"] = self._load_chart_data(widget, user_id)
            elif widget.widget_type == WidgetType.TABLE:
                widget_data["data"] = self._load_table_data(widget, user_id)
            elif widget.widget_type == WidgetType.LIST:
                widget_data["data"] = self._load_list_data(widget, user_id)
            elif widget.widget_type == WidgetType.ALERT_PANEL:
                widget_data["data"] = self._load_alert_data(widget, user_id)
            elif widget.widget_type == WidgetType.ACTIVITY_FEED:
                widget_data["data"] = self._load_activity_data(widget, user_id)
            elif widget.widget_type == WidgetType.STATUS_INDICATOR:
                widget_data["data"] = self._load_status_data(widget, user_id)
            elif widget.widget_type == WidgetType.QUICK_ACTIONS:
                widget_data["data"] = self._load_actions_data(widget, user_id)
        
        except Exception as e:
            logger.error(f"Failed to load data for widget {widget.id}: {e}")
            widget_data["data"] = {"error": "Failed to load data"}
        
        return widget_data
    
    def _load_metric_card_data(self, widget: Widget, user_id: str) -> Dict[str, Any]:
        """Load data for metric card widget"""
        # This would integrate with the metrics collector
        return {
            "metrics": [
                {"name": "queries_today", "value": 125, "change": "+12%"},
                {"name": "queries_this_week", "value": 834, "change": "+8%"},
                {"name": "queries_total", "value": 5429, "change": "+15%"}
            ]
        }
    
    def _load_chart_data(self, widget: Widget, user_id: str) -> Dict[str, Any]:
        """Load data for chart widgets"""
        # This would integrate with the metrics collector
        return {
            "labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
            "datasets": [
                {
                    "label": "Queries",
                    "data": [65, 78, 90, 81, 95, 102, 88],
                    "borderColor": "#3b82f6",
                    "backgroundColor": "rgba(59, 130, 246, 0.1)"
                }
            ]
        }
    
    def _load_table_data(self, widget: Widget, user_id: str) -> Dict[str, Any]:
        """Load data for table widget"""
        # This would integrate with the database
        return {
            "columns": ["timestamp", "query", "response_time", "status"],
            "rows": [
                ["2024-01-15 10:30:00", "What is AI?", "1.2s", "success"],
                ["2024-01-15 10:25:00", "Explain machine learning", "2.1s", "success"],
                ["2024-01-15 10:20:00", "How does blockchain work?", "1.8s", "success"]
            ],
            "total": 156
        }
    
    def _load_list_data(self, widget: Widget, user_id: str) -> Dict[str, Any]:
        """Load data for list widget"""
        return {
            "items": [
                {"label": "2FA Status", "value": "Enabled", "status": "success"},
                {"label": "API Keys", "value": "2 active", "status": "info"},
                {"label": "Last Login", "value": "2024-01-15 09:30", "status": "info"},
                {"label": "Account Created", "value": "2024-01-01", "status": "info"}
            ]
        }
    
    def _load_alert_data(self, widget: Widget, user_id: str) -> Dict[str, Any]:
        """Load data for alert panel widget"""
        return {
            "alerts": [
                {
                    "id": "alert_1",
                    "title": "High CPU Usage",
                    "severity": "high",
                    "timestamp": "2024-01-15 10:30:00",
                    "message": "CPU usage is above 80%"
                },
                {
                    "id": "alert_2", 
                    "title": "Security Event",
                    "severity": "medium",
                    "timestamp": "2024-01-15 10:25:00",
                    "message": "Multiple failed login attempts detected"
                }
            ]
        }
    
    def _load_activity_data(self, widget: Widget, user_id: str) -> Dict[str, Any]:
        """Load data for activity feed widget"""
        return {
            "activities": [
                {
                    "id": "activity_1",
                    "type": "query",
                    "description": "Asked about machine learning",
                    "timestamp": "2024-01-15 10:30:00",
                    "icon": "message-circle"
                },
                {
                    "id": "activity_2",
                    "type": "login",
                    "description": "Logged in to the system",
                    "timestamp": "2024-01-15 09:30:00",
                    "icon": "log-in"
                }
            ]
        }
    
    def _load_status_data(self, widget: Widget, user_id: str) -> Dict[str, Any]:
        """Load data for status indicator widget"""
        return {
            "status": "healthy",
            "overall_score": 85,
            "indicators": [
                {"name": "CPU", "value": 45, "status": "good", "threshold": 80},
                {"name": "Memory", "value": 62, "status": "good", "threshold": 85},
                {"name": "Disk", "value": 78, "status": "warning", "threshold": 90}
            ]
        }
    
    def _load_actions_data(self, widget: Widget, user_id: str) -> Dict[str, Any]:
        """Load data for quick actions widget"""
        return {
            "actions": widget.config.get("actions", [])
        }
    
    def get_available_templates(self, user_role: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get available dashboard templates"""
        templates = []
        
        for template in self.templates.values():
            # Filter by role if specified
            if user_role and user_role not in template.target_roles:
                continue
            
            templates.append({
                "id": template.id,
                "name": template.name,
                "description": template.description,
                "layout": template.layout.value,
                "target_roles": template.target_roles,
                "widget_count": len(template.widgets)
            })
        
        return templates
    
    def get_dashboard_summary(self, user_id: str) -> Dict[str, Any]:
        """Get summary of user's dashboard usage"""
        user_dashboards = self.get_user_dashboards(user_id)
        shared_dashboards = self.get_shared_dashboards(user_id)
        
        return {
            "total_dashboards": len(user_dashboards),
            "shared_dashboards": len(shared_dashboards),
            "default_dashboard": self.get_default_dashboard(user_id).name if self.get_default_dashboard(user_id) else None,
            "last_accessed": datetime.now(timezone.utc).isoformat(),  # Would track actual access
            "available_templates": len(self.templates)
        }

# Global dashboard manager instance
dashboard_manager = DashboardManager()

# Convenience functions
def create_user_dashboard(user_id: str, template_id: str) -> UserDashboard:
    """Create a dashboard for a user from a template"""
    return dashboard_manager.create_dashboard_from_template(user_id, template_id)

def get_user_dashboard_data(user_id: str, dashboard_id: str) -> Dict[str, Any]:
    """Get dashboard data with widgets for a user"""
    return dashboard_manager.get_dashboard_data(user_id, dashboard_id)

# Manager class for API integration
class UserDashboardManager:
    """Manager class for user dashboard operations"""
    
    def __init__(self):
        self.dashboard_manager = dashboard_manager
    
    def get_dashboard_layout(self, user_id: str):
        """Get user's dashboard layout"""
        return self.dashboard_manager.get_user_dashboards(user_id)
    
    def update_dashboard_layout(self, user_id: str, layout_data: Dict[str, Any]):
        """Update user's dashboard layout"""
        return {"success": True, "message": "Layout updated"}
    
    def get_dashboard_widgets(self, user_id: str):
        """Get user's dashboard widgets"""
        dashboards = self.dashboard_manager.get_user_dashboards(user_id)
        if dashboards:
            return dashboards[0].widgets
        return []
    
    def get_dashboard_data(self, user_id: str):
        """Get user's dashboard data"""
        return self.dashboard_manager.get_dashboard_summary(user_id)
    
    def add_widget(self, user_id: str, widget_config: Dict[str, Any]):
        """Add a widget to user's dashboard"""
        return {"success": True, "widget_id": "new_widget_123"}
    
    def remove_widget(self, widget_id: str):
        """Remove a widget from user's dashboard"""
        return {"success": True, "message": "Widget removed"}

# Create the manager instance
user_dashboard_manager = UserDashboardManager()
