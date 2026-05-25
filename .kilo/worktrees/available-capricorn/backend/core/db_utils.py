"""
Database Utility Functions for GCN
Common database operations and query helpers
"""
import logging
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)


class QueryBuilder:
    """
    Fluent query builder for common MongoDB operations.
    Helps prevent N+1 queries and ensures consistent patterns.
    """
    
    def __init__(self, collection_name: str):
        self.collection_name = collection_name
        self._filter: Dict[str, Any] = {}
        self._projection: Dict[str, int] = {}
        self._sort: List[tuple] = []
        self._limit_value: Optional[int] = None
        self._skip_value: Optional[int] = None
    
    def filter(self, **kwargs) -> 'QueryBuilder':
        """Add filter conditions"""
        self._filter.update(kwargs)
        return self
    
    def filter_in(self, field: str, values: List[Any]) -> 'QueryBuilder':
        """Add $in filter"""
        self._filter[field] = {"$in": values}
        return self
    
    def filter_range(self, field: str, min_val: Any = None, max_val: Any = None) -> 'QueryBuilder':
        """Add $gte/$lte filter"""
        range_filter = {}
        if min_val is not None:
            range_filter["$gte"] = min_val
        if max_val is not None:
            range_filter["$lte"] = max_val
        if range_filter:
            self._filter[field] = range_filter
        return self
    
    def project(self, *fields: str) -> 'QueryBuilder':
        """Add projection (field selection)"""
        self._projection = {f: 1 for f in fields}
        return self
    
    def exclude(self, *fields: str) -> 'QueryBuilder':
        """Add exclusion projection"""
        self._projection = {f: 0 for f in fields}
        return self
    
    def sort(self, field: str, ascending: bool = True) -> 'QueryBuilder':
        """Add sort"""
        self._sort.append((field, 1 if ascending else -1))
        return self
    
    def limit(self, value: int) -> 'QueryBuilder':
        """Add limit"""
        self._limit_value = value
        return self
    
    def skip(self, value: int) -> 'QueryBuilder':
        """Add skip"""
        self._skip_value = value
        return self
    
    def paginate(self, page: int, per_page: int) -> 'QueryBuilder':
        """Add pagination"""
        self._skip_value = (page - 1) * per_page
        self._limit_value = per_page
        return self
    
    async def execute(self, db: AsyncIOMotorDatabase) -> List[Dict[str, Any]]:
        """Execute query and return results"""
        collection = db[self.collection_name]
        query = collection.find(self._filter, self._projection)
        
        if self._sort:
            query = query.sort(self._sort)
        if self._skip_value is not None:
            query = query.skip(self._skip_value)
        if self._limit_value is not None:
            query = query.limit(self._limit_value)
        
        return await query.to_list(length=self._limit_value or 100)
    
    async def execute_one(self, db: AsyncIOMotorDatabase) -> Optional[Dict[str, Any]]:
        """Execute query and return single result"""
        collection = db[self.collection_name]
        query = collection.find_one(self._filter, self._projection)
        return await query
    
    async def count(self, db: AsyncIOMotorDatabase) -> int:
        """Count matching documents"""
        collection = db[self.collection_name]
        return await collection.count_documents(self._filter)


async def paginate_results(
    db: AsyncIOMotorDatabase,
    collection_name: str,
    filter_dict: Dict[str, Any],
    page: int = 1,
    per_page: int = 20,
    sort_field: str = "created_at",
    sort_desc: bool = True
) -> Dict[str, Any]:
    """
    Standardized pagination helper.
    
    Returns:
        Dictionary with items, total, page, per_page, pages
    """
    collection = db[collection_name]
    
    # Get total count
    total = await collection.count_documents(filter_dict)
    
    # Calculate skip
    skip = (page - 1) * per_page
    
    # Get items
    sort_order = -1 if sort_desc else 1
    cursor = collection.find(filter_dict).sort(sort_field, sort_order).skip(skip).limit(per_page)
    items = await cursor.to_list(length=per_page)
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page
    }


async def bulk_upsert(
    db: AsyncIOMotorDatabase,
    collection_name: str,
    operations: List[Dict[str, Any]],
    ordered: bool = False
) -> Dict[str, Any]:
    """
    Perform bulk upsert operations.
    
    Args:
        db: Database instance
        collection_name: Name of collection
        operations: List of operations with 'filter', 'update', 'upsert' keys
        ordered: Whether to perform ordered bulk write
    
    Returns:
        Dictionary with inserted, matched, modified, upserted counts
    """
    from motor.motor_asyncio import AsyncIOMotorBulkExecutionResult
    
    collection = db[collection_name]
    bulk_ops = []
    
    for op in operations:
        filter_doc = op.get("filter", {})
        update_doc = op.get("update", {})
        upsert = op.get("upsert", False)
        
        if upsert:
            bulk_ops.append({
                "update_one": [filter_doc, {"$set": update_doc}, {"upsert": True}]
            })
        else:
            bulk_ops.append({
                "update_one": [filter_doc, {"$set": update_doc}]
            })
    
    if not bulk_ops:
        return {"inserted": 0, "matched": 0, "modified": 0, "upserted": 0}
    
    result = await collection.bulk_write(bulk_ops, ordered=ordered)
    
    return {
        "inserted": result.inserted_count,
        "matched": result.matched_count,
        "modified": result.modified_count,
        "upserted": len(result.upserted_ids) if result.upserted_ids else 0
    }


def create_timestamp() -> str:
    """Create UTC timestamp in ISO format"""
    return datetime.now(timezone.utc).isoformat()


def parse_timestamp(timestamp_str: str) -> Optional[datetime]:
    """Parse ISO timestamp string to datetime"""
    try:
        return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return None
