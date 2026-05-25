# GCN Comprehensive Frontend Translation Audit

## Executive Summary

The comprehensive audit of the GCN frontend UI has identified significant numbers of hardcoded English strings that are not using translation keys. This includes:

- **154+ toast messages** with hardcoded English text
- **11+ hardcoded text strings** in JSX elements
- **Multiple default fallback values** in t() function calls

---

## Category 1: Toast Messages (154 instances)

All toast.success(), toast.error(), and toast.info() calls contain hardcoded English strings that must be translated.

### Critical Toast Messages Requiring Translation Keys:

| Current Hardcoded String | Component |
|------------------------|-----------|
| `'VR room created!'` | VRChambersPage.jsx |
| `'Joined VR room!'` | VRChambersPage.jsx |
| `'Left VR room'` | VRChambersPage.jsx |
| `'Event not found'` | EventDetailPage.jsx |
| `'Added to waitlist! We\'ll notify you if a spot opens up.'` | EventDetailPage.jsx |
| `'Removed from waitlist'` | EventDetailPage.jsx |
| `'Ticket purchased successfully! Check your email for details.'` | EventDetailPage.jsx |
| `'Payment session expired. Please try again.'` | EventDetailPage.jsx |
| `'Ticket tier created!'` | EventDetailPage.jsx |
| `'Event shared to your feed!'` | EventDetailPage.jsx |
| `'Please fill in all required fields'` | EventCreatePage.jsx, SolutionEditPage.jsx |
| `'End time must be after start time'` | EventCreatePage.jsx |
| `'Event created successfully!'` | EventCreatePage.jsx |
| `'Please upload a valid image (JPEG, PNG, WebP, or GIF)'` | SettingsPage.jsx |
| `'Image must be less than 5MB'` | SettingsPage.jsx |
| `'Profile photo updated!'` | SettingsPage.jsx |
| `'Cover photo updated!'` | SettingsPage.jsx |
| `'Profile updated successfully!'` | SettingsPage.jsx |
| `'War room not found or access denied'` | WarRoomDetailPage.jsx |
| `'Failed to send message'` | WarRoomDetailPage.jsx |
| `'Failed to update milestone'` | WarRoomDetailPage.jsx |
| `'Milestone created!'` | WarRoomDetailPage.jsx |
| `'You do not have permission to manage this event'` | EventAttendeesPage.jsx |
| `'Failed to load attendee data'` | EventAttendeesPage.jsx |
| `'Attendee checked in'` | EventAttendeesPage.jsx |
| `'Check-in undone'` | EventAttendeesPage.jsx |
| `'Ticket cancelled'` | EventAttendeesPage.jsx |
| `'Attendee list exported'` | EventAttendeesPage.jsx |
| `'Please enter both title and message'` | EventAttendeesPage.jsx |
| `'Failed to send notification'` | EventAttendeesPage.jsx |
| `'Profile not found'` | ProfilePage.jsx, PublicProfilePage.jsx |
| `'Connection request sent!'` | ProfilePage.jsx, PublicProfilePage.jsx |
| `'Failed to send connection request'` | ProfilePage.jsx, PublicProfilePage.jsx |
| `'Onboarding complete! Welcome to GCN.'` | OnboardingPage.jsx |
| `'Progress saved! +10 points earned'` | OnboardingPage.jsx |
| `'Failed to advance onboarding'` | OnboardingPage.jsx |
| `'Failed to load council room'` | CouncilRoomDetailPage.jsx |
| `'Failed to vote'` | CouncilRoomDetailPage.jsx |
| `'Vote recorded!'` | CouncilRoomDetailPage.jsx |
| `'Failed to update task'` | CouncilRoomDetailPage.jsx |
| `'Referral link copied!'` | ReferralPage.jsx |
| `'Referral code copied!'` | ReferralPage.jsx |
| `'Failed to load referral data'` | ReferralPage.jsx |
| `'War Room created!'` | WarRoomsPage.jsx |
| `'Please enter a title'` | WarRoomsPage.jsx |
| `'Failed to load calendar'` | ImpactCalendarPage.jsx |
| `'Facebook SDK not loaded. Please try again.'` | AuthPages.jsx |
| `'Please select your sector'` | AuthPages.jsx |
| `'Welcome to GCN! Let\'s begin your onboarding.'` | AuthPages.jsx |
| `'Authentication failed. Please try again.'` | AuthPages.jsx |
| `'Profile completed! Welcome to GCN.'` | AuthPages.jsx |
| `'Password reset instructions sent to your email'` | AuthPages.jsx |

### Common Components Toast Messages:

