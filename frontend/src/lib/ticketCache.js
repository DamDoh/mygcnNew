/**
 * Offline Ticket Cache using IndexedDB
 * Allows attendees to access their QR codes without internet connectivity
 * Includes image compression and cache size management
 */

const DB_NAME = 'gcn_tickets_cache';
const DB_VERSION = 2; // Incremented for cache management
const STORE_NAME = 'tickets';
const MAX_CACHE_SIZE = 100 * 1024 * 1024; // 100MB for ticket images
const MAX_TICKETS = 100; // Maximum number of cached tickets

class TicketCacheService {
  constructor() {
    this.db = null;
    this.initPromise = null;
  }

  /**
   * Initialize IndexedDB connection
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

      request.onerror = () => {
        reject(new Error('Failed to open ticket cache database'));
      };

      request.onsuccess = (event) => {
        this.db = event.target.result;
        resolve(this.db);
      };

      request.onupgradeneeded = (event) => {
        const db = event.target.result;
        
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          const store = db.createObjectStore(STORE_NAME, { keyPath: 'ticketId' });
          store.createIndex('eventId', 'eventId', { unique: false });
          store.createIndex('cachedAt', 'cachedAt', { unique: false });
          store.createIndex('size', 'size', { unique: false });
        }
      };
    });

    return this.initPromise;
  }

  /**
   * Compress image data URL
   * @param {string} dataUrl - Base64 image data
   * @param {number} maxWidth - Maximum width
   * @param {number} maxHeight - Maximum height
   * @param {number} quality - JPEG quality (0-1)
   * @returns {Promise<string>} Compressed image data URL
   */
  async compressImageDataUrl(dataUrl, maxWidth = 400, maxHeight = 400, quality = 0.8) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement('canvas');
        let width = img.width;
        let height = img.height;
        
        // Calculate new dimensions maintaining aspect ratio
        if (width > maxWidth || height > maxHeight) {
          const ratio = Math.min(maxWidth / width, maxHeight / height);
          width = Math.floor(width * ratio);
          height = Math.floor(height * ratio);
        }
        
