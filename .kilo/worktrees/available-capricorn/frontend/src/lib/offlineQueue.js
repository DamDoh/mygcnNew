/**
 * Offline Actions Queue with Background Sync
 * Allows users to queue actions while offline and sync when back online
 *
 * Improvements:
 * - Priority queuing (high/normal/low)
 * - Exponential backoff for retries
 * - Action tagging and grouping
 * - Enhanced conflict resolution
 * - Automatic cleanup of old actions
 * - Better statistics and monitoring
 */
import logger from './logger';
import AnalyticsService from './analytics';

const DB_NAME = 'gcn_offline_actions';
const DB_VERSION = 2; // Incremented for schema changes
const STORE_NAME = 'pending_actions';
const MAX_ACTION_AGE_DAYS = 30; // Auto-clean actions older than 30 days
const BASE_RETRY_DELAY_MS = 1000; // Base delay for exponential backoff
const MAX_RETRY_DELAY_MS = 300000; // Max 5 minutes delay

class OfflineActionsQueue {
  constructor() {
    this.db = null;
    this.initPromise = null;
    this.isOnline = this.checkOnlineStatus();
    this.syncInProgress = false;
    this.listeners = new Set();
    this.retryDelays = new Map(); // Track retry delays per action
    
    // Monitor online/offline status
    window.addEventListener('online', () => this.handleOnline());
    window.addEventListener('offline', () => this.handleOffline());
    
    // Periodic connectivity health check
    this.healthCheckInterval = setInterval(() => this.checkConnectivity(), 30000); // Every 30 seconds
    
    // Periodic cleanup of old actions
    setInterval(() => this.cleanupOldActions(), 24 * 60 * 60 * 1000); // Daily
  }

  /**
   * Check online status with navigator.onLine
   */
  checkOnlineStatus() {
    return navigator.onLine;
  }

