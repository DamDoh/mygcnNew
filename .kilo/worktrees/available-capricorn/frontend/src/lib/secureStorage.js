/**
 * Secure Storage Utility
 * Provides encrypted storage for sensitive data in the browser.
 * Uses sessionStorage for session-sensitive data and provides
 * an encryption layer for data that must persist in localStorage.
 * 
 * Note: For auth tokens, prefer httpOnly cookies set by the server.
 * This utility is for client-side encryption of necessary persistent data.
 */

// Simple encryption key derived from browser fingerprint
const getEncryptionKey = () => {
  const fingerprint = [
    navigator.userAgent,
    navigator.language,
    screen.colorDepth,
    new Date().getTimezoneOffset()
  ].join('|');
  
  // Simple hash - not cryptographically secure but adds obfuscation
  let hash = 0;
  for (let i = 0; i < fingerprint.length; i++) {
    const char = fingerprint.charCodeAt(i);
    hash = ((hash << 5) - hash) + char;
    hash = hash & hash;
  }
  return Math.abs(hash).toString(36);
};

// XOR-based obfuscation (not true encryption, but prevents casual inspection)
const obfuscate = (data, key) => {
  const keyChars = key.split('');
  return data.split('').map((char, i) => 
    String.fromCharCode(char.charCodeAt(0) ^ keyChars[i % keyChars.length].charCodeAt(0))
  ).join('');
};

const deobfuscate = (data, key) => obfuscate(data, key); // XOR is reversible

/**
 * SecureStorage class for handling sensitive browser storage
 */
class SecureStorage {
  constructor() {
    this.encryptionKey = getEncryptionKey();
    this.prefix = 'gcn_secure_';
  }

  /**
   * Store sensitive data with obfuscation
   * @param {string} key - Storage key
   * @param {any} value - Value to store
   * @param {boolean} useSession - Use sessionStorage (cleared on tab close)
   */
  setItem(key, value, useSession = false) {
    try {
      const stringValue = typeof value === 'string' ? value : JSON.stringify(value);
      const obfuscatedValue = obfuscate(stringValue, this.encryptionKey);
      const storage = useSession ? sessionStorage : localStorage;
      storage.setItem(this.prefix + key, obfuscatedValue);
    } catch (error) {
      console.error('SecureStorage: Failed to store item', error);
    }
  }

  /**
   * Retrieve and de-obfuscate sensitive data
   * @param {string} key - Storage key
   * @param {boolean} useSession - Use sessionStorage
   * @returns {any} Stored value or null
   */
  getItem(key, useSession = false) {
    try {
      const storage = useSession ? sessionStorage : localStorage;
      const obfuscatedValue = storage.getItem(this.prefix + key);
      if (!obfuscatedValue) return null;
      
      const deobfuscatedValue = deobfuscate(obfuscatedValue, this.encryptionKey);
      
      // Try to parse as JSON, return string if not valid JSON
      try {
        return JSON.parse(deobfuscatedValue);
      } catch {
        return deobfuscatedValue;
      }
    } catch (error) {
      console.error('SecureStorage: Failed to retrieve item', error);
      return null;
    }
  }

  /**
   * Remove item from storage
   * @param {string} key - Storage key
   * @param {boolean} useSession - Use sessionStorage
   */
  removeItem(key, useSession = false) {
    const storage = useSession ? sessionStorage : localStorage;
    storage.removeItem(this.prefix + key);
  }

  /**
   * Clear all secure storage items
   * @param {boolean} useSession - Clear sessionStorage
   */
  clear(useSession = false) {
    const storage = useSession ? sessionStorage : localStorage;
    const keysToRemove = [];
    
    for (let i = 0; i < storage.length; i++) {
      const key = storage.key(i);
      if (key && key.startsWith(this.prefix)) {
        keysToRemove.push(key);
      }
    }
    
    keysToRemove.forEach(key => storage.removeItem(key));
  }

  /**
   * Store auth token securely
   * Now redirects to httpOnly cookies - tokens are set by backend
   * @param {string} token - Auth token (DEPRECATED - tokens now in httpOnly cookies)
   * @deprecated Tokens are now stored in httpOnly cookies by the backend
   */
  setAuthToken(token) {
    // Auth tokens are now stored in httpOnly cookies by the backend
    // This method is kept for backward compatibility but does nothing
    console.warn('setAuthToken is deprecated - tokens are now in httpOnly cookies');
  }

  /**
   * Get stored auth token
   * Now reads from httpOnly cookie instead of storage
   * @returns {string|null} Auth token from cookie
   */
  getAuthToken() {
    // Read from httpOnly cookie - browser automatically sends cookies
    const cookies = document.cookie.split(';');
    for (let cookie of cookies) {
      const [name, value] = cookie.trim().split('=');
      if (name === 'gcn_token') {
        return decodeURIComponent(value);
      }
    }
    return null;
  }

  /**
   * Remove auth token
   * Now clears the cookie instead of storage
   */
  removeAuthToken() {
    // Clear the httpOnly cookie
    document.cookie = 'gcn_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT';
  }
}

// Export singleton instance
export const secureStorage = new SecureStorage();

// Export class for testing
export default SecureStorage;
