"""
Geo-blocking API Routes
Provides endpoints for managing geo-blocking rules, logs, and statistics.
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone

from core.database import db
from core.auth import get_current_user
from core.geo_blocking import (
    get_geo_settings, update_geo_settings, add_rule, update_rule, delete_rule,
    get_all_rules, get_rule_by_id, check_access, detect_from_ip,
    get_block_logs, get_traffic_stats,
    BlockType, RuleAction, COUNTRY_NAMES, COUNTRY_REGIONS
)

router = APIRouter(prefix="/admin/geo-blocking", tags=["Geo-Blocking"])


class GeoSettingsUpdate(BaseModel):
    """Update geo-blocking settings"""
    enabled: Optional[bool] = None
    block_mode: Optional[str] = None  # "blacklist" or "whitelist"
    default_action: Optional[str] = None  # "allow" or "block"
    enable_notifications: Optional[bool] = None
    log_blocked_attempts: Optional[bool] = None
    log_allowed_access: Optional[bool] = None


class AddBlockingRule(BaseModel):
    """Add a new blocking rule"""
    rule_type: str = Field(..., description="country, region, ip_range, or ip_single")
    value: str = Field(..., description="Country code, region name, CIDR, or IP address")
    action: str = Field(..., description="allow or block")
    description: str = ""
    priority: int = 0
    expires_at: Optional[str] = None


class UpdateBlockingRule(BaseModel):
    """Update a blocking rule"""
    value: Optional[str] = None
    action: Optional[str] = None
    description: Optional[str] = None
    enabled: Optional[bool] = None
    priority: Optional[int] = None
    expires_at: Optional[str] = None


async def verify_admin(user: dict):
    """Check admin privileges"""
    user_doc = await db.users.find_one({"id": user["id"]}, {"is_admin": 1, "trust_score": 1})
    if user_doc and user_doc.get("is_admin"):
        return True
    if user.get("trust_score", 0) >= 500:
        return True
    return False


# ============== SETTINGS ==============

@router.get("/settings")
async def get_geo_blocking_settings(user: dict = Depends(get_current_user)):
    """Get geo-blocking settings"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return await get_geo_settings()


@router.put("/settings")
async def update_geo_blocking_settings(
    updates: GeoSettingsUpdate,
    user: dict = Depends(get_current_user)
):
    """Update geo-blocking settings"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Validate
    update_dict = updates.model_dump(exclude_none=True)
    
    if update_dict.get("block_mode") and update_dict["block_mode"] not in ["blacklist", "whitelist"]:
        raise HTTPException(status_code=400, detail="block_mode must be 'blacklist' or 'whitelist'")
    
    if update_dict.get("default_action") and update_dict["default_action"] not in ["allow", "block"]:
        raise HTTPException(status_code=400, detail="default_action must be 'allow' or 'block'")
    
    return await update_geo_settings(update_dict)


# ============== RULES ==============

@router.get("/rules")
async def get_blocking_rules(
    include_disabled: bool = False,
    user: dict = Depends(get_current_user)
):
    """Get all blocking rules"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    rules = await get_all_rules(include_disabled=include_disabled)
    
    # Add human-readable info
    for rule in rules:
        rule_type = rule.get("type")
        value = rule.get("value")
        
        if rule_type == BlockType.COUNTRY.value:
            rule["country_name"] = COUNTRY_NAMES.get(value.upper(), value)
        elif rule_type == BlockType.REGION.value:
            rule["region_desc"] = COUNTRY_REGIONS.get(value.upper(), value)
    
    return {"rules": rules}


