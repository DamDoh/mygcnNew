# Search System Maintenance Guide

## Daily Maintenance Checklist

### 1. Health Checks (5 min)

```bash
# Run health check script
./scripts/check_search_health.sh

# Expected output:
# ✓ Typesense healthy (HTTP 200)
# ✓ Redis healthy (PONG)
# ✓ Indexer running (PID found)
# ✓ Cache hit rate: 72%
# ✓ Avg response time: 87ms
```

**If any check fails**:
- Typesense down → restart container, check logs
- Redis down → restart, check memory usage
- Indexer stopped → `python -m services.realtime_indexer &`

### 2. Error Rate Review (5 min)

```bash
# Check error rate in logs
tail -100 logs/gcn.log | grep "Search error" | wc -l

# Should be < 10 errors in last 100 lines
# If > 10, investigate:
#   - Look for specific error patterns
#   - Check Typesense connectivity
#   - Review recent deployments
```

### 3. Zero-Result Query Review (10 min)

```bash
# Access admin dashboard or query directly:
mongo gcn --eval '
  db.search_zero_results.find({
    date: ISODate("2025-04-26")
  }).sort({count: -1}).limit(20).pretty()
'

# Action items:
# - Queries with count > 5 → Consider adding content
# - Typos → Add to synonym list
# - Ambiguous → Improve result ranking
```

---

## Weekly Maintenance

### 1. Performance Analysis (30 min)

**Metrics to Review**:
```bash
# 1. Query latency distribution
mongo gcn --eval '
  db.search_audit_log.aggregate([
    {$match: {date: {$gte: "2025-04-20"}}},
    {$group: {
      _id: null,
      avg_time: {$avg: "$response_time_ms"},
      p95: {$percentile: {input: "$response_time_ms", p: [0.95]}},
      p99: {$percentile: {input: "$response_time_ms", p: [0.99]}}
    }}
  ])
'

# 2. Cache hit rate
redis-cli info stats | grep keyspace_hits
# Should be > 70%

# 3. Top queries
mongo gcn --eval '
  db.search_audit_log.aggregate([
    {$match: {date: {$gte: "2025-04-20"}}},
    {$group: {_id: "$query", count: {$sum: 1}}},
    {$sort: {count: -1}},
    {$limit: 20}
  ])
'
```

**Actions**:
- If P99 > 500ms → Review slow queries, add indexes
- If cache hit < 60% → Increase TTL or cache more queries
- If error rate > 1% → Check Typesense logs

### 2. Content Gap Analysis (20 min)

Review zero-result queries from past week:
```bash
# Export to CSV for analysis
mongo gcn --quiet --eval '
  db.search_zero_results.find({
    date: {$gte: "2025-04-20", $lte: "2025-04-26"}
  }).sort({count: -1}).toArray()
' > zero_results_week.json
```

**Common patterns**:
- Misspellings → Add to synonym/typo tolerance
- Missing content → Create requested solutions/events
- Alternative terms → Update field weights

### 3. Index Health Check (15 min)

```bash
# Check Typesense collection sizes
curl -H "X-TYPESENSE-API-KEY: key" \
  http://typesense:8108/collections

# Expected output:
# users: 15,234 docs
# solutions: 8,421 docs
# events: 1,234 docs
# ...

# Verify document counts match MongoDB
mongo gcn --eval 'db.users.countDocuments({deleted_at: {$exists: false}})'
# Should match Typesense count (within 10)
```

**If counts differ significantly**:
- Run incremental reindex for that collection
- Check indexer logs for errors
- Verify visibility filters match

---

## Monthly Maintenance

### 1. Full Reindex (1-2 hours, during low traffic)

**Schedule**: First Sunday of month, 2 AM UTC

```bash
# 1. Notify users (maintenance window)
# 2. Stop real-time indexer
pkill -f realtime_indexer

# 3. Run full reindex
python -m jobs.search_indexer --incremental=False

# 4. Verify counts
# 5. Restart real-time indexer
python -m services.realtime_indexer &

# 6. Clear cache (optional)
redis-cli FLUSHDB
```

**Monitoring during reindex**:
- Watch logs: `tail -f logs/indexer.log`
- Verify no errors
- Check Typesense document counts incrementing

### 2. Audit Log Cleanup (10 min)

