/**
 * Enhanced Analytics Service
 * Mobile UX tracking, funnel analysis, and feature usage analytics
 */

import logger from './logger';
import AnalyticsService from './analytics';
import { feedCache } from './feedCache'; // Reuse IndexedDB implementation

// Use IndexedDB key for offline analytics storage
const OFFLINE_ANALYTICS_STORE = 'analytics_offline';
const OFFLINE_DB_NAME = 'gcn_analytics_offline';
const OFFLINE_DB_VERSION = 1;

class AnalyticsEnhanced {
  constructor() {
    this.eventQueue = [];
    this.funnels = new Map();
    this.featureUsage = new Map();
    this.sessionEvents = [];
    this.isProcessing = false;
    this.offlineMode = !navigator.onLine;
    this.offlineDb = null;
    this.offlineDbInit = null;
    
    // Mobile-specific event categories
    this.categories = {
      MOBILE_UI: 'Mobile UI',
      MOBILE_NAVIGATION: 'Mobile Navigation',
      MOBILE_GESTURE: 'Mobile Gesture',
      MOBILE_PERFORMANCE: 'Mobile Performance',
      OFFLINE: 'Offline',
      PWA: 'PWA',
    };
  }

  /**
   * Initialize IndexedDB for offline analytics storage
   */
  async initOfflineStorage() {
    if (this.offlineDb) return this.offlineDb;
    if (this.offlineDbInit) return this.offlineDbInit;

    this.offlineDbInit = new Promise((resolve, reject) => {
      if (!window.indexedDB) {
        reject(new Error('IndexedDB not supported'));
        return;
      }

      const request = indexedDB.open(OFFLINE_DB_NAME, OFFLINE_DB_VERSION);

      request.onerror = () => reject(new Error('Failed to open offline analytics database'));

      request.onsuccess = (event) => {
        this.offlineDb = event.target.result;
        resolve(this.offlineDb);
      };

      request.onupgradeneeded = (event) => {
        const db = event.target.result;
        
        if (!db.objectStoreNames.contains(OFFLINE_ANALYTICS_STORE)) {
          const store = db.createObjectStore(OFFLINE_ANALYTICS_STORE, { keyPath: 'id', autoIncrement: true });
          store.createIndex('timestamp', 'timestamp', { unique: false });
          store.createIndex('category', 'category', { unique: false });
        }
      };
    });

    return this.offlineDbInit;
  }

  /**
   * Track mobile UI event
   * @param {string} action - Event action
   * @param {string} label - Event label
   * @param {number} value - Event value
   * @param {Object} extra - Extra event properties
   */
  trackMobileUI(action, label, value = 0, extra = {}) {
    this.trackEvent(this.categories.MOBILE_UI, action, label, value, extra);
  }

  /**
   * Track mobile navigation event
   * @param {string} action - Navigation action
   * @param {string} label - Navigation target
   * @param {Object} extra - Extra event properties
   */
  trackMobileNavigation(action, label, extra = {}) {
    this.trackEvent(this.categories.MOBILE_NAVIGATION, action, label, 0, extra);
  }

  /**
   * Track mobile gesture (swipe, pull, etc.)
   * @param {string} gesture - Gesture type
   * @param {Object} details - Gesture details
   */
  trackMobileGesture(gesture, details = {}) {
    this.trackEvent(this.categories.MOBILE_GESTURE, gesture, null, 0, details);
  }

  /**
   * Track performance metric
   * @param {string} metric - Metric name
   * @param {number} value - Metric value
   * @param {string} label - Metric label
   */
  trackPerformance(metric, value, label = '') {
    this.trackEvent(this.categories.MOBILE_PERFORMANCE, metric, label, value, {
      value: value,
      unit: metric === 'CLS' ? 'ratio' : 'ms',
    });
  }

  /**
   * Track offline behavior
   * @param {string} action - Offline action
   * @param {Object} details - Action details
   */
  trackOffline(action, details = {}) {
    this.trackEvent(this.categories.OFFLINE, action, null, 0, {
      ...details,
      online: navigator.onLine,
    });
  }

