# Enhanced Push Notification System - GCN

## Overview

The enhanced push notification system provides intelligent, user-centric notification delivery with advanced features including:

- **Timezone-aware scheduling** - Notifications delivered at appropriate local times
- **Activity-based timing** - Sends when users are most likely to be active
- **Quiet hours** - Respects user's do-not-disturb preferences
- **Digest bundling** - Groups multiple notifications into daily/weekly/monthly summaries
- **Silent pushes** - Background data synchronization without UI interruption
- **Granular user controls** - Per-category, per-channel (push/email/in-app) preferences
- **Platform optimizations** - APNS and FCM best practices
- **Low power consumption** - Battery-efficient delivery strategies

## Architecture

### Core Components

1. **Intelligent Push Scheduler** (`core/intelligent_push_scheduler.py`)
   - Central orchestration for all push decisions
   - Evaluates user preferences, timezone, activity, quiet hours
   - Determines immediate vs. delayed vs. digest delivery
   - Applies platform-specific optimizations

2. **Enhanced Push Service** (`core/push_service_enhanced.py`)
   - Low-level WebPush with platform-specific features
   - Silent push support (content-available for iOS)
   - Power-aware TTL calculation
   - Adaptive quality based on network/platform

3. **Digest Notification Service** (`core/digest_notification_service.py`)
   - Bundles notifications into configurable digests
   - Supports daily, weekly, monthly frequencies
   - Categorizes and summarizes content
   - Scheduled background processing

4. **Enhanced Notification Triggers** (`core/enhanced_notification_triggers.py`)
   - Centralized notification sending for all event types
   - Message reactions → push to sender
   - Event lifecycle (created/updated/cancelled) → push to attendees
   - RSVPs → push to organizers
   - Event reminders → push to attendees

5. **Enhanced Notification Preferences** (`routes/notification_preferences_enhanced.py`)
   - Granular per-category controls
   - Quiet hours configuration
   - Digest settings
   - Activity-based delivery preferences
   - Platform-specific options

6. **Updated Core Notifications** (`core/notifications.py`)
   - Now uses intelligent scheduler
   - Backward compatible with existing calls
   - Automatic priority inference

### Database Schema

#### notification_preferences (enhanced)

```python
{
    "user_id": "uuid",
    "push_enabled": bool,                    # Master push toggle
    "email_enabled": bool,                   # Master email toggle
    "in_app_enabled": bool,                  # Master in-app toggle
    
    # Per-category push settings
    "push_preferences": {
        "messages_push": bool,
        "reactions_push": bool,
        "connection_requests_push": bool,
        "post_reactions_push": bool,
        "post_comments_push": bool,
        "solution_votes_push": bool,
        "event_rsvps_push": bool,
        "event_reminders_push": bool,
        "event_updates_push": bool,
        "cohosts_push": bool,
        "mentions_push": bool,
        "replies_push": bool,
        "tier_updates_push": bool,
        "digest_push": bool
    },
    
    # Per-category email settings (existing)
    "email_connection_requests": bool,
    "email_post_reactions": bool,
    # ... etc
    
    # Per-category in-app settings
    "in_app_connection_requests": bool,
    # ... etc
    
    # Quiet hours
    "quiet_hours": {
        "quiet_hours_enabled": bool,
        "quiet_hours_start": int,    # 0-23
        "quiet_hours_end": int       # 0-23
    },
    
    # Digest settings
    "digest": {
        "digest_enabled": bool,
        "digest_frequency": str,     # "daily", "weekly", "monthly"
        "digest_time": str,          # "HH:MM" in user's timezone
        "digest_include_categories": List[str]
    },
    
    # Activity-based delivery
    "activity_based": {
        "send_when_active": bool,
        "activity_threshold_minutes": int,
        "respect_timezone": bool
    },
    
    # Platform-specific
    "platform": {
        "apns_critical_alert": bool,
        "apns_mutable_content": bool,
        "fcm_priority": str,         # "high" or "normal"
        "android_channel_id": Optional[str]
    },
    
    "updated_at": str  # ISO timestamp
}
```

#### digest_items (new collection)

