"""
Transparency System - AI Ethics & User Management Platform
Enterprise-grade AI safety and transparency system
"""

__version__ = "2.0.0"
__author__ = "Transparency Team"
__description__ = "AI Ethics & User Management Platform with Enterprise Security"

# Core modules
from .core import ethics_checker

# Security modules
from .security import (
    security_pipeline, access_control, anomaly, crypto_utils, 
    tls_config, data_security, two_factor, api_key_manager, threat_detection
)

# API modules
from .api import (
    main, api_server, user_management, security_dashboard,
    monitoring_dashboard, data_management_router, user_experience_router,
    system_management_router
)

# Monitoring modules
from .monitoring import metrics_collector, alerting

# Data management modules
from .data_management import (
    export_import, retention_policies, anonymization, backup_restore
)

# User experience modules
from .user_experience import (
    dashboard, bulk_operations, search_filtering, preferences
)

__all__ = [
    # Core
    "ethics_checker",
    
    # Security
    "security_pipeline", "access_control", "anomaly", "crypto_utils", 
    "tls_config", "data_security", "two_factor", "api_key_manager", "threat_detection",
    
    # API
    "main", "api_server", "user_management", "security_dashboard",
    "monitoring_dashboard", "data_management_router", "user_experience_router",
    "system_management_router",
    
    # Monitoring
    "metrics_collector", "alerting",
    
    # Data Management
    "export_import", "retention_policies", "anonymization", "backup_restore",
    
    # User Experience
    "dashboard", "bulk_operations", "search_filtering", "preferences"
]
