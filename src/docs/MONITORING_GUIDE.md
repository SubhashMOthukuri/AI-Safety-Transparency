# Enhanced Monitoring System Guide

## Overview

The Enhanced Monitoring System provides comprehensive real-time visibility into system performance, security posture, and user activity through customizable dashboards, intelligent alerting, and detailed metrics collection.

## Quick Start

### 1. Set Up Monitoring

```python
from monitoring.metrics_collector import metrics_collector
from monitoring.alerting import alert_manager

# Initialize monitoring
await metrics_collector.start_collection()
await alert_manager.initialize()
```

### 2. Create Your First Dashboard

```python
from monitoring.dashboard_manager import dashboard_manager

# Create a custom dashboard
dashboard = await dashboard_manager.create_dashboard(
    user_id="user_123",
    name="My System Dashboard",
    widgets=[
        {"type": "line_chart", "metric": "response_time"},
        {"type": "gauge", "metric": "cpu_usage"},
        {"type": "counter", "metric": "api_requests"}
    ]
)
```

### 3. Set Up Alerts

```python
# Create an alert rule
alert_rule = await alert_manager.create_rule(
    name="High Response Time",
    condition="response_time > 5000",
    severity="high",
    notification_channels=["email", "slack"]
)
```

## Dashboard Configuration

### Widget Types

#### Line Chart
```json
{
  "type": "line_chart",
  "title": "Response Time Trend",
  "metric": "response_time",
  "timeframe": "1h",
  "aggregation": "avg"
}
```

#### Gauge
```json
{
  "type": "gauge",
  "title": "CPU Usage",
  "metric": "cpu_usage",
  "min": 0,
  "max": 100,
  "thresholds": [
    {"value": 70, "color": "yellow"},
    {"value": 90, "color": "red"}
  ]
}
```

#### Counter
```json
{
  "type": "counter",
  "title": "Total API Requests",
  "metric": "api_requests_total",
  "format": "number"
}
```

#### Heatmap
```json
{
  "type": "heatmap",
  "title": "Request Distribution",
  "metric": "request_by_endpoint",
  "grouping": ["endpoint", "status_code"]
}
```

### Dashboard Layouts

#### Grid Layout
```json
{
  "layout": "grid",
  "columns": 3,
  "widgets": [
    {"id": "widget1", "position": {"row": 1, "col": 1, "span": 1}},
    {"id": "widget2", "position": {"row": 1, "col": 2, "span": 2}},
    {"id": "widget3", "position": {"row": 2, "col": 1, "span": 3}}
  ]
}
```

## Metrics Collection

### System Metrics

The system automatically collects the following metrics:

#### Performance Metrics
- `cpu_usage`: CPU utilization percentage
- `memory_usage`: Memory utilization percentage
- `disk_usage`: Disk utilization percentage
- `network_io`: Network I/O bytes per second

#### Application Metrics
- `response_time`: API response time in milliseconds
- `request_rate`: Requests per second
- `error_rate`: Error percentage
- `active_users`: Number of active users

#### Security Metrics
- `failed_logins`: Failed login attempts
- `threat_events`: Security threat events
- `api_key_usage`: API key usage statistics
- `2fa_activations`: 2FA activation events

### Custom Metrics

#### Recording Custom Metrics

```python
from monitoring.metrics_collector import metrics_collector

# Record a counter metric
metrics_collector.record_metric(
    name="custom_event_count",
    value=1,
    tags={"event_type": "user_signup", "source": "web"}
)

# Record a gauge metric
metrics_collector.record_metric(
    name="queue_length",
    value=42,
    metric_type="gauge"
)

# Record a histogram metric
metrics_collector.record_metric(
    name="processing_duration",
    value=1.5,
    metric_type="histogram",
    tags={"operation": "data_export"}
)
```

#### Querying Metrics

