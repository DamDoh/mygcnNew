"""
Analytics Events API
Records user engagement and interaction events to MongoDB for dashboard analytics
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import Field
import logging

from core.database import db
from core.auth import get_current_user, get_current_user_optional
from models.schemas import (
    AnalyticsEventCreate,
    AnalyticsEventResponse,
    AnalyticsEventBatchCreate,
    AnalyticsEventBatchResponse,
    AnalyticsSummary,
    UserProfile,
)

router = APIRouter(prefix="/analytics", tags=["Analytics Events"])
logger = logging.getLogger(__name__)


async def _enrich_event_data(event: AnalyticsEventCreate, current_user: Optional[dict]) -> dict:
    """Enrich event data with user info, session, and device details"""
    now = datetime.now(timezone.utc).isoformat()
    enriched = {
        "event_type": event.event_type,
        "feature": event.feature,
        "action": event.action,
        "category": event.category,
        "label": event.label,
        "value": event.value,
        "metadata": event.metadata or {},
        "session_id": event.session_id,
        "page_url": event.page_url,
        "referrer": event.referrer,
        "user_agent": event.user_agent,
        "device_type": event.device_type,
        "browser": event.browser,
        "os": event.os,
        "country": event.country,
        "city": event.city,
        "timestamp": event.timestamp or now,
        "created_at": now,
    }

    if current_user:
        enriched["user_id"] = current_user.get("id")
        if not enriched.get("country"):
            enriched["country"] = current_user.get("country")
        if not enriched.get("city"):
            enriched["city"] = current_user.get("city")

    return enriched


@router.post("/event", response_model=AnalyticsEventResponse, status_code=201)
async def record_analytics_event(
    event: AnalyticsEventCreate,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """
    Record a single analytics event.
    """
    try:
        enriched_event = await _enrich_event_data(event, current_user)

        result = await db.analytics_events.insert_one(enriched_event)
        enriched_event["id"] = str(result.inserted_id)

        logger.info(
            f"Analytics event recorded: {event.event_type} "
            f"(feature={event.feature}, user={enriched_event.get('user_id')})"
        )

        return AnalyticsEventResponse(**enriched_event)

    except Exception as e:
        logger.error(f"Failed to record analytics event: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to record event: {str(e)}")


@router.post("/events/batch", response_model=AnalyticsEventBatchResponse, status_code=201)
async def record_analytics_events_batch(
    batch: AnalyticsEventBatchCreate,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """
    Record multiple analytics events in a single batch.
    """
    try:
        enriched_events = []
        for event in batch.events:
            enriched = await _enrich_event_data(event, current_user)
            enriched_events.append(enriched)

        if enriched_events:
            result = await db.analytics_events.insert_many(enriched_events)
            event_ids = [str(id) for id in result.inserted_ids]
        else:
            event_ids = []

        logger.info(f"Batch recorded {len(enriched_events)} analytics events")

        return AnalyticsEventBatchResponse(
            recorded=len(enriched_events),
            failed=0,
            event_ids=event_ids,
            errors=None
        )

    except Exception as e:
        logger.error(f"Failed to record analytics events batch: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to record batch: {str(e)}")


@router.post("/interaction", response_model=AnalyticsEventResponse, status_code=201)
async def record_search_interaction(
    event: AnalyticsEventCreate,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """
    Record a search interaction event.
    Backward-compatible endpoint that mirrors /search/interaction behavior.
    """
    if not event.category:
        event.category = "search"
    if not event.event_type:
        event.event_type = "interaction"

    return await record_analytics_event(event, current_user)


@router.get("/events", response_model=List[AnalyticsEventResponse])
async def get_analytics_events(
    event_type: Optional[str] = None,
    feature: Optional[str] = None,
    category: Optional[str] = None,
    user_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieve analytics events with optional filtering.
    """
    try:
        query = {}

        if event_type:
            query["event_type"] = event_type
        if feature:
            query["feature"] = feature
        if category:
            query["category"] = category
        if user_id:
            query["user_id"] = user_id

        if start_date or end_date:
            timestamp_filter = {}
            if start_date:
                timestamp_filter["$gte"] = start_date
            if end_date:
                timestamp_filter["$lte"] = end_date
            query["timestamp"] = timestamp_filter

        cursor = db.analytics_events.find(query).sort("timestamp", -1).skip(offset).limit(limit)
        events = await cursor.to_list(length=limit)

        for event in events:
            event["id"] = str(event["_id"])
            del event["_id"]

        return [AnalyticsEventResponse(**event) for event in events]

    except Exception as e:
        logger.error(f"Failed to retrieve analytics events: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to retrieve events: {str(e)}")


