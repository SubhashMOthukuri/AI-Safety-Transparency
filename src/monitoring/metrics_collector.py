#!/usr/bin/env python3
"""
Real-time Metrics Collection System
Collects, aggregates, and provides metrics for monitoring dashboards
"""

import time
import json
import asyncio
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from collections import defaultdict, deque
from enum import Enum
import threading
import statistics
import psutil
import logging

logger = logging.getLogger(__name__)

class MetricType(Enum):
    """Types of metrics that can be collected"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"
    RATE = "rate"

@dataclass
class MetricPoint:
    """Single metric data point"""
    name: str
    value: float
    timestamp: datetime
    tags: Dict[str, str] = field(default_factory=dict)
    metric_type: MetricType = MetricType.GAUGE

@dataclass
class MetricSeries:
    """Time series of metric points"""
    name: str
    metric_type: MetricType
    points: deque = field(default_factory=lambda: deque(maxlen=1000))
    tags: Dict[str, str] = field(default_factory=dict)
    
    def add_point(self, value: float, timestamp: Optional[datetime] = None, tags: Optional[Dict[str, str]] = None):
        """Add a new metric point"""
        if timestamp is None:
            timestamp = datetime.now(timezone.utc)
        
        point_tags = {**self.tags, **(tags or {})}
        point = MetricPoint(self.name, value, timestamp, point_tags, self.metric_type)
        self.points.append(point)
    
    def get_latest(self) -> Optional[MetricPoint]:
        """Get the latest metric point"""
        return self.points[-1] if self.points else None
    
    def get_range(self, start_time: datetime, end_time: datetime) -> List[MetricPoint]:
        """Get metric points within a time range"""
        return [p for p in self.points if start_time <= p.timestamp <= end_time]
    
    def aggregate(self, start_time: datetime, end_time: datetime, 
                 aggregation: str = "avg") -> Optional[float]:
        """Aggregate metric points within a time range"""
        points = self.get_range(start_time, end_time)
        if not points:
            return None
        
        values = [p.value for p in points]
        
        if aggregation == "avg":
            return statistics.mean(values)
        elif aggregation == "sum":
            return sum(values)
        elif aggregation == "min":
            return min(values)
        elif aggregation == "max":
            return max(values)
        elif aggregation == "median":
            return statistics.median(values)
        elif aggregation == "count":
            return len(values)
        else:
            return statistics.mean(values)

class MetricsCollector:
    """Central metrics collection system"""
    
    def __init__(self):
        self.metrics: Dict[str, MetricSeries] = {}
        self.running = False
        self.collection_interval = 10  # seconds
        self.system_metrics_enabled = True
        self._collection_thread = None
        self._custom_collectors: List[Callable] = []
        
        # Built-in metric names
        self.SYSTEM_METRICS = {
            "system.cpu.usage": MetricType.GAUGE,
            "system.memory.usage": MetricType.GAUGE,
            "system.memory.available": MetricType.GAUGE,
            "system.disk.usage": MetricType.GAUGE,
            "system.network.bytes_sent": MetricType.COUNTER,
            "system.network.bytes_recv": MetricType.COUNTER,
        }
        
        self.APP_METRICS = {
            "app.requests.total": MetricType.COUNTER,
            "app.requests.rate": MetricType.RATE,
            "app.response.time": MetricType.TIMER,
            "app.errors.total": MetricType.COUNTER,
            "app.security.threats": MetricType.COUNTER,
            "app.users.active": MetricType.GAUGE,
            "app.api_keys.active": MetricType.GAUGE,
            "app.2fa.enabled": MetricType.GAUGE,
        }
        
        # Initialize metric series
        for name, metric_type in {**self.SYSTEM_METRICS, **self.APP_METRICS}.items():
            self.metrics[name] = MetricSeries(name, metric_type)
    
    def start_collection(self):
        """Start background metric collection"""
        if self.running:
            return
        
        self.running = True
        self._collection_thread = threading.Thread(target=self._collection_loop, daemon=True)
        self._collection_thread.start()
        logger.info("Metrics collection started")
    
    def stop_collection(self):
        """Stop background metric collection"""
        self.running = False
        if self._collection_thread:
            self._collection_thread.join(timeout=5)
        logger.info("Metrics collection stopped")
    
    def _collection_loop(self):
        """Background collection loop"""
        while self.running:
            try:
                if self.system_metrics_enabled:
                    self._collect_system_metrics()
                
                # Run custom collectors
                for collector in self._custom_collectors:
                    try:
                        collector()
                    except Exception as e:
                        logger.error(f"Custom collector failed: {e}")
                
                time.sleep(self.collection_interval)
            except Exception as e:
                logger.error(f"Metrics collection error: {e}")
                time.sleep(self.collection_interval)
    
    def _collect_system_metrics(self):
        """Collect system-level metrics"""
        timestamp = datetime.now(timezone.utc)
        
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent()
            self.record("system.cpu.usage", cpu_percent, timestamp=timestamp)
            
            # Memory usage
            memory = psutil.virtual_memory()
            self.record("system.memory.usage", memory.percent, timestamp=timestamp)
            self.record("system.memory.available", memory.available, timestamp=timestamp)
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            self.record("system.disk.usage", disk_percent, timestamp=timestamp)
            
            # Network I/O
            network = psutil.net_io_counters()
            self.record("system.network.bytes_sent", network.bytes_sent, timestamp=timestamp)
            self.record("system.network.bytes_recv", network.bytes_recv, timestamp=timestamp)
            
        except Exception as e:
            logger.error(f"System metrics collection failed: {e}")
    
    def record(self, metric_name: str, value: float, timestamp: Optional[datetime] = None,
               tags: Optional[Dict[str, str]] = None):
        """Record a metric value"""
        if metric_name not in self.metrics:
            # Auto-create metric series
            self.metrics[metric_name] = MetricSeries(metric_name, MetricType.GAUGE)
        
        self.metrics[metric_name].add_point(value, timestamp, tags)
    
    def increment(self, metric_name: str, value: float = 1.0, 
                 tags: Optional[Dict[str, str]] = None):
        """Increment a counter metric"""
        if metric_name not in self.metrics:
            self.metrics[metric_name] = MetricSeries(metric_name, MetricType.COUNTER)
        
        # For counters, we add to the previous value
        latest = self.metrics[metric_name].get_latest()
        if latest:
            new_value = latest.value + value
        else:
            new_value = value
        
        self.record(metric_name, new_value, tags=tags)
    
    def timer(self, metric_name: str):
        """Context manager for timing operations"""
        return MetricTimer(self, metric_name)
    
    def add_custom_collector(self, collector_func: Callable):
        """Add a custom metric collector function"""
        self._custom_collectors.append(collector_func)
    
    def get_metric(self, metric_name: str) -> Optional[MetricSeries]:
        """Get a metric series by name"""
        return self.metrics.get(metric_name)
    
    def get_current_values(self) -> Dict[str, float]:
        """Get current values for all metrics"""
        current = {}
        for name, series in self.metrics.items():
            latest = series.get_latest()
            if latest:
                current[name] = latest.value
        return current
    
    def get_dashboard_data(self, time_window_minutes: int = 60) -> Dict[str, Any]:
        """Get formatted data for dashboard display"""
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(minutes=time_window_minutes)
        
        dashboard = {
            "timestamp": end_time.isoformat(),
            "time_window_minutes": time_window_minutes,
            "system": {},
            "application": {},
            "security": {},
            "performance": {}
        }
        
        # System metrics
        for metric_name in self.SYSTEM_METRICS:
            series = self.metrics.get(metric_name)
            if series:
                current = series.get_latest()
                avg_value = series.aggregate(start_time, end_time, "avg")
                max_value = series.aggregate(start_time, end_time, "max")
                
                dashboard["system"][metric_name.replace("system.", "")] = {
                    "current": current.value if current else None,
                    "average": avg_value,
                    "max": max_value,
                    "points": len(series.get_range(start_time, end_time))
                }
        
        # Application metrics
        app_metric_names = [name for name in self.metrics if name.startswith("app.")]
        for metric_name in app_metric_names:
            series = self.metrics.get(metric_name)
            if series:
                current = series.get_latest()
                
                if "security" in metric_name:
                    category = "security"
                elif "response" in metric_name or "requests" in metric_name:
                    category = "performance"
                else:
                    category = "application"
                
                dashboard[category][metric_name.replace("app.", "")] = {
                    "current": current.value if current else None,
                    "total": series.aggregate(start_time, end_time, "sum"),
                    "average": series.aggregate(start_time, end_time, "avg"),
                    "count": series.aggregate(start_time, end_time, "count")
                }
        
        return dashboard
    
    def get_time_series(self, metric_name: str, time_window_minutes: int = 60,
                       granularity_minutes: int = 1) -> List[Dict[str, Any]]:
        """Get time series data for a specific metric"""
        series = self.metrics.get(metric_name)
        if not series:
            return []
        
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(minutes=time_window_minutes)
        
        # Create time buckets
        buckets = []
        current_time = start_time
        granularity_delta = timedelta(minutes=granularity_minutes)
        
        while current_time < end_time:
            bucket_end = current_time + granularity_delta
            points = series.get_range(current_time, bucket_end)
            
            if points:
                values = [p.value for p in points]
                bucket_data = {
                    "timestamp": current_time.isoformat(),
                    "value": statistics.mean(values),
                    "min": min(values),
                    "max": max(values),
                    "count": len(values)
                }
            else:
                bucket_data = {
                    "timestamp": current_time.isoformat(),
                    "value": None,
                    "min": None,
                    "max": None,
                    "count": 0
                }
            
            buckets.append(bucket_data)
            current_time = bucket_end
        
        return buckets
    
    def export_metrics(self, format: str = "json") -> str:
        """Export all metrics in the specified format"""
        if format == "json":
            export_data = {
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "metrics": {}
            }
            
            for name, series in self.metrics.items():
                points_data = []
                for point in series.points:
                    points_data.append({
                        "timestamp": point.timestamp.isoformat(),
                        "value": point.value,
                        "tags": point.tags
                    })
                
                export_data["metrics"][name] = {
                    "type": series.metric_type.value,
                    "points": points_data
                }
            
            return json.dumps(export_data, indent=2)
        
        elif format == "prometheus":
            # Basic Prometheus format export
            lines = []
            for name, series in self.metrics.items():
                latest = series.get_latest()
                if latest:
                    # Convert metric name to Prometheus format
                    prom_name = name.replace(".", "_")
                    lines.append(f"# TYPE {prom_name} {series.metric_type.value}")
                    
                    if latest.tags:
                        tag_str = ",".join([f'{k}="{v}"' for k, v in latest.tags.items()])
                        lines.append(f"{prom_name}{{{tag_str}}} {latest.value}")
                    else:
                        lines.append(f"{prom_name} {latest.value}")
            
            return "\n".join(lines)
        
        else:
            raise ValueError(f"Unsupported export format: {format}")

class MetricTimer:
    """Context manager for timing operations"""
    
    def __init__(self, collector: MetricsCollector, metric_name: str, 
                 tags: Optional[Dict[str, str]] = None):
        self.collector = collector
        self.metric_name = metric_name
        self.tags = tags or {}
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.perf_counter()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time is not None:
            duration = time.perf_counter() - self.start_time
            self.collector.record(self.metric_name, duration, tags=self.tags)

# Global metrics collector instance
metrics_collector = MetricsCollector()

# Convenience functions
def record_metric(name: str, value: float, tags: Optional[Dict[str, str]] = None):
    """Record a metric value"""
    metrics_collector.record(name, value, tags=tags)

def increment_counter(name: str, value: float = 1.0, tags: Optional[Dict[str, str]] = None):
    """Increment a counter metric"""
    metrics_collector.increment(name, value, tags=tags)

def time_operation(name: str, tags: Optional[Dict[str, str]] = None):
    """Time an operation"""
    return metrics_collector.timer(name)

# Application-specific metric recorders
def record_request_metric(endpoint: str, method: str, status_code: int, duration: float):
    """Record request metrics"""
    tags = {"endpoint": endpoint, "method": method, "status": str(status_code)}
    
    increment_counter("app.requests.total", tags=tags)
    record_metric("app.response.time", duration, tags=tags)
    
    if status_code >= 400:
        increment_counter("app.errors.total", tags=tags)

def record_security_metric(threat_type: str, threat_level: str, blocked: bool):
    """Record security metrics"""
    tags = {"threat_type": threat_type, "threat_level": threat_level, "blocked": str(blocked)}
    
    increment_counter("app.security.threats", tags=tags)
    if blocked:
        increment_counter("app.security.blocked", tags=tags)

def record_user_metric(user_count: int, active_2fa: int, active_api_keys: int):
    """Record user-related metrics"""
    record_metric("app.users.active", user_count)
    record_metric("app.2fa.enabled", active_2fa)
    record_metric("app.api_keys.active", active_api_keys)
