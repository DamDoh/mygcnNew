#!/usr/bin/env python3
import json
from pathlib import Path

script_dir = Path(__file__).parent
en_path = script_dir / 'en.json'

with open(en_path, encoding='utf-8') as f:
    en = json.load(f)

if 'toast' not in en:
    en['toast'] = {}

# Define dynamic toast keys with placeholders
dynamic_entries = [
    # key, value (with placeholders)
    ('serviceEnabled', '{{service}} enabled'),
    ('serviceDisabled', '{{service}} disabled'),
    ('configurationUpdated', '{{service}} configuration updated'),
    ('configurationRemoved', '{{service}} configuration removed'),
    ('failedToGenerateSummary', 'Failed to generate summary'),
    ('failedToExtractActions', 'Failed to extract actions'),
    ('failedToAnalyzeImpact', 'Failed to analyze impact'),
    ('failedToGetRecommendations', 'Failed to get recommendations'),
    ('failedToGenerateBriefing', 'Failed to generate briefing'),
    ('failedToSaveEducation', 'Failed to save education'),
    ('failedToSaveExperience', 'Failed to save experience'),
    ('reportSnoozedByDays', 'Report snoozed by {{days}} day(s)'),
    ('failedToSnoozeReport', 'Failed to snooze report'),
    ('failedToLoadLanguageFile', 'Failed to load language file'),
    ('languageFileSavedSuccessfully', "Language file '{{language}}' saved successfully"),
    ('invalidJsonFormat', 'Invalid JSON format'),
    ('failedToSaveLanguageFile', 'Failed to save language file'),
    ('missingKeysFound', 'Found {{count}} missing keys'),
    ('ticketCheckedIn', '{{name}} checked in!'),
    ('ticketAlreadyCheckedIn', '{{name}} was already checked in'),
    ('invalidTicket', 'Invalid ticket'),
    ('recommendationRequestedFrom', 'Recommendation requested from {{name}}'),
    ('failedToSendRequest', 'Failed to send request'),
    ('reportDismissed', 'Report dismissed'),
    ('reportContentDeleted', 'Report content deleted'),
    ('reportActionTaken', 'Report action taken'),
    ('addedToCouncilRoom', '{{name}} added to the council room'),
    ('inviteCode', 'Invite code: {{code}}'),
    ('failedToCreateTeam', 'Failed to create team'),
    ('failedToAddMember', 'Failed to add member'),
    ('failedToRemoveMember', 'Failed to remove member'),
    ('failedToSendResetEmail', 'Failed to send reset email'),
    ('invalidCredentials', 'Invalid credentials'),
    ('registrationFailed', 'Registration failed'),
    ('welcomeBack', 'Welcome back, {{name}}!'),
    ('authenticationFailedShort', 'Authentication failed'),
    ('failedToCompleteProfile', 'Failed to complete profile'),
    ('failedToCreateInvite', 'Failed to create invite'),
    ('taskCompleted', 'Task completed!'),
    ('taskUncompleted', 'Task uncompleted'),
    ('milestoneCompletedPoints', 'Milestone completed! +25 points'),
    ('milestoneUpdated', 'Milestone updated'),
    ('crisisRoomActivated', 'Crisis Room "{{roomName}}" activated! Assembling response team...'),
    ('councilRoomCreated', 'Council Room "{{roomName}}" created successfully!'),
    ('syncedOfflineActions_one', 'Synced {{count}} offline action'),
    ('syncedOfflineActions_other', 'Synced {{count}} offline actions'),
    ('failedToSyncActions_one', '{{count}} action failed to sync'),
    ('failedToSyncActions_other', '{{count}} actions failed to sync'),
    ('clearedCompletedActions_one', 'Cleared {{count}} completed action'),
    ('clearedCompletedActions_other', 'Cleared {{count}} completed actions'),
    ('rsvpUpdatedToStatus', 'RSVP updated to {{status}}'),
    ('userJoinedRoom', '{{name}} joined the room'),  # for dynamic VR room join
    ('userLeftRoom', '{{name}} left the room'),        # for VR room leave
    ('roomEnded', 'The room has ended'),  # this is static but was in dynamic list? Actually it's static, but we already have via static? Might be duplicate; safe.
    ('thisActionRequiresInternet', 'This action requires an internet connection'),
    ('youreOfflineActionsWillBeQueued', "You're offline. Actions will be queued."),
    # Additional from dynamic list that are actually static but in backticks? Some may be static already captured; skip duplicates.
]

added = 0
for key, value in dynamic_entries:
    if key not in en['toast']:
        en['toast'][key] = value
        added += 1

print(f"Added {added} dynamic toast keys")
with open(en_path, 'w', encoding='utf-8') as f:
    json.dump(en, f, ensure_ascii=False, indent=2)
print("en.json updated.")
