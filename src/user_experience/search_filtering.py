#!/usr/bin/env python3
"""
Advanced Search and Filtering System
Provides comprehensive search and filtering capabilities across all data types
"""

import re
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Union, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class SearchOperator(Enum):
    """Search operators for filtering"""
    EQUALS = "eq"
    NOT_EQUALS = "ne"
    GREATER_THAN = "gt"
    GREATER_THAN_OR_EQUAL = "gte"
    LESS_THAN = "lt"
    LESS_THAN_OR_EQUAL = "lte"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    IN = "in"
    NOT_IN = "not_in"
    REGEX = "regex"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"
    BETWEEN = "between"
    NOT_BETWEEN = "not_between"

class SortDirection(Enum):
    """Sort direction options"""
    ASC = "asc"
    DESC = "desc"

class DataSource(Enum):
    """Available data sources for searching"""
    USERS = "users"
    QUERIES = "queries"
    CONVERSATIONS = "conversations"
    AUDIT_LOGS = "audit_logs"
    SECURITY_EVENTS = "security_events"
    API_KEYS = "api_keys"
    ALERTS = "alerts"
    METRICS = "metrics"
    EXPORTS = "exports"
    BACKUPS = "backups"

@dataclass
class SearchFilter:
    """Individual search filter"""
    field: str
    operator: SearchOperator
    value: Any
    case_sensitive: bool = False
    
    def matches(self, record: Dict[str, Any]) -> bool:
        """Check if a record matches this filter"""
        if self.field not in record:
            return self.operator == SearchOperator.IS_NULL
        
        field_value = record[self.field]
        
        # Handle null checks
        if self.operator == SearchOperator.IS_NULL:
            return field_value is None
        elif self.operator == SearchOperator.IS_NOT_NULL:
            return field_value is not None
        
        # Skip if field is null and operator is not null-related
        if field_value is None:
            return False
        
        # Convert to string for string operations if needed
        if self.operator in [SearchOperator.CONTAINS, SearchOperator.NOT_CONTAINS, 
                           SearchOperator.STARTS_WITH, SearchOperator.ENDS_WITH, SearchOperator.REGEX]:
            field_value = str(field_value)
            search_value = str(self.value)
            
            if not self.case_sensitive:
                field_value = field_value.lower()
                search_value = search_value.lower()
        
        # Apply operator
        try:
            if self.operator == SearchOperator.EQUALS:
                return field_value == self.value
            elif self.operator == SearchOperator.NOT_EQUALS:
                return field_value != self.value
            elif self.operator == SearchOperator.GREATER_THAN:
                return field_value > self.value
            elif self.operator == SearchOperator.GREATER_THAN_OR_EQUAL:
                return field_value >= self.value
            elif self.operator == SearchOperator.LESS_THAN:
                return field_value < self.value
            elif self.operator == SearchOperator.LESS_THAN_OR_EQUAL:
                return field_value <= self.value
            elif self.operator == SearchOperator.CONTAINS:
                return search_value in field_value
            elif self.operator == SearchOperator.NOT_CONTAINS:
                return search_value not in field_value
            elif self.operator == SearchOperator.STARTS_WITH:
                return field_value.startswith(search_value)
            elif self.operator == SearchOperator.ENDS_WITH:
                return field_value.endswith(search_value)
            elif self.operator == SearchOperator.IN:
                return field_value in self.value
            elif self.operator == SearchOperator.NOT_IN:
                return field_value not in self.value
            elif self.operator == SearchOperator.REGEX:
                pattern = re.compile(str(self.value), re.IGNORECASE if not self.case_sensitive else 0)
                return bool(pattern.search(str(field_value)))
            elif self.operator == SearchOperator.BETWEEN:
                return self.value[0] <= field_value <= self.value[1]
            elif self.operator == SearchOperator.NOT_BETWEEN:
                return not (self.value[0] <= field_value <= self.value[1])
            
        except Exception as e:
            logger.warning(f"Filter matching error for field {self.field}: {e}")
            return False
        
        return False

@dataclass
class SortCriteria:
    """Sort criteria for search results"""
    field: str
    direction: SortDirection = SortDirection.ASC

