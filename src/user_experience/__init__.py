#!/usr/bin/env python3
"""
User Experience module for the Transparency System
Provides user dashboard, bulk operations, search/filtering, and preferences management
"""

from . import dashboard, bulk_operations, search_filtering, preferences

__all__ = [
    "dashboard",
    "bulk_operations", 
    "search_filtering",
    "preferences"
]