```python
# Query metrics for a time range
data = await metrics_collector.query_metrics(
    metric_name="response_time",
    start_time=datetime.now() - timedelta(hours=1),
    end_time=datetime.now(),
    aggregation="avg",
    group_by=["endpoint"]
)

# Get current metric value
current_value = await metrics_collector.get_current_value("cpu_usage")

# Get metric statistics
stats = await metrics_collector.get_metric_stats(
    metric_name="response_time",
    timeframe="24h"
)
```

## Alerting System

### Alert Rules

#### Simple Threshold Alert
```python
rule = {
    "name": "High Error Rate",
    "condition": "error_rate > 5.0",
    "severity": "high",
    "evaluation_interval": "1m",
    "for_duration": "5m"
}
```

#### Complex Condition Alert
```python
rule = {
    "name": "System Overload",
    "condition": "cpu_usage > 80 AND memory_usage > 90",
    "severity": "critical",
    "evaluation_interval": "30s",
    "for_duration": "2m"
}
```

#### Rate-based Alert
```python
rule = {
    "name": "Request Spike",
    "condition": "rate(api_requests[5m]) > 1000",
    "severity": "medium",
    "evaluation_interval": "1m",
    "for_duration": "3m"
}
```

### Notification Channels

#### Email Notifications
```python
email_channel = {
    "type": "email",
    "name": "DevOps Team",
    "config": {
        "recipients": ["devops@company.com"],
        "template": "alert_template",
        "subject": "Alert: {{alert.name}}"
    }
}
```

#### Slack Notifications
```python
slack_channel = {
    "type": "slack",
    "name": "Alerts Channel",
    "config": {
        "webhook_url": "https://hooks.slack.com/...",
        "channel": "#alerts",
        "username": "Monitoring Bot"
    }
}
```

#### Webhook Notifications
```python
webhook_channel = {
    "type": "webhook",
    "name": "External System",
    "config": {
        "url": "https://api.external-system.com/alerts",
        "method": "POST",
        "headers": {"Authorization": "Bearer token"}
    }
}
```

### Escalation Policies

```python
escalation_policy = {
    "name": "Critical Alerts",
    "levels": [
        {
            "level": 1,
            "delay": "0m",
            "channels": ["slack_devops"]
        },
        {
            "level": 2,
            "delay": "15m",
            "channels": ["email_oncall", "sms_manager"]
        },
        {
            "level": 3,
            "delay": "30m",
            "channels": ["email_management"]
        }
    ]
}
```

## Performance Benchmarking

### Load Testing

#### Basic Load Test
```python
from monitoring.benchmarking import load_tester

# Run a simple load test
test_result = await load_tester.run_test(
    name="API Load Test",
    target_url="http://localhost:8000/ask",
    concurrent_users=50,
    duration="5m",
    request_rate="10/s"
)
```

#### Complex Load Test Scenario
```python
scenario = {
    "name": "Mixed Workload Test",
    "phases": [
        {
            "name": "ramp_up",
            "duration": "2m",
            "users": {"start": 1, "end": 100},
            "endpoints": [
                {"path": "/ask", "weight": 70},
                {"path": "/dashboard", "weight": 30}
            ]
        },
        {
            "name": "steady_state",
            "duration": "10m",
            "users": 100,
            "endpoints": [
                {"path": "/ask", "weight": 80},
                {"path": "/dashboard", "weight": 20}
            ]
        },
        {
            "name": "spike",
            "duration": "1m",
            "users": 500,
            "endpoints": [
                {"path": "/ask", "weight": 100}
            ]
        }
    ]
}

test_result = await load_tester.run_scenario(scenario)
```

### Performance Analysis

#### Response Time Analysis
```python
# Analyze response time percentiles
analysis = await load_tester.analyze_response_times(test_result.id)
print(f"P50: {analysis.p50}ms")
print(f"P95: {analysis.p95}ms")
print(f"P99: {analysis.p99}ms")
```

