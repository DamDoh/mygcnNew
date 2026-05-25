# Enterprise Search System - Deployment Guide

## Quick Start (Development)

### 1. Prerequisites
```bash
# Install dependencies
pip install -r backend/requirements.txt

# Install Typesense (local)
docker run -p 8108:8108 \
  -v $(pwd)/typesense-data:/data \
  -e TYPESENSE_API_KEY=gcn_typesense_key_2024 \
  typesense/typesense:27.0

# Start Redis
docker run -p 6379:6379 redis:7-alpine

# Start MongoDB (with replica set for change streams)
docker run -p 27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=password \
  mongo:6 --replSet rs0
```

### 2. Initialize Replica Set (MongoDB)
```javascript
// Connect to MongoDB
mongo --port 27017

// Initiate replica set
rs.initiate({
  _id: "rs0",
  members: [{ _id: 0, host: "localhost:27017" }]
})
```

### 3. Configure Environment
```bash
cp .env.example .env
# Edit .env:
# TYPESENSE_API_KEY=your_key
# TYPESENSE_HOST=localhost
# MONGO_URL=mongodb://localhost:27017
# DB_NAME=gcn_dev
```

### 4. Run Initial Index
```bash
cd backend
python -m jobs.search_indexer
```

### 5. Start Services
```bash
# Start real-time indexer (in separate terminal)
python -m services.realtime_indexer

# Start FastAPI server
uvicorn server:app --reload --port 8000
```

---

## Production Deployment

### Docker Compose (Recommended)

Create `docker-compose.search.yml`:

```yaml
version: '3.8'

services:
  # Typesense Cluster
  typesense:
    image: typesense/typesense:27.0
    restart: unless-stopped
    command: >
      --data-dir /data
      --api-key ${TYPESENSE_API_KEY}
      --listen-port 8108
      --http2
      --nodes 3
    volumes:
      - typesense-data:/data
    environment:
      - TYPESENSE_API_KEY=${TYPESENSE_API_KEY}
    networks:
      - gcn-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8108/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    deploy:
      replicas: 3
      update_config:
        parallelism: 1
        delay: 10s
        order: start-first
      restart_policy:
        condition: on-failure

  # Redis for caching
  redis:
    image: redis:7-alpine
    restart: unless-stopped
    command: redis-server --appendonly yes --maxmemory 2gb --maxmemory-policy allkeys-lru
    volumes:
      - redis-data:/data
    networks:
      - gcn-network
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s

  # Search Indexer Service
  search-indexer:
    build: ./backend
    command: python -m services.realtime_indexer
    environment:
      - MONGO_URL=mongodb://mongo:27017
      - DB_NAME=gcn_prod
      - TYPESENSE_HOST=typesense
      - TYPESENSE_PORT=8108
      - TYPESENSE_API_KEY=${TYPESENSE_API_KEY}
      - REDIS_URL=redis://redis:6379
    depends_on:
      mongo:
        condition: service_healthy
      typesense:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - gcn-network
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '1.0'
          memory: 1G

  # Backend API (existing service, ensure search routes loaded)
  backend:
    # ... existing config ...
    environment:
      - TYPESENSE_HOST=typesense
      - TYPESENSE_PORT=8108
      - TYPESENSE_API_KEY=${TYPESENSE_API_KEY}
      - REDIS_URL=redis://redis:6379
    depends_on:
      - typesense
      - redis
      - search-indexer

volumes:
  typesense-data:
  redis-data:

networks:
  gcn-network:
    driver: bridge
```

### Kubernetes Deployment

