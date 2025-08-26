# 🔌 API Reference

## Overview

The Transparency System provides a comprehensive REST API for AI ethics, user management, and security operations. All endpoints implement enterprise-grade security measures and comprehensive audit logging.

## Base URL

```
Development: http://localhost:8000
Production: https://api.your-domain.com
```

## Authentication

All protected endpoints require JWT authentication via Bearer token in the Authorization header:

```http
Authorization: Bearer <your-jwt-token>
```

## API Endpoints

### 🔐 Authentication

#### POST /auth/login
Authenticate user and receive JWT token.

**Request:**
```json
{
  "username": "user@example.com",
  "password": "secure_password"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "user": {
    "id": "user_123",
    "username": "user@example.com",
    "role": "user"
  }
}
```

#### POST /auth/logout
Invalidate JWT token and end session.

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "message": "Successfully logged out",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### 🤖 AI Operations

#### POST /ask
Process AI query with comprehensive safety checks.

**Request:**
```json
{
  "user_input": "What is machine learning?",
  "user_id": "user_123",
  "conversation_id": "conv_456",
  "gdpr_consent": true
}
```

**Response:**
```json
{
  "ai_response": "Machine learning is a subset of artificial intelligence...",
  "query_id": "query_789",
  "transparency_info": {
    "processing_time": 1.234,
    "model_used": "gpt-4",
    "confidence": 0.95,
    "timing_breakdown": {
      "security_check": 0.012,
      "ai_generation": 0.856,
      "bias_check": 0.234
    }
  },
  "security_info": {
    "blocked": false,
    "risk_level": "low",
    "security_score": 0.98
  }
}
```

#### POST /ask/admin
Admin-only AI endpoint with elevated privileges.

**Headers:** `Authorization: Bearer <admin-token>`

**Rate Limit:** 100 requests/minute

#### POST /ask/premium
Premium user AI endpoint.

**Rate Limit:** 50 requests/minute

#### POST /ask/anonymous
Anonymous user AI endpoint.

**Rate Limit:** 10 requests/minute

### 👥 User Management

#### GET /users/me
Get current user profile.

**Headers:** `Authorization: Bearer <token>`

#### GET /users
List users (admin only).

**Headers:** `Authorization: Bearer <admin-token>`

#### PUT /users/{user_id}/role
Update user role (admin only).

**Headers:** `Authorization: Bearer <admin-token>`

**Request:**
```json
{
  "new_role": "moderator"
}
```

### 🔍 System Information

#### GET /health
System health check.

**Response:**
```json
{
  "status": "healthy",
  "service": "transparency-ai",
  "version": {
    "api": "2.0.0",
    "schema": "1.2.0",
    "model": "gpt-4-0613"
  }
}
```

#### GET /rate-limits
Get rate limit information.

**Response:**
```json
{
  "rate_limits": {
    "/ask": "30/minute (default)",
    "/ask/admin": "100/minute (admin users)",
    "/ask/premium": "50/minute (premium users)",
    "/ask/anonymous": "10/minute (anonymous users)"
  }
}
```

### 🛡️ Admin Endpoints

#### GET /admin/system-status
Get system status (admin only).

#### GET /admin/security-audit
Get security audit information (admin only).

#### POST /admin/rotate-keys
Rotate security keys (admin only).

## Error Handling

### Standard Error Response
```json
{
  "detail": "Error description",
  "error_code": "ERROR_CODE",
  "timestamp": "2024-01-15T10:30:00Z",
  "request_id": "req_123"
}
```

### Common HTTP Status Codes

- **200** - Success
- **201** - Created
- **400** - Bad Request
- **401** - Unauthorized
- **403** - Forbidden
- **404** - Not Found
- **429** - Rate Limit Exceeded
- **500** - Internal Server Error

### Rate Limiting

When rate limits are exceeded:

```json
{
  "detail": "Rate limit exceeded",
  "retry_after": 60,
  "limit": "30/minute",
  "message": "Too many requests. Please try again later."
}
```

## Security Features

### Input Validation
- Maximum input length: 4000 characters
- Prompt injection detection
- PII detection and blocking
- Unsafe content filtering

### Output Safety
- Bias detection and mitigation
- Content moderation
- Safe alternative generation
- Decision reasoning logging

### Access Control
- Role-based permissions
- Resource-level access control
- Action-based authorization
- Comprehensive audit logging

## Rate Limiting

| Endpoint | Default | Admin | Premium | Anonymous |
|-----------|---------|-------|---------|-----------|
| `/ask` | 30/min | 100/min | 50/min | 10/min |
| `/auth/*` | 10/min | 50/min | 25/min | 5/min |
| `/users/*` | 60/min | 200/min | 100/min | 0/min |

## Data Models

### AskRequest
```python
class AskRequest(BaseModel):
    user_input: str
    user_id: str = None
    organization_id: str = None
    session_id: str = None
    conversation_id: str = None
    user_region: str = None
    gdpr_consent: bool = False
    data_retention_consent: bool = False
    purpose: str = "general_query"
    tags: list = []
    encryption_level: str = "AES-256"
    access_level: str = "standard"
```

### User
```python
class User(Base):
    id: str
    username: str
    email: str
    user_role: str
    organization_id: str
    created_at: datetime
    updated_at: datetime
```

## SDK Examples

### Python
```python
import requests

# Authenticate
response = requests.post("http://localhost:8000/auth/login", json={
    "username": "user@example.com",
    "password": "password"
})
token = response.json()["access_token"]

# Make AI request
headers = {"Authorization": f"Bearer {token}"}
response = requests.post("http://localhost:8000/ask", json={
    "user_input": "What is AI safety?",
    "gdpr_consent": True
}, headers=headers)

print(response.json()["ai_response"])
```

### JavaScript
```javascript
// Authenticate
const authResponse = await fetch('http://localhost:8000/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    username: 'user@example.com',
    password: 'password'
  })
});

const { access_token } = await authResponse.json();

// Make AI request
const aiResponse = await fetch('http://localhost:8000/ask', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${access_token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    user_input: 'What is AI safety?',
    gdpr_consent: true
  })
});

const result = await aiResponse.json();
console.log(result.ai_response);
```

## Testing

### Test Endpoints
- **GET /test/sample-users** - Create sample users
- **GET /test/login-subbu** - Test admin login
- **GET /test/login-ram** - Test user login

### Postman Collection
Import the Postman collection from `docs/api/postman_collection.json` for easy API testing.

## Support

For API support:
- **Documentation**: [docs.your-org.com/api](https://docs.your-org.com/api)
- **Issues**: [GitHub Issues](https://github.com/your-org/transparency-system/issues)
- **Email**: api-support@your-org.com
