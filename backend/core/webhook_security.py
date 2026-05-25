"""
Webhook Security System for GCN
Provides signature verification and secure webhook handling
"""
import hmac
import hashlib
import logging
import json
import os
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, Callable
from fastapi import Request, HTTPException, Depends
from pydantic import BaseModel

logger = logging.getLogger(__name__)

class WebhookPayload(BaseModel):
    """Base webhook payload model"""
    event_type: str
    event_id: str
    timestamp: str
    data: Dict[str, Any]

class WebhookSecurity:
    """
    Webhook security manager with signature verification and replay attack prevention
    """

    def __init__(self):
        self.webhook_secrets: Dict[str, str] = {}
        self.processed_events: set = set()
        self.max_age_seconds = 300  # 5 minutes

    def register_webhook_secret(self, provider: str, secret: str):
        """Register webhook secret for a provider"""
        self.webhook_secrets[provider] = secret
        logger.info(f"Registered webhook secret for provider: {provider}")

    def unregister_webhook_secret(self, provider: str):
        """Remove webhook secret for a provider"""
        if provider in self.webhook_secrets:
            del self.webhook_secrets[provider]
            logger.info(f"Unregistered webhook secret for provider: {provider}")

    async def verify_webhook_signature(
        self,
        request: Request,
        provider: str,
        signature_header: str = "X-Webhook-Signature",
        timestamp_header: str = "X-Webhook-Timestamp"
    ) -> Dict[str, Any]:
        """
        Verify webhook signature and prevent replay attacks

        Args:
            request: FastAPI request object
            provider: Webhook provider name
            signature_header: Header containing signature
            timestamp_header: Header containing timestamp

        Returns:
            Parsed webhook payload

        Raises:
            HTTPException: If verification fails
        """
        # Get webhook secret
        if provider not in self.webhook_secrets:
            logger.error(f"No webhook secret registered for provider: {provider}")
            raise HTTPException(status_code=500, detail="Webhook configuration error")

        secret = self.webhook_secrets[provider]

        # Get signature and timestamp from headers
        signature = request.headers.get(signature_header)
        timestamp_str = request.headers.get(timestamp_header)

        if not signature:
            logger.warning(f"Missing signature header for {provider} webhook")
            raise HTTPException(status_code=400, detail="Missing webhook signature")

        if not timestamp_str:
            logger.warning(f"Missing timestamp header for {provider} webhook")
            raise HTTPException(status_code=400, detail="Missing webhook timestamp")

        # Parse timestamp and check age
        try:
            timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            now = datetime.now(timezone.utc)
            age = (now - timestamp).total_seconds()

            if age > self.max_age_seconds:
                logger.warning(f"Webhook too old: {age}s for {provider}")
                raise HTTPException(status_code=400, detail="Webhook timestamp too old")

            if age < -60:  # Allow 1 minute clock skew
                logger.warning(f"Webhook from future: {age}s for {provider}")
                raise HTTPException(status_code=400, detail="Webhook timestamp in future")

        except ValueError:
            logger.warning(f"Invalid timestamp format for {provider} webhook")
            raise HTTPException(status_code=400, detail="Invalid webhook timestamp format")

        # Get raw body
        body = await request.body()

        # Create expected signature
        payload = f"{timestamp_str}.{body.decode('utf-8')}"
        expected_signature = hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Verify signature
        if not hmac.compare_digest(signature, expected_signature):
            logger.warning(f"Invalid webhook signature for {provider}")
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

        # Parse JSON payload
        try:
            payload_data = json.loads(body.decode('utf-8'))
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON payload for {provider} webhook")
            raise HTTPException(status_code=400, detail="Invalid webhook payload")

        # Check for replay attacks
        event_id = payload_data.get('event_id') or payload_data.get('id')
        if event_id:
            event_key = f"{provider}:{event_id}"
            if event_key in self.processed_events:
                logger.warning(f"Replay attack detected for {provider} event {event_id}")
                raise HTTPException(status_code=400, detail="Webhook event already processed")

            # Store processed event (with TTL)
            self.processed_events.add(event_key)

            # Clean up old events (simple implementation - in production use Redis with TTL)
            # This is a basic implementation; production should use Redis or similar
            if len(self.processed_events) > 10000:  # Prevent memory leak
                # Remove oldest half
                sorted_events = sorted(self.processed_events)
                remove_count = len(sorted_events) // 2
                for event in sorted_events[:remove_count]:
                    self.processed_events.discard(event)

        logger.info(f"Successfully verified webhook from {provider}")
        return payload_data

