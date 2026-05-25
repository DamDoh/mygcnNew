"""
Seed professional compliance documents for GCN
LinkedIn-standard Terms of Service, Privacy Policy, Cookie Policy, Acceptable Use Policy
"""
import asyncio
import uuid
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv('/app/backend/.env')

MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ.get('DB_NAME', 'gcn_db')

def gid():
    return str(uuid.uuid4())

NOW = datetime.now(timezone.utc).isoformat()

TERMS_OF_SERVICE = """
<h2>1. Agreement to Terms</h2>
<p>By accessing or using the Global Council of Nations ("GCN") platform, you agree to be bound by these Terms of Service ("Terms"). If you do not agree, you may not access or use our services. These Terms constitute a legally binding agreement between you and GCN.</p>
<p>GCN reserves the right to modify these Terms at any time. We will notify you of material changes via email or in-platform notification at least 30 days before the changes take effect. Your continued use of GCN after such modifications constitutes acceptance of the updated Terms.</p>

<h2>2. Eligibility and Account Registration</h2>
<p>GCN is an invite-only professional network. To create an account, you must:</p>
<ul>
<li>Be at least 18 years of age or the age of majority in your jurisdiction</li>
<li>Have received an invitation or referral from an existing GCN member or authorized channel</li>
<li>Provide accurate, current, and complete registration information</li>
<li>Maintain the security of your password and account credentials</li>
<li>Accept all terms, policies, and community guidelines</li>
</ul>
<p>You are responsible for all activity that occurs under your account. You must immediately notify GCN of any unauthorized use of your account or any other breach of security. GCN cannot and will not be liable for any loss or damage arising from your failure to maintain account security.</p>

<h2>3. User Obligations and Conduct</h2>
<p>As a member of GCN, you agree to:</p>
<ul>
<li>Use the platform only for lawful purposes consistent with GCN's mission</li>
<li>Provide truthful and accurate information about yourself and your professional background</li>
<li>Respect the intellectual property rights of other members and third parties</li>
<li>Maintain the confidentiality of discussions within Council Rooms and War Rooms</li>
<li>Refrain from harassment, discrimination, hate speech, or any form of abusive behavior</li>
<li>Not use automated systems, bots, or scripts to access GCN without prior written consent</li>
<li>Not attempt to reverse engineer, decompile, or disassemble any part of the platform</li>
<li>Not upload malicious code, viruses, or any destructive content</li>
<li>Not use GCN to solicit or promote commercial products or services without authorization</li>
<li>Not create or share synthetic media, deepfakes, or AI-generated content that could deceive members</li>
</ul>

<h2>4. Content and Intellectual Property</h2>
<p><strong>Your Content:</strong> You retain ownership of content you create, post, or share on GCN ("User Content"). By posting User Content, you grant GCN a non-exclusive, worldwide, royalty-free license to use, reproduce, modify, distribute, and display such content in connection with operating and improving GCN's services.</p>
<p><strong>GCN's Intellectual Property:</strong> The GCN platform, including its software, design, logos, trademarks, and all original content, is the exclusive property of GCN. Nothing in these Terms grants you any right, title, or interest in GCN's intellectual property except as expressly stated herein.</p>
<p><strong>Solutions and Impact Certificates:</strong> Solutions submitted through GCN's Living Solutions system remain the intellectual property of their creators. Blockchain Impact Certificates are non-transferable digital credentials that verify participation and contributions on the platform.</p>

<h2>5. Council Rooms and Collaborative Spaces</h2>
<p>Council Rooms, War Rooms, and other collaborative spaces on GCN are governed by specific rules:</p>
<ul>
<li>Information shared within these spaces is considered confidential unless explicitly designated otherwise</li>
<li>Decisions reached through the Consensus Engine are advisory in nature and do not create legally binding obligations</li>
<li>GCN moderators may review and moderate content to ensure compliance with these Terms</li>
<li>Sector-specific rooms may have additional guidelines established by room administrators</li>
</ul>

<h2>6. Pulse AI and Automated Features</h2>
<p>GCN uses artificial intelligence (Pulse AI) to provide recommendations, analysis, and insights. You acknowledge that:</p>
<ul>
<li>AI-generated content is for informational purposes only and should not be considered professional advice</li>
<li>GCN does not guarantee the accuracy, completeness, or reliability of AI-generated outputs</li>
<li>AI usage is subject to daily limits and fair-use policies</li>
<li>GCN may use anonymized and aggregated data to improve AI models</li>
<li>Pulse AI is subject to the EU AI Act requirements - we maintain transparency about AI usage</li>
<li>Users have the right to know when they are interacting with AI-generated content</li>
<li>AI-generated recommendations are flagged as such in the platform</li>
<li>Users may opt out of certain AI personalization features through Privacy Settings</li>
</ul>

<h2>7. Trust Score and Reputation System</h2>
<p>GCN maintains a Trust Score system that reflects member engagement and reliability. Trust Scores are calculated based on platform activity, peer endorsements, and community contributions. GCN reserves the right to adjust, reset, or remove Trust Scores at its discretion to maintain system integrity.</p>

<h2>8. Fees and Payments</h2>
<p>Certain GCN features may require payment. If you purchase premium services:</p>
<ul>
<li>All fees are quoted in USD unless otherwise stated and are non-refundable except as required by applicable law</li>
<li>You authorize GCN to charge your designated payment method for recurring subscriptions</li>
<li>GCN reserves the right to change pricing with 30 days' notice</li>
<li>Failure to pay may result in suspension or termination of premium features</li>
</ul>

<h2>9. Digital Services Compliance (DSA)</h2>
<p>GCN complies with the EU Digital Services Act (DSA) requirements:</p>
<ul>
<li><strong>Transparency:</strong> We provide clear information about our content moderation, recommendation systems, and advertising practices</li>
<li><strong>Content Moderation:</strong> Our moderation system is non-discriminatory and based on clear, transparent criteria</li>
<li><strong>Recommender System Transparency:</strong> Users can adjust recommendation preferences via Settings &gt; Content &gt; Recommendations</li>
<li><strong>Notice and Action:</strong> Users can report illegal content via trust@gcn-council.org or in-platform reporting tools</li>
<li><strong>Complaints:</strong> Users can file complaints about moderation decisions via appeals@gcn-council.org</li>
<li><strong>Trusted Flaggers:</strong> We work with designated trusted flaggers for rapid content review</li>
<li><strong>Online Disputes:</strong> Out-of-court dispute settlement available via certified bodies</li>
<li><strong>Annual Transparency Reports:</strong> Published annually detailing content moderation statistics</li>
</ul>

<h2>10. Termination</h2>
<p>You may terminate your account at any time through your account settings. GCN may suspend or terminate your account if you violate these Terms, engage in fraudulent activity, or for any other reason at GCN's sole discretion. Upon termination:</p>
<ul>
<li>Your right to access GCN services ceases immediately</li>
<li>GCN may retain certain data as required by law or for legitimate business purposes</li>
<li>Provisions that by their nature should survive termination will continue to apply</li>
</ul>

<h2>11. Disclaimers and Limitation of Liability</h2>
<p>GCN IS PROVIDED "AS IS" AND "AS AVAILABLE" WITHOUT WARRANTIES OF ANY KIND, EITHER EXPRESS OR IMPLIED. GCN DOES NOT WARRANT THAT THE SERVICE WILL BE UNINTERRUPTED, SECURE, OR ERROR-FREE.</p>
<p>TO THE MAXIMUM EXTENT PERMITTED BY APPLICABLE LAW, GCN AND ITS AFFILIATES SHALL NOT BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL, CONSEQUENTIAL, OR PUNITIVE DAMAGES, OR ANY LOSS OF PROFITS OR REVENUES, WHETHER INCURRED DIRECTLY OR INDIRECTLY.</p>

<h2>12. Dispute Resolution</h2>
<p>Any disputes arising from or related to these Terms shall be resolved through binding arbitration administered by a mutually agreed-upon arbitration body. You agree to waive any right to a jury trial or to participate in a class action lawsuit. The arbitration shall be conducted in English and the arbitral award shall be final and binding.</p>
<p>For EU consumers, you may also use the European Online Dispute Resolution platform at <a href="https://ec.europa.eu/consumers/odr" target="_blank" rel="noopener">ec.europa.eu/consumers/odr</a>.</p>

<h2>13. Governing Law</h2>
<p>These Terms shall be governed by and construed in accordance with the laws of the jurisdiction in which GCN operates, without regard to conflict of law provisions. For EU users, mandatory consumer protection laws of your member state apply.</p>

<h2>14. Contact Information</h2>
<p>For questions about these Terms, please contact us at <strong>legal@gcn-council.org</strong> or through the platform's support channels. For DSA matters, contact <strong>dsa@gcn-council.org</strong>.</p>
"""

