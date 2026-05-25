"""
Automated Compliance Checking System for GCN
Monitors GDPR, CCPA, and other compliance requirements
"""
import logging
import asyncio
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from core.database import db
from core.email_service import send_email

logger = logging.getLogger(__name__)

@dataclass
class ComplianceRule:
    """Compliance rule definition"""
    rule_id: str
    name: str
    description: str
    category: str  # gdpr, ccpa, security, etc.
    severity: str  # critical, high, medium, low
    check_function: callable
    remediation_steps: List[str]
    check_interval_hours: int = 24

@dataclass
class ComplianceCheck:
    """Result of a compliance check"""
    rule_id: str
    timestamp: str
    status: str  # pass, fail, error
    details: Dict[str, Any]
    remediation_required: bool

class ComplianceMonitor:
    """
    Automated compliance monitoring system.
    Runs periodic checks and alerts on compliance violations.
    """

    def __init__(self):
        self.rules: Dict[str, ComplianceRule] = {}
        self.check_results: List[ComplianceCheck] = []
        self.alert_thresholds = {
            "critical": 0,  # Alert immediately
            "high": 3,      # Alert after 3 failures
            "medium": 7,    # Alert after 7 failures
            "low": 30       # Alert after 30 failures
        }

    def register_rule(self, rule: ComplianceRule):
        """Register a compliance rule"""
        self.rules[rule.rule_id] = rule
        logger.info(f"Registered compliance rule: {rule.name}")

    async def run_compliance_check(self, rule_id: str) -> ComplianceCheck:
        """
        Run a specific compliance check

        Args:
            rule_id: Rule ID to check

        Returns:
            Compliance check result
        """
        if rule_id not in self.rules:
            raise ValueError(f"Unknown compliance rule: {rule_id}")

        rule = self.rules[rule_id]

        try:
            logger.info(f"Running compliance check: {rule.name}")

            # Execute check function
            check_result = await rule.check_function()

            # Determine status
            status = "pass" if check_result.get("compliant", False) else "fail"
            remediation_required = status == "fail"

            check = ComplianceCheck(
                rule_id=rule_id,
                timestamp=datetime.now(timezone.utc).isoformat(),
                status=status,
                details=check_result,
                remediation_required=remediation_required
            )

            # Store result
            self.check_results.append(check)

            # Check if alert is needed
            await self._check_alert_threshold(rule, check)

            logger.info(f"Compliance check completed: {rule.name} - {status}")
            return check

        except Exception as e:
            logger.error(f"Compliance check failed: {rule.name} - {e}")

            check = ComplianceCheck(
                rule_id=rule_id,
                timestamp=datetime.now(timezone.utc).isoformat(),
                status="error",
                details={"error": str(e)},
                remediation_required=True
            )

            self.check_results.append(check)
            return check

    async def run_all_checks(self) -> Dict[str, ComplianceCheck]:
        """
        Run all registered compliance checks

        Returns:
            Dictionary of rule_id -> check result
        """
        results = {}

        for rule_id in self.rules:
            try:
                result = await self.run_compliance_check(rule_id)
                results[rule_id] = result
            except Exception as e:
                logger.error(f"Failed to run compliance check {rule_id}: {e}")

        return results

    async def _check_alert_threshold(self, rule: ComplianceRule, check: ComplianceCheck):
        """Check if alert threshold is exceeded"""
        if check.status != "fail":
            return

        # Count recent failures for this rule
        recent_failures = 0
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=rule.check_interval_hours)

        for past_check in reversed(self.check_results[-100:]):  # Check last 100 results
            if (past_check.rule_id == rule.rule_id and
                past_check.status == "fail" and
                datetime.fromisoformat(past_check.timestamp) > cutoff_time):
                recent_failures += 1
            elif past_check.rule_id == rule.rule_id:
                break  # Stop when we hit a passing check

        threshold = self.alert_thresholds.get(rule.severity, 1)

        if recent_failures >= threshold:
            await self._send_compliance_alert(rule, check, recent_failures)

    async def _send_compliance_alert(
        self,
        rule: ComplianceRule,
        check: ComplianceCheck,
        failure_count: int
    ):
        """Send compliance alert to administrators"""
        try:
            # Get admin emails
            admins = await db.users.find(
                {"is_admin": True},
                {"_id": 0, "email": 1, "full_name": 1}
            ).to_list(None)

            if not admins:
                logger.warning("No admin users found for compliance alerts")
                return

            # Prepare alert email
            subject = f"🚨 COMPLIANCE ALERT: {rule.name}"

            alert_details = {
                "rule": rule.name,
                "severity": rule.severity.upper(),
                "category": rule.category.upper(),
                "failure_count": failure_count,
                "last_check": check.timestamp,
                "details": check.details,
                "remediation_steps": rule.remediation_steps
            }

            html_content = f"""
<!DOCTYPE html>
<html>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); padding: 24px; border-radius: 12px; text-align: center; color: white; margin-bottom: 24px;">
        <h1 style="margin: 0; font-size: 24px;">🚨 Compliance Alert</h1>
        <p style="margin: 8px 0 0 0; opacity: 0.9;">Immediate attention required</p>
    </div>

    <div style="background: #fef2f2; border: 1px solid #fecaca; border-radius: 8px; padding: 20px; margin-bottom: 20px;">
        <h2 style="color: #dc2626; margin-top: 0;">{rule.name}</h2>
        <p style="color: #7f1d1d; margin-bottom: 16px;">{rule.description}</p>

        <div style="background: white; padding: 16px; border-radius: 6px; border: 1px solid #e5e7eb;">
            <strong>Status:</strong> FAILED<br>
            <strong>Severity:</strong> {rule.severity.upper()}<br>
            <strong>Category:</strong> {rule.category.upper()}<br>
            <strong>Consecutive Failures:</strong> {failure_count}<br>
            <strong>Last Check:</strong> {check.timestamp}
        </div>
    </div>

    <div style="background: #f8fafc; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
        <h3 style="margin-top: 0; color: #1e293b;">Issue Details</h3>
        <pre style="background: white; padding: 12px; border-radius: 4px; border: 1px solid #e2e8f0; font-size: 12px; overflow-x: auto;">{json.dumps(check.details, indent=2)}</pre>
    </div>

    <div style="background: #fef3c7; border: 1px solid #fbbf24; border-radius: 8px; padding: 20px;">
        <h3 style="margin-top: 0; color: #92400e;">Required Actions</h3>
        <ol style="color: #78350f;">
            {"".join(f"<li>{step}</li>" for step in rule.remediation_steps)}
        </ol>
    </div>

    <p style="color: #6b7280; font-size: 12px; text-align: center; margin-top: 24px;">
        This alert was generated by the GCN Compliance Monitoring System.<br>
        Please address this issue immediately to maintain regulatory compliance.
    </p>
</body>
</html>"""

            # Send to all admins
            for admin in admins:
                if admin.get("email"):
                    await send_email(
                        to_email=admin["email"],
                        subject=subject,
                        html_content=html_content
                    )

            logger.warning(f"Compliance alert sent to {len(admins)} administrators: {rule.name}")

        except Exception as e:
            logger.error(f"Failed to send compliance alert: {e}")

    async def run_all_checks(self) -> List[ComplianceCheck]:
        """Run all registered compliance checks"""
        results = []
        for rule_id in self.rules.keys():
            try:
                check = await self.run_compliance_check(rule_id)
                results.append(check)
            except Exception as e:
                logger.error(f"Failed to run compliance check {rule_id}: {e}")
                # Create error result
                error_check = ComplianceCheck(
                    rule_id=rule_id,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    status="error",
                    details={"error": str(e)},
                    remediation_required=True
                )
                results.append(error_check)

        return results

    def get_compliance_status(self) -> Dict[str, Any]:
        """Get overall compliance status"""
        total_checks = len(self.check_results)
        if total_checks == 0:
            return {"status": "unknown", "checks": 0, "compliant": 0, "non_compliant": 0}

        recent_checks = [
            check for check in self.check_results[-100:]  # Last 100 checks
            if (datetime.now(timezone.utc) - datetime.fromisoformat(check.timestamp)).days <= 7
        ]

        compliant = sum(1 for check in recent_checks if check.status == "pass")
        non_compliant = sum(1 for check in recent_checks if check.status == "fail")
        errors = sum(1 for check in recent_checks if check.status == "error")

        if non_compliant == 0 and errors == 0:
            overall_status = "compliant"
        elif non_compliant > 0:
            overall_status = "non_compliant"
        else:
            overall_status = "degraded"

        return {
            "status": overall_status,
            "total_checks": len(recent_checks),
            "compliant": compliant,
            "non_compliant": non_compliant,
            "errors": errors,
            "compliance_rate": compliant / len(recent_checks) if recent_checks else 0
        }

    def get_compliance_report(self) -> Dict[str, Any]:
        """Generate detailed compliance report"""
        status = self.get_compliance_status()

        # Group checks by category and severity
        category_stats = {}
        severity_stats = {}

        for check in self.check_results[-200:]:  # Last 200 checks
            rule = self.rules.get(check.rule_id)
            if not rule:
                continue

            category = rule.category
            severity = rule.severity

            if category not in category_stats:
                category_stats[category] = {"total": 0, "pass": 0, "fail": 0, "error": 0}
            if severity not in severity_stats:
                severity_stats[severity] = {"total": 0, "pass": 0, "fail": 0, "error": 0}

            category_stats[category]["total"] += 1
            severity_stats[severity]["total"] += 1

            category_stats[category][check.status] += 1
            severity_stats[severity][check.status] += 1

        # Get recent failures
        recent_failures = [
            {
                "rule_id": check.rule_id,
                "rule_name": self.rules[check.rule_id].name,
                "severity": self.rules[check.rule_id].severity,
                "timestamp": check.timestamp,
                "details": check.details
            }
            for check in self.check_results[-50:]
            if check.status == "fail"
        ]

        return {
            **status,
            "categories": category_stats,
            "severities": severity_stats,
            "recent_failures": recent_failures,
            "rules_count": len(self.rules),
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

# Predefined compliance rules
def create_gdpr_rules() -> List[ComplianceRule]:
    """Create GDPR compliance rules"""

    async def check_data_retention():
        """Check that data is deleted after retention periods"""
        try:
            # Check for old user data that should be deleted
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=2555)  # 7 years
            old_users = await db.users.count_documents({
                "created_at": {"$lt": cutoff_date.isoformat()},
                "data_retention_period": {"$ne": "indefinite"}
            })

            return {
                "compliant": old_users == 0,
                "old_user_count": old_users,
                "message": f"Found {old_users} users with data older than retention period"
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    async def check_consent_records():
        """Check that all users have consent records"""
        try:
            total_users = await db.users.count_documents({})
            users_with_consent = await db.user_consents.distinct("user_id")

            missing_consent = total_users - len(users_with_consent)

            return {
                "compliant": missing_consent == 0,
                "total_users": total_users,
                "users_with_consent": len(users_with_consent),
                "missing_consent": missing_consent
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    async def check_data_export_deadlines():
        """Check GDPR Article 15 data export deadlines"""
        try:
            overdue_requests = await db.data_export_requests.count_documents({
                "status": "pending",
                "created_at": {
                    "$lt": (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
                }
            })

            return {
                "compliant": overdue_requests == 0,
                "overdue_requests": overdue_requests,
                "message": f"{overdue_requests} data export requests are overdue (30+ days)"
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    return [
        ComplianceRule(
            rule_id="gdpr_data_retention",
            name="Data Retention Compliance",
            description="Ensure user data is deleted after retention periods",
            category="gdpr",
            severity="high",
            check_function=check_data_retention,
            remediation_steps=[
                "Review user data retention settings",
                "Implement automated data deletion jobs",
                "Update privacy policies to reflect retention periods"
            ]
        ),
        ComplianceRule(
            rule_id="gdpr_consent_records",
            name="Consent Record Completeness",
            description="Ensure all users have valid consent records",
            category="gdpr",
            severity="critical",
            check_function=check_consent_records,
            remediation_steps=[
                "Audit users without consent records",
                "Implement consent collection during registration",
                "Send consent update notifications to existing users"
            ]
        ),
        ComplianceRule(
            rule_id="gdpr_data_export_deadlines",
            name="Data Export Deadlines",
            description="Ensure data export requests are fulfilled within 30 days",
            category="gdpr",
            severity="critical",
            check_function=check_data_export_deadlines,
            remediation_steps=[
                "Implement automated data export processing",
                "Monitor export request queue",
                "Send deadline warning notifications"
            ]
        )
    ]

def create_ccpa_rules() -> List[ComplianceRule]:
    """Create CCPA compliance rules"""

    async def check_data_sales_opt_out():
        """Check CCPA data sales opt-out compliance"""
        try:
            # Users who have opted out of data sales in California
            opted_out_users = await db.users.count_documents({
                "ccpa_data_sales_opt_out": True,
                "region": "california"  # Simplified - in reality check IP/geolocation
            })

            # Check if any data was sold to opted-out users in last 12 months
            sold_data_count = await db.data_sales_logs.count_documents({
                "user_region": "california",
                "user_opted_out": True,
                "sale_date": {
                    "$gte": (datetime.now(timezone.utc) - timedelta(days=365)).isoformat()
                }
            })

            return {
                "compliant": sold_data_count == 0,
                "opted_out_users": opted_out_users,
                "data_sales_violations": sold_data_count,
                "message": f"{sold_data_count} data sales to opted-out California users in past year"
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    async def check_data_deletion_requests():
        """Check CCPA data deletion request processing (45 days)"""
        try:
            overdue_deletions = await db.data_deletion_requests.count_documents({
                "status": {"$in": ["pending", "processing"]},
                "created_at": {
                    "$lt": (datetime.now(timezone.utc) - timedelta(days=45)).isoformat()
                }
            })

            return {
                "compliant": overdue_deletions == 0,
                "overdue_deletions": overdue_deletions,
                "message": f"{overdue_deletions} data deletion requests overdue (45+ days)"
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    return [
        ComplianceRule(
            rule_id="ccpa_data_sales_opt_out",
            name="Data Sales Opt-Out Compliance",
            description="Ensure California users who opted out are not sold data",
            category="ccpa",
            severity="critical",
            check_function=check_data_sales_opt_out,
            remediation_steps=[
                "Implement data sales opt-out tracking",
                "Audit data sales logs for violations",
                "Update data sales processes to check opt-out status"
            ]
        ),
        ComplianceRule(
            rule_id="ccpa_data_deletion_deadlines",
            name="Data Deletion Deadlines",
            description="Ensure data deletion requests are processed within 45 days",
            category="ccpa",
            severity="high",
            check_function=check_data_deletion_requests,
            remediation_steps=[
                "Implement automated data deletion workflows",
                "Monitor deletion request queue",
                "Send deadline reminder notifications"
            ]
        )
    ]

def create_security_rules() -> List[ComplianceRule]:
    """Create security compliance rules"""

    async def check_password_complexity():
        """Check that all users have sufficiently complex passwords"""
        try:
            # Check for users with weak password indicators
            weak_password_users = await db.users.count_documents({
                "password_updated_at": {
                    "$lt": (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()
                },
                "password_strength": {"$in": ["weak", "medium"]}
            })

            users_without_2fa = await db.users.count_documents({
                "two_factor_enabled": {"$ne": True},
                "is_admin": {"$ne": True}  # Exempt admins for now
            })

            return {
                "compliant": weak_password_users == 0 and users_without_2fa == 0,
                "weak_password_users": weak_password_users,
                "users_without_2fa": users_without_2fa,
                "message": f"{weak_password_users} users with weak passwords, {users_without_2fa} without 2FA"
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    async def check_account_lockouts():
        """Check for suspicious login patterns"""
        try:
            recent_lockouts = await db.security_events.count_documents({
                "event_type": "account_lockout",
                "created_at": {
                    "$gte": (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
                }
            })

            # Check for brute force patterns
            failed_login_attempts = await db.security_events.count_documents({
                "event_type": "failed_login",
                "created_at": {
                    "$gte": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
                }
            })

            return {
                "compliant": recent_lockouts < 10 and failed_login_attempts < 100,
                "recent_lockouts": recent_lockouts,
                "failed_login_attempts": failed_login_attempts,
                "thresholds": {"lockouts": 10, "failed_logins": 100}
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    async def check_audit_logging():
        """Check that audit logging is working properly"""
        try:
            recent_audit_entries = await db.audit_logs.count_documents({
                "timestamp": {
                    "$gte": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
                }
            })

            # Should have at least some audit entries in an hour
            audit_active = recent_audit_entries > 0

            # Check for sensitive operations being logged
            sensitive_ops_logged = await db.audit_logs.count_documents({
                "operation": {"$in": ["user_delete", "admin_login", "data_export"]},
                "timestamp": {
                    "$gte": (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
                }
            })

            return {
                "compliant": audit_active and sensitive_ops_logged > 0,
                "recent_audit_entries": recent_audit_entries,
                "sensitive_ops_logged": sensitive_ops_logged,
                "message": f"Audit logging {'active' if audit_active else 'inactive'}"
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    return [
        ComplianceRule(
            rule_id="security_password_complexity",
            name="Password & 2FA Security",
            description="Ensure all user accounts have secure passwords and 2FA enabled",
            category="security",
            severity="high",
            check_function=check_password_complexity,
            remediation_steps=[
                "Implement password complexity validation",
                "Force password resets for weak passwords",
                "Enable mandatory 2FA for all users",
                "Implement password breach checking"
            ]
        ),
        ComplianceRule(
            rule_id="security_account_lockouts",
            name="Account Security Monitoring",
            description="Monitor for excessive account lockouts and failed login attempts",
            category="security",
            severity="medium",
            check_function=check_account_lockouts,
            remediation_steps=[
                "Review authentication logs for attack patterns",
                "Implement progressive delays and CAPTCHAs",
                "Enable multi-factor authentication",
                "Monitor for IP-based attacks"
            ]
        ),
        ComplianceRule(
            rule_id="security_audit_logging",
            name="Audit Logging Completeness",
            description="Ensure audit logging captures all sensitive operations",
            category="security",
            severity="high",
            check_function=check_audit_logging,
            remediation_steps=[
                "Verify audit logging is active and comprehensive",
                "Implement logging for all sensitive operations",
                "Regular audit log reviews",
                "Implement log retention policies"
            ]
        )
    ]

def create_data_protection_rules() -> List[ComplianceRule]:
    """Create general data protection rules"""

    async def check_data_minimization():
        """Check data minimization - ensure we only collect necessary data"""
        try:
            # Check for users with excessive unused data fields
            users_with_excess_data = await db.users.count_documents({
                "unused_data_fields": {"$exists": True, "$ne": []},
                "last_activity": {
                    "$lt": (datetime.now(timezone.utc) - timedelta(days=365)).isoformat()
                }
            })

            return {
                "compliant": users_with_excess_data < 100,  # Allow some edge cases
                "users_with_excess_data": users_with_excess_data,
                "message": f"{users_with_excess_data} users have excessive unused data fields"
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    async def check_data_encryption():
        """Check that sensitive data is properly encrypted"""
        try:
            # Check for unencrypted sensitive fields (simplified check)
            unencrypted_pii = await db.users.count_documents({
                "email": {"$exists": True},
                "encrypted_fields": {"$exists": False}  # Simplified - should check actual encryption
            })

            return {
                "compliant": unencrypted_pii == 0,
                "unencrypted_pii_records": unencrypted_pii,
                "message": f"{unencrypted_pii} records with potentially unencrypted PII"
            }
        except Exception as e:
            return {"compliant": False, "error": str(e)}

    return [
        ComplianceRule(
            rule_id="data_minimization",
            name="Data Minimization",
            description="Ensure only necessary user data is collected and retained",
            category="data_protection",
            severity="medium",
            check_function=check_data_minimization,
            remediation_steps=[
                "Audit data collection practices",
                "Implement data minimization policies",
                "Remove unnecessary data fields",
                "Regular data cleanup processes"
            ]
        ),
        ComplianceRule(
            rule_id="data_encryption",
            name="Data Encryption Compliance",
            description="Ensure sensitive data is properly encrypted at rest and in transit",
            category="data_protection",
            severity="critical",
            check_function=check_data_encryption,
            remediation_steps=[
                "Implement field-level encryption for PII",
                "Use TLS 1.3 for all data in transit",
                "Regular encryption key rotation",
                "Security audit of encryption implementation"
            ]
        )
    ]

# Global compliance monitor
compliance_monitor = ComplianceMonitor()

# Setup default rules
def setup_compliance_monitoring():
    """Setup default compliance monitoring rules"""
    # GDPR rules
    for rule in create_gdpr_rules():
        compliance_monitor.register_rule(rule)

    # CCPA rules
    for rule in create_ccpa_rules():
        compliance_monitor.register_rule(rule)

    # Security rules
    for rule in create_security_rules():
        compliance_monitor.register_rule(rule)

    # Data protection rules
    for rule in create_data_protection_rules():
        compliance_monitor.register_rule(rule)

    logger.info("Enhanced compliance monitoring system initialized")

# Background compliance checker
async def compliance_check_loop():
    """Background loop for periodic compliance checks"""
    logger.info("Compliance check loop started")

    while True:
        try:
            # Run all checks
            results = await compliance_monitor.run_all_checks()

            # Log summary
            status = compliance_monitor.get_compliance_status()
            logger.info(f"Compliance check completed: {status}")

            # Wait for next check (daily)
            await asyncio.sleep(24 * 60 * 60)

        except Exception as e:
            logger.error(f"Compliance check loop error: {e}")
            await asyncio.sleep(60)  # Retry after 1 minute

def start_compliance_monitoring():
    """Start the compliance monitoring background task"""
    asyncio.create_task(compliance_check_loop())
    logger.info("Compliance monitoring background task started")