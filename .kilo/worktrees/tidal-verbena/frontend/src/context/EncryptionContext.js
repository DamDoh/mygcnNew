import React, { createContext, useContext, useCallback, useRef } from 'react';
import {
  importKey,
  encryptMessage,
  decryptMessage,
  ENCRYPTION_STATUS
} from '../lib/encryption';

const EncryptionContext = createContext(null);

export const useEncryption = () => {
  const context = useContext(EncryptionContext);
  if (!context) {
    throw new Error('useEncryption must be used within an EncryptionProvider');
  }
  return context;
};

export const EncryptionProvider = ({ children }) => {
  const keysRef = useRef({});
  const keyStringsRef = useRef({});
  const initializingRef = useRef({});

  // Set the room key from server response
  const setRoomKey = useCallback(async (roomId, keyString) => {
    if (!keyString) return null;
    
    // Store the key string
    keyStringsRef.current[roomId] = keyString;
    
    // Import and cache the crypto key
    try {
      // Convert URL-safe base64 to standard base64
      const standardBase64 = keyString.replace(/-/g, '+').replace(/_/g, '/');
      const key = await importKey(standardBase64);
      keysRef.current[roomId] = key;
      return key;
    } catch (error) {
      console.error('Failed to import room key:', error);
      return null;
    }
  }, []);

  // Get the encryption key for a room (must be set first via setRoomKey)
  const getKey = useCallback(async (roomId) => {
    // Return cached key if available
    if (keysRef.current[roomId]) {
      return keysRef.current[roomId];
    }

    // If we have the key string but not the imported key, import it
    if (keyStringsRef.current[roomId]) {
      return await setRoomKey(roomId, keyStringsRef.current[roomId]);
    }

    console.warn('No encryption key available for room:', roomId);
    return null;
  }, [setRoomKey]);

  // Encrypt a message for a specific room
  const encrypt = useCallback(async (roomId, plaintext) => {
    try {
      const key = await getKey(roomId);
      if (!key) {
        return { success: false, error: 'No encryption key available' };
      }
      const encrypted = await encryptMessage(plaintext, key);
      return { success: true, data: encrypted };
    } catch (error) {
      console.error('Encryption error:', error);
      return { success: false, error: error.message };
    }
  }, [getKey]);

  // Decrypt a message from a specific room
  const decrypt = useCallback(async (roomId, ciphertext) => {
    try {
      const key = await getKey(roomId);
      if (!key) {
        return { success: false, error: 'No encryption key available' };
      }
      
      const decrypted = await decryptMessage(ciphertext, key);
      
      if (decrypted === null) {
        return { success: false, error: 'Decryption failed' };
      }
      
      return { success: true, data: decrypted, wasEncrypted: true };
    } catch (error) {
      console.error('Decryption error:', error);
      return { success: false, error: error.message };
    }
  }, [getKey]);

  // Decrypt multiple messages at once
  const decryptMessages = useCallback(async (roomId, messages) => {
    const key = await getKey(roomId);
    
    if (!key) {
      // Return messages as-is if no key available
      return messages.map(msg => ({
        ...msg,
        encrypted: msg.encrypted === true,
        decryptionFailed: msg.encrypted === true
      }));
    }
    
    const decrypted = await Promise.all(
      messages.map(async (msg) => {
        if (!msg.content) return msg;
        
        try {
          // Use the encrypted flag from the message object (set by backend)
          if (msg.encrypted === true) {
            const plaintext = await decryptMessage(msg.content, key);
            return {
              ...msg,
              content: plaintext || '[Unable to decrypt]',
              encrypted: true,
              decryptionFailed: plaintext === null
            };
          }
          return { ...msg, encrypted: false };
        } catch (error) {
          return {
            ...msg,
            content: '[Unable to decrypt]',
            encrypted: true,
            decryptionFailed: true
          };
        }
      })
    );
    
    return decrypted;
  }, [getKey]);

  // Check if room has encryption key set
  const hasKey = useCallback((roomId) => {
    return !!keysRef.current[roomId] || !!keyStringsRef.current[roomId];
  }, []);

  // Get encryption status for a room
  const getStatus = useCallback((roomId) => {
    if (keysRef.current[roomId]) {
      return ENCRYPTION_STATUS.ENCRYPTED;
    }
    return ENCRYPTION_STATUS.UNENCRYPTED;
  }, []);

  // Clear all cached keys (on logout)
  const clearKeys = useCallback(() => {
    keysRef.current = {};
    keyStringsRef.current = {};
  }, []);

  const value = {
    setRoomKey,
    encrypt,
    decrypt,
    decryptMessages,
    getKey,
    hasKey,
    getStatus,
    clearKeys
  };

  return (
    <EncryptionContext.Provider value={value}>
      {children}
    </EncryptionContext.Provider>
  );
};

export default EncryptionProvider;
