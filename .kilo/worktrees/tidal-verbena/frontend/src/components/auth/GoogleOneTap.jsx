import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { GoogleOAuthProvider, useGoogleOneTapLogin } from '@react-oauth/google';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import { authAPI } from '../../lib/api';

const GOOGLE_CLIENT_ID =
  process.env.REACT_APP_GOOGLE_CLIENT_ID ||
  '364024727872-6a1qk3aoh9q83eli39khq8j5dgasjn1h.apps.googleusercontent.com';

// Inner component that actually invokes the One-Tap hook.
// Must be rendered INSIDE GoogleOAuthProvider.
const OneTapInner = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { loginWithUserData } = useAuth();

  useGoogleOneTapLogin({
    onSuccess: async (credentialResponse) => {
      try {
        const response = await authAPI.googleDirect(credentialResponse.credential);
        const userData = response.data?.user || response.data;
        loginWithUserData(userData);
        toast.success(t('auth.welcomeToast', { defaultValue: 'Welcome back!' }));
        navigate('/feed');
      } catch (error) {
        // Silent failure — user can still use the login form
        console.warn('Google One-Tap login failed', error);
      }
    },
    onError: () => {
      // Silent — One-Tap auto-retries and user can fallback to login button
    },
    cancel_on_tap_outside: false,
    auto_select: false,
  });

  return null;
};

/**
 * Google One-Tap prompt shown on the landing page for returning Google users.
 * Renders nothing visible — the Google iframe (FedCM / gsi) floats itself at
 * the top-right of the page. Disabled when user is already logged in.
 */
const GoogleOneTap = () => {
  const { isLoggedIn, loading } = useAuth();

  if (loading || isLoggedIn) return null;

  return (
    <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
      <OneTapInner />
    </GoogleOAuthProvider>
  );
};

export default GoogleOneTap;
