"""
Storage Service for GCN Backend
Handles file uploads to Emergent Object Storage
"""
import os
import uuid
import logging
import asyncio
import requests
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

STORAGE_URL = "https://integrations.emergentagent.com/objstore/api/v1/storage"
APP_NAME = "gcn-leaders"

# Module-level storage key - initialized once
_storage_key: Optional[str] = None


def init_storage() -> str:
    """
    Initialize storage and get reusable storage key.
    Call once at startup - key is session-scoped.
    Returns None if not configured.
    """
    global _storage_key
    
    if _storage_key:
        return _storage_key
    
    emergent_key = os.environ.get("EMERGENT_LLM_KEY")
    if not emergent_key:
        logger.warning("EMERGENT_LLM_KEY not configured - storage unavailable")
        return None
    
    # Check if it's a placeholder key
    if "placeholder" in emergent_key.lower():
        logger.warning("Storage key appears to be a placeholder - storage unavailable")
        return None
    
    # Validate key format - Emergent keys should be substantial
    if len(emergent_key) < 20:
        logger.warning(f"EMERGENT_LLM_KEY appears too short ({len(emergent_key)} chars) - storage may not work")
    
    try:
        response = requests.post(
            f"{STORAGE_URL}/init",
            json={"emergent_key": emergent_key},
            timeout=30
        )
        response.raise_for_status()
        _storage_key = response.json()["storage_key"]
        logger.info("Storage initialized successfully")
        return _storage_key
    except Exception as e:
        logger.error(f"Storage initialization failed: {e}")
        return None


def get_storage_key() -> str:
    """Get the storage key, initializing if needed"""
    global _storage_key
    if not _storage_key:
        return init_storage()
    return _storage_key


def put_object(path: str, data: bytes, content_type: str) -> dict:
    """
    Upload a file to storage.
    
    Args:
        path: Storage path (no leading slash)
        data: File content as bytes
        content_type: MIME type
        
    Returns:
        dict with path, size, etag
    """
    key = get_storage_key()
    
    response = requests.put(
        f"{STORAGE_URL}/objects/{path}",
        headers={
            "X-Storage-Key": key,
            "Content-Type": content_type
        },
        data=data,
        timeout=120
    )
    response.raise_for_status()
    return response.json()


def get_object(path: str) -> Tuple[bytes, str]:
    """
    Download a file from storage.
    
    Args:
        path: Storage path
        
    Returns:
        Tuple of (content_bytes, content_type)
    """
    key = get_storage_key()
    
    response = requests.get(
        f"{STORAGE_URL}/objects/{path}",
        headers={"X-Storage-Key": key},
        timeout=60
    )
    response.raise_for_status()
    return response.content, response.headers.get("Content-Type", "application/octet-stream")


def upload_profile_image(user_id: str, file_data: bytes, filename: str, content_type: str) -> str:
    """
    Upload a profile image and return the storage path.
    
    Args:
        user_id: User ID
        file_data: Image bytes
        filename: Original filename
        content_type: MIME type
        
    Returns:
        Storage path
    """
    # Get file extension
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    
    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}.{ext}"
    path = f"{APP_NAME}/profiles/{user_id}/{unique_filename}"
    
    file_size = len(file_data)
    
    # Validate file type and size (H-8 fix)
    is_valid, error_msg = validate_image(content_type, file_size)
    if not is_valid:
        raise ValueError(f"Invalid profile image: {error_msg}")
    result = put_object(path, file_data, content_type)
    return result["path"]


def upload_cover_image(user_id: str, file_data: bytes, filename: str, content_type: str) -> str:
    """
    Upload a cover/banner image and return the storage path.
    
    Args:
        user_id: User ID
        file_data: Image bytes
        filename: Original filename
        content_type: MIME type
        
    Returns:
        Storage path
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    unique_filename = f"cover_{uuid.uuid4()}.{ext}"
    path = f"{APP_NAME}/covers/{user_id}/{unique_filename}"
    
    file_size = len(file_data)
    
    # Validate file type and size (H-8 fix)
    is_valid, error_msg = validate_image(content_type, file_size)
    if not is_valid:
        raise ValueError(f"Invalid cover image: {error_msg}")
    result = put_object(path, file_data, content_type)
    return result["path"]


# MIME type mapping
ALLOWED_IMAGE_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/gif": "gif",
    "image/webp": "webp"
}

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB


def validate_image(content_type: str, file_size: int) -> Tuple[bool, str]:
    """
    Validate image file type and size.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if content_type not in ALLOWED_IMAGE_TYPES:
        return False, f"Invalid file type. Allowed: {', '.join(ALLOWED_IMAGE_TYPES.keys())}"
    
    if file_size > MAX_FILE_SIZE:
        return False, f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
    
    return True, ""


def get_public_url(path: str) -> str:
    """
    Get the public URL for a stored object.
    The URL goes through the backend API which fetches from storage.
    
    Args:
        path: Storage path
        
    Returns:
        Public URL for the object (via backend API)
    """
    # Return URL that goes through our backend API
    # The path is URL-encoded to handle special characters
    import urllib.parse
    encoded_path = urllib.parse.quote(path, safe='')
    return f"/api/storage/public/{encoded_path}"


def delete_object(path: str) -> bool:
    """
    Delete an object from storage.
    
    Args:
        path: Storage path
        
    Returns:
        True if deleted successfully
    """
    try:
        key = get_storage_key()
        
        response = requests.delete(
            f"{STORAGE_URL}/objects/{path}",
            headers={"X-Storage-Key": key},
            timeout=30
        )
        response.raise_for_status()
        return True
    except Exception as e:
        logger.warning(f"Failed to delete object {path}: {e}")
        return False



async def upload_file_to_s3(
    file_data: bytes,
    key: str,
    content_type: str = "application/octet-stream",
) -> str:
    """
    Async wrapper that uploads bytes to Emergent Object Storage and returns
    the public download URL. Name kept for backward compatibility with
    callers that originally targeted S3.
    """
    await asyncio.to_thread(put_object, key, file_data, content_type)
    return get_public_url(key)
