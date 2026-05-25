/**
 * Service Worker Registration and Management
 */
import logger from './logger';
import { searchAPI } from './api';

// Convert base64 string to Uint8Array for VAPID key
const urlBase64ToUint8Array = (base64String) => {
  const padding = '='.repeat((4 - base64String.length % 4) % 4);
  const base64 = (base64String + padding)
    .replace(/-/g, '+')
    .replace(/_/g, '/');

  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);

  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
};

export const registerServiceWorker = async () => {
  if (!('serviceWorker' in navigator)) {
    logger.pwa('Service workers not supported');
    return null;
  }

  try {
    const registration = await navigator.serviceWorker.register('/sw.js', {
      scope: '/'
    });

    logger.pwa('Service Worker registered:', registration.scope);

    // Handle updates
    registration.addEventListener('updatefound', () => {
      const newWorker = registration.installing;
      
      newWorker.addEventListener('statechange', () => {
        if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
          // New version available
          dispatchUpdateEvent();
        }
      });
    });

    return registration;
  } catch (error) {
    logger.error('Service Worker registration failed:', error);
    return null;
  }
};

export const unregisterServiceWorker = async () => {
  if (!('serviceWorker' in navigator)) {
    return false;
  }

  try {
    const registration = await navigator.serviceWorker.ready;
    const success = await registration.unregister();
    logger.pwa('Service Worker unregistered:', success);
    return success;
  } catch (error) {
    logger.error('Service Worker unregistration failed:', error);
    return false;
  }
};

// Request notification permission
export const requestNotificationPermission = async () => {
  if (!('Notification' in window)) {
    logger.pwa('Notifications not supported');
    return 'unsupported';
  }

  if (Notification.permission === 'granted') {
    return 'granted';
  }

  if (Notification.permission === 'denied') {
    return 'denied';
  }

  const permission = await Notification.requestPermission();
  return permission;
};

// Subscribe to push notifications
export const subscribeToPush = async (vapidPublicKey) => {
  try {
    const registration = await navigator.serviceWorker.ready;
    
    const subscription = await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(vapidPublicKey)
    });

    logger.pwa('Push subscription:', subscription);
    return subscription;
  } catch (error) {
    logger.error('Push subscription failed:', error);
    return null;
  }
};

// Subscribe to push notifications and save to backend
export const subscribeToPushWithBackend = async (vapidPublicKey) => {
  try {
    // First get VAPID public key from backend if not provided
    let publicKey = vapidPublicKey;
    if (!publicKey) {
      // In a real app, fetch from backend
      logger.pwa('VAPID public key not provided');
      return null;
    }

    // Request notification permission
    const permission = await requestNotificationPermission();
    if (permission !== 'granted') {
      logger.pwa('Notification permission denied:', permission);
      return null;
    }

    // Subscribe to push
    const subscription = await subscribeToPush(publicKey);
    if (!subscription) {
      return null;
    }

    // Send subscription to backend
    try {
      await searchAPI.recordInteraction({
        type: 'push_subscription',
        timestamp: new Date().toISOString(),
        data: subscription
      });
      logger.pwa('Push subscription saved to backend');
    } catch (error) {
      logger.error('Failed to save push subscription to backend:', error);
    }

    return subscription;
  } catch (error) {
    logger.error('Push subscription with backend failed:', error);
    return null;
  }
};

// Unsubscribe from push notifications
export const unsubscribeFromPush = async () => {
  try {
    const registration = await navigator.serviceWorker.ready;
    const subscription = await registration.pushManager.getSubscription();
    
    if (subscription) {
      await subscription.unsubscribe();
      logger.pwa('Push subscription unsubscribed');
      
      // Notify backend
      try {
        await searchAPI.recordInteraction({
          type: 'push_unsubscription',
          timestamp: new Date().toISOString()
        });
      } catch (error) {
        logger.error('Failed to notify backend of unsubscription:', error);
      }
      
      return true;
    }
    return false;
  } catch (error) {
    logger.error('Push unsubscription failed:', error);
    return false;
  }
};

// Check if app can be installed
export const canInstallPWA = () => {
  return window.deferredPrompt !== undefined;
};

// Trigger PWA install prompt
export const installPWA = async () => {
  const deferredPrompt = window.deferredPrompt;
  
  if (!deferredPrompt) {
    logger.pwa('Install prompt not available');
    return false;
  }

  deferredPrompt.prompt();
  const { outcome } = await deferredPrompt.userChoice;
  
  logger.pwa('Install prompt outcome:', outcome);
  window.deferredPrompt = null;
  
  return outcome === 'accepted';
};

// Check if running as installed PWA
export const isRunningAsPWA = () => {
  return window.matchMedia('(display-mode: standalone)').matches ||
         window.navigator.standalone === true ||
         document.referrer.includes('android-app://');
};

// Get current service worker state
export const getServiceWorkerState = async () => {
  if (!('serviceWorker' in navigator)) {
    return 'unsupported';
  }

  const registration = await navigator.serviceWorker.getRegistration();
  
  if (!registration) {
    return 'not-registered';
  }

  if (registration.installing) {
    return 'installing';
  }

  if (registration.waiting) {
    return 'waiting';
  }

  if (registration.active) {
    return 'active';
  }

  return 'unknown';
};

// Skip waiting and activate new service worker
export const skipWaiting = async () => {
  const registration = await navigator.serviceWorker.getRegistration();
  
  if (registration?.waiting) {
    registration.waiting.postMessage({ type: 'SKIP_WAITING' });
  }
};

// Send message to service worker
export const sendToServiceWorker = async (message) => {
  const registration = await navigator.serviceWorker.ready;
  registration.active?.postMessage(message);
};

// Cache ticket data via service worker
export const cacheTicketViaSW = async (ticket) => {
  await sendToServiceWorker({
    type: 'CACHE_TICKET',
    ticket
  });
};

// Request background sync (for offline actions)
export const requestBackgroundSync = async (tag = 'sync-offline-actions') => {
  try {
    const registration = await navigator.serviceWorker.ready;
    
    if ('sync' in registration) {
      await registration.sync.register(tag);
      logger.pwa('Background sync registered:', tag);
      return true;
    } else {
      logger.pwa('Background sync not supported');
      return false;
    }
  } catch (error) {
    logger.error('Background sync registration failed:', error);
    return false;
  }
};

// Listen for sync messages from service worker
export const listenForSyncMessages = (callback) => {
  if (!('serviceWorker' in navigator)) return () => {};
  
  const handler = (event) => {
    if (event.data && event.data.type === 'SYNC_OFFLINE_ACTIONS') {
      callback(event.data);
    }
  };
  
  navigator.serviceWorker.addEventListener('message', handler);
  
  return () => {
    navigator.serviceWorker.removeEventListener('message', handler);
  };
};

// Check push notification support
export const isPushSupported = () => {
  return 'serviceWorker' in navigator && 'PushManager' in window;
};

// Get current push subscription
export const getPushSubscription = async () => {
  try {
    const registration = await navigator.serviceWorker.ready;
    return await registration.pushManager.getSubscription();
  } catch (error) {
    logger.error('Failed to get push subscription:', error);
    return null;
  }
};