```python
# Archive and delete logs older than 90 days
from datetime import datetime, timedelta
from core.database import db

cutoff = datetime.utcnow() - timedelta(days=90)

# Archive to S3 (optional)
old_logs = await db.search_audit_log.find({
    'timestamp': {'$lt': cutoff}
}).to_list(None)

# Upload to S3...
# Then delete
await db.search_audit_log.delete_many({
    'timestamp': {'$lt': cutoff}
})

await db.search_zero_results.delete_many({
    'timestamp': {'$lt': cutoff}
})
```

### 3. Synonym Dictionary Update (30 min)

**Process**:
1. Analyze top 100 zero-result queries
2. Identify common synonyms/alternate spellings
3. Update `services/search_fuzzy.py`:
```python
SYNONYMS = {
    'create': ['build', 'make', 'develop', 'design', 'implement'],
    'help': ['assist', 'support', 'aid', 'guide'],
    # Add new synonyms
    'network': ['connect', 'link', 'engage'],  # NEW
}
```
4. Restart search service (no reindex needed)

### 4. Field Weight Tuning (1 hour)

**Based on click-through data**:
```python
# Analyze which results users click
pipeline = [
    {$match: {
        'target_type': {'$in': ['solution', 'user', 'event']},
        'action': 'click',
        'timestamp': {'$gte': '2025-03-01'}
    }},
    {$group: {
        '_id': '$target_type',
        'clicks': {$sum: 1},
        'unique_users': {$addToSet: '$user_id'}
    }}
]

# If users click more on "title" matches → increase title weight
# If users click more on "tags" → increase tags weight
```

**Update weights in `search_service.py`**:
```python
'solutions': {
    'fields': [
        {'name': 'title', 'type': 'string', 'weight': 12},  # was 10
        {'name': 'tags', 'type': 'string[]', 'weight': 9},  # was 8
    ]
}
```

### 5. Capacity Planning Review (30 min)

**Check growth trends**:
```bash
# Document counts by collection
mongo gcn --eval '
  db.users.countDocuments({})
  db.solutions.countDocuments({})
  db.events.countDocuments({})
  # ... etc
'

# Compare to last month
# Calculate growth rate: (current - last_month) / last_month * 100

# If growth > 20% → Plan to add Typesense node
```

**Storage forecast**:
- Each document ~1KB average
- 1M docs ≈ 1GB raw, ~5GB with indexes
- Plan 6 months ahead

---

## Quarterly Maintenance

### 1. Security Audit (2 hours)

**Review**:
- Search query logs for injection attempts
- Unusual query patterns (potential data scraping)
- RBAC permission changes
- Audit log access (who viewed analytics)

**Actions**:
- Rotate TYPESENSE_API_KEY if compromised
- Review and update rate limits
- Audit admin access to search analytics
- Check for SQL/NoSQL injection patterns in logs

### 2. Performance Stress Test (1 hour)

**Tool**: `k6` or `locust`

```javascript
// stress_test.js
import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  stages: [
    { duration: '2m', target: 100 },  // Ramp up to 100 users
    { duration: '5m', target: 100 },  // Stay at 100
    { duration: '2m', target: 0 },    // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],  // 95% < 500ms
    'http_req_failed': ['rate<0.01'],  // < 1% errors
  },
};

export default function () {
  let res = http.get('http://localhost:8000/api/search/fast?q=test&page=1');
  check(res, { 'status was 200': (r) => r.status == 200 });
  sleep(1);
}
```

Run: `k6 run stress_test.js`

**Pass criteria**:
- P95 latency < 500ms
- Error rate < 1%
- No memory leaks

### 3. Disaster Recovery Drill (2 hours)

**Scenario**: Typesense node failure

**Procedure**:
1. Stop one Typesense node: `docker stop typesense-0`
2. Verify cluster still serves requests
3. Check logs for replica failover
4. Restore node: `docker start typesense-0`
5. Verify rebalancing completes

**Document**:
- Time to recovery
- Any data loss?
- User impact (should be none)

---

## Emergency Procedures

### Typesense Down

**Symptoms**:
- Search returns 503 errors
- Circuit breaker open in logs
- `/search/fast` fails

**Immediate Action**:
1. Circuit breaker triggers → falls back to MongoDB (slower)
2. Check Typesense container: `docker logs typesense`
3. Restart if needed: `docker restart typesense`
4. If restart fails → scale up new node

