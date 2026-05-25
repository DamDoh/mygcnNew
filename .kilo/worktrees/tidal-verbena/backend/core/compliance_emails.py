"""
Compliance Email Templates
Generated HTML templates for compliance notifications
"""
from typing import Optional, List


def build_compliance_update_email_html(
    user_name,
    document_title,
    document_version,
    changelog,
    effective_date=None,
    accept_url=None
):
    """Generate HTML for policy update notification email"""
    effective_date_display = f"effective from {effective_date}" if effective_date else ""
    
    changelog_section = ""
    if changelog:
        changelog_section = f"""
                <div style="background: #fef3c7; border-left: 4px solid #f59e0b; padding: 16px; margin: 16px 0; border-radius: 0 8px 8px 0;">
                    <h4 style="color: #92400e; margin: 0 0 8px 0; font-size: 14px;">What Changed</h4>
                    <p style="color: #78350f; font-size: 14px; margin: 0;">{changelog}</p>
                </div>
        """
    
    accept_button = ""
    if accept_url:
        accept_button = f"""
                <div style="text-align: center; margin: 24px 0;">
                    <a href="{accept_url}" style="display: inline-block; background: #f59e0b; color: #ffffff; padding: 14px 28px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 14px;">
                        Accept Policy
                    </a>
                </div>
        """
    
    return f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{document_title} Updated</title>
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background-color: #f8fafc;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; overflow: hidden;">
        <tr>
            <td style="padding: 24px; background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);">
                <h1 style="color: #ffffff; margin: 0; font-size: 24px; font-weight: 700;">
                    Policy Update
                </h1>
            </td>
        </tr>
        <tr>
            <td style="padding: 24px;">
                <p style="color: #1e293b; font-size: 16px; margin: 0 0 16px 0;">
                    Hello <strong>{user_name}</strong>,
                </p>
                <p style="color: #475569; font-size: 14px; margin: 0 0 16px 0;">
                    We have updated our <strong>{document_title}</strong> to version <strong>{document_version}</strong>. {effective_date_display}.
                </p>
                {changelog_section}
                <p style="color: #475569; font-size: 14px; margin: 16px 0;">
                    Please review and accept the updated policy to continue using our platform.
                </p>
                {accept_button}
                <p style="color: #94a3b8; font-size: 12px; margin: 24px 0 0 0;">
                    If you have any questions about these changes, please contact our support team.
                </p>
            </td>
        </tr>
        <tr>
            <td style="background-color: #f8fafc; padding: 16px 24px; border-top: 1px solid #e2e8f0;">
                <p style="color: #94a3b8; font-size: 11px; margin: 0; text-align: center;">
                    Global Council of Nations<br>
                    <a href="#" style="color: #64748b;">Terms of Service</a> | 
                    <a href="#" style="color: #64748b;">Privacy Policy</a>
                </p>
            </td>
        </tr>
    </table>
</body>
</html>'''


def build_compliance_reminder_email_html(user_name, policies):
    """Generate HTML for compliance reminder email"""
    policies_list = "".join([f'<li style="margin-bottom: 8px;">{p}</li>' for p in policies])
    
    return f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Policy Acceptance Reminder</title>
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background-color: #f8fafc;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; overflow: hidden;">
        <tr>
            <td style="padding: 24px; background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);">
                <h1 style="color: #ffffff; margin: 0; font-size: 24px; font-weight: 700;">
                    Reminder: Policy Acceptance
                </h1>
            </td>
        </tr>
        <tr>
            <td style="padding: 24px;">
                <p style="color: #1e293b; font-size: 16px; margin: 0 0 16px 0;">
                    Hello <strong>{user_name}</strong>,
                </p>
                <p style="color: #475569; font-size: 14px; margin: 0 0 16px 0;">
                    This is a reminder that you still need to accept the following policies:
                </p>
                <div style="background: #f1f5f9; border-radius: 8px; padding: 16px; margin: 16px 0;">
                    <ul style="color: #475569; font-size: 14px; margin: 0; padding-left: 20px;">
                        {policies_list}
                    </ul>
                </div>
                <p style="color: #475569; font-size: 14px; margin: 16px 0;">
                    Please take a moment to review and accept these policies.
                </p>
                <div style="text-align: center; margin: 24px 0;">
                    <a href="#" style="display: inline-block; background: #3b82f6; color: #ffffff; padding: 14px 28px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 14px;">
                        Review Policies
                    </a>
                </div>
            </td>
        </tr>
        <tr>
            <td style="background-color: #f8fafc; padding: 16px 24px; border-top: 1px solid #e2e8f0;">
                <p style="color: #94a3b8; font-size: 11px; margin: 0; text-align: center;">
                    Global Council of Nations
                </p>
            </td>
        </tr>
    </table>
</body>
</html>'''


def build_mandatory_review_email_html(user_name, document_title, version, accept_url=None):
    """Generate HTML for mandatory policy review email"""
    accept_button = ""
    if accept_url:
        accept_button = f"""
                <div style="text-align: center; margin: 24px 0;">
                    <a href="{accept_url}" style="display: inline-block; background: #ef4444; color: #ffffff; padding: 14px 28px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 14px;">
                        Review and Accept Now
                    </a>
                </div>
        """
    
    return f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mandatory Policy Review</title>
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background-color: #f8fafc;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; overflow: hidden;">
        <tr>
            <td style="padding: 24px; background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);">
                <h1 style="color: #ffffff; margin: 0; font-size: 24px; font-weight: 700;">
                    Mandatory Policy Review
                </h1>
            </td>
        </tr>
        <tr>
            <td style="padding: 24px;">
                <p style="color: #1e293b; font-size: 16px; margin: 0 0 16px 0;">
                    Hello <strong>{user_name}</strong>,
                </p>
                <div style="background: #fef2f2; border-left: 4px solid #ef4444; padding: 16px; margin: 16px 0; border-radius: 0 8px 8px 0;">
                    <p style="color: #991b1b; font-size: 14px; margin: 0;">
                        <strong>Required Action:</strong> Please review and re-accept <strong>{document_title}</strong> (version {version}) to maintain your platform access.
                    </p>
                </div>
                <p style="color: #475569; font-size: 14px; margin: 16px 0;">
                    As part of our commitment to transparency and regulatory compliance, we require periodic review of our policies.
                </p>
                {accept_button}
            </td>
        </tr>
        <tr>
            <td style="background-color: #f8fafc; padding: 16px 24px; border-top: 1px solid #e2e8f0;">
                <p style="color: #94a3b8; font-size: 11px; margin: 0; text-align: center;">
                    Global Council of Nations | Support: support@gcn.org
                </p>
            </td>
        </tr>
    </table>
</body>
</html>'''