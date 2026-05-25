import React, { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import { Toaster } from 'sonner';
import { useTranslation } from 'react-i18next';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { WebSocketProvider } from './context/WebSocketContext';
import { EncryptionProvider } from './context/EncryptionContext';
import { registerServiceWorker } from './lib/pwa';
import { useDynamicBranding } from './hooks/useDynamicBranding';
import QuickTour from './components/common/QuickTour';
import { MobileTopBar } from './components/common/MobileTopBar';
import { MobileBottomTabBar } from './components/common/MobileBottomTabBar';
import AnalyticsService from './lib/analytics';
import './App.css';

// Pages - using lazy loading for heavy 3D/visualization pages
import { lazy, Suspense } from 'react';

// Eager load common pages (auth, feed - critical for initial render)
import LandingPage from './components/pages/LandingPage';
import { LoginPage, RegisterPage, AuthCallback, GoogleOAuthCallback, CompleteProfilePage, ForgotPasswordPage } from './components/pages/AuthPages';
import FeedPage from './components/pages/FeedPage';
import MessagesPage from './components/messages/MessagesPage';
import ModeratorCrisisDashboard from './components/crisis/ModeratorCrisisDashboard';
import EventDetailPage from './components/pages/EventDetailPage';
import EventCreatePage from './components/pages/EventCreatePage';
import EventAttendeesPage from './components/pages/EventAttendeesPage';
import CouncilRoomsPage from './components/pages/CouncilRoomsPage';
import CouncilRoomDetailPage from './components/pages/CouncilRoomDetailPage';
import OnboardingPage from './components/pages/OnboardingPage';
import PulsePage from './components/pages/PulsePage';
import PublicProfilePage from './components/pages/PublicProfilePage';
import ReferralPage from './components/pages/ReferralPage';
import ImpactStoryPage from './components/pages/ImpactStoryPage';
import DigitalBusinessCardPage from './components/pages/DigitalBusinessCardPage';
import AchievementBadgesPage from './components/pages/AchievementBadgesPage';
import ImpactCalendarPage from './components/pages/ImpactCalendarPage';
import OfflineTicketsPage from './components/pages/OfflineTicketsPage';
import DashboardPage from './components/pages/DashboardPage';
import AdminAnalyticsPage from './components/pages/admin/AdminAnalyticsPage';
import AdminPushSchedulerPage from './components/pages/admin/AdminPushSchedulerPage';
import { PolicyAcceptancePage, PolicyViewerPage } from './components/pages/PolicyAcceptancePage';
import PWAInstallPrompt, { PWAUpdateBanner } from './components/common/PWAInstallPrompt';
import { OfflineSyncIndicator } from './components/common/OfflineSyncIndicator';
import { MobileComposeFAB } from './components/common/MobileComposeFAB';
import { CookieConsentBanner } from './components/common/CookieConsentBanner';
import GlobalSearchBar from './components/common/GlobalSearchBar';

// Simple Error Boundary to prevent the whole route from blanking when a single component crashes.
// Self-recovers from stale Service Worker / cache bundles by unregistering SW + clearing caches
// when the user clicks "Reload Page", so users escape the "broken bundle is cached" loop.
class RouteErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, recovering: false };
  }
  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }
  componentDidCatch(error, errorInfo) {
    console.error('RouteErrorBoundary caught:', error, errorInfo);
  }
  handleReload = async () => {
    this.setState({ recovering: true });
    try {
      // Unregister all service workers (frees us from stale cached JS bundles)
      if ('serviceWorker' in navigator) {
        const regs = await navigator.serviceWorker.getRegistrations();
        await Promise.all(regs.map((r) => r.unregister()));
      }
      // Drop all caches the SW may have created
      if ('caches' in window) {
        const keys = await caches.keys();
        await Promise.all(keys.map((k) => caches.delete(k)));
      }
    } catch (e) {
      console.warn('SW/cache cleanup failed (continuing with reload):', e);
    } finally {
      window.location.reload();
    }
  };
  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-[var(--gcn-bg-base)] p-4" role="alert">
          <div className="gcn-card max-w-md w-full text-center p-6">
            <h2 className="text-xl font-semibold text-slate-900 mb-2">Something went wrong</h2>
            <p className="text-slate-500 mb-6 text-sm">
              We hit an unexpected error loading this page. Click reload — we'll clear any stale cache automatically.
            </p>
            <button
              onClick={this.handleReload}
              disabled={this.state.recovering}
              className="btn-primary px-4 py-2 rounded disabled:opacity-50"
              data-testid="route-error-reload-btn"
            >
              {this.state.recovering ? 'Clearing cache…' : 'Reload Page'}
            </button>
            {process.env.NODE_ENV === 'development' && this.state.error && (
              <pre className="text-xs mt-4 text-left bg-slate-50 p-3 rounded overflow-auto max-h-40 text-slate-600">
                {String(this.state.error)}
              </pre>
            )}
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