@router.get("/summary", response_model=AnalyticsSummary)
async def get_analytics_summary(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Get analytics summary statistics for the leadership engagement dashboard.
    """
    try:
        match_stage = {"$match": {}}

        if start_date or end_date:
            timestamp_filter = {}
            if start_date:
                timestamp_filter["$gte"] = start_date
            if end_date:
                timestamp_filter["$lte"] = end_date
            match_stage["$match"]["timestamp"] = timestamp_filter

        pipeline = [
            match_stage,
            {
                "$facet": {
                    "total_events": [{"$count": "count"}],
                    "events_by_type": [
                        {"$group": {"_id": "$event_type", "count": {"$sum": 1}}},
                        {"$sort": {"count": -1}}
                    ],
                    "events_by_feature": [
                        {"$match": {"feature": {"$ne": None, "$exists": True}}},
                        {"$group": {"_id": "$feature", "count": {"$sum": 1}}},
                        {"$sort": {"count": -1}},
                        {"$limit": 10}
                    ],
                    "events_by_category": [
                        {"$match": {"category": {"$ne": None, "$exists": True}}},
                        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
                        {"$sort": {"count": -1}}
                    ],
                    "unique_sessions": [
                        {"$match": {"session_id": {"$ne": None, "$exists": True}}},
                        {"$group": {"_id": "$session_id"}},
                        {"$count": "count"}
                    ],
                    "unique_users": [
                        {"$match": {"user_id": {"$ne": None, "$exists": True}}},
                        {"$group": {"_id": "$user_id"}},
                        {"$count": "count"}
                    ],
                    "top_pages": [
                        {"$match": {"page_url": {"$ne": None, "$exists": True}}},
                        {"$group": {"_id": "$page_url", "count": {"$sum": 1}}},
                        {"$sort": {"count": -1}},
                        {"$limit": 10}
                    ],
                    "engagement_metrics": [
                        {
                            "$group": {
                                "_id": None,
                                "avg_value": {"$avg": {"$ifNull": ["$value", 0]}},
                                "total_value": {"$sum": {"$ifNull": ["$value", 0]}},
                                "event_count": {"$sum": 1}
                            }
                        }
                    ],
                    "date_range": [
                        {
                            "$group": {
                                "_id": None,
                                "min_date": {"$min": "$timestamp"},
                                "max_date": {"$max": "$timestamp"}
                            }
                        }
                    ]
                }
            }
        ]

        result = await db.analytics_events.aggregate(pipeline).to_list(None)

        if not result or len(result) == 0:
            return AnalyticsSummary(
                total_events=0,
                events_by_type={},
                events_by_feature={},
                events_by_category={},
                unique_sessions=0,
                unique_users=0,
                date_range={"min": None, "max": None},
                top_features=[],
                top_pages=[],
                engagement_metrics={}
            )

        data = result[0]

        events_by_type = {item["_id"]: item["count"] for item in data.get("events_by_type", [])}
        events_by_feature = {item["_id"]: item["count"] for item in data.get("events_by_feature", [])}
        events_by_category = {item["_id"]: item["count"] for item in data.get("events_by_category", [])}

        unique_sessions = data.get("unique_sessions", [{}])[0].get("count", 0) if data.get("unique_sessions") else 0
        unique_users = data.get("unique_users", [{}])[0].get("count", 0) if data.get("unique_users") else 0

        top_features = [
            {"feature": item["_id"], "count": item["count"]}
            for item in data.get("events_by_feature", [])[:10]
        ]

        top_pages = [
            {"page_url": item["_id"], "count": item["count"]}
            for item in data.get("top_pages", [])[:10]
        ]

        engagement_data = data.get("engagement_metrics", [{}])[0] if data.get("engagement_metrics") else {}
        engagement_metrics = {
            "avg_value": engagement_data.get("avg_value", 0),
            "total_value": engagement_data.get("total_value", 0),
            "event_count": engagement_data.get("event_count", 0)
        }

        date_range_data = data.get("date_range", [{}])[0] if data.get("date_range") else {}
        date_range = {
            "min": date_range_data.get("min_date"),
            "max": date_range_data.get("max_date")
        }

        total_events = data.get("total_events", [{}])[0].get("count", 0) if data.get("total_events") else 0

        return AnalyticsSummary(
            total_events=total_events,
            events_by_type=events_by_type,
            events_by_feature=events_by_feature,
            events_by_category=events_by_category,
            unique_sessions=unique_sessions,
            unique_users=unique_users,
            date_range=date_range,
            top_features=top_features,
            top_pages=top_pages,
            engagement_metrics=engagement_metrics
        )

    except Exception as e:
        logger.error(f"Failed to generate analytics summary: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate summary: {str(e)}")



# ============== ADMIN EXPORT ==============

from fastapi.responses import StreamingResponse
import csv
import io
import json
from typing import Literal


@router.get("/admin/export")
async def admin_export_analytics(
    format: Literal["csv", "json"] = "csv",
    type: Literal["events", "summary"] = "events",
    days: int = 30,
    event_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Admin-only export of analytics data.

    Query params:
      format: csv (default) | json
      type:   events (raw rows) | summary (aggregated KPIs)
      days:   look-back window (default 30)
      event_type: optional filter (e.g., "feature_usage")
    """
    if not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")

    if days < 1 or days > 365:
        raise HTTPException(status_code=400, detail="days must be between 1 and 365")

    from datetime import timedelta
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    start_iso = start.isoformat()

    base_query: dict = {"timestamp": {"$gte": start_iso}}
    if event_type:
        base_query["event_type"] = event_type

    if type == "summary":
        # Aggregated KPIs
        total_events = await db.analytics_events.count_documents(base_query)
        unique_users = len(await db.analytics_events.distinct("user_id", base_query))
        # Top event names
        pipe = [
            {"$match": base_query},
            {"$group": {"_id": "$event_name", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 25},
        ]
        top_events_raw = await db.analytics_events.aggregate(pipe).to_list(25)
        top_events = [{"event_name": d["_id"], "count": d["count"]} for d in top_events_raw]
        summary = {
            "window_days": days,
            "from": start_iso,
            "to": end.isoformat(),
            "total_events": total_events,
            "unique_users": unique_users,
            "top_events": top_events,
        }
        if format == "json":
            return summary

        # CSV
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["metric", "value"])
        writer.writerow(["window_days", summary["window_days"]])
        writer.writerow(["from", summary["from"]])
        writer.writerow(["to", summary["to"]])
        writer.writerow(["total_events", summary["total_events"]])
        writer.writerow(["unique_users", summary["unique_users"]])
        writer.writerow([])
        writer.writerow(["event_name", "count"])
        for e in summary["top_events"]:
            writer.writerow([e["event_name"], e["count"]])
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="analytics_summary_{days}d.csv"'}
        )

    # type == "events" — raw rows (capped to 100k)
    cursor = db.analytics_events.find(base_query, {"_id": 0}).sort("timestamp", -1).limit(100000)
    rows = await cursor.to_list(length=100000)

    if format == "json":
        return {"count": len(rows), "events": rows}

    # CSV stream
    fieldnames = ["timestamp", "event_type", "event_name", "user_id", "session_id", "metadata"]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        meta = r.get("metadata")
        writer.writerow({
            "timestamp": r.get("timestamp"),
            "event_type": r.get("event_type"),
            "event_name": r.get("event_name"),
            "user_id": r.get("user_id"),
            "session_id": r.get("session_id"),
            "metadata": json.dumps(meta) if meta else "",
        })
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="analytics_events_{days}d.csv"'}
    )
