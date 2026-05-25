import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { SectorSelector } from '../common/SectorBadge';
import { LanguageSelector } from '../common/LanguageSelector';
import { toast } from 'sonner';
import api from '../../lib/api';
import { 
  EnvelopeSimple, 
  Lock, 
  User, 
  ArrowRight, 
  ArrowLeft,
  MapPin,
  Briefcase,
  GoogleLogo,
  FacebookLogo,
  Phone,
  Key,
  CaretDown,
  Globe,
  Question,
  Fingerprint,
  House
} from '@phosphor-icons/react';
import { CountrySelector, PhoneCountrySelector } from '../common/CountrySelector';
import { GoogleOAuthProvider, GoogleLogin } from '@react-oauth/google';
import { AppleSignInButton } from '../common/AppleSignInButton';

// REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
const GOOGLE_CLIENT_ID = '364024727872-6a1qk3aoh9q83eli39khq8j5dgasjn1h.apps.googleusercontent.com';
const APPLE_CLIENT_ID = process.env.REACT_APP_APPLE_CLIENT_ID;

// Facebook Login Handler
const handleFacebookLogin = async () => {
  // Check if Facebook SDK is loaded
  if (!window.FB) {
    toast.error(t('toast.facebook_sdk_not_loaded'));
    return null;
  }
  
  return new Promise((resolve, reject) => {
    window.FB.login((response) => {
      if (response.authResponse) {
        resolve(response.authResponse);
      } else {
        reject(new Error('Facebook login cancelled'));
      }
    }, { scope: 'public_profile,email' });
  });
};

// Social login divider component
const SocialDivider = ({ text = "Or" }) => (
  <div className="relative my-6">
    <div className="absolute inset-0 flex items-center">
      <div className="w-full border-t border-slate-200" />
    </div>
    <div className="relative flex justify-center text-sm">
      <span className="px-4 bg-[var(--gcn-bg-base)] text-slate-500">{text}</span>
    </div>
  </div>
);

// Google Sign-In Button - Uses @react-oauth/google library for native Google consent screen
const GoogleSignInButton = ({ onSuccess, className = '' }) => {
  const { t } = useTranslation();
  return (
    <div className={`flex items-center justify-center ${className}`} data-testid="google-signin-btn">
      <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
        <GoogleLogin
          onSuccess={(credentialResponse) => {
            if (onSuccess) onSuccess(credentialResponse.credential);
          }}
          onError={() => {
            toast.error(t('auth.googleLoginFailed', { defaultValue: 'Google login failed' }));
          }}
          shape="circle"
          type="icon"
          size="large"
        />
      </GoogleOAuthProvider>
    </div>
  );
};

// Facebook Sign-In Button (circular icon only)
const FacebookSignInButton = ({ onClick, loading, className = '' }) => {
  const { t } = useTranslation();
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={loading}
      className={`flex items-center justify-center p-4 border-2 border-slate-200 rounded-full bg-white hover:bg-slate-50 hover:border-slate-300 transition-all duration-200 disabled:opacity-50 ${className}`}
      data-testid="facebook-signin-btn"
      title={t('auth.continueWithFacebook')}
    >
      <FacebookLogo size={28} weight="fill" className="text-[#1877F2]" />
    </button>
  );
};

// Country Code Selector - Uses comprehensive PhoneCountrySelector
const CountryCodeSelector = ({ value, onChange }) => {
  // Use the reusable PhoneCountrySelector component
  return (
    <PhoneCountrySelector value={value} onChange={onChange} />
  );
};

