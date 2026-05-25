"""
Push Notification API Routes
Mobile push notification management endpoints
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, List
from pydantic import BaseModel

from core.push_service import push_service
from core.auth import get_current_user

router = APIRouter(tags=["Push Notifications"])


class DeviceRegistration(BaseModel):
    device_token: str
    platform: str  # 'ios' or 'android'
    app_version: str = None


class PushNotificationRequest(BaseModel):
    title: str
    body: str
    data: Dict[str, Any] = None
    priority: str = "normal"


@router.post("/devices/register")
async def register_device(
    registration: DeviceRegistration,
    current_user: dict = Depends(get_current_user)
):
    """Register a device for push notifications"""
    success = await push_service.register_device(
        user_id=current_user["id"],
        device_token=registration.device_token,
        platform=registration.platform,
        app_version=registration.app_version
    )

    if not success:
        raise HTTPException(status_code=500, detail="Failed to register device")

    return {"success": True, "message": "Device registered successfully"}


@router.delete("/devices/{device_token}")
async def unregister_device(
    device_token: str,
    current_user: dict = Depends(get_current_user)
):
    """Unregister a device from push notifications"""
    success = await push_service.unregister_device(
        user_id=current_user["id"],
        device_token=device_token
    )

    if not success:
        raise HTTPException(status_code=404, detail="Device not found")

    return {"success": True, "message": "Device unregistered successfully"}


@router.post("/test")
async def test_push_notification(
    notification: PushNotificationRequest,
    current_user: dict = Depends(get_current_user)
):
    """Send a test push notification to current user's devices"""
    result = await push_service.send_notification(
        user_id=current_user["id"],
        title=notification.title,
        body=notification.body,
        data=notification.data,
        priority=notification.priority
    )

    return result


@router.get("/history")
async def get_notification_history(
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    """Get push notification history for current user"""
    history = await push_service.get_notification_history(
        user_id=current_user["id"],
        limit=limit
    )

    return {"notifications": history}


@router.get("/devices")
async def get_registered_devices(
    current_user: dict = Depends(get_current_user)
):
    """Get registered devices for current user"""
    from core.database import db

    devices = await db.push_devices.find(
        {"user_id": current_user["id"], "active": True}
    ).to_list(None)

    # Remove sensitive fields
    for device in devices:
        device.pop("_id", None)
        device.pop("device_token", None)  # Don't expose tokens

    return {"devices": devices}