#### Throughput Analysis
```python
# Analyze throughput over time
throughput = await load_tester.analyze_throughput(test_result.id)
print(f"Peak RPS: {throughput.peak_rps}")
print(f"Average RPS: {throughput.avg_rps}")
```

#### Resource Utilization
```python
# Correlate performance with resource usage
correlation = await load_tester.analyze_resource_correlation(
    test_result.id,
    metrics=["cpu_usage", "memory_usage", "response_time"]
)
```

## Real-time Monitoring

### WebSocket Connections

```javascript
// Frontend WebSocket connection for real-time updates
const ws = new WebSocket('ws://localhost:8000/monitoring/real-time');

ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    
    switch(data.type) {
        case 'metric_update':
            updateDashboardWidget(data.widget_id, data.value);
            break;
        case 'alert':
            showAlert(data.alert);
            break;
        case 'system_event':
            logSystemEvent(data.event);
            break;
    }
};
```

### Server-Sent Events

```python
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

@app.get("/monitoring/events")
async def stream_events():
    async def event_generator():
        async for event in metrics_collector.stream_events():
            yield f"data: {json.dumps(event)}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/plain"
    )
```

## Troubleshooting

### Common Issues

#### 1. Metrics Not Appearing
- Check metric collection service status
- Verify metric name and tags
- Ensure proper permissions

#### 2. Dashboard Loading Slowly
- Optimize time range queries
- Reduce widget complexity
- Check database performance

#### 3. Alerts Not Firing
- Verify alert rule conditions
- Check evaluation intervals
- Validate notification channels

#### 4. High Memory Usage
- Review metric retention policies
- Optimize aggregation queries
- Consider metric sampling

### Debugging Commands

```bash
# Check monitoring service status
curl http://localhost:8000/monitoring/health

# View recent metrics
curl http://localhost:8000/monitoring/metrics/recent

# Test alert rules
curl -X POST http://localhost:8000/monitoring/alerts/test

# View system performance
curl http://localhost:8000/monitoring/system-metrics/current
```

## Best Practices

### Dashboard Design
1. **Focus on Key Metrics**: Display the most important metrics prominently
2. **Use Appropriate Visualizations**: Choose the right chart type for each metric
3. **Organize by Function**: Group related metrics together
4. **Keep It Simple**: Avoid cluttered dashboards

### Alert Configuration
1. **Set Meaningful Thresholds**: Use data-driven threshold values
2. **Avoid Alert Fatigue**: Don't over-alert on minor issues
3. **Use Escalation Policies**: Implement proper escalation chains
4. **Test Regularly**: Verify alert rules work as expected

### Performance Optimization
1. **Use Appropriate Retention**: Set metric retention based on needs
2. **Optimize Queries**: Use efficient aggregation and filtering
3. **Batch Operations**: Collect and process metrics in batches
4. **Monitor the Monitor**: Keep an eye on monitoring system performance

## Integration Examples

### Prometheus Integration
```python
from prometheus_client import Counter, Histogram, Gauge

# Create Prometheus metrics
request_count = Counter('api_requests_total', 'Total API requests')
response_time = Histogram('response_time_seconds', 'Response time')
active_users = Gauge('active_users', 'Number of active users')

# Update metrics
request_count.inc()
response_time.observe(0.5)
active_users.set(42)
```

### Grafana Integration
```json
{
  "dashboard": {
    "title": "Transparency System Monitoring",
    "panels": [
      {
        "title": "API Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "avg(response_time)",
            "legendFormat": "Average Response Time"
          }
        ]
      }
    ]
  }
}
```

### ELK Stack Integration
```python
import logging
from pythonjsonlogger import jsonlogger

# Configure structured logging
logHandler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter()
logHandler.setFormatter(formatter)
logger = logging.getLogger()
logger.addHandler(logHandler)

# Log structured data
logger.info("API request", extra={
    "endpoint": "/ask",
    "response_time": 150,
    "user_id": "user_123"
})
```
