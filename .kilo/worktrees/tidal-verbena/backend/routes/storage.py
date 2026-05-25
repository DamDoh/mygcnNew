"""
Storage Routes for GCN Backend
Handles serving stored files (images, etc.) publicly
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
import urllib.parse
import logging

from core.storage import get_object, _storage_key

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Storage"])


@router.get("/storage/public/{path:path}")
async def get_public_file(path: str):
    """
    Serve a publicly accessible file from storage.
    This endpoint allows images uploaded to feed, solutions, and events
    to be accessed without authentication.
    """
    # Check if storage is initialized
    if not _storage_key:
        raise HTTPException(
            status_code=503,
            detail="Storage service not available. Please configure EMERGENT_LLM_KEY."
        )
    
    # Decode the path if it was URL-encoded
    decoded_path = urllib.parse.unquote(path)
    
    try:
        content, content_type = get_object(decoded_path)
        return Response(
            content=content,
            media_type=content_type,
            headers={
                "Cache-Control": "public, max-age=86400",  # Cache for 24 hours
                "Access-Control-Allow-Origin": "*"
            }
        )
    except Exception as e:
        logger.error(f"Failed to retrieve file {path}: {e}")
        raise HTTPException(status_code=404, detail="File not found")
