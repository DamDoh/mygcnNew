"""
Email Templates for GCN Impact Reports and Digests
Contains HTML template generation functions extracted for maintainability
"""
from typing import List, Dict, Optional


def build_achievements_html(achievements: List[Dict]) -> str:
    """Generate HTML for the achievements section"""
    if not achievements:
        return ""
    
    items = "".join([
        f'''<div style="display: flex; align-items: flex-start; gap: 12px; padding: 12px 0; border-bottom: 1px solid #e5e7eb;">
            <span style="font-size: 24px;">{a.get("emoji", "🎯")}</span>
            <div>
                <p style="font-weight: 600; color: #1e293b; margin: 0;">{a["title"]}</p>
                <p style="color: #64748b; font-size: 14px; margin: 4px 0 0 0;">{a.get("description", "")}</p>
            </div>
        </div>'''
        for a in achievements[:5]
    ])
    
    return f'''
    <div style="margin: 24px 0;">
        <h3 style="color: #1e3a5f; margin: 0 0 16px 0; font-size: 18px;">🏆 Key Achievements</h3>
        {items}
    </div>
    '''


def build_contributors_html(contributors: List[Dict]) -> str:
    """Generate HTML for the top contributors section"""
    if not contributors:
        return ""
    
    items = "".join([
        f'''<div style="display: flex; align-items: center; gap: 12px; padding: 8px 0;">
            <div style="width: 40px; height: 40px; border-radius: 50%; background: linear-gradient(135deg, #1e3a5f 0%, #3b82f6 100%); display: flex; align-items: center; justify-content: center; color: white; font-weight: 600;">
                {c["name"][0] if c.get("name") else "?"}
            </div>
            <div style="flex: 1;">
                <p style="font-weight: 600; color: #1e293b; margin: 0;">{c.get("name", "Unknown")}</p>
                <p style="color: #64748b; font-size: 12px; margin: 0;">{c.get("contribution", "Active contributor")}</p>
            </div>
            <span style="background: #dbeafe; color: #1e40af; padding: 4px 12px; border-radius: 16px; font-size: 12px; font-weight: 600;">
                {c.get("score", 0)} pts
            </span>
        </div>'''
        for c in contributors[:5]
    ])
    
    return f'''
    <div style="margin: 24px 0;">
        <h3 style="color: #1e3a5f; margin: 0 0 16px 0; font-size: 18px;">⭐ Top Contributors</h3>
        {items}
    </div>
    '''


def build_decisions_html(decisions: List[Dict]) -> str:
    """Generate HTML for the decisions section"""
    if not decisions:
        return ""
    
    items = "".join([
        f'''<div style="background: #f0fdf4; border-left: 4px solid #22c55e; padding: 12px; margin-bottom: 8px; border-radius: 0 8px 8px 0;">
            <p style="font-weight: 600; color: #166534; margin: 0;">✅ {d.get("title", "")}</p>
            <p style="color: #15803d; font-size: 14px; margin: 4px 0 0 0;">Result: {d.get("result", "Approved")}</p>
        </div>'''
        for d in decisions[:5]
    ])
    
    return f'''
    <div style="margin: 24px 0;">
        <h3 style="color: #1e3a5f; margin: 0 0 16px 0; font-size: 18px;">📋 Decisions Made</h3>
        {items}
    </div>
    '''


def build_next_steps_html(next_steps: List[str]) -> str:
    """Generate HTML for the next steps section"""
    if not next_steps:
        return ""
    
    items = "".join([
        f'<li style="padding: 6px 0; color: #475569;">{step}</li>'
        for step in next_steps[:5]
    ])
    
    return f'''
    <div style="margin: 24px 0;">
        <h3 style="color: #1e3a5f; margin: 0 0 16px 0; font-size: 18px;">🚀 Next Steps</h3>
        <ul style="margin: 0; padding-left: 20px;">{items}</ul>
    </div>
    '''


def build_custom_note_html(custom_note: str) -> str:
    """Generate HTML for the custom note section"""
    if not custom_note:
        return ""
    
    return f'''
    <div style="background: #fef3c7; border-left: 4px solid #f59e0b; padding: 16px; margin: 24px 0; border-radius: 0 8px 8px 0;">
        <p style="color: #92400e; margin: 0; font-style: italic;">💬 {custom_note}</p>
    </div>
    '''


