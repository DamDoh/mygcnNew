import logger from './logger';
import { searchAPI } from './api';

// Analytics service for tracking user engagement
const AnalyticsService = {
  // Session tracking
  sessionStartTime: null,
  sessionEndTime: null,
  
  // Feature usage tracking
  featureUsage: {},
  
  // PWA & Offline metrics
  pwaMetrics: {
    installPromptShown: 0,
    installAccepted: 0,
    installDismissed: 0,
    installFailed: 0,
    notificationPermissionGranted: 0,
    notificationPermissionDenied: 0,
    onlineTime: 0,
    offlineTime: 0,
    lastOnlineStatus: navigator.onLine,
    offlineActionsQueued: 0,
    offlineActionsSynced: 0,
    offlineActionsFailed: 0
  },
  
  // Initialize session tracking
  initSessionTracking() {
    if (typeof window === 'undefined') return;
    
    this.sessionStartTime = Date.now();
    
    // Track when user leaves the page or closes the tab
    window.addEventListener('beforeunload', this.handleUnload.bind(this));
    window.addEventListener('visibilitychange', this.handleVisibilityChange.bind(this));
    
    // Track online/offline changes
    window.addEventListener('online', this.handleOnline.bind(this));
    window.addEventListener('offline', this.handleOffline.bind(this));
    
    // Initialize online time tracking
    this._onlineStartTime = Date.now();
    
    logger.analytics('Session tracking initialized');
  },
  
  // Handle page unload or tab close
  handleUnload() {
    this.endSession();
    // Send session data to backend
    this.sendSessionData();
  },
  
  // Handle visibility change (tab hide/show)
  handleVisibilityChange() {
    if (document.hidden) {
      // User left the tab, pause session
      this.pauseSession();
    } else {
      // User returned to tab, resume session
      this.resumeSession();
    }
  },
  
  // Pause session (when tab is hidden)
  pauseSession() {
    if (this.sessionStartTime) {
      const pauseTime = Date.now();
      // Store the pause time to calculate later
      this._pauseTime = pauseTime;
      logger.analytics('Session paused');
    }
  },
  
  // Resume session (when tab is visible again)
  resumeSession() {
    if (this._pauseTime) {
      const resumeTime = Date.now();
      const pauseDuration = resumeTime - this._pauseTime;
      // Adjust the session start time to account for the pause
      this.sessionStartTime += pauseDuration;
      delete this._pauseTime;
      logger.analytics('Session resumed');
    }
  },
  
  // End the session
  endSession() {
    this.sessionEndTime = Date.now();
    // Calculate online time for this session
    this._calculateOnlineTime();
    logger.analytics('Session ended');
  },
  
  // Get session duration in seconds
  getSessionDuration() {
    if (!this.sessionStartTime) return 0;
    const endTime = this.sessionEndTime || Date.now();
    return Math.round((endTime - this.sessionStartTime) / 1000);
  },
  
  // Track a feature usage event
  trackFeatureUsage(featureName, action = 'used', metadata = {}) {
    if (typeof window === 'undefined') return;
    
    const timestamp = new Date().toISOString();
    
    // Update local feature usage count
    if (!this.featureUsage[featureName]) {
      this.featureUsage[featureName] = { count: 0, lastUsed: null };
    }
    this.featureUsage[featureName].count++;
    this.featureUsage[featureName].lastUsed = timestamp;
    
    // Send to backend
    searchAPI.recordAnalyticsEvent({
      type: 'feature_usage',
      feature: featureName,
      action,
      timestamp,
      ...metadata
    }).catch((error) => {
      logger.error('Failed to track feature usage:', error);
    });
    
    logger.analytics(`Feature usage tracked: ${featureName}`, { action, metadata });
  },
  
  // Handle going online
  handleOnline() {
    this.pwaMetrics.lastOnlineStatus = true;
    this._onlineStartTime = Date.now();
    this._calculateOnlineTime(); // Calculate time spent offline
    
    // Track online event
    searchAPI.recordAnalyticsEvent({
      type: 'pwa_online',
      timestamp: new Date().toISOString()
    }).catch(() => {});
    
    logger.analytics('Device came online');
  },
  
  // Handle going offline
  handleOffline() {
    this.pwaMetrics.lastOnlineStatus = false;
    this._calculateOnlineTime(); // Calculate time spent online before going offline
    
    // Track offline event
    searchAPI.recordAnalyticsEvent({
      type: 'pwa_offline',
      timestamp: new Date().toISOString()
    }).catch(() => {});
    
    logger.analytics('Device went offline');
  },
  
  // Calculate and accumulate online time
  _calculateOnlineTime() {
    if (this._onlineStartTime) {
      const now = Date.now();
      const onlineDuration = now - this._onlineStartTime;
      this.pwaMetrics.onlineTime += onlineDuration;
      this._onlineStartTime = now;
    }
  },
  
  // Track offline action queued
  trackOfflineActionQueued(actionType, metadata = {}) {
    this.pwaMetrics.offlineActionsQueued++;
    searchAPI.recordAnalyticsEvent({
      type: 'offline_action_queued',
      action: actionType,
      timestamp: new Date().toISOString(),
      ...metadata
    }).catch(() => {});
  },
  
  // Track offline action synced
  trackOfflineActionSynced(actionType, success = true, metadata = {}) {
    if (success) {
      this.pwaMetrics.offlineActionsSynced++;
    } else {
      this.pwaMetrics.offlineActionsFailed++;
    }
    searchAPI.recordAnalyticsEvent({
      type: 'offline_action_synced',
      action: actionType,
      success: success,
      timestamp: new Date().toISOString(),
      ...metadata
    }).catch(() => {});
  },
  
  // Track PWA install event
  trackPWAInstall(eventType, metadata = {}) {
    // Update local metrics
    switch (eventType) {
      case 'install_prompt_shown':
        this.pwaMetrics.installPromptShown++;
        break;
      case 'install_accepted':
        this.pwaMetrics.installAccepted++;
        break;
      case 'install_dismissed':
        this.pwaMetrics.installDismissed++;
        break;
      case 'install_failed':
        this.pwaMetrics.installFailed++;
        break;
    }
    
    // Send to backend
    searchAPI.recordAnalyticsEvent({
      type: `pwa_${eventType}`,
      timestamp: new Date().toISOString(),
      ...metadata
    }).catch(() => {});
  },
  
  // Track service worker state change
  trackSWStateChange(state, metadata = {}) {
    searchAPI.recordAnalyticsEvent({
      type: 'sw_state_change',
      state: state,
      timestamp: new Date().toISOString(),
      ...metadata
    }).catch(() => {});
  },
  
  // Send session data to backend
  async sendSessionData() {
    try {
      await searchAPI.recordAnalyticsEvent({
        type: 'session_end',
        duration: this.getSessionDuration(),
        timestamp: new Date().toISOString(),
        // Include PWA metrics
        pwaMetrics: {
          onlineTime: this.pwaMetrics.onlineTime,
          offlineTime: this.pwaMetrics.offlineTime,
          offlineActionsQueued: this.pwaMetrics.offlineActionsQueued,
          offlineActionsSynced: this.pwaMetrics.offlineActionsSynced,
          offlineActionsFailed: this.pwaMetrics.offlineActionsFailed,
          installPromptShown: this.pwaMetrics.installPromptShown,
          installAccepted: this.pwaMetrics.installAccepted
        }
      });
      logger.analytics('Session data sent to backend');
    } catch (error) {
      logger.error('Failed to send session data:', error);
    }
  },
  
  // Get feature usage stats
  getFeatureUsage() {
    return { ...this.featureUsage };
  },
  
  // Get PWA metrics
  getPWAMetrics() {
    return { ...this.pwaMetrics };
  }
};

export default AnalyticsService;
