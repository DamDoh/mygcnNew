"""
Geo-blocking System for Regional Access Control
Provides IP geolocation, country/region blocking, CIDR support, and logging.
"""
import ipaddress
import logging
import uuid
import socket
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, List, Set
from enum import Enum

from core.database import db
from core.cache import cache_manager

logger = logging.getLogger(__name__)

# Collections
GEO_BLOCK_COLLECTION = "geo_blocks"
GEO_LOG_COLLECTION = "geo_block_logs"
GEO_SETTINGS_KEY = "geo_blocking_settings"

# Default settings
DEFAULT_GEO_SETTINGS = {
    "enabled": False,
    "block_mode": "blacklist",  # blacklist = block listed, allow rest; whitelist = allow listed, block rest
    "default_action": "block",  # action for unmatched
    "enable_notifications": True,
    "log_blocked_attempts": True,
    "log_allowed_access": False,
}


class BlockType(Enum):
    """Type of blocking rule"""
    COUNTRY = "country"
    REGION = "region"
    IP_RANGE = "ip_range"  # CIDR notation
    IP_SINGLE = "ip_single"


class RuleAction(Enum):
    """Action to take when rule matches"""
    ALLOW = "allow"
    BLOCK = "block"


@dataclass
class GeoLocation:
    """Geolocation data for an IP address"""
    ip_address: str
    country_code: str
    country_name: str
    region: str
    city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    isp: Optional[str] = None
    is_ipv6: bool = False
    is_private: bool = False
    is_proxy: bool = False
    is_vpn: bool = False
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class BlockingRule:
    """A geo-blocking rule"""
    id: str
    type: str  # country, region, ip_range, ip_single
    value: str  # country code, region, CIDR, or IP
    action: str  # allow or block
    description: str = ""
    enabled: bool = True
    priority: int = 0
    created_by: str = "system"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    expires_at: Optional[str] = None


# Country code to name mapping
COUNTRY_NAMES = {
    'US': 'United States', 'GB': 'United Kingdom', 'CA': 'Canada', 'AU': 'Australia',
    'DE': 'Germany', 'FR': 'France', 'JP': 'Japan', 'IT': 'Italy', 'ES': 'Spain',
    'NL': 'Netherlands', 'BE': 'Belgium', 'SE': 'Sweden', 'NO': 'Norway', 'CH': 'Switzerland',
    'AT': 'Austria', 'IE': 'Ireland', 'PL': 'Poland', 'PT': 'Portugal', 'DK': 'Denmark',
    'FI': 'Finland', 'GR': 'Greece', 'CZ': 'Czech Republic', 'HU': 'Hungary', 'RO': 'Romania',
    'SK': 'Slovakia', 'BG': 'Bulgaria', 'HR': 'Croatia', 'SI': 'Slovenia', 'EE': 'Estonia',
    'LV': 'Latvia', 'LT': 'Lithuania', 'CY': 'Cyprus', 'MT': 'Malta', 'LU': 'Luxembourg',
    'IS': 'Iceland', 'LI': 'Liechtenstein', 'NZ': 'New Zealand', 'CN': 'China', 'IN': 'India',
    'BR': 'Brazil', 'MX': 'Mexico', 'RU': 'Russia', 'KR': 'South Korea', 'SG': 'Singapore',
    'HK': 'Hong Kong', 'TW': 'Taiwan', 'ZA': 'South Africa', 'AE': 'United Arab Emirates',
    'SA': 'Saudi Arabia', 'TR': 'Turkey', 'IL': 'Israel', 'NG': 'Nigeria', 'EG': 'Egypt',
    'AR': 'Argentina', 'CL': 'Chile', 'CO': 'Colombia', 'PE': 'Peru', 'VE': 'Venezuela',
    'UA': 'Ukraine', 'BY': 'Belarus', 'KZ': 'Kazakhstan', 'TH': 'Thailand', 'VN': 'Vietnam',
    'ID': 'Indonesia', 'MY': 'Malaysia', 'PH': 'Philippines', 'PK': 'Pakistan', 'BD': 'Bangladesh',
}

