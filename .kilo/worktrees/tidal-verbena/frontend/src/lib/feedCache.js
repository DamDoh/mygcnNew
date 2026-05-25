/**
 * Feed Cache Service
 * Stores feed data in IndexedDB for offline access
 */

const DB_NAME = 'gcn_feed_cache';
const DB_VERSION = 1;
const STORE_NAME = 'feed_cache';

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
        }
      };
    });

    return this.initPromise;
  }

  /**
   * Store feed data in cache
   * @param {string} key - Cache key (e.g., 'feed_page_0')
   * @param {any} data - Data to store
   * @param {string} type - Type of data (e.g., 'feed', 'suggestions', 'trending')
   */
  async set(key, data, type = 'feed') {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      
      const record = {
        id: key,
        data: data,
        type: type,
        timestamp: Date.now()
      };

      const request = store.put(record);

      request.onsuccess = () => resolve();
      request.onerror = () => reject(new Error('Failed to store cache'));
    });
  }

  /**
   * Retrieve feed data from cache
   * @param {string} key - Cache key
   * @returns {Promise<any|null>} Cached data or null if not found
   */
  async get(key) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      
      const request = store.get(key);

      request.onsuccess = () => resolve(request.result ? request.result.data : null);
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

      request.onsuccess = () => resolve(request.result || []);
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
        const keyRange = IDBKeyRange.only(type);
        request = index.openCursor(keyRange);
        
        request.onsuccess = (event) => {
          const cursor = event.target.result;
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
   * Get cache age in milliseconds
   * @param {string} key - Cache key
   * @returns {Promise<number|null>} Age in ms or null if not found
   */
  async getAge(key) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      
      const request = store.get(key);

      request.onsuccess = () => {
        if (request.result) {
          resolve(Date.now() - request.result.timestamp);
        } else {
          resolve(null);
        }
      };
      request.onerror = () => reject(new Error('Failed to get cache age'));
    });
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