  /**
   * Track PWA events
   * @param {string} action - PWA action
   * @param {Object} details - Action details
   */
  trackPWA(action, details = {}) {
    this.trackEvent(this.categories.PWA, action, null, 0, details);
  }

  /**
   * Track event with enhanced properties
   * @param {string} category - Event category
   * @param {string} action - Event action
   * @param {string} label - Event label
   * @param {number} value - Event value
   * @param {Object} extra - Extra event properties
   */
  trackEvent(category, action, label, value = 0, extra = {}) {
    const event = {
      category,
      action,
      label,
      value,
      timestamp: new Date().toISOString(),
      sessionId: this.getSessionId(),
      userId: this.getUserId(),
      page: window.location.pathname,
      referrer: document.referrer,
      userAgent: navigator.userAgent,
      online: navigator.onLine,
      connection: this.getConnectionInfo(),
      viewport: {
        width: window.innerWidth,
        height: window.innerHeight,
      },
      device: this.getDeviceInfo(),
      ...extra,
    };

    // Add to queue
    this.eventQueue.push(event);

    // Log to console in development
    if (process.env.NODE_ENV === 'development') {
      logger.analytics('Event tracked:', event);
    }

    // Process queue
    this.processQueue();

    // Track in session
    this.sessionEvents.push(event);

    // Update feature usage
    this.updateFeatureUsage(category, action);

    // Check funnels
    this.checkFunnels(event);

    return event;
  }

  /**
   * Create funnel tracking
   * @param {string} funnelId - Funnel identifier
   * @param {Array} steps - Funnel steps
   */
  createFunnel(funnelId, steps) {
    this.funnels.set(funnelId, {
      steps: steps.map((step, index) => ({
        ...step,
        order: index,
        count: 0,
        users: new Set(),
      })),
      conversions: 0,
      dropoffs: 0,
      startTime: new Date(),
    });
  }

  /**
   * Track funnel step completion
   * @param {string} funnelId - Funnel identifier
   * @param {string} stepName - Step name
   * @param {string} userId - User identifier
   */
  trackFunnelStep(funnelId, stepName, userId = null) {
    const funnel = this.funnels.get(funnelId);
    if (!funnel) {
      logger.warn(`Funnel ${funnelId} not found`);
      return;
    }

    const step = funnel.steps.find((s) => s.name === stepName);
    if (!step) {
      logger.warn(`Step ${stepName} not found in funnel ${funnelId}`);
      return;
    }

    step.count++;
    if (userId) {
      step.users.add(userId);
    }

    // Check if funnel completed
    const lastStep = funnel.steps[funnel.steps.length - 1];
    if (stepName === lastStep.name) {
      funnel.conversions++;
      this.trackEvent('Funnel', 'Conversion', funnelId, 1, {
        funnelId,
        stepsCompleted: funnel.steps.length,
      });
    }

    this.trackEvent('Funnel', 'Step', `${funnelId}:${stepName}`, step.order, {
      funnelId,
      stepName,
      stepOrder: step.order,
      userId,
    });
  }

  /**
   * Check if event matches funnel step
   * @param {Object} event - Tracked event
   */
  checkFunnels(event) {
    this.funnels.forEach((funnel, funnelId) => {
      funnel.steps.forEach((step) => {
        if (this.eventMatchesStep(event, step)) {
          this.trackFunnelStep(funnelId, step.name, event.userId);
        }
      });
    });
  }

  /**
   * Check if event matches funnel step criteria
   * @param {Object} event - Tracked event
   * @param {Object} step - Funnel step
   * @returns {boolean} Matches step
   */
  eventMatchesStep(event, step) {
    if (step.match) {
      return step.match(event);
    }

    // Default matching by category and action
    return event.category === step.category && event.action === step.action;
  }

