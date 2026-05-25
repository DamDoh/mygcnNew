"""Two-Factor Authentication endpoints (TOTP)."""
from fastapi import Depends, HTTPException

from core.auth import (
    get_current_user,
    hash_password,
    verify_password,
    create_token,
    create_refresh_token,
)
from core.database import db
from core.gamification import award_points
from core.two_factor import TwoFactorService

from ._handlers import router, TwoFactorSetup, TwoFactorVerify, TwoFactorDisable


@router.post("/2fa/setup")
async def setup_2fa(current_user: dict = Depends(get_current_user)):
    """
    Initiate 2FA setup.
    Returns a TOTP secret and provisioning URI for QR code generation.
    """
    if current_user.get("two_factor_enabled"):
        raise HTTPException(
            status_code=400, 
            detail="2FA is already enabled. Disable it first to setup again."
        )
    
    user_id = current_user["id"]
    secret, provisioning_uri = await TwoFactorService.generate_secret(user_id)
    
    return {
        "secret": secret,  # For manual entry if QR fails
        "provisioning_uri": provisioning_uri,
        "qr_code_data": provisioning_uri  # Frontend can use this to generate QR
    }


@router.post("/2fa/verify")
async def verify_2fa_setup(data: TwoFactorSetup, current_user: dict = Depends(get_current_user)):
    """
    Verify TOTP code and enable 2FA.
    User must provide a valid code from their authenticator app.
    Returns plain backup codes (shown ONCE - cannot be retrieved later).
    """
    user_id = current_user["id"]
    success = await TwoFactorService.verify_setup_code(user_id, data.code)
    
    if not success:
        raise HTTPException(
            status_code=400, 
            detail="Invalid or expired verification code"
        )
    
    # Award points for enabling 2FA
    await award_points(user_id, "two_factor_enabled")

    # Retrieve the plain backup codes just generated during verify_setup_code
    # We need to regenerate-and-return: clear existing & generate new (atomic to the user)
    await db.two_factor_backup_codes.delete_many({"user_id": user_id})
    plain_codes = await TwoFactorService._generate_backup_codes(user_id)

    return {
        "message": "2FA enabled successfully",
        "backup_codes": plain_codes,
        "warning": "Save these codes securely. They will not be shown again."
    }


@router.post("/2fa/verify-login")
async def verify_2fa_login(data: TwoFactorVerify, current_user: dict = Depends(get_current_user)):
    """
    Verify 2FA code during login.
    This endpoint is called after initial password authentication.
    """
    user_id = current_user["id"]
    is_valid = await TwoFactorService.verify_totp(user_id, data.code)
    
    if not is_valid:
        raise HTTPException(
            status_code=401, 
            detail="Invalid 2FA code"
        )
    
    # Return new tokens (2FA verified session)
    token = create_token(user_id, two_factor_verified=True, password_changed_at=current_user.get("password_changed_at"))
    refresh_token = create_refresh_token(user_id)
    
    return {
        "access_token": token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


@router.get("/2fa/backup-codes")
async def get_backup_codes(current_user: dict = Depends(get_current_user)):
    """Get count of remaining (unused, unexpired) backup codes.

    Note: actual codes are only shown ONCE at generation time. If lost,
    use `/2fa/regenerate-backup-codes` to issue new ones.
    """
    user_id = current_user["id"]
    codes = await TwoFactorService.get_backup_codes(user_id)

    return {
        "remaining": len(codes),
        "message": "Plain backup codes are only shown at generation. Use /2fa/regenerate-backup-codes to issue new ones."
    }


@router.post("/2fa/regenerate-backup-codes")
async def regenerate_backup_codes(current_user: dict = Depends(get_current_user)):
    """
    Regenerate backup codes (invalidates all old unused codes).
    Returns plain codes ONCE - they cannot be retrieved later.
    """
    user_id = current_user["id"]
    plain_codes = await TwoFactorService.regenerate_backup_codes(user_id)

    return {
        "message": "Backup codes regenerated",
        "codes": plain_codes,
        "warning": "Save these codes securely. They will not be shown again."
    }


@router.post("/2fa/disable")
async def disable_2fa(data: TwoFactorDisable, current_user: dict = Depends(get_current_user)):
    """
    Disable 2FA after verifying password.
    All sessions will be invalidated.
    """
    user_id = current_user["id"]
    success = await TwoFactorService.disable_2fa(user_id, data.password)
    
    if not success:
        raise HTTPException(
            status_code=401, 
            detail="Invalid password"
        )
    
    return {"message": "2FA disabled successfully"}

# ============== PASSWORD CHANGE ==============

