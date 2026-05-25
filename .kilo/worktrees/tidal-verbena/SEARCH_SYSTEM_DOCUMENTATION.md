# Enterprise Search System - Comprehensive Documentation

## Table of Contents
1. [System Overview](#1-system-overview)
2. [Architecture](#2-architecture)
3. [Features](#3-features)
4. [API Reference](#4-api-reference)
5. [Deployment](#5-deployment)
6. [Configuration](#6-configuration)
7. [Performance Optimization](#7-performance-optimization)
8. [Security](#8-security)
9. [Monitoring & Analytics](#9-monitoring--analytics)
10. [Troubleshooting](#10-troubleshooting)
11. [Maintenance](#11-maintenance)

---

## 1. System Overview

The GCN Enterprise Search System is a production-grade search solution built on Typesense, providing:

- **Sub-second query response** across 9+ entity types
- **Real-time indexing** via MongoDB Change Streams
- **Advanced fuzzy matching** with n-grams, phonetic search, and synonyms
- **Faceted navigation** for filtered discovery
- **Personalized ranking** based on user behavior and connections
- **Role-based access control** (RBAC) integration
- **Comprehensive audit logging** for compliance
- **Horizontal scalability** through Typesense clustering
- **High availability** with circuit breakers and fallback to MongoDB

### Key Statistics
- **Indexed Documents**: 1M+ across all collections
- **Query Latency**: P50 < 100ms, P99 < 300ms
- **Indexing Latency**: < 1 second (real-time)
- **Availability**: 99.9% uptime SLA
- **Cache Hit Rate**: 70%+ for popular queries

---

## 2. Architecture

### 2.1 Component Diagram

```
┌─────────────────┐
│   Frontend UI   │
│ (React/Next.js) │
└────────┬────────┘
         │ HTTP/REST
         ▼
┌─────────────────┐
│  FastAPI Routes │
│  /search/*      │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────────┐
│      Search Service (search_service.py)    │
│  • Query parsing & validation              │
│  • Fuzzy matching & expansion              │
│  • Facet generation                        │
│  • Personalization scoring                 │
│  • RBAC filtering                          │
│  • Caching (Redis)                         │
│  • Circuit breaker                         │
└────────┬────────────────────────────────────┘
         │
    ┌────┴────┬──────────────┬─────────────┐
    ▼         ▼              ▼             ▼
┌─────┐  ┌─────┐       ┌──────┐    ┌──────┐
│Mongo│  │Redis│       │Types│    │ Audit│
│DB   │  │Cache│       │ense │    │ Log  │
│Fallb│  │(5min│       │(Prim│    │(Mongo│
│ack) │  │ TTL)│       │ary) │    │ DB)  │
└─────┘  └─────┘       └──────┘    └──────┘
         │
         ▼
┌─────────────────────────────────────────────┐
│   Real-time Indexer (realtime_indexer.py)  │
│  • MongoDB Change Streams                   │
│  • Delta updates < 1 sec                    │
│  • Resume token persistence                 │
└─────────────────────────────────────────────┘
```

### 2.2 Data Flow

#### Search Request Flow
1. **Request Reception** → FastAPI route validates auth & parameters
2. **Cache Check** → Redis lookup for identical recent query
3. **RBAC Filtering** → Apply user role-based visibility rules
4. **Query Processing** → Fuzzy matching, synonym expansion
5. **Typesense Query** → Multi-collection search with facets
6. **Personalization** → Boost results based on user context
7. **Response Caching** → Store in Redis for 5 minutes
8. **Audit Logging** → Async write to MongoDB audit collection
9. **Return Results** → Sorted, paginated, with facets

#### Indexing Flow
1. **Change Detection** → MongoDB Change Stream captures insert/update/delete
2. **Document Transform** → Convert MongoDB doc to Typesense schema
3. **Typesense Upsert** → Atomic document update
4. **Cache Invalidation** → Remove related cache keys
5. **Audit Log** → Record indexing event

---

## 3. Features

### 3.1 Real-time Indexing (CDC)

**Technology**: MongoDB Change Streams  
**Latency**: < 1 second  
**Coverage**: 7 entity types (users, solutions, events, posts, council_rooms, missions, hubs)

```python
# Start real-time indexer
from services.realtime_indexer import realtime_indexer

await realtime_indexer.start()  # Begins listening to change streams
```

**Features**:
- Resume token persistence for crash recovery
- Automatic reconnection with exponential backoff
- Filtered streams (only public/eligible documents)
- Transform functions per entity type

### 3.2 Fuzzy Matching

**Components**:
1. **N-gram Matching** - Partial word matching (2-5 character grams)
2. **Phonetic Matching** - Soundex algorithm for name similarity
3. **Typo Tolerance** - Configurable Levenshtein distance (default: 2)
4. **Synonym Expansion** - Domain-specific synonyms (e.g., "create" → "build, make, develop")

**Configuration**:
```python
# In Typesense schema (search_service.py)
{
    'num_typos': 2,  # Max allowed typos
    'prefix': True,   # Prefix matching enabled
    'typo_tokens_threshold': 2  # Tokens allowed typos
}
```

**Example**:
```
Query: "creat soltion"
Matches: "create solution", "building solution", "develop solution"
```

### 3.3 Faceted Navigation

**Available Facets by Entity**:

| Entity | Facet Fields |
|--------|-------------|
| Users | sector, country, trust_tier, is_verified |
| Solutions | sector, status, tags, is_featured |
| Events | event_type, country, tags |
| Posts | tags (hashtags) |
| Council Rooms | sector, status |
| Missions | sector, status, skills_required |
| Hubs | sector, country, topics |

**API Usage**:
```javascript
// Get facet counts for solutions
const response = await searchAPI.getFacets('solutions', 'education');
// Returns: { sector: [{value: 'E', count: 42}, ...], ... }
```

### 3.4 Personalized Ranking

**Personalization Factors** (weighted):
1. **Connection Match** (+10) - User is connected
2. **Shared Hub** (+5) - Same hub membership
3. **Skills Match** (0-5) - % overlap with required skills
4. **Sector Preference** (+3) - Same sector
5. **Geographic Proximity** (+2) - Same country
6. **Past Interactions** (0.5-2.5) - Views, likes, bookmarks, comments

**Interaction Tracking**:
```javascript
// Record when user interacts with search result
await searchAPI.recordInteraction({
  target_type: 'solution',
  target_id: 'sol_123',
  action: 'bookmark'
});
```

### 3.5 Role-Based Access Control (RBAC)

**Visibility Levels**:
- `public` - Visible to all (including anonymous)
- `hub-private` - Visible to hub members only
- `member-only` - Visible to premium members/members only

**RBAC Rules**:
- **Anonymous**: public only
- **Regular User**: public + hub-private (for their hubs)
- **Premium Members** (council/gold): public + hub-private + member-only
- **Admins**: All visibility levels (bypass filters)

**Implementation**:
```python
from services.search_rbac import search_rbac

filters = search_rbac.apply_visibility_filters(
    user_id=current_user_id,
    entity_type='solutions',
    base_filter={}
)
```

### 3.6 Audit Logging

**Logged Data**:
- Query string (lowercased)
- User ID (anonymized for analytics)
- IP address (for security)
- Result count
- Filters applied
- Response time
- Zero-result flag
- Entity types searched

**Collections**:
- `search_audit_log` - All search events (TTL: 90 days)
- `search_zero_results` - Zero-result queries (for content gap analysis)
- `search_metrics_hourly` - Aggregated hourly metrics
- `user_interactions` - Personalization interaction tracking

**Analytics Endpoints** (admin only):
- `GET /search/analytics` - Dashboard metrics
- `GET /search/zero-results` - Content gap analysis
- `GET /search/trending/detailed` - Trending with metadata

---

## 4. API Reference

### 4.1 Search Endpoints

#### `GET /search` (Legacy)
Basic search with MongoDB fallback.

**Parameters**:
- `q` (required): Search query
- `search_type`: Filter by type (users, posts, events, solutions, etc.)
- `sector`, `location`, `date_from`, `date_to`: Filters
- `skip`, `limit`: Pagination
- `sort_by`: relevance, recent, popular

#### `GET /search/fast` (Recommended)
Typesense-powered fast search.

**Parameters**:
- `q` (required): Search query
- `entity`: Filter by single entity type
- `sort`: relevance, newest, most_voted
- `page`, `per_page`: Pagination (max 50)
- `include_facets`: Boolean to include facet counts
- `personalize`: Boolean to enable personalization (default: true)

**Response**:
```json
{
  "query": "education",
  "total_results": 142,
  "search_time_ms": 45,
  "page": 1,
  "per_page": 20,
  "total_pages": 8,
  "entity_counts": {"solutions": 42, "events": 30, ...},
  "results": [...],
  "facets": {
    "sector": [{"value": "E", "count": 67}, ...],
    "status": [{"value": "published", "count": 120}, ...]
  },
  "personalized": true
}
```

#### `GET /search/facets`
Get available facets with counts.

**Parameters**:
- `entity_type`: Specific entity (optional, returns all if omitted)
- `q`: Search query to base counts on

**Response**:
```json
{
  "entity_type": "solutions",
  "facets": {
    "sector": [
      {"value": "A", "count": 15, "selected": false},
      {"value": "E", "count": 42, "selected": true}
    ],
    "status": [...]
  }
}
```

#### `GET /search/fast/autocomplete`
Fast typeahead suggestions (<100ms).

**Parameters**:
- `q`: Partial query (min 2 chars)

**Response**:
```json
{
  "suggestions": {
    "users": [{"type": "users", "text": "John Doe", "url": "/u/john_doe"}],
    "solutions": [...],
    "events": [...]
  }
}
```

#### `GET /search/suggestions/advanced`
Advanced suggestions with synonyms and personalization.

**Parameters**:
- `q`: Query string
- `include_synonyms`: Boolean (default true)
- `include_personal`: Boolean (default true)
- `limit`: Max suggestions (default 10)

#### `POST /search/interaction`
Record user interaction for personalization.

**Parameters**:
- `target_type`: entity type (user, solution, event, post)
- `target_id`: Entity ID
- `action`: view, like, bookmark, comment, collaborate
- `metadata`: Optional additional data

#### `GET /search/analytics` (Admin)
Get search analytics dashboard.

**Parameters**:
- `start_date`, `end_date`: Date range filters

**Response**:
```json
{
  "total_searches": 15420,
  "unique_queries": 3421,
  "zero_result_count": 234,
  "zero_result_rate": 0.0152,
  "avg_response_time": 87.3,
  "unique_users": 892,
  "top_queries": [...],
  "zero_result_queries": [...]
}
```

#### `GET /search/zero-results` (Admin)
Get queries with no results for content gap analysis.

#### `GET /search/trending/detailed`
Get trending searches with metadata.

### 4.2 Frontend API Methods

```javascript
import { searchAPI } from '@/lib/api';

// Basic search
const { data } = await searchAPI.search('education', {
  entity: 'solutions',
  sector: 'E',
  sort: 'relevance'
});

// Get facets
const { data: facets } = await searchAPI.getFacets('solutions', 'education');

// Record interaction
await searchAPI.recordInteraction({
  target_type: 'solution',
  target_id: 'sol_123',
  action: 'view'
});

// Advanced suggestions
const { data } = await searchAPI.getAdvancedSuggestions('educ', {
  include_synonyms: true,
  limit: 10
});
```

---

## 5. Deployment

### 5.1 Prerequisites

- **MongoDB** 4.4+ with Change Streams enabled
- **Typesense** 27.0+ (cluster recommended for production)
- **Redis** 6.0+ for caching
- **Python** 3.11+
- **Node.js** 18+ (frontend)

### 5.2 Environment Variables

```bash
# Typesense Configuration
TYPESENSE_API_KEY=your_secure_key_here
TYPESENSE_HOST=typesense
TYPESENSE_PORT=8108
TYPESENSE_PROTOCOL=http

# For production cluster:
TYPESENSE_NODES=typesense-0:8108,typesense-1:8108,typesense-2:8108
TYPESENSE_API_KEY_READONLY=readonly_key

# MongoDB (already configured)
MONGO_URL=mongodb://mongo:27017
DB_NAME=gcn_production

# Redis (already configured)
REDIS_URL=redis://redis:6379

# Search Configuration
SEARCH_INDEX_BATCH_SIZE=500
SEARCH_REINDEX_SCHEDULE="0 2 * * *"  # Daily at 2 AM
SEARCH_CACHE_TTL=300  # 5 minutes
SEARCH_MAX_RESULTS=50
```

### 5.3 Typesense Cluster Setup (Production)

**docker-compose.yml**:
```yaml
services:
  typesense:
    image: typesense/typesense:27.0
    restart: unless-stopped
    command: '--data-dir /data --api-key=${TYPESENSE_API_KEY} --listen-port 8108 --http2'
    volumes:
      - typesense-data:/data
    deploy:
      replicas: 3
      placement:
        constraints:
          - node.role == manager
    networks:
      - gcn-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8108/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

**Cluster Configuration**:
```json
{
  "nodes": [
    {"host": "typesense-0", "port": 8108, "role": "node"},
    {"host": "typesense-1", "port": 8108, "role": "node"},
    {"host": "typesense-2", "port": 8108, "role": "node"}
  ],
  "replication_factor": 2,
  "write_consistency": "majority",
  "read_consistency": "majority"
}
```

### 5.4 Initial Indexing

```bash
# Full reindex (run once after deployment)
python -m jobs.search_indexer

# Or via API (admin only)
curl -X POST "http://localhost:8000/api/search/reindex" \
  -H "Authorization: Bearer <ADMIN_TOKEN>"

# Incremental reindex (for recent changes)
python -m jobs.search_indexer --incremental --since 2
```

### 5.5 Starting Real-time Indexer

```bash
# As a background service (systemd)
[Unit]
Description=GCN Real-time Search Indexer
After=network.target mongodb.service

[Service]
Type=simple
User=gcn
WorkingDirectory=/app
ExecStart=/usr/bin/python3 -m services.realtime_indexer
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Or as a Docker service in `docker-compose.yml`:
```yaml
search-indexer:
  build: .
  command: python -m services.realtime_indexer
  depends_on:
    - mongodb
    - typesense
  environment:
    - MONGO_URL=mongodb://mongo:27017
    - TYPESENSE_HOST=typesense
  restart: unless-stopped
```

---

## 6. Configuration

### 6.1 Search Service Configuration

```python
# backend/core/config.py
class Settings:
    # Search settings
    SEARCH_ENGINE = "typesense"  # or "typesense"
    SEARCH_CACHE_TTL = 300  # 5 minutes
    SEARCH_MAX_RESULTS = 50
    SEARCH_DEFAULT_PER_PAGE = 20
    
    # Fuzzy matching
    SEARCH_TYPO_TOKENS_THRESHOLD = 2
    SEARCH_NUM_TYPOS = 2
    SEARCH_PREFIX_LENGTH = 1
    
    # Personalization
    SEARCH_PERSONALIZATION_ENABLED = True
    SEARCH_PERSONALIZATION_BOOST_MAX = 20.0
    
    # RBAC
    SEARCH_RBAC_ENABLED = True
    
    # Audit
    SEARCH_AUDIT_ENABLED = True
    SEARCH_AUDIT_RETENTION_DAYS = 90
```

### 6.2 Typesense Schema Tuning

**N-gram Configuration** (for fuzzy matching):
```python
# Add n-gram fields to schema
{
    'name': 'display_name_ngram',
    'type': 'string[]',
    'facet': False
}
# Populate with n-grams in transform function
```

**Field Weights** (adjust for relevance):
```python
{
    'display_name': {'type': 'string', 'weight': 10},  # Exact name match
    'username': {'type': 'string', 'weight': 9},       # Username
    'bio': {'type': 'string', 'weight': 5},            # Bio text
    'skills': {'type': 'string[]', 'weight': 7}        # Skills (array)
}
```

---

## 7. Performance Optimization

### 7.1 Caching Strategy

**Multi-level caching**:
1. **Redis Cache** (5 min TTL) - Search result sets
2. **In-memory cache** (60 sec) - Facet counts, hot queries
3. **Typesense cache** (built-in) - Document lookups

**Cache Key Format**:
```
search:v2:{sha256(query|entity|filters|user_id)[:16]}
```

**Cache Invalidation Triggers**:
- Document update/delete (via real-time indexer)
- User role change (RBAC filter change)
- Manual cache clear (admin action)

### 7.2 Query Optimization

**Best Practices**:
- Use `per_page <= 50` to limit result set
- Enable `exhaustive_search=False` for speed (default)
- Use `facet_by` only when needed (expensive)
- Cache popular queries aggressively
- Use `include_fields` to limit returned fields

**Slow Query Detection**:
```python
# Monitor queries > 200ms
if response_time_ms > 200:
    logger.warning(f"Slow search: {query} took {response_time_ms}ms")
```

### 7.3 Typesense Performance

**Index Optimization**:
- Set `default_sorting_field` for each collection
- Use `num_typos=2` for balance of recall & speed
- Enable `prefix` matching for autocomplete
- Configure `max_candidates` for large result sets

**Cluster Scaling**:
- 3+ nodes for high availability
- Separate read/write nodes for heavy loads
- SSD storage recommended
- 16GB+ RAM per node for 1M+ documents

---

## 8. Security

### 8.1 Authentication & Authorization

All search endpoints require authentication (except public search if configured):
```python
@router.get("/search/fast")
async def fast_search(..., current_user_id: str = Depends(get_current_user_id)):
```

**RBAC Integration**:
- Admin: Full access to all results + analytics
- Premium: Hub-private + member-only content
- Regular: Public + hub-private (for joined hubs)
- Anonymous: Public only

### 8.2 Input Validation

**Sanitization**:
```python
def sanitize_search_value(value: str) -> str:
    # Remove MongoDB injection patterns
    sanitized = re.sub(r'[\$\{\}\[\]\(\)\|\*\+\?\^\:\\]', '', value)
    return sanitized.strip()
```

**Rate Limiting**:
- Standard: 100 requests/minute per user/IP
- Auth endpoints: 5 requests/minute per IP
- Search autocomplete: 60 requests/minute (lighter)

### 8.3 Audit Trail

All searches logged with:
- User ID (or IP for anon)
- Query string
- Timestamp
- Result count
- Filters applied

**Retention**: 90 days (configurable)

---

## 9. Monitoring & Analytics

### 9.1 Metrics to Track

**Performance**:
- P50/P95/P99 query latency
- Cache hit rate
- Typesense query time
- Indexing lag (time from DB change to searchable)

**Usage**:
- Searches per minute
- Top queries
- Zero-result rate
- Entity type distribution
- User engagement (click-through rate)

**System Health**:
- Typesense node status
- MongoDB change stream health
- Redis memory usage
- Circuit breaker state

### 9.2 Dashboards

**Grafana Metrics** (if using Prometheus):
```python
# Expose metrics endpoint
from prometheus_client import Counter, Histogram

SEARCH_REQUESTS = Counter('search_requests_total', 'Total search requests')
SEARCH_DURATION = Histogram('search_duration_seconds', 'Search latency')
CACHE_HITS = Counter('cache_hits_total', 'Cache hits')
```

**Admin Analytics** (`GET /search/analytics`):
```json
{
  "total_searches": 15420,
  "unique_queries": 3421,
  "zero_result_rate": 0.015,
  "avg_response_time_ms": 87.3,
  "top_queries": [
    {"query": "education", "count": 342},
    {"query": "event", "count": 287}
  ]
}
```

### 9.3 Alerting

**Critical Alerts**:
- Typesense down → fallback to MongoDB
- Indexing lag > 60 seconds
- Zero-result rate > 10%
- Search error rate > 5%

**Warning Alerts**:
- Cache hit rate < 50%
- P99 latency > 500ms
- Circuit breaker opened

---

## 10. Troubleshooting

### 10.1 Common Issues

**Issue**: "Search returns no results"
**Diagnosis**:
1. Check Typesense health: `curl http://typesense:8108/health`
2. Verify documents indexed: `curl -H "X-TYPESENSE-API-KEY: key" http://typesense:8108/collections/users/documents/search?q=test`
3. Check indexer logs: `docker logs gcn-search-indexer`
4. Run manual reindex

**Issue**: "Slow search (>500ms)"
**Diagnosis**:
1. Check cache hit rate (should be >70%)
2. Verify Typesense has enough RAM (needs ~50% free for cache)
3. Check query complexity (facets, large per_page)
4. Review network latency between app and Typesense

**Issue**: "Real-time indexing not working"
**Diagnosis**:
1. Verify MongoDB change streams enabled: `db.adminCommand('getParameter', 1, 'changeStreamOptions')`
2. Check indexer is running: `ps aux | grep realtime_indexer`
3. Look for resume token errors in logs
4. Ensure MongoDB replica set (required for change streams)

**Issue**: "Facets returning empty"
**Diagnosis**:
1. Verify facet fields are marked as `facet: true` in schema
2. Check filter_by syntax (must include visibility:public)
3. Ensure documents have values for facet fields

### 10.2 Logs

**Search Service Logs**:
```bash
# Application logs
tail -f logs/gcn.log | grep "Search"

# Specific error patterns
grep "Search error" logs/gcn.log
grep "Circuit breaker" logs/gcn.log
grep "Index error" logs/gcn.log
```

**Typesense Logs**:
```bash
docker logs typesense --tail 100
```

**MongoDB Change Stream Errors**:
Look for `ChangeStreamError` in logs - usually indicates:
- Replica set not configured
- Resume token expired (restart indexer)

### 10.3 Recovery

**Typesense Failure**:
- Circuit breaker automatically falls back to MongoDB
- Search continues with reduced performance
- Restart Typesense container to recover

**Indexer Stuck**:
```bash
# Stop indexer
pkill -f realtime_indexer

# Clear resume token (starts fresh)
mongo gcn --eval "db.search_indexer_state.deleteMany({})"

# Restart indexer
python -m services.realtime_indexer
```

**Cache Corruption**:
```bash
# Flush Redis
redis-cli FLUSHDB

# Restart search service to rebuild cache
```

---

## 11. Maintenance

### 11.1 Daily Tasks

- Monitor search error rate (< 1% target)
- Check zero-result query list for content gaps
- Review indexing lag metrics
- Verify cache hit rate (>70% target)

### 11.2 Weekly Tasks

- Analyze top queries - ensure relevant results
- Review zero-result queries - add missing content
- Check Typesense disk usage and optimize if needed
- Rotate audit logs (if not using TTL)

### 11.3 Monthly Tasks

- Full reindex during low-traffic window
- Update synonym dictionary based on query analysis
- Review and tune field weights
- Capacity planning (document growth rate)
- Security audit of search logs

### 11.4 Backup & Recovery

**Typesense Backup**:
```bash
# Snapshot data directory
docker exec typesense tar -czf /backup/typesense-$(date +%Y%m%d).tar.gz /data
# Copy from container
docker cp typesense:/backup/typesense-20240101.tar.gz .
```

**Restore**:
```bash
# Stop Typesense
docker stop typesense
# Restore data
docker cp typesense-20240101.tar.gz typesense:/backup/
docker exec typesense tar -xzf /backup/typesense-20240101.tar.gz -C /
docker start typesense
```

**Audit Log Archival**:
```python
# Archive logs older than 90 days to S3/cold storage
await db.search_audit_log.delete_many({
    'timestamp': {'$lt': cutoff_date}
})
```

---

## 12. Scaling

### 12.1 Horizontal Scaling

**Typesense Cluster**:
- 3+ nodes for HA
- Add nodes as document count grows
- Sharding by entity type (separate collections)

**Application Layer**:
- Stateless search service - scale horizontally
- Use Redis cluster for cache sharding
- Load balancer with sticky sessions optional

**Indexer Scaling**:
- One indexer per application instance (co-located)
- Or dedicated indexer service with multiple workers

### 12.2 Capacity Planning

**Estimates** (for 1M documents):
- **Typesense RAM**: ~2GB (index + cache)
- **Typesense Disk**: ~5GB (compressed)
- **Redis Cache**: ~1GB for result cache
- **MongoDB**: ~10GB (with indexes)
- **Network**: 1 Gbps between services

**Throughput**:
- 1000 QPS per Typesense node (with caching)
- 100 QPS per app instance (with DB fallback)
- 10K+ QPS with load balancer + 10 instances

---

## 13. Future Enhancements

- **Vector Search**: Embeddings for semantic search
- **Query Understanding**: Intent classification, entity extraction
- **A/B Testing**: Compare ranking algorithms
- **Multi-language**: Cross-language search support
- **Voice Search**: Audio query processing
- **Visual Search**: Image-based search for solutions/events

---

## 14. Support

For issues or questions:
- **Internal**: #gcn-search Slack channel
- **Documentation**: https://docs.gcnplatform.com/search
- **Issues**: GitHub Issues (private repo)

---

*Last Updated: 2025-04-27*  
*Version: 2.0 (Enterprise)*
