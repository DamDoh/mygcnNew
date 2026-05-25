"""
Email Service for GCN
Handles sending transactional emails via Resend
"""
import os
import asyncio
import logging
import resend
from datetime import datetime, timezone
from typing import Optional
from dotenv import load_dotenv

# Ensure environment variables are loaded
load_dotenv()

logger = logging.getLogger(__name__)


def get_resend_config():
    """Get Resend configuration - called at runtime to ensure env vars are loaded"""
    api_key = os.environ.get('RESEND_API_KEY')
    sender_email = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
    return api_key, sender_email


def get_event_reminder_html(
    user_name: str,
    event_title: str,
    event_date: str,
    event_time: str,
    event_format: str,
    event_location: str,
    ticket_tier: str,
    event_url: str,
    reminder_type: str = "24h",
    sessions: list = None,
    activities: list = None
) -> str:
    """Generate HTML email for event reminder with optional schedule details"""
    
    time_message = "24 hours" if reminder_type == "24h" else "1 hour"
    urgency_color = "#f59e0b" if reminder_type == "1h" else "#3b82f6"
    
    # Build schedule section if sessions or activities exist
    schedule_section = ""
    if sessions or activities:
        schedule_section = f"""
                    <!-- Event Schedule -->
                    <tr>
                        <td style="padding: 0 40px 30px 40px;">
                            <h4 style="color: #1e293b; margin: 0 0 15px 0; font-size: 16px; font-weight: 600;">
                                📋 Event Schedule
                            </h4>
                            <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; border-radius: 8px; overflow: hidden;">
"""
        
        # Add sessions
        if sessions:
            for session in sessions[:5]:  # Limit to 5 sessions to keep email concise
                session_title = session.get("title", "Session")
                session_start = session.get("starts_at", "")
                session_end = session.get("ends_at", "")
                try:
                    start_dt = datetime.fromisoformat(session_start.replace("Z", "+00:00"))
                    session_time = start_dt.strftime("%I:%M %p")
                except:
                    session_time = "TBD"
                
                schedule_section += f"""
                                <tr>
                                    <td style="padding: 10px 15px; border-bottom: 1px solid #e2e8f0;">
                                        <span style="color: #1e293b; font-size: 14px; font-weight: 500;">{session_title}</span>
                                        <span style="color: #64748b; font-size: 12px; float: right;">{session_time}</span>
                                    </td>
                                </tr>
"""
        
        # Add activities
        if activities:
            for activity in activities[:3]:  # Limit to 3 activities
                activity_title = activity.get("title", "Activity")
                activity_start = activity.get("starts_at", "")
                try:
                    start_dt = datetime.fromisoformat(activity_start.replace("Z", "+00:00"))
                    activity_time = start_dt.strftime("%I:%M %p")
                except:
                    activity_time = "TBD"
                
                schedule_section += f"""
                                <tr>
                                    <td style="padding: 10px 15px; border-bottom: 1px solid #e2e8f0;">
                                        <span style="color: #475569; font-size: 14px;">• {activity_title}</span>
                                        <span style="color: #64748b; font-size: 12px; float: right;">{activity_time}</span>
                                    </td>
                                </tr>
"""
        
        schedule_section += """
                            </table>
                        </td>
                    </tr>
"""
    
    return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8fafc;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 100%); padding: 30px; text-align: center;">
                            <h1 style="color: #d4af37; margin: 0; font-size: 28px; font-weight: bold;">GCN</h1>
                            <p style="color: #94a3b8; margin: 8px 0 0 0; font-size: 14px;">Global Council of Nations</p>
                        </td>
                    </tr>
                    
                    <!-- Reminder Badge -->
                    <tr>
                        <td style="padding: 30px 40px 0 40px; text-align: center;">
                            <span style="display: inline-block; background-color: {urgency_color}; color: white; padding: 8px 20px; border-radius: 20px; font-size: 14px; font-weight: 600;">
                                ⏰ Starting in {time_message}
                            </span>
                        </td>
                    </tr>
                    
                    <!-- Content -->
                    <tr>
                        <td style="padding: 30px 40px;">
                            <h2 style="color: #1e293b; margin: 0 0 20px 0; font-size: 22px;">
                                Hi {user_name},
                            </h2>
                            <p style="color: #475569; font-size: 16px; line-height: 1.6; margin: 0 0 25px 0;">
                                This is a friendly reminder that your event is starting soon!
                            </p>
                            
                            <!-- Event Card -->
                            <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f1f5f9; border-radius: 10px; overflow: hidden;">
                                <tr>
                                    <td style="padding: 25px;">
                                        <h3 style="color: #1e3a5f; margin: 0 0 15px 0; font-size: 20px; font-weight: bold;">
                                            {event_title}
                                        </h3>
                                        <table cellpadding="0" cellspacing="0">
                                            <tr>
                                                <td style="padding: 5px 0;">
                                                    <span style="color: #64748b; font-size: 14px;">📅 Date:</span>
                                                    <span style="color: #1e293b; font-size: 14px; font-weight: 500; margin-left: 8px;">{event_date}</span>
                                                </td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 5px 0;">
                                                    <span style="color: #64748b; font-size: 14px;">🕐 Time:</span>
                                                    <span style="color: #1e293b; font-size: 14px; font-weight: 500; margin-left: 8px;">{event_time}</span>
                                                </td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 5px 0;">
                                                    <span style="color: #64748b; font-size: 14px;">📍 Location:</span>
                                                    <span style="color: #1e293b; font-size: 14px; font-weight: 500; margin-left: 8px;">{event_location}</span>
                                                </td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 5px 0;">
                                                    <span style="color: #64748b; font-size: 14px;">🎫 Your Ticket:</span>
                                                    <span style="color: #1e293b; font-size: 14px; font-weight: 500; margin-left: 8px;">{ticket_tier}</span>
                                                </td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>
{schedule_section}
                            <!-- CTA Button -->
                            <table width="100%" cellpadding="0" cellspacing="0" style="margin-top: 30px;">
                                <tr>
                                    <td align="center">
                                        <a href="{event_url}" style="display: inline-block; background-color: #d4af37; color: #1e3a5f; padding: 14px 35px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 16px;">
                                            View Event Details
                                        </a>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #f8fafc; padding: 25px 40px; border-top: 1px solid #e2e8f0;">
                            <p style="color: #94a3b8; font-size: 12px; margin: 0; text-align: center;">
                                You're receiving this because you registered for this event on GCN.<br>
                                © {datetime.now().year} Global Council of Nations. All rights reserved.
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""