def build_metrics_row_html(metrics: Dict) -> str:
    """Generate HTML for the metrics grid row"""
    return f'''
    <table width="100%" cellpadding="0" cellspacing="0">
        <tr>
            <td width="25%" style="padding: 8px;">
                <div style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border-radius: 12px; padding: 20px; text-align: center;">
                    <p style="color: #1e40af; font-size: 32px; font-weight: bold; margin: 0;">{metrics.get("people_reached", 0)}</p>
                    <p style="color: #3b82f6; font-size: 12px; margin: 4px 0 0 0;">People Reached</p>
                </div>
            </td>
            <td width="25%" style="padding: 8px;">
                <div style="background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%); border-radius: 12px; padding: 20px; text-align: center;">
                    <p style="color: #166534; font-size: 32px; font-weight: bold; margin: 0;">{metrics.get("tasks_completed", 0)}</p>
                    <p style="color: #22c55e; font-size: 12px; margin: 4px 0 0 0;">Tasks Done</p>
                </div>
            </td>
            <td width="25%" style="padding: 8px;">
                <div style="background: linear-gradient(135deg, #faf5ff 0%, #f3e8ff 100%); border-radius: 12px; padding: 20px; text-align: center;">
                    <p style="color: #7e22ce; font-size: 32px; font-weight: bold; margin: 0;">{metrics.get("decisions_made", 0)}</p>
                    <p style="color: #a855f7; font-size: 12px; margin: 4px 0 0 0;">Decisions</p>
                </div>
            </td>
            <td width="25%" style="padding: 8px;">
                <div style="background: linear-gradient(135deg, #fefce8 0%, #fef9c3 100%); border-radius: 12px; padding: 20px; text-align: center;">
                    <p style="color: #a16207; font-size: 32px; font-weight: bold; margin: 0;">${"{:,}".format(metrics.get("funds_mobilized", 0))}</p>
                    <p style="color: #eab308; font-size: 12px; margin: 4px 0 0 0;">Funds Mobilized</p>
                </div>
            </td>
        </tr>
    </table>
    '''