| Current Hardcoded String | Component |
|------------------------|-----------|
| `'Snooze cancelled'` | ImpactReportPanel.jsx |
| `'Failed to cancel snooze'` | ImpactReportPanel.jsx |
| `'Failed to load preview'` | ImpactReportPanel.jsx |
| `'Only leaders can send reports'` | ImpactReportPanel.jsx |
| `'Failed to send report'` | ImpactReportPanel.jsx |
| `'Failed to save configuration'` | ImpactReportPanel.jsx |
| `'Failed to load moderation queue'` | ModerationPanel.jsx |
| `'Failed to load report details'` | ModerationPanel.jsx |
| `'Please select a connection'` | RecommendationsSection.jsx |
| `'Please describe your relationship'` | RecommendationsSection.jsx |
| `'Recommendation must be at least 50 characters'` | RecommendationsSection.jsx |
| `'Recommendation submitted!'` | RecommendationsSection.jsx |
| `'Recommendation deleted'` | RecommendationsSection.jsx |
| `'Request declined'` | RecommendationsSection.jsx |
| `'Failed to decline request'` | RecommendationsSection.jsx |
| `'Failed to update visibility'` | RecommendationsSection.jsx |
| `'Preferences updated'` | DigestPreferences.jsx |
| `'Failed to update preferences'` | DigestPreferences.jsx |
| `'Digest sent to all members!'` | DigestPreferences.jsx |
| `'Failed to send digest'` | DigestPreferences.jsx |
| `'Failed to verify ticket'` | QRScanner.jsx |
| `'Failed to share'` | ShareButton.jsx |
| `'Link copied to clipboard'` | ShareButton.jsx |
| `'Failed to copy link'` | ShareButton.jsx |
| `'Link copied!'` | ShareButton.jsx |
| `'Resource deleted'` | CouncilRoomCollaboration.jsx |
| `'Resource added!'` | CouncilRoomCollaboration.jsx |
| `'Failed to delete resource'` | CouncilRoomCollaboration.jsx |
| `'Failed to add resource'` | CouncilRoomCollaboration.jsx |
| `'Commitment added!'` | CouncilRoomCollaboration.jsx |
| `'Commitment updated!'` | CouncilRoomCollaboration.jsx |
| `'Failed to add commitment'` | CouncilRoomCollaboration.jsx |
| `'Failed to update commitment'` | CouncilRoomCollaboration.jsx |
| `'Please enter a skill name'` | SkillsSection.jsx |
| `'Skill added'` | SkillsSection.jsx |
| `'Skill endorsed!'` | SkillsSection.jsx |
| `'Endorsement removed'` | SkillsSection.jsx |
| `'Failed to remove endorsement'` | SkillsSection.jsx |
| `'Skill deleted'` | SkillsSection.jsx |
| `'Failed to delete skill'` | SkillsSection.jsx |
| `'Skill verified!'` | SkillsSection.jsx |
| `'Failed to load users'` | AdminPanel.jsx |
| `'Admin privileges granted'` | AdminPanel.jsx |
| `'Admin privileges revoked'` | AdminPanel.jsx |
| `'User banned'` | AdminPanel.jsx |
| `'User unbanned'` | AdminPanel.jsx |
| `'Failed to load user details'` | AdminPanel.jsx |
| `'GCN installed successfully!'` | PWAInstallPrompt.jsx |
| `'Installation cancelled'` | PWAInstallPrompt.jsx |
| `'Installation failed'` | PWAInstallPrompt.jsx |
| `'Notifications enabled!'` | PWAInstallPrompt.jsx |
| `'Notifications blocked. Please enable in browser settings.'` | PWAInstallPrompt.jsx |
| `'Failed to load API configurations'` | APISettingsPanel.jsx |
| `'Connection test failed'` | APISettingsPanel.jsx |
| `'Failed to update status'` | APISettingsPanel.jsx |
| `'Failed to delete configuration'` | APISettingsPanel.jsx |
| `'Experience updated'` | ExperienceSection.jsx |
| `'Experience added'` | ExperienceSection.jsx |
| `'Experience deleted'` | ExperienceSection.jsx |
| `'Failed to delete experience'` | ExperienceSection.jsx |
| `'Showing cached ticket (offline mode)'` | TicketQRCode.jsx |
| `'Ticket saved for offline access!'` | TicketQRCode.jsx |
| `'Failed to save ticket offline'` | TicketQRCode.jsx |
| `'Removed from offline storage'` | TicketQRCode.jsx |
| `'Failed to remove from cache'` | TicketQRCode.jsx |
| `'QR code downloaded'` | TicketQRCode.jsx |
| `'Failed to download QR code'` | TicketQRCode.jsx |
| `'Failed to share ticket'` | TicketQRCode.jsx |
| `'Ticket data copied to clipboard'` | TicketQRCode.jsx |
| `'Failed to load email preview'` | RoomDigestConfig.jsx |
| `'Only leaders can update digest settings'` | RoomDigestConfig.jsx |
| `'Digest settings updated'` | RoomDigestConfig.jsx |
| `'Failed to load languages'` | LanguageEditor.jsx |
| `'Language file is valid'` | LanguageEditor.jsx |
| `'Failed to validate language file'` | LanguageEditor.jsx |
| `'Changes reset to original'` | LanguageEditor.jsx |
| `'File downloaded'` | LanguageEditor.jsx |
| `'File loaded successfully'` | LanguageEditor.jsx |
| `'Invalid JSON file'` | LanguageEditor.jsx |
| `'Action items extracted!'` | CouncilRoomAITools.jsx |
| `'Impact analysis complete!'` | CouncilRoomAITools.jsx |
| `'Expert recommendations ready!'` | CouncilRoomAITools.jsx |
| `'Briefing document generated!'` | CouncilRoomAITools.jsx |
| `'Copied to clipboard!'` | CouncilRoomAITools.jsx |
| `'Failed to update RSVP'` | MeetingScheduler.jsx |
| `'Reminder sent to all attendees'` | MeetingScheduler.jsx |
| `'Failed to send reminder'` | MeetingScheduler.jsx |
| `'Meeting cancelled'` | MeetingScheduler.jsx |
| `'Failed to cancel meeting'` | MeetingScheduler.jsx |
| `'Meeting scheduled! Invitations sent.'` | MeetingScheduler.jsx |
| `'Failed to schedule meeting'` | MeetingScheduler.jsx |
| `'Link copied!'` | MeetingScheduler.jsx |
| `'Please fill in required fields'` | EducationSection.jsx |
| `'Education added'` | EducationSection.jsx |
| `'Education deleted'` | EducationSection.jsx |
| `'Failed to delete education'` | EducationSection.jsx |
| `'Failed to load languages'` | PageOrganizedTranslationEditor.jsx |
| `'Failed to load translation data'` | PageOrganizedTranslationEditor.jsx |
| `'Copied to clipboard'` | PageOrganizedTranslationEditor.jsx |
| `'Failed to copy'` | PageOrganizedTranslationEditor.jsx |
| `'Translation updated'` | PageOrganizedTranslationEditor.jsx |
| `'Back online! Syncing pending actions...'` | OfflineSyncIndicator.jsx |
| `'Cannot sync while offline'` | OfflineSyncIndicator.jsx |
| `'Action queued. Will sync when online.'` | OfflineSyncIndicator.jsx |
| `'Failed to queue action'` | OfflineSyncIndicator.jsx |