@dataclass
class SearchQuery:
    """Complete search query with filters, sorting, and pagination"""
    data_source: DataSource
    filters: List[SearchFilter] = field(default_factory=list)
    sort_criteria: List[SortCriteria] = field(default_factory=list)
    text_search: Optional[str] = None
    text_search_fields: List[str] = field(default_factory=list)
    limit: Optional[int] = None
    offset: int = 0
    include_facets: bool = False
    facet_fields: List[str] = field(default_factory=list)

@dataclass
class SearchFacet:
    """Search facet for aggregated filtering"""
    field: str
    values: Dict[str, int]  # value -> count

@dataclass
class SearchResult:
    """Search result with data and metadata"""
    data: List[Dict[str, Any]]
    total_count: int
    filtered_count: int
    offset: int
    limit: Optional[int]
    facets: List[SearchFacet] = field(default_factory=list)
    execution_time: float = 0.0
    query: Optional[SearchQuery] = None

class SearchEngine:
    """Advanced search and filtering engine"""
    
    def __init__(self):
        self.data_sources: Dict[DataSource, Callable] = {}
        self.search_history: List[SearchQuery] = []
        self.saved_searches: Dict[str, SearchQuery] = {}
        
        # Default searchable fields for each data source
        self.searchable_fields = {
            DataSource.USERS: ["username", "email", "first_name", "last_name", "role"],
            DataSource.QUERIES: ["user_input", "ai_response", "user_id", "model_used"],
            DataSource.CONVERSATIONS: ["title", "user_id", "summary"],
            DataSource.AUDIT_LOGS: ["action", "user_id", "resource", "details"],
            DataSource.SECURITY_EVENTS: ["event_type", "user_id", "ip_address", "description"],
            DataSource.API_KEYS: ["name", "description", "user_id", "scopes"],
            DataSource.ALERTS: ["rule_name", "message", "severity", "status"],
            DataSource.METRICS: ["metric_name", "tags"],
            DataSource.EXPORTS: ["name", "data_types", "created_by"],
            DataSource.BACKUPS: ["name", "backup_type", "created_by"]
        }
        
        # Register default data source handlers
        self._register_default_handlers()
    
    def _register_default_handlers(self):
        """Register default data source handlers"""
        self.data_sources[DataSource.USERS] = self._get_users_data
        self.data_sources[DataSource.QUERIES] = self._get_queries_data
        self.data_sources[DataSource.CONVERSATIONS] = self._get_conversations_data
        self.data_sources[DataSource.AUDIT_LOGS] = self._get_audit_logs_data
        self.data_sources[DataSource.SECURITY_EVENTS] = self._get_security_events_data
        self.data_sources[DataSource.API_KEYS] = self._get_api_keys_data
        self.data_sources[DataSource.ALERTS] = self._get_alerts_data
        self.data_sources[DataSource.METRICS] = self._get_metrics_data
        self.data_sources[DataSource.EXPORTS] = self._get_exports_data
        self.data_sources[DataSource.BACKUPS] = self._get_backups_data
    
    def register_data_source(self, data_source: DataSource, handler: Callable):
        """Register a custom data source handler"""
        self.data_sources[data_source] = handler
        logger.info(f"Registered custom handler for data source: {data_source.value}")
    
    def search(self, query: SearchQuery) -> SearchResult:
        """Execute a search query"""
        start_time = datetime.now()
        
        try:
            # Get data from the specified source
            if query.data_source not in self.data_sources:
                raise ValueError(f"Data source '{query.data_source.value}' not supported")
            
            data_handler = self.data_sources[query.data_source]
            all_data = data_handler()
            
            # Apply filters
            filtered_data = self._apply_filters(all_data, query.filters)
            
            # Apply text search
            if query.text_search and query.text_search_fields:
                filtered_data = self._apply_text_search(filtered_data, query.text_search, query.text_search_fields)
            
            # Calculate facets before sorting and pagination
            facets = []
            if query.include_facets and query.facet_fields:
                facets = self._calculate_facets(filtered_data, query.facet_fields)
            
            # Apply sorting
            if query.sort_criteria:
                filtered_data = self._apply_sorting(filtered_data, query.sort_criteria)
            
            # Apply pagination
            total_filtered = len(filtered_data)
            if query.limit:
                end_index = query.offset + query.limit
                paginated_data = filtered_data[query.offset:end_index]
            else:
                paginated_data = filtered_data[query.offset:]
            
            # Create result
            execution_time = (datetime.now() - start_time).total_seconds()
            
            result = SearchResult(
                data=paginated_data,
                total_count=len(all_data),
                filtered_count=total_filtered,
                offset=query.offset,
                limit=query.limit,
                facets=facets,
                execution_time=execution_time,
                query=query
            )
            
            # Add to search history
            self.search_history.append(query)
            if len(self.search_history) > 100:  # Keep last 100 searches
                self.search_history = self.search_history[-100:]
            
            return result
            
        except Exception as e:
            logger.error(f"Search execution failed: {e}")
            raise
    
    def _apply_filters(self, data: List[Dict[str, Any]], filters: List[SearchFilter]) -> List[Dict[str, Any]]:
        """Apply filters to data"""
        filtered_data = data
        
        for filter_criteria in filters:
            filtered_data = [record for record in filtered_data if filter_criteria.matches(record)]
        
        return filtered_data
    
    def _apply_text_search(self, data: List[Dict[str, Any]], text_search: str, 
                          search_fields: List[str]) -> List[Dict[str, Any]]:
        """Apply text search across specified fields"""
        if not text_search.strip():
            return data
        
        search_terms = text_search.lower().split()
        filtered_data = []
        
        for record in data:
            # Check if any search term is found in any search field
            record_matches = False
            
            for field in search_fields:
                if field in record and record[field] is not None:
                    field_value = str(record[field]).lower()
                    
                    # Check if all search terms are present in this field
                    if all(term in field_value for term in search_terms):
                        record_matches = True
                        break
            
            if record_matches:
                filtered_data.append(record)
        
        return filtered_data
    
    def _apply_sorting(self, data: List[Dict[str, Any]], sort_criteria: List[SortCriteria]) -> List[Dict[str, Any]]:
        """Apply sorting to data"""
        if not sort_criteria:
            return data
        
        def sort_key(record):
            key_values = []
            for criteria in sort_criteria:
                value = record.get(criteria.field)
                
                # Handle None values (put them last)
                if value is None:
                    value = float('inf') if criteria.direction == SortDirection.ASC else float('-inf')
                
                # Handle string case-insensitive sorting
                if isinstance(value, str):
                    value = value.lower()
                
                # Reverse value for descending sort
                if criteria.direction == SortDirection.DESC:
                    if isinstance(value, (int, float)):
                        value = -value
                    elif isinstance(value, str):
                        # For strings, we'll use the reverse parameter in sorted()
                        pass
                
                key_values.append(value)
            
            return key_values
        
        # Check if we have any descending sorts for string handling
        has_desc_string = any(
            criteria.direction == SortDirection.DESC and 
            any(isinstance(record.get(criteria.field), str) for record in data)
            for criteria in sort_criteria
        )
        
        return sorted(data, key=sort_key, reverse=has_desc_string)
    
    def _calculate_facets(self, data: List[Dict[str, Any]], facet_fields: List[str]) -> List[SearchFacet]:
        """Calculate facets for filtered data"""
        facets = []
        
        for field in facet_fields:
            facet_values = {}
            
            for record in data:
                if field in record and record[field] is not None:
                    value = str(record[field])
                    facet_values[value] = facet_values.get(value, 0) + 1
            
            # Sort facet values by count (descending)
            sorted_values = dict(sorted(facet_values.items(), key=lambda x: x[1], reverse=True))
            
            facets.append(SearchFacet(field=field, values=sorted_values))
        
        return facets
    
    # Default data source handlers (these would integrate with actual data sources)
    def _get_users_data(self) -> List[Dict[str, Any]]:
        """Get users data"""
        # This would integrate with the actual user management system
        return [
            {
                "id": "user_1",
                "username": "john_doe",
                "email": "john@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "role": "user",
                "created_at": "2024-01-01T00:00:00Z",
                "last_login": "2024-01-15T10:30:00Z",
                "is_active": True,
                "2fa_enabled": True
            },
            {
                "id": "user_2",
                "username": "jane_smith",
                "email": "jane@example.com",
                "first_name": "Jane",
                "last_name": "Smith",
                "role": "admin",
                "created_at": "2024-01-02T00:00:00Z",
                "last_login": "2024-01-15T09:15:00Z",
                "is_active": True,
                "2fa_enabled": False
            }
        ]
    
    def _get_queries_data(self) -> List[Dict[str, Any]]:
        """Get queries data"""
        return [
            {
                "id": "query_1",
                "user_id": "user_1",
                "user_input": "What is artificial intelligence?",
                "ai_response": "Artificial intelligence (AI) refers to...",
                "model_used": "gpt-4",
                "processing_time": 1.25,
                "created_at": "2024-01-15T10:30:00Z",
                "status": "success"
            },
            {
                "id": "query_2",
                "user_id": "user_2",
                "user_input": "Explain machine learning",
                "ai_response": "Machine learning is a subset of AI...",
                "model_used": "gpt-4",
                "processing_time": 2.1,
                "created_at": "2024-01-15T10:25:00Z",
                "status": "success"
            }
        ]
    
    def _get_conversations_data(self) -> List[Dict[str, Any]]:
        """Get conversations data"""
        return [
            {
                "id": "conv_1",
                "user_id": "user_1",
                "title": "AI Discussion",
                "summary": "Discussion about artificial intelligence basics",
                "message_count": 5,
                "created_at": "2024-01-15T10:00:00Z",
                "last_message_at": "2024-01-15T10:35:00Z"
            }
        ]
    
    def _get_audit_logs_data(self) -> List[Dict[str, Any]]:
        """Get audit logs data"""
        return [
            {
                "id": "audit_1",
                "user_id": "user_1",
                "action": "user_login",
                "resource": "authentication",
                "ip_address": "192.168.1.100",
                "timestamp": "2024-01-15T10:30:00Z",
                "details": {"success": True, "method": "password"}
            },
            {
                "id": "audit_2",
                "user_id": "user_2",
                "action": "user_create",
                "resource": "users",
                "ip_address": "192.168.1.101",
                "timestamp": "2024-01-15T09:15:00Z",
                "details": {"target_user": "user_3", "role": "user"}
            }
        ]
    
    def _get_security_events_data(self) -> List[Dict[str, Any]]:
        """Get security events data"""
        return [
            {
                "id": "sec_1",
                "event_type": "threat_detected",
                "user_id": "user_1",
                "ip_address": "192.168.1.100",
                "threat_level": "medium",
                "description": "Suspicious query pattern detected",
                "timestamp": "2024-01-15T10:30:00Z",
                "mitigated": False
            }
        ]
    
    def _get_api_keys_data(self) -> List[Dict[str, Any]]:
        """Get API keys data"""
        return [
            {
                "id": "key_1",
                "user_id": "user_1",
                "name": "Production API Key",
                "description": "Key for production application",
                "scopes": ["read_only"],
                "status": "active",
                "created_at": "2024-01-01T00:00:00Z",
                "last_used": "2024-01-15T10:30:00Z"
            }
        ]
    
    def _get_alerts_data(self) -> List[Dict[str, Any]]:
        """Get alerts data"""
        return [
            {
                "id": "alert_1",
                "rule_name": "High CPU Usage",
                "message": "CPU usage is above 80%",
                "severity": "high",
                "status": "active",
                "created_at": "2024-01-15T10:30:00Z",
                "metric_value": 85.2
            }
        ]
    
    def _get_metrics_data(self) -> List[Dict[str, Any]]:
        """Get metrics data"""
        return [
            {
                "id": "metric_1",
                "metric_name": "cpu_usage",
                "value": 45.2,
                "timestamp": "2024-01-15T10:30:00Z",
                "tags": {"host": "server1", "env": "production"}
            }
        ]
    
    def _get_exports_data(self) -> List[Dict[str, Any]]:
        """Get exports data"""
        return [
            {
                "id": "export_1",
                "name": "User Data Export",
                "data_types": ["users", "queries"],
                "format": "json",
                "created_by": "user_2",
                "created_at": "2024-01-15T09:00:00Z",
                "status": "completed"
            }
        ]
    
    def _get_backups_data(self) -> List[Dict[str, Any]]:
        """Get backups data"""
        return [
            {
                "id": "backup_1",
                "name": "Full System Backup",
                "backup_type": "full",
                "created_by": "system",
                "created_at": "2024-01-15T02:00:00Z",
                "status": "completed",
                "file_size": 1024000
            }
        ]
    
    def save_search(self, name: str, query: SearchQuery) -> bool:
        """Save a search query for reuse"""
        self.saved_searches[name] = query
        logger.info(f"Saved search query: {name}")
        return True
    
    def get_saved_search(self, name: str) -> Optional[SearchQuery]:
        """Get a saved search query"""
        return self.saved_searches.get(name)
    
    def list_saved_searches(self) -> List[str]:
        """List all saved search names"""
        return list(self.saved_searches.keys())
    
    def delete_saved_search(self, name: str) -> bool:
        """Delete a saved search"""
        if name in self.saved_searches:
            del self.saved_searches[name]
            logger.info(f"Deleted saved search: {name}")
            return True
        return False
    
    def get_search_suggestions(self, data_source: DataSource, partial_text: str) -> List[str]:
        """Get search suggestions based on partial text"""
        suggestions = []
        
        # Get searchable fields for the data source
        searchable_fields = self.searchable_fields.get(data_source, [])
        
        # Add field name suggestions
        for field in searchable_fields:
            if partial_text.lower() in field.lower():
                suggestions.append(field)
        
        # Add common search operators
        operators = ["equals", "contains", "starts_with", "greater_than", "less_than"]
        for op in operators:
            if partial_text.lower() in op:
                suggestions.append(op)
        
        return suggestions[:10]  # Limit to 10 suggestions
    
    def build_query_from_text(self, data_source: DataSource, query_text: str) -> SearchQuery:
        """Build a search query from natural language text"""
        query = SearchQuery(data_source=data_source)
        
        # Simple query parsing - this could be much more sophisticated
        if ":" in query_text:
            # Parse field:value pairs
            parts = query_text.split()
            for part in parts:
                if ":" in part:
                    field, value = part.split(":", 1)
                    filter_obj = SearchFilter(
                        field=field,
                        operator=SearchOperator.CONTAINS,
                        value=value
                    )
                    query.filters.append(filter_obj)
        else:
            # Use as text search
            query.text_search = query_text
            query.text_search_fields = self.searchable_fields.get(data_source, [])
        
        return query
    
    def get_search_statistics(self) -> Dict[str, Any]:
        """Get search usage statistics"""
        total_searches = len(self.search_history)
        saved_searches = len(self.saved_searches)
        
        # Count searches by data source
        source_counts = {}
        for query in self.search_history:
            source = query.data_source.value
            source_counts[source] = source_counts.get(source, 0) + 1
        
        return {
            "total_searches": total_searches,
            "saved_searches": saved_searches,
            "searches_by_source": source_counts,
            "registered_data_sources": len(self.data_sources)
        }