# Country to region mapping
COUNTRY_REGIONS = {
    'US': 'North America', 'CA': 'North America', 'MX': 'North America',
    'GB': 'Europe', 'DE': 'Europe', 'FR': 'Europe', 'IT': 'Europe', 'ES': 'Europe',
    'NL': 'Europe', 'BE': 'Europe', 'SE': 'Europe', 'NO': 'Europe', 'CH': 'Europe',
    'AT': 'Europe', 'IE': 'Europe', 'PL': 'Europe', 'PT': 'Europe', 'DK': 'Europe',
    'FI': 'Europe', 'GR': 'Europe', 'CZ': 'Europe', 'HU': 'Europe', 'RO': 'Europe',
    'SK': 'Europe', 'BG': 'Europe', 'HR': 'Europe', 'SI': 'Europe', 'EE': 'Europe',
    'LV': 'Europe', 'LT': 'Europe', 'CY': 'Europe', 'MT': 'Europe', 'LU': 'Europe',
    'IS': 'Europe', 'LI': 'Europe',
    'JP': 'Asia', 'CN': 'Asia', 'KR': 'Asia', 'IN': 'Asia', 'SG': 'Asia',
    'HK': 'Asia', 'TW': 'Asia', 'TH': 'Asia', 'VN': 'Asia', 'ID': 'Asia', 'MY': 'Asia',
    'PH': 'Asia', 'PK': 'Asia', 'BD': 'Asia', 'KZ': 'Asia',
    'AU': 'Oceania', 'NZ': 'Oceania',
    'BR': 'South America', 'AR': 'South America', 'CL': 'South America',
    'CO': 'South America', 'PE': 'South America', 'VE': 'South America',
    'ZA': 'Africa', 'NG': 'Africa', 'EG': 'Africa', 'AE': 'Middle East',
    'SA': 'Middle East', 'TR': 'Middle East', 'IL': 'Middle East',
    'RU': 'Eastern Europe', 'UA': 'Eastern Europe', 'BY': 'Eastern Europe',
}


