import React, { useState, useEffect, Suspense, lazy } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { Navigation } from '../common/Navigation';
import TwoFactorSetup from '../common/TwoFactorSetup';
import { toast } from 'sonner';
import {
  ArrowLeft,
  PencilSimple,
  Lock,
  Shield,
  Bell,
  PaintBrush,
  Translate,
  DeviceMobile
} from '@phosphor-icons/react';

// Lazy-load tab panels
const ProfileTabPanel = lazy(() => import('./settings_tabs/ProfileTabPanel'));
const PrivacyTabPanel = lazy(() => import('./settings_tabs/PrivacyTabPanel'));
const SecurityTabPanel = lazy(() => import('./settings_tabs/SecurityTabPanel'));
const NotificationsTabPanel = lazy(() => import('./settings_tabs/NotificationsTabPanel'));
const AppearanceTabPanel = lazy(() => import('./settings_tabs/AppearanceTabPanel'));
const LanguageTabPanel = lazy(() => import('./settings_tabs/LanguageTabPanel'));
const AppTabPanel = lazy(() => import('./settings_tabs/AppTabPanel'));

const SettingsPage = () => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { user } = useAuth();

  const [activeTab, setActiveTab] = useState('profile');
  const [showTwoFactorSetup, setShowTwoFactorSetup] = useState(false);
  const [twoFactorEnabled, setTwoFactorEnabled] = useState(false);

  // Lifted state for profile panel
  const [formData, setFormData] = useState({
    full_name: '',
    headline: '',
    bio: '',
    sector: '',
    country: '',
    city: '',
    linkedin_url: '',
    website_url: '',
    avatar_url: '',
    cover_url: '',
    organization: '',
    position: '',
    expertise: [],
    languages: [],
    education: '',
    achievements: ''
  });

  // Populate formData from user
  useEffect(() => {
    if (user) {
      setFormData({
        full_name: user.full_name || '',
        headline: user.headline || '',
        bio: user.bio || '',
        sector: user.sector || '',
        country: user.country || '',
        city: user.city || '',
        linkedin_url: user.linkedin_url || '',
        website_url: user.website_url || '',
        avatar_url: user.avatar_url || '',
        cover_url: user.cover_url || '',
        organization: user.organization || '',
        position: user.position || '',
        expertise: user.expertise || [],
        languages: user.languages || [],
        education: user.education || '',
        achievements: user.achievements || ''
      });
    }
  }, [user]);

  // Fetch 2FA status on mount
  useEffect(() => {
    if (user?.two_factor_enabled) {
      setTwoFactorEnabled(true);
    }
  }, [user]);

  // Early return for 2FA modal
  if (showTwoFactorSetup) {
    return (
      <TwoFactorSetup
        onClose={() => setShowTwoFactorSetup(false)}
        onSuccess={() => {
          setTwoFactorEnabled(true);
          setShowTwoFactorSetup(false);
          toast.success(t('twoFactor.enabledSuccess'));
        }}
      />
    );
  }

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="settings-page">
      <Navigation />

      <main className="max-w-4xl mx-auto px-2 sm:px-4 py-4 sm:py-6 md:py-8 pb-24 sm:pb-8">
        {/* Back Button */}
        <button
          onClick={() => navigate(-1)}
          className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-4 sm:mb-6 px-2 py-1 -ml-2 rounded-md"
          data-testid="settings-back-btn"
        >
          <ArrowLeft size={18} />
          <span className="text-sm">{t('common.back')}</span>
        </button>

        <div className="gcn-card overflow-hidden">
          {/* Tabs - Mobile: compact icon+label scrollable; Desktop: full width */}
          <div className="relative">
            <div
              className="flex overflow-x-auto border-b border-slate-100 scrollbar-hide"
              data-testid="settings-tabs"
              role="tablist"
              aria-orientation="horizontal"
            >
              {[
                { id: 'profile', icon: PencilSimple, label: t('settings.editProfile') },
                { id: 'privacy', icon: Lock, label: t('settings.privacy') },
                { id: 'security', icon: Shield, label: t('settings.security') },
                { id: 'notifications', icon: Bell, label: t('settings.notifications') },
                { id: 'appearance', icon: PaintBrush, label: t('settings.appearance') },
                { id: 'language', icon: Translate, label: t('settings.language') },
                { id: 'app', icon: DeviceMobile, label: t('settings.app') }
              ].map(tab => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  className={`flex items-center gap-1.5 sm:gap-2 px-3 sm:px-6 py-2.5 sm:py-4 text-xs sm:text-sm font-medium whitespace-nowrap transition-colors flex-shrink-0 ${
                    activeTab === tab.id
                      ? 'text-[var(--gcn-brand-primary)] border-b-2 border-[var(--gcn-brand-primary)]'
                      : 'text-slate-500 hover:text-slate-700'
                  }`}
                  data-testid={`settings-tab-${tab.id}`}
                >
                  <tab.icon size={16} className="flex-shrink-0 sm:w-[18px] sm:h-[18px]" />
                  <span>{tab.label}</span>
                </button>
              ))}
            </div>
            {/* Right-edge fade hint on mobile to indicate more tabs */}
            <div
              aria-hidden="true"
              className="pointer-events-none absolute top-0 right-0 h-full w-8 bg-gradient-to-l from-white to-transparent sm:hidden"
            />
          </div>

          {/* Lazy-loaded tab panels */}
          <Suspense fallback={
            <div className="p-6 flex items-center justify-center">
              <div className="w-8 h-8 border-2 border-slate-200 border-t-[var(--gcn-brand-primary)] rounded-full animate-spin" />
            </div>
          }>
            {activeTab === 'profile' && (
              <ProfileTabPanel
                formData={formData}
                setFormData={setFormData}
              />
            )}
            {activeTab === 'privacy' && <PrivacyTabPanel />}
            {activeTab === 'security' && (
              <SecurityTabPanel
                twoFactorEnabled={twoFactorEnabled}
                onOpenTwoFactorSetup={() => setShowTwoFactorSetup(true)}
              />
            )}
            {activeTab === 'notifications' && <NotificationsTabPanel />}
            {activeTab === 'appearance' && <AppearanceTabPanel />}
            {activeTab === 'language' && <LanguageTabPanel />}
            {activeTab === 'app' && <AppTabPanel />}
          </Suspense>
        </div>
      </main>
    </div>
  );
};

export default SettingsPage;
