"""
SolutionService - Core CRUD and business logic for GCN Solutions module
Version: 1.0.0
Date: 2026-04-15

This service provides enterprise-grade solution management with:
- Proper validation and sanitization
- Soft delete support
- Edit history tracking
- Authorization checks
- Audit logging
- Event emission

NOTE: This is a new service layer that should be used by route handlers.
Business logic should NOT remain in route handlers.
"""

from core.database import db
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple
import uuid
import html
import logging
import re

logger = logging.getLogger(__name__)

# Allowed HTML tags for content sanitization
ALLOWED_TAGS = ['p', 'br', 'strong', 'em', 'u', 'h1', 'h2', 'h3', 'ul', 'ol', 'li', 'a', 'code', 'blockquote']
ALLOWED_ATTRS = {'a': ['href', 'title']}


class SolutionService:
    """
    Enterprise service for Solution CRUD operations.
    Use this service for all solution-related business logic.
    """
    
    @staticmethod
    async def create_solution(
        author_id: str,
        author_data: dict,
        data: dict
    ) -> dict:
        """
        Create a new solution.
        
        Args:
            author_id: UUID of the creating user
            author_data: Dict with user details (full_name, sector, etc.)
            data: Solution data dict with title, body, sector_tags, metric_category, etc.
            
        Returns:
            Created solution document
            
        Raises:
            ValueError: If validation fails
        """
        # Validate required fields
        if not data.get('title') or len(data['title'].strip()) < 10:
            raise ValueError("Title must be at least 10 characters")
        
        if not data.get('body') or len(data['body'].strip()) < 50:
            raise ValueError("Body must be at least 50 characters")
        
        if not data.get('sector_tags') or len(data['sector_tags']) == 0:
            raise ValueError("At least one sector tag is required")
        
        if not data.get('metric_category'):
            raise ValueError("Metric category is required")
        
        # Sanitize inputs
        title = html.escape(data['title'].strip())
        body = SolutionService._sanitize_body(data['body'].strip())
        
        solution_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        solution_doc = {
            "id": solution_id,
            "title": title,
            "body": body,
            "sector_tags": data['sector_tags'],
            "metric_category": data['metric_category'],
            "tags": data.get('tags', []),
            "status": "active",
            "visibility": data.get('visibility', 'public'),
            "consensus_score": 0.0,
            "votes": {"agree": 0, "disagree": 0, "abstain": 0},
            "sector_votes": {
                s: {"agree": 0, "disagree": 0, "abstain": 0} 
                for s in ['A', 'B', 'C', 'D', 'E', 'F', 'G']
            },
            "created_by": author_id,
            "created_by_name": author_data.get('full_name', 'Unknown'),
            "created_by_sector": author_data.get('sector', 'B'),
            "created_at": now,
            "updated_at": now,
            "published_at": now,  # Auto-publish on creation
            "version": 1,
            "deleted_at": None,  # Soft delete support
            "collaborators": [author_id],
            "pledges": [],
            "fork_of": None,
            "view_count": 0,
            "share_count": 0,
            "comments_count": 0,
            "bookmark_count": 0,
            "reaction_count": 0,
            "vote_count": 0,
            "hub_id": data.get('hub_id'),
            "mission_id": data.get('mission_id'),
            "is_featured": False,
            "is_pinned": False,
            "images": data.get('images', []),
            "videos": data.get('videos', []),
            "documents": data.get('documents', []),
            "books": data.get('books', []),
            "attachments": data.get('attachments', []),
            "metadata": data.get('metadata', {}),
        }
        
        await db.solutions.insert_one(solution_doc)
        
        # Update user solutions count
        await db.users.update_one(
            {"id": author_id},
            {"$inc": {"solutions_count": 1}}
        )
        
        # Index in search - Real-time indexing
        try:
            from services.search_service import search_service
            await search_service.index_document(
                'solutions',
                {
                    'id': solution_id,
                    'title': title,
                    'excerpt': body[:300] if body else '',
                    'tags': data.get('tags', []),
                    'author_name': author_data.get('full_name', 'Unknown'),
                    'hub_name': data.get('hub_name', ''),
                    'status': 'active',
                    'vote_count': 0,
                    'comment_count': 0,
                    'visibility': data.get('visibility', 'public'),
                    'sector': data.get('sector_tags', []),
                    'published_at': int(datetime.now(timezone.utc).timestamp())
                }
            )
            logger.info(f"Solution indexed for search: {solution_id}")
        except Exception as e:
            logger.warning(f"Failed to index solution in search: {e}")
        
        # Log creation in audit
        await SolutionService._log_audit(
            solution_id=solution_id,
            actor_id=author_id,
            action="created",
            metadata={"title": title}
        )
        
        logger.info(f"Solution created: {solution_id} by {author_id}")
        
        # Emit event for real-time updates
        await SolutionService._emit_event("solution_created", {
            "solution_id": solution_id,
            "author_id": author_id,
            "sector_tags": data['sector_tags']
        })
        
        return {k: v for k, v in solution_doc.items() if k != "_id"}
    
    @staticmethod
    async def update_solution(
        solution_id: str,
        actor_id: str,
        data: dict,
        change_note: Optional[str] = None
    ) -> dict:
        """
        Update an existing solution.
        
        Args:
            solution_id: UUID of the solution
            actor_id: UUID of the user making the update
            data: Fields to update
            change_note: Optional note describing changes (for history)
            
        Returns:
            Updated solution document
            
        Raises:
            ValueError: If validation fails
            PermissionError: If actor is not authorized
        """
        solution = await db.solutions.find_one({"id": solution_id})
        
        if not solution:
            raise ValueError("Solution not found")
        
        if solution.get('deleted_at'):
            raise ValueError("Solution has been deleted")
        
        # Authorization check - author or collaborator
        is_author = solution['created_by'] == actor_id
        is_collaborator = actor_id in solution.get('collaborators', [])
        
        if not (is_author or is_collaborator):
            raise PermissionError("Not authorized to update this solution")
        
        # Prepare update
        update_data = {}
        now = datetime.now(timezone.utc).isoformat()
        
        # Save current version to history before updating
        await SolutionService._save_version_history(
            solution_id=solution_id,
            author_id=actor_id,
            previous_version=solution,
            change_note=change_note
        )
        
        # Update fields
        if 'title' in data:
            title = html.escape(data['title'].strip())
            if len(title) < 10:
                raise ValueError("Title must be at least 10 characters")
            update_data['title'] = title
        
        if 'body' in data:
            body = SolutionService._sanitize_body(data['body'].strip())
            if len(body) < 50:
                raise ValueError("Body must be at least 50 characters")
            update_data['body'] = body
        
        if 'sector_tags' in data:
            if not data['sector_tags']:
                raise ValueError("At least one sector tag is required")
            update_data['sector_tags'] = data['sector_tags']
        
        if 'metric_category' in data:
            update_data['metric_category'] = data['metric_category']
        
        if 'tags' in data:
            update_data['tags'] = data['tags']
        
        if 'visibility' in data:
            if data['visibility'] not in ['public', 'hub_only', 'private']:
                raise ValueError("Invalid visibility value")
            update_data['visibility'] = data['visibility']
        
        if 'hub_id' in data:
            update_data['hub_id'] = data['hub_id']
        
        if 'mission_id' in data:
            update_data['mission_id'] = data['mission_id']
        
        # Always update version and timestamp
        current_version = solution.get('version', 1)
        update_data['version'] = current_version + 1
        update_data['updated_at'] = now
        
        # Apply update
        await db.solutions.update_one(
            {"id": solution_id},
            {"$set": update_data}
        )
        
        # Log update in audit
        await SolutionService._log_audit(
            solution_id=solution_id,
            actor_id=actor_id,
            action="updated",
            metadata={"changes": list(update_data.keys()), "note": change_note}
        )
        
        # Index update in search - Real-time indexing
        try:
            from services.search_service import search_service
            # Fetch updated solution for search indexing
            updated = await db.solutions.find_one({"id": solution_id})
            if updated:
                await search_service.index_document(
                    'solutions',
                    {
                        'id': solution_id,
                        'title': updated.get('title', ''),
                        'excerpt': (updated.get('body', '') or '')[:300],
                        'tags': updated.get('tags', []),
                        'author_name': updated.get('created_by_name', ''),
                        'status': updated.get('status', 'active'),
                        'vote_count': updated.get('vote_count', 0),
                        'comment_count': updated.get('comments_count', 0),
                        'visibility': updated.get('visibility', 'public'),
                        'sector': updated.get('sector_tags', []),
                        'published_at': int(datetime.now(timezone.utc).timestamp())
                    }
                )
                logger.info(f"Solution updated in search index: {solution_id}")
        except Exception as e:
            logger.warning(f"Failed to update solution in search index: {e}")
        
        logger.info(f"Solution updated: {solution_id} by {actor_id}")
        
        # Emit event
        await SolutionService._emit_event("solution_updated", {
            "solution_id": solution_id,
            "actor_id": actor_id,
            "version": update_data['version']
        })
        
        return await db.solutions.find_one({"id": solution_id}, {"_id": 0})
    
    @staticmethod
    async def delete_solution(
        solution_id: str,
        actor_id: str
    ) -> bool:
        """
        Soft delete a solution.
        
        Args:
            solution_id: UUID of the solution
            actor_id: UUID of the user deleting
            
        Returns:
            True if successful
            
        Raises:
            ValueError: If solution not found
            PermissionError: If actor is not authorized
        """
        solution = await db.solutions.find_one({"id": solution_id})
        
        if not solution:
            raise ValueError("Solution not found")
        
        if solution.get('deleted_at'):
            raise ValueError("Solution already deleted")
        
        # Authorization - author or admin can delete
        is_author = solution['created_by'] == actor_id
        
        # Check if actor is admin
        actor = await db.users.find_one({"id": actor_id})
        is_admin = actor.get('is_admin', False) if actor else False
        
        if not (is_author or is_admin):
            raise PermissionError("Not authorized to delete this solution")
        
        # Soft delete
        now = datetime.now(timezone.utc).isoformat()
        await db.solutions.update_one(
            {"id": solution_id},
            {"$set": {"deleted_at": now, "status": "deleted"}}
        )
        
        # Log deletion
        await SolutionService._log_audit(
            solution_id=solution_id,
            actor_id=actor_id,
            action="deleted",
            metadata={"reason": "user_deleted"}
        )
        
        # Update user solutions count
        await db.users.update_one(
            {"id": solution['created_by']},
            {"$inc": {"solutions_count": -1}}
        )
        
        # Remove from search index - Real-time indexing
        try:
            from services.search_service import search_service
            await search_service.delete_document('solutions', solution_id)
            logger.info(f"Solution removed from search index: {solution_id}")
        except Exception as e:
            logger.warning(f"Failed to remove solution from search index: {e}")
        
        logger.info(f"Solution soft-deleted: {solution_id} by {actor_id}")
        
        # Emit event
        await SolutionService._emit_event("solution_deleted", {
            "solution_id": solution_id,
            "actor_id": actor_id
        })
        
        return True
    
    @staticmethod
    async def get_solution(
        solution_id: str,
        requester_id: Optional[str] = None
    ) -> dict:
        """
        Get a single solution with visibility checks.
        
        Args:
            solution_id: UUID of the solution
            requester_id: Optional UUID of requesting user
            
        Returns:
            Solution document
            
        Raises:
            ValueError: If solution not found or not accessible
        """
        solution = await db.solutions.find_one({"id": solution_id}, {"_id": 0})
        
        if not solution:
            raise ValueError("Solution not found")
        
        # Check soft delete
        if solution.get('deleted_at'):
            raise ValueError("Solution not found")
        
        # Check visibility
        visibility = solution.get('visibility', 'public')
        
        if visibility == 'private':
            # Only author can see
            if not requester_id or solution['created_by'] != requester_id:
                raise ValueError("Solution not found")
        
        elif visibility == 'hub_only':
            # Check hub membership (simplified - would need hub logic)
            if not requester_id:
                raise ValueError("Solution not found")
        
        # Increment view count
        await db.solutions.update_one(
            {"id": solution_id},
            {"$inc": {"view_count": 1}}
        )
        
        # Get collaborator details
        collaborator_ids = solution.get('collaborators', [])
        if collaborator_ids:
            collaborators = await db.users.find(
                {"id": {"$in": collaborator_ids}},
                {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1, "sector": 1}
            ).to_list(100)
            solution['collaborators_details'] = collaborators
        else:
            solution['collaborators_details'] = []
        
        # Get related solutions
        related = await db.solutions.find(
            {
                "id": {"$ne": solution_id},
                "status": "active",
                "deleted_at": None,
                "$or": [
                    {"sector_tags": {"$in": solution.get('sector_tags', [])}},
                    {"metric_category": solution.get('metric_category')}
                ]
            },
            {"_id": 0, "id": 1, "title": 1, "sector_tags": 1, "metric_category": 1, 
             "consensus_score": 1, "created_at": 1, "vote_count": 1}
        ).sort("consensus_score", -1).limit(5).to_list(5)
        
        solution['related_solutions'] = related
        
        return solution
    
    @staticmethod
    async def list_solutions(
        filters: dict,
        pagination: dict,
        requester_id: Optional[str] = None
    ) -> Tuple[List[dict], int]:
        """
        List solutions with filtering, sorting, and pagination.
        
        Args:
            filters: Dict with filter options (sector, metric, status, etc.)
            pagination: Dict with page, limit, sort options
            requester_id: Optional UUID of requesting user
            
        Returns:
            Tuple of (solutions list, total count)
        """
        query = {"deleted_at": None}  # Always exclude soft-deleted
        
        # Apply filters
        if filters.get('sector'):
            query['sector_tags'] = filters['sector']
        
        if filters.get('metric'):
            query['metric_category'] = filters['metric']
        
        if filters.get('status'):
            query['status'] = filters['status']
        else:
            query['status'] = 'active'  # Default to active only
        
        if filters.get('hub_id'):
            query['hub_id'] = filters['hub_id']
        
        if filters.get('mission_id'):
            query['mission_id'] = filters['mission_id']
        
        if filters.get('author_id'):
            query['created_by'] = filters['author_id']
        
        if filters.get('visibility'):
            query['visibility'] = filters['visibility']
        
        # Sorting
        sort_field = pagination.get('sort_field', 'created_at')
        sort_order = pagination.get('sort_order', -1)
        
        # Pagination
        page = pagination.get('page', 1)
        limit = min(pagination.get('limit', 20), 50)  # Max 50 per page
        skip = (page - 1) * limit
        
        # Execute query
        solutions = await db.solutions.find(
            query,
            {"_id": 0}
        ).sort(sort_field, sort_order).skip(skip).limit(limit).to_list(limit)
        
        total = await db.solutions.count_documents(query)
        
        return solutions, total
    
    @staticmethod
    async def search_solutions(
        query: str,
        filters: dict,
        pagination: dict
    ) -> Tuple[List[dict], int]:
        """
        Full-text search solutions.
        
        Args:
            query: Search query string
            filters: Additional filters
            pagination: Pagination options
            
        Returns:
            Tuple of (results list, total count)
        """
        # Build search query
        search_query = {
            "deleted_at": None,
            "status": "active"
        }
        
        # Add text search
        if query:
            search_query["$text"] = {"$search": query}
        
        # Additional filters
        if filters.get('sector'):
            search_query['sector_tags'] = filters['sector']
        
        if filters.get('metric'):
            search_query['metric_category'] = filters['metric']
        
        # Pagination
        page = pagination.get('page', 1)
        limit = min(pagination.get('limit', 20), 50)
        skip = (page - 1) * limit
        
        # Execute
        if query:
            # Text search with score
            solutions = await db.solutions.find(
                search_query,
                {"_id": 0, "score": {"$meta": "textScore"}}
            ).sort(
                [("score", {"$meta": "textScore"})]
            ).skip(skip).limit(limit).to_list(limit)
        else:
            solutions = await db.solutions.find(
                search_query,
                {"_id": 0}
            ).skip(skip).limit(limit).to_list(limit)
        
        total = await db.solutions.count_documents(search_query)
        
        return solutions, total
    
    @staticmethod
    async def change_solution_status(
        solution_id: str,
        actor_id: str,
        new_status: str,
        note: Optional[str] = None
    ) -> dict:
        """
        Change solution status (moderator/admin only).
        
        Args:
            solution_id: UUID of the solution
            actor_id: UUID of the user changing status
            new_status: New status (draft, published, under_review, approved, implemented, archived, rejected)
            note: Optional note describing the change
            
        Returns:
            Updated solution document
            
        Raises:
            PermissionError: If actor is not admin/hub_admin
        """
        valid_statuses = ['draft', 'published', 'under_review', 'approved', 'implemented', 'archived', 'rejected']
        
        if new_status not in valid_statuses:
            raise ValueError(f"Invalid status. Must be one of: {', '.join(valid_statuses)}")
        
        # Check permission - must be admin or hub admin
        actor = await db.users.find_one({"id": actor_id})
        
        if not actor:
            raise ValueError("User not found")
        
        is_admin = actor.get('is_admin', False)
        
        # For now, only admins can change status
        if not is_admin:
            raise PermissionError("Not authorized to change solution status")
        
        solution = await db.solutions.find_one({"id": solution_id})
        
        if not solution:
            raise ValueError("Solution not found")
        
        old_status = solution.get('status', 'draft')
        
        # Update status
        await db.solutions.update_one(
            {"id": solution_id},
            {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Log status change
        await SolutionService._log_audit(
            solution_id=solution_id,
            actor_id=actor_id,
            action="status_changed",
            metadata={
                "old_status": old_status,
                "new_status": new_status,
                "note": note
            }
        )
        
        # Emit notification to author
        await SolutionService._emit_event("solution_status_changed", {
            "solution_id": solution_id,
            "old_status": old_status,
            "new_status": new_status,
            "author_id": solution['created_by']
        })
        
        return await db.solutions.find_one({"id": solution_id}, {"_id": 0})
    
    @staticmethod
    async def feature_solution(
        solution_id: str,
        actor_id: str,
        featured: bool
    ) -> dict:
        """
        Feature or unfeature a solution (admin only).
        
        Args:
            solution_id: UUID of the solution
            actor_id: UUID of the admin
            featured: True to feature, False to unfeature
            
        Returns:
            Updated solution document
        """
        # Check admin permission
        actor = await db.users.find_one({"id": actor_id})
        
        if not actor or not actor.get('is_admin', False):
            raise PermissionError("Only admins can feature solutions")
        
        await db.solutions.update_one(
            {"id": solution_id},
            {"$set": {
                "is_featured": featured,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        await SolutionService._log_audit(
            solution_id=solution_id,
            actor_id=actor_id,
            action="featured" if featured else "unfeatured",
            metadata={}
        )
        
        return await db.solutions.find_one({"id": solution_id}, {"_id": 0})
    
    # ============== PRIVATE HELPER METHODS ==============
    
    @staticmethod
    def _sanitize_body(body: str) -> str:
        """
        Sanitize HTML content to prevent XSS.
        Removes dangerous tags and attributes while preserving formatting.
        """
        # Simple sanitization - remove script tags and event handlers
        # For production, use a proper HTML sanitizer library
        import re
        
        # Remove script tags and content
        body = re.sub(r'<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>', '', body, flags=re.IGNORECASE)
        
        # Remove event handlers
        body = re.sub(r'\s*on\w+\s*=\s*["\'][^"\']*["\']', '', body, flags=re.IGNORECASE)
        
        # Remove javascript: URLs
        body = re.sub(r'javascript:', '', body, flags=re.IGNORECASE)
        
        return body
    
    @staticmethod
    async def _save_version_history(
        solution_id: str,
        author_id: str,
        previous_version: dict,
        change_note: Optional[str]
    ):
        """Save current version to history before update"""
        history_doc = {
            "id": str(uuid.uuid4()),
            "solution_id": solution_id,
            "author_id": author_id,
            "version": previous_version.get('version', 1),
            "title": previous_version.get('title'),
            "body": previous_version.get('body'),
            "sector_tags": previous_version.get('sector_tags'),
            "metric_category": previous_version.get('metric_category'),
            "change_note": change_note,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.solution_history.insert_one(history_doc)
    
    @staticmethod
    async def _log_audit(
        solution_id: str,
        actor_id: str,
        action: str,
        metadata: dict
    ):
        """Log action to audit log"""
        audit_doc = {
            "id": str(uuid.uuid4()),
            "solution_id": solution_id,
            "actor_id": actor_id,
            "action": action,
            "metadata": metadata,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.solution_audit_logs.insert_one(audit_doc)
    
    @staticmethod
    async def _emit_event(event_type: str, data: dict):
        """Emit real-time event for WebSocket broadcasting"""
        try:
            from core.websocket import ws_manager
            await ws_manager.broadcast_to_solution(event_type, data)
        except Exception as e:
            logger.warning(f"Could not emit event {event_type}: {e}")


# Export for easy importing
solution_service = SolutionService()