// Lazy load feature pages for code splitting
const ProfilePage = lazy(() => import('./components/pages/ProfilePage'));
const SettingsPage = lazy(() => import('./components/pages/SettingsPage'));
const SettingsPushNotifications = lazy(() => import('./components/pages/SettingsPushNotifications'));
const NetworkPage = lazy(() => import('./components/pages/NetworkPage'));
const SolutionsPage = lazy(() => import('./components/pages/SolutionsPage'));
const EventsPage = lazy(() => import('./components/pages/EventsPage'));
const SearchPage = lazy(() => import('./components/pages/SearchPage'));
const LeaderboardPage = lazy(() => import('./components/pages/LeaderboardPage'));
const VRChambersPage = lazy(() => import('./components/pages/VRChambersPage'));
const BlockchainCertificatesPage = lazy(() => import('./components/pages/BlockchainCertificatesPage'));
const EmbeddableWidgetsPage = lazy(() => import(/* webpackChunkName: "widgets" */ './components/pages/EmbeddableWidgetsPage').then(m => ({ default: m.default })));
const AdminDashboardPage = lazy(() => import('./components/pages/AdminDashboardPage'));
const RTLTest = lazy(() => import('./components/common/RTLTest'));

// Loading fallback for lazy components
const LazyLoader = () => {
  const { t } = useTranslation();
  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--gcn-bg-base)]">
      <div className="text-center">
        <div className="w-12 h-12 mx-auto bg-[var(--gcn-brand-primary)] rounded flex items-center justify-center mb-4 animate-pulse">
          <span className="text-white font-bold text-xl font-serif">{t('brand.logoText')}</span>
        </div>
        <p className="text-slate-500">Loading...</p>
      </div>
    </div>
  );
};

// Shared loading component for route transitions
const RouteLoading = () => {
  const { t } = useTranslation();
  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--gcn-bg-base)]">
      <div className="text-center">
        <div className="w-12 h-12 mx-auto bg-[var(--gcn-brand-primary)] rounded flex items-center justify-center mb-4">
          <span className="text-white font-bold text-xl font-serif">{t('brand.logoText')}</span>
        </div>
        <p className="text-slate-500">Loading...</p>
      </div>
    </div>
  );
};

// OAuth Callback Handler - checks for session_id in URL hash
const OAuthCallbackRouter = ({ children }) => {
  const location = useLocation();
  
  // Check URL hash for session_id (from OAuth redirect)
  if (location.hash?.includes('session_id=')) {
    return <AuthCallback />;
  }
  
  return children;
};

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const { isLoggedIn, loading } = useAuth();

  if (loading) {
    return <RouteLoading />;
  }

  if (!isLoggedIn) {
    return <Navigate to="/login" replace />;
  }

  return <div className="gcn-app-content">{children}</div>;
};

// Public Route (redirect if logged in)
const PublicRoute = ({ children }) => {
  const { isLoggedIn, loading } = useAuth();

  if (loading) {
    return <RouteLoading />;
  }

  if (isLoggedIn) {
    return <Navigate to="/feed" replace />;
  }

  return children;
};

