#!/usr/bin/env node
/**
 * Add all missing keys to en.json with proper English values.
 * Preserves the existing structure and ordering.
 */
const fs = require('fs');
const path = require('path');

const EN_PATH = path.join(__dirname, 'en.json');
const en = JSON.parse(fs.readFileSync(EN_PATH, 'utf8'));

/**
 * Missing keys with proper English translations, grouped by namespace.
 * Source: audit_missing_keys.js output (126 keys)
 * Values derived from UI context (JSX surroundings).
 */
const MISSING = {
  analytics: {
    messages: 'Messages',
  },
  common: {
    allowed: 'Allowed',
    anonymous: 'Anonymous',
    retry: 'Retry',
    revoke: 'Revoke',
    unblock: 'Unblock',
    unmute: 'Unmute',
    verify: 'Verify',
    verifying: 'Verifying...',
  },
  councilRooms: {
    addTeams: 'Add teams',
    hideTeams: 'Hide teams',
    impactMetrics: 'Impact Metrics',
    noPhaseDefined: 'No phase defined',
    teamNamePlaceholder: 'Team name...',
    teams: 'Teams',
    teamTypeFinance: 'Finance',
    teamTypeOperations: 'Operations',
    teamTypeOutreach: 'Outreach',
    teamTypeResearch: 'Research',
    teamTypeTechnical: 'Technical',
  },
  countries: {
    cambodia: 'Cambodia',
    indonesia: 'Indonesia',
    laos: 'Laos',
    malaysia: 'Malaysia',
    myanmar: 'Myanmar',
    philippines: 'Philippines',
    singapore: 'Singapore',
    thailand: 'Thailand',
    vietnam: 'Vietnam',
  },
  events: {
    clickToUploadQR: 'Click to upload QR code',
    enterQRUrlHint: 'Or enter a direct URL to a QR code image',
    qrCodeUploaded: 'QR code uploaded',
    qrCodeUploadFailed: 'Failed to upload QR code',
    uploadBankQR: 'Upload Bank QR Code',
  },
  privacy: {
    activityStatus: 'Activity Status',
    activityTracking: 'Activity Tracking',
    activityTrackingDesc: 'Allow us to track your activity to improve our services',
    appRevoked: 'App access revoked',
    blockError: 'Failed to block user',
    consentError: 'Failed to save consent',
    consentSaved: 'Consent preferences saved',
    dataResearch: 'Data for Research',
    dataResearchDesc: 'Allow anonymized data to be used for research',
    deleteConfirm: 'Are you sure you want to request deletion of your account? This action cannot be undone.',
    deletionError: 'Failed to request deletion',
    deletionRequested: 'Deletion requested',
    exportError: 'Failed to request export',
    exportRequested: 'Export requested. You will be notified when ready.',
    muteError: 'Failed to mute user',
    personalizedAds: 'Personalized Ads',
    personalizedAdsDesc: 'Show ads based on your interests and activity',
    presetApplied: 'Preset applied',
    presetError: 'Failed to apply preset',
    profileVisibilityDesc: 'Control who can see your profile and information',
    revokeError: 'Failed to revoke app',
    rightToDelete: 'Right to Delete',
    rightToDeleteDesc: 'Request deletion of your personal data',
    settingsError: 'Failed to save settings',
    settingsSaved: 'Settings saved',
    stories: 'Stories',
    twoFactor: 'Two-Factor Authentication',
    twoFactorDisabled: 'Two-factor authentication disabled',
    twoFactorError: 'Failed to update two-factor authentication',
    unblockError: 'Failed to unblock user',
    unmuteError: 'Failed to unmute user',
    userBlocked: 'User blocked',
    userMuted: 'User muted',
    userUnblocked: 'User unblocked',
    userUnmuted: 'User unmuted',
  },
  search: {
    location: 'Location',
    filters: {
      anyCountry: 'Any country',
      anySector: 'Any sector',
      anyStatus: 'Any status',
      anyTime: 'Any time',
      past24h: 'Past 24 hours',
      pastMonth: 'Past month',
      pastWeek: 'Past week',
      pastYear: 'Past year',
    },
  },
  // Top-level sector shortcuts used by SearchPage.jsx — keep sectors.X as string labels
  // (the nested sectors.X.name/shortName remains unchanged)
  sectors: {
    A: 'Arts & Entertainment',
    B: 'Business & Commerce',
    C: 'Church & Spirituality',
    D: 'Doctors & Healthcare',
    E: 'Education & Academia',
    F: 'Family & Community',
  },
  settings: {
    changeCoverPhoto: 'Change cover photo',
    chooseLanguageDesc: 'Choose your preferred language for the interface',
    coverPhotoRecommendation: 'Recommended: 1500x500px, JPG/PNG, max 5MB',
    maxPhotoSize: 'Maximum file size: 5MB. Supported formats: JPG, PNG, WebP.',
    securityDescription: 'Manage your account security and authentication settings',
  },
  solutions: {
    books: 'Books',
    cropImage: 'Crop Image',
    edit: 'Edit',
    status: {
      archived: 'Archived',
      implemented: 'Implemented',
      published: 'Published',
    },
    videoHint: 'Supports YouTube, Vimeo, or direct video links',
    videoUrlPlaceholder: 'Paste video URL',
    view: 'View',
  },
  toast: {
    addedToWaitlist: "You've been added to the waitlist",
    authFailed: 'Authentication failed',
    coverPhotoUpdated: 'Cover photo updated',
    enterTierName: 'Please enter a tier name',
    eventNotFound: 'Event not found',
    eventShared: 'Event shared successfully!',
    invalidImage: 'Invalid image file. Please use JPG, PNG, WebP, or GIF.',
    joinedVrRoom: 'Joined VR room',
    leftVrRoom: 'Left VR room',
    passwordResetSent: 'Password reset email sent',
    paymentExpired: 'Payment session expired',
    paymentTimedOut: 'Payment timed out. Please try again.',
    profileComplete: 'Profile completed successfully!',
    profilePhotoUpdated: 'Profile photo updated',
    profileUpdated: 'Profile updated successfully',
    removedFromWaitlist: 'Removed from waitlist',
    ticketPurchased: 'Ticket purchased successfully!',
    tierCreated: 'Ticket tier created',
    vrRoomCreated: 'VR room created',
    welcomeGcn: 'Welcome to GCN!',
  },
  twoFactor: {
    enable2FA: 'Enable 2FA',
    setupDescription: 'Set up two-factor authentication to add an extra layer of security to your account.',
  },
};

