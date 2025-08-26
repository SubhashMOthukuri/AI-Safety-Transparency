# 🚀 Deployment Guide

## Overview

This guide covers deploying the Transparency System to various environments, from local development to production cloud deployments.

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Load Balancer / WAF                      │
│  • Azure Application Gateway • Cloudflare • AWS ALB        │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                    API Gateway                              │
│  • Rate Limiting • Authentication • Request Routing        │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                    Application Layer                        │
│  • FastAPI Containers • Auto-scaling • Health Checks       │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                    Data Layer                               │
│  • PostgreSQL • Redis • Azure Key Vault                    │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                    Monitoring                               │
│  • Azure Monitor • Application Insights • Log Analytics    │
└─────────────────────────────────────────────────────────────┘
```

## 🎯 Deployment Options

### 1. **Local Development**
- **Purpose**: Development and testing
- **Resources**: Minimal (SQLite, local files)
- **Security**: Basic (development keys)

### 2. **Staging Environment**
- **Purpose**: Pre-production testing
- **Resources**: Medium (PostgreSQL, Redis)
- **Security**: Production-like (staging keys)

### 3. **Production Environment**
- **Purpose**: Live user traffic
- **Resources**: Full (PostgreSQL, Redis, monitoring)
- **Security**: Enterprise-grade (production keys)

## 🚀 Quick Start - Local Development

### Prerequisites
```bash
# Python 3.11+
python --version

# Virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r src/requirements.txt
```

### 1. Environment Setup
```bash
# Copy environment template
cp src/config/env.example .env

# Edit .env with your settings
nano .env
```

### 2. Database Setup
```bash
# Create SQLite database (development)
python -c "from src.database.database import engine, Base; Base.metadata.create_all(engine)"
```

### 3. Security Setup
```bash
# Generate security keys
python scripts/setup/setup_security.py

# Setup data security
python scripts/setup/setup_data_security.py
```

### 4. Create Admin User
```bash
python scripts/setup/create_admin_user.py
```

### 5. Run Application
```bash
# Development server
python src/api/main.py

# Or with uvicorn
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```

### 6. Verify Deployment
```bash
# Health check
curl http://localhost:8000/health

# API documentation
open http://localhost:8000/docs
```

## 🐳 Docker Deployment

### 1. Build Image
```bash
# Build Docker image
docker build -t transparency-system:latest .

# Tag for registry
docker tag transparency-system:latest your-registry.azurecr.io/transparency-system:latest
```

### 2. Run Container
```bash
# Run with environment variables
docker run -d \
  --name transparency-api \
  -p 8000:8000 \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  -e JWT_SECRET_KEY=$JWT_SECRET_KEY \
  -e DATABASE_URL=$DATABASE_URL \
  transparency-system:latest

# Or with docker-compose
docker-compose up -d
```

### 3. Docker Compose Example
```yaml
# docker-compose.yml
version: '3.8'
services:
  transparency-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - JWT_SECRET_KEY=${JWT_SECRET_KEY}
      - DATABASE_URL=${DATABASE_URL}
    depends_on:
      - postgres
      - redis
  
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: transparency
      POSTGRES_USER: transparency_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

## ☁️ Azure Deployment

### 1. Prerequisites
```bash
# Install Azure CLI
curl -sL https://aka.ms/InstallAzureCLI | bash

# Login to Azure
az login

# Set subscription
az account set --subscription "your-subscription-id"
```

### 2. Create Resource Group
```bash
# Create resource group
az group create \
  --name transparency-rg \
  --location "East US"

# Set as default
az config set defaults.group=transparency-rg
az config set defaults.location="East US"
```

### 3. Deploy Database
```bash
# Deploy PostgreSQL
az postgres flexible-server create \
  --name transparency-postgres \
  --admin-user transparency_admin \
  --admin-password "$POSTGRES_PASSWORD" \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32 \
  --version 15

# Create database
az postgres flexible-server db create \
  --server-name transparency-postgres \
  --database-name transparency
```

### 4. Deploy Redis Cache
```bash
# Deploy Redis
az redis create \
  --name transparency-redis \
  --resource-group transparency-rg \
  --location "East US" \
  --sku Basic \
  --vm-size C0
```

### 5. Deploy Key Vault
```bash
# Deploy Key Vault
az keyvault create \
  --name transparency-vault \
  --resource-group transparency-rg \
  --location "East US" \
  --sku standard

# Store secrets
az keyvault secret set \
  --vault-name transparency-vault \
  --name "openai-api-key" \
  --value "$OPENAI_API_KEY"

az keyvault secret set \
  --vault-name transparency-vault \
  --name "jwt-secret-key" \
  --value "$JWT_SECRET_KEY"
```

