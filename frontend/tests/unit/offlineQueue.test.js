/**
 * Unit tests for offlineQueue
 */
import { offlineQueue, ACTION_TYPES } from '../../src/lib/offlineQueue';

// Mock IndexedDB
const mockIndexedDB = {
  open: jest.fn()
};

global.indexedDB = mockIndexedDB;
global.window = { indexedDB: mockIndexedDB };

describe('OfflineActionsQueue', () => {
  let queue;
  
  beforeEach(() => {
    jest.clearAllMocks();
    queue = offlineQueue;
    queue.db = null;
    queue.initPromise = null;
  });

  describe('constructor', () => {
    it('should initialize with online status from navigator', () => {
      delete queue.isOnline;
      const originalNavigator = global.navigator;
      global.navigator = { onLine: true };
      
      const testQueue = new (require('../../src/lib/offlineQueue').OfflineActionsQueue)();
      expect(testQueue.isOnline).toBe(true);
      
      global.navigator = originalNavigator;
    });

    it('should set up event listeners for online/offline', () => {
      const addEventListenerSpy = jest.spyOn(window, 'addEventListener');
      const testQueue = new (require('../../src/lib/offlineQueue').OfflineActionsQueue)();
      
      expect(addEventListenerSpy).toHaveBeenCalledWith('online', expect.any(Function));
      expect(addEventListenerSpy).toHaveBeenCalledWith('offline', expect.any(Function));
    });
  });

  describe('checkOnlineStatus', () => {
    it('should return navigator.onLine value', () => {
      const originalNavigator = global.navigator;
      global.navigator = { onLine: false };
      
      const result = queue.checkOnlineStatus();
      expect(result).toBe(false);
      
      global.navigator = originalNavigator;
    });
  });

  describe('queueAction', () => {
    it('should generate an idempotency key', async () => {
      // Mock init
      queue.db = { transaction: jest.fn(() => ({
        objectStore: jest.fn(() => ({
          add: jest.fn(() => ({
            onsuccess: null,
            onerror: null
          }))
        }))
      })) };
      queue.initPromise = Promise.resolve(queue.db);
      
      const action = {
        type: ACTION_TYPES.POST_LIKE,
        endpoint: '/api/feed/123/like',
        method: 'POST',
        data: {}
      };
      
      const result = await queue.queueAction(action);
      expect(result.idempotencyKey).toBeDefined();
      expect(typeof result.idempotencyKey).toBe('string');
      expect(result.idempotencyKey.length).toBeGreaterThan(0);
    });

    it('should use high priority when specified', async () => {
      const transaction = {
        objectStore: jest.fn(() => ({
          add: jest.fn(() => ({
            onsuccess: { result: 1 },
            onerror: null
          }))
        }))
      };
      
      queue.db = { transaction: jest.fn(() => transaction) };
      queue.initPromise = Promise.resolve(queue.db);
      
      const action = {
        type: ACTION_TYPES.EVENT_RSVP,
        endpoint: '/api/events/1/rsvp',
        priority: 'high'
      };
      
      await queue.queueAction(action);
      
      // Verify the queued action has high priority
      const callArgs = transaction.objectStore().add.mock.calls[0][0];
      expect(callArgs.priority).toBe('high');
    });
  });

  describe('executeAction', () => {
    it('should include timeout with AbortController', async () => {
      const mockAbortController = {
        abort: jest.fn(),
        signal: {}
      };
      global.AbortController = jest.fn(() => mockAbortController);
      
      const mockFetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () => Promise.resolve({})
        })
      );
      global.fetch = mockFetch;
      global.clearTimeout = jest.fn();
      global.setTimeout = jest.fn((fn) => {
        // Simulate timeout not being called
        return { ref: jest.fn(), unref: jest.fn() };
      });
      
      queue.db = { transaction: jest.fn() };
      queue.initPromise = Promise.resolve(queue.db);
      queue.updateAction = jest.fn(() => Promise.resolve());
      
      const action = {
        id: 1,
        endpoint: '/api/test',
        method: 'POST',
        retryCount: 0,
        retryDelay: 1000
      };
      
      await queue.executeAction(action);
      
      expect(mockAbortController.abort).not.toHaveBeenCalled(); // Timeout not triggered
      expect(mockFetch).toHaveBeenCalledWith(
        '/api/test',
        expect.objectContaining({
          signal: mockAbortController.signal
        })
      );
    });

    it('should handle timeout errors', async () => {
      const mockAbortController = {
        abort: jest.fn(),
        signal: {}
      };
      global.AbortController = jest.fn(() => mockAbortController);
      
      const mockFetch = jest.fn(() =>
        Promise.reject({ name: 'AbortError', message: 'Timeout' })
      );
      global.fetch = mockFetch;
      global.setTimeout = jest.fn((fn) => {
        fn(); // Trigger timeout
        return { ref: jest.fn(), unref: jest.fn() };
      });
      global.clearTimeout = jest.fn();
      
      queue.db = { transaction: jest.fn() };
      queue.initPromise = Promise.resolve(queue.db);
      queue.updateAction = jest.fn(() => Promise.resolve());
      
      const action = {
        id: 1,
        endpoint: '/api/test',
        method: 'POST',
        retryCount: 0,
        maxRetries: 3,
        retryDelay: 1000
      };
      
      const result = await queue.executeAction(action);
      
      expect(result.success).toBe(false);
      expect(result.permanent).toBe(true);
      expect(result.timeout).toBe(true);
    });
  });

  describe('syncAll', () => {
    it('should process actions independently with Promise.allSettled', async () => {
      queue.isOnline = true;
      queue.syncInProgress = false;
      
      queue.getPendingActions = jest.fn(() =>
        Promise.resolve([
          { id: 1, endpoint: '/api/1' },
          { id: 2, endpoint: '/api/2' },
          { id: 3, endpoint: '/api/3' }
        ])
      );
      
      let executeCount = 0;
      queue.executeAction = jest.fn((action) => {
        executeCount++;
        // Simulate different outcomes
        if (action.id === 1) return Promise.resolve({ success: true });
        if (action.id === 2) return Promise.resolve({ success: false, permanent: true });
        if (action.id === 3) return Promise.resolve({ success: false, permanent: false });
        return Promise.resolve({ success: false });
      });
      
      queue.notifyListeners = jest.fn();
      
      const result = await queue.syncAll();
      
      expect(executeCount).toBe(3);
      expect(result.synced).toBe(1);
      expect(result.failed).toBe(1);
      expect(queue.notifyListeners).toHaveBeenCalledWith('syncComplete', {
        synced: 1,
        failed: 1,
        total: 3
      });
    });

    it('should handle executeAction throwing an error without breaking', async () => {
      queue.isOnline = true;
      queue.syncInProgress = false;
      
      queue.getPendingActions = jest.fn(() =>
        Promise.resolve([
          { id: 1, endpoint: '/api/1' },
          { id: 2, endpoint: '/api/2' }
        ])
      );
      
      let callCount = 0;
      queue.executeAction = jest.fn((action) => {
        callCount++;
        if (callCount === 1) {
          throw new Error('Unexpected error');
        }
        return Promise.resolve({ success: true });
      });
      
      queue.notifyListeners = jest.fn();
      queue.logger = { error: jest.fn() };
      
      const result = await queue.syncAll();
      
      expect(callCount).toBe(2);
      expect(result.synced).toBe(1);
      expect(queue.logger.error).toHaveBeenCalled();
    });
  });

  describe('cleanupOldActions', () => {
    it('should remove old actions properly', async () => {
      const mockActions = [
        { id: 1, createdAt: '2020-01-01T00:00:00.000Z' },
        { id: 2, createdAt: '2020-01-02T00:00:00.000Z' }
      ];
      
      const transaction = {
        objectStore: jest.fn(() => {
          const store = {
            index: jest.fn(() => ({
              getAll: jest.fn(() => ({
                result: mockActions,
                onsuccess: null,
                onerror: null
              }))
            })),
            delete: jest.fn(() => ({
              onsuccess: null,
              onerror: null
            }))
          };
          return store;
        })
      };
      
      queue.db = { transaction: jest.fn(() => transaction) };
      queue.initPromise = Promise.resolve(queue.db);
      queue.removeAction = jest.fn(() => Promise.resolve(true));
      queue.notifyListeners = jest.fn();
      queue.logger = { offline: jest.fn() };
      
      // Mock date to be far in the future
      const originalDate = global.Date;
      global.Date = class extends Date {
        constructor() {
          super('2025-01-01T00:00:00.000Z');
        }
      };
      
      await queue.cleanupOldActions();
      
      expect(queue.removeAction).toHaveBeenCalledTimes(2);
      expect(queue.removeAction).toHaveBeenCalledWith(1);
      expect(queue.removeAction).toHaveBeenCalledWith(2);
      
      global.Date = originalDate;
    });
  });
});