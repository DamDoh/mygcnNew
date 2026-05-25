"""
WebSocket Integration for Solutions Module
Version: 1.0.0
Date: 2026-04-15

Real-time event handlers for solution updates:
- solution_created: New solution in feed
- solution_updated: Solution edited
- solution_deleted: Solution removed
- vote_update: Vote cast/retracted
- comment_added: New comment
- status_changed: Solution status changed
- featured: Solution featured/unfeatured
"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class SolutionWebSocketHandler:
    """
    Handles WebSocket events for Solutions.
    Subscribe to these events in frontend components.
    """
    
    # Event types
    EVENT_SOLUTION_CREATED = "solution_created"
    EVENT_SOLUTION_UPDATED = "solution_updated"
    EVENT_SOLUTION_DELETED = "solution_deleted"
    EVENT_VOTE_UPDATE = "vote_update"
    EVENT_COMMENT_ADDED = "comment_added"
    EVENT_COMMENT_DELETED = "comment_deleted"
    EVENT_STATUS_CHANGED = "status_changed"
    EVENT_FEATURED = "solution_featured"
    
    @staticmethod
    async def handle_solution_created(data: Dict[str, Any], recipients: list = None):
        """
        Broadcast new solution to relevant users.
        
        Event data:
        {
            "solution_id": "uuid",
            "author_id": "uuid",
            "title": "Solution Title",
            "sector_tags": ["B", "G"],
            "created_at": "2026-01-01T00:00:00Z"
        }
        
        Broadcast to:
        - All users following the author
        - Users in the same sector(s)
        - Hub members (if hub-linked)
        """
        solution_id = data.get('solution_id')
        author_id = data.get('author_id')
        sector_tags = data.get('sector_tags', [])
        
        logger.info(f"New solution created: {solution_id}")
        
        # Get WebSocket manager
        from core.websocket import ws_manager
        
        # Broadcast to sector rooms
        for sector in sector_tags:
            await ws_manager.broadcast_to_sector(
                sector,
                {
                    "type": SolutionWebSocketHandler.EVENT_SOLUTION_CREATED,
                    "data": data
                }
            )
        
        # Broadcast to hub if linked
        if data.get('hub_id'):
            await ws_manager.broadcast_to_hub(
                data['hub_id'],
                {
                    "type": SolutionWebSocketHandler.EVENT_SOLUTION_CREATED,
                    "data": data
                }
            )
    
    @staticmethod
    async def handle_solution_updated(data: Dict[str, Any]):
        """
        Broadcast solution update.
        
        Event data:
        {
            "solution_id": "uuid",
            "actor_id": "uuid",
            "version": 2,
            "changes": ["title", "body"]
        }
        """
        solution_id = data.get('solution_id')
        
        logger.info(f"Solution updated: {solution_id}")
        
        from core.websocket import ws_manager
        
        await ws_manager.broadcast_to_solution(
            solution_id,
            {
                "type": SolutionWebSocketHandler.EVENT_SOLUTION_UPDATED,
                "data": data
            }
        )
    
    @staticmethod
    async def handle_solution_deleted(data: Dict[str, Any]):
        """
        Broadcast solution deletion.
        
        Event data:
        {
            "solution_id": "uuid",
            "actor_id": "uuid"
        }
        """
        solution_id = data.get('solution_id')
        
        logger.info(f"Solution deleted: {solution_id}")
        
        from core.websocket import ws_manager
        
        # Notify all watchers
        await ws_manager.broadcast_to_solution(
            solution_id,
            {
                "type": SolutionWebSocketHandler.EVENT_SOLUTION_DELETED,
                "data": data
            }
        )
    
    @staticmethod
    async def handle_vote_update(data: Dict[str, Any]):
        """
        Broadcast vote update in real-time.
        
        Event data:
        {
            "solution_id": "uuid",
            "action": "vote_cast|vote_updated|vote_retracted",
            "user_id": "uuid",
            "vote_type": "agree|disagree|abstain",
            "consensus_score": 75.5,
            "votes": {"agree": 10, "disagree": 3, "abstain": 2}
        }
        """
        solution_id = data.get('solution_id')
        action = data.get('action')
        
        logger.info(f"Vote update for {solution_id}: {action}")
        
        from core.websocket import ws_manager
        
        # Broadcast to all watching this solution
        await ws_manager.broadcast_to_solution(
            solution_id,
            {
                "type": SolutionWebSocketHandler.EVENT_VOTE_UPDATE,
                "data": data
            }
        )
        
        # Also notify the solution author
        if data.get('author_id'):
            await ws_manager.send_to_user(
                data['author_id'],
                {
                    "type": "your_solution_received_vote",
                    "data": {
                        "solution_id": solution_id,
                        "vote_type": data.get('vote_type'),
                        "user_id": data.get('user_id')
                    }
                }
            )
    
    @staticmethod
    async def handle_comment_added(data: Dict[str, Any]):
        """
        Broadcast new comment in real-time.
        
        Event data:
        {
            "solution_id": "uuid",
            "comment_id": "uuid",
            "author_id": "uuid",
            "author_name": "John Doe",
            "body": "Great solution!",
            "parent_id": "uuid or null"
        }
        """
        solution_id = data.get('solution_id')
        
        logger.info(f"New comment on {solution_id}")
        
        from core.websocket import ws_manager
        
        # Broadcast to solution watchers
        await ws_manager.broadcast_to_solution(
            solution_id,
            {
                "type": SolutionWebSocketHandler.EVENT_COMMENT_ADDED,
                "data": data
            }
        )
        
        # Notify solution author
        if data.get('author_id'):
            await ws_manager.send_to_user(
                data['author_id'],
                {
                    "type": "your_solution_received_comment",
                    "data": {
                        "solution_id": solution_id,
                        "comment_id": data.get('comment_id'),
                        "commenter_name": data.get('author_name')
                    }
                }
            )
    
    @staticmethod
    async def handle_status_changed(data: Dict[str, Any]):
        """
        Broadcast status change.
        
        Event data:
        {
            "solution_id": "uuid",
            "old_status": "draft",
            "new_status": "published",
            "actor_id": "uuid"
        }
        """
        solution_id = data.get('solution_id')
        
        logger.info(f"Solution {solution_id} status changed: {data.get('new_status')}")
        
        from core.websocket import ws_manager
        
        await ws_manager.broadcast_to_solution(
            solution_id,
            {
                "type": SolutionWebSocketHandler.EVENT_STATUS_CHANGED,
                "data": data
            }
        )
    
    @staticmethod
    async def handle_featured(data: Dict[str, Any]):
        """
        Broadcast feature/unfeature.
        
        Event data:
        {
            "solution_id": "uuid",
            "is_featured": true,
            "actor_id": "uuid"
        }
        """
        solution_id = data.get('solution_id')
        is_featured = data.get('is_featured')
        
        logger.info(f"Solution {solution_id} featured: {is_featured}")
        
        from core.websocket import ws_manager
        
        # Broadcast to all users
        await ws_manager.broadcast_global(
            {
                "type": SolutionWebSocketHandler.EVENT_FEATURED,
                "data": data
            }
        )


# ============== FRONTEND SUBSCRIPTIONS ==============

"""
Frontend usage example:

```javascript
import { useWebSocket } from '../context/WebSocketContext';

const SolutionDetailPage = () => {
  const { subscribe, unsubscribe } = useWebSocket();
  const [voteCount, setVoteCount] = useState(0);
  
  useEffect(() => {
    // Subscribe to vote updates for this solution
    subscribe(`solution:${solutionId}:vote_update`, (data) => {
      setVoteCount(data.data.votes.agree);
    });
    
    subscribe(`solution:${solutionId}:comment_added`, (data) => {
      addCommentToList(data.data);
    });
    
    return () => {
      unsubscribe(`solution:${solutionId}:vote_update`);
      unsubscribe(`solution:${solutionId}:comment_added`);
    };
  }, [solutionId]);
  
  // ... render
};
```

Event channels:
- `solution:{id}:vote_updated` - Vote count changes
- `solution:{id}:comment_added` - New comment
- `solution:{id}:comment_deleted` - Comment removed
- `solution:{id}:status_changed` - Status changed
- `solution:{id}:featured` - Featured badge changed
- `hub:{hubId}:solution_created` - New solution in hub
- `feed:solution_featured` - Featured solution in feed
"""


# Export for easy importing
solution_ws_handler = SolutionWebSocketHandler()