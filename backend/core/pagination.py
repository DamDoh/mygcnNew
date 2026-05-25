"""
Standardized Pagination Utility for GCN API
Ensures consistent pagination across all endpoints
"""
from typing import Dict, Any, Tuple, Optional
from pydantic import BaseModel, Field
from fastapi import Query

class PaginationParams(BaseModel):
    """Standard pagination parameters"""
    page: int = Field(default=1, ge=1, description="Page number (1-based)")
    per_page: int = Field(default=20, ge=1, le=100, description="Items per page (max 100)")
    sort_by: Optional[str] = Field(default=None, description="Field to sort by")
    sort_order: str = Field(default="desc", regex="^(asc|desc)$", description="Sort order")

class PaginationMeta(BaseModel):
    """Standard pagination metadata"""
    page: int
    per_page: int
    total: int
    total_pages: int
    has_next: bool
    has_prev: bool
    next_page: Optional[int] = None
    prev_page: Optional[int] = None

class PaginatedResponse(BaseModel):
    """Standard paginated response wrapper"""
    data: list
    pagination: PaginationMeta

def get_pagination_params(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page (max 100)")
) -> Tuple[int, int]:
    """
    Dependency for consistent pagination parameters.

    Returns:
        Tuple of (skip, limit) for database queries
    """
    skip = (page - 1) * per_page
    return skip, per_page

def create_pagination_meta(
    page: int,
    per_page: int,
    total: int
) -> PaginationMeta:
    """
    Create standardized pagination metadata.

    Args:
        page: Current page (1-based)
        per_page: Items per page
        total: Total number of items

    Returns:
        PaginationMeta object
    """
    total_pages = (total + per_page - 1) // per_page  # Ceiling division

    return PaginationMeta(
        page=page,
        per_page=per_page,
        total=total,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
        next_page=page + 1 if page < total_pages else None,
        prev_page=page - 1 if page > 1 else None
    )

def paginate_results(
    items: list,
    page: int = 1,
    per_page: int = 20,
    total_override: Optional[int] = None
) -> PaginatedResponse:
    """
    Wrap results in standardized pagination response.

    Args:
        items: List of items for current page
        page: Current page number
        per_page: Items per page
        total_override: Override total count (useful for cursor pagination)

    Returns:
        PaginatedResponse with data and pagination metadata
    """
    total = total_override if total_override is not None else len(items)
    pagination = create_pagination_meta(page, per_page, total)

    return PaginatedResponse(
        data=items,
        pagination=pagination
    )

# Common sort options
SORT_OPTIONS = {
    "created_at": {"field": "created_at", "default_order": "desc"},
    "updated_at": {"field": "updated_at", "default_order": "desc"},
    "name": {"field": "name", "default_order": "asc"},
    "title": {"field": "title", "default_order": "asc"},
    "trust_score": {"field": "trust_score", "default_order": "desc"},
    "impact_points": {"field": "impact_points", "default_order": "desc"},
    "views": {"field": "view_count", "default_order": "desc"},
    "votes": {"field": "vote_count", "default_order": "desc"}
}

def validate_sort_params(sort_by: Optional[str], sort_order: str) -> Tuple[Optional[str], int]:
    """
    Validate and normalize sort parameters.

    Args:
        sort_by: Field to sort by
        sort_order: Sort order ("asc" or "desc")

    Returns:
        Tuple of (sort_field, sort_direction) for MongoDB
    """
    if not sort_by or sort_by not in SORT_OPTIONS:
        return None, -1  # Default: no sorting

    sort_config = SORT_OPTIONS[sort_by]
    actual_order = sort_order if sort_order in ["asc", "desc"] else sort_config["default_order"]

    # Convert to MongoDB sort direction (1 for asc, -1 for desc)
    mongo_direction = 1 if actual_order == "asc" else -1

    return sort_config["field"], mongo_direction