# Global search engine instance
search_engine = SearchEngine()

# Convenience functions
def search_users(filters: Optional[List[SearchFilter]] = None, 
                text_search: Optional[str] = None, limit: Optional[int] = None) -> SearchResult:
    """Search users with optional filters"""
    query = SearchQuery(
        data_source=DataSource.USERS,
        filters=filters or [],
        text_search=text_search,
        text_search_fields=["username", "email", "first_name", "last_name"],
        limit=limit
    )
    return search_engine.search(query)

def search_queries(user_id: Optional[str] = None, text_search: Optional[str] = None, 
                  limit: Optional[int] = None) -> SearchResult:
    """Search queries with optional user filter"""
    filters = []
    if user_id:
        filters.append(SearchFilter(field="user_id", operator=SearchOperator.EQUALS, value=user_id))
    
    query = SearchQuery(
        data_source=DataSource.QUERIES,
        filters=filters,
        text_search=text_search,
        text_search_fields=["user_input", "ai_response"],
        limit=limit
    )
    return search_engine.search(query)

# Manager class for API integration
class SearchFilterManager:
    """Manager class for search and filtering API integration"""
    
    def __init__(self):
        self.search_engine = search_engine
    
    def execute_advanced_search(self, search_config: Dict[str, Any], user_id: str):
        """Execute an advanced search from API request"""
        try:
            # Parse search configuration
            data_source = DataSource(search_config.get("data_source", "users"))
            
            # Parse filters
            filters = []
            if "filters" in search_config:
                for filter_config in search_config["filters"]:
                    filter_obj = SearchFilter(
                        field=filter_config["field"],
                        operator=SearchOperator(filter_config["operator"]),
                        value=filter_config["value"],
                        case_sensitive=filter_config.get("case_sensitive", False)
                    )
                    filters.append(filter_obj)
            
            # Parse sorting
            sort_criteria = []
            if "sorting" in search_config:
                for sort_config in search_config["sorting"]:
                    sort_obj = SortCriteria(
                        field=sort_config["field"],
                        direction=SortDirection(sort_config.get("direction", "asc"))
                    )
                    sort_criteria.append(sort_obj)
            
            # Create search query
            query = SearchQuery(
                data_source=data_source,
                filters=filters,
                sort_criteria=sort_criteria,
                text_search=search_config.get("text_search"),
                text_search_fields=search_config.get("text_search_fields", []),
                limit=search_config.get("limit"),
                offset=search_config.get("offset", 0),
                include_facets=search_config.get("include_facets", False),
                facet_fields=search_config.get("facet_fields", [])
            )
            
            # Execute search
            result = self.search_engine.search(query)
            
            return {
                "success": True,
                "data": result.data,
                "total_count": result.total_count,
                "filtered_count": result.filtered_count,
                "offset": result.offset,
                "limit": result.limit,
                "facets": [{"field": f.field, "values": f.values} for f in result.facets],
                "execution_time": result.execution_time
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_search_suggestions(self, data_source: str, partial_text: str):
        """Get search suggestions"""
        try:
            ds = DataSource(data_source)
            suggestions = self.search_engine.get_search_suggestions(ds, partial_text)
            return {
                "success": True,
                "suggestions": suggestions
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_search_history(self, user_id: str, limit: int = 20):
        """Get user's search history"""
        # For now, return recent searches from the engine
        # In a real implementation, this would be user-specific
        recent_searches = self.search_engine.search_history[-limit:]
        return {
            "success": True,
            "searches": [
                {
                    "data_source": query.data_source.value,
                    "text_search": query.text_search,
                    "filters_count": len(query.filters),
                    "timestamp": datetime.now(timezone.utc).isoformat()  # Would be actual timestamp
                }
                for query in recent_searches
            ]
        }
    
    def get_search_analytics(self):
        """Get search analytics"""
        stats = self.search_engine.get_search_statistics()
        return {
            "success": True,
            "analytics": stats
        }
    
    def save_search_filter(self, filter_name: str, filter_config: Dict[str, Any], user_id: str):
        """Save a custom search filter"""
        try:
            # Build query from config
            data_source = DataSource(filter_config.get("data_source", "users"))
            query = SearchQuery(data_source=data_source)
            
            # This would be saved to a user-specific store in a real implementation
            success = self.search_engine.save_search(f"{user_id}_{filter_name}", query)
            
            return {
                "success": success,
                "filter_id": f"{user_id}_{filter_name}",
                "message": "Filter saved successfully" if success else "Failed to save filter"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_custom_filters(self, user_id: str):
        """Get user's custom saved filters"""
        saved_searches = self.search_engine.list_saved_searches()
        user_filters = [s for s in saved_searches if s.startswith(f"{user_id}_")]
        
        return {
            "success": True,
            "filters": [
                {
                    "filter_id": filter_id,
                    "name": filter_id.split(f"{user_id}_", 1)[1],
                    "created_at": datetime.now(timezone.utc).isoformat()  # Would be actual timestamp
                }
                for filter_id in user_filters
            ]
        }
    
    def delete_search_filter(self, filter_id: str, user_id: str):
        """Delete a custom search filter"""
        # Verify user owns this filter
        if not filter_id.startswith(f"{user_id}_"):
            return {
                "success": False,
                "error": "Unauthorized"
            }
        
        success = self.search_engine.delete_saved_search(filter_id)
        return {
            "success": success,
            "message": "Filter deleted successfully" if success else "Filter not found"
        }

# Create the manager instance
search_filter_manager = SearchFilterManager()