PRIVACY_POLICY = """
<h2>1. Introduction</h2>
<p>The Global Council of Nations ("GCN", "we", "us", "our") is committed to protecting the privacy and security of your personal information. This Privacy Policy explains how we collect, use, disclose, and safeguard your information when you use our platform and services.</p>
<p>This policy applies to all users of GCN, including members, visitors, and anyone who interacts with our services. By using GCN, you consent to the data practices described in this policy.</p>

<h2>2. Information We Collect</h2>
<h3>2.1 Information You Provide</h3>
<ul>
<li><strong>Account Information:</strong> Full name, email address, phone number, sector affiliation, job title, organization, country, and city</li>
<li><strong>Profile Information:</strong> Professional biography, skills, experience, education, profile photo, and social media links</li>
<li><strong>Content:</strong> Posts, comments, solutions, proposals, messages, documents uploaded to Council Rooms, and other content you create</li>
<li><strong>Communications:</strong> Messages sent through the platform, including direct messages and group communications</li>
<li><strong>Payment Information:</strong> Billing details and payment method information (processed through secure third-party payment processors)</li>
</ul>

<h3>2.2 Information Collected Automatically</h3>
<ul>
<li><strong>Usage Data:</strong> Pages visited, features used, time spent on the platform, click patterns, and search queries</li>
<li><strong>Device Information:</strong> Browser type, operating system, device identifiers, screen resolution, and language preferences</li>
<li><strong>Network Information:</strong> IP address, connection type, and ISP information</li>
<li><strong>Cookies and Tracking:</strong> Data collected through cookies, web beacons, and similar technologies (see our Cookie Policy)</li>
</ul>

<h3>2.3 Information from Third Parties</h3>
<ul>
<li>Authentication data from social login providers (Google, Facebook) if you choose to sign in via third-party services</li>
<li>Referral information from members who invited you to GCN</li>
<li>Publicly available professional information to verify your identity and sector affiliation</li>
</ul>

<h2>3. How We Use Your Information</h2>
<p>We use collected information for the following purposes:</p>
<ul>
<li><strong>Service Provision:</strong> To create and manage your account, provide platform features, and facilitate your participation in Council Rooms, Solutions, and Events</li>
<li><strong>Personalization:</strong> To customize your experience, provide relevant recommendations through Pulse AI, and match you with relevant peers and opportunities</li>
<li><strong>Communication:</strong> To send service-related notifications, security alerts, policy updates, and optional marketing communications</li>
<li><strong>Security:</strong> To detect and prevent fraud, abuse, and security threats; to enforce our Terms of Service; and to maintain platform integrity</li>
<li><strong>Analytics:</strong> To understand usage patterns, improve our services, and develop new features</li>
<li><strong>Legal Compliance:</strong> To comply with applicable laws, regulations, and legal processes</li>
</ul>

<h2>4. How We Share Your Information</h2>
<p>We do not sell your personal information. We may share your information in the following circumstances:</p>
<ul>
<li><strong>With Other Members:</strong> Your profile information, posts, and contributions are visible to other GCN members as appropriate to the privacy settings you choose</li>
<li><strong>Service Providers:</strong> We share data with trusted third-party service providers who assist us in operating our platform (e.g., cloud hosting, email delivery, payment processing, analytics)</li>
<li><strong>Legal Requirements:</strong> We may disclose information if required by law, regulation, legal process, or governmental request</li>
<li><strong>Business Transfers:</strong> In connection with a merger, acquisition, or sale of assets, your information may be transferred as part of the transaction</li>
<li><strong>With Your Consent:</strong> We may share information for other purposes with your explicit consent</li>
</ul>

<h2>5. Data Retention</h2>
<p>We retain your personal information for as long as your account is active or as needed to provide services. We may retain certain information after account deletion for:</p>
<ul>
<li>Compliance with legal obligations (typically up to 7 years for financial records)</li>
<li>Resolution of disputes and enforcement of agreements</li>
<li>Prevention of fraud and abuse</li>
<li>Anonymized analytics and research purposes</li>
</ul>

<h2>6. Your Rights and Choices</h2>
<h3>6.1 GDPR Rights (EEA/UK Users)</h3>
<p>Under the General Data Protection Regulation (GDPR), you have the following rights:</p>
<ul>
<li><strong>Access:</strong> Request a copy of the personal data we hold about you</li>
<li><strong>Correction:</strong> Request correction of inaccurate or incomplete data</li>
<li><strong>Deletion:</strong> Request deletion of your personal data (subject to legal retention requirements)</li>
<li><strong>Portability:</strong> Request your data in a structured, machine-readable format</li>
<li><strong>Objection:</strong> Object to processing of your data for certain purposes</li>
<li><strong>Restriction:</strong> Request restriction of processing in certain circumstances</li>
<li><strong>Withdraw Consent:</strong> Withdraw consent for processing based on consent at any time</li>
<li><strong>Data Protection Officer Contact:</strong> dpo@gcn-council.org</li>
</ul>

<h3>6.2 CCPA/CPRA Rights (California Residents)</h3>
<p>Under the California Consumer Privacy Act (CCPA) and California Privacy Rights Act (CPRA), California residents have the following rights:</p>
<ul>
<li><strong>Right to Know:</strong> Request disclosure of the categories and specific pieces of personal information collected</li>
<li><strong>Right to Delete:</strong> Request deletion of personal information, subject to certain exceptions</li>
<li><strong>Right to Opt-Out:</strong> Opt-out of the sale of personal information (GCN does not sell your data)</li>
<li><strong>Right to Correct:</strong> Request correction of inaccurate personal information</li>
<li><strong>Right to Limit Use:</strong> Limit the use of "sensitive personal information" as defined under CPRA</li>
<li><strong>Right to Non-Discrimination:</strong> Not be discriminated against for exercising these rights</li>
<li><strong>Right to Know Third-Party Sharing:</strong> Request information about third-party direct marketing</li>
<li><strong>Shine the Light:</strong> Request information about disclosure of personal information to third parties for marketing purposes</li>
</ul>
<p>To exercise California privacy rights, contact <strong>privacy@gcn-council.org</strong> with "California Privacy Request" in the subject line or call our toll-free line.</p>

<h3>6.3 State-Specific Rights (US)</h3>
<p>Residents of other US states with privacy laws (Virginia, Colorado, Connecticut, Utah, and others) may have similar rights. Contact us to exercise your state-specific rights.</p>

<h2>7. International Data Transfers</h2>
<p>GCN operates globally and may transfer your data to countries outside your jurisdiction. We ensure appropriate safeguards are in place for international transfers:</p>
<ul>
<li><strong>Standard Contractual Clauses (SCCs):</strong> EU-approved contractual terms for data transfers</li>
<li><strong> adequacy decisions:</strong> Transfers to countries with adequate data protection as determined by the EU Commission</li>
<li><strong>Binding Corporate Rules:</strong> Internal policies approved by data protection authorities</li>
<li><strong>UK International Data Transfer Agreement (IDTA):</strong> For UK data transfers post-Brexit</li>
<li><strong>Cross-Border Privacy Rules (CBPR):</strong> APEC-certified for Pacific Rim transfers</li>
</ul>
<p>For EU/UK users, your data is primarily processed in the United States. GCN complies with the EU-US Data Privacy Framework and UK Extension to the EU-US Data Privacy Framework.</p>

<h2>8. Data Security</h2>
<p>We implement industry-standard security measures to protect your information, including:</p>
<ul>
<li>Encryption of data in transit (TLS/SSL) and at rest (AES-256)</li>
<li>Regular security assessments and penetration testing</li>
<li>Access controls and authentication requirements</li>
<li>Security event monitoring and incident response procedures</li>
<li>Employee security training and confidentiality agreements</li>
<li>Annual SOC 2 Type II audits</li>
<li>Incident notification procedures complying with GDPR Article 33</li>
</ul>
<p>While we strive to protect your information, no method of electronic transmission or storage is 100% secure.</p>

<h2>9. Children's Privacy</h2>
<p>GCN is not intended for individuals under 18 years of age. We do not knowingly collect personal information from children. If we become aware that we have collected data from a child under 18, we will take steps to delete such information promptly. For EEA users, the minimum age is 16 (or 13 with parental consent in some member states per GDPR Article 8).</p>

<h2>10. Automated Decision-Making and Profiling</h2>
<p>GCN uses automated systems for:</p>
<ul>
<li><strong>Recommendations:</strong> Pulse AI provides content and connection recommendations</li>
<li><strong>Trust Score:</strong> Automated calculation of member reputation scores</li>
<li><strong>Content Moderation:</strong> Automated detection of policy violations</li>
<li><strong>Fraud Prevention:</strong> Automated detection of suspicious activity</li>
</ul>
<p>You have the right to request human review of automated decisions and to object to profiling where it produces legal effects or significantly affects you. Contact <strong>privacy@gcn-council.org</strong> to exercise this right.</p>

<h2>11. Changes to This Policy</h2>
<p>We may update this Privacy Policy periodically. We will notify you of material changes via email and/or in-platform notification at least 30 days before the changes take effect. The "Last Updated" date at the top of this policy indicates when it was last revised.</p>

<h2>12. Contact Us</h2>
<p>If you have questions, concerns, or requests regarding this Privacy Policy, please contact our Data Protection Officer at:</p>
<ul>
<li>Email: <strong>privacy@gcn-council.org</strong></li>
<li>Data Protection Officer: <strong>dpo@gcn-council.org</strong></li>
<li>In-Platform: Settings &gt; Support &gt; Privacy Inquiry</li>
<li>California Residents: Toll-free +1 (888) GCN-PRIV</li>
</ul>
"""