export const LoginPage = () => {
  const navigate = useNavigate();
  const { login, loginWithUserData } = useAuth();
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [facebookLoading, setFacebookLoading] = useState(false);
  const [loginMethod, setLoginMethod] = useState('phone'); // 'phone' | 'email' | 'passkey'
  const [countryCode, setCountryCode] = useState('+65');
  const [formData, setFormData] = useState({
    phone: '',
    email: '',
    password: ''
  });
  const [passkeySupported, setPasskeySupported] = useState(false);
  const [facebookReady, setFacebookReady] = useState(false);

  useEffect(() => {
    // Check if WebAuthn is supported
    setPasskeySupported(
      window.PublicKeyCredential !== undefined &&
      typeof window.PublicKeyCredential === 'function'
    );
    
    // Load Facebook SDK
    loadFacebookSDK();
  }, []);
  
  const loadFacebookSDK = () => {
    // Check if already loaded
    if (window.FB) {
      setFacebookReady(true);
      return;
    }

    // Load the SDK asynchronously
    window.fbAsyncInit = function() {
      window.FB.init({
        appId: process.env.REACT_APP_FACEBOOK_APP_ID || '1234567890', // Placeholder - needs real App ID
        cookie: true,
        xfbml: true,
        version: 'v18.0'
      });
      setFacebookReady(true);
    };

    // Load SDK script
    (function(d, s, id) {
      var js, fjs = d.getElementsByTagName(s)[0];
      if (d.getElementById(id)) return;
      js = d.createElement(s); js.id = id;
      js.src = "https://connect.facebook.net/en_US/sdk.js";
      fjs.parentNode.insertBefore(js, fjs);
    }(document, 'script', 'facebook-jssdk'));
  };

  const onFacebookLogin = async () => {
    if (!facebookReady) {
      toast.error(t('auth.facebookSdkNotLoaded'));
      return;
    }
    
    setFacebookLoading(true);
    
    try {
      const authResponse = await handleFacebookLogin();
      
      if (authResponse && authResponse.accessToken) {
        // Send token to backend for verification
        const response = await api.post('/auth/facebook/callback', {
          access_token: authResponse.accessToken,
          user_id: authResponse.userID
        });
        
        // Update AuthContext with user data
        const userData = response.data?.user || response.data;
        loginWithUserData(userData);
        toast.success(t('auth.welcomeToast'));
        navigate('/feed');
      }
    } catch (error) {
      console.error('Facebook login error:', error);
      if (error.message === 'Facebook login cancelled') {
        toast.info(t('auth.facebookLoginCancelled'));
      } else {
        toast.error(error.response?.data?.detail || t(t('toast.auth_facebookloginfailed')));
      }
    } finally {
      setFacebookLoading(false);
    }
  };

  // Direct Google OAuth handler - sends credential to our backend
  const onGoogleSuccess = async (credential) => {
    setLoading(true);
    try {
      const response = await api.post('/auth/google', { credential });
      const userData = response.data?.user || response.data;
      loginWithUserData(userData);
      toast.success(t('auth.welcomeToast'));
      navigate('/feed');
    } catch (error) {
      toast.error(error.response?.data?.detail || t('auth.googleLoginFailed', { defaultValue: 'Google login failed' }));
    } finally {
      setLoading(false);
    }
  };

  // Apple OAuth handler - AppleSignInButton already calls the backend; we just consume the result.
  const handleAppleSuccess = (result) => {
    try {
      const userData = result?.data?.user || result?.user || result?.data || result;
      if (userData) {
        loginWithUserData(userData);
        toast.success(t('auth.welcomeToast'));
        navigate('/feed');
      }
    } catch (error) {
      console.error('Apple login success handler error:', error);
    }
  };

  const handlePhoneLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      const response = await api.post('/auth/phone/login', {
        phone: countryCode + formData.phone,
        password: formData.password
      });

      // Update AuthContext with user data from response
      const userData = response.data?.user || response.data;
      loginWithUserData(userData);
      toast.success(t('auth.welcomeToast'));
      navigate('/feed');
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.invalid_credentials'));
    } finally {
      setLoading(false);
    }
  };

  const handleEmailLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      await login(formData.email, formData.password);
      toast.success(t('auth.welcomeToast'));
      navigate('/feed');
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.invalid_credentials'));
    } finally {
      setLoading(false);
    }
  };

  const handlePasskeyLogin = async () => {
    setLoading(true);
    
    try {
      // Start passkey authentication
      const startResponse = await api.post('/auth/passkey/login/start');
      const options = startResponse.data;
      
      // Prepare WebAuthn options
      const publicKeyCredentialRequestOptions = {
        challenge: Uint8Array.from(atob(options.challenge.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)),
        timeout: options.timeout,
        rpId: window.location.hostname,
        allowCredentials: options.allowCredentials.map(cred => ({
          type: cred.type,
          id: Uint8Array.from(atob(cred.id.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0))
        })),
        userVerification: options.userVerification
      };
      
      // Get credential from authenticator
      const credential = await navigator.credentials.get({
        publicKey: publicKeyCredentialRequestOptions
      });
      
      if (!credential) {
        throw new Error('No credential received');
      }
      
      // Convert credential to base64 for transport
      const credentialId = btoa(String.fromCharCode(...new Uint8Array(credential.rawId)));
      const authenticatorData = btoa(String.fromCharCode(...new Uint8Array(credential.response.authenticatorData)));
      const clientDataJSON = btoa(String.fromCharCode(...new Uint8Array(credential.response.clientDataJSON)));
      const signature = btoa(String.fromCharCode(...new Uint8Array(credential.response.signature)));
      
      // Finish authentication
      const finishResponse = await api.post('/auth/passkey/login/finish', {
        credential_id: credentialId,
        authenticator_data: authenticatorData,
        client_data_json: clientDataJSON,
        signature: signature
      });
      
      // Backend sets httpOnly cookie, no token to store
      toast.success(t('auth.welcomeToast'));
      navigate('/feed');
    } catch (error) {
      console.error('Passkey login error:', error);
      if (error.name === 'NotAllowedError') {
        toast.error(t('auth.passkeyCancelled'));
      } else if (error.name === 'SecurityError') {
        toast.error(t('auth.passkeySecurityError'));
      } else {
        toast.error(error.response?.data?.detail || t(t('toast.auth_passkeyfailed')));
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex" data-testid="login-page">
      {/* Left Panel - Branding */}
      <div 
        className="hidden lg:flex lg:w-1/2 relative items-center justify-center p-12"
        style={{
          backgroundImage: 'url(https://images.unsplash.com/photo-1713930517076-18a9fd284cfb?w=1200&q=80)',
          backgroundSize: 'cover',
          backgroundPosition: 'center'
        }}
      >
        <div className="absolute inset-0 bg-[var(--gcn-brand-primary)]/90" />
        <div className="relative z-10 max-w-lg">
          <Link to="/" className="flex items-center gap-3 mb-12">
            <div className="w-12 h-12 bg-white rounded flex items-center justify-center">
              <span className="text-[var(--gcn-brand-primary)] font-bold text-2xl font-serif">G</span>
            </div>
            <span className="text-2xl font-semibold text-white">GCN</span>
          </Link>
          <h1 className="text-4xl font-serif font-bold text-white leading-tight">
            {t('auth.welcomeBackGlobal').split(',')[0]},<br />
            <span className="text-[var(--gcn-gold-accent)]">{t('auth.welcomeBackGlobal').split(',')[1] || 'Global Leader'}</span>
          </h1>
          <p className="mt-4 text-white/70 text-lg">
            {t('auth.continueJourney')}
          </p>
        </div>
      </div>

      {/* Right Panel - Form */}
      <div className="flex-1 flex flex-col justify-between p-8 bg-[var(--gcn-bg-base)]">
        <div className="flex-1 flex items-center justify-center">
          <div className="w-full max-w-md">
            <Link to="/" className="lg:hidden flex items-center gap-2 mb-8">
              <ArrowLeft size={20} />
              <span className="text-sm text-slate-600">{t('auth.backToHome')}</span>
            </Link>
            
            <h2 className="text-3xl font-serif font-bold text-slate-900">{t('auth.welcomeBack')}</h2>
            <p className="mt-2 text-slate-600">
              {t('auth.noAccount')}{' '}
              <Link to="/register" className="font-semibold text-[var(--gcn-brand-primary)] hover:underline" data-testid="login-register-link">
                {t('auth.signUp')}
              </Link>
            </p>
            
            {/* Phone Login Form (Default) */}
            {loginMethod === 'phone' && (
              <form onSubmit={handlePhoneLogin} className="mt-8 space-y-5">
                <div className="flex gap-2">
                  <div>
                    <Label className="text-xs text-slate-500">{t('auth.dialCode')}</Label>
                    <CountryCodeSelector 
                      value={countryCode} 
                      onChange={setCountryCode} 
                    />
                  </div>
                  <div className="flex-1">
                    <Label className="text-xs text-slate-500">{t('auth.mobileNumber')}</Label>
                    <Input
                      type="tel"
                      placeholder={t('auth.enterYourNumber')}
                      className="h-[50px] rounded-xl border-2"
                      value={formData.phone}
                      onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                      required
                      data-testid="login-phone"
                    />
                  </div>
                </div>
                
                <div>
                  <Label className="text-xs text-slate-500">{t('auth.password')}</Label>
                  <div className="relative">
                    <Lock size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      type="password"
                      placeholder={t('auth.enterYourPassword')}
                      className="pl-10 h-[50px] rounded-xl border-2"
                      value={formData.password}
                      onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                      required
                      data-testid="login-password"
                    />
                  </div>
                </div>
                
                <Button 
                  type="submit" 
                  className="w-full h-[50px] rounded-full bg-emerald-500 hover:bg-emerald-600 text-white font-semibold text-lg"
                  disabled={loading}
                  data-testid="login-submit"
                >
                  <Key size={20} className="mr-2" />
                  {loading ? t('auth.loggingIn') : t('auth.login')}
                </Button>
              </form>
            )}
            
            {/* Email Login Form */}
            {loginMethod === 'email' && (
              <form onSubmit={handleEmailLogin} className="mt-8 space-y-5">
                <div>
                  <Label className="text-xs text-slate-500">{t('auth.emailAddress')}</Label>
                  <div className="relative">
                    <EnvelopeSimple size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      type="email"
                      placeholder={t('auth.emailPlaceholder')}
                      className="pl-10 h-[50px] rounded-xl border-2"
                      value={formData.email}
                      onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                      required
                      data-testid="login-email"
                    />
                  </div>
                </div>
                
                <div>
                  <Label className="text-xs text-slate-500">{t('auth.password')}</Label>
                  <div className="relative">
                    <Lock size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      type="password"
                      placeholder={t('auth.enterYourPassword')}
                      className="pl-10 h-[50px] rounded-xl border-2"
                      value={formData.password}
                      onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                      required
                      data-testid="login-password-email"
                    />
                  </div>
                </div>
                
                <Button 
                  type="submit" 
                  className="w-full h-[50px] rounded-full bg-emerald-500 hover:bg-emerald-600 text-white font-semibold text-lg"
                  disabled={loading}
                  data-testid="login-submit-email"
                >
                  <Key size={20} className="mr-2" />
                  {loading ? t('auth.loggingIn') : t('auth.login')}
                </Button>
              </form>
            )}

            <SocialDivider />
            
            {/* Social Login Icons - Facebook, Google, and Apple */}
            <div className="flex justify-center gap-4 mb-6">
              <FacebookSignInButton onClick={onFacebookLogin} loading={facebookLoading} />
              <GoogleSignInButton onSuccess={onGoogleSuccess} />
              <AppleSignInButton 
                className="w-full" 
                onSuccess={handleAppleSuccess}
                onError={() => {}} 
              />
            </div>
            
            {/* Alternative Login Methods */}
            <div className="space-y-3">
              {loginMethod !== 'email' && (
                <button
                  type="button"
                  onClick={() => setLoginMethod('email')}
                  className="w-full flex items-center justify-center gap-3 h-[50px] border-2 border-slate-300 rounded-full hover:bg-slate-50 transition-colors text-slate-700 font-medium"
                  data-testid="login-with-email-btn"
                >
                  <EnvelopeSimple size={20} />
                  {t('auth.logInWithEmail')}
                </button>
              )}
              
              {loginMethod !== 'phone' && (
                <button
                  type="button"
                  onClick={() => setLoginMethod('phone')}
                  className="w-full flex items-center justify-center gap-3 h-[50px] border-2 border-slate-300 rounded-full hover:bg-slate-50 transition-colors text-slate-700 font-medium"
                  data-testid="login-with-phone-btn"
                >
                  <Phone size={20} />
                  {t('auth.logInWithPhone')}
                </button>
              )}
              
              {passkeySupported && (
                <button
                  type="button"
                  onClick={handlePasskeyLogin}
                  disabled={loading}
                  className="w-full flex items-center justify-center gap-3 h-[50px] border-2 border-slate-300 rounded-full hover:bg-slate-50 transition-colors text-slate-700 font-medium disabled:opacity-50"
                  data-testid="login-with-passkey-btn"
                >
                  <Fingerprint size={20} />
                  {loading ? t('auth.authenticating') : t('auth.logInWithPasskey')}
                </button>
              )}
            </div>
            
            {/* Terms */}
            <p className="mt-6 text-center text-xs text-slate-500">
              {t('auth.termsAgreement')}<br />
              GCN{' '}
              <Link to="/terms" className="text-[var(--gcn-brand-primary)] hover:underline">{t('auth.termsOfUse')}</Link>
              {' '}{t('common.and')}{' '}
              <Link to="/privacy" className="text-[var(--gcn-brand-primary)] hover:underline">{t('auth.privacyPolicy')}</Link>.
            </p>
            
            <div className="text-center mt-4">
              <Link 
                to="/forgot-password" 
                className="text-sm text-[var(--gcn-brand-primary)] hover:underline"
                data-testid="forgot-password-link"
              >
                {t('auth.forgotPassword')}
              </Link>
            </div>
          </div>
        </div>
        
        {/* Footer Links */}
        <div className="flex items-center justify-center gap-6 mt-8 pt-4 border-t border-slate-100">
          <div className="relative">
            <LanguageSelector />
          </div>
          <Link 
            to="/help" 
            className="flex items-center gap-2 text-sm text-[var(--gcn-brand-primary)] hover:underline"
          >
            <Question size={18} />
            {t('auth.getHelp')}
          </Link>
        </div>
      </div>
    </div>
  );
};

export const RegisterPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { register } = useAuth();
  const [loading, setLoading] = useState(false);
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    full_name: '',
    sector: '',
    headline: '',
    // International fields
    country: '',
    country_iso: '',
    city: '',
    state_province: '',
    postal_code: '',
    address_line1: '',
    address_line2: '',
    // Phone
    phone: '',
    phone_country_code: '+1'
  });

  // Update form field handler
  const updateFormData = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  // Direct Google OAuth handler for registration
  const onGoogleSuccess = async (credential) => {
    setLoading(true);
    try {
      const response = await api.post('/auth/google', { credential });
      const userData = response.data?.user || response.data;
      loginWithUserData(userData);
      toast.success(t('auth.welcomeToast'));
      navigate('/feed');
    } catch (error) {
      toast.error(error.response?.data?.detail || t('auth.googleLoginFailed', { defaultValue: 'Google login failed' }));
    } finally {
      setLoading(false);
    }
  };

  // Apple OAuth handler for registration
  const handleAppleSuccess = (result) => {
    try {
      const userData = result?.data?.user || result?.user || result?.data || result;
      if (userData) {
        loginWithUserData(userData);
        toast.success(t('auth.welcomeToast'));
        navigate('/feed');
      }
    } catch (error) {
      console.error('Apple signup success handler error:', error);
    }
  };

  const handleNext = (e) => {
    e.preventDefault();
    if (step === 1 && formData.email && formData.password && formData.full_name) {
      setStep(2);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.sector) {
      toast.error(t('toast.please_select_your_sector'));
      return;
    }
    
    setLoading(true);
    try {
      await register(formData);
      toast.success(t('toast.welcomeGcn'));
      navigate('/onboarding');
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.registration_failed'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex" data-testid="register-page">
      {/* Left Panel */}
      <div 
        className="hidden lg:flex lg:w-1/2 relative items-center justify-center p-12"
        style={{
          backgroundImage: 'url(https://images.unsplash.com/photo-1713930517076-18a9fd284cfb?w=1200&q=80)',
          backgroundSize: 'cover',
          backgroundPosition: 'center'
        }}
      >
        <div className="absolute inset-0 bg-[var(--gcn-brand-primary)]/90" />
        <div className="relative z-10 max-w-lg">
          <Link to="/" className="flex items-center gap-3 mb-12">
            <div className="w-12 h-12 bg-white rounded flex items-center justify-center">
              <span className="text-[var(--gcn-brand-primary)] font-bold text-2xl font-serif">G</span>
            </div>
            <span className="text-2xl font-semibold text-white">GCN</span>
          </Link>
          <h1 className="text-4xl font-serif font-bold text-white leading-tight">
            Join the<br />
            <span className="text-[var(--gcn-gold-accent)]">Global Council</span>
          </h1>
          <p className="mt-4 text-white/70 text-lg">
            Apply for membership and connect with world leaders working to solve humanity's greatest challenges.
          </p>
          
          {/* Progress */}
          <div className="mt-12 flex items-center gap-4">
            <div className={`w-10 h-10 rounded-full flex items-center justify-center font-mono font-bold ${
              step >= 1 ? 'bg-[var(--gcn-gold-accent)] text-slate-900' : 'bg-white/20 text-white'
            }`}>1</div>
            <div className={`flex-1 h-0.5 ${step >= 2 ? 'bg-[var(--gcn-gold-accent)]' : 'bg-white/20'}`} />
            <div className={`w-10 h-10 rounded-full flex items-center justify-center font-mono font-bold ${
              step >= 2 ? 'bg-[var(--gcn-gold-accent)] text-slate-900' : 'bg-white/20 text-white'
            }`}>2</div>
          </div>
        <div className="mt-2 flex justify-between text-xs text-white/50">
            <span>{t('forms.account')}</span>
            <span>{t('forms.sector')}</span>
          </div>
        </div>
      </div>

      {/* Right Panel - Form */}
      <div className="flex-1 flex items-center justify-center p-8 bg-[var(--gcn-bg-base)] overflow-auto">
        <div className="w-full max-w-md">
          <Link to="/" className="lg:hidden flex items-center gap-2 mb-8">
            <ArrowLeft size={20} />
            <span className="text-sm text-slate-600">Back to home</span>
          </Link>

          {step === 1 ? (
            <>
              <h2 className="text-3xl font-serif font-bold text-slate-900">Create Account</h2>
              <p className="mt-2 text-slate-600">Join the global council of leaders</p>
              
              {/* Google & Apple Sign Up */}
              <div className="mt-6 space-y-3">
                <GoogleSignInButton onSuccess={onGoogleSuccess} />
                <AppleSignInButton 
                  className="w-full" 
                  onSuccess={handleAppleSuccess}
                  onError={() => {}} 
                />
                <p className="text-xs text-center text-slate-500">
                  Quick sign-up with your Google or Apple account
                </p>
              </div>
              
              <SocialDivider />
              
              <form onSubmit={handleNext} className="space-y-5">
                <div>
                  <Label htmlFor="full_name">{t('forms.fullName')}</Label>
                  <div className="mt-1.5 relative">
                    <User size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      id="full_name"
                      placeholder={t('auth.yourFullName')}
                      className="pl-10"
                      value={formData.full_name}
                      onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                      required
                      data-testid="register-name"
                    />
                  </div>
                </div>
                
                <div>
                  <Label htmlFor="email">{t('forms.email')}</Label>
                  <div className="mt-1.5 relative">
                    <EnvelopeSimple size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      id="email"
                      type="email"
                      placeholder={t('auth.emailPlaceholder')}
                      className="pl-10"
                      value={formData.email}
                      onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                      required
                      data-testid="register-email"
                    />
                  </div>
                </div>
                
                <div>
                  <Label htmlFor="password">{t('forms.password')}</Label>
                  <div className="mt-1.5 relative">
                    <Lock size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      id="password"
                      type="password"
                      placeholder={t('auth.createStrongPassword')}
                      className="pl-10"
                      value={formData.password}
                      onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                      required
                      minLength={6}
                      data-testid="register-password"
                    />
                  </div>
                </div>
                
                <Button 
                  type="submit"
                  className="w-full btn-primary py-3"
                  data-testid="register-next"
                >
                  Continue
                  <ArrowRight size={20} className="ml-2" />
                </Button>
              </form>
            </>
          ) : (
            <>
              <button 
                onClick={() => setStep(1)}
                className="flex items-center gap-2 text-sm text-slate-600 hover:text-slate-900 mb-6"
              >
                <ArrowLeft size={16} />
                Back
              </button>
              
              <h2 className="text-3xl font-serif font-bold text-slate-900">Select Your Sector</h2>
              <p className="mt-2 text-slate-600">Choose the primary sphere where you make impact</p>
              
              <form onSubmit={handleSubmit} className="mt-8 space-y-6">
                <SectorSelector
                  value={formData.sector}
                  onChange={(sector) => setFormData({ ...formData, sector })}
                />
                
                <div>
                  <Label htmlFor="headline">{t('forms.headline')}</Label>
                  <div className="mt-1.5 relative">
                    <Briefcase size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      id="headline"
                      placeholder={t('auth.headlinePlaceholder')}
                      className="pl-10"
                      value={formData.headline}
                      onChange={(e) => setFormData({ ...formData, headline: e.target.value })}
                      data-testid="register-headline"
                    />
                  </div>
                </div>
                
                {/* Phone Number - International format */}
                <div>
                  <Label className="text-xs text-slate-500">{t('auth.mobileNumber')} ({t('auth.optional')})</Label>
                  <div className="flex gap-2 mt-1.5">
                    <PhoneCountrySelector
                      value={formData.phone_country_code}
                      onChange={(code) => setFormData({ ...formData, phone_country_code: code })}
                    />
                    <Input
                      type="tel"
                      placeholder={t('auth.phonePlaceholder')}
                      className="flex-1"
                      value={formData.phone}
                      onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                      data-testid="register-phone"
                    />
                  </div>
                </div>
                
                {/* Country Selection - Dropdown */}
                <div>
                  <Label className="text-xs text-slate-500">{t('forms.country')}</Label>
                  <div className="mt-1.5">
                    <CountrySelector
                      value={formData.country_iso}
                      onChange={(iso, countryData) => {
                        setFormData({ 
                          ...formData, 
                          country_iso: iso,
                          country: countryData?.country || '' 
                        });
                      }}
                      placeholder={t('auth.selectCountry')}
                    />
                  </div>
                </div>
                
                {/* City and State/Province */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="city">{t('forms.city')}</Label>
                    <Input
                      id="city"
                      placeholder={t('auth.cityPlaceholder')}
                      className="mt-1.5"
                      value={formData.city}
                      onChange={(e) => setFormData({ ...formData, city: e.target.value })}
                      data-testid="register-city"
                    />
                  </div>
                  <div>
                    <Label htmlFor="state_province">{t('forms.stateProvince')}</Label>
                    <Input
                      id="state_province"
                      placeholder={t('auth.statePlaceholder')}
                      className="mt-1.5"
                      value={formData.state_province}
                      onChange={(e) => setFormData({ ...formData, state_province: e.target.value })}
                      data-testid="register-state"
                    />
                  </div>
                </div>
                
                {/* Address Fields */}
                <div>
                  <Label htmlFor="address_line1">{t('forms.streetAddress')}</Label>
                  <div className="mt-1.5 relative">
                    <House size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      id="address_line1"
                      placeholder={t('auth.addressPlaceholder')}
                      className="pl-10"
                      value={formData.address_line1}
                      onChange={(e) => setFormData({ ...formData, address_line1: e.target.value })}
                    />
                  </div>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="address_line2">{t('forms.addressLine2')}</Label>
                    <Input
                      id="address_line2"
                      placeholder={t('auth.addressLine2Placeholder')}
                      className="mt-1.5"
                      value={formData.address_line2}
                      onChange={(e) => setFormData({ ...formData, address_line2: e.target.value })}
                    />
                  </div>
                  <div>
                    <Label htmlFor="postal_code">{t('forms.postalCode')}</Label>
                    <Input
                      id="postal_code"
                      placeholder={t('auth.postalCodePlaceholder')}
                      className="mt-1.5"
                      value={formData.postal_code}
                      onChange={(e) => setFormData({ ...formData, postal_code: e.target.value })}
                      data-testid="register-postal"
                    />
                  </div>
                </div>
                
                <Button 
                  type="submit"
                  className="w-full btn-gold py-3"
                  disabled={loading || !formData.sector}
                  data-testid="register-submit"
                >
                  {loading ? 'Creating Account...' : 'Complete Registration'}
                  {!loading && <ArrowRight size={20} className="ml-2" />}
                </Button>
              </form>
            </>
          )}
          
          <p className="mt-8 text-center text-slate-600">
            Already a member?{' '}
            <Link to="/login" className="font-semibold text-[var(--gcn-brand-primary)] hover:underline" data-testid="register-login-link">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};


// OAuth Callback Handler
export const AuthCallback = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { t } = useTranslation();
  const { loginWithUserData } = useAuth();
  const hasProcessed = useRef(false);

  useEffect(() => {
    // Prevent double processing in StrictMode
    if (hasProcessed.current) return;
    hasProcessed.current = true;

    const processOAuthCallback = async () => {
      try {
        // Extract session_id from URL hash
        const hash = location.hash;
        const sessionIdMatch = hash.match(/session_id=([^&]+)/);
        
        if (!sessionIdMatch) {
          toast.error(t('toast.authFailed'));
          navigate('/login');
          return;
        }

        const sessionId = sessionIdMatch[1];

        // Exchange session_id for user data via backend
        const response = await api.post('/auth/oauth/callback', { session_id: sessionId });
        
        if (response.data.user) {
          // Check if user needs to complete profile (new OAuth user)
          if (response.data.needs_profile_completion) {
            loginWithUserData(response.data.user);
            navigate('/complete-profile', { state: { user: response.data.user } });
          } else {
            // Existing user - go to feed
            loginWithUserData(response.data.user);
            toast.success(`Welcome back, ${response.data.user.full_name}!`);
            navigate('/feed');
          }
        }
      } catch (error) {
        console.error('OAuth callback error:', error);
        toast.error(error.response?.data?.detail || t('toast.authentication_failed'));
        navigate('/login');
      }
    };

    processOAuthCallback();
  }, [location, navigate, loginWithUserData]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--gcn-bg-base)]">
      <div className="text-center">
        <div className="w-16 h-16 border-4 border-amber-400/30 border-t-amber-400 rounded-full animate-spin mx-auto" />
        <p className="mt-4 text-slate-600">Completing sign in...</p>
      </div>
    </div>
  );
};

