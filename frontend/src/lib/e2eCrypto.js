/**
 * E2E Encryption Utilities for GCN
 * Uses Web Crypto API for true zero-knowledge encryption
 * Private keys NEVER leave the client device
 */

const DB_NAME = 'gcn_crypto_db';
const DB_VERSION = 1;
const STORE_NAME = 'keys';

// IndexedDB helpers for secure key storage
function openDB() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, DB_VERSION);
    
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
    
    request.onupgradeneeded = (event) => {
      const db = event.target.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'id' });
      }
    };
  });
}

async function storeKey(id, keyData) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    const store = tx.objectStore(STORE_NAME);
    const request = store.put({ id, ...keyData, storedAt: new Date().toISOString() });
    request.onsuccess = () => resolve();
    request.onerror = () => reject(request.error);
  });
}

async function getKey(id) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readonly');
    const store = tx.objectStore(STORE_NAME);
    const request = store.get(id);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function deleteKey(id) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    const store = tx.objectStore(STORE_NAME);
    const request = store.delete(id);
    request.onsuccess = () => resolve();
    request.onerror = () => reject(request.error);
  });
}

async function getAllKeys() {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readonly');
    const store = tx.objectStore(STORE_NAME);
    const request = store.getAll();
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

/**
 * Generate ECDH key pair for E2E encryption
 * Uses P-384 curve for strong security
 */
export async function generateKeyPair() {
  try {
    // Generate ECDH key pair
    const keyPair = await window.crypto.subtle.generateKey(
      {
        name: 'ECDH',
        namedCurve: 'P-384'
      },
      true, // extractable
      ['deriveKey', 'deriveBits']
    );

    // Export keys to JWK format
    const publicKeyJwk = await window.crypto.subtle.exportKey('jwk', keyPair.publicKey);
    const privateKeyJwk = await window.crypto.subtle.exportKey('jwk', keyPair.privateKey);

    // Generate a unique key ID
    const keyId = crypto.randomUUID();

    return {
      keyId,
      publicKey: publicKeyJwk,
      privateKey: privateKeyJwk,
      algorithm: 'ECDH',
      curve: 'P-384',
      createdAt: new Date().toISOString()
    };
  } catch (error) {
    console.error('Failed to generate key pair:', error);
    throw new Error('Key generation failed. Please ensure your browser supports Web Crypto API.');
  }
}

/**
 * Store private key securely in IndexedDB
 * NEVER send private key to server
 */
export async function storePrivateKey(userId, keyId, privateKeyJwk) {
  try {
    await storeKey(`private_${userId}`, {
      keyId,
      privateKey: privateKeyJwk,
      userId
    });
    return true;
  } catch (error) {
    console.error('Failed to store private key:', error);
    throw new Error('Failed to store private key securely.');
  }
}

/**
 * Get stored private key from IndexedDB
 */
export async function getPrivateKey(userId) {
  try {
    const data = await getKey(`private_${userId}`);
    return data?.privateKey || null;
  } catch (error) {
    console.error('Failed to retrieve private key:', error);
    return null;
  }
}

/**
 * Delete private key from IndexedDB (key revocation)
 */
export async function deletePrivateKey(userId) {
  try {
    await deleteKey(`private_${userId}`);
    return true;
  } catch (error) {
    console.error('Failed to delete private key:', error);
    return false;
  }
}

/**
 * Check if user has stored private key
 */
export async function hasPrivateKey(userId) {
  const key = await getPrivateKey(userId);
  return key !== null;
}

/**
 * Derive shared secret from own private key and recipient's public key
 * Used for encrypting messages
 */
export async function deriveSharedSecret(privateKeyJwk, publicKeyJwk) {
  try {
    // Import keys
    const privateKey = await window.crypto.subtle.importKey(
      'jwk',
      privateKeyJwk,
      { name: 'ECDH', namedCurve: 'P-384' },
      false,
      ['deriveBits']
    );

    const publicKey = await window.crypto.subtle.importKey(
      'jwk',
      publicKeyJwk,
      { name: 'ECDH', namedCurve: 'P-384' },
      false,
      []
    );

    // Derive shared bits
    const sharedBits = await window.crypto.subtle.deriveBits(
      { name: 'ECDH', public: publicKey },
      privateKey,
      256
    );

    // Derive AES key from shared bits
    const aesKey = await window.crypto.subtle.importKey(
      'raw',
      sharedBits,
      { name: 'AES-GCM', length: 256 },
      false,
      ['encrypt', 'decrypt']
    );

    return aesKey;
  } catch (error) {
    console.error('Failed to derive shared secret:', error);
    throw new Error('Failed to establish secure channel.');
  }
}

/**
 * Encrypt message using AES-GCM with derived shared secret
 */
export async function encryptMessage(message, aesKey) {
  try {
    const encoder = new TextEncoder();
    const data = encoder.encode(message);
    
    // Generate random IV
    const iv = window.crypto.getRandomValues(new Uint8Array(12));
    
    // Encrypt
    const ciphertext = await window.crypto.subtle.encrypt(
      { name: 'AES-GCM', iv },
      aesKey,
      data
    );

    // Combine IV and ciphertext
    const combined = new Uint8Array(iv.length + ciphertext.byteLength);
    combined.set(iv);
    combined.set(new Uint8Array(ciphertext), iv.length);

    // Return as base64
    return btoa(String.fromCharCode(...combined));
  } catch (error) {
    console.error('Encryption failed:', error);
    throw new Error('Failed to encrypt message.');
  }
}

/**
 * Decrypt message using AES-GCM with derived shared secret
 */
export async function decryptMessage(encryptedBase64, aesKey) {
  try {
    // Decode base64
    const combined = new Uint8Array(
      atob(encryptedBase64).split('').map(c => c.charCodeAt(0))
    );

    // Extract IV and ciphertext
    const iv = combined.slice(0, 12);
    const ciphertext = combined.slice(12);

    // Decrypt
    const decrypted = await window.crypto.subtle.decrypt(
      { name: 'AES-GCM', iv },
      aesKey,
      ciphertext
    );

    const decoder = new TextDecoder();
    return decoder.decode(decrypted);
  } catch (error) {
    console.error('Decryption failed:', error);
    throw new Error('Failed to decrypt message.');
  }
}

/**
 * Get all stored key info (without private keys)
 */
export async function getStoredKeyInfo() {
  try {
    const allKeys = await getAllKeys();
    return allKeys.map(k => ({
      id: k.id,
      keyId: k.keyId,
      userId: k.userId,
      storedAt: k.storedAt,
      hasPrivateKey: !!k.privateKey
    }));
  } catch (error) {
    console.error('Failed to get key info:', error);
    return [];
  }
}

export default {
  generateKeyPair,
  storePrivateKey,
  getPrivateKey,
  deletePrivateKey,
  hasPrivateKey,
  deriveSharedSecret,
  encryptMessage,
  decryptMessage,
  getStoredKeyInfo
};