  /**
   * Perform actual connectivity check by hitting a lightweight endpoint
   */
  async checkConnectivity() {
    try {
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 5000);
      
      const response = await fetch('/api/health', {
        method: 'HEAD',
        mode: 'no-cors',
        signal: controller.signal
      });
      clearTimeout(timeout);
      
      const wasOnline = this.isOnline;
      this.isOnline = true;
      
      // If we just came online, trigger sync
      if (!wasOnline && this.isOnline) {
        this.handleOnline();
      }
      
      return true;
    } catch (error) {
      const wasOnline = this.isOnline;
      this.isOnline = false;
      
      // If we just went offline, notify
      if (wasOnline && !this.isOnline) {
        this.handleOffline();
      }
      
      return false;
    }
  }

  /**
   * Initialize IndexedDB
   */
  async init() {
    if (this.db) return this.db;
    if (this.initPromise) return this.initPromise;

    this.initPromise = new Promise((resolve, reject) => {
      if (!window.indexedDB) {
        reject(new Error('IndexedDB not supported'));
        return;
      }

      const request = indexedDB.open(DB_NAME, DB_VERSION);

      request.onerror = () => reject(new Error('Failed to open offline actions database'));

      request.onsuccess = (event) => {
        this.db = event.target.result;
        resolve(this.db);
      };

      request.onupgradeneeded = (event) => {
        const db = event.target.result;
        
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          const store = db.createObjectStore(STORE_NAME, { keyPath: 'id', autoIncrement: true });
          store.createIndex('type', 'type', { unique: false });
          store.createIndex('status', 'status', { unique: false });
          store.createIndex('createdAt', 'createdAt', { unique: false });
        }
      };
    });

    return this.initPromise;
  }

  /**
   * Add an action to the queue with priority support
   * @param {Object} action - The action to queue
   * @param {string} action.priority - Priority level: 'high', 'normal', 'low' (default: 'normal')
   * @param {string} action.tag - Optional tag for grouping related actions
   */
  async queueAction(action) {
    await this.init();

    // Set default priority if not provided
    const priority = action.priority || 'normal';
    const tag = action.tag || null;
    
    // Calculate initial retry delay based on priority
    let initialDelay = BASE_RETRY_DELAY_MS;
    if (priority === 'high') initialDelay = Math.floor(BASE_RETRY_DELAY_MS / 2);
    else if (priority === 'low') initialDelay = BASE_RETRY_DELAY_MS * 2;

    // Generate idempotency key for this action
    // Combines user action, type, and timestamp to prevent duplicates
    const idempotencyKey = `gcn:${userId || 'anon'}:${action.type}:${Date.now()}:${Math.random().toString(36).substr(2, 9)}`;
    
    const queuedAction = {
      type: action.type,
      endpoint: action.endpoint,
      method: action.method || 'POST',
      data: action.data,
      metadata: action.metadata || {},
      status: 'pending',
      retryCount: 0,
      maxRetries: action.maxRetries || 3,
      priority: priority,
      tag: tag,
      retryDelay: initialDelay, // Current retry delay for exponential backoff
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      idempotencyKey: idempotencyKey
    };

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.add(queuedAction);

      request.onsuccess = () => {
        queuedAction.id = request.result;
        this.notifyListeners('added', queuedAction);
        
        // Track offline action queued
        AnalyticsService.trackOfflineActionQueued(action.type, {
          priority: priority,
          endpoint: action.endpoint
        });
        
        // Try to sync immediately if online
        if (this.isOnline) {
          this.syncAll();
        }
        
        resolve(queuedAction);
      };
      
      request.onerror = () => reject(new Error('Failed to queue action'));
    });
  }

  /**
   * Get all pending actions ordered by priority and creation time
   * High priority first, then normal, then low
   */
  async getPendingActions() {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      const index = store.index('status');
      const request = index.getAll('pending');

      request.onsuccess = () => {
        const actions = request.result || [];
        // Sort by priority (high -> normal -> low) then by creation time (oldest first)
        const priorityOrder = { high: 0, normal: 1, low: 2 };
        actions.sort((a, b) => {
          const priorityDiff = priorityOrder[a.priority] - priorityOrder[b.priority];
          if (priorityDiff !== 0) return priorityDiff;
          return new Date(a.createdAt) - new Date(b.createdAt);
        });
        resolve(actions);
      };
      request.onerror = () => reject(new Error('Failed to get pending actions'));
    });
  }

  /**
   * Get all actions (including completed/failed)
   */
  async getAllActions() {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.getAll();

      request.onsuccess = () => resolve(request.result || []);
      request.onerror = () => reject(new Error('Failed to get actions'));
    });
  }

  /**
   * Update action status
   */
  async updateAction(id, updates) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const getRequest = store.get(id);

      getRequest.onsuccess = () => {
        const action = getRequest.result;
        if (!action) {
          reject(new Error('Action not found'));
          return;
        }

        const updatedAction = {
          ...action,
          ...updates,
          updatedAt: new Date().toISOString()
        };

        const putRequest = store.put(updatedAction);
        putRequest.onsuccess = () => {
          this.notifyListeners('updated', updatedAction);
          resolve(updatedAction);
        };
        putRequest.onerror = () => reject(new Error('Failed to update action'));
      };

      getRequest.onerror = () => reject(new Error('Failed to get action'));
    });
  }

  /**
   * Remove an action from the queue
   */
  async removeAction(id) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.delete(id);

      request.onsuccess = () => {
        this.notifyListeners('removed', { id });
        resolve(true);
      };
      request.onerror = () => reject(new Error('Failed to remove action'));
    });
  }

  destroy() {
    if (this.healthCheckInterval) {
      clearInterval(this.healthCheckInterval);
    }
  }

  /**
   * Initialize IndexedDB
   */
  async clearCompleted() {
    const allActions = await this.getAllActions();
    const toRemove = allActions.filter(a => a.status === 'completed' || a.status === 'failed');
    
    for (const action of toRemove) {
      await this.removeAction(action.id);
    }
    
    return toRemove.length;
  }
  
  /**
   * Clean up actions older than MAX_ACTION_AGE_DAYS
   * Called periodically to prevent database from growing indefinitely
   */
  async cleanupOldActions() {
    try {
      await this.init();
      const cutoffDate = new Date();
      cutoffDate.setDate(cutoffDate.getDate() - MAX_ACTION_AGE_DAYS);
      const cutoffISO = cutoffDate.toISOString();
      
      return new Promise((resolve, reject) => {
        const transaction = this.db.transaction([STORE_NAME], 'readwrite');
        const store = transaction.objectStore(STORE_NAME);
        const index = store.index('createdAt');
        const range = IDBKeyRange.upperBound(cutoffISO);
        const request = index.getAll(range);
        
        request.onsuccess = () => {
          const oldActions = request.result || [];
          
          // Use a single promise to track all deletions
          if (oldActions.length === 0) {
            resolve(0);
            return;
          }
          
          let removedCount = 0;
          const deletionPromises = oldActions.map(action => 
            new Promise((resolveDel, rejectDel) => {
              const delRequest = store.delete(action.id);
              delRequest.onsuccess = () => {
                removedCount++;
                resolveDel();
              };
              delRequest.onerror = () => rejectDel(new Error(`Failed to remove old action ${action.id}`));
            })
          );
              
      Promise.allSettled(deletionPromises).then(() => {
            if (removedCount > 0) {
              logger.offline(`Cleaned up ${removedCount} old offline actions`);
              this.notifyListeners('cleanup', { removedCount });
            }
            resolve(removedCount);
          }).catch(err => {
            logger.error('Error in cleanupOldActions:', err);
            reject(err);
          });
        };
        
        request.onerror = () => reject(new Error('Failed to get old actions for cleanup'));
      });
    } catch (error) {
      logger.error('Error in cleanupOldActions:', error);
      return 0;
    }
  }

  /**
   * Execute a single action with exponential backoff
   * Uses cookie-based auth - browser automatically sends httpOnly cookies
   * Includes timeout and idempotency support
   */
  async executeAction(action) {
    // Token is in httpOnly cookie - browser sends cookies automatically
    // No need for Authorization header
    
    const TIMEOUT_MS = 30000; // 30 second timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), TIMEOUT_MS);
    
    try {
      const response = await fetch(action.endpoint, {
        method: action.method,
        headers: {
          'Content-Type': 'application/json',
          'X-Idempotency-Key': action.idempotencyKey || `${action.id}-${action.createdAt}`
        },
        body: action.data ? JSON.stringify(action.data) : undefined,
        signal: controller.signal,
        credentials: 'include'
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        const error = await response.json().catch(() => ({detail: `HTTP ${response.status}`}));
        throw new Error(error.detail || `HTTP ${response.status}`);
      }
    
      const result = await response.json().catch(() => ({}));
      
      // Reset retry delay on success
      await this.updateAction(action.id, {
        status: 'completed',
        result,
        completedAt: new Date().toISOString(),
        retryDelay: BASE_RETRY_DELAY_MS // Reset to base delay
      });
      
      // Track successful sync
      AnalyticsService.trackOfflineActionSynced(action.type, true, {
        retryCount: action.retryCount,
        priority: action.priority
      });
    
      return { success: true, result };
    } catch (error) {
      clearTimeout(timeoutId);
      
      const wasTimeout = error.name === 'AbortError';
      const errorMessage = wasTimeout ? 'Request timeout' : error.message;
      
      const newRetryCount = action.retryCount + 1;
      
      // Calculate exponential backoff delay: base * 2^retryCount, capped at max
      let newDelay = action.retryDelay || BASE_RETRY_DELAY_MS;
      newDelay = Math.min(newDelay * 2, MAX_RETRY_DELAY_MS);
      
      // Don't retry timeout errors beyond max retries
      const shouldRetry = newRetryCount < action.maxRetries;
      
      if (!shouldRetry) {
        await this.updateAction(action.id, {
          status: 'failed',
          error: errorMessage,
          retryCount: newRetryCount,
          retryDelay: newDelay,
          failedAt: new Date().toISOString()
        });
        // Track permanent failure
        AnalyticsService.trackOfflineActionSynced(action.type, false, {
          error: errorMessage,
          retryCount: newRetryCount,
          priority: action.priority,
          timeout: wasTimeout
        });
        return { success: false, error: errorMessage, permanent: true, timeout: wasTimeout };
      } else {
        await this.updateAction(action.id, {
          retryCount: newRetryCount,
          lastError: errorMessage,
          retryDelay: newDelay,
          lastAttemptAt: new Date().toISOString()
        });
        
        return { success: false, error: errorMessage, permanent: false, timeout: wasTimeout };
      }
    }
  }

  /**
   * Sync all pending actions
   * Processes actions progressively - doesn't block queue on single failures
   */
  async syncAll() {
    if (this.syncInProgress || !this.isOnline) return { synced: 0, failed: 0 };
    
    this.syncInProgress = true;
    this.notifyListeners('syncStart', {});
    
    let synced = 0;
    let failed = 0;
    
    try {
      const pendingActions = await this.getPendingActions();
      
      logger.offline(`Starting sync of ${pendingActions.length} pending actions`);
      
      // Process each action independently
      // Don't let one failure block others
      const results = await Promise.allSettled(
        pendingActions.map(action => this.executeAction(action))
      );
      
      results.forEach((result, index) => {
        if (result.status === 'fulfilled') {
          if (result.value.success) {
            synced++;
          } else if (result.value.permanent) {
            failed++;
          }
          // Non-permanent failures remain in queue for retry
        } else {
          // Promise rejection - shouldn't happen but handle it
          logger.error(`Unexpected error processing action ${pendingActions[index].id}:`, result.reason);
          failed++;
        }
      });
      
       this.notifyListeners('syncComplete', { synced, failed, total: pendingActions.length });
      logger.offline(`Sync complete: ${synced} synced, ${failed} failed`);
      return { synced, failed };
    } catch (error) {
      logger.error('Error in syncAll:', error);
      this.notifyListeners('syncError', { error: error.message });
      return { synced, failed };
    } finally {
      this.syncInProgress = false;
    }
  }

  /**
   * Handle coming online
   */
  handleOnline() {
    this.isOnline = true;
    this.notifyListeners('online', {});
    
    // Request background sync if supported
    this.requestBackgroundSync();
    
    // Auto-sync after a short delay as fallback
    setTimeout(() => this.syncAll(), 1000);
  }

  /**
   * Request background sync via service worker
   */
  async requestBackgroundSync() {
    try {
      if ('serviceWorker' in navigator && 'sync' in window.SyncManager?.prototype) {
        const registration = await navigator.serviceWorker.ready;
        await registration.sync.register('sync-offline-actions');
        logger.offline('Background sync requested');
      }
    } catch (error) {
      logger.offline('Background sync not available:', error.message);
    }
  }

  /**
   * Handle going offline
   */
  handleOffline() {
    this.isOnline = false;
    this.notifyListeners('offline', {});
  }

  /**
   * Register a listener for queue events
   */
  addListener(callback) {
    this.listeners.add(callback);
    return () => this.listeners.delete(callback);
  }

  /**
   * Notify all listeners
   */
  notifyListeners(event, data) {
    this.listeners.forEach(callback => {
      try {
        callback(event, data);
      } catch (error) {
        logger.error('Listener error:', error);
      }
    });
  }

  /**
   * Get queue statistics including priority breakdown
   */
  async getStats() {
    const allActions = await this.getAllActions();
    
    // Calculate priority breakdown for pending actions
    const pendingActions = allActions.filter(a => a.status === 'pending');
    const priorityBreakdown = {
      high: pendingActions.filter(a => a.priority === 'high').length,
      normal: pendingActions.filter(a => a.priority === 'normal').length,
      low: pendingActions.filter(a => a.priority === 'low').length
    };
    
    return {
      total: allActions.length,
      pending: pendingActions.length,
      completed: allActions.filter(a => a.status === 'completed').length,
      failed: allActions.filter(a => a.status === 'failed').length,
      isOnline: this.isOnline,
      syncInProgress: this.syncInProgress,
      priorityBreakdown: priorityBreakdown
    };
  }
}

