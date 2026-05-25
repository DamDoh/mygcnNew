# OFFLINE MODE - DEPLOYMENT GUIDE

## Quick Start

### 1. Backend Deployment

```bash
# Verify syntax
cd /app && python -m py_compile backend/server.py
python -m py_compile backend/routes/offline_sync.py

# The offline_sync.py route is auto-loaded via server.py
# No additional configuration needed
```

### 2. Frontend Deployment

```bash
cd /app/frontend
npm run build
# Output: build/ directory (ready to serve)
```

### 3. Service Worker Update

The service worker will auto-update on next visit:
- Version changed: v4 → v5
- Old caches auto-deleted on activate
- `skipWaiting()` ensures immediate update

---

## API Reference

### POST /api/offline/sync

Synchronize offline actions to the server.

**Request:**
```json
{
  "actions": [
    {
      "id": 1,
      "type": "profile_update",
      "endpoint": "/api/profile",
      "method": "PUT",
      "data": {
        "updates": { "bio": "New bio" },
        "baseVersion": 0
      },
      "metadata": {},
      "priority": "normal",
      "retryCount": 0,
      "maxRetries": 3,
      "status": "pending",
      "createdAt": "2026-05-05T00:00:00.000Z",
      "updatedAt": "2026-05-05T00:00:00.000Z",
      "idempotencyKey": "gcn:user123:profile_update:1234567890:abc123"
    }
  ],
  "clientId": "optional-client-id",
  "deviceId": "optional-device-id",
  "lastSyncAt": "optional-last-sync-timestamp"
}
```

**Response:**
```json
{
  "success": true,
  "results": [
    {
      "id": 1,
      "serverId": "server-generated-id",
      "actionType": "profile_update",
      "endpoint": "/api/profile",
      "status": "success",
      "message": "Profile updated",
      "error": null,
      "retryable": true,
      "serverData": {
        "newVersion": 1,
        "updatedProfile": { "bio": "New bio" }
      },
      "processedAt": "2026-05-05T00:00:01.000Z"
    }
  ],
  "synced": 1,
  "failed": 0,
  "duplicates": 0,
  "conflicts": 0,
  "serverTime": "2026-05-05T00:00:01.000Z",
  "serverVersion": "2.1.0"
}
```

**Status Values:**
- `success` - Action processed successfully
- `duplicate` - Already processed (idempotency)
- `conflict` - Version mismatch (see serverData)
- `failed` - Permanent failure (check error)

**Authentication:** Cookie-based (httpOnly) via `credentials: 'include'`

---

### GET /api/offline/status

Get offline sync status for the current user.

**Response:**
```json
{
  "userId": "user123",
  "lastSyncAt": "2026-05-05T00:00:00.000Z",
  "serverTime": "2026-05-05T00:00:01.000Z",
  "supportedActions": [
    "event_rsvp",
    "profile_update",
    "post_create",
    "post_like",
    "comment_create",
    "connection_request",
    "ticket_register"
  ]
}
```

---

## Supported Action Types

| Type | Endpoint | Method | Description |
|------|----------|--------|-------------|
| `event_rsvp` | `/api/payments/checkout/session` | POST | Create event registration |
| `profile_update` | `/api/profile` | PUT | Update user profile |
| `post_create` | `/api/feed` | POST | Create feed post |
| `post_like` | `/api/feed/{id}/like` | POST | Like a post |
| `comment_create` | `/api/comments` | POST | Create comment |
| `connection_request` | `/api/connections/request` | POST | Send connection request |
| `ticket_register` | `/api/payments/checkout/session` | POST | Register for event (same as event_rsvp) |

---

## Frontend Integration

### Queueing an Action

```javascript
import { offlineQueue, ACTION_TYPES } from './lib/offlineQueue';

// Queue a profile update
await offlineQueue.queueAction({
  type: ACTION_TYPES.PROFILE_UPDATE,
  endpoint: '/api/profile',
  method: 'PUT',
  data: {
    updates: { bio: 'New bio' },
    baseVersion: currentVersion
  },
  priority: 'normal',
  maxRetries: 3
});

// Auto-syncs if online, queues if offline
```

### Manual Sync Trigger

```javascript
// Force sync all pending actions
await offlineQueue.syncAll();
```

### Get Queue Stats

```javascript
const stats = await offlineQueue.getStats();
// Returns: {
//   total: number,
//   pending: number,
//   completed: number,
//   failed: number,
//   isOnline: boolean,
//   syncInProgress: boolean,
//   priorityBreakdown: { high, normal, low }
// }
```

### Listen for Events