### 6. Deploy Container Instances
```bash
# Deploy API
az container create \
  --resource-group transparency-rg \
  --name transparency-api \
  --image your-registry.azurecr.io/transparency-system:latest \
  --ports 8000 \
  --environment-variables \
    OPENAI_API_KEY="$OPENAI_API_KEY" \
    JWT_SECRET_KEY="$JWT_SECRET_KEY" \
    DATABASE_URL="$DATABASE_URL" \
    REDIS_URL="$REDIS_URL" \
    KEY_VAULT_URL="https://transparency-vault.vault.azure.net/"
```

### 7. Deploy Application Gateway
```bash
# Create public IP
az network public-ip create \
  --name transparency-pip \
  --resource-group transparency-rg \
  --allocation-method Static \
  --sku Standard

# Create Application Gateway
az network application-gateway create \
  --name transparency-gateway \
  --resource-group transparency-rg \
  --location "East US" \
  --vnet-name transparency-vnet \
  --subnet appgw-subnet \
  --public-ip-address transparency-pip \
  --sku WAF_v2 \
  --capacity 2
```

## 🐙 Kubernetes Deployment

### 1. Prerequisites
```bash
# Install kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"

# Install Helm
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
```

### 2. Create Namespace
```bash
kubectl create namespace transparency
kubectl config set-context --current --namespace=transparency
```

### 3. Deploy Database
```bash
# Deploy PostgreSQL
helm repo add bitnami https://charts.bitnami.com/bitnami
helm install postgres bitnami/postgresql \
  --set postgresqlPassword=$POSTGRES_PASSWORD \
  --set postgresqlDatabase=transparency

# Deploy Redis
helm install redis bitnami/redis \
  --set auth.password=$REDIS_PASSWORD
```

### 4. Deploy Application
```bash
# Apply Kubernetes manifests
kubectl apply -f infrastructure/kubernetes/

# Check deployment status
kubectl get pods
kubectl get services
```

### 5. Kubernetes Manifests Example
```yaml
# infrastructure/kubernetes/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: transparency-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: transparency-api
  template:
    metadata:
      labels:
        app: transparency-api
    spec:
      containers:
      - name: transparency-api
        image: your-registry.azurecr.io/transparency-system:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: transparency-secrets
              key: openai-api-key
        - name: JWT_SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: transparency-secrets
              key: jwt-secret-key
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

## 🔧 Configuration Management

### Environment Variables
```bash
# Security
JWT_SECRET_KEY=your-secure-jwt-secret
ENCRYPTION_KEY=your-encryption-key
OPENAI_API_KEY=your-openai-api-key

# Database
DATABASE_URL=postgresql://user:pass@host:port/db
REDIS_URL=redis://host:port

# Server
ENVIRONMENT=production
SERVER_REGION=us-east-1
LOG_LEVEL=INFO

# Azure
AZURE_TENANT_ID=your-tenant-id
AZURE_CLIENT_ID=your-client-id
AZURE_CLIENT_SECRET=your-client-secret
KEY_VAULT_URL=https://your-vault.vault.azure.net/
```

### Configuration Files
```python
# src/config/settings.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./transparency.db"
    
    # Security
    jwt_secret_key: str
    encryption_key: str
    openai_api_key: str
    
    # Server
    environment: str = "development"
    server_region: str = "us-east-1"
    log_level: str = "INFO"
    
    # Azure
    azure_tenant_id: str = ""
    azure_client_id: str = ""
    azure_client_secret: str = ""
    key_vault_url: str = ""
    
    class Config:
        env_file = ".env"
```

## 📊 Monitoring & Observability

### Azure Monitor
```bash
# Enable monitoring
az monitor diagnostic-settings create \
  --resource-group transparency-rg \
  --resource transparency-api \
  --name transparency-monitoring \
  --logs '[{"category": "ContainerLogs", "enabled": true}]' \
  --metrics '[{"category": "AllMetrics", "enabled": true}]'
```

### Application Insights
```python
# Add to your FastAPI app
from opencensus.ext.azure.log_exporter import AzureLogHandler
from opencensus.ext.azure.metrics_exporter import AzureMetricsExporter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logger.addHandler(AzureLogHandler(
    connection_string='InstrumentationKey=your-key'
))
```

### Custom Metrics
```python
# Track custom metrics
from opencensus.ext.azure.metrics_exporter import AzureMetricsExporter

exporter = AzureMetricsExporter(
    connection_string='InstrumentationKey=your-key'
)