// Google OAuth Callback Handler - handles Google's OAuth redirect with code parameter
export const GoogleOAuthCallback = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { t } = useTranslation();
  const { loginWithUserData } = useAuth();
  const hasProcessed = useRef(false);

  useEffect(() => {
    // Prevent double processing in StrictMode
    if (hasProcessed.current) return;
    hasProcessed.current = true;

    const processGoogleOAuthCallback = async () => {
      try {
        // Extract code from URL query parameters
        const searchParams = new URLSearchParams(location.search);
        const code = searchParams.get("code");
        
        if (!code) {
          toast.error(t("toast.authFailed"));
          navigate("/login");
          return;
        }

        // Exchange code for user data via backend
        const response = await api.post("/auth/google/callback", { code });
        
        if (response.data.user) {
          // Check if user needs to complete profile (new OAuth user)
          if (response.data.needs_profile_completion) {
            loginWithUserData(response.data.user);
            navigate("/complete-profile", { state: { user: response.data.user } });
          } else {
            // Existing user - go to feed
            loginWithUserData(response.data.user);
            toast.success(`Welcome back, ${response.data.user.full_name}!`);
            navigate("/feed");
          }
        }
      } catch (error) {
        console.error("Google OAuth callback error:", error);
        toast.error(error.response?.data?.detail || t("toast.authentication_failed"));
        navigate("/login");
      }
    };

    processGoogleOAuthCallback();
  }, [location, navigate, loginWithUserData]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--gcn-bg-base)]">
      <div className="text-center">
        <div className="w-16 h-16 border-4 border-[#4285F4]/30 border-t-[#4285F4] rounded-full animate-spin mx-auto" />
        <p className="mt-4 text-slate-600">Completing Google sign in...</p>
      </div>
    </div>
  );
};

