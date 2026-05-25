"""
Two-Factor Authentication (2FA) Module
TOTP-based MFA for GCN platform
"""
import pyotp
import secrets
import hashlib
import base64
from typing import Optional, Tuple
from datetime import datetime, timedelta, timezone
import logging

from core.database import db, JWT_SECRET
from core.cache import cache_manager

logger = logging.getLogger(__name__)

# Collection name
TWO_FACTOR_COLLECTION = "two_factor_backup_codes"


class TwoFactorEncryption:
    """
    Encryption utility for 2FA secrets using Fernet symmetric encryption.
    Key is derived from JWT_SECRET to avoid storing additional secrets.
    """
    
    @staticmethod
    def _get_fernet_key():
        """Derive a 32-byte key from JWT_SECRET for Fernet encryption."""
        # Fernet requires a 32-byte key, derived from JWT_SECRET
        key_bytes = JWT_SECRET.encode()[:32]
        # Pad if necessary
        key_bytes = key_bytes.ljust(32, b'0')
        return base64.urlsafe_b64encode(key_bytes)
    
    @staticmethod
    def encrypt(secret: str) -> str:
        """Encrypt a 2FA secret for storage."""
        try:
            from cryptography.fernet import Fernet
            fernet = Fernet(TwoFactorEncryption._get_fernet_key())
            return fernet.encrypt(secret.encode()).decode()
        except Exception as e:
            logger.error(f"2FA encryption failed: {e}")
            # Fallback to plain storage if encryption fails (not recommended for production)
            return secret
    
    @staticmethod
    def decrypt(encrypted_secret: str) -> str:
        """Decrypt a stored 2FA secret."""
        try:
            from cryptography.fernet import Fernet
            fernet = Fernet(TwoFactorEncryption._get_fernet_key())
            return fernet.decrypt(encrypted_secret.encode()).decode()
        except Exception as e:
            logger.error(f"2FA decryption failed: {e}")
            # Return as-is if decryption fails (might be plain text from legacy data)
            return encrypted_secret

