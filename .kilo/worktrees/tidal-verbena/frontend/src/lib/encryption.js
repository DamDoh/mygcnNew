/**
 * E2E Encryption utilities for War Room messages
 * Uses Web Crypto API with AES-GCM for symmetric encryption
 * Each War Room has a unique room key derived from a shared secret
 */

// Generate a random encryption key for a new War Room
export async function generateRoomKey() {
  const key = await crypto.subtle.generateKey(
    { name: 'AES-GCM', length: 256 },
    true, // extractable
    ['encrypt', 'decrypt']
  );
  return key;
}

// Export key to base64 string for storage
export async function exportKey(key) {
  const exported = await crypto.subtle.exportKey('raw', key);
  return btoa(String.fromCharCode(...new Uint8Array(exported)));
}

// Import key from base64 string
export async function importKey(keyString) {
  const keyData = Uint8Array.from(atob(keyString), c => c.charCodeAt(0));
  return await crypto.subtle.importKey(
    'raw',
    keyData,
    { name: 'AES-GCM', length: 256 },
    false, // not extractable after import
    ['encrypt', 'decrypt']
  );
}

// Generate a random IV (Initialization Vector)
function generateIV() {
  return crypto.getRandomValues(new Uint8Array(12));
}

// Encrypt a message
export async function encryptMessage(plaintext, key) {
  const iv = generateIV();
  const encoder = new TextEncoder();
  const data = encoder.encode(plaintext);
  
  const encryptedData = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv: iv },
    key,
    data
  );
  
  // Combine IV and encrypted data
  const combined = new Uint8Array(iv.length + encryptedData.byteLength);
  combined.set(iv);
  combined.set(new Uint8Array(encryptedData), iv.length);
  
  // Return as base64
  return btoa(String.fromCharCode(...combined));
}

// Decrypt a message
export async function decryptMessage(ciphertext, key) {
  try {
    // Decode from base64
    const combined = Uint8Array.from(atob(ciphertext), c => c.charCodeAt(0));
    
    // Extract IV and encrypted data
    const iv = combined.slice(0, 12);
    const encryptedData = combined.slice(12);
    
    const decryptedData = await crypto.subtle.decrypt(
      { name: 'AES-GCM', iv: iv },
      key,
      encryptedData
    );
    
    const decoder = new TextDecoder();
    return decoder.decode(decryptedData);
  } catch (error) {
    console.error('Decryption failed:', error);
    return null;
  }
}

// Generate a room key from a passphrase (for key derivation)
export async function deriveKeyFromPassphrase(passphrase, salt) {
  const encoder = new TextEncoder();
  const passphraseKey = await crypto.subtle.importKey(
    'raw',
    encoder.encode(passphrase),
    'PBKDF2',
    false,
    ['deriveBits', 'deriveKey']
  );
  
  const derivedKey = await crypto.subtle.deriveKey(
    {
      name: 'PBKDF2',
      salt: encoder.encode(salt),
      iterations: 100000,
      hash: 'SHA-256'
    },
    passphraseKey,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt', 'decrypt']
  );
  
  return derivedKey;
}

// Store room key in sessionStorage (not accessible after tab close, reduces XSS exposure)
export function storeRoomKey(roomId, keyString) {
  const keys = JSON.parse(sessionStorage.getItem('gcn_room_keys') || '{}');
  keys[roomId] = keyString;
  sessionStorage.setItem('gcn_room_keys', JSON.stringify(keys));
}

// Retrieve room key from sessionStorage
export function getRoomKeyString(roomId) {
  const keys = JSON.parse(sessionStorage.getItem('gcn_room_keys') || '{}');
  return keys[roomId];
}

// Check if message is encrypted (starts with encrypted marker)
export function isEncrypted(content) {
  if (!content) return false;
  // Encrypted messages are base64 and typically longer
  try {
    const decoded = atob(content);
    return decoded.length > 12; // At least IV size
  } catch {
    return false;
  }
}

// Encryption status indicator
export const ENCRYPTION_STATUS = {
  ENCRYPTED: 'encrypted',
  UNENCRYPTED: 'unencrypted',
  FAILED: 'failed'
};

// Initialize encryption for a war room
export async function initializeRoomEncryption(roomId) {
  let keyString = getRoomKeyString(roomId);
  
  if (!keyString) {
    // Generate new key for this room
    const key = await generateRoomKey();
    keyString = await exportKey(key);
    storeRoomKey(roomId, keyString);
    return { key, isNew: true, keyString };
  }
  
  // Import existing key
  const key = await importKey(keyString);
  return { key, isNew: false, keyString };
}

// Create an encryption hook for React components
export function createEncryptionContext() {
  let roomKeys = {};
  
  return {
    async getKey(roomId) {
      if (!roomKeys[roomId]) {
        const { key } = await initializeRoomEncryption(roomId);
        roomKeys[roomId] = key;
      }
      return roomKeys[roomId];
    },
    
    async encrypt(roomId, message) {
      const key = await this.getKey(roomId);
      return await encryptMessage(message, key);
    },
    
    async decrypt(roomId, encryptedMessage) {
      const key = await this.getKey(roomId);
      return await decryptMessage(encryptedMessage, key);
    },
    
    clearKeys() {
      roomKeys = {};
    }
  };
}

export default {
  generateRoomKey,
  exportKey,
  importKey,
  encryptMessage,
  decryptMessage,
  deriveKeyFromPassphrase,
  storeRoomKey,
  getRoomKeyString,
  isEncrypted,
  initializeRoomEncryption,
  createEncryptionContext,
  ENCRYPTION_STATUS
};