// Complete Profile for OAuth users
export const CompleteProfilePage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const { user, updateUser } = useAuth();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    sector: '',
    headline: '',
    country: '',
    city: ''
  });

  const currentUser = location.state?.user || user;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.sector) {
      toast.error(t('toast.please_select_your_sector'));
      return;
    }
    
    setLoading(true);
    try {
      const response = await api.put('/auth/complete-profile', formData);
      updateUser(response.data.user);
      toast.success(t('toast.profileComplete'));
      navigate('/onboarding');
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_complete_profile'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-8 bg-[var(--gcn-bg-base)]">
      <div className="w-full max-w-lg">
        <div className="text-center mb-8">
          <div className="w-16 h-16 bg-gradient-to-br from-[var(--gcn-brand-primary)] to-[var(--gcn-gold-accent)] rounded-2xl flex items-center justify-center mx-auto mb-4">
            <span className="text-white font-bold text-2xl font-serif">G</span>
          </div>
          <h1 className="text-3xl font-serif font-bold text-slate-900">
            Welcome, {currentUser?.full_name?.split(' ')[0]}!
          </h1>
          <p className="mt-2 text-slate-600">Let's complete your GCN profile</p>
        </div>

        <div className="bg-white rounded-2xl shadow-xl p-8">
          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <Label className="text-base font-semibold">Select Your Sector</Label>
              <p className="text-sm text-slate-500 mb-3">Choose the primary sphere where you make impact</p>
              <SectorSelector
                value={formData.sector}
                onChange={(sector) => setFormData({ ...formData, sector })}
              />
            </div>
            
            <div>
              <Label htmlFor="headline">{t('forms.headline')}</Label>
              <div className="mt-1.5 relative">
                <Briefcase size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                <Input
                  id="headline"
                  placeholder={t('auth.headlinePlaceholder')}
                  className="pl-10"
                  value={formData.headline}
                  onChange={(e) => setFormData({ ...formData, headline: e.target.value })}
                />
              </div>
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="country">{t('forms.country')}</Label>
                <div className="mt-1.5 relative">
                  <MapPin size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                  <Input
                    id="country"
                    placeholder={t('auth.countryPlaceholder')}
                    className="pl-10"
                    value={formData.country}
                    onChange={(e) => setFormData({ ...formData, country: e.target.value })}
                  />
                </div>
              </div>
              <div>
                <Label htmlFor="city">{t('forms.city')}</Label>
                <Input
                  id="city"
                  placeholder={t('auth.cityPlaceholder')}
                  className="mt-1.5"
                  value={formData.city}
                  onChange={(e) => setFormData({ ...formData, city: e.target.value })}
                />
              </div>
            </div>
            
            <Button 
              type="submit"
              className="w-full btn-gold py-3"
              disabled={loading || !formData.sector}
            >
              {loading ? 'Saving...' : 'Complete Profile'}
              {!loading && <ArrowRight size={20} className="ml-2" />}
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
};