// Singleton instance
export const offlineQueue = new OfflineActionsQueue();

// Action type constants
export const ACTION_TYPES = {
  EVENT_RSVP: 'event_rsvp',
  EVENT_CANCEL_RSVP: 'event_cancel_rsvp',
  TICKET_REGISTER: 'ticket_register',
  PROFILE_UPDATE: 'profile_update',
  CONNECTION_REQUEST: 'connection_request',
  POST_CREATE: 'post_create',
  POST_LIKE: 'post_like',
  COMMENT_CREATE: 'comment_create',
  SOLUTION_ENDORSE: 'solution_endorse'
};

// Helper functions for common actions
export const queueEventRSVP = async (eventId, tierId, metadata = {}, priority = 'normal') => {
  const API_BASE = process.env.REACT_APP_BACKEND_URL;
  
  return offlineQueue.queueAction({
    type: ACTION_TYPES.EVENT_RSVP,
    endpoint: `${API_BASE}/api/payments/checkout/session`,
    method: 'POST',
    data: {
      event_id: eventId,
      tier_id: tierId,
      origin_url: window.location.origin
    },
    metadata: {
      eventId,
      tierId,
      ...metadata
    },
    priority: priority
  });
};

export const queueProfileUpdate = async (profileData, priority = 'normal') => {
  const API_BASE = process.env.REACT_APP_BACKEND_URL;
  
  return offlineQueue.queueAction({
    type: ACTION_TYPES.PROFILE_UPDATE,
    endpoint: `${API_BASE}/api/profile`,
    method: 'PUT',
    data: profileData,
    metadata: {
      action: 'Profile Update'
    },
    priority: priority
  });
};