---

## Category 2: Hardcoded Text in JSX Elements

| Location | Hardcoded String | Should Use Key |
|----------|----------------|---------------|
| AdminDashboardPage.jsx:681 | `'New connection'` | t('admin.newConnection') |
| EventCreatePage.jsx:138 | `'Urgent response'` | t('events.urgentResponse') |
| EventCreatePage.jsx:139 | `'Cross-sector'` | t('events.crossSector') |
| EventAttendeesPage.jsx:517 | `'No email'` | t('events.noEmail') |
| SolutionsPage.jsx:102 | `'Solutions'` | t('solutions.count') |
| SolutionsPage.jsx:103 | `'Filtered'` | t('solutions.filtered') |
| SolutionsPage.jsx:103 | `'Showing all'` | t('solutions.showingAll') |
| ImpactCalendarPage.jsx:263 | `'Reminder day'` | t('impact.reminderDay') |

---

## Category 3: Default Fallback Values in t() Function

Many components pass default fallback values directly in the t() function. These should be removed and proper translation keys used:

| Component | Current Usage | Issue |
|----------|-------------|------|
| EventDetailPage.jsx:366 | `t('events.images', 'Event Images')` | Has English fallback |
| EventDetailPage.jsx:387 | `t('events.setCover', 'Set Cover')` | Has English fallback |
| EventDetailPage.jsx:410 | `t('common.uploading', 'Uploading...')` | Has English fallback |
| EventDetailPage.jsx:415 | `t('events.addToGallery', 'Add to Gallery')` | Has English fallback |
| EventDetailPage.jsx:441 | `t('events.cover', 'Cover')` | Has English fallback |
| EventDetailPage.jsx:453 | `t('events.noImages', 'No images yet...')` | Has English fallback |
| EventCreatePage.jsx:220 | `t('events.leaveEmptyForAll', 'Leave empty for all sectors')` | Has English fallback |
| SolutionDetailPage.jsx:278 | `t('solutions.images', 'Images')` | Has English fallback |
| SolutionDetailPage.jsx:300 | `t('common.uploading', 'Uploading...')` | Has English fallback |
| SolutionDetailPage.jsx:305 | `t('solutions.addImage', 'Add Image')` | Has English fallback |
| SolutionDetailPage.jsx:337 | `t('solutions.noImages', 'No images yet...')` | Has English fallback |
| SolutionsPage.jsx:109 | `t('solutions.newSolution', 'New Solution')` | Has English fallback |
| SolutionsPage.jsx:174-176 | `t('solutions.mostRecent', 'Most Recent')` etc. | Has English fallbacks |
| SolutionsPage.jsx:494-495 | `t('solutions.clickToAdd', 'Click to add:')` | Has English fallback |
| SolutionsPage.jsx:515 | `t('solutions.selectedTags', 'Selected tags:')` | Has English fallback |
| CouncilRoomsPage.jsx:217 | `t('councilRooms.searchPlaceholder') \|\| 'Search council rooms...'` | Has English fallback |
| CouncilRoomsPage.jsx:226 | `t('councilRooms.filterPlaceholder') \|\| 'Filter by status'` | Has English fallback |
| CouncilRoomsPage.jsx:229-232 | Various `\|\| 'Default'` fallbacks | Has English fallbacks |
| ReferralPage.jsx:160 | `t('referral.yourReferralLink', 'Your Referral Link')` | Has English fallback |
| ImpactStoryPage.jsx:207 | `t('impactStory.title').toUpperCase()` | Should use key |