```python
{
    "_id": ObjectId,
    "user_id": "uuid",
    "type": str,                    # Notification type
    "title": str,
    "body": str,
    "data": dict,
    "icon": Optional[str],
    "badge": Optional[str],
    "tag": Optional[str],
    "priority": str,                # "high", "medium", "low"
    "created_at": str,              # ISO timestamp
    "digest_frequency": str,        # "daily", "weekly", "monthly"
    "digest_sent": bool,            # Whether included in digest
    "digest_sent_at": Optional[str]
}
```

#### user_presence (existing, used for activity detection)

```python
{
    "user_id": "uuid",
    "status": str,                  # "online", "away", "busy", "offline"
    "current_activity": Optional[str],
    "last_seen": str                # ISO timestamp
}
```

## Notification Flow

### 1. Event Occurs

Example: User A reacts to User B's message

### 2. Trigger Detection

In `messages.py` add_reaction endpoint:
```python
# After adding reaction to DB
asyncio.create_task(
    enhanced_triggers.notify_message_reaction(
        message_id=message_id,
        reactor_user_id=user_id,
        reactor_name=current_user["full_name"],
        reaction=reaction_data.reaction,
        message_sender_id=message.get("sender_id"),
        message_content=message.get("content", ""),
        conversation_id=message.get("group_id") or message.get("recipient_id")
    )
)
```

### 3. Intelligent Scheduling

`notify_message_reaction` calls scheduler:

```python
success = await intelligent_push_scheduler.schedule_notification(
    user_id=message_sender_id,
    title="New Reaction",
    body=f"{reactor_name} reacted with {reaction}",
    notification_type="message_reaction",
    priority=NotificationPriority.HIGH,  # Reactions are time-sensitive
    data={...},
    tag=f"reaction-{message_id}",
    thread_id=f"message-{message_id}"
)
```

### 4. Decision Process

Scheduler evaluates in order:

1. **Push enabled?** Check `push_enabled` and `reactions_push`
2. **Quiet hours?** Check user's timezone and quiet hours settings
3. **User active?** Check `user_presence` for recent activity
4. **Digest enabled?** Check if user wants digests for this category
5. **Send now?** If all clear, send immediately with appropriate priority

### 5. Platform Optimization

Enhanced push service applies:

- **iOS (APNS)**:
  - `content-available: 1` for silent pushes
  - `mutable-content: 1` if allowed
  - `thread-id` for grouping
  - `critical: 1` for high-priority alerts (if permitted)

- **Android (FCM)**:
  - `priority: "high"` or `"normal"`
  - `collapse_key` to replace similar notifications
  - `android_thread` for grouping
  - `time_to_live` based on priority

### 6. Power Management

- **Low priority**: TTL = 24 hours (can wait)
- **High priority**: TTL = 1 hour (urgent)
- **Silent**: TTL = 7 days (background sync)
- **Adaptive quality**: Reduce payload size on metered connections (future)

## User Preferences

### API Endpoints

- `GET /api/notifications/preferences` - Get full preferences
- `PUT /api/notifications/preferences` - Update all preferences
- `GET /api/notifications/preferences/summary` - Get UI-friendly summary
- `GET /api/notifications/preferences/defaults` - Get default values

### Preference Categories

#### Push Categories
Each notification type can be individually controlled for push delivery:
- Messages
- Reactions
- Connection requests
- Post interactions
- Solution votes
- Event RSVPs
- Event reminders
- Event updates
- Co-host invites
- Mentions
- Replies
- Tier upgrades
- Weekly digests

