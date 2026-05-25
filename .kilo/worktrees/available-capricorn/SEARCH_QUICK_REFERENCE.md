# Enterprise Search - Quick Reference

## For Developers

### Quick Start Commands

```bash
# Start real-time indexer
python -m services.realtime_indexer

# Full reindex
python -m jobs.search_indexer

# Incremental reindex (last 2 hours)
python -m jobs.search_indexer --incremental

# Check Typesense health
curl http://localhost:8108/health

# Check Redis
redis-cli ping

# View search logs
tail -f logs/gcn.log | grep "Search"

# Clear search cache
redis-cli KEYS "search:*" | xargs redis-cli DEL
```

### API Quick Reference

#### Basic Search
```javascript
// Fast search with all features
const { data } = await searchAPI.search('education', {
  entity: 'solutions',
  sort: 'relevance',
  page: 1,
  per_page: 20,
  include_facets: true,  // Get facet counts
  personalize: true      // Apply personalization
});
```

#### Get Facets
```javascript
const { data } = await searchAPI.getFacets('solutions', 'education');
// Returns: { sector: [{value: 'E', count: 42}], status: [...] }
```

#### Record Interaction
```javascript
await searchAPI.recordInteraction({
  target_type: 'solution',
  target_id: 'sol_123',
  action: 'view'  // or 'like', 'bookmark', 'comment', 'collaborate'
});
```

#### Advanced Suggestions
```javascript
const { data } = await searchAPI.getAdvancedSuggestions('educ', {
  include_synonyms: true,
  include_personal: true,
  limit: 10
});
```

### Module Quick Import

```python
# Real-time indexing
from services.realtime_indexer import realtime_indexer
await realtime_indexer.start()

# Fuzzy matching
from services.search_fuzzy import FuzzyMatcher, SynonymExpander
ngrams = FuzzyMatcher.generate_ngrams("education")  # ['ed', 'duc', 'ucat', ...]
synonyms = SynonymExpander.expand("create")  # ['create', 'build', 'make', ...]

# Personalization
from services.search_personalization import personalization_engine
score = await personalization_engine.calculate_boost(document, user_context, user_id)

# RBAC
from services.search_rbac import search_rbac
filters = search_rbac.apply_visibility_filters(user_id, 'solutions', {})

# Audit
from services.search_audit import search_auditor
await search_auditor.log_search(query, user_id, result_count, filters)

# Facets
from services.search_facets import facet_manager
counts = await facet_manager.get_facet_counts('solutions', 'sector', query='education')
```

### Schema Field Reference

#### Users Collection
```python
{
    'id': 'string',
    'display_name': 'string (weight: 10)',
    'username': 'string (weight: 9)',
    'bio': 'string (weight: 5)',
    'skills': 'string[] (weight: 7, facet: true)',
    'country': 'string (weight: 3, facet: true)',
    'sector': 'string (weight: 4, facet: true)',
    'trust_tier': 'string (facet: true)',
    'is_verified': 'bool',
    'connections_count': 'int64',
    'user_rating': 'int64',  # NEW: for personalization
    'visibility': 'string (facet: true)'
}
```

#### Solutions Collection
```python
{
    'id': 'string',
    'title': 'string (weight: 10)',
    'excerpt': 'string (weight: 7)',
    'tags': 'string[] (weight: 8, facet: true)',
    'author_name': 'string (weight: 5)',
    'sector': 'string (facet: true)',
    'status': 'string (facet: true)',
    'vote_count': 'int64',
    'is_featured': 'bool',
    'visibility': 'string (facet: true)'
}
```

### Configuration Quick Set

```python
# backend/core/config.py
class Settings:
    # Search performance
    SEARCH_CACHE_TTL = 300  # 5 minutes
    SEARCH_MAX_RESULTS = 50
    SEARCH_DEFAULT_PER_PAGE = 20
    
    # Fuzzy matching
    SEARCH_TYPO_TOKENS_THRESHOLD = 2
    SEARCH_NUM_TYPOS = 2
    
    # Features
    SEARCH_PERSONALIZATION_ENABLED = True
    SEARCH_RBAC_ENABLED = True
    SEARCH_AUDIT_ENABLED = True
    
    # Retention
    SEARCH_AUDIT_RETENTION_DAYS = 90
```

