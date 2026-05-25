"""
Centralized Email Utilities for GCN
Common email sending patterns with consistent error handling and logging
"""
import os
import logging
from typing import Optional, Dict, Any
from functools import wraps

logger = logging.getLogger(__name__)


class EmailSender:
    """
    Centralized email sending utility with consistent error handling.
    Replaces scattered print() statements with proper logging.
    """
    
    @staticmethod
    def is_configured() -> bool:
        """Check if email service is properly configured"""
        api_key = os.environ.get('RESEND_API_KEY')
        return bool(api_key)
    
    @staticmethod
    def get_sender_email() -> str:
        """Get configured sender email or default"""
        return os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
    
    @staticmethod
    def log_email_attempt(to_email: str, subject: str, context: str = ""):
        """Log email sending attempt"""
        logger.info(f"[EMAIL] To: {to_email}, Subject: {subject}, Context: {context}")
    
    @staticmethod
    def log_email_success(to_email: str, email_id: str):
        """Log successful email delivery"""
        logger.info(f"[EMAIL] Sent successfully to {to_email}: {email_id}")
    
    @staticmethod
    def log_email_error(to_email: str, error: str):
        """Log email sending error"""
        logger.error(f"[EMAIL ERROR] Failed to send to {to_email}: {error}")
    
    @staticmethod
    def log_email_skipped(reason: str, context: str = ""):
        """Log when email is skipped due to configuration"""
        logger.warning(f"[EMAIL] Skipped - {reason}. Context: {context}")


def require_email_config(func):
    """
    Decorator to ensure email is properly configured before sending.
    Logs appropriately if email cannot be sent.
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        if not EmailSender.is_configured():
            context = f"{func.__module__}.{func.__name__}"
            EmailSender.log_email_skipped(
                "RESEND_API_KEY not configured", 
                context
            )
            return {"status": "skipped", "reason": "API key not configured"}
        return await func(*args, **kwargs)
    return wrapper


# Convenience functions for consistent logging across the codebase
def log_info(message: str, module: str = ""):
    """Centralized info logging for email operations"""
    logger.info(f"[EMAIL] {message}")


def log_warning(message: str, module: str = ""):
    """Centralized warning logging for email operations"""
    logger.warning(f"[EMAIL] {message}")


def log_error(message: str, module: str = ""):
    """Centralized error logging for email operations"""
    logger.error(f"[EMAIL ERROR] {message}")