**typesense-statefulset.yaml**:
```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: typesense
spec:
  serviceName: typesense
  replicas: 3
  selector:
    matchLabels:
      app: typesense
  template:
    metadata:
      labels:
        app: typesense
    spec:
      containers:
      - name: typesense
        image: typesense/typesense:27.0
        ports:
        - containerPort: 8108
        env:
        - name: TYPESENSE_API_KEY
          valueFrom:
            secretKeyRef:
              name: typesense-secret
              key: api-key
        - name: TYPESENSE_DATA_DIR
          value: /data
        volumeMounts:
        - name: data
          mountPath: /data
        resources:
          requests:
            memory: "4Gi"
            cpu: "2"
          limits:
            memory: "8Gi"
            cpu: "4"
        livenessProbe:
          httpGet:
            path: /health
            port: 8108
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8108
          initialDelaySeconds: 5
          periodSeconds: 5
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: [ "ReadWriteOnce" ]
      storageClassName: fast-ssd
      resources:
        requests:
          storage: 100Gi
```

---

## Configuration Reference

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `TYPESENSE_API_KEY` | (required) | Secret key for Typesense API |
| `TYPESENSE_HOST` | typesense | Typesense hostname |
| `TYPESENSE_PORT` | 8108 | Typesense port |
| `TYPESENSE_PROTOCOL` | http | http or https |
| `TYPESENSE_NODES` | (single) | Comma-separated nodes for cluster |
| `SEARCH_CACHE_TTL` | 300 | Redis cache TTL in seconds |
| `SEARCH_MAX_RESULTS` | 50 | Max results per page |
| `SEARCH_TYPO_TOKENS_THRESHOLD` | 2 | Allowed typos per token |
| `SEARCH_PERSONALIZATION_ENABLED` | true | Enable/disable personalization |
| `SEARCH_RBAC_ENABLED` | true | Enable/disable RBAC filtering |
| `SEARCH_AUDIT_ENABLED` | true | Enable/disable audit logging |
| `SEARCH_AUDIT_RETENTION_DAYS` | 90 | Audit log retention |

### Typesense Configuration

**config.yaml** (optional):
```yaml
api_key: "gcn_typesense_key_2024"
listen_pt: 0.0.00
listen_port: 8108
data_dir: /data
api_key_readonly: "gcn_readonly_key_2024"

# Performance tuning
max_parallelization: 4
max_replicas: 2
default_max_parallelization: 2

# Query tuning
max_query_length: 1000
max_extra_synonyms: 10
max_candidates: 10000

# Logging
log_level: info
```

---

## Health Checks

### Endpoints

**Search Health**:
```bash
GET /api/search/health
# Returns: {"status": "healthy", "typesense": "up", "cache": "up"}
```

**Typesense Health**:
```bash
curl http://typesense:8108/health
# Returns: {"status":"ok","version":"27.0"}
```

**Redis Health**:
```bash
redis-cli ping
# Returns: PONG
```

**MongoDB Health**:
```bash
db.adminCommand('ping')
# Returns: {ok: 1}
```

### Monitoring Script

```bash
#!/bin/bash
# check_search_health.sh

check_typesense() {
  response=$(curl -s http://typesense:8108/health)
  if echo "$response" | grep -q '"status":"ok"'; then
    echo "✓ Typesense healthy"
    return 0
  else
    echo "✗ Typesense down"
    return 1
  fi
}

check_redis() {
  if redis-cli ping > /dev/null; then
    echo "✓ Redis healthy"
    return 0
  else
    echo "✗ Redis down"
    return 1
  fi
}

check_indexer() {
  if pgrep -f "realtime_indexer" > /dev/null; then
    echo "✓ Indexer running"
    return 0
  else
    echo "✗ Indexer not running"
    return 1
  fi
}

check_typesense
check_redis
check_indexer
```

---

## Scaling Guide

### Vertical Scaling (Single Node)

**Increase Resources**:
- RAM: 8GB → 16GB (handles 2M+ docs)
- CPU: 2 cores → 4 cores (higher QPS)
- Disk: SSD NVMe for better I/O