### Environment Variables

```bash
# .env
TYPESENSE_API_KEY=your_secure_key_here
TYPESENSE_HOST=typesense
TYPESENSE_PORT=8108
TYPESENSE_PROTOCOL=http

# For cluster:
TYPESENSE_NODES=typesense-0:8108,typesense-1:8108

MONGO_URL=mongodb://mongo:27017
DB_NAME=gcn_production

REDIS_URL=redis://redis:6379

# Search config
SEARCH_CACHE_TTL=300
SEARCH_TYPO_TOKENS_THRESHOLD=2
```

### Common Tasks

#### Add New Synonym
```python
# backend/services/search_fuzzy.py
SYNONYMS = {
    'create': ['build', 'make', 'develop', 'design', 'implement'],
    # Add new:
    'innovate': ['invent', 'pioneer', 'breakthrough']  # NEW
}
```

#### Adjust Field Weights
```python
# backend/services/search_service.py - in _create_schemas()
'users': {
    'fields': [
        {'name': 'display_name', 'type': 'string', 'weight': 12},  # was 10
        {'name': 'bio', 'type': 'string', 'weight': 6},            # was 5
    ]
}
# Then reindex: python -m jobs.search_indexer
```

#### Add New Facet Field
```python
# 1. Add to schema (search_service.py)
{'name': 'new_field', 'type': 'string', 'facet': True}

# 2. Add to facet definitions (search_facets.py)
FACET_DEFINITIONS['users'].append({
    'field': 'new_field',
    'type': 'string',
    'label': 'New Field'
})

# 3. Reindex collection
python -m jobs.search_indexer --entity=users
```

#### View Search Analytics
```bash
# Via API (admin)
curl -H "Authorization: Bearer $ADMIN_TOKEN" \
  http://localhost:8000/api/search/analytics?start_date=2025-04-01

# Direct MongoDB query
mongo gcn --eval '
  db.search_audit_log.aggregate([
    {$group: {
      _id: null,
      total: {$sum: 1},
      avg_time: {$avg: "$response_time_ms"},
      zero_rate: {$avg: {$cond: ["$zero_result", 1, 0]}}
    }}
  ])
'
```

#### Clear Cache
```python
# Flush all search cache
import redis
r = redis.Redis()
for key in r.scan_iter(match="search:*"):
    r.delete(key)

# Or specific query
r.delete("search:v2:abc123")
```

#### Monitor Indexing Lag
```python
from datetime import datetime

# Check last indexed timestamp
last_indexed = await db.users.find_one(
    {'indexed_at': {'$exists': True}},
    sort=[('indexed_at', -1)]
)
last_time = last_indexed.get('indexed_at')

# Current time
now = int(datetime.utcnow().timestamp())

# Lag in seconds
lag = now - last_time
print(f"Indexing lag: {lag}s")
# Should be < 5s
```

### Debugging

#### Enable Debug Logging
```python
# In code
import logging
logging.getLogger('services.search').setLevel(logging.DEBUG)

# Or via environment
LOG_LEVEL=DEBUG
```

#### Profile Search Query
```python
import time
start = time.time()
results = await search_service.search(query, ...)
elapsed = time.time() - start
print(f"Search took {elapsed:.3f}s")
```

#### Check Typesense Query
```python
# Enable query logging in Typesense
# Add to typesense command:
--log-level debug

# Or check via API
curl -H "X-TYPESENSE-API-KEY: key" \
  "http://localhost:8108/debug?q=test"
```

### Testing

#### Unit Test Example
```python
import pytest
from services.search_fuzzy import FuzzyMatcher

def test_ngram_generation():
    result = FuzzyMatcher.generate_ngrams("test")
    assert "te" in result
    assert "es" in result
    assert "st" in result

def test_soundex():
    assert FuzzyMatcher.soundex("Smith") == "S530"
    assert FuzzyMatcher.soundex("Smythe") == "S530"  # Similar sound
```

#### Integration Test Example
```python
@pytest.mark.asyncio
async def test_search_with_facets():
    from services.search_service import search_service
    await search_service.initialize()
    
    results = await search_service.search(
        query="education",
        entities=['solutions'],
        include_facets=True
    )
    
    assert 'facets' in results
    assert 'sector' in results['facets']
```