// Root-level keys used by EventCreatePage.jsx (from the code: t('organizeEventTitle'), t('stepDetails'), etc.)
// These are called without the 'events.' prefix. We add both root-level and keep events.* intact.
const ROOT_LEVEL = {
  createGathering: 'Create a gathering to bring leaders together',
  organizeEventTitle: 'Organize an Event',
  stepDetails: 'Details',
  stepPayment: 'Payment',
  stepSchedule: 'Schedule',
};

/**
 * Deep-merge source into target without overwriting existing keys.
 * Only adds keys that don't already exist.
 */
function deepMergeAddOnly(target, source, pathStr = '') {
  let added = 0;
  for (const key of Object.keys(source)) {
    const curPath = pathStr ? `${pathStr}.${key}` : key;
    if (typeof source[key] === 'object' && source[key] !== null && !Array.isArray(source[key])) {
      if (!target[key] || typeof target[key] !== 'object') {
        // Create namespace if missing
        target[key] = {};
      }
      added += deepMergeAddOnly(target[key], source[key], curPath);
    } else {
      if (!(key in target)) {
        target[key] = source[key];
        added += 1;
        console.log(`  + ${curPath} = "${source[key]}"`);
      } else {
        // Key exists. If the existing value is an object (namespace), we can't safely
        // assign a string to it — skip and warn.
        if (typeof target[key] === 'object') {
          console.log(`  ! skipping ${curPath}: key exists as namespace, cannot overwrite`);
        }
      }
    }
  }
  return added;
}

console.log('Adding missing keys to en.json...\n');
let total = 0;
total += deepMergeAddOnly(en, MISSING);
total += deepMergeAddOnly(en, ROOT_LEVEL);

console.log(`\nTotal keys added: ${total}`);

// Write back preserving 2-space indentation
fs.writeFileSync(EN_PATH, JSON.stringify(en, null, 2) + '\n', 'utf8');
console.log('en.json updated.');
