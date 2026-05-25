"""
Webhook Endpoints for GCN Backend
Handles Stripe and other payment provider webhooks
"""
import os
import logging
from fastapi import APIRouter, HTTPException, Request, Header
from typing import Optional
import stripe

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])

# Stripe webhook secret - MUST be configured in production
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET')

# In production, STRIPE_WEBHOOK_SECRET must be set
# if not STRIPE_WEBHOOK_SECRET:
#     raise ValueError("STRIPE_WEBHOOK_SECRET environment variable is required for production")


def verify_stripe_signature(payload: bytes, signature: str) -> bool:
    """Verify Stripe webhook signature using stripe library
    
    Uses STRIPE_WEBHOOK_SECRET to construct and verify the event.
    """
    if not STRIPE_WEBHOOK_SECRET:
        logger.error("Stripe webhook secret not configured - rejecting webhook")
        return False
    
    if not signature:
        logger.warning("Missing Stripe signature header")
        return False
    
    try:
        stripe.Webhook.construct_event(
            payload=payload,
            sig_header=signature,
            secret=STRIPE_WEBHOOK_SECRET
        )
        return True
    except (ValueError, stripe.error.SignatureVerificationError) as e:
        logger.warning(f"Stripe signature verification failed: {e}")
        return False


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: Optional[str] = Header(None)
):
    """Handle Stripe webhook events
    
    Events handled:
    - checkout.session.completed: Issue ticket after payment
    - payment_intent.succeeded: Confirm payment
    - payment_intent.payment_failed: Handle failed payment
    """
    # Get raw body for signature verification
    payload = await request.body()
    
    # Verify signature
    if stripe_signature:
        if not verify_stripe_signature(payload, stripe_signature):
            logger.warning("Invalid Stripe webhook signature")
            raise HTTPException(status_code=400, detail="Invalid signature")
    
    try:
        event = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    event_type = event.get('type')
    data = event.get('data', {}).get('object', {})
    
    logger.info(f"Stripe webhook received: {event_type}")
    
    if event_type == 'checkout.session.completed':
        # Extract customer and session details
        customer_email = data.get('customer_email')
        customer_id = data.get('customer')
        session_id = data.get('id')
        
        # Find pending ticket and confirm it
        try:
            from core.database import db
            ticket = await db.tickets.find_one({
                "stripe_session_id": session_id,
                "status": "pending"
            })
            
            if ticket:
                await db.tickets.update_one(
                    {"id": ticket["id"]},
                    {"$set": {
                        "status": "valid",
                        "payment_confirmed_at": data.get("created")
                    }}
                )
                logger.info(f"Ticket {ticket['id']} confirmed for session {session_id}")
            else:
                logger.warning(f"No pending ticket found for session {session_id}")
        except Exception as e:
            logger.error(f"Database error processing checkout session: {e}")
            # Return success to Stripe to avoid retry - log for manual review
            return {"status": "received", "error": "internal_error"}
    
    elif event_type == 'payment_intent.succeeded':
        payment_intent_id = data.get('id')
        logger.info(f"Payment succeeded: {payment_intent_id}")
    
    elif event_type == 'payment_intent.payment_failed':
        payment_intent_id = data.get('id')
        error_message = data.get('last_payment_error', {}).get('message', 'Unknown error')
        logger.warning(f"Payment failed: {payment_intent_id} - {error_message}")
    
    else:
        logger.info(f"Unhandled Stripe event type: {event_type}")
    
    return {"status": "received"}


@router.get("/health")
async def webhook_health():
    """Health check for webhook endpoint"""
    return {
        "status": "healthy",
        "stripe_configured": bool(STRIPE_WEBHOOK_SECRET)
    }