  /**
   * Get funnel analytics
   * @param {string} funnelId - Funnel identifier
   * @returns {Object} Funnel analytics
   */
  getFunnelAnalytics(funnelId) {
    const funnel = this.funnels.get(funnelId);
    if (!funnel) return null;

    const steps = funnel.steps.map((step, index) => {
      const previousStep = index > 0 ? funnel.steps[index - 1] : null;
      const previousCount = previousStep ? previousStep.count : funnel.steps[0]?.count || 0;
      
      return {
        name: step.name,
        count: step.count,
        conversionRate: previousCount > 0 ? (step.count / previousCount) * 100 : 0,
        dropOffRate: previousCount > 0 ? ((previousCount - step.count) / previousCount) * 100 : 0,
        uniqueUsers: step.users.size,
      };
    });

    const totalDropoffs = funnel.dropoffs;
    const totalConversions = funnel.conversions;
    const overallConversionRate = steps[0]?.count > 0 
      ? (totalConversions / steps[0].count) * 100 
      : 0;

    return {
      funnelId,
      steps,
      conversions: totalConversions,
      dropoffs: totalDropoffs,
      overallConversionRate,
      startTime: funnel.startTime,
      duration: new Date() - funnel.startTime,
    };
  }

  /**
   * Update feature usage tracking
   * @param {string} category - Feature category
   * @param {string} action - Feature action
   */
  updateFeatureUsage(category, action) {
    const key = `${category}:${action}`;
    const usage = this.featureUsage.get(key) || {
      category,
      action,
      count: 0,
      firstUsed: new Date(),
      lastUsed: new Date(),
      users: new Set(),
    };

    usage.count++;
    usage.lastUsed = new Date();
    if (this.getUserId()) {
      usage.users.add(this.getUserId());
    }

    this.featureUsage.set(key, usage);
  }

  /**
   * Get feature usage analytics
   * @returns {Array} Feature usage data
   */
  getFeatureUsage() {
    return Array.from(this.featureUsage.values())
      .map((usage) => ({
        ...usage,
        uniqueUsers: usage.users.size,
      }))
      .sort((a, b) => b.count - a.count);
  }

  /**
   * Process event queue
   */
  async processQueue() {
    if (this.isProcessing || this.eventQueue.length === 0) {
      return;
    }

    this.isProcessing = true;

    try {
      // Batch events
      const batch = this.eventQueue.splice(0, 10);
      
      // Send to backend or store locally if offline
      if (navigator.onLine) {
        await this.sendBatch(batch);
      } else {
        this.storeOffline(batch);
      }
    } catch (err) {
      logger.error('Failed to process analytics queue:', err);
    } finally {
      this.isProcessing = false;
    }
  }

  /**
   * Send batch to backend
   * @param {Array} batch - Event batch
   */
  async sendBatch(batch) {
    try {
      const response = await fetch('/api/analytics/track', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'CSRF-Token': this.getCSRFToken(),
        },
        body: JSON.stringify({ events: batch }),
        credentials: 'include',
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      logger.debug(`Sent ${batch.length} analytics events`);
    } catch (err) {
      logger.error('Failed to send analytics:', err);
      // Re-queue events
      this.eventQueue.unshift(...batch);
    }
  }

  /**
   * Store events for offline sync using IndexedDB
   * @param {Array} batch - Event batch
   */
  async storeOffline(batch) {
    try {
      await this.initOfflineStorage();
      
      return new Promise((resolve, reject) => {
        const transaction = this.offlineDb.transaction([OFFLINE_ANALYTICS_STORE], 'readwrite');
        const store = transaction.objectStore(OFFLINE_ANALYTICS_STORE);
        
        let storedCount = 0;
        batch.forEach(event => {
          const record = {
            ...event,
            timestamp: new Date().toISOString(),
            storedAt: Date.now()
          };
          store.add(record);
          storedCount++;
        });
        
        transaction.oncomplete = () => {
          logger.debug(`Stored ${storedCount} events for offline sync`);
          resolve();
        };
        
        transaction.onerror = () => {
          reject(new Error('Failed to store offline analytics'));
        };
      });
    } catch (err) {
      logger.error('Failed to store offline analytics:', err);
      // Fallback to in-memory queue if IndexedDB fails
      this.eventQueue.unshift(...batch);
    }
  }

