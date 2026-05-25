import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { messagesAPI } from '../lib/api';

const VAPID_PUBLIC_KEY = process.env.REACT_APP_VAPID_PUBLIC_KEY;

export const usePushNotifications = () => {
  const { user } = useAuth();
  const [supported, setSupported] = useState(false);
  const [permission, setPermission] = useState('default');
  const [subscribed, setSubscribed] = useState(false);
  const [subscription, setSubscription] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Check if push notifications are supported
  useEffect(() => {
    const isSupported = 'serviceWorker' in navigator && 'PushManager' in window;
    setSupported(isSupported);
  }, []);

  // Get current permission status
  useEffect(() => {
    if (!supported) return;
    
    const checkPermission = async () => {
      if ('Notification' in window) {
        setPermission(Notification.permission);
      }
    };
    
    checkPermission();
  }, [supported]);

  // Check subscription status on mount and when user changes
  useEffect(() => {
    if (!supported || !user) return;
    
    checkSubscription();
  }, [supported, user]);

  const checkSubscription = async () => {
    try {
      if (!('serviceWorker' in navigator)) return;
      
      const registration = await navigator.serviceWorker.ready;
      const sub = await registration.pushManager.getSubscription();
      
      if (sub) {
        setSubscription(sub);
        setSubscribed(true);
      } else {
        setSubscribed(false);
      }
    } catch (err) {
      console.error('Error checking subscription:', err);
    }
  };

  const requestPermission = useCallback(async () => {
    if (!('Notification' in window)) {
      setError('Push notifications not supported in this browser');
      return false;
    }

    try {
      const result = await Notification.requestPermission();
      setPermission(result);
      
      if (result === 'granted') {
        return true;
      } else {
        setError('Push notification permission denied');
        return false;
      }
    } catch (err) {
      setError('Error requesting permission');
      return false;
    }
  }, []);

  const subscribe = useCallback(async () => {
    if (!supported) {
      setError('Push notifications not supported');
      return false;
    }

    if (permission !== 'granted') {
      setError('Notification permission not granted');
      return false;
    }

    setLoading(true);
    setError(null);

    try {
      // Register service worker
      const registration = await navigator.serviceWorker.register('/sw.js');
      
      // Get VAPID public key
      if (!VAPID_PUBLIC_KEY) {
        throw new Error('VAPID public key not configured');
      }

      // Convert base64 to Uint8Array
      const vapidKey = base64UrlToUint8Array(VAPID_PUBLIC_KEY);

      // Subscribe to push
      const sub = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: vapidKey
      });

      // Save subscription to server
      await messagesAPI.subscribePush({
        endpoint: sub.endpoint,
        keys: {
          p256dh: base64Encode(sub.getKey('p256dh')),
          auth: base64Encode(sub.getKey('auth'))
        }
      });

      setSubscription(sub);
      setSubscribed(true);
      setLoading(false);
      return true;

    } catch (err) {
      console.error('Subscription error:', err);
      setError(err.message || 'Failed to subscribe to push notifications');
      setLoading(false);
      return false;
    }
  }, [supported, permission]);

  const unsubscribe = useCallback(async () => {
    if (!subscription) return;

    try {
      await subscription.unsubscribe();
      await messagesAPI.unsubscribePush();
      setSubscription(null);
      setSubscribed(false);
    } catch (err) {
      setError('Failed to unsubscribe');
    }
  }, [subscription]);

  return {
    supported,
    permission,
    subscribed,
    subscription,
    loading,
    error,
    requestPermission,
    subscribe,
    unsubscribe
  };
};

// Helper: base64url to Uint8Array
function base64UrlToUint8Array(base64Url) {
  const padding = '='.repeat((4 - base64Url.length % 4) % 4);
  const base64 = (base64Url + padding)
    .replace(/-/g, '+')
    .replace(/_/g, '/');
  
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  
  return outputArray;
}

// Helper: Uint8Array to base64
function base64Encode(buffer) {
  let binary = '';
  const bytes = new Uint8Array(buffer);
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return window.btoa(binary);
}