# Record metrics
exporter.export_metrics([
    {
        "name": "ai_requests_total",
        "value": 1,
        "tags": {"endpoint": "/ask", "status": "success"}
    }
])
```

## 🔒 Security Hardening

### Network Security
```bash
# Create virtual network
az network vnet create \
  --name transparency-vnet \
  --resource-group transparency-rg \
  --subnet-name default

# Create network security group
az network nsg create \
  --name transparency-nsg \
  --resource-group transparency-rg

# Add security rules
az network nsg rule create \
  --name allow-https \
  --nsg-name transparency-nsg \
  --priority 100 \
  --port 443 \
  --protocol Tcp \
  --access Allow
```

### TLS Configuration
```bash
# Upload SSL certificate
az keyvault certificate import \
  --vault-name transparency-vault \
  --name transparency-cert \
  --file-path ./certificate.pfx \
  --password $CERT_PASSWORD

# Configure TLS in Application Gateway
az network application-gateway ssl-cert create \
  --resource-group transparency-rg \
  --gateway-name transparency-gateway \
  --name transparency-cert \
  --key-vault-secret-id "https://transparency-vault.vault.azure.net/secrets/transparency-cert"
```

## 🚨 Disaster Recovery

### Backup Strategy
```bash
# Database backup
az postgres flexible-server backup create \
  --server-name transparency-postgres \
  --backup-name daily-backup-$(date +%Y%m%d)

# Configuration backup
az keyvault backup start \
  --vault-name transparency-vault \
  --storage-account-name transparencybackup \
  --blob-container-name vault-backups
```

### Recovery Procedures
```bash
# Restore database
az postgres flexible-server restore \
  --source-server transparency-postgres \
  --restore-time "2024-01-15T10:00:00Z" \
  --target-server transparency-postgres-restored

# Restore key vault
az keyvault restore \
  --vault-name transparency-vault-restored \
  --storage-account-name transparencybackup \
  --blob-container-name vault-backups \
  --backup-blob-name backup-blob-name
```

## 📈 Scaling

### Auto-scaling
```bash
# Enable auto-scaling for Container Instances
az container create \
  --resource-group transparency-rg \
  --name transparency-api-scaled \
  --image your-registry.azurecr.io/transparency-system:latest \
  --ports 8000 \
  --cpu 1 \
  --memory 2 \
  --restart-policy Always \
  --min-cpu 0.5 \
  --max-cpu 2 \
  --min-memory 1 \
  --max-memory 4
```

### Load Balancing
```bash
# Create load balancer
az network lb create \
  --name transparency-lb \
  --resource-group transparency-rg \
  --frontend-ip-name transparency-frontend \
  --backend-pool-name transparency-backend

# Add backend pool
az network lb address-pool create \
  --resource-group transparency-rg \
  --lb-name transparency-lb \
  --name transparency-backend
```

## 🔍 Troubleshooting

### Common Issues

#### 1. Database Connection Issues
```bash
# Check database connectivity
az postgres flexible-server show \
  --name transparency-postgres \
  --resource-group transparency-rg

# Test connection
psql "host=transparency-postgres.postgres.database.azure.com port=5432 dbname=transparency user=transparency_admin password=$POSTGRES_PASSWORD sslmode=require"
```

#### 2. Container Issues
```bash
# Check container logs
az container logs \
  --resource-group transparency-rg \
  --name transparency-api

# Check container status
az container show \
  --resource-group transparency-rg \
  --name transparency-api
```

#### 3. Network Issues
```bash
# Check network connectivity
az network nsg rule list \
  --resource-group transparency-rg \
  --nsg-name transparency-nsg

# Test connectivity
az network watcher test-connectivity \
  --resource-group transparency-rg \
  --source transparency-api \
  --destination transparency-postgres
```

### Debug Commands
```bash
# Check resource status
az resource list --resource-group transparency-rg --output table

# Check logs
az monitor activity-log list \
  --resource-group transparency-rg \
  --max-events 50

# Check metrics
az monitor metrics list \
  --resource transparency-api \
  --metric "CpuPercentage" \
  --interval PT1H
```

## 📚 Additional Resources

- [Azure Container Instances Documentation](https://docs.microsoft.com/en-us/azure/container-instances/)
- [Azure PostgreSQL Documentation](https://docs.microsoft.com/en-us/azure/postgresql/)
- [Azure Key Vault Documentation](https://docs.microsoft.com/en-us/azure/key-vault/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [FastAPI Deployment Guide](https://fastapi.tiangolo.com/deployment/)

## 🆘 Support

For deployment support:
- **Documentation**: [docs.your-org.com/deployment](https://docs.your-org.com/deployment)
- **Issues**: [GitHub Issues](https://github.com/your-org/transparency-system/issues)
- **Email**: deployment-support@your-org.com