@router.get("/rules/{rule_id}")
async def get_blocking_rule(
    rule_id: str,
    user: dict = Depends(get_current_user)
):
    """Get a specific rule"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    rule = await get_rule_by_id(rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    return rule


@router.post("/rules")
async def create_blocking_rule(
    rule: AddBlockingRule,
    user: dict = Depends(get_current_user)
):
    """Add a new blocking rule"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Validate rule type
    if rule.rule_type not in [t.value for t in BlockType]:
        raise HTTPException(status_code=400, detail=f"Invalid rule_type. Must be one of: {[t.value for t in BlockType]}")
    
    # Validate action
    if rule.action not in [a.value for a in RuleAction]:
        raise HTTPException(status_code=400, detail=f"Invalid action. Must be one of: {[a.value for a in RuleAction]}")
    
    try:
        new_rule = await add_rule(
            rule_type=rule.rule_type,
            value=rule.value,
            action=rule.action,
            description=rule.description,
            priority=rule.priority,
            created_by=user.get("id", "admin"),
            expires_at=rule.expires_at
        )
        return new_rule
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/rules/{rule_id}")
async def update_blocking_rule(
    rule_id: str,
    updates: UpdateBlockingRule,
    user: dict = Depends(get_current_user)
):
    """Update a blocking rule"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    update_dict = updates.model_dump(exclude_none=True)
    
    if update_dict.get("action") and update_dict["action"] not in ["allow", "block"]:
        raise HTTPException(status_code=400, detail="action must be 'allow' or 'block'")
    
    updated = await update_rule(rule_id, update_dict)
    if not updated:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    return updated


@router.delete("/rules/{rule_id}")
async def delete_blocking_rule(
    rule_id: str,
    user: dict = Depends(get_current_user)
):
    """Delete a blocking rule"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    deleted = await delete_rule(rule_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    return {"status": "deleted", "rule_id": rule_id}


# ============== LOGS ==============

@router.get("/logs")
async def get_blocking_logs(
    limit: int = 100,
    blocked_only: bool = False,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get access logs"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    logs = await get_block_logs(
        limit=min(limit, 500),
        blocked_only=blocked_only,
        start_date=start_date,
        end_date=end_date
    )
    
    return {"logs": logs, "count": len(logs)}


# ============== STATISTICS ==============

@router.get("/statistics")
async def get_traffic_statistics(
    days: int = 7,
    user: dict = Depends(get_current_user)
):
    """Get traffic statistics by country"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    return await get_traffic_stats(days=days)


@router.get("/countries")
async def get_available_countries(user: dict = Depends(get_current_user)):
    """Get list of supported countries"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    countries = []
    for code, name in sorted(COUNTRY_NAMES.items()):
        countries.append({
            "code": code,
            "name": name,
            "region": COUNTRY_REGIONS.get(code, "Other"),
        })
    
    return {"countries": countries}


# ============== IP CHECKING ==============

@router.get("/check-ip/{ip_address}")
async def check_ip_access(
    ip_address: str,
    user: dict = Depends(get_current_user)
):
    """Check access for a specific IP"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    is_allowed, reason, rule = await check_access(ip_address)
    location = await detect_from_ip(ip_address)
    
    return {
        "ip_address": ip_address,
        "is_allowed": is_allowed,
        "reason": reason,
        "matched_rule": rule,
        "location": location.__dict__ if location else None,
    }


@router.get("/lookup/{ip_address}")
async def lookup_ip(
    ip_address: str,
    user: dict = Depends(get_current_user)
):
    """Look up geolocation for an IP address"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    location = await detect_from_ip(ip_address)
    
    if not location:
        return {"error": "Could not geolocate IP", "ip_address": ip_address}
    
    return location


# ============== QUICK ACTIONS ==============

@router.post("/rules/quick-add")
async def quick_add_rule(
    country_code: str,
    action: str = "block",
    user: dict = Depends(get_current_user)
):
    """Quick add a country blocking rule"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    country_code = country_code.upper()
    
    if country_code not in COUNTRY_NAMES:
        raise HTTPException(status_code=400, detail=f"Unknown country code: {country_code}")
    
    try:
        rule = await add_rule(
            rule_type=BlockType.COUNTRY.value,
            value=country_code,
            action=action,
            description=f"{action.capitalize()} {COUNTRY_NAMES.get(country_code, country_code)}",
            priority=0,
            created_by=user.get("id", "admin")
        )
        return rule
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))