def get_ticket_confirmation_html(
    user_name: str,
    event_title: str,
    event_date: str,
    event_time: str,
    ticket_tier: str,
    ticket_price: str,
    event_url: str,
    google_calendar_url: str
) -> str:
    """Generate HTML email for ticket confirmation"""
    
    return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8fafc;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 100%); padding: 30px; text-align: center;">
                            <h1 style="color: #d4af37; margin: 0; font-size: 28px; font-weight: bold;">GCN</h1>
                            <p style="color: #94a3b8; margin: 8px 0 0 0; font-size: 14px;">Global Council of Nations</p>
                        </td>
                    </tr>
                    
                    <!-- Success Badge -->
                    <tr>
                        <td style="padding: 30px 40px 0 40px; text-align: center;">
                            <span style="display: inline-block; background-color: #22c55e; color: white; padding: 8px 20px; border-radius: 20px; font-size: 14px; font-weight: 600;">
                                ✓ Registration Confirmed
                            </span>
                        </td>
                    </tr>
                    
                    <!-- Content -->
                    <tr>
                        <td style="padding: 30px 40px;">
                            <h2 style="color: #1e293b; margin: 0 0 20px 0; font-size: 22px;">
                                Welcome, {user_name}!
                            </h2>
                            <p style="color: #475569; font-size: 16px; line-height: 1.6; margin: 0 0 25px 0;">
                                Your registration for the following event has been confirmed:
                            </p>
                            
                            <!-- Ticket Card -->
                            <table width="100%" cellpadding="0" cellspacing="0" style="background: linear-gradient(135deg, #1e3a5f 0%, #2d4a6f 100%); border-radius: 10px; overflow: hidden;">
                                <tr>
                                    <td style="padding: 25px;">
                                        <h3 style="color: #d4af37; margin: 0 0 15px 0; font-size: 20px; font-weight: bold;">
                                            {event_title}
                                        </h3>
                                        <table cellpadding="0" cellspacing="0">
                                            <tr>
                                                <td style="padding: 5px 0;">
                                                    <span style="color: #94a3b8; font-size: 14px;">📅 Date:</span>
                                                    <span style="color: #ffffff; font-size: 14px; font-weight: 500; margin-left: 8px;">{event_date}</span>
                                                </td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 5px 0;">
                                                    <span style="color: #94a3b8; font-size: 14px;">🕐 Time:</span>
                                                    <span style="color: #ffffff; font-size: 14px; font-weight: 500; margin-left: 8px;">{event_time}</span>
                                                </td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 5px 0;">
                                                    <span style="color: #94a3b8; font-size: 14px;">🎫 Ticket:</span>
                                                    <span style="color: #ffffff; font-size: 14px; font-weight: 500; margin-left: 8px;">{ticket_tier}</span>
                                                </td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 5px 0;">
                                                    <span style="color: #94a3b8; font-size: 14px;">💰 Price:</span>
                                                    <span style="color: #22c55e; font-size: 14px; font-weight: 600; margin-left: 8px;">{ticket_price}</span>
                                                </td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>
                            
                            <!-- CTA Buttons -->
                            <table width="100%" cellpadding="0" cellspacing="0" style="margin-top: 30px;">
                                <tr>
                                    <td align="center">
                                        <a href="{event_url}" style="display: inline-block; background-color: #d4af37; color: #1e3a5f; padding: 14px 30px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 15px; margin-right: 10px;">
                                            View Event
                                        </a>
                                        <a href="{google_calendar_url}" style="display: inline-block; background-color: #3b82f6; color: #ffffff; padding: 14px 30px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 15px;">
                                            Add to Calendar
                                        </a>
                                    </td>
                                </tr>
                            </table>
                            
                            <p style="color: #64748b; font-size: 14px; line-height: 1.6; margin: 25px 0 0 0; text-align: center;">
                                We'll send you a reminder 24 hours and 1 hour before the event starts.
                            </p>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #f8fafc; padding: 25px 40px; border-top: 1px solid #e2e8f0;">
                            <p style="color: #94a3b8; font-size: 12px; margin: 0; text-align: center;">
                                © {datetime.now().year} Global Council of Nations. All rights reserved.
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""


