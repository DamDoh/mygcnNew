/**
 * Offline Ticket Cache using IndexedDB
 * Allows attendees to access their QR codes without internet connectivity
 */

const DB_NAME = 'gcn_tickets_cache';
const DB_VERSION = 1;
const STORE_NAME = 'tickets';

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
        }
      };
    });

    return this.initPromise;
  }

  /**
   * Cache a ticket with its QR code data and image
   */
  async cacheTicket(ticketData) {
    await this.init();

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);

      const cacheEntry = {
        ticketId: ticketData.ticketId,
        eventId: ticketData.eventId,
        eventTitle: ticketData.eventTitle,
        tierName: ticketData.tierName,
        holderName: ticketData.holderName,
        qrData: ticketData.qrData,
        qrImageDataUrl: ticketData.qrImageDataUrl, // Base64 encoded image
        status: ticketData.status,
        checkedIn: ticketData.checkedIn || false,
        cachedAt: new Date().toISOString(),
        expiresAt: ticketData.eventDate // Cache expires after event date
      };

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
            this.removeTicket(ticketId);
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
            this.removeTicket(t.ticketId);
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
    return {
      totalCached: tickets.length,
      tickets: tickets.map(t => ({
        ticketId: t.ticketId,
        eventTitle: t.eventTitle,
        cachedAt: t.cachedAt
      }))
    };
  }

  /**
   * Convert a QR code image URL to a base64 data URL for offline storage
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
        reader.onloadend = () => resolve(reader.result);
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