def _parse_ip_address(ip_str: str) -> Optional[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    """Parse IP address string, handling both IPv4 and IPv6"""
    try:
        return ipaddress.ip_address(ip_str)
    except ValueError:
        return None


def _is_private_ip(ip_str: str) -> bool:
    """Check if IP is private/internal"""
    try:
        ip = ipaddress.ip_address(ip_str)
        return ip.is_private
    except ValueError:
        return False


async def get_geo_settings() -> dict:
    """Get current geo-blocking settings."""
    doc = await db[GEO_SETTINGS_KEY].find_one({"_id": "global"}, {"_id": 0})
    if doc:
        return doc
    settings = {**DEFAULT_GEO_SETTINGS, "_id": "global"}
    try:
        await db[GEO_SETTINGS_KEY].insert_one(settings)
    except Exception:
        pass
    return {k: v for k, v in settings.items() if k != "_id"}


async def update_geo_settings(updates: dict) -> dict:
    """Update geo-blocking settings."""
    allowed = {"enabled", "block_mode", "default_action", "enable_notifications", "log_blocked_attempts", "log_allowed_access"}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    await db[GEO_SETTINGS_KEY].update_one(
        {"_id": "global"}, {"$set": filtered}, upsert=True,
    )
    # Clear cache
    if cache_manager.is_available:
        await cache_manager.delete("geo_settings")
    return await get_geo_settings()


async def get_all_rules(include_disabled: bool = False) -> List[dict]:
    """Get all blocking rules."""
    query = {} if include_disabled else {"enabled": True}
    rules = await db[GEO_BLOCK_COLLECTION].find(
        query, {"_id": 0}
    ).sort("priority", -1).to_list(None)
    return rules


async def get_rule_by_id(rule_id: str) -> Optional[dict]:
    """Get a specific rule by ID."""
    return await db[GEO_BLOCK_COLLECTION].find_one({"id": rule_id}, {"_id": 0})


async def add_rule(
    rule_type: str,
    value: str,
    action: str,
    description: str = "",
    priority: int = 0,
    created_by: str = "admin",
    expires_at: Optional[str] = None
) -> dict:
    """Add a new blocking rule."""
    # Validate inputs
    if rule_type not in [t.value for t in BlockType]:
        raise ValueError(f"Invalid rule type: {rule_type}")
    if action not in [a.value for a in RuleAction]:
        raise ValueError(f"Invalid action: {action}")
    
    # Validate based on type
    if rule_type == BlockType.COUNTRY.value:
        if value.upper() not in COUNTRY_NAMES:
            raise ValueError(f"Unknown country code: {value}")
        value = value.upper()
    elif rule_type == BlockType.REGION.value:
        # Allow any region string
        pass
    elif rule_type == BlockType.IP_RANGE.value:
        try:
            network = ipaddress.ip_network(value, strict=True)
        except ValueError as e:
            raise ValueError(f"Invalid CIDR notation: {e}")
    elif rule_type == BlockType.IP_SINGLE.value:
        ip = _parse_ip_address(value)
        if not ip:
            raise ValueError(f"Invalid IP address: {value}")
    
    rule_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    rule = {
        "id": rule_id,
        "type": rule_type,
        "value": value,
        "action": action,
        "description": description,
        "enabled": True,
        "priority": priority,
        "created_by": created_by,
        "created_at": now,
        "expires_at": expires_at,
    }
    
    await db[GEO_BLOCK_COLLECTION].insert_one(rule)
    
    # Clear rules cache
    if cache_manager.is_available:
        await cache_manager.delete("geo_rules")
    
    logger.info(f"Added geo-blocking rule: {rule_type} {value} -> {action}")
    return rule


async def update_rule(rule_id: str, updates: dict) -> Optional[dict]:
    """Update an existing rule."""
    allowed = {"value", "action", "description", "enabled", "priority", "expires_at"}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    
    if not filtered:
        return None
    
    result = await db[GEO_BLOCK_COLLECTION].update_one(
        {"id": rule_id}, {"$set": filtered}
    )
    
    if result.matched_count == 0:
        return None
    
    # Clear cache
    if cache_manager.is_available:
        await cache_manager.delete("geo_rules")
    
    return await get_rule_by_id(rule_id)


async def delete_rule(rule_id: str) -> bool:
    """Delete a rule."""
    result = await db[GEO_BLOCK_COLLECTION].delete_one({"id": rule_id})
    
    # Clear cache
    if cache_manager.is_available:
        await cache_manager.delete("geo_rules")
    
    return result.deleted_count > 0


# Cache for parsed rules
_rules_cache: List[dict] = []
_rules_cache_time: datetime = datetime.min


async def _get_cached_rules() -> List[dict]:
    """Get rules with caching."""
    global _rules_cache, _rules_cache_time
    
    if cache_manager.is_available:
        cached = await cache_manager.get("geo_rules")
        if cached:
            return cached
    
    # Refresh cache
    rules = await get_all_rules(include_disabled=True)
    _rules_cache = rules
    _rules_cache_time = datetime.now(timezone.utc)
    
    if cache_manager.is_available and rules:
        await cache_manager.set("geo_rules", rules, ttl=60)
    
    return rules


async def check_access(ip_address: str) -> tuple[bool, str, Optional[dict]]:
    """
    Check if an IP address should be allowed access.
    Returns: (is_allowed, reason, matched_rule)
    """
    if not ip_address or ip_address == "unknown":
        return True, "unknown_ip", None
    
    # Get settings
    settings = await get_geo_settings()
    if not settings.get("enabled"):
        return True, "geo_blocking_disabled", None
    
    # Get rules
    rules = await _get_cached_rules()
    
    # Check each rule
    for rule in rules:
        if not rule.get("enabled", True):
            continue
        
        # Check expiry
        expires_at = rule.get("expires_at")
        if expires_at:
            if datetime.fromisoformat(expires_at) < datetime.now(timezone.utc):
                continue
        
        rule_type = rule.get("type")
        rule_value = rule.get("value")
        action = rule.get("action")
        
        matched = False
        
        if rule_type == BlockType.COUNTRY.value:
            # Check if country matches
            location = await detect_from_ip(ip_address)
            if location and location.country_code.upper() == rule_value.upper():
                matched = True
                reason = f"country:{rule_value}"
        
        elif rule_type == BlockType.REGION.value:
            location = await detect_from_ip(ip_address)
            if location and location.region.upper() == rule_value.upper():
                matched = True
                reason = f"region:{rule_value}"
        
        elif rule_type == BlockType.IP_RANGE.value:
            try:
                network = ipaddress.ip_network(rule_value, strict=False)
                ip = _parse_ip_address(ip_address)
                if ip and ip in network:
                    matched = True
                    reason = f"ip_range:{rule_value}"
            except ValueError:
                pass
        
        elif rule_type == BlockType.IP_SINGLE.value:
            if ip_address == rule_value:
                matched = True
                reason = f"ip_single:{rule_value}"
        
        if matched:
            is_allowed = action == RuleAction.ALLOW.value
            
            # Log the attempt
            if settings.get("log_blocked_attempts") or settings.get("log_allowed_access"):
                await log_access_attempt(ip_address, is_allowed, reason, rule)
            
            return is_allowed, reason, rule
    
    # No rule matched - use default action
    block_mode = settings.get("block_mode", "blacklist")
    default_action = settings.get("default_action", "block")
    
    is_allowed = default_action == "allow" if block_mode == "blacklist" else default_action == "block"
    reason = f"default:{default_action}"
    
    # Log default action
    if settings.get("log_blocked_attempts") or settings.get("log_allowed_access"):
        await log_access_attempt(ip_address, is_allowed, reason, None)
    
    return is_allowed, reason, None


async def log_access_attempt(ip_address: str, is_allowed: bool, reason: str, matched_rule: Optional[dict]):
    """Log an access attempt."""
    settings = await get_geo_settings()
    
    should_log = (is_allowed and settings.get("log_allowed_access")) or (not is_allowed and settings.get("log_blocked_attempts"))
    
    if not should_log:
        return
    
    # Get location info
    location = await detect_from_ip(ip_address)
    
    log_entry = {
        "ip_address": ip_address,
        "is_allowed": is_allowed,
        "reason": reason,
        "matched_rule_id": matched_rule.get("id") if matched_rule else None,
        "country_code": location.country_code if location else None,
        "country_name": location.country_name if location else None,
        "region": location.region if location else None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    
    await db[GEO_LOG_COLLECTION].insert_one(log_entry)


async def get_block_logs(
    limit: int = 100,
    blocked_only: bool = False,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> List[dict]:
    """Get access logs."""
    query = {}
    
    if blocked_only:
        query["is_allowed"] = False
    
    if start_date or end_date:
        query["timestamp"] = {}
        if start_date:
            query["timestamp"]["$gte"] = start_date
        if end_date:
            query["timestamp"]["$lte"] = end_date
    
    logs = await db[GEO_LOG_COLLECTION].find(
        query, {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(None)
    
    return logs


async def get_traffic_stats(days: int = 7) -> dict:
    """Get traffic statistics by country."""
    start_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    
    # Aggregate by country
    pipeline = [
        {"$match": {"timestamp": {"$gte": start_date}}},
        {"$group": {
            "_id": "$country_code",
            "total": {"$sum": 1},
            "blocked": {"$sum": {"$cond": [{"$eq": ["$is_allowed", False]}, 1, 0]}},
            "allowed": {"$sum": {"$cond": [{"$eq": ["$is_allowed", True]}, 1, 0]}},
        }},
        {"$sort": {"total": -1}},
    ]
    
    country_stats = await db[GEO_LOG_COLLECTION].aggregate(pipeline).to_list(None)
    
    # Format results
    results = []
    for stat in country_stats:
        country_code = stat.get("_id") or "XX"
        results.append({
            "country_code": country_code,
            "country_name": COUNTRY_NAMES.get(country_code, country_code),
            "total_visits": stat.get("total", 0),
            "blocked": stat.get("blocked", 0),
            "allowed": stat.get("allowed", 0),
        })
    
    return {
        "period_days": days,
        "countries": results,
    }


# IP Geolocation using ip-api.com (free tier) or fallback to offline lookup
# In production, you would integrate with MaxMind, ipapi, or similar service

async def detect_from_ip(ip_address: str) -> Optional[GeoLocation]:
    """
    Detect geolocation from IP address.
    Uses cache first, then falls back to API or offline lookup.
    """
    if not ip_address or ip_address == "unknown":
        return None
    
    # Check cache
    if cache_manager.is_available:
        cached = await cache_manager.get(f"geo:{ip_address}")
        if cached:
            return GeoLocation(**cached)
    
    # Skip private IPs
    if _is_private_ip(ip_address):
        location = GeoLocation(
            ip_address=ip_address,
            country_code="XX",
            country_name="Private Network",
            region="Internal",
            is_private=True,
            is_ipv6=False,
        )
        if cache_manager.is_available:
            await cache_manager.set(f"geo:{ip_address}", location.__dict__, ttl=86400)
        return location
    
    # Try online lookup
    location = await _fetch_ip_location(ip_address)
    
    if location and cache_manager.is_available:
        await cache_manager.set(f"geo:{ip_address}", location.__dict__, ttl=3600)
    
    return location


async def _fetch_ip_location(ip_address: str) -> Optional[GeoLocation]:
    """Fetch IP location from API or use offline lookup."""
    import aiohttp
    
    # Check if private
    if _is_private_ip(ip_address):
        return None
    
    is_ipv6 = ":" in ip_address
    
    try:
        # Use ip-api.com (free, rate limited)
        if is_ipv6:
            # ipv6 not supported by free tier
            return None
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"http://ip-api.com/json/{ip_address}",
                timeout=aiohttp.ClientTimeout(total=3)
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("status") == "success":
                        return GeoLocation(
                            ip_address=ip_address,
                            country_code=data.get("countryCode", "XX"),
                            country_name=data.get("country", "Unknown"),
                            region=data.get("regionName", ""),
                            city=data.get("city", ""),
                            latitude=data.get("lat"),
                            longitude=data.get("lon"),
                            isp=data.get("isp", ""),
                            is_ipv6=False,
                        )
    except Exception as e:
        logger.debug(f"IP lookup failed: {e}")
    
    # Offline fallback - use basic country estimation based on IP ranges
    return _offline_ip_lookup(ip_address)


def _offline_ip_lookup(ip_address: str) -> Optional[GeoLocation]:
    """Basic offline IP to country estimation."""
    # Very basic estimation - in production use MaxMind database
    try:
        ip = ipaddress.ip_address(ip_address)
        is_ipv6 = isinstance(ip, ipaddress.IPv6Address)
        
        # Default to US for unknown IPs
        return GeoLocation(
            ip_address=ip_address,
            country_code="US",
            country_name="United States",
            region="North America",
            is_ipv6=is_ipv6,
        )
    except ValueError:
        return None


async def check_geo_ban(ip: str) -> bool:
    """Check if IP should be blocked by geo-blocking rules."""
    is_allowed, reason, rule = await check_access(ip)
    return not is_allowed


async def is_ip_whitelisted(ip: str) -> bool:
    """Check if IP is in whitelist mode - always allow."""
    settings = await get_geo_settings()
    if settings.get("block_mode") == "whitelist":
        # In whitelist mode, check if there's an allow rule
        rules = await _get_cached_rules()
        for rule in rules:
            if rule.get("action") == "allow" and rule.get("enabled"):
                rule_type = rule.get("type")
                rule_value = rule.get("value")
                
                if rule_type == BlockType.IP_SINGLE.value:
                    if ip == rule_value:
                        return True
                elif rule_type == BlockType.IP_RANGE.value:
                    try:
                        network = ipaddress.ip_network(rule_value, strict=False)
                        parsed_ip = _parse_ip_address(ip)
                        if parsed_ip and parsed_ip in network:
                            return True
                    except ValueError:
                        pass
    
    return False


# Notification helper
async def send_block_notification(ip_address: str, reason: str, location: Optional[GeoLocation]):
    """Send notification when access is blocked."""
    settings = await get_geo_settings()
    if not settings.get("enable_notifications"):
        return
    
    # Create notification message
    message = f"🚫 **Geo-Block Alert**\n\n"
    message += f"IP: `{ip_address}`\n"
    message += f"Reason: {reason}\n"
    
    if location:
        message += f"Location: {location.city}, {location.country_name}\n"
    
    message += f"Time: {datetime.now(timezone.utc).isoformat()}\n"
    
    logger.warning(f"Blocked access: {message}")
    
    # In production, would integrate with notification system
    # For now, just log it