async def send_email(
    to_email: str,
    subject: str,
    html_content: str
) -> dict:
    """Send email via Resend (async wrapper)"""
    
    api_key, sender_email = get_resend_config()
    
    if not api_key:
        logger.warning("Resend API key not configured - email not sent")
        return {"status": "skipped", "reason": "API key not configured"}
    
    # Set API key for this request
    resend.api_key = api_key
    
    params = {
        "from": sender_email,
        "to": [to_email],
        "subject": subject,
        "html": html_content
    }
    
    try:
        # Run sync SDK in thread to keep FastAPI non-blocking
        email_response = await asyncio.to_thread(resend.Emails.send, params)
        logger.info(f"Email sent to {to_email}: {email_response.get('id', 'unknown')}")
        return {
            "status": "success",
            "email_id": email_response.get("id"),
            "to": to_email
        }
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "to": to_email
        }


async def send_event_reminder(
    user_email: str,
    user_name: str,
    event: dict,
    ticket: dict,
    reminder_type: str = "24h",
    schedule_data: dict = None
) -> dict:
    """Send event reminder email with optional schedule details"""
    
    # Format event details
    starts_at = datetime.fromisoformat(event["starts_at"].replace("Z", "+00:00"))
    event_date = starts_at.strftime("%B %d, %Y")
    event_time = starts_at.strftime("%I:%M %p %Z")
    
    event_location = "Virtual Event"
    if event.get("format") == "physical" and event.get("location_name"):
        event_location = event["location_name"]
    elif event.get("virtual_room_url"):
        event_location = f"Virtual - {event['virtual_room_url']}"
    
    event_url = f"https://gcn-leaders-1.preview.emergentagent.com/events/{event['id']}"
    
    subject_prefix = "⏰ " if reminder_type == "1h" else "📅 "
    time_text = "1 Hour" if reminder_type == "1h" else "24 Hours"
    subject = f"{subject_prefix}Reminder: {event['title']} starts in {time_text}"
    
    # Extract schedule details if provided
    sessions = schedule_data.get("sessions", []) if schedule_data else []
    activities = schedule_data.get("activities", []) if schedule_data else []
    
    html = get_event_reminder_html(
        user_name=user_name,
        event_title=event["title"],
        event_date=event_date,
        event_time=event_time,
        event_format=event.get("format", "virtual"),
        event_location=event_location,
        ticket_tier=ticket.get("tier_name", "General"),
        event_url=event_url,
        reminder_type=reminder_type,
        sessions=sessions,
        activities=activities
    )
    
    return await send_email(user_email, subject, html)