```javascript
const unsubscribe = offlineQueue.addListener((event, data) => {
  if (event === 'syncStart') {
    console.log('Sync started');
  }
  if (event === 'syncComplete') {
    console.log(`Synced ${data.synced}, failed ${data.failed}`);
  }
  if (event === 'added') {
    console.log('Action added:', data);
  }
});

// Cleanup
unsubscribe();
```

---

## Offline Analytics

```javascript
import { analyticsEnhanced } from './lib/analyticsEnhanced';

// Track event (auto-queues if offline)
analyticsEnhanced.trackEvent(
  'Mobile UI',
  'Button Click',
  'Save Profile',
  0,
  { source: 'profile-page' }
);

// Get offline queue size
const summary = await analyticsEnhanced.getSummary();
// summary.offlineStoredEvents = number of queued events

// Manual sync
await analyticsEnhanced.syncOffline();
```

---

## Cache Management

### Feed Cache

```javascript
import { feedCache, CACHE_TTL } from './lib/feedCache';

// Store
await feedCache.set('feed_page_0', data, 'feed');

// Retrieve
const cached = await feedCache.get('feed_page_0');

// Stats
const stats = await feedCache.getStats();
// stats.totalSizeMB, stats.usagePercent
```

### Ticket Cache

```javascript
import { ticketCache } from './lib/ticketCache';

// Cache ticket
await ticketCache.cacheTicket({
  ticketId: 't123',
  eventId: 'e456',
  qrImageDataUrl: 'data:image/png;base64,...',
  // ... other fields
});

// Retrieve
const ticket = await ticketCache.getCachedTicket('t123');

// Stats
const stats = await ticketCache.getCacheStats();
// stats.totalSizeMB, stats.totalCached
```

---

## Service Worker

### Manual Update Check

```javascript
import { registerServiceWorker, skipWaiting } from './lib/pwa';

// Check for updates
registerServiceWorker();

// Force update waiting SW
await skipWaiting();
```

### Listen for Sync Messages

```javascript
import { listenForSyncMessages } from './lib/pwa';

listenForSyncMessages((data) => {
  if (data.type === 'SYNC_OFFLINE_ACTIONS') {
    // Trigger sync
    offlineQueue.syncAll();
  }
});
```

---

## Testing

### Unit Tests

```bash
cd /app/frontend
npm test -- tests/unit/offlineQueue.test.js
```

Tests cover:
- Idempotency key generation
- Timeout handling
- Parallel sync
- Error isolation
- Cache cleanup

### E2E Tests

```bash
cd /app/frontend
npm run test:e2e -- tests/e2e/offlineSync.spec.js
```

Tests cover:
- /api/offline/sync endpoint
- /api/offline/status endpoint
- Conflict detection
- Duplicate prevention

---

## Monitoring

### Key Metrics to Track

1. **Sync Success Rate**
   ```
   (synced / (synced + failed)) * 100
   Target: >95%
   ```

2. **Queue Size**
   ```
   pending actions count
   Alert if: >100
   ```

3. **Conflict Rate**
   ```
   conflicts / total_actions * 100
   Target: <1%
   ```

4. **Duplicate Rate**
   ```
   duplicates / total_actions * 100
   Target: <0.1%
   ```

5. **Cache Size**
   ```
   Check feedCache, ticketCache usage
   Alert if: >80% of limit
   ```

### Logging

Backend logs (server-side):
```
INFO: Processing sync for user X: N actions
INFO: Sync complete for user X: synced, duplicates, conflicts, failed
```

Frontend logs (browser console):
```
[SW] Installing v5...
[SW] Syncing offline actions...
[offline] Cleaned up N old offline actions
```

---

## Rollback Plan

If issues occur:

### 1. Backend Rollback

```bash
# Comment out offline_sync import in server.py
# Lines 397-399:
# from routes.offline_sync import router as offline_sync_router
# app.include_router(offline_sync_router, prefix="/api", tags=["Offline Sync"])

# Restart server
```

### 2. Frontend Rollback

```bash
# Revert to previous build
cd /app/frontend
git checkout <previous-commit> -- build/

# Old SW will still work (v4)
# Old caches compatible
```

### 3. Client-Side Fallback

Client code already handles missing endpoint:
- Returns 404 → treated as failed sync
- Actions remain in queue
- Retry on next attempt
- No data loss

---

## Troubleshooting

### Issue: Sync returning 404

**Check:**
1. Server deployed with latest code
2. `/api/offline/sync` endpoint registered
3. No import errors in server.py

**Fix:**
```bash
# Verify server.py has import
from routes.offline_sync import router as offline_sync_router

# Verify route mounted
app.include_router(offline_sync_router, prefix="/api")
```

---

### Issue: Actions failing with timeout

**Check:**
1. Network connectivity
2. Backend health: `/api/health`
3. Server load