---

## For Operations

### Health Check Endpoint
```bash
# Add to server.py
@app.get("/health/search")
async def search_health():
    return {
        "status": "healthy",
        "typesense": check_typesense(),
        "cache": check_redis(),
        "indexer": check_indexer()
    }
```

### Metrics to Monitor

| Metric | Target | Alert if |
|--------|--------|----------|
| Search P50 | < 100ms | > 150ms |
| Search P99 | < 300ms | > 500ms |
| Cache hit rate | > 70% | < 60% |
| Indexing lag | < 5s | > 30s |
| Error rate | < 1% | > 5% |
| Typesense memory | < 80% | > 90% |

### Log Patterns

```bash
# Search errors
grep "Search error" logs/gcn.log

# Slow queries
grep "took [0-9]\{4\}ms" logs/gcn.log

# Indexing issues
grep "Index error" logs/gcn.log
grep "ChangeStreamError" logs/gcn.log

# Circuit breaker
grep "Circuit breaker" logs/gcn.log
```

---

## For Frontend Developers

### Using New Features

#### 1. Display Facets
```jsx
const [facets, setFacets] = useState({});

useEffect(() => {
  if (query) {
    searchAPI.getFacets(selectedEntity, query).then(res => {
      setFacets(res.data.facets);
    });
  }
}, [query, selectedEntity]);

// Render facet filters
{Object.entries(facets).map(([field, values]) => (
  <div key={field}>
    <h4>{t(`search.facets.${field}`)}</h4>
    {values.map(v => (
      <label key={v.value}>
        <input
          type="checkbox"
          checked={v.selected}
          onChange={() => applyFilter(field, v.value)}
        />
        {v.value} ({v.count})
      </label>
    ))}
  </div>
))}
```

#### 2. Track Interactions
```jsx
// When user clicks a result
const handleResultClick = (result) => {
  // Navigate
  navigate(result.url);
  
  // Track for personalization
  searchAPI.recordInteraction({
    target_type: result.type,
    target_id: result.id,
    action: 'click'
  });
};
```

#### 3. Use Advanced Suggestions
```jsx
const [suggestions, setSuggestions] = useState([]);

useEffect(() => {
  if (query.length >= 2) {
    searchAPI.getAdvancedSuggestions(query, {
      include_synonyms: true,
      include_personal: true,
      limit: 8
    }).then(res => {
      setSuggestions(res.data.suggestions);
    });
  }
}, [query]);
```

---

## Performance Tips

### For Backend
1. **Keep per_page ≤ 50** - Larger pages slow down
2. **Cache aggressively** - 5 min TTL for popular queries
3. **Use facets sparingly** - Each facet adds ~50ms
4. **Avoid exhaustive_search** - Use only when needed
5. **Monitor circuit breaker** - Opens on repeated failures

### For Frontend
1. **Debounce search input** - 300ms delay prevents excessive calls
2. **Cache results locally** - Use React Query or SWR
3. **Lazy load facets** - Only fetch when needed
4. **Virtualize long lists** - For 1000+ results
5. **Prefetch on hover** - Speed up navigation

---

## Common Issues & Fixes

| Issue | Cause | Fix |
|-------|-------|-----|
| No results | Index stale | Run `python -m jobs.search_indexer --incremental` |
| Slow search | Cache disabled | Check Redis connection |
| Facets empty | Field not faceted | Add `facet: true` to schema, reindex |
| Personalization not working | No interaction history | Track interactions via API |
| RBAC filtering wrong | User roles not loaded | Ensure auth middleware runs |
| Zero results high | Content missing | Review zero-result queries, add content |

---

## Support Resources

- **Full Documentation**: `SEARCH_SYSTEM_DOCUMENTATION.md`
- **Deployment Guide**: `SEARCH_DEPLOYMENT_GUIDE.md`
- **Maintenance**: `SEARCH_MAINTENANCE_GUIDE.md`
- **User Guide**: `SEARCH_USER_GUIDE.md`
- **Implementation Report**: `ENTERPRISE_SEARCH_IMPLEMENTATION_REPORT.md`

---

*Quick Reference v2.0 - Last Updated: 2025-04-27*