# Stripe webhook verification
class StripeWebhookSecurity(WebhookSecurity):
    """Stripe-specific webhook security"""

    def __init__(self, webhook_secret: str):
        super().__init__()
        self.register_webhook_secret("stripe", webhook_secret)

    async def verify_stripe_webhook(self, request: Request) -> Dict[str, Any]:
        """Verify Stripe webhook with their specific signature format"""
        # Stripe uses 'Stripe-Signature' header with timestamp and signature
        signature_header = request.headers.get("Stripe-Signature")
        if not signature_header:
            raise HTTPException(status_code=400, detail="Missing Stripe signature")

        # Parse Stripe signature format: t=1234567890,v1=signature
        parts = {}
        for part in signature_header.split(','):
            if '=' in part:
                key, value = part.split('=', 1)
                parts[key] = value

        timestamp = parts.get('t')
        v1_signature = parts.get('v1')

        if not timestamp or not v1_signature:
            raise HTTPException(status_code=400, detail="Invalid Stripe signature format")

        # Get webhook secret
        secret = self.webhook_secrets.get("stripe")
        if not secret:
            raise HTTPException(status_code=500, detail="Stripe webhook secret not configured")

        # Get raw body
        body = await request.body()

        # Create signed payload
        signed_payload = f"{timestamp}.{body.decode('utf-8')}"

        # Compute expected signature
        expected_signature = hmac.new(
            secret.encode('utf-8'),
            signed_payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Verify signature
        if not hmac.compare_digest(v1_signature, expected_signature):
            logger.warning("Invalid Stripe webhook signature")
            raise HTTPException(status_code=401, detail="Invalid Stripe webhook signature")

        # Parse payload
        try:
            payload = json.loads(body.decode('utf-8'))
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid Stripe webhook payload")

        # Check event age (Stripe recommends checking within tolerance)
        event_timestamp = payload.get('created')
        if event_timestamp:
            now = datetime.now(timezone.utc).timestamp()
            age = now - event_timestamp
            if age > 300:  # 5 minutes
                raise HTTPException(status_code=400, detail="Stripe webhook event too old")

        # Check for duplicate events using event ID
        event_id = payload.get('id')
        if event_id:
            if event_id in self.processed_events:
                raise HTTPException(status_code=400, detail="Duplicate Stripe webhook event")

            self.processed_events.add(event_id)

            # Cleanup (keep last 1000 events)
            if len(self.processed_events) > 1000:
                self.processed_events.clear()  # Simple cleanup

        return payload

# GitHub webhook verification
class GitHubWebhookSecurity(WebhookSecurity):
    """GitHub-specific webhook security"""

    def __init__(self, webhook_secret: str):
        super().__init__()
        self.register_webhook_secret("github", webhook_secret)

    async def verify_github_webhook(self, request: Request) -> Dict[str, Any]:
        """Verify GitHub webhook signature"""
        signature = request.headers.get("X-Hub-Signature-256")
        if not signature:
            raise HTTPException(status_code=400, detail="Missing GitHub signature")

        # GitHub uses sha256
        if not signature.startswith("sha256="):
            raise HTTPException(status_code=400, detail="Invalid GitHub signature format")

        provided_signature = signature[7:]  # Remove "sha256=" prefix

        secret = self.webhook_secrets.get("github")
        if not secret:
            raise HTTPException(status_code=500, detail="GitHub webhook secret not configured")

        body = await request.body()

        # Compute expected signature
        expected_signature = hmac.new(
            secret.encode('utf-8'),
            body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(provided_signature, expected_signature):
            logger.warning("Invalid GitHub webhook signature")
            raise HTTPException(status_code=401, detail="Invalid GitHub webhook signature")

        try:
            payload = json.loads(body.decode('utf-8'))
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid GitHub webhook payload")

        return payload

# Global webhook security instances
webhook_security = WebhookSecurity()

# Dependency functions for FastAPI routes
async def verify_generic_webhook(request: Request, provider: str) -> Dict[str, Any]:
    """Dependency for generic webhook verification"""
    return await webhook_security.verify_webhook_signature(request, provider)

async def verify_stripe_webhook(request: Request) -> Dict[str, Any]:
    """Dependency for Stripe webhook verification"""
    # Get webhook secret from environment
    webhook_secret = os.environ.get("STRIPE_WEBHOOK_SECRET")
    if not webhook_secret:
        raise HTTPException(status_code=500, detail="Stripe webhook secret not configured")

    stripe_security = StripeWebhookSecurity(webhook_secret)
    return await stripe_security.verify_stripe_webhook(request)

async def verify_github_webhook(request: Request) -> Dict[str, Any]:
    """Dependency for GitHub webhook verification"""
    # Get webhook secret from environment
    webhook_secret = os.environ.get("GITHUB_WEBHOOK_SECRET")
    if not webhook_secret:
        raise HTTPException(status_code=500, detail="GitHub webhook secret not configured")

    github_security = GitHubWebhookSecurity(webhook_secret)
    return await github_security.verify_github_webhook(request)