**Typesense Config Tuning**:
```yaml
# Increase cache size (default 50% of RAM)
# Set via environment:
TYPESENSE_CACHE_SIZE=4GB

# Increase max parallel queries
max_parallelization: 8
```

### Horizontal Scaling (Cluster)

**Add Nodes**:
```bash
# docker-compose
services:
  typesense:
    deploy:
      replicas: 5  # Scale to 5 nodes
```

**Load Balancing**:
```nginx
upstream typesense {
  server typesense-0:8108;
  server typesense-1:8108;
  server typesense-2:8108;
}

server {
  location /search/ {
    proxy_pass http://typesense;
  }
}
```

---

## Backup & Restore

### Typesense Backup

```bash
# Backup all collections
docker exec typesense \
  curl -X POST "http://localhost:8108/diagnostics/dump" \
  -H "X-TYPESENSE-API-KEY: ${API_KEY}" \
  -o typesense-backup-$(date +%Y%m%d).json

# Or snapshot data directory
docker exec typesense tar -czf /backup/typesense-$(date +%Y%m%d).tar.gz /data
docker cp typesense:/backup/typesense-20240101.tar.gz .
```

### Restore from Backup

```bash
# Stop Typesense
docker stop typesense

# Restore data directory
docker cp typesense-backup.tar.gz typesense:/backup/
docker exec typesense tar -xzf /backup/typesense-backup.tar.gz -C /

# Or import from JSON dump
docker exec -i typesense \
  curl -X POST "http://localhost:8108/documents" \
  -H "X-TYPESENSE-API-KEY: ${API_KEY}" \
  -H "Content-Type: application/json" \
  -d @typesense-backup.json

docker start typesense
```

### Audit Log Archival

```python
# Archive old logs to S3/cold storage
import boto3
from datetime import datetime, timedelta

async def archive_old_logs():
    cutoff = datetime.utcnow() - timedelta(days=90)
    
    # Find logs older than 90 days
    old_logs = await db.search_audit_log.find({
        'timestamp': {'$lt': cutoff}
    }).to_list(None)
    
    # Upload to S3
    s3 = boto3.client('s3')
    s3.put_object(
        Bucket='gcn-search-logs-archive',
        Key=f'audit-{cutoff.strftime("%Y%m")}.json',
        Body=json.dumps(old_logs)
    )
    
    # Delete from DB
    await db.search_audit_log.delete_many({
        'timestamp': {'$lt': cutoff}
    })
```

---

## Rollback Procedure

### If New Version Breaks Search

1. **Immediate**: Switch to MongoDB fallback (automatic via circuit breaker)
2. **Rollback Typesense**: Restore from backup
```bash
docker-compose stop typesense
docker-compose rm -f typesense
docker-compose up -d typesense  # Uses previous image if not updated
```

3. **Rollback Code**:
```bash
git revert <commit-hash>
docker-compose restart backend
```

4. **Disable Real-time Indexer** (if issue is indexing):
```bash
docker-compose stop search-indexer
# Search continues with existing index
```

---

## Security Checklist

- [ ] Change default TYPESENSE_API_KEY
- [ ] Enable TLS for Typesense (production)
- [ ] Configure firewall rules (only allow app servers)
- [ ] Enable audit logging
- [ ] Set up log rotation
- [ ] Configure backup encryption
- [ ] Review RBAC permissions
- [ ] Enable rate limiting on search endpoints
- [ ] Set up intrusion detection (failed queries pattern)

---

## Performance Tuning Checklist

- [ ] Verify Redis cache hit rate > 70%
- [ ] Monitor Typesense memory usage (< 80%)
- [ ] Check indexing lag < 5 seconds
- [ ] Optimize slow queries (P99 < 300ms)
- [ ] Scale Typesense nodes if CPU > 70%
- [ ] Review and update synonyms monthly
- [ ] Archive old audit logs (>90 days)
- [ ] Rebuild Typesense index weekly (during low traffic)

---

*Last Updated: 2025-04-27*