COOKIE_POLICY = """
<h2>1. What Are Cookies?</h2>
<p>Cookies are small text files placed on your device when you visit a website. They are widely used to make websites work more efficiently, provide a better user experience, and supply information to site owners. GCN uses cookies and similar technologies (web beacons, pixels, local storage, fingerprints) to operate and improve our platform.</p>
<p>This Cookie Policy explains what cookies are, how we use them, your choices regarding cookies, and your rights under applicable data protection laws including GDPR, ePrivacy Directive, CCPA, and CPRA.</p>

<h2>2. How GCN Uses Cookies</h2>
<p>We use the following categories of cookies:</p>

<h3>2.1 Strictly Necessary Cookies (Always Active)</h3>
<p>These cookies are essential for GCN to function and cannot be switched off. They are required for:</p>
<ul>
<li><strong>Authentication tokens:</strong> To keep you signed in and verify your identity</li>
<li><strong>Security cookies:</strong> To prevent cross-site request forgery (CSRF) and other attacks</li>
<li><strong>Session management:</strong> To maintain your session state across pages</li>
<li><strong>Cookie consent preferences:</strong> To remember your cookie choices</li>
<li><strong>Load balancing:</strong> To distribute traffic across servers</li>
<li><strong>Security monitoring:</strong> To detect and prevent malicious activity</li>
</ul>
<p><strong>Legal Basis:</strong> Legitimate interest (GDPR Art. 6(1)(f)) or contractual necessity</p>

<h3>2.2 Performance and Analytics Cookies</h3>
<p>These cookies help us understand how visitors interact with GCN by collecting anonymous usage data:</p>
<ul>
<li>Pages visited and navigation paths</li>
<li>Time spent on pages and features used</li>
<li>Error tracking and performance metrics</li>
<li>Device and browser information</li>
<li>Referrer URLs</li>
</ul>
<p>We use these cookies to improve our platform. Data is anonymized and aggregated where possible.</p>
<p><strong>Legal Basis:</strong> Consent (GDPR Art. 6(1)(a)) - We require your explicit consent before setting these cookies.</p>

<h3>2.3 Functional Cookies</h3>
<p>These cookies enable enhanced functionality and personalization:</p>
<ul>
<li><strong>Language preferences:</strong> To remember your chosen language</li>
<li><strong>Theme settings:</strong> To remember your display preferences</li>
<li><strong>Notification preferences:</strong> To manage your notification settings</li>
<li><strong>Recently viewed content:</strong> To enhance your browsing experience</li>
<li><strong>Customization:</strong> To remember your layout preferences</li>
</ul>
<p><strong>Legal Basis:</strong> Consent (GDPR Art. 6(1)(a)) - We require your explicit consent before setting these cookies.</p>

<h3>2.4 Targeting/Advertising Cookies</h3>
<p>GCN does not currently use advertising cookies. If this changes in the future:</p>
<ul>
<li>We will update this policy and request your consent before enabling such cookies</li>
<li>We will provide clear information about the purpose of these cookies</li>
<li>We will never use third-party advertising cookies without explicit consent</li>
</ul>
<p><strong>Legal Basis:</strong> Consent (GDPR Art. 6(1)(a)) - These require explicit opt-in consent.</p>

<h2>3. Third-Party Cookies</h2>
<p>Some cookies are placed by third-party services that appear on our pages:</p>
<ul>
<li><strong>Google (Authentication):</strong> When using Google Sign-In - <em>Privacy Policy: google.com/policies/privacy</em></li>
<li><strong>Facebook (Authentication):</strong> When using Facebook Login - <em>Privacy Policy: facebook.com/policy</em></li>
<li><strong>Stripe (Payments):</strong> For secure payment processing - <em>Privacy Policy: stripe.com/privacy</em></li>
<li><strong>Analytics:</strong> Any analytics tools we use comply with GDPR and do not track individuals without consent</li>
</ul>
<p>These third parties have their own privacy and cookie policies. We encourage you to review them. We act as a data controller for cookies we place and a data processor for third-party cookies placed on our behalf.</p>

<h2>4. Managing Your Cookie Preferences</h2>
<h3>4.1 Your Choices Under GDPR/ePrivacy</h3>
<p>Under the General Data Protection Regulation (GDPR) and ePrivacy Directive, you have the right to:</p>
<ul>
<li><strong>Opt-in:</strong> Give explicit consent before non-essential cookies are set</li>
<li><strong>Withdraw consent:</strong> Change your preferences at any time via the Cookie Settings</li>
<li><strong>Reject all optional cookies:</strong> Choose only strictly necessary cookies</li>
<li><strong>Be informed:</strong> Receive clear, comprehensive information about each cookie category</li>
</ul>

<h3>4.2 Your Choices Under CCPA/CPRA</h3>
<p>California residents have additional rights:</p>
<ul>
<li><strong>Right to Opt-Out:</strong> Opt-out of the sale or sharing of personal information (we do not sell data)</li>
<li><strong>Right to Limit Use:</strong> Limit use of sensitive personal information</li>
<li><strong>Non-Discrimination:</strong> Not be discriminated against for exercising cookie preferences</li>
</ul>

<h3>4.3 How to Manage Cookies</h3>
<ul>
<li><strong>GCN Cookie Settings:</strong> Use the cookie preference center accessible from the footer of any page or Settings &gt; Privacy &gt; Cookie Preferences</li>
<li><strong>Browser Settings:</strong> Most browsers allow you to refuse or delete cookies. Note that disabling cookies may affect GCN's functionality</li>
<li><strong>Do Not Track:</strong> GCN respects "Do Not Track" browser signals where technically feasible</li>
<li><strong>Industry Opt-Outs:</strong> Visit <a href="https://optout.aboutads.info" target="_blank" rel="noopener">aboutads.info</a> or <a href="https://optout.networkadvertising.org" target="_blank" rel="noopener">networkadvertising.org</a> for third-party advertising opt-outs</li>
</ul>

<h2>5. Data Collected Through Cookies</h2>
<p>Information collected through cookies may include:</p>
<ul>
<li>IP address and approximate location (city/region level)</li>
<li>Browser type and version</li>
<li>Operating system</li>
<li>Referring URL</li>
<li>Pages visited and interactions performed</li>
<li>Date and time of visits</li>
<li>Device identifiers (for security purposes)</li>
<li>Screen resolution and viewport size</li>
</ul>
<p>This data is processed in accordance with our <a href="/privacy">Privacy Policy</a>. Analytics data is anonymized where possible.</p>

<h2>6. Cookie Retention Periods</h2>
<ul>
<li><strong>Session cookies:</strong> Deleted when you close your browser</li>
<li><strong>Authentication cookies:</strong> Up to 30 days (or until you log out)</li>
<li><strong>Preference cookies:</strong> Up to 12 months</li>
<li><strong>Analytics cookies:</strong> Up to 24 months (renewed on each visit)</li>
<li><strong>Security cookies:</strong> Up to 12 months</li>
</ul>
<p>Cookie retention periods comply with GDPR requirements - we do not retain personal data longer than necessary.</p>

<h2>7. Consent Management</h2>
<p>GCN uses a consent management platform (CMP) that:</p>
<ul>
<li>Records consent with timestamp, version, and cookie categories</li>
<li>Allows granular control over each cookie category</li>
<li>Provides a mechanism to withdraw consent easily</li>
<li>Automatically blocks non-essential cookies until consent is obtained</li>
<li>Re-requests consent at least once every 13 months (per GDPR requirement)</li>
<li>Maintains audit logs of consent changes for compliance purposes</li>
</ul>

<h2>8. Updates to This Policy</h2>
<p>We may update this Cookie Policy from time to time. Changes will be posted on this page with an updated "Last Updated" date. Material changes will be notified through the platform. We will always maintain compliance with current legal requirements.</p>

<h2>9. Contact Us</h2>
<p>For questions about our use of cookies, please contact us at <strong>privacy@gcn-council.org</strong> or visit Settings &gt; Privacy &gt; Cookie Preferences.</p>
"""