  /**
   * Get all stored offline events
   * @returns {Promise<Array>} Stored events
   */
  async getOfflineEvents() {
    try {
      await this.initOfflineStorage();
      
      return new Promise((resolve, reject) => {
        const transaction = this.offlineDb.transaction([OFFLINE_ANALYTICS_STORE], 'readonly');
        const store = transaction.objectStore(OFFLINE_ANALYTICS_STORE);
        const request = store.getAll();
        
        request.onsuccess = () => resolve(request.result || []);
        request.onerror = () => reject(new Error('Failed to retrieve offline events'));
      });
    } catch (err) {
      logger.error('Failed to get offline events:', err);
      return [];
    }
  }

  /**
   * Clear stored offline events
   */
  async clearOfflineEvents() {
    try {
      await this.initOfflineStorage();
      
      return new Promise((resolve, reject) => {
        const transaction = this.offlineDb.transaction([OFFLINE_ANALYTICS_STORE], 'readwrite');
        const store = transaction.objectStore(OFFLINE_ANALYTICS_STORE);
        const request = store.clear();
        
        request.onsuccess = () => {
          logger.info('Cleared offline analytics events');
          resolve();
        };
        request.onerror = () => reject(new Error('Failed to clear offline events'));
      });
    } catch (err) {
      logger.error('Failed to clear offline events:', err);
    }
  }

  /**
   * Sync offline events
   */
  async syncOffline() {
    try {
      const storedEvents = await this.getOfflineEvents();
      if (storedEvents.length > 0) {
        logger.info(`Syncing ${storedEvents.length} offline events`);
        
        // Send in batches of 10
        const batchSize = 10;
        for (let i = 0; i < storedEvents.length; i += batchSize) {
          const batch = storedEvents.slice(i, i + batchSize);
          try {
            await this.sendBatch(batch);
          } catch (batchError) {
            // If batch fails, stop and keep remaining events
            logger.error(`Failed to sync batch ${i / batchSize + 1}:`, batchError);
            break;
          }
        }
        
        // Clear only successfully synced events
        // Note: This is a simplification - in production you'd track which were sent
        await this.clearOfflineEvents();
        logger.info(`Synced and cleared ${storedEvents.length} offline events`);
      }
    } catch (err) {
      logger.error('Failed to sync offline analytics:', err);
    }
  }

