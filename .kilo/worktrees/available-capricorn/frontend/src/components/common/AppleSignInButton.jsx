import React, { useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import api from '../../lib/api';

// Apple OAuth configuration
const APPLE_CLIENT_ID = process.env.REACT_APP_APPLE_CLIENT_ID;

// Load Apple JS SDK
const loadAppleSDK = () => {
  return new Promise((resolve) => {
    if (window.AppleID) {
      resolve();
      return;
    }
    const script = document.createElement('script');
    script.src = 'https://appleid.cdn-apple.com/appleauth/static/jsapi/appleid/1/en_US/appleid.auth.js';
    script.onload = resolve;
    document.head.appendChild(script);
  });
};

// Initialize Apple Sign In
const initAppleAuth = () => {
  if (!APPLE_CLIENT_ID || window.AppleID) return;
  
  window.AppleID.init({
    clientId: APPLE_CLIENT_ID,
    scope: 'name email',
    redirectURI: `${window.location.origin}/auth/apple/callback`,
    usePopup: true,
  });
};

export const AppleSignInButton = ({ onSuccess, onError, className = '' }) => {
  const { t } = useTranslation();

  const handleAppleSignIn = useCallback(async () => {
    try {
      await loadAppleSDK();
      initAppleAuth();

      // Perform Apple Sign In
      const response = await window.AppleID.signIn();
      
      // Apple returns identityToken (JWT) and user info
      const { identityToken, user } = response;
      
      if (!identityToken) {
        throw new Error('No identity token received from Apple');
      }

      // Send to backend
      const result = await api.appleOAuth(identityToken, user);
      
      if (onSuccess) {
        onSuccess(result);
      }
    } catch (error) {
      console.error('Apple sign in error:', error);
      toast.error(error.response?.data?.detail || t('auth.appleLoginFailed', { defaultValue: 'Apple login failed' }));
      if (onError) {
        onError(error);
      }
    }
  }, [onSuccess, onError, t]);

  // Don't render if no Apple Client ID configured
  if (!APPLE_CLIENT_ID) {
    return null;
  }

  return (
    <button
      type="button"
      onClick={handleAppleSignIn}
      className={`flex items-center justify-center gap-3 w-full px-4 py-3 bg-black text-white rounded-lg hover:bg-gray-900 transition-colors disabled:opacity-50 ${className}`}
      data-testid="apple-signin-btn"
    >
      <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
        <path d="M17.05 20.28c-.98.95-2.05.8-3.08.35-1.09-.46-2.09-.48-3.24 0-1.44.62-2.2.44-3.06-.35C2.79 15.25 3.51 7.59 9.05 7.31c1.35.07 2.29.74 3.08.8 1.18-.24 2.31-.93 3.57-.84 1.51.12 2.65.72 3.4 1.8-3.12 1.87-2.38 5.98.48 7.13-.57 1.5-1.31 2.99-2.54 4.09zM12.03 7.25c-.15-2.23 1.66-4.07 3.74-4.25.29 2.58-2.34 4.5-3.74 4.25z"/>
      </svg>
      <span className="font-medium">Continue with Apple</span>
    </button>
  );
};

