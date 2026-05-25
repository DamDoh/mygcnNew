/**
 * Feed Cache Service
 * Stores feed data in IndexedDB for offline access
 * Includes cache size management
 */

const DB_NAME = 'gcn_feed_cache';
const DB_VERSION = 2; // Incremented for cache size management
const STORE_NAME = 'feed_cache';
const MAX_CACHE_SIZE = 50 * 1024 * 1024; // 50MB
const MAX_CACHE_ITEMS = 1000; // Maximum number of cache entries

class FeedCache {
  constructor() {
    this.db = null;
    this.initPromise = null;
  }

  async init() {
    if (this.db) return this.db;
    if (this.initPromise) return this.initPromise;

    this.initPromise = new Promise((resolve, reject) => {
      if (!window.indexedDB) {
        reject(new Error('IndexedDB not supported'));
        return;
      }

      const request = indexedDB.open(DB_NAME, DB_VERSION);

      request.onerror = () => reject(new Error('Failed to open feed cache database'));

      request.onsuccess = (event) => {
        this.db = event.target.result;
        resolve(this.db);
      };

      request.onupgradeneeded = (event) => {
        const db = event.target.result;
        
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          const store = db.createObjectStore(STORE_NAME, { keyPath: 'id' });
          store.createIndex('type', 'type', { unique: false });
          store.createIndex('timestamp', 'timestamp', { unique: false });
          store.createIndex('size', 'size', { unique: false });
        }
      };
    });

    return this.initPromise;
  }

  /**
   * Calculate approximate size of data in bytes
   */
  calculateSize(data) {
    return new Blob([JSON.stringify(data)]).size;
  }

  /**
   * Ensure cache is within size limits
   */
  async enforceCacheLimits() {
    try {
      await this.init();
      
      const items = await this.getAll();
      
      if (items.length === 0) return;
      
      // Calculate total size
      let totalSize = 0;
      const itemsWithSize = items.map(item => {
        const size = this.calculateSize(item.data);
        totalSize += size;
        return { ...item, size };
      });
      
      // Sort by timestamp (oldest first)
      itemsWithSize.sort((a, b) => a.timestamp - b.timestamp);
      
      // Remove oldest items if over limits
      let removedCount = 0;
      while ((totalSize > MAX_CACHE_SIZE || itemsWithSize.length > MAX_CACHE_ITEMS) && itemsWithSize.length > 0) {
        const oldest = itemsWithSize.shift();
        totalSize -= oldest.size;
        await this.delete(oldest.id);
        removedCount++;
      }
      
      if (removedCount > 0) {
        console.log(`Feed cache: removed ${removedCount} items to stay within limits`);
      }
    } catch (error) {
      console.error('Error enforcing cache limits:', error);
    }
  }

  /**
   * Store feed data in cache
   * @param {string} key - Cache key (e.g., 'feed_page_0')
   * @param {any} data - Data to store
   * @param {string} type - Type of data (e.g., 'feed', 'suggestions', 'trending')
   */
  async set(key, data, type = 'feed') {
    await this.init();
    await this.enforceCacheLimits();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      
      const size = this.calculateSize(data);
      const record = {
        id: key,
        data: data,
        type: type,
        timestamp: Date.now(),
        size: size,
        expiresAt: Date.now() + this.getTTL(type)
      };

      const request = store.put(record);

      request.onsuccess = () => resolve();
      request.onerror = () => reject(new Error('Failed to store cache'));
    });
  }

  /**
   * Get TTL for a cache type
   */
  getTTL(type) {
    const ttls = {
      FEED: 5 * 60 * 1000,
      SUGGESTIONS: 30 * 60 * 1000,
      TRENDING: 10 * 60 * 1000,
      PROFILE: 15 * 60 * 1000,
    };
    return ttls[type] || ttls.FEED;
  }

  /**
   * Retrieve feed data from cache
   * @param {string} key - Cache key
   * @returns {Promise<any|null>} Cached data or null if not found/expired
   */
  async get(key) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      
      const request = store.get(key);

      request.onsuccess = () => {
        const record = request.result;
        if (record) {
          // Check if expired
          if (record.expiresAt && Date.now() > record.expiresAt) {
            this.delete(key).catch(() => {});
            resolve(null);
          } else {
            resolve(record.data);
          }
        } else {
          resolve(null);
        }
      };
      request.onerror = () => reject(new Error('Failed to retrieve cache'));
    });
  }

  /**
   * Get all cached feed data
   * @param {string} type - Filter by type
   * @returns {Promise<Array>} Array of cached records
   */
  async getAll(type = null) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      
      let request;
      if (type) {
        const index = store.index('type');
        request = index.getAll(IDBKeyRange.only(type));
      } else {
        request = store.getAll();
      }

      request.onsuccess = () => {
        const items = request.result || [];
        // Filter out expired items
        const validItems = items.filter(item => {
          if (item.expiresAt && Date.now() > item.expiresAt) {
            this.delete(item.id).catch(() => {});
            return false;
          }
          return true;
        });
        resolve(validItems);
      };
      request.onerror = () => reject(new Error('Failed to retrieve cache'));
    });
  }

  /**
   * Delete a cache entry
   * @param {string} key - Cache key
   */
  async delete(key) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      
      const request = store.delete(key);

      request.onsuccess = () => resolve();
      request.onerror = () => reject(new Error('Failed to delete cache'));
    });
  }

  /**
   * Clear all cache entries
   * @param {string} type - Filter by type (optional)
   */
  async clear(type = null) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      
      let request;
      if (type) {
        const index = store.index('type');
        const range = IDBKeyRange.only(type);
        request = index.openCursor(range);
        
        request.onsuccess = () => {
          const cursor = request.result;
          if (cursor) {
            cursor.delete();
            cursor.continue();
          } else {
            resolve();
          }
        };
        request.onerror = () => reject(new Error('Failed to clear cache'));
      } else {
        request = store.clear();
        request.onsuccess = () => resolve();
        request.onerror = () => reject(new Error('Failed to clear cache'));
      }
    });
  }

  /**
   * Get cache statistics
   */
  async getStats() {
    const items = await this.getAll();
    const totalSize = items.reduce((sum, item) => sum + (this.calculateSize(item.data) || 0), 0);
    
    return {
      totalItems: items.length,
      totalSize: totalSize,
      totalSizeMB: (totalSize / (1024 * 1024)).toFixed(2),
      maxSize: MAX_CACHE_SIZE,
      maxItems: MAX_CACHE_ITEMS,
      usagePercent: (totalSize / MAX_CACHE_SIZE * 100).toFixed(1)
    };
  }
}

export const feedCache = new FeedCache();

// Cache TTL constants (in milliseconds)
export const CACHE_TTL = {
  FEED: 5 * 60 * 1000, // 5 minutes
  SUGGESTIONS: 30 * 60 * 1000, // 30 minutes
  TRENDING: 10 * 60 * 1000, // 10 minutes
  PROFILE: 15 * 60 * 1000, // 15 minutes
};