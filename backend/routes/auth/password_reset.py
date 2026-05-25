"""Password reset flows (forgot/reset)."""
from datetime import datetime, timezone, timedelta
import secrets
import uuid

from fastapi import HTTPException

from core.auth import hash_password, validate_password_complexity
from core.database import db

from ._handlers import router
from .models import ForgotPasswordRequest, ResetPasswordRequest  # noqa: F401


@router.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Request password reset - sends email with reset link"""
    user = await db.users.find_one({"email": request.email})
    
    # Always return success to prevent email enumeration
    if not user:
        return {"message": "If an account exists, reset instructions have been sent"}
    
    # Check if user signed up via OAuth (no password)
    if user.get("oauth_provider") and not user.get("password_hash"):
        return {
            "message": "This account uses Google Sign-In. Please use 'Continue with Google' to login."
        }
    
    # Generate reset token
    reset_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    
    # Store reset token
    await db.password_resets.update_one(
        {"user_id": user["id"]},
        {
            "$set": {
                "user_id": user["id"],
                "token": reset_token,
                "expires_at": expires_at.isoformat(),
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        },
        upsert=True
    )
    
    # Send password reset email via Resend
    try:
        from core.email_service import send_email
        from core.config import settings
        
        # Build reset link
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
        
        # HTML email template
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Reset Your GCN Password</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #f8f9fa; padding: 30px; border-radius: 10px;">
        <h1 style="color: #2c3e50; margin-top: 0;">Reset Your Password</h1>
        <p>Hello {user.get('full_name', 'there')},</p>
        <p>You requested to reset your password for your Global Council of Nations account.</p>
        <p>Click the button below to choose a new password. This link expires in 1 hour.</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{reset_url}" 
               style="background: #007bff; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block; font-size: 16px;">
                Reset Password
            </a>
        </div>
        <p style="color: #666; font-size: 14px;">
            If the button doesn't work, copy and paste this URL into your browser:<br>
            <code style="background: #eee; padding: 2px 6px; border-radius: 3px;">{reset_url}</code>
        </p>
        <p style="color: #999; font-size: 12px; border-top: 1px solid #ddd; padding-top: 20px;">
            If you didn't request this password reset, please ignore this email. Your account remains secure.
        </p>
        <p style="color: #999; font-size: 12px;">
            — The GCN Team
        </p>
    </div>
</body>
</html>"""
        
        await send_email(
            to_email=user["email"],
            subject="Reset Your GCN Password",
            html_content=html_content
        )
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to send password reset email to {user['email']}: {e}")
        # Don't expose email errors to user — token still created
    
    return {"message": "If an account exists, reset instructions have been sent"}


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest):
    """Reset password using token from email"""
    token = payload.token
    new_password = payload.new_password

    # Find reset request
    reset_request = await db.password_resets.find_one({"token": token})
    
    if not reset_request:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    
    # Check expiry
    expires_at = datetime.fromisoformat(reset_request["expires_at"])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset token has expired")
    
    # Validate password complexity
    is_valid, errors = validate_password_complexity(new_password)
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Password does not meet complexity requirements",
                "errors": errors
            }
        )
    
    # Update password with timestamp for session invalidation
    password_changed_at = datetime.now(timezone.utc).isoformat()
    
    await db.users.update_one(
        {"id": reset_request["user_id"]},
        {
            "$set": {
                "password_hash": hash_password(new_password),
                "password_changed_at": password_changed_at
            }
        }
    )
    
    # Delete used token
    await db.password_resets.delete_one({"token": token})
    
    return {"message": "Password reset successfully"}


# ============== PHONE NUMBER LOGIN ==============