#### Quiet Hours
- Enable/disable quiet hours
- Set start/end times (in user's local timezone)
- All non-critical notifications deferred during quiet hours

#### Digest
- Enable/disable digest mode
- Choose frequency: daily, weekly, monthly
- Set delivery time (local time)
- Select categories to include

#### Activity-Based Delivery
- `send_when_active`: Only deliver when user is online/active
- `activity_threshold_minutes`: How long since last activity to consider "active"
- `respect_timezone`: Convert all times to user's timezone

#### Platform-Specific
- `apns_critical_alert`: Bypass silent mode on iOS (requires user permission)
- `apns_mutable_content`: Allow notification service to modify (for rich media)
- `fcm_priority`: Default priority for Android
- `android_channel_id`: Custom notification channel

## New Notification Triggers

### Message Reactions
- **Trigger**: User reacts to a message
- **Recipient**: Message sender
- **Priority**: HIGH
- **Category**: reactions_push
- **Silent**: No
- **Example**: "John reacted with 👍 to your message"

### Event Created
- **Trigger**: New event is created
- **Recipient**: Users with event_updates_push enabled (can be filtered by sector/interest)
- **Priority**: MEDIUM
- **Category**: event_created (maps to event_updates_push)
- **Silent**: No

### Event Updated
- **Trigger**: Event details changed (time, location, title, etc.)
- **Recipient**: All attendees (ticket holders)
- **Priority**: MEDIUM
- **Category**: event_updated
- **Silent**: No
- **Example**: "Event time changed: Council Meeting now at 3 PM"

### Event Cancelled
- **Trigger**: Event status set to "cancelled"
- **Recipient**: All attendees
- **Priority**: HIGH (urgent)
- **Category**: event_cancelled
- **Silent**: No
- **Requires interaction**: Yes (user must acknowledge)
- **Example**: "Council Meeting has been cancelled"

### Event RSVP
- **Trigger**: User RSVPs to an event
- **Recipient**: Event organizer
- **Priority**: MEDIUM
- **Category**: event_rsvp
- **Silent**: No
- **Example**: "Sarah is attending your event"

### Event Reminders
- **Trigger**: Scheduled reminder (24h and 1h before event)
- **Recipient**: Ticket holders with reminders enabled
- **Priority**: HIGH
- **Category**: event_reminder
- **Channels**: Both email and push (configurable)
- **Silent**: No

## Silent Push for Background Sync

Silent pushes allow the app to update data in the background without disturbing the user.

### Use Cases
- Refresh message threads
- Update event schedules
- Sync new connections
- Update notification counts
- Prefetch content for offline reading

### Implementation

```python
from routes.push import trigger_background_sync

# Trigger sync for a user
await trigger_background_sync(
    user_id="user123",
    sync_type="messages",  # or "events", "contacts", "general"
    data={"since": "2024-01-01T00:00:00Z"}
)
```

### Client-Side (iOS/Android)

**iOS** receives `content-available: 1` and wakes the app in background to fetch updates.

**Android** receives data-only message with `priority: "normal"` and `content_available: true`.

### User Control
Users can disable silent pushes via:
- `push_enabled: false` (master toggle)
- Per-category: `messages_push`, etc.
- Platform-specific: `apns_critical_alert` (for critical alerts only)

## Digest Notifications

Digests bundle multiple notifications into a single summary, reducing notification fatigue.

### Configuration

Users can enable digests and choose frequency:

```json
{
  "digest": {
    "digest_enabled": true,
    "digest_frequency": "daily",
    "digest_time": "09:00",
    "digest_include_categories": ["messages", "reactions", "events"]
  }
}
```

### Processing Schedule

- **Daily**: Runs at ~9 AM (user's timezone)
- **Weekly**: Monday at 9 AM
- **Monthly**: 1st of month at 9 AM

### Content

Digests include all unread notifications from the period, categorized:
- Messages
- Reactions
- Connections
- Events
- Solutions
- Account updates

### Delivery

Sent as a single push notification with summary:
```
Daily Digest: 15 updates
• Messages: 5 new
• Reactions: 3 new
• Events: 2 new
• Connections: 5 new
```

Tapping opens the app to the notifications page.

## Timezone Handling

All times are stored in UTC in the database. User timezone is used for:

1. **Quiet hours** - Evaluated in user's local time
2. **Digest delivery** - Scheduled for user's morning (configurable time)
3. **Event reminders** - Sent at appropriate local time (24h/1h before event in user's timezone)
4. **Activity windows** - Determined from user's local active hours

User timezone is set in profile (`users.timezone` field) using IANA timezone names (e.g., "America/New_York", "Europe/London").

## Activity-Based Timing

The system learns user activity patterns from `user_presence` collection:

- Tracks `last_seen` timestamps
- Aggregates active hours over last 30 days
- Identifies typical online windows
- Schedules non-urgent notifications during active periods

### Activity Levels

- **ACTIVE**: Seen within last 30 minutes → send immediately
- **RECENT**: Seen today → send within hour
- **IDLE**: Not seen today → defer to next active window
- **OFFLINE**: Not seen >24h → may add to digest instead

### Configuration

```json
{
  "activity_based": {
    "send_when_active": true,
    "activity_threshold_minutes": 30,
    "respect_timezone": true
  }
}
```

## Platform-Specific Best Practices

### APNS (iOS)

- Use `apns-priority: 10` for immediate, `5` for background
- Set `apns-content-available: 1` for silent pushes
- Use `apns-thread-id` for notification grouping
- Request `critical-alert` entitlement for critical alerts
- Respect `mutable-content` for rich notifications

### FCM (Android)

- Use `priority: "high"` for immediate, `"normal"` for background
- Set `content_available: true` for data-only messages
- Use `collapse_key` to replace stale notifications
- Set `time_to_live` based on priority
- Use Android notification channels for categorization

### Web (WebPush)

- VAPID authentication with ES256
- TTL up to 4 weeks (2419200 seconds)
- Handle 410 Gone (expired subscriptions)
- Batch sending with error handling

## Power Consumption Optimizations

1. **TTL Management**
   - High priority: 1 hour
   - Normal: 24 hours
   - Low/Silent: 7 days
   - Reduces retry overhead

2. **Batching & Collapsing**
   - Use `collapse_key` to replace similar notifications
   - Group related updates into single notification
   - Digest mode reduces total pushes

3. **Adaptive Quality**
   - Detect network type (future enhancement)
   - Reduce payload size on metered connections
   - Skip images/icons when appropriate

4. **Respect Device State**
   - Quiet hours prevent unnecessary wakeups
   - Activity-based timing avoids waking sleeping devices
   - Silent pushes use low-power background modes

5. **Efficient Delivery**
   - Remove expired subscriptions automatically
   - Batch database queries for bulk sends
   - Async processing to avoid blocking

## Migration

Run the migration to add new preference fields for existing users:

```bash
cd backend
python -m migrations.005_enhanced_notification_preferences
```

Or call from Python:
```python
from migrations.005_enhanced_notification_preferences import migrate
await migrate()
```

## Testing

### Unit Tests

Test individual components:
- Scheduler logic (timezone, quiet hours, activity)
- Digest categorization and formatting
- Platform-specific payload generation
- Preference validation

### Integration Tests

- End-to-end notification flow
- Database queries and indexes
- Background task scheduling
- Multi-user scenarios

### Manual Testing

1. Set user timezone to different regions
2. Configure quiet hours and verify deferral
3. Enable digest and check bundling
4. Test silent push with app in background
5. Verify activity-based timing

## Monitoring & Metrics

Key metrics to monitor:

- **Delivery rate**: Success / total attempts
- **Open rate**: Notifications tapped / delivered
- **Digest engagement**: Digest open vs. individual notification open
- **Quiet hours compliance**: Notifications deferred vs. sent
- **Power impact**: Battery usage statistics (mobile)
- **Platform breakdown**: APNS vs FCM success rates

## Future Enhancements

1. **Machine Learning Optimization**
   - Predict optimal send time per user
   - Personalize digest content based on engagement
   - Auto-tune quiet hours based on behavior

2. **Rich Notifications**
   - Images and videos
   - Action buttons (quick reply, RSVP)
   - Interactive elements

3. **Advanced Scheduling**
   - Per-notification reschedule
   - Snooze functionality
   - Priority inbox

4. **Cross-Device Sync**
   - Mark read across devices
   - Sync notification state
   - Unified digest across platforms

5. **Accessibility**
   - Haptic feedback patterns
   - VoiceOver support
   - High contrast notifications

## Troubleshooting

### Notifications not arriving
- Check user's `push_enabled` preference
- Verify subscription endpoint is valid (not expired)
- Check quiet hours settings
- Confirm user hasn't disabled notifications in browser/OS settings

### Delayed delivery
- Activity-based timing may defer
- Quiet hours may delay
- Digest mode bundles notifications
- Check scheduler logs for decisions

### High power consumption
- Review TTL settings
- Reduce frequency of non-urgent notifications
- Enable digest mode
- Check for excessive retries

## Support

For issues or questions:
- Check logs: `backend/logs/push.log`
- Review user preferences in database
- Test with admin send endpoint: `POST /api/push/send`
- Verify VAPID keys are configured