ACCEPTABLE_USE = """
<h2>1. Purpose</h2>
<p>This Acceptable Use Policy ("AUP") sets forth the rules and guidelines for using the Global Council of Nations ("GCN") platform. All members must comply with this policy in addition to GCN's Terms of Service. This policy is designed to ensure a safe, professional, and compliant environment for all users in accordance with EU, US, and international regulations.</p>

<h2>2. Prohibited Activities</h2>
<p>You may not use GCN for any of the following:</p>

<h3>2.1 Illegal Activities</h3>
<ul>
<li>Violating any applicable local, national, or international law or regulation</li>
<li>Money laundering, terrorist financing, or any financial crime</li>
<li>Trading in sanctioned goods, services, or regions</li>
<li>Any activity that would create liability for GCN</li>
<li>Child sexual abuse material (CSAM) or any exploitation of minors</li>
<li>Human trafficking or forced labor promotion</li>
</ul>

<h3>2.2 Harmful Content</h3>
<ul>
<li>Content that promotes violence, terrorism, or self-harm</li>
<li>Hate speech, discrimination, or content targeting individuals or groups based on protected characteristics (race, religion, gender, sexual orientation, disability, nationality)</li>
<li>Sexually explicit, obscene, or pornographic material</li>
<li>Content that infringes intellectual property rights of others</li>
<li>Deliberately false or misleading information that could cause harm</li>
<li>Disinformation, fake news, or manipulated media</li>
<li>Deepfakes, synthetic media, or AI-generated content designed to deceive</li>
</ul>

<h3>2.3 Platform Abuse</h3>
<ul>
<li>Creating fake accounts or impersonating other individuals or organizations</li>
<li>Using automated tools, bots, or scripts without prior authorization</li>
<li>Attempting to access accounts, systems, or data belonging to other users</li>
<li>Interfering with or disrupting GCN's services, servers, or networks</li>
<li>Circumventing security measures, rate limits, or access controls</li>
<li>Scraping, data mining, or bulk downloading content without authorization</li>
<li>Manipulating platform algorithms or artificially inflating engagement</li>
</ul>

<h3>2.4 Spam and Solicitation</h3>
<ul>
<li>Sending unsolicited commercial messages or spam</li>
<li>Promoting pyramid schemes, multi-level marketing, or fraudulent offers</li>
<li>Using GCN primarily as a channel for advertising or sales without authorization</li>
<li>Manipulating the Trust Score or reputation system through artificial means</li>
</ul>

<h2>3. Council Room and War Room Conduct</h2>
<p>When participating in Council Rooms and War Rooms:</p>
<ul>
<li>Respect the confidentiality of discussions and shared materials</li>
<li>Engage constructively and in good faith</li>
<li>Follow room-specific guidelines set by moderators and administrators</li>
<li>Do not record, screenshot, or redistribute confidential meeting content without consent</li>
<li>Acknowledge and respect diverse perspectives from different sectors and regions</li>
<li>Do not share classified or sensitive government information</li>
<li>Comply with export controls and sanctions regulations when sharing international content</li>
</ul>

<h2>4. Intellectual Property</h2>
<ul>
<li>Only share content you have the right to distribute</li>
<li>Properly attribute sources and give credit to original creators</li>
<li>Respect copyright, trademark, patent, and trade secret rights</li>
<li>Do not use GCN to distribute pirated software, media, or other copyrighted material</li>
<li>Do not upload or share software that may be subject to export restrictions</li>
</ul>

<h2>5. Security Responsibilities</h2>
<ul>
<li>Use a strong, unique password for your GCN account</li>
<li>Enable multi-factor authentication when available</li>
<li>Do not share your account credentials with others</li>
<li>Report security vulnerabilities through GCN's responsible disclosure program</li>
<li>Do not attempt to exploit vulnerabilities or conduct unauthorized security testing</li>
<li>Comply with data protection requirements when handling personal data</li>
</ul>

<h2>6. Illegal Content Reporting (DSA Compliance)</h2>
<p>GCN complies with the EU Digital Services Act requirements for reporting illegal content:</p>
<ul>
<li>Any content you believe may be illegal under EU or member state law should be reported immediately</li>
<li>Reports can be submitted via <strong>trust@gcn-council.org</strong> or in-platform reporting tools</li>
<li>Include detailed information about the alleged illegal content and your reasons for the report</li>
<li>We will acknowledge receipt of reports and provide a response within the legally required timeframe</li>
<li>Users who repeatedly post illegal content may be banned and reported to authorities</li>
<li>For紧急情况 (emergency), contact law enforcement directly</li>
</ul>

<h2>7. Reporting Violations</h2>
<p>If you observe behavior that violates this policy, please report it through:</p>
<ul>
<li>The "Report" button available on content and profiles</li>
<li>Email: <strong>trust@gcn-council.org</strong></li>
<li>Settings &gt; Support &gt; Report Violation</li>
</ul>
<p>All reports are investigated confidentially. GCN prohibits retaliation against members who report violations in good faith.</p>

<h2>8. Enforcement</h2>
<p>GCN may take the following actions for violations of this policy:</p>
<ul>
<li><strong>Warning:</strong> A written notice for minor or first-time violations</li>
<li><strong>Content Removal:</strong> Removal of violating content</li>
<li><strong>Temporary Suspension:</strong> Temporary restriction of account access (typically 7-30 days)</li>
<li><strong>Permanent Ban:</strong> Permanent removal from the platform for severe or repeated violations</li>
<li><strong>Legal Action:</strong> Referral to law enforcement or initiation of legal proceedings for criminal activity</li>
</ul>
<p>The severity of enforcement depends on the nature of the violation, its impact, and the member's history. All enforcement actions comply with DSA requirements for transparency and consistency.</p>

<h2>9. Appeals</h2>
<p>If you believe enforcement action was taken in error, you may appeal by contacting <strong>appeals@gcn-council.org</strong> within 30 days of the action. Appeals are reviewed by an independent team. For DSA-related content moderation decisions, you may also use out-of-court dispute settlement via certified bodies.</p>

<h2>10. Updates</h2>
<p>This policy may be updated from time to time to reflect changes in applicable laws including the EU Digital Services Act, AI Act, and US state regulations. Material changes will be communicated through the platform. Continued use of GCN after changes take effect constitutes acceptance of the updated policy.</p>
"""