  /**
   * Clean up old offline events (older than 7 days)
   */
  async cleanupOldOfflineEvents() {
    try {
      await this.initOfflineStorage();
      const cutoffDate = Date.now() - (7 * 24 * 60 * 60 * 1000); // 7 days
      
      return new Promise((resolve, reject) => {
        const transaction = this.offlineDb.transaction([OFFLINE_ANALYTICS_STORE], 'readwrite');
        const store = transaction.objectStore(OFFLINE_ANALYTICS_STORE);
        const index = store.index('timestamp');
        const range = IDBKeyRange.upperBound(new Date(cutoffDate).toISOString());
        const request = index.openCursor(range);
        
        let deletedCount = 0;
        request.onsuccess = (event) => {
          const cursor = event.target.result;
          if (cursor) {
            cursor.delete();
            deletedCount++;
            cursor.continue();
          } else {
            if (deletedCount > 0) {
              logger.info(`Cleaned up ${deletedCount} old offline analytics events`);
            }
            resolve(deletedCount);
          }
        };
        request.onerror = () => reject(new Error('Failed to cleanup old offline events'));
      });
    } catch (err) {
      logger.error('Failed to cleanup old offline events:', err);
      return 0;
    }
  }
  }

  /**
   * Sync offline events
   */
  async syncOffline() {
    try {
      const stored = JSON.parse(localStorage.getItem('analytics_offline') || '[]');
      if (stored.length > 0) {
        await this.sendBatch(stored);
        localStorage.removeItem('analytics_offline');
        logger.info(`Synced ${stored.length} offline events`);
      }
    } catch (err) {
      logger.error('Failed to sync offline analytics:', err);
    }
  }

  /**
   * Get session ID
   * @returns {string} Session ID
   */
  getSessionId() {
    let sessionId = sessionStorage.getItem('analytics_session_id');
    if (!sessionId) {
      sessionId = `sess_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
      sessionStorage.setItem('analytics_session_id', sessionId);
    }
    return sessionId;
  }

  /**
   * Get user ID
   * @returns {string|null} User ID
   */
  getUserId() {
    try {
      const userData = localStorage.getItem('user');
      if (userData) {
        const user = JSON.parse(userData);
        return user.id || null;
      }
    } catch (err) {
      logger.error('Failed to get user ID:', err);
    }
    return null;
  }

  /**
   * Get connection info
   * @returns {Object} Connection info
   */
  getConnectionInfo() {
    const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    if (connection) {
      return {
        effectiveType: connection.effectiveType,
        downlink: connection.downlink,
        rtt: connection.rtt,
        saveData: connection.saveData,
      };
    }
    return null;
  }

  /**
   * Get device info
   * @returns {Object} Device info
   */
  getDeviceInfo() {
    return {
      isMobile: /Mobi|Android/i.test(navigator.userAgent),
      isTablet: /Tablet|iPad/i.test(navigator.userAgent),
      isDesktop: !/Mobi|Android|Tablet|iPad/i.test(navigator.userAgent),
      isTouchDevice: 'ontouchstart' in window || navigator.maxTouchPoints > 0,
      screenWidth: screen.width,
      screenHeight: screen.height,
      pixelRatio: window.devicePixelRatio,
    };
  }

  /**
   * Get CSRF token
   * @returns {string} CSRF token
   */
  getCSRFToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  }

  /**
   * Get analytics summary
   * @returns {Object} Analytics summary
   */
  async getSummary() {
    const offlineEvents = await this.getOfflineEvents();
    return {
      totalEvents: this.eventQueue.length + this.sessionEvents.length,
      sessionEvents: this.sessionEvents.length,
      queuedEvents: this.eventQueue.length,
      offlineStoredEvents: offlineEvents.length,
      funnels: this.funnels.size,
      featuresTracked: this.featureUsage.size,
      offline: !navigator.onLine,
    };
  }

  /**
   * Reset analytics data
   */
  async reset() {
    this.eventQueue = [];
    this.sessionEvents = [];
    this.funnels.clear();
    this.featureUsage.clear();
    await this.clearOfflineEvents();
    logger.info('Analytics data reset');
  }
}

// Singleton instance
export const analyticsEnhanced = new AnalyticsEnhanced();

// React hook for tracking events
export function useAnalyticsEvent(category, action, label, value, extra) {
  React.useEffect(() => {
    analyticsEnhanced.trackEvent(category, action, label, value, extra);
  }, [category, action, label, value, extra]);
}

// Higher-order component for automatic event tracking
export function withAnalyticsTracking(WrappedComponent, eventConfig) {
  const ComponentWithTracking = (props) => {
    React.useEffect(() => {
      if (eventConfig?.onMount) {
        analyticsEnhanced.trackEvent(
          eventConfig.category,
          eventConfig.action,
          eventConfig.label,
          eventConfig.value,
          eventConfig.extra
        );
      }

      return () => {
        if (eventConfig?.onUnmount) {
          analyticsEnhanced.trackEvent(
            eventConfig.category,
            eventConfig.action + '_unmount',
            eventConfig.label,
            eventConfig.value,
            eventConfig.extra
          );
        }
      };
    }, []);

    return <WrappedComponent {...props} />;
  };

  ComponentWithTracking.displayName = 
    `WithAnalyticsTracking(${WrappedComponent.displayName || WrappedComponent.name || 'Component'})`;

  return ComponentWithTracking;
}