def get_impact_report_email_template(
    room_title: str,
    report_period: str,
    metrics: Dict,
    achievements: List[Dict],
    contributors: List[Dict],
    decisions: List[Dict],
    next_steps: List[str],
    custom_note: str = ""
) -> str:
    """
    Generate the full HTML template for a monthly impact report email.
    This function composes the email from smaller template helpers.
    """
    # Build component sections
    note_html = build_custom_note_html(custom_note)
    achievements_html = build_achievements_html(achievements)
    contributors_html = build_contributors_html(contributors)
    decisions_html = build_decisions_html(decisions)
    next_steps_html = build_next_steps_html(next_steps)
    metrics_html = build_metrics_row_html(metrics)
    
    return f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: 'Manrope', 'Segoe UI', Arial, sans-serif; background-color: #f8fafc;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="650" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 100%); padding: 40px; text-align: center;">
                            <h1 style="color: #d4af37; margin: 0; font-size: 32px; font-weight: bold;">GCN</h1>
                            <p style="color: #94a3b8; margin: 8px 0 0 0; font-size: 14px;">Global Council of Nations</p>
                            <div style="margin-top: 24px;">
                                <span style="display: inline-block; background: linear-gradient(135deg, #d4af37 0%, #f59e0b 100%); color: #1e3a5f; padding: 8px 24px; border-radius: 24px; font-size: 14px; font-weight: 700;">
                                    📊 MONTHLY IMPACT REPORT
                                </span>
                            </div>
                        </td>
                    </tr>
                    
                    <!-- Title -->
                    <tr>
                        <td style="padding: 30px 40px 0 40px;">
                            <h2 style="color: #1e293b; margin: 0; font-size: 24px;">{room_title}</h2>
                            <p style="color: #64748b; margin: 8px 0 0 0;">{report_period}</p>
                        </td>
                    </tr>
                    
                    <!-- Metrics Grid -->
                    <tr>
                        <td style="padding: 30px 40px;">
                            {metrics_html}
                        </td>
                    </tr>
                    
                    <!-- Content Sections -->
                    <tr>
                        <td style="padding: 0 40px 30px 40px;">
                            {note_html}
                            {achievements_html}
                            {contributors_html}
                            {decisions_html}
                            {next_steps_html}
                        </td>
                    </tr>
                    
                    <!-- CTA Button -->
                    <tr>
                        <td style="padding: 0 40px 40px 40px; text-align: center;">
                            <a href="#" style="display: inline-block; background: linear-gradient(135deg, #1e3a5f 0%, #3b82f6 100%); color: white; padding: 16px 40px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 16px;">
                                View Full Report
                            </a>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #f8fafc; padding: 25px 40px; border-top: 1px solid #e2e8f0;">
                            <p style="color: #94a3b8; font-size: 12px; margin: 0; text-align: center;">
                                This is an automated monthly impact report from GCN.<br>
                                <a href="#" style="color: #64748b;">Manage report preferences</a>
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
'''


def get_reminder_email_template(
    room_title: str,
    send_date: str,
    room_id: str,
    snooze_token: str,
    days_until: int = 3
) -> str:
    """Generate HTML for the impact report reminder email"""
    snooze_1_day_url = "#snooze-1-day"
    snooze_2_days_url = "#snooze-2-days"
    
    return f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: 'Manrope', 'Segoe UI', Arial, sans-serif; background-color: #f8fafc;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); padding: 30px; text-align: center;">
                            <h1 style="color: white; margin: 0; font-size: 24px; font-weight: bold;">⏰ Impact Report Reminder</h1>
                        </td>
                    </tr>
                    
                    <!-- Content -->
                    <tr>
                        <td style="padding: 40px;">
                            <p style="color: #1e293b; font-size: 16px; margin: 0 0 20px 0;">
                                Hello Leader,
                            </p>
                            
                            <p style="color: #475569; font-size: 15px; margin: 0 0 20px 0;">
                                Your monthly impact report for <strong style="color: #1e3a5f;">{room_title}</strong> is scheduled to be automatically sent in <strong style="color: #f59e0b;">{days_until} days</strong> ({send_date}).
                            </p>
                            
                            <div style="background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%); border-radius: 12px; padding: 24px; margin: 24px 0;">
                                <h3 style="color: #92400e; margin: 0 0 12px 0; font-size: 16px;">📝 Before the report goes out:</h3>
                                <ul style="color: #78350f; margin: 0; padding-left: 20px; line-height: 1.8;">
                                    <li>Review the impact metrics and achievements</li>
                                    <li>Add a personalized note for your team</li>
                                    <li>Preview the email to ensure accuracy</li>
                                    <li>Make any last-minute updates to the room</li>
                                </ul>
                            </div>
                            
                            <!-- CTA Button -->
                            <div style="text-align: center; margin: 30px 0;">
                                <a href="#" style="display: inline-block; background: linear-gradient(135deg, #1e3a5f 0%, #3b82f6 100%); color: white; padding: 14px 36px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 15px;">
                                    Review Impact Report
                                </a>
                            </div>
                            
                            <!-- Snooze Section -->
                            <div style="background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%); border-radius: 12px; padding: 20px; margin: 24px 0; border: 1px solid #bae6fd;">
                                <h4 style="color: #0369a1; margin: 0 0 12px 0; font-size: 14px; text-align: center;">⏸️ Need more time?</h4>
                                <p style="color: #0c4a6e; font-size: 13px; margin: 0 0 16px 0; text-align: center;">
                                    If you need extra time to review, you can postpone the report:
                                </p>
                                <div style="text-align: center;">
                                    <a href="{snooze_1_day_url}" style="display: inline-block; background: white; color: #0369a1; padding: 10px 20px; border-radius: 6px; text-decoration: none; font-weight: 600; font-size: 13px; border: 1px solid #0369a1; margin: 0 6px;">
                                        Snooze 1 Day
                                    </a>
                                    <a href="{snooze_2_days_url}" style="display: inline-block; background: white; color: #0369a1; padding: 10px 20px; border-radius: 6px; text-decoration: none; font-weight: 600; font-size: 13px; border: 1px solid #0369a1; margin: 0 6px;">
                                        Snooze 2 Days
                                    </a>
                                </div>
                                <p style="color: #64748b; font-size: 11px; margin: 12px 0 0 0; text-align: center;">
                                    You can only snooze once per month
                                </p>
                            </div>
                            
                            <p style="color: #94a3b8; font-size: 13px; margin: 20px 0 0 0; text-align: center;">
                                If you don't want to make changes, no action is needed. The report will be sent automatically.
                            </p>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #f8fafc; padding: 20px 40px; border-top: 1px solid #e2e8f0;">
                            <p style="color: #94a3b8; font-size: 12px; margin: 0; text-align: center;">
                                This is an automated reminder from GCN.<br>
                                <a href="#" style="color: #64748b;">Manage reminder preferences</a>
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
'''

# Import compliance email templates for unified access
from core.compliance_emails import (
    build_compliance_update_email_html,
    build_compliance_reminder_email_html,
    build_mandatory_review_email_html
)