// App Routes
const AppRoutes = () => {
  return (
    <Routes>
      {/* Public Routes */}
      <Route 
        path="/" 
        element={
          <PublicRoute>
            <LandingPage />
          </PublicRoute>
        } 
      />
      <Route 
        path="/login" 
        element={
          <PublicRoute>
            <LoginPage />
          </PublicRoute>
        } 
      />
      <Route 
        path="/register" 
        element={
          <PublicRoute>
            <RegisterPage />
          </PublicRoute>
        } 
      />
      <Route 
        path="/forgot-password" 
        element={
          <PublicRoute>
            <ForgotPasswordPage />
          </PublicRoute>
        } 
      />
      <Route path="/auth/callback" element={<AuthCallback />} />
      <Route path="/auth/google/callback" element={<GoogleOAuthCallback />} />
      <Route 
        path="/complete-profile" 
        element={
          <ProtectedRoute>
            <CompleteProfilePage />
          </ProtectedRoute>
        } 
      />
      
      {/* Protected Routes */}
      <Route 
        path="/onboarding" 
        element={
          <ProtectedRoute>
            <OnboardingPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/feed" 
        element={
          <ProtectedRoute>
            <FeedPage />
          </ProtectedRoute>
        } 
      />
      
      {/* Feed Post Detail Route - for viewing individual posts from search results */}
      <Route 
        path="/feed/post/:postId" 
        element={
          <ProtectedRoute>
            <FeedPage />
          </ProtectedRoute>
        } 
      />
      
      {/* Public Profile Route (viewable by anyone) */}
     <Route path="/u/:userId" element={<PublicProfilePage />} />
     
     <Route
       path="/dashboard"
       element={
         <ProtectedRoute>
           <DashboardPage />
         </ProtectedRoute>
       }
     />
     
     <Route
       path="/admin/analytics"
       element={
         <ProtectedRoute>
           <AdminAnalyticsPage />
         </ProtectedRoute>
       }
     />
     
     <Route
       path="/admin/push-scheduler"
       element={
         <ProtectedRoute>
           <AdminPushSchedulerPage />
         </ProtectedRoute>
       }
     />
     
     <Route
       path="/profile/:userId"
       element={
         <ProtectedRoute>
           <ProfilePage />
         </ProtectedRoute>
       }
     />
      <Route 
        path="/settings" 
        element={
          <ProtectedRoute>
            <SettingsPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/settings/push-notifications" 
        element={
          <ProtectedRoute>
            <SettingsPushNotifications />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/settings/:tab" 
        element={
          <ProtectedRoute>
            <SettingsPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/network" 
        element={
          <ProtectedRoute>
            <NetworkPage />
          </ProtectedRoute>
        } 
      />
      
      {/* Messages Route */}
      <Route 
        path="/messages" 
        element={
          <ProtectedRoute>
            <MessagesPage />
          </ProtectedRoute>
        } 
      />

      {/* Circles/Groups Route - for viewing individual group from search results */}
      <Route 
        path="/circles/:groupId" 
        element={
          <ProtectedRoute>
            <NetworkPage />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/solutions" 
        element={
          <ProtectedRoute>
            <SolutionsPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/solutions/:solutionId" 
        element={
          <ProtectedRoute>
            <SolutionsPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/solutions/:solutionId/edit" 
        element={
          <ProtectedRoute>
            <SolutionsPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/events" 
        element={
          <ProtectedRoute>
            <EventsPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/events/create" 
        element={
          <ProtectedRoute>
            <EventCreatePage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/events/:eventId" 
        element={
          <ProtectedRoute>
            <EventDetailPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/events/:eventId/success" 
        element={
          <ProtectedRoute>
            <EventDetailPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/events/:eventId/attendees" 
        element={
          <ProtectedRoute>
            <EventAttendeesPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/offline-tickets" 
        element={
          <ProtectedRoute>
            <OfflineTicketsPage />
          </ProtectedRoute>
        } 
      />
      {/* War Rooms merged into Council Rooms — redirect legacy URLs */}
      <Route path="/war-rooms" element={<Navigate to="/council-rooms" replace />} />
      <Route path="/war-rooms/:roomId" element={<Navigate to="/council-rooms" replace />} />
      <Route 
        path="/council-rooms" 
        element={
          <ProtectedRoute>
            <CouncilRoomsPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/council-rooms/:roomId" 
        element={
          <ProtectedRoute>
            <CouncilRoomDetailPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/impact-calendar" 
        element={
          <ProtectedRoute>
            <ImpactCalendarPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/leaderboard" 
        element={
          <ProtectedRoute>
            <Suspense fallback={<LazyLoader />}><LeaderboardPage /></Suspense>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/referrals" 
        element={
          <ProtectedRoute>
            <ReferralPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/impact-story" 
        element={
          <ProtectedRoute>
            <ImpactStoryPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/business-card" 
        element={
          <ProtectedRoute>
            <DigitalBusinessCardPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/achievements" 
        element={
          <ProtectedRoute>
            <AchievementBadgesPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/widgets" 
        element={
          <ProtectedRoute>
            <EmbeddableWidgetsPage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/pulse" 
        element={
          <ProtectedRoute>
            <PulsePage />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/admin" 
        element={
          <ProtectedRoute>
            <Suspense fallback={<LazyLoader />}><AdminDashboardPage /></Suspense>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/moderate/crisis" 
        element={
          <ProtectedRoute>
            <ModeratorCrisisDashboard />
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/gods-eye" 
        element={
          <ProtectedRoute>
            <Suspense fallback={<LazyLoader />}><AdminDashboardPage /></Suspense>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/certificates" 
        element={
          <ProtectedRoute>
            <Suspense fallback={<LazyLoader />}><BlockchainCertificatesPage /></Suspense>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/blockchain" 
        element={
          <ProtectedRoute>
            <Suspense fallback={<LazyLoader />}><BlockchainCertificatesPage /></Suspense>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/vr-chambers" 
        element={
          <ProtectedRoute>
            <Suspense fallback={<LazyLoader />}><VRChambersPage /></Suspense>
          </ProtectedRoute>
        } 
      />
      
      {/* Compliance Routes */}
      <Route 
        path="/accept-policies" 
        element={
          <ProtectedRoute>
            <PolicyAcceptancePage />
          </ProtectedRoute>
        } 
      />
      <Route path="/terms" element={<PolicyViewerPage documentType="terms_of_service" />} />
      <Route path="/privacy" element={<PolicyViewerPage documentType="privacy_policy" />} />
      <Route path="/cookies" element={<PolicyViewerPage documentType="cookie_policy" />} />
      <Route path="/acceptable-use" element={<PolicyViewerPage documentType="acceptable_use" />} />
      
      {/* Search Route */}
      <Route path="/search" element={
        <Suspense fallback={<div className="loading-screen">Loading...</div>}>
          <SearchPage />
        </Suspense>
      } />

      {/* Catch all - redirect to feed if logged in, landing if not */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

// App Content Component (needs to be inside AuthProvider for useTranslation)
const AppContent = () => {
  const { t } = useTranslation();
  useDynamicBranding(); // Dynamically update title and meta tags based on language

  return (
    <div className="app-container">
      <PWAUpdateBanner />
      <QuickTour />
      <MobileTopBar />
      <RouteErrorBoundary>
        <Suspense fallback={<LazyLoader />}>
          <AppRoutes />
        </Suspense>
      </RouteErrorBoundary>
      <MobileBottomTabBar />
      <MobileComposeFAB />
      <OfflineSyncIndicator />
      <PWAInstallPrompt />
      <CookieConsentBanner />
      <Toaster
        position="top-center"
        toastOptions={{
          style: {
            fontFamily: "'Manrope', sans-serif",
          },
          className: 'gcn-toast',
        }}
        mobileOffset={70}
      />
    </div>
  );
};

function App() {
  // Register service worker and initialize analytics on app load
  useEffect(() => {
    registerServiceWorker();
    AnalyticsService.initSessionTracking();

    // Initialize enhanced analytics offline storage
    if (window.analyticsEnhanced) {
      window.analyticsEnhanced.initOfflineStorage().catch(err => {
        console.error('Failed to initialize offline analytics storage:', err);
      });
    }

    // Cleanup on unmount
    return () => {
      if (window.analyticsEnhanced && window.analyticsEnhanced.destroy) {
        window.analyticsEnhanced.destroy();
      }
    };
  }, []);

  return (
    <HelmetProvider>
      <BrowserRouter>
        <AuthProvider>
          <ThemeProvider>
            <WebSocketProvider>
              <EncryptionProvider>
                <AppContent />
              </EncryptionProvider>
            </WebSocketProvider>
          </ThemeProvider>
        </AuthProvider>
      </BrowserRouter>
    </HelmetProvider>
  );
}

export default App;