        canvas.width = width;
        canvas.height = height;
        
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, width, height);
        
        // Use JPEG for smaller size (unless transparency needed)
        try {
          const compressed = canvas.toDataURL('image/jpeg', quality);
          resolve(compressed);
        } catch (e) {
          // Fallback to original
          resolve(dataUrl);
        }
      };
      img.onerror = reject;
      img.src = dataUrl;
    });
  }

  /**
   * Calculate size of ticket data
   */
  calculateSize(ticketData) {
    // Approximate size in bytes
    let size = 0;
    if (ticketData.qrImageDataUrl) {
      // Rough estimate: base64 is ~4/3 of binary, plus overhead
      size = Math.floor(ticketData.qrImageDataUrl.length * 0.75);
    }
    // Add metadata overhead
    size += JSON.stringify(ticketData).length;
    return size;
  }

  /**
   * Enforce cache size limits by removing oldest tickets
   */
  async enforceCacheLimits() {
    try {
      await this.init();
      const tickets = await this.getAllCachedTickets();
      
      if (tickets.length <= MAX_TICKETS) {
        // Check total size
        let totalSize = 0;
        for (const t of tickets) {
          totalSize += t.size || 0;
        }
        if (totalSize <= MAX_CACHE_SIZE) {
          return; // Within limits
        }
      }
      
      // Sort by cachedAt (oldest first)
      tickets.sort((a, b) => new Date(a.cachedAt) - new Date(b.cachedAt));
      
      // Remove oldest tickets until within limits
      let removedCount = 0;
      while (tickets.length > MAX_TICKETS || 
             tickets.reduce((sum, t) => sum + (t.size || 0), 0) > MAX_CACHE_SIZE) {
        const oldest = tickets.shift();
        if (oldest) {
          await this.removeTicket(oldest.ticketId);
          removedCount++;
        }
      }
      
      if (removedCount > 0) {
        console.log(`Ticket cache: removed ${removedCount} oldest tickets to stay within limits`);
      }
    } catch (error) {
      console.error('Error enforcing ticket cache limits:', error);
    }
  }

  /**
   * Cache a ticket with its QR code data and image
   * Automatically compresses images and enforces size limits
   */
  async cacheTicket(ticketData) {
    await this.init();
    await this.enforceCacheLimits();

    // Compress QR image if present
    let qrImageDataUrl = ticketData.qrImageDataUrl;
    if (qrImageDataUrl && qrImageDataUrl.length > 100000) { // Only compress if > 100KB
      try {
        qrImageDataUrl = await this.compressImageDataUrl(qrImageDataUrl, 400, 400, 0.85);
      } catch (e) {
        console.warn('Failed to compress QR image, using original:', e);
      }
    }

    const cacheEntry = {
      ticketId: ticketData.ticketId,
      eventId: ticketData.eventId,
      eventTitle: ticketData.eventTitle,
      tierName: ticketData.tierName,
      holderName: ticketData.holderName,
      qrData: ticketData.qrData,
      qrImageDataUrl: qrImageDataUrl,
      status: ticketData.status,
      checkedIn: ticketData.checkedIn || false,
      cachedAt: new Date().toISOString(),
      expiresAt: ticketData.eventDate, // Cache expires after event date
      size: 0 // Will calculate after insertion
    };
    
    // Calculate size
    cacheEntry.size = this.calculateSize(cacheEntry);

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);

      const request = store.put(cacheEntry);

      request.onsuccess = () => resolve(cacheEntry);
      request.onerror = () => reject(new Error('Failed to cache ticket'));
    });
  }

  /**
   * Get a cached ticket by ID
   */
  async getCachedTicket(ticketId) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.get(ticketId);

      request.onsuccess = () => {
        const ticket = request.result;
        if (ticket) {
          // Check if ticket cache has expired
          if (ticket.expiresAt && new Date(ticket.expiresAt) < new Date()) {
            this.removeTicket(ticketId).catch(() => {});
            resolve(null);
          } else {
            resolve(ticket);
          }
        } else {
          resolve(null);
        }
      };
      request.onerror = () => reject(new Error('Failed to get cached ticket'));
    });
  }

  /**
   * Get all cached tickets for a user
   */
  async getAllCachedTickets() {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.getAll();

      request.onsuccess = () => {
        const tickets = request.result || [];
        // Filter out expired tickets
        const validTickets = tickets.filter(t => {
          if (t.expiresAt && new Date(t.expiresAt) < new Date()) {
            this.removeTicket(t.ticketId).catch(() => {});
            return false;
          }
          return true;
        });
        resolve(validTickets);
      };
      request.onerror = () => reject(new Error('Failed to get cached tickets'));
    });
  }

  /**
   * Check if a ticket is cached
   */
  async isTicketCached(ticketId) {
    const ticket = await this.getCachedTicket(ticketId);
    return ticket !== null;
  }

  /**
   * Remove a ticket from cache
   */
  async removeTicket(ticketId) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.delete(ticketId);

      request.onsuccess = () => resolve(true);
      request.onerror = () => reject(new Error('Failed to remove cached ticket'));
    });
  }

  /**
   * Clear all cached tickets
   */
  async clearAllTickets() {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.clear();

      request.onsuccess = () => resolve(true);
      request.onerror = () => reject(new Error('Failed to clear ticket cache'));
    });
  }

  /**
   * Get cache statistics
   */
  async getCacheStats() {
    const tickets = await this.getAllCachedTickets();
    const totalSize = tickets.reduce((sum, t) => sum + (t.size || 0), 0);
    
    return {
      totalCached: tickets.length,
      totalSize: totalSize,
      totalSizeMB: (totalSize / (1024 * 1024)).toFixed(2),
      maxSize: MAX_CACHE_SIZE,
      maxTickets: MAX_TICKETS,
      tickets: tickets.map(t => ({
        ticketId: t.ticketId,
        eventTitle: t.eventTitle,
        cachedAt: t.cachedAt,
        size: t.size
      }))
    };
  }

  /**
   * Convert a QR code image URL to a base64 data URL for offline storage
   * Now includes compression
   */
  async fetchAndEncodeQRImage(imageUrl, token) {
    try {
      const response = await fetch(imageUrl, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (!response.ok) throw new Error('Failed to fetch QR image');
      
      const blob = await response.blob();
      
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onloadend = async () => {
          try {
            // Compress the image
            const compressed = await this.compressImageDataUrl(reader.result, 400, 400, 0.85);
            resolve(compressed);
          } catch (e) {
            // If compression fails, return original
            resolve(reader.result);
          }
        };
        reader.onerror = reject;
        reader.readAsDataURL(blob);
      });
    } catch (error) {
      console.error('Failed to encode QR image:', error);
      return null;
    }
  }
}

// Export singleton instance
export const ticketCache = new TicketCacheService();

// Helper hook for React components
export const useOfflineTicket = () => {
  return {
    cacheTicket: ticketCache.cacheTicket.bind(ticketCache),
    getCachedTicket: ticketCache.getCachedTicket.bind(ticketCache),
    isTicketCached: ticketCache.isTicketCached.bind(ticketCache),
    removeTicket: ticketCache.removeTicket.bind(ticketCache),
    getAllCachedTickets: ticketCache.getAllCachedTickets.bind(ticketCache),
    clearAllTickets: ticketCache.clearAllTickets.bind(ticketCache),
    getCacheStats: ticketCache.getCacheStats.bind(ticketCache),
    fetchAndEncodeQRImage: ticketCache.fetchAndEncodeQRImage.bind(ticketCache)
  };
};