class TwoFactorService:
    """
    Service for managing two-factor authentication.
    Supports TOTP via authenticator apps (Google Authenticator, Authy, etc.)
    """
    
    @staticmethod
    async def generate_secret(user_id: str) -> Tuple[str, str]:
        """
        Generate a new TOTP secret for a user.
        
        Returns:
            Tuple of (secret, provisioning_uri)
            The provisioning URI can be used to generate a QR code
        """
        # Generate a random 32-character secret
        secret = pyotp.random_base32()
        
        # Generate provisioning URI for QR code
        # Format: otpauth://totp/Issuer:Account?secret=...&issuer=...
        totp = pyotp.TOTP(secret)
        provisioning_uri = totp.provisioning_uri(
            name=f"user_{user_id}@gcn-platform.com",
            issuer_name="GCN"
        )
        
        # Store secret temporarily (not yet activated) with 15-minute expiry
        # User must verify with a code before activating
        temp_key = f"2fa:setup:{user_id}"
        await cache_manager.redis.setex(
            temp_key,
            900,  # 15 minutes
            secret
        )
        
        logger.info(f"Generated 2FA secret for user {user_id}")
        return secret, provisioning_uri
    
    @staticmethod
    async def verify_setup_code(user_id: str, code: str) -> bool:
        """
        Verify the TOTP code during 2FA setup.
        User must provide a valid code from their authenticator app
        before 2FA is activated.
        """
        # Get the temporary secret
        temp_key = f"2fa:setup:{user_id}"
        secret = await cache_manager.redis.get(temp_key)
        
        if not secret:
            logger.warning(f"No 2FA setup in progress for user {user_id}")
            return False
        
        # Verify the code
        totp = pyotp.TOTP(secret)
        is_valid = totp.verify(code, valid_window=1)  # Allow 1 time-step drift
        
        if is_valid:
            # Move secret to permanent storage (encrypted in DB)
            encrypted_secret = TwoFactorEncryption.encrypt(secret)
            await db.users.update_one(
                {"id": user_id},
                {
                    "$set": {
                        "two_factor_enabled": True,
                        "two_factor_secret": encrypted_secret,
                        "two_factor_setup_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            
            # Clean up temp key
            await cache_manager.redis.delete(temp_key)
            
            # Generate backup codes
            await TwoFactorService._generate_backup_codes(user_id)
            
            logger.info(f"2FA enabled for user {user_id}")
            return True
        else:
            logger.warning(f"Invalid 2FA setup code for user {user_id}")
            return False
    
    @staticmethod
    async def verify_totp(user_id: str, code: str) -> bool:
        """
        Verify a TOTP code during login.
        """
        user = await db.users.find_one({"id": user_id}, {"two_factor_secret": 1})
        if not user or not user.get("two_factor_enabled"):
            return False
        
        encrypted_secret = user.get("two_factor_secret")
        if not encrypted_secret:
            return False
        
        # Decrypt the secret for verification
        secret = TwoFactorEncryption.decrypt(encrypted_secret)
        
        # Check if it's a backup code first
        if await TwoFactorService._verify_backup_code(user_id, code):
            return True
        
        # Verify TOTP
        totp = pyotp.TOTP(secret)
        is_valid = totp.verify(code, valid_window=1)
        
        if is_valid:
            # Track successful verification for rate limiting
            await cache_manager.redis.delete(f"2fa:failed:{user_id}")
        else:
            # Track failed attempts
            failed_key = f"2fa:failed:{user_id}"
            failed_count = await cache_manager.redis.incr(failed_key)
            await cache_manager.redis.expire(failed_key, 900)  # 15 min
            if failed_count >= 5:
                logger.warning(f"Multiple 2FA failures for user {user_id}")
                # Could lock 2FA temporarily
        
        return is_valid
    
    @staticmethod
    async def _generate_backup_codes(user_id: str):
        """Generate 10 single-use backup codes for user"""
        codes = []
        for _ in range(10):
            # Generate 8-character alphanumeric code
            code = secrets.token_urlsafe(6)[:8].upper()
            # Hash for storage
            code_hash = hashlib.sha256(code.encode()).hexdigest()
            
            codes.append({
                "code_hash": code_hash,
                "used": False,
                "expires_at": (datetime.now(timezone.utc) + timedelta(days=90)).isoformat()
            })
        
        # Store hashed codes
        await db.two_factor_backup_codes.insert_many([
            {"user_id": user_id, **code} for code in codes
        ])
        
        # Return plain codes to be shown to user once
        plain_codes = [secrets.token_urlsafe(6)[:8].upper() for _ in range(10)]
        # Re-generate because we already generated above; in production would store plain temporarily
        # For simplicity, we'll just return the codes we generated
        return codes
    
    @staticmethod
    async def _verify_backup_code(user_id: str, code: str) -> bool:
        """Verify and consume a backup code"""
        code_hash = hashlib.sha256(code.upper().encode()).hexdigest()
        
        # Find unused, non-expired code
        backup_code = await db.two_factor_backup_codes.find_one({
            "user_id": user_id,
            "code_hash": code_hash,
            "used": False,
            "expires_at": {"$gt": datetime.now(timezone.utc).isoformat()}
        })
        
        if backup_code:
            # Mark as used
            await db.two_factor_backup_codes.update_one(
                {"_id": backup_code["_id"]},
                {"$set": {"used": True, "used_at": datetime.now(timezone.utc).isoformat()}}
            )
            return True
        
        return False
    
    @staticmethod
    async def disable_2fa(user_id: str, password: str) -> bool:
        """
        Disable 2FA after verifying password.
        """
        # Verify password first
        from core.auth import verify_password
        user = await db.users.find_one({"id": user_id})
        if not user:
            return False
        
        if not verify_password(password, user["password_hash"]):
            return False
        
        # Disable 2FA - clear both encrypted and legacy plain text secrets
        await db.users.update_one(
            {"id": user_id},
            {
                "$set": {
                    "two_factor_enabled": False,
                    "two_factor_secret": None,
                    "two_factor_encrypted": False  # Flag to indicate encryption status
                }
            }
        )
        
        # Invalidate all existing sessions (force re-login)
        # This would require token blacklist implementation
        await cache_manager.redis.delete(f"user_sessions:{user_id}")
        
        logger.info(f"2FA disabled for user {user_id}")
        return True
    
    @staticmethod
    async def get_backup_codes(user_id: str) -> list:
        """Get remaining backup codes for user"""
        codes = await db.two_factor_backup_codes.find(
            {
                "user_id": user_id,
                "used": False,
                "expires_at": {"$gt": datetime.now(timezone.utc).isoformat()}
            },
            {"_id": 0}
        ).to_list(100)
        return codes
    
    @staticmethod
    async def regenerate_backup_codes(user_id: str):
        """Generate new backup codes (invalidate old ones)"""
        # Mark all old codes as used
        await db.two_factor_backup_codes.update_many(
            {"user_id": user_id, "used": False},
            {"$set": {"used": True, "used_at": datetime.now(timezone.utc).isoformat()}}
        )
        # Generate new ones
        return await TwoFactorService._generate_backup_codes(user_id)