**Fix:**
```javascript
// Increase timeout (default 30s)
// Modify in offlineQueue.js executeAction()
const TIMEOUT_MS = 60000; // 60 seconds
```

---

### Issue: High conflict rate

**Check:**
1. Multiple devices per user
2. Rapid updates to same data

**Fix:**
1. Implement conflict resolution UI (pending)
2. Add optimistic locking to more endpoints
3. Increase baseVersion on each read

---

### Issue: Cache growing too large

**Check:**
```javascript
const stats = await feedCache.getStats();
console.log(stats.usagePercent);
```

**Fix:**
1. Reduce TTL values
2. Decrease max cache size
3. Force clear: `await feedCache.clear()`

---

### Issue: Service worker not updating

**Check:**
```javascript
// In browser console
navigator.serviceWorker.getRegistration().then(reg => {
  console.log(reg.active?.scriptURL);
});
```

**Fix:**
```javascript
// Force update
await skipWaiting();

// Or unregister all
const regs = await navigator.serviceWorker.getRegistrations();
await Promise.all(regs.map(r => r.unregister()));
```

---

## Browser Support

| Browser | Version | Status |
|---------|---------|--------|
| Chrome | 60+ | ✅ Full |
| Firefox | 57+ | ✅ Full |
| Safari | 14+ | ✅ Full |
| Edge | 79+ | ✅ Full |
| iOS Safari | 14+ | ✅ Full |
| Chrome Android | 60+ | ✅ Full |
| Samsung Internet | 8+ | ✅ Full |

**Note:** IndexedDB v2 requires modern browsers. IE11 not supported.

---

## Performance Tuning

### Increase Parallelism

```javascript
// In offlineQueue.js syncAll()
// Process in batches to avoid overwhelming
const BATCH_SIZE = 10;
for (let i = 0; i < pendingActions.length; i += BATCH_SIZE) {
  const batch = pendingActions.slice(i, i + BATCH_SIZE);
  await Promise.allSettled(batch.map(a => this.executeAction(a)));
}
```

### Adjust Timeouts

```javascript
// In offlineQueue.js executeAction()
const TIMEOUT_MS = process.env.NODE_ENV === 'production' ? 30000 : 60000;
```

### Tune Cache Limits

```javascript
// In feedCache.js
const MAX_CACHE_SIZE = 100 * 1024 * 1024; // 100MB
const MAX_CACHE_ITEMS = 5000;

// In ticketCache.js  
const MAX_CACHE_SIZE = 200 * 1024 * 1024; // 200MB
const MAX_TICKETS = 500;
```

---

## Security Considerations

### Authentication
- ✅ httpOnly cookies (cannot be stolen via XSS)
- ✅ CSRF tokens on state-changing requests
- ✅ Token rotation on password change

### Data Storage
- ⚠️ IndexedDB not encrypted (but no PII stored)
- ⚠️ Cache can be read by XSS (same as localStorage)
- ✅ Service worker isolated from DOM

### Mitigations
1. Use Content Security Policy (CSP)
2. Sanitize all user input
3. Don't cache sensitive data
4. Encrypt if storing PII (not needed for GCN)

---

## Success Criteria

### Must Pass
- [x] /api/offline/sync returns 200
- [x] Actions persist across reload
- [x] Offline → online triggers sync
- [x] No duplicate actions on retry
- [x] Conflicts detected and handled
- [x] Build passes with no errors

### Should Pass
- [x] Cache size limits enforced
- [x] Old data auto-cleaned
- [x] Images compressed
- [x] Timeouts work
- [x] Health checks accurate

### Nice to Have
- [ ] Conflict resolution UI
- [ ] Pending badges on UI
- [ ] Offline metrics dashboard
- [ ] Background sync notifications

---

## Support

For issues:
1. Check browser console for errors
2. Verify `/api/offline/sync` is accessible
3. Check service worker registration
4. Review logs in backend

---

## Changelog

### v2.1.0 (2026-05-05)
- Added /api/offline/sync endpoint
- Implemented idempotency keys
- Added conflict detection
- Migrated analytics to IndexedDB
- Added cache size limits
- Implemented request timeouts
- Parallel sync processing
- Image compression
- Health check monitoring
- SW cache v5 with stale-while-revalidate

### v2.0.0 (Previous)
- Basic offline queue
- localStorage for analytics
- Sequential sync
- No timeouts or idempotency

---

## License

GCN Platform - Internal Use

---

## Questions?

Refer to:
- Audit report: `OFFLINE_MODE_AUDIT_REPORT.md`
- Summary: `OFFLINE_FIXES_SUMMARY.md`
- Code: `backend/routes/offline_sync.py`
- Tests: `frontend/tests/{unit,e2e}/offlineSync*`