---

## Category 4: Placeholder Mismatch Issues

### Current Placeholder Issue Found:

| Language | Key | English Value | Issue |
|----------|-----|-------------|-------|
| ha (Hausa) | events.spotsLeft | "Only {{count}} spots left!" → "Wuri ya rage" - Missing {{count}} |

---

## Recommendations

### Priority 1 - Critical (Toast Messages)
All 154+ toast messages must be converted to use translation keys. Create a new `toast` section in en.json with all success, error, and info messages.

### Priority 2 - High (Hardcoded JSX Text)
Fix all hardcoded strings in Category 2 by adding proper translation keys.

### Priority 3 - Medium (Default Fallbacks)
Remove all default fallback values in t() function calls and ensure proper keys exist in translation files.

### Priority 4 - Low (Placeholder Issues)
Fix the remaining placeholder mismatch in Hausa language.

---

## Files Affected

### Pages Requiring Updates:
- frontend/src/components/pages/VRChambersPage.jsx
- frontend/src/components/pages/EventDetailPage.jsx
- frontend/src/components/pages/EventCreatePage.jsx
- frontend/src/components/pages/SettingsPage.jsx
- frontend/src/components/pages/WarRoomDetailPage.jsx
- frontend/src/components/pages/EventAttendeesPage.jsx
- frontend/src/components/pages/ProfilePage.jsx
- frontend/src/components/pages/PublicProfilePage.jsx
- frontend/src/components/pages/OnboardingPage.jsx
- frontend/src/components/pages/CouncilRoomDetailPage.jsx
- frontend/src/components/pages/ReferralPage.jsx
- frontend/src/components/pages/WarRoomsPage.jsx
- frontend/src/components/pages/ImpactCalendarPage.jsx
- frontend/src/components/pages/AuthPages.jsx

### Common Components Requiring Updates:
- frontend/src/components/common/ImpactReportPanel.jsx
- frontend/src/components/common/ModerationPanel.jsx
- frontend/src/components/common/RecommendationsSection.jsx
- frontend/src/components/common/DigestPreferences.jsx
- frontend/src/components/common/QRScanner.jsx
- frontend/src/components/common/ShareButton.jsx
- frontend/src/components/common/CouncilRoomCollaboration.jsx
- frontend/src/components/common/SkillsSection.jsx
- frontend/src/components/common/AdminPanel.jsx
- frontend/src/components/common/PWAInstallPrompt.jsx
- frontend/src/components/common/APISettingsPanel.jsx
- frontend/src/components/common/ExperienceSection.jsx
- frontend/src/components/common/TicketQRCode.jsx
- frontend/src/components/common/RoomDigestConfig.jsx
- frontend/src/components/common/LanguageEditor.jsx
- frontend/src/components/common/CouncilRoomAITools.jsx
- frontend/src/components/common/MeetingScheduler.jsx
- frontend/src/components/common/EducationSection.jsx
- frontend/src/components/common/PageOrganizedTranslationEditor.jsx
- frontend/src/components/common/OfflineSyncIndicator.jsx

---

## Next Steps

1. **Create toast translation keys** - Add a new `toast` section in en.json containing all success, error, and info messages
2. **Update all toast calls** - Replace hardcoded strings with t('toast.messageKey') 
3. **Fix JSX hardcoded strings** - Replace all Category 2 strings with translation keys
4. **Remove default fallbacks** - Ensure all translation keys exist and remove fallback parameters
5. **Fix placeholder issues** - Update Hausa translation for events.spotsLeft

---

*Report generated: 2026-04-12*
*Source: Comprehensive audit of frontend/src/components/*