async def send_ticket_confirmation_email(
    user_email: str,
    user_name: str,
    event: dict,
    ticket: dict
) -> dict:
    """Send ticket confirmation email"""
    
    # Format event details
    starts_at = datetime.fromisoformat(event["starts_at"].replace("Z", "+00:00"))
    event_date = starts_at.strftime("%B %d, %Y")
    event_time = starts_at.strftime("%I:%M %p")
    
    ticket_price = "Free" if ticket.get("purchase_price", 0) == 0 else f"${ticket['purchase_price']:.2f}"
    
    event_url = f"https://gcn-leaders-1.preview.emergentagent.com/events/{event['id']}"
    
    # Generate Google Calendar URL
    start_formatted = starts_at.strftime("%Y%m%dT%H%M%SZ")
    ends_at = datetime.fromisoformat(event["ends_at"].replace("Z", "+00:00"))
    end_formatted = ends_at.strftime("%Y%m%dT%H%M%SZ")
    google_calendar_url = f"https://calendar.google.com/calendar/render?action=TEMPLATE&text={event['title']}&dates={start_formatted}/{end_formatted}"
    
    subject = f"🎫 You're registered: {event['title']}"
    
    html = get_ticket_confirmation_html(
        user_name=user_name,
        event_title=event["title"],
        event_date=event_date,
        event_time=event_time,
        ticket_tier=ticket.get("tier_name", "General"),
        ticket_price=ticket_price,
        event_url=event_url,
        google_calendar_url=google_calendar_url
    )
    
    return await send_email(user_email, subject, html)


async def send_cohost_invitation_email(
    to_email: str,
    inviter_name: str,
    event_title: str,
    invite_message: str,
    role: str,
    expires_at: str
) -> dict:
    """Send co-host invitation email"""
    
    # Format expiration date
    expires_dt = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
    expiration_date = expires_dt.strftime("%B %d, %Y at %I:%M %p %Z")
    
    role_display = "Co-Host" if role == "co_host" else "Assistant Host"
    
    subject = f"🎤 You're invited to be a {role_display} for: {event_title}"
    
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Co-Host Invitation</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 10px 10px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 24px;">🎤 Co-Host Invitation</h1>
    </div>
    
    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e0e0e0;">
        <p>Hello,</p>
        
        <p><strong>{inviter_name}</strong> has invited you to be a <strong>{role_display}</strong> for the event:</p>
        
        <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #667eea;">
            <h2 style="margin-top: 0; color: #667eea;">{event_title}</h2>
        </div>
"""
    
    if invite_message:
        html += f"""
        <p><strong>Personal Message:</strong></p>
        <div style="background: white; padding: 15px; border-radius: 8px; margin: 10px 0; font-style: italic; color: #555;">
            "{invite_message}"
        </div>
"""
    
    html += f"""
        <p>As a {role_display}, you'll be able to:</p>
        <ul style="background: white; padding: 20px 20px 20px 40px; border-radius: 8px; margin: 15px 0;">
            <li>Manage attendees</li>
            <li>Check in guests</li>
            <li>Send event notifications</li>
"""
    
    if role == "co_host":
        html += """
            <li>Manage payments</li>
            <li>Export attendee lists</li>
            <li>Manage other hosts</li>
"""
    
    html += f"""
        </ul>
        
        <p style="color: #666; font-size: 14px;">⏰ This invitation expires on {expiration_date}</p>
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="https://gcn-leaders-1.preview.emergentagent.com/my-invitations" 
               style="background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 25px; font-weight: bold; display: inline-block;">
                View Invitation
            </a>
        </div>
        
        <p style="color: #999; font-size: 12px; margin-top: 30px;">
            If you don't have an account yet, you'll need to sign up first to accept this invitation.
        </p>
    </div>
</body>
</html>
"""
    
    return await send_email(to_email, subject, html)



async def send_data_export_email(
    to_email: str,
    user_id: str,
    download_url: str,
    expires_days: int = 7,
) -> dict:
    """Send GDPR data-export download notification email."""
    subject = "Your GCN data export is ready"
    html = f"""
<!DOCTYPE html>
<html>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #333;">
    <div style="background: linear-gradient(135deg, #0F2C59 0%, #1a4480 100%); padding: 32px; border-radius: 12px; text-align: center; color: white; margin-bottom: 24px;">
        <h1 style="margin: 0 0 8px 0; font-size: 24px;">Your data export is ready</h1>
        <p style="margin: 0; opacity: 0.9;">Download your account data archive below.</p>
    </div>
    <div style="background: #f8fafc; padding: 24px; border-radius: 12px;">
        <p>Hi,</p>
        <p>Your data export request has been processed. You can download your archive (JSON) using the secure link below.</p>
        <p style="text-align: center; margin: 32px 0;">
            <a href="{download_url}" style="background: #0F2C59; color: white; padding: 14px 28px; text-decoration: none; border-radius: 8px; font-weight: 600; display: inline-block;">
                Download Archive
            </a>
        </p>
        <p style="color: #64748b; font-size: 14px;">
            This link will expire in <strong>{expires_days} day{"s" if expires_days != 1 else ""}</strong>. If you did not request this export,
            please contact GCN support immediately.
        </p>
        <p style="color: #94a3b8; font-size: 12px; margin-top: 32px;">
            User ID: <code>{user_id}</code>
        </p>
    </div>
</body>
</html>
"""
    return await send_email(to_email, subject, html)
