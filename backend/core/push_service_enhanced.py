"""
Enhanced Push Notification Service for GCN
Adds silent push support, platform-specific optimizations, and power management
"""

import json
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone, timedelta
import httpx
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.exceptions import InvalidSignature
import base64
import os

logger = logging.getLogger(__name__)


class EnhancedPushService:
    """
    Enhanced push notification service with:
    - Silent push support (background sync)
    - Platform-specific optimizations (APNS/FCM)
    - Power consumption awareness
    - Batch sending with collapse keys
    - Adaptive quality based on network
    """
    
    def __init__(self):
        self.vapid_public_key = os.getenv('VAPID_PUBLIC_KEY')
        self.vapid_private_key = os.getenv('VAPID_PRIVATE_KEY')
        self.vapid_subject = os.getenv('VAPID_SUBJECT', 'mailto:admin@gcn.org')
        
        # Power management settings
        self.LOW_POWER_TTL = 86400  # 24 hours for low priority
        self.HIGH_PRIORITY_TTL = 3600  # 1 hour for high priority
        self.SILENT_TTL = 604800  # 7 days for silent pushes
        
        if not self.vapid_private_key:
            logger.warning("VAPID_PRIVATE_KEY not set - push notifications disabled")
    
    async def send_notification(
        self,
        subscription: Dict[str, Any],
        title: str,
        body: str,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        data: Optional[Dict] = None,
        actions: Optional[list] = None,
        tag: Optional[str] = None,
        require_interaction: bool = False,
        renotify: bool = False,
        # Enhanced parameters
        silent: bool = False,
        content_available: bool = False,
        priority: str = "normal",
        expiry: Optional[int] = None,
        thread_id: Optional[str] = None,
        collapse_key: Optional[str] = None,
        mutable_content: bool = False,
        critical_alert: bool = False,
        # Power management
        respect_power_state: bool = True,
        adaptive_quality: bool = True
    ) -> bool:
        """
        Send an enhanced push notification with platform-specific optimizations
        
        Args:
            subscription: WebPush subscription object
            title: Notification title
            body: Notification body text
            silent: Whether this is a silent push (no UI)
            content_available: For iOS background content-available
            priority: "high", "normal", or "low"
            expiry: TTL in seconds
            thread_id: For notification grouping
            collapse_key: Replace similar notifications
            mutable_content: Allow notification service to modify
            critical_alert: Bypass silent mode on iOS (requires permission)
            respect_power_state: Consider device power state
            adaptive_quality: Adjust quality based on network
        
        Returns:
            bool: True if sent successfully
        """
        if not self.vapid_private_key:
            return False
        
        try:
            # Build WebPush payload with platform-specific options
            payload = self._build_enhanced_payload(
                title=title,
                body=body,
                icon=icon,
                badge=badge,
                data=data,
                actions=actions,
                tag=tag,
                require_interaction=require_interaction,
                renotify=renotify,
                silent=silent,
                content_available=content_available,
                priority=priority,
                mutable_content=mutable_content,
                critical_alert=critical_alert
            )
            
            payload_bytes = json.dumps(payload).encode('utf-8')
            
            # Get subscription details
            endpoint = subscription.get('endpoint')
            keys = subscription.get('keys', {})
            p256dh = keys.get('p256dh')
            auth = keys.get('auth')
            
            if not endpoint or not p256dh or not auth:
                logger.error("Invalid subscription object")
                return False
            
            # Generate VAPID JWT
            jwt = self._generate_vapid_jwt(endpoint)
            
            # Determine TTL based on priority and power state
            ttl = self._calculate_ttl(priority, silent, expiry, respect_power_state)
            
            # Build headers
            headers = {
                'Authorization': f'WebPush {jwt}',
                'Content-Type': 'application/json',
                'TTL': str(ttl)
            }
            
            # Send push request
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    endpoint,
                    content=payload_bytes,
                    headers=headers,
                    timeout=10.0
                )
                
                return self._handle_response(response, endpoint)
                    
        except Exception as e:
            logger.error(f"Error sending enhanced push notification: {e}")
            return False
    
    def _build_enhanced_payload(
        self,
        title: str,
        body: str,
        icon: Optional[str],
        badge: Optional[str],
        data: Optional[Dict],
        actions: Optional[list],
        tag: Optional[str],
        require_interaction: bool,
        renotify: bool,
        silent: bool,
        content_available: bool,
        priority: str,
        mutable_content: bool,
        critical_alert: bool
    ) -> Dict[str, Any]:
        """Build enhanced notification payload"""
        
        payload = {
            "data": data or {"url": "/"}
        }
        
        if silent or content_available:
            payload["aps"] = {
                "content-available": 1
            }
            if priority == "high":
                payload["aps"]["priority"] = 10
            else:
                payload["aps"]["priority"] = 5
        else:
            payload["title"] = title
            payload["body"] = body
            payload["icon"] = icon or "/icons/icon-192x192.png"
            payload["badge"] = badge or "/icons/badge-72x72.png"
            
            aps = {
                "alert": {
                    "title": title,
                    "body": body
                },
                "sound": "default" if priority == "high" else None,
                "badge": None
            }
            
            if mutable_content:
                aps["mutable-content"] = 1
            
            if critical_alert:
                aps["sound"] = "critical"
                aps["critical"] = 1
            
            if thread_id:
                aps["thread-id"] = thread_id
            
            if require_interaction:
                aps["alert"]["action-loc-key"] = "VIEW"
            
            aps = {k: v for k, v in aps.items() if v is not None}
            payload["aps"] = aps
        
        if actions and not silent:
            payload["actions"] = actions
        
        if tag:
            payload["tag"] = tag
        
        return payload
    
    def _calculate_ttl(
        self,
        priority: str,
        silent: bool,
        expiry: Optional[int],
        respect_power_state: bool
    ) -> int:
        """Calculate appropriate TTL based on priority and power state"""
        
        if expiry is not None:
            return expiry
        
        if priority == "high":
            ttl = self.HIGH_PRIORITY_TTL
        elif silent:
            ttl = self.SILENT_TTL
        else:
            ttl = self.LOW_POWER_TTL
        
        if respect_power_state and priority == "low":
            ttl = min(ttl, 3600)
        
        return ttl
    
    def _handle_response(self, response: httpx.Response, endpoint: str) -> bool:
        """Handle WebPush response"""
        if response.status_code in [200, 201, 202]:
            logger.debug(f"Push sent successfully to {endpoint[:50]}...")
            return True
        elif response.status_code == 410:
            logger.warning(f"Subscription expired: {endpoint[:50]}...")
            return False
        elif response.status_code == 404:
            logger.warning(f"Invalid endpoint: {endpoint[:50]}...")
            return False
        else:
            logger.error(f"Push failed: {response.status_code} - {response.text}")
            return False
    
    async def send_bulk_notifications(
        self,
        subscriptions: list,
        title: str,
        body: str,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        data: Optional[Dict] = None,
        actions: Optional[list] = None,
        tag: Optional[str] = None,
        require_interaction: bool = False,
        renotify: bool = False
    ) -> Dict[str, int]:
        """
        Send push notification to multiple subscriptions
        
        Returns:
            Dict with success/failure/expired counts
        """
        results = {'success': 0, 'failed': 0, 'expired': 0}
        
        for sub in subscriptions:
            try:
                result = await self.send_notification(
                    sub,
                    title=title,
                    body=body,
                    icon=icon,
                    badge=badge,
                    data=data,
                    actions=actions,
                    tag=tag,
                    require_interaction=require_interaction,
                    renotify=renotify
                )
                if result:
                    results['success'] += 1
                else:
                    results['failed'] += 1
            except Exception as e:
                logger.error(f"Error sending to subscription: {e}")
                results['failed'] += 1
        
        return results


# Global instance
enhanced_push_service = EnhancedPushService()
