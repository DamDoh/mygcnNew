# Crisis & Support System - Design Document

## Overview

A comprehensive crisis management system for user safety, providing:
- Crisis flagging on any content (posts, comments, profiles, messages)
- Automated escalation to moderators
- Immediate display of crisis resources to users
- Full audit trail for compliance
- Response playbooks for moderators

---

## Architecture

### 1. Crisis Flagging Model

```python
class CrisisFlag(BaseModel):
    id: str
    content_type: str  # "post", "comment", "profile", "message", "event"
    content_id: str    # ID of flagged content
    flagged_by: str    # User ID
    reason: str        # "self_harm", "suicide", "abuse", "trafficking", "other"
    severity: str      # "low", "medium", "high", "critical"
    status: str        # "pending", "reviewing", "resolved", "dismissed"
    moderator_id: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime]
```

### 2. Crisis Resources Model

```python
class CrisisResource(BaseModel):
    id: str
    country_code: str  # "US", "GB", "CA", etc.
    country_name: str
    helplines: List[dict]  # [{name, phone, website, description}]
    text_lines: List[dict]
    chat_lines: List[dict]
    is_active: bool
```

### 3. Crisis Audit Log

```python
class CrisisAuditLog(BaseModel):
    id: str
    crisis_flag_id: str
    action: str  # "flagged", "assigned", "escalated", "resolved", "dismissed"
    actor_id: str  # User or moderator ID
    actor_type: str  # "user", "moderator", "admin"
    details: dict
    timestamp: datetime
    ip_address: Optional[str]
```

---

## API Endpoints

### Crisis Flags
POST   /api/crisis/flag              - Flag content for crisis
GET    /api/crisis/flags             - List flags (moderator only)
PUT    /api/crisis/flags/{flag_id}   - Update flag status
GET    /api/crisis/my-flags          - User's flag history
DELETE /api/crisis/flags/{flag_id}   - Dismiss flag (user)

### Crisis Resources
GET    /api/crisis/resources         - Get resources by country
GET    /api/crisis/resources/countries - List supported countries

### Crisis Audit
GET    /api/crisis/audit             - Audit log (admin only)
GET    /api/crisis/audit/{flag_id}   - Flag audit trail

### Moderator Actions
POST   /api/crisis/escalate          - Escalate to higher moderator
POST   /api/crisis/assign            - Assign to moderator
POST   /api/crisis/respond           - Add response note
GET    /api/crisis/dashboard         - Moderator dashboard stats

### User Resources
GET    /api/crisis/help              - Get crisis resources (public)
POST   /api/crisis/help/feedback     - User feedback on resources

---

## Implementation Priority

**Phase 1 (Critical - Must Have):**
1. Crisis flagging on posts/comments
2. Immediate resource display to user
3. Moderator dashboard with flag list
4. Basic audit logging
5. Country-specific helplines (US, UK, CA, AU)

**Phase 2 (High Priority):**
1. Crisis flagging on profiles and messages
2. Playbook system
3. Real-time moderator alerts
4. Escalation workflows
5. Advanced filtering and search

**Phase 3 (Medium Priority):**
1. AI risk assessment
2. Automated content scanning
3. Integration with crisis text line API
4. Follow-up care coordination
5. Advanced analytics

---

## Database Collections Needed

### crisis_flags
```javascript
{
  _id: ObjectId,
  id: UUID,
  content_type: String,  // indexed
  content_id: UUID,      // indexed
  flagged_by: UUID,      // indexed
  reason: String,        // indexed
  severity: String,      // indexed
  status: String,        // indexed
  moderator_id: UUID,
  notes: String,
  created_at: Date,      // indexed
  updated_at: Date,
  resolved_at: Date
}
```

### crisis_resources
```javascript
{
  _id: ObjectId,
  id: UUID,
  country_code: String,  // unique
  country_name: String,
  helplines: [{
    name: String,
    phone: String,
    website: String,
    description: String,
    available_24_7: Boolean
  }],
  text_lines: [...],
  chat_lines: [...],
  is_active: Boolean
}
```

### crisis_audit_logs
```javascript
{
  _id: ObjectId,
  id: UUID,
  crisis_flag_id: UUID,  // indexed
  action: String,        // indexed
  actor_id: UUID,        // indexed
  actor_type: String,    // indexed
  details: Mixed,
  timestamp: Date,       // indexed
  ip_address: String
}
```

---

## Next Implementation Steps

1. Create database models in `backend/models/schemas.py`
2. Create `backend/routes/crisis.py` with all endpoints
3. Add indexes to `backend/core/indexes.py`
4. Create seed data for crisis resources (US, UK, CA, AU)
5. Frontend components:
   - CrisisFlagButton (for posts/comments)
   - CrisisBanner (resource display)
   - CrisisResourceModal
   - ModeratorCrisisDashboard
6. Add to admin/moderation dashboard
7. Add real-time alerts
8. Add audit log viewing
9. Test end-to-end

---

**Status:** Design complete, ready for implementation
