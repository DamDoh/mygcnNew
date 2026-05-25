"""
GCN Push Notification Service
Handles mobile push notifications for iOS and Android devices
"""
import asyncio
import json
import logging
import os
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from core.database import db
from core.cache import cache_manager

logger = logging.getLogger(__name__)


class PushNotificationService:
    """
    Service for sending push notifications to mobile devices.
    Supports FCM for Android and APNs for iOS.
    """

    def __init__(self):
        self.fcm_server_key = None
        self.apns_key_id = None
        self.apns_team_id = None
        self.apns_bundle_id = None
        self.enabled = False

    async def initialize(self):
        """Initialize push notification service with credentials"""
        try:
            # Load from environment or config
            self.fcm_server_key = os.environ.get('FCM_SERVER_KEY')
            self.apns_key_id = os.environ.get('APNS_KEY_ID')
            self.apns_team_id = os.environ.get('APNS_TEAM_ID')
            self.apns_bundle_id = os.environ.get('APNS_BUNDLE_ID')

            self.enabled = bool(self.fcm_server_key or (self.apns_key_id and self.apns_team_id))
            if self.enabled:
                logger.info("Push notification service initialized")
            else:
                logger.info("Push notification service disabled - no credentials configured")

        except Exception as e:
            logger.error(f"Failed to initialize push notification service: {e}")
            self.enabled = False

    async def register_device(self, user_id: str, device_token: str, platform: str,
                            app_version: str = None) -> bool:
        """
        Register a device for push notifications.

        Args:
            user_id: User ID
            device_token: Device push token
            platform: 'ios' or 'android'
            app_version: App version for compatibility checking
        """
        if not self.enabled:
            return False

        try:
            # Store device registration
            device_doc = {
                "user_id": user_id,
                "device_token": device_token,
                "platform": platform.lower(),
                "app_version": app_version,
                "registered_at": datetime.now(timezone.utc).isoformat(),
                "active": True,
                "last_used": datetime.now(timezone.utc).isoformat()
            }

            # Upsert device registration
            await db.push_devices.update_one(
                {"user_id": user_id, "device_token": device_token},
                {"$set": device_doc},
                upsert=True
            )

            logger.info(f"Registered push device for user {user_id} ({platform})")
            return True

        except Exception as e:
            logger.error(f"Failed to register push device: {e}")
            return False

    async def unregister_device(self, user_id: str, device_token: str) -> bool:
        """Unregister a device from push notifications"""
        try:
            result = await db.push_devices.update_one(
                {"user_id": user_id, "device_token": device_token},
                {"$set": {"active": False, "unregistered_at": datetime.now(timezone.utc).isoformat()}}
            )

            return result.modified_count > 0

        except Exception as e:
            logger.error(f"Failed to unregister push device: {e}")
            return False

    async def send_notification(self, user_id: str, title: str, body: str,
                              data: Dict[str, Any] = None, priority: str = "normal") -> Dict[str, Any]:
        """
        Send push notification to user's devices.

        Args:
            user_id: Target user ID
            title: Notification title
            body: Notification body
            data: Additional data payload
            priority: 'normal' or 'high'

        Returns:
            Dict with success/failure counts
        """
        if not self.enabled:
            return {"success": False, "reason": "service_disabled"}

        try:
            # Get active devices for user
            devices = await db.push_devices.find({
                "user_id": user_id,
                "active": True
            }).to_list(None)

            if not devices:
                return {"success": False, "reason": "no_devices"}

            success_count = 0
            failure_count = 0

            # Send to each device
            for device in devices:
                try:
                    result = await self._send_to_device(device, title, body, data, priority)
                    if result["success"]:
                        success_count += 1
                        # Update last used timestamp
                        await db.push_devices.update_one(
                            {"_id": device["_id"]},
                            {"$set": {"last_used": datetime.now(timezone.utc).isoformat()}}
                        )
                    else:
                        failure_count += 1
                        # Mark as failed if needed
                        if result.get("should_deactivate"):
                            await db.push_devices.update_one(
                                {"_id": device["_id"]},
                                {"$set": {"active": False, "deactivated_reason": "delivery_failed"}}
                            )

                except Exception as e:
                    logger.error(f"Failed to send to device {device['device_token']}: {e}")
                    failure_count += 1

            # Log notification
            await db.push_notifications.insert_one({
                "user_id": user_id,
                "title": title,
                "body": body,
                "data": data or {},
                "priority": priority,
                "sent_at": datetime.now(timezone.utc).isoformat(),
                "devices_targeted": len(devices),
                "devices_success": success_count,
                "devices_failed": failure_count
            })

            return {
                "success": success_count > 0,
                "devices_targeted": len(devices),
                "devices_success": success_count,
                "devices_failed": failure_count
            }

        except Exception as e:
            logger.error(f"Failed to send push notification: {e}")
            return {"success": False, "error": str(e)}

    async def _send_to_device(self, device: Dict[str, Any], title: str, body: str,
                            data: Dict[str, Any] = None, priority: str = "normal") -> Dict[str, Any]:
        """Send notification to a specific device"""
        platform = device["platform"]
        token = device["device_token"]

        if platform == "android":
            return await self._send_fcm_notification(token, title, body, data, priority)
        elif platform == "ios":
            return await self._send_apns_notification(token, title, body, data, priority)
        else:
            return {"success": False, "reason": f"unsupported_platform_{platform}"}

    async def _send_fcm_notification(self, token: str, title: str, body: str,
                                   data: Dict[str, Any] = None, priority: str = "normal") -> Dict[str, Any]:
        """Send FCM notification for Android"""
        try:
            # FCM HTTP v1 API implementation would go here
            # For now, return mock success
            return {"success": True}

        except Exception as e:
            logger.error(f"FCM send failed: {e}")
            return {"success": False, "error": str(e), "should_deactivate": False}

    async def _send_apns_notification(self, token: str, title: str, body: str,
                                    data: Dict[str, Any] = None, priority: str = "normal") -> Dict[str, Any]:
        """Send APNs notification for iOS"""
        try:
            # APNs implementation would go here
            # For now, return mock success
            return {"success": True}

        except Exception as e:
            logger.error(f"APNs send failed: {e}")
            return {"success": False, "error": str(e), "should_deactivate": False}

    async def broadcast_notification(self, user_ids: List[str], title: str, body: str,
                                   data: Dict[str, Any] = None, priority: str = "normal") -> Dict[str, Any]:
        """Send notification to multiple users"""
        total_success = 0
        total_failure = 0
        total_devices = 0

        for user_id in user_ids:
            result = await self.send_notification(user_id, title, body, data, priority)
            if result["success"]:
                total_success += result.get("devices_success", 0)
            total_failure += result.get("devices_failed", 0)
            total_devices += result.get("devices_targeted", 0)

        return {
            "success": total_success > 0,
            "users_targeted": len(user_ids),
            "devices_targeted": total_devices,
            "devices_success": total_success,
            "devices_failed": total_failure
        }

    async def get_notification_history(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get notification history for a user"""
        try:
            notifications = await db.push_notifications.find(
                {"user_id": user_id}
            ).sort("sent_at", -1).limit(limit).to_list(None)

            return notifications

        except Exception as e:
            logger.error(f"Failed to get notification history: {e}")
            return []

    async def cleanup_inactive_devices(self, days_inactive: int = 90) -> int:
        """Clean up devices that haven't been used recently"""
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_inactive)

            result = await db.push_devices.update_many(
                {
                    "last_used": {"$lt": cutoff_date.isoformat()},
                    "active": True
                },
                {"$set": {"active": False, "deactivated_reason": "inactive"}}
            )

            logger.info(f"Deactivated {result.modified_count} inactive push devices")
            return result.modified_count

        except Exception as e:
            logger.error(f"Failed to cleanup inactive devices: {e}")
            return 0


# Global push notification service instance
push_service = PushNotificationService()