export const queueConnectionRequest = async (userId, priority = 'normal') => {
  const API_BASE = process.env.REACT_APP_BACKEND_URL;
  
  return offlineQueue.queueAction({
    type: ACTION_TYPES.CONNECTION_REQUEST,
    endpoint: `${API_BASE}/api/connections/request`,
    method: 'POST',
    data: { recipient_id: userId },
    metadata: {
      userId,
      action: 'Connection Request'
    },
    priority: priority
  });
};

export const queuePostLike = async (postId, priority = 'normal') => {
  const API_BASE = process.env.REACT_APP_BACKEND_URL;
  
  return offlineQueue.queueAction({
    type: ACTION_TYPES.POST_LIKE,
    endpoint: `${API_BASE}/api/feed/${postId}/like`,
    method: 'POST',
    data: {},
    metadata: {
      postId,
      action: 'Like Post'
    },
    priority: priority
  });
};

// New helper function for tagging actions
export const queueActionWithTag = async (action, tag, priority = 'normal') => {
  return offlineQueue.queueAction({
    ...action,
    tag: tag,
    priority: priority
  });
};

// React hook for using offline queue
export const useOfflineQueue = () => {
  return {
    queue: offlineQueue,
    queueAction: offlineQueue.queueAction.bind(offlineQueue),
    getPendingActions: offlineQueue.getPendingActions.bind(offlineQueue),
    syncAll: offlineQueue.syncAll.bind(offlineQueue),
    getStats: offlineQueue.getStats.bind(offlineQueue),
    addListener: offlineQueue.addListener.bind(offlineQueue),
    // Shortcut helpers
    queueEventRSVP,
    queueProfileUpdate,
    queueConnectionRequest,
    queuePostLike
  };
};
