import React, { useState, useEffect, Suspense, lazy } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useAuth } from "../../context/AuthContext";
import { Navigation } from "../common/Navigation";
import TwoFactorSetup from "../common/TwoFactorSetup";
import { toast } from "sonner";
import {
  ArrowLeft,
  PencilSimple,
  Lock,
  Shield,
  Bell,
  PaintBrush,
  Translate,
  DeviceMobile,
} from "@phosphor-icons/react";

// Lazy-load tab panels
const ProfileTabPanel = lazy(() => import("./settings_tabs/ProfileTabPanel"));
const PrivacyTabPanel = lazy(() => import("./settings_tabs/PrivacyTabPanel"));
const SecurityTabPanel = lazy(() => import("./settings_tabs/SecurityTabPanel"));
const NotificationsTabPanel = lazy(
  () => import("./settings_tabs/NotificationsTabPanel"),
);
const AppearanceTabPanel = lazy(
  () => import("./settings_tabs/AppearanceTabPanel"),
);
const LanguageTabPanel = lazy(() => import("./settings_tabs/LanguageTabPanel"));
const AppTabPanel = lazy(() => import("./settings_tabs/AppTabPanel"));

const VALID_TABS = [
  "profile",
  "privacy",
  "security",
  "notifications",
  "appearance",
  "language",
  "app",
];

const SettingsPage = () => {
  const navigate = useNavigate();
  const { tab: tabParam } = useParams();
  const { t } = useTranslation();
  const { user } = useAuth();

  const initialTab = VALID_TABS.includes(tabParam) ? tabParam : "profile";
  const [activeTab, setActiveTab] = useState(initialTab);
  const [showTwoFactorSetup, setShowTwoFactorSetup] = useState(false);
  const [twoFactorEnabled, setTwoFactorEnabled] = useState(false);

  // Keep activeTab in sync when URL changes (back/forward, deep link)
  useEffect(() => {
    if (tabParam && VALID_TABS.includes(tabParam) && tabParam !== activeTab) {
      setActiveTab(tabParam);
    } else if (!tabParam && activeTab !== "profile") {
      // /settings root → default profile (do not force redirect)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tabParam]);

  const handleTabChange = (tabId) => {
    setActiveTab(tabId);
    // Update URL without adding to history stack repeatedly when switching
    navigate(tabId === "profile" ? "/settings" : `/settings/${tabId}`, {
      replace: false,
    });
  };

  // Lifted state for profile panel
  const [formData, setFormData] = useState({
    full_name: "",
    headline: "",
    bio: "",
    sector: "",
    country: "",
    city: "",
    linkedin_url: "",
    website_url: "",
    avatar_url: "",
    cover_url: "",
    organization: "",
    position: "",
    expertise: [],
    languages: [],
    education: "",
    achievements: "",
  });

  // Populate formData from user
  useEffect(() => {
    if (user) {
      setFormData({
        full_name: user.full_name || "",
        headline: user.headline || "",
        bio: user.bio || "",
        sector: user.sector || "",
        country: user.country || "",
        city: user.city || "",
        linkedin_url: user.linkedin_url || "",
        website_url: user.website_url || "",
        avatar_url: user.avatar_url || "",
        cover_url: user.cover_url || "",
        organization: user.organization || "",
        position: user.position || "",
        expertise: user.expertise || [],
        languages: user.languages || [],
        education: user.education || "",
        achievements: user.achievements || "",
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
          toast.success(t("twoFactor.enabledSuccess"));
        }}
      />
    );
  }

  return (
    <div
      className="min-h-screen bg-[var(--gcn-bg-base)]"
      data-testid="settings-page"
    >
      <Navigation />

      <main className="min-h-[calc(100vh-48px)] sm:min-h-[calc(100vh-56px)] flex flex-col">
        {/* Back Button */}
        <div className="flex-shrink-0 mx-auto w-full max-w-4xl px-4 sm:px-6 pt-3 sm:pt-4">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 text-slate-600 hover:text-slate-900 px-2 py-1 -ml-2 rounded-md"
            data-testid="settings-back-btn"
          >
            <ArrowLeft size={18} />
            <span className="text-sm">{t("common.back")}</span>
          </button>
        </div>

        {/* Settings Container - Full width, proper scroll */}
        <div className="flex-1 flex flex-col min-h-0 max-w-4xl mx-auto w-full px-2 sm:px-4">
       {/* Tabs - scrollable on mobile */}
       <div className="flex-shrink-0 bg-white border-b border-slate-200">
         <div
           className="flex overflow-x-auto scrollbar-hide -mb-px"
           data-testid="settings-tabs"
           role="tablist"
           aria-orientation="horizontal"
           style={{ scrollSnapType: 'x mandatory', '-webkit-overflow-scrolling': 'touch' }}
         >
               {[
                 {
                   id: "profile",
                   icon: PencilSimple,
                   label: t("settings.editProfile"),
                 },
                 { id: "privacy", icon: Lock, label: t("settings.privacy") },
                 { id: "security", icon: Shield, label: t("settings.security") },
                 {
                   id: "notifications",
                   icon: Bell,
                   label: t("settings.notifications"),
                 },
                 {
                   id: "appearance",
                   icon: PaintBrush,
                   label: t("settings.appearance"),
                 },
                 {
                   id: "language",
                   icon: Translate,
                   label: t("settings.language"),
                 },
                 { id: "app", icon: DeviceMobile, label: t("settings.app") },
               ].map((tab) => (
                 <button
                   key={tab.id}
                   onClick={() => handleTabChange(tab.id)}
                   role="tab"
                   aria-selected={activeTab === tab.id}
                   aria-controls={`tabpanel-${tab.id}`}
                   className={`flex items-center gap-2 px-4 py-3 text-sm font-medium whitespace-nowrap transition-colors text-center border-b-2 ${
                     activeTab === tab.id
                       ? "text-[var(--gcn-brand-primary)] border-[var(--gcn-brand-primary)]"
                       : "text-slate-500 hover:text-slate-700 border-transparent"
                   }`}
                   data-testid={`settings-tab-${tab.id}`}
                 >
                   <tab.icon
                     size={20}
                     className="flex-shrink-0"
                   />
                   <span className="hidden sm:inline">{tab.label}</span>
                 </button>
               ))}
            </div>
          </div>

          {/* Lazy-loaded tab panels - scrollable content */}
          <div className="flex-1 min-h-0 overflow-y-auto overflow-x-hidden overscroll-contain">
            <Suspense
              fallback={
                <div className="p-4 sm:p-6 flex items-center justify-center min-h-[200px]">
                  <div className="w-8 h-8 border-2 border-slate-200 border-t-[var(--gcn-brand-primary)] rounded-full animate-spin" />
                </div>
              }
            >
              {activeTab === "profile" && (
                <ProfileTabPanel
                  formData={formData}
                  setFormData={setFormData}
                />
              )}
              {activeTab === "privacy" && <PrivacyTabPanel />}
              {activeTab === "security" && (
                <SecurityTabPanel
                  twoFactorEnabled={twoFactorEnabled}
                  onOpenTwoFactorSetup={() => setShowTwoFactorSetup(true)}
                />
              )}
              {activeTab === "notifications" && <NotificationsTabPanel />}
              {activeTab === "appearance" && <AppearanceTabPanel />}
              {activeTab === "language" && <LanguageTabPanel />}
              {activeTab === "app" && <AppTabPanel />}
            </Suspense>
          </div>
        </div>
      </main>
    </div>
  );
};

export default SettingsPage;
