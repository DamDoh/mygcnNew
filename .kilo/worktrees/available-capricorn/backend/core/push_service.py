"""
Push Notification Service
Handles WebPush notifications for GCN
"""

import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timezone
import httpx
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.exceptions import InvalidSignature
import base64
import os

logger = logging.getLogger(__name__)

class PushNotificationService:
    """Service for sending WebPush notifications"""
    
    def __init__(self):
        self.vapid_public_key = os.getenv('VAPID_PUBLIC_KEY')
        self.vapid_private_key = os.getenv('VAPID_PRIVATE_KEY')
        self.vapid_subject = os.getenv('VAPID_SUBJECT', 'mailto:admin@gcn.org')
        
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
        renotify: bool = False
    ) -> bool:
        """
        Send a push notification to a subscriber
        
        Args:
            subscription: WebPush subscription object with endpoint, keys
            title: Notification title
            body: Notification body text
            icon: URL to notification icon
            badge: URL to badge image
            data: Custom data payload
            actions: List of action buttons
            tag: Notification tag for grouping
            require_interaction: Whether notification requires user interaction
            renotify: Whether to show notification even if same tag exists
            
        Returns:
            bool: True if sent successfully, False otherwise
        """
        if not self.vapid_private_key:
            return False
        
        try:
            # Prepare payload
            payload = {
                "title": title,
                "body": body,
                "icon": icon or "/icons/icon-192x192.png",
                "badge": badge or "/icons/badge-72x72.png",
                "data": data or {"url": "/"},
                "tag": tag,
                "renotify": renotify,
                "requireInteraction": require_interaction
            }
            
            if actions:
                payload["actions"] = actions
            
            payload_bytes = json.dumps(payload).encode('utf-8')
            
            # Get subscription details
            endpoint = subscription.get('endpoint')
            keys = subscription.get('keys', {})
            p256dh = keys.get('p256dh')
            auth = keys.get('auth')
            
            if not endpoint or not p256dh or not auth:
                logger.error("Invalid subscription object")
                return False
            
            # Generate JWT for VAPID
            jwt = self._generate_vapid_jwt(endpoint)
            
            # Send push request
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    endpoint,
                    content=payload_bytes,
                    headers={
                        'Authorization': f'WebPush {jwt}',
                        'Content-Type': 'application/json',
                        'TTL': '2419200'  # 4 weeks
                    },
                    timeout=10.0
                )
                
                if response.status_code in [200, 201, 202]:
                    logger.info(f"Push notification sent successfully to {endpoint[:50]}...")
                    return True
                elif response.status_code == 410:  # Gone - subscription expired
                    logger.warning(f"Subscription expired: {endpoint[:50]}...")
                    return False
                elif response.status_code == 404:  # Not found - invalid endpoint
                    logger.warning(f"Invalid endpoint: {endpoint[:50]}...")
                    return False
                else:
                    logger.error(f"Push failed: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error sending push notification: {e}")
            return False
    
    def _generate_vapid_jwt(self, endpoint: str) -> str:
        """Generate VAPID JWT for WebPush authentication"""
        import jwt as pyjwt
        from datetime import datetime, timezone, timedelta
        import base64
        
        now = datetime.now(timezone.utc)
        exp = now + timedelta(hours=12)
        
        try:
            # Decode VAPID keys from base64url
            # VAPID private key is 32 bytes (256 bits) for P-256 curve
            private_key_raw = base64.urlsafe_b64decode(
                self.vapid_private_key + '=' * (-len(self.vapid_private_key) % 4)
            )
            
            # VAPID public key is 64 bytes (X||Y coordinates)
            public_key_raw = base64.urlsafe_b64decode(
                self.vapid_public_key + '=' * (-len(self.vapid_public_key) % 4)
            )
            
            # Build VAPID JWT header with the public key
            # The 'jwk' (JSON Web Key) header contains the public key info
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric import ec
            from cryptography.hazmat.backends import default_backend
            
            # Create EC private key object from raw bytes
            private_key = ec.derive_private_key(
                int.from_bytes(private_key_raw, 'big'),
                ec.SECP256R1(),
                default_backend()
            )
            
            # Get public key in uncompressed format
            public_key = private_key.public_key()
            public_numbers = public_key.public_numbers()
            
            # Build JWK (JSON Web Key) for the header
            x_coord = public_numbers.x.to_bytes(32, 'big')
            y_coord = public_numbers.y.to_bytes(32, 'big')
            
            jwk = {
                'kty': 'EC',
                'crv': 'P-256',
                'x': base64.urlsafe_b64encode(x_coord).decode('utf-8').rstrip('='),
                'y': base64.urlsafe_b64encode(y_coord).decode('utf-8').rstrip('=')
            }
            
            # VAPID JWT payload
            parts = endpoint.split('/')
            audience = parts[2] if len(parts) > 2 else 'fcm.googleapis.com'
            payload = {
                'aud': 'https://' + audience,
                'sub': self.vapid_subject,
                'exp': int(exp.timestamp()),
                'iat': int(now.timestamp())
            }
            
            # Encode JWT with ES256 using the private key
            token = pyjwt.encode(
                payload,
                private_key,
                algorithm='ES256',
                headers={
                    'typ': 'JWT',
                    'alg': 'ES256'
                }
            )
            
            return token
            
        except Exception as e:
            logger.error(f"Failed to generate VAPID JWT: {e}")
            # Fallback: try simple encoding if crypto fails
            try:
                parts = endpoint.split('/')
                audience = parts[2] if len(parts) > 2 else 'fcm.googleapis.com'
                payload = {
                    'aud': 'https://' + audience,
                    'sub': self.vapid_subject,
                    'exp': int(exp.timestamp()),
                    'iat': int(now.timestamp())
                }
                token = pyjwt.encode(
                    payload,
                    self.vapid_private_key,
                    algorithm='HS256',
                    headers={'typ': 'JWT'}
                )
                return token
            except Exception as e2:
                logger.error(f"Fallback VAPID JWT generation also failed: {e2}")
                return ""
    
    async def send_bulk_notifications(
        self,
        subscriptions: list,
        title: str,
        body: str,
        **kwargs
    ) -> Dict[str, int]:
        """
        Send push notification to multiple subscribers
        
        Returns:
            Dict with success/failure counts
        """
        results = {'success': 0, 'failed': 0, 'expired': 0}
        
        for sub in subscriptions:
            success = await self.send_notification(sub, title, body, **kwargs)
            if success:
                results['success'] += 1
            else:
                results['failed'] += 1
                # Check if subscription is expired (would need to track)
        
        return results


# Global instance
push_service = PushNotificationService()