// Forgot Password Page
export const ForgotPasswordPage = () => {
  const { t } = useTranslation();
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [sent, setSent] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      await api.post('/auth/forgot-password', { email });
      setSent(true);
      toast.success(t('toast.passwordResetSent'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_send_reset_email'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-8 bg-[var(--gcn-bg-base)]">
      <div className="w-full max-w-md">
        <Link to="/login" className="flex items-center gap-2 mb-8 text-slate-600 hover:text-slate-900">
          <ArrowLeft size={20} />
          <span className="text-sm">{t('auth.backToLogin')}</span>
        </Link>
        
        <h2 className="text-3xl font-serif font-bold text-slate-900">Reset Password</h2>
        
        {sent ? (
          <div className="mt-6 p-6 bg-emerald-50 border border-emerald-200 rounded-xl">
            <div className="flex items-center gap-3 text-emerald-700">
              <EnvelopeSimple size={24} weight="duotone" />
              <div>
                <p className="font-semibold">Check your email</p>
                <p className="text-sm mt-1">We've sent password reset instructions to {email}</p>
              </div>
            </div>
            <Link 
              to="/login" 
              className="mt-4 inline-block text-sm text-[var(--gcn-brand-primary)] hover:underline"
            >
              Return to sign in
            </Link>
          </div>
        ) : (
          <>
            <p className="mt-2 text-slate-600">
              Enter your email address and we'll send you instructions to reset your password.
            </p>
            
            <form onSubmit={handleSubmit} className="mt-8 space-y-5">
              <div>
                <Label htmlFor="email">{t('auth.emailAddress')}</Label>
                <div className="mt-1.5 relative">
                  <EnvelopeSimple size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                  <Input
                    id="email"
                    type="email"
                    placeholder={t('auth.emailPlaceholder')}
                    className="pl-10"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    data-testid="forgot-email"
                  />
                </div>
              </div>
              
              <Button 
                type="submit" 
                className="w-full btn-primary py-3"
                disabled={loading}
                data-testid="forgot-submit"
              >
                {loading ? 'Sending...' : 'Send Reset Instructions'}
                {!loading && <ArrowRight size={20} className="ml-2" />}
              </Button>
            </form>
            
            <p className="mt-6 text-center text-sm text-slate-500">
              Remember your password?{' '}
              <Link to="/login" className="text-[var(--gcn-brand-primary)] hover:underline">
                Sign in
              </Link>
            </p>
          </>
        )}
      </div>
    </div>
  );
};
