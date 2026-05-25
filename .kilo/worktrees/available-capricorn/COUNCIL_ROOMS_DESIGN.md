# Council Rooms System - Comprehensive Design Document

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Architecture](#system-architecture)
3. [Feature Modules](#feature-modules)
   - [3.1 Member Management](#31-member-management)
   - [3.2 Action Plan Builder](#32-action-plan-builder)
   - [3.3 Discussion and Engagement Tools](#33-discussion-and-engagement-tools)
   - [3.4 Coordination and Achievement Tracking](#34-coordination-and-achievement-tracking)
   - [3.5 Analytics and Reporting](#35-analytics-and-reporting)
4. [Data Models](#data-models)
5. [API Endpoints](#api-endpoints)
6. [Frontend Components](#frontend-components)
7. [Implementation Priority](#implementation-priority)

---

## 1. Executive Summary

The Council Rooms system serves as a dynamic hub for team collaboration, discussion, and collective achievement within the GCN platform. The system provides:

- **Dynamic Collaboration Spaces** - Dedicated rooms for focused team discussions and planning
- **Structured Workflows** - Action plans with phases, tasks, and progress tracking
- **Member Management** - Role-based access control with granular permissions
- **Engagement Tools** - Real-time chat, threaded discussions, polls, and brainstorming boards
- **Coordination** - Meeting scheduling, agenda building, and milestone tracking
- **Analytics** - Participation metrics, engagement scores, and progress reports

---

## 2. System Architecture

### 2.1 Technology Stack

- **Frontend**: React 18 with TailwindCSS, React Router, Context API
- **Backend**: FastAPI (Python), MongoDB, Redis for caching
- **Real-time**: WebSocket for live updates, SSE for notifications
- **Security**: E2E encryption, RBAC, CSRF protection

### 2.2 Core Collections

```
- council_rooms (main room data)
- council_room_members (member roles and relationships)
- council_room_subgroups (committee/group management)
- council_room_action_plans (phase/task tracking)
- council_room_discussions (threaded discussions)
- council_room_messages (real-time chat)
- council_room_polls (voting mechanisms)
- council_room_brainstorming (idea boards)
- council_room_meetings (scheduled meetings)
- council_room_achievements (milestones and recognition)
- council_room_analytics (participation metrics)
```

---

## 3. Feature Modules

### 3.1 Member Management

#### Role-Based Access Control

| Role | Permissions |
|------|-------------|
| **Leader** | Full control - manage members, create decisions, vote, edit plans, close room |
| **Facilitator** | Moderate discussions, create decisions, vote, edit plans |
| **Expert** | Vote, message, add insights |
| **Contributor** | Vote, message, participate in discussions |
| **Observer** | View-only access, limited messaging |

#### Member Features

- **Add/Remove Members** - Leader/facilitator can add or remove members
- **Role Assignment** - Assign roles with validation against MEMBER_ROLES
- **Subgroups/Committees** - Create subgroups within a council room for focused discussions
- **Invite System** - Generate invite links with expiration
- **Member Directory** - View all members with roles and activity status

#### Subgroup Structure

```python
subgroup = {
    "id": "uuid",
    "name": "string",
    "description": "string",
    "created_by": "user_id",
    "members": ["user_id"],
    "lead": "user_id (optional)",
    "created_at": "ISO timestamp"
}
```

### 3.2 Action Plan Builder

#### Template System

The system includes 7 sector-based templates aligned with GCN's 7 Sectors (A-G):

1. **Arts & Entertainment** (Sector A)
2. **Business & Commerce** (Sector B)
3. **Church & Spirituality** (Sector C)
4. **Healthcare & Medical** (Sector D)
5. **Education & Academia** (Sector E)
6. **Family & Community** (Sector F)
7. **Government & Law** (Sector G)
8. **Custom** - Create custom plans

#### Action Plan Fields

```python
action_item = {
    "id": "uuid",
    "title": "string",
    "description": "string",
    "priority": "low|medium|high|critical",
    "due_date": "ISO timestamp",
    "assigned_to": "user_id",
    "status": "pending|in_progress|completed|blocked",
    "dependencies": ["task_id"],  # List of dependent task IDs
    "categories": ["string"],  # Tags for filtering
    "created_by": "user_id",
    "created_at": "ISO timestamp",
    "updated_at": "ISO timestamp",
    "order": "integer"  # For drag-and-drop reordering
}
```

#### Phase Structure

```python
phase = {
    "id": "uuid",
    "name": "string",
    "description": "string",
    "order": "integer",
    "status": "pending|in_progress|completed",
    "duration_days": "integer",
    "start_date": "ISO timestamp",
    "end_date": "ISO timestamp",
    "tasks": [action_item],
    "milestone_id": "uuid (optional)"
}
```

#### Drag-and-Drop Features

- Reorder tasks within a phase
- Reorder phases
- Move tasks between phases

### 3.3 Discussion and Engagement Tools

#### Discussion Threads

```python
discussion_thread = {
    "id": "uuid",
    "room_id": "uuid",
    "title": "string",
    "content": "string",
    "parent_id": "uuid (optional)",  # For replies
    "agenda_item_id": "uuid (optional)",  # Tied to specific agenda item
    "action_item_id": "uuid (optional)",  # Tied to specific action plan
    "created_by": "user_id",
    "created_at": "ISO timestamp",
    "updated_at": "ISO timestamp",
    "likes": ["user_id"],
    "replies_count": "integer",
    "tags": ["string"],
    "mentions": ["user_id"],
    "is_pinned": "boolean",
    "is_locked": "boolean"
}
```

#### Real-Time Chat

- WebSocket-based messaging
- E2E encryption support
- Message types: text, file, image, system
- @mentions for accountability
- Read receipts

#### Polling & Voting

```python
poll = {
    "id": "uuid",
    "room_id": "uuid",
    "question": "string",
    "options": [
        {
            "id": "uuid",
            "text": "string",
            "votes": ["user_id"]
        }
    ],
    "poll_type": "single|multiple|ranked",
    "created_by": "user_id",
    "is_active": "boolean",
    "ends_at": "ISO timestamp",
    "voters": ["user_id"],
    "show_results": "before_vote|after_vote|after_close"
}
```

#### Brainstorming Boards

```python
brainstorm_board = {
    "id": "uuid",
    "room_id": "uuid",
    "title": "string",
    "description": "string",
    "created_by": "user_id",
    "is_active": "boolean",
    "ideas": [
        {
            "id": "uuid",
            "text": "string",
            "created_by": "user_id",
            "votes": ["user_id"],
            "comments": ["comment_id"],
            "created_at": "ISO timestamp"
        }
    ]
}
```

### 3.4 Coordination and Achievement Tracking

#### Meeting Scheduler

```python
meeting = {
    "id": "uuid",
    "room_id": "uuid",
    "title": "string",
    "description": "string",
    "scheduled_at": "ISO timestamp",
    "duration_minutes": "integer",
    "recurrence": "none|daily|weekly|monthly",
    "attendees": ["user_id"],
    "optional_attendees": ["user_id"],
    "agenda": [
        {
            "id": "uuid",
            "item": "string",
            "duration_minutes": "integer",
            "presenter": "user_id"
        }
    ],
    "meeting_link": "string",
    "reminders": [
        {
            "type": "email|in_app",
            "minutes_before": "integer"
        }
    ],
    "status": "scheduled|in_progress|completed|cancelled"
}
```

#### Agenda Builder

- Time allocation per item
- Presenter assignment
- Notes per agenda item
- Attachments support

#### Task Progress Dashboard

- Completion percentages by phase
- Bottleneck identification
- Overdue task alerts
- Dependency visualization

#### Milestone Tracking

```python
milestone = {
    "id": "uuid",
    "room_id": "uuid",
    "title": "string",
    "description": "string",
    "target_date": "ISO timestamp",
    "completed_at": "ISO timestamp (optional)",
    "related_phase_id": "uuid",
    "status": "pending|in_progress|completed",
    "celebrate": "boolean"  # Show in achievement system
}
```

#### Achievement Recognition

```python
achievement = {
    "id": "uuid",
    "room_id": "uuid",
    "type": "milestone_completed|goal_reached|contribution|participation",
    "title": "string",
    "description": "string",
    "related_item_id": "uuid",
    "recognized_users": ["user_id"],
    "awarded_at": "ISO timestamp"
}
```

### 3.5 Analytics and Reporting

#### Participation Metrics

```python
participation_metric = {
    "user_id": "uuid",
    "room_id": "uuid",
    "period": "daily|weekly|monthly",
    "messages_sent": "integer",
    "decisions_voted": "integer",
    "tasks_completed": "integer",
    "meetings_attended": "integer",
    "discussions_started": "integer",
    "resources_shared": "integer",
    "last_active": "ISO timestamp"
}
```

#### Engagement Scores

```python
engagement_score = {
    "user_id": "uuid",
    "room_id": "uuid",
    "score": "integer (0-100)",
    "trend": "increasing|decreasing|stable",
    "calculated_at": "ISO timestamp"
}
```

Score calculation factors:
- Message frequency (weight: 0.2)
- Meeting attendance (weight: 0.15)
- Task completion rate (weight: 0.25)
- Discussion participation (weight: 0.2)
- Resource sharing (weight: 0.1)
- Voting participation (weight: 0.1)

#### Progress Reports

```python
progress_report = {
    "id": "uuid",
    "room_id": "uuid",
    "title": "string",
    "period_start": "ISO timestamp",
    "period_end": "ISO timestamp",
    "tasks_summary": {
        "total": "integer",
        "completed": "integer",
        "in_progress": "integer",
        "blocked": "integer"
    },
    "member_contributions": [
        {
            "user_id": "uuid",
            "tasks_completed": "integer",
            "messages_sent": "integer",
            "votes_cast": "integer"
        }
    ],
    "milestones_achieved": ["milestone_id"],
    "generated_at": "ISO timestamp"
}
```

#### Exportable Summaries

- PDF generation for stakeholder reports
- CSV export for data analysis
- Scheduled report delivery via email

---

## 4. Data Models

### 4.1 Council Room Schema

```python
council_room = {
    "id": "uuid",
    "title": "string",
    "description": "string",
    "objective": "string",
    "room_type": "standard|crisis|planning",
    "urgency": "low|medium|high|critical (optional)",
    "status": "active|archived|completed",
    "created_by": "user_id",
    "created_at": "ISO timestamp",
    "updated_at": "ISO timestamp",
    
    "members": [
        {
            "user_id": "uuid",
            "role": "leader|facilitator|expert|contributor|observer",
            "subgroup_id": "uuid (optional)",
            "joined_at": "ISO timestamp"
        }
    ],
    
    "subgroups": [subgroup],
    
    "action_plan": {
        "template_id": "string",
        "template_name": "string",
        "phases": [phase]
    },
    
    "discussions": [discussion_thread],
    "polls": [poll],
    "brainstorming_boards": [brainstorm_board],
    "meetings": [meeting],
    "milestones": [milestone],
    "achievements": [achievement],
    
    "messages": [message],
    
    "impact_metrics": {
        "people_reached": "integer",
        "funds_mobilized": "integer",
        "tasks_completed": "integer",
        "decisions_made": "integer",
        "sectors_engaged": ["string"],
        "milestones_achieved": "integer",
        "custom_metrics": [
            {
                "name": "string",
                "value": "integer",
                "unit": "string"
            }
        ]
    },
    
    "visibility": "members_only|council_visible|public",
    "tags": ["string"],
    "linked_chambers": ["room_id"],
    "encryption_key": "string (optional)"
}
```

---

## 5. API Endpoints

### 5.1 Member Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/council-rooms/{room_id}/members` | List all members |
| POST | `/council-rooms/{room_id}/members` | Add member |
| DELETE | `/council-rooms/{room_id}/members/{user_id}` | Remove member |
| PATCH | `/council-rooms/{room_id}/members/{user_id}/role` | Update member role |
| GET | `/council-rooms/roles` | Get available roles |
| POST | `/council-rooms/{room_id}/subgroups` | Create subgroup |
| GET | `/council-rooms/{room_id}/subgroups` | List subgroups |
| DELETE | `/council-rooms/{room_id}/subgroups/{subgroup_id}` | Delete subgroup |
| POST | `/council-rooms/{room_id}/invite` | Generate invite link |

### 5.2 Action Plan Builder

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/council-rooms/templates` | Get action plan templates |
| POST | `/council-rooms/{room_id}/action-plan` | Create action plan |
| GET | `/council-rooms/{room_id}/action-plan` | Get action plan |
| PATCH | `/council-rooms/{room_id}/action-plan/tasks/{task_id}` | Update task |
| POST | `/council-rooms/{room_id}/action-plan/tasks` | Add task |
| DELETE | `/council-rooms/{room_id}/action-plan/tasks/{task_id}` | Delete task |
| PATCH | `/council-rooms/{room_id}/action-plan/tasks/reorder` | Reorder tasks |
| POST | `/council-rooms/{room_id}/action-plan/phases` | Add phase |
| PATCH | `/council-rooms/{room_id}/action-plan/phases/{phase_id}` | Update phase |

### 5.3 Discussion and Engagement

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/council-rooms/{room_id}/discussions` | List discussions |
| POST | `/council-rooms/{room_id}/discussions` | Create discussion |
| PATCH | `/council-rooms/{room_id}/discussions/{thread_id}` | Update discussion |
| DELETE | `/council-rooms/{room_id}/discussions/{thread_id}` | Delete discussion |
| POST | `/council-rooms/{room_id}/discussions/{thread_id}/reply` | Reply to discussion |
| GET | `/council-rooms/{room_id}/messages` | Get chat messages |
| POST | `/council-rooms/{room_id}/messages` | Send message |
| GET | `/council-rooms/{room_id}/polls` | List polls |
| POST | `/council-rooms/{room_id}/polls` | Create poll |
| POST | `/council-rooms/{room_id}/polls/{poll_id}/vote` | Vote on poll |
| GET | `/council-rooms/{room_id}/brainstorming` | List brainstorming boards |
| POST | `/council-rooms/{room_id}/brainstorming` | Create brainstorming board |
| POST | `/council-rooms/{room_id}/brainstorming/{board_id}/ideas` | Add idea |

### 5.4 Coordination

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/council-rooms/{room_id}/meetings` | List meetings |
| POST | `/council-rooms/{room_id}/meetings` | Schedule meeting |
| PATCH | `/council-rooms/{room_id}/meetings/{meeting_id}` | Update meeting |
| DELETE | `/council-rooms/{room_id}/meetings/{meeting_id}` | Cancel meeting |
| GET | `/council-rooms/{room_id}/milestones` | List milestones |
| POST | `/council-rooms/{room_id}/milestones` | Create milestone |
| PATCH | `/council-rooms/{room_id}/milestones/{milestone_id}` | Update milestone |
| GET | `/council-rooms/{room_id}/achievements` | List achievements |

### 5.5 Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/council-rooms/{room_id}/analytics/participation` | Get participation metrics |
| GET | `/council-rooms/{room_id}/analytics/engagement` | Get engagement scores |
| GET | `/council-rooms/{room_id}/analytics/progress` | Get progress report |
| GET | `/council-rooms/{room_id}/analytics/export` | Export report |

---

## 6. Frontend Components

### 6.1 Council Rooms Pages

| Component | Description |
|-----------|-------------|
| `CouncilRoomsPage.jsx` | Main listing page with search/filter |
| `CouncilRoomDetailPage.jsx` | Room detail with all tabs |
| `CreateCouncilRoomDialog.jsx` | Create new room modal |

### 6.2 Member Management Components

| Component | Description |
|-----------|-------------|
| `MembersView.jsx` | Member list with roles (EXISTING) |
| `MemberList.jsx` | Enhanced member list with search |
| `MemberActions.jsx` | Add/remove/role change dialogs |
| `SubgroupManager.jsx` | Create and manage subgroups |
| `InviteManager.jsx` | Generate and manage invite links |

### 6.3 Action Plan Components

| Component | Description |
|-----------|-------------|
| `ActionPlanView.jsx` | Phase/task display (EXISTING) |
| `ActionPlanBuilder.jsx` | Create/edit action plans |
| `TaskCard.jsx` | Individual task display |
| `PhaseCard.jsx` | Phase with tasks |
| `TaskModal.jsx` | Create/edit task dialog |
| `DragDropList.jsx` | Reorderable task list |
| `TemplateSelector.jsx` | Select action plan template |

### 6.4 Discussion Components

| Component | Description |
|-----------|-------------|
| `DiscussionList.jsx` | List of discussion threads |
| `DiscussionThread.jsx` | Thread with replies |
| `CreateDiscussionDialog.jsx` | New discussion form |
| `ChatView.jsx` | Real-time chat interface |
| `PollList.jsx` | List of active polls |
| `PollCard.jsx` | Poll display and voting |
| `CreatePollDialog.jsx` | Create poll form |
| `BrainstormBoard.jsx` | Idea board with voting |

### 6.5 Coordination Components

| Component | Description |
|-----------|-------------|
| `MeetingScheduler.jsx` | Schedule meetings (EXISTING) |
| `MeetingList.jsx` | List of upcoming meetings |
| `MeetingCard.jsx` | Meeting display |
| `AgendaBuilder.jsx` | Build meeting agenda |
| `ProgressDashboard.jsx` | Task progress overview |
| `MilestoneList.jsx` | List of milestones |
| `MilestoneCard.jsx` | Milestone display |

### 6.6 Analytics Components

| Component | Description |
|-----------|-------------|
| `AnalyticsDashboard.jsx` | Main analytics view |
| `ParticipationMetrics.jsx` | Participation statistics |
| `EngagementScores.jsx` | Member engagement scores |
| `ProgressReport.jsx` | Progress summary |
| `ExportDialog.jsx` | Export options |

### 6.7 Achievement Components

| Component | Description |
|-----------|-------------|
| `AchievementList.jsx` | List of achievements |
| `AchievementCard.jsx` | Individual achievement |
| `MilestoneCelebration.jsx` | Milestone completion celebration |

---

## 7. Implementation Priority

### Phase 1 - Core Features (MVP)
1. ✅ Basic Council Room CRUD
2. ✅ Member Management (add/remove/roles)
3. ✅ Action Plan Templates
4. ✅ Basic Task Management

### Phase 2 - Engagement Tools
1. Discussion Threads
2. Real-time Chat
3. Polling & Voting
4. @Mentions

### Phase 3 - Coordination
1. Meeting Scheduler
2. Agenda Builder
3. Progress Dashboard
4. Milestone Tracking

### Phase 4 - Analytics & Recognition
1. Participation Metrics
2. Engagement Scores
3. Progress Reports
4. Achievement Recognition
5. Export Functionality

### Phase 5 - Advanced Features
1. Subgroups/Committees
2. Brainstorming Boards
3. Drag-and-Drop Reordering
4. Custom Metrics
5. Advanced Filtering

---

## Appendix: Internationalization Keys

All user-facing strings should use i18n keys:

```
councilRooms.memberManagement.title
councilRooms.memberManagement.addMember
councilRooms.memberManagement.removeMember
councilRooms.memberManagement.changeRole
councilRooms.memberManagement.subgroups
councilRooms.actionPlan.title
councilRooms.actionPlan.createTask
councilRooms.actionPlan.priority
councilRooms.actionPlan.dueDate
councilRooms.actionPlan.assignedTo
councilRooms.actionPlan.status
councilRooms.actionPlan.dependencies
councilRooms.discussion.title
councilRooms.discussion.createThread
councilRooms.discussion.reply
councilRooms.poll.title
councilRooms.poll.vote
councilRooms.meeting.title
councilRooms.meeting.schedule
councilRooms.meeting.agenda
councilRooms.analytics.title
councilRooms.analytics.participation
councilRooms.analytics.engagement
councilRooms.achievements.title