**If MongoDB fallback also failing**:
- Check MongoDB connectivity
- Verify disk space
- Restart backend service

### Indexer Stuck

**Symptoms**:
- New content not appearing in search
- Indexing lag > 5 minutes
- Change stream errors in logs

**Recovery**:
```bash
# 1. Check indexer status
ps aux | grep realtime_indexer

# 2. If running but stuck, check logs
tail -50 logs/gcn.log | grep -A5 "ChangeStreamError"

# 3. Common fix: restart indexer
pkill -f realtime_indexer
# Clear stuck resume token (optional)
mongo gcn --eval "db.search_indexer_state.deleteMany({})"
# Restart
python -m services.realtime_indexer &
```

### Cache Corruption

**Symptoms**:
- Inconsistent results
- Stale data appearing
- High error rate for specific queries

**Fix**:
```bash
# Flush Redis cache
redis-cli FLUSHDB

# Restart search service to rebuild cache
docker-compose restart backend
```

### High Memory Usage (Typesense)

**Symptoms**:
- Typesense OOM kills
- Slow queries
- Cache miss rate > 50%

**Solution**:
1. Increase Typesense RAM limit
2. Reduce `SEARCH_CACHE_TTL` (smaller cache)
3. Add more Typesense nodes (sharding)
4. Reduce `max_candidates` in query params

---

## Log Rotation

**Configure logrotate** (`/etc/logrotate.d/gcn-search`):
```
/var/log/gcn/search.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 gcn gcn
    postrotate
        docker exec gcn-backend kill -HUP 1
    endscript
}
```

**Audit log TTL** (MongoDB):
```javascript
// Automatic cleanup via TTL index
db.search_audit_log.createIndex(
  {"timestamp": 1},
  {expireAfterSeconds: 7776000}  // 90 days
)
```

---

## Monitoring Dashboard (Grafana)

**Key Panels**:
1. Search QPS (queries per second)
2. P50/P95/P99 latency
3. Cache hit rate
4. Typesense memory/CPU
5. Indexing lag (seconds)
6. Zero-result rate
7. Error rate by endpoint

**Sample Prometheus metrics** (add to backend):
```python
from prometheus_client import Counter, Histogram, Gauge

SEARCH_REQUESTS = Counter('search_requests_total', 'Total search requests', ['endpoint'])
SEARCH_DURATION = Histogram('search_duration_seconds', 'Search latency', ['endpoint'])
CACHE_HITS = Counter('cache_hits_total', 'Cache hits')
CACHE_MISSES = Counter('cache_misses_total', 'Cache misses')
TYPESENSE_ERRORS = Counter('typesense_errors_total', 'Typesense errors')
INDEXER_LAG = Gauge('indexer_lag_seconds', 'Indexing lag in seconds')
```

---

## Backup Schedule

| Component | Frequency | Retention | Location |
|-----------|-----------|-----------|----------|
| Typesense data | Daily | 30 days | S3 bucket |
| Audit logs | Daily | 90 days | S3 (cold storage) |
| Config files | On change | Unlimited | Git repo |
| Synonym dictionary | On change | Unlimited | Git repo |

**Backup script** (`scripts/backup_search.sh`):
```bash
#!/bin/bash
BACKUP_DIR=/backups/search/$(date +%Y%m%d)
mkdir -p $BACKUP_DIR

# Typesense
docker exec typesense tar -czf /tmp/typesense-backup.tar.gz /data
docker cp typesense:/tmp/typesense-backup.tar.gz $BACKUP_DIR/

# Audit logs (last 30 days)
mongoexport --db=gcn --collection=search_audit_log \
  --query='{"timestamp": {"$gte": {"$date": "-30 days"}}}' \
  --out=$BACKUP_DIR/audit-30d.json

# Upload to S3
aws s3 sync $BACKUP_DIR s3://gcn-backups/search/$(date +%Y%m%d)/
```

---

## Support Contacts

- **On-call Engineer**: #gcn-search-pagerduty
- **Slack Channel**: #gcn-search
- **Runbook**: https://runbooks.gcnplatform.com/search
- **Escalation**: Engineering Manager → VP Engineering

---

*Last Updated: 2025-04-27*