async def seed():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    docs = [
        ("terms_of_service", "Terms of Service", TERMS_OF_SERVICE),
        ("privacy_policy", "Privacy Policy", PRIVACY_POLICY),
        ("cookie_policy", "Cookie Policy", COOKIE_POLICY),
        ("acceptable_use", "Acceptable Use Policy", ACCEPTABLE_USE),
    ]
    
    for doc_type, title, content in docs:
        existing = await db.compliance_documents.find_one({
            "document_type": doc_type, "region": None, "is_active": True
        })
        if existing:
            # Update existing with professional content
            await db.compliance_documents.update_one(
                {"_id": existing["_id"]},
                {"$set": {
                    "content": content.strip(),
                    "title": title,
                    "version": "3.0.0",
                    "updated_at": NOW,
                    "changelog": "Updated to v3.0.0 - Compliant with GDPR, CCPA/CPRA, EU AI Act, DSA, and current US state privacy laws. Added enhanced user rights, AI transparency, content moderation reporting, and international data transfer safeguards.",
                }}
            )
            print(f"Updated: {title}")
        else:
            await db.compliance_documents.insert_one({
                "id": gid(),
                "title": title,
                "document_type": doc_type,
                "content": content.strip(),
                "version": "3.0.0",
                "region": None,
                "effective_date": NOW,
                "is_active": True,
                "requires_acceptance": True,
                "notify_users": False,
                "notification_channels": ["email", "in_app"],
                "advance_notice_days": 30,
                "changelog": "Professional-grade legal document v3.0.0 - GDPR, CCPA/CPRA, EU AI Act, DSA compliant",
                "created_at": NOW,
                "updated_at": NOW,
                "created_by": "system",
            })
            print(f"Created: {title}")
    
    client.close()
    print("Done seeding compliance documents")

if __name__ == "__main__":
    asyncio.run(seed())
