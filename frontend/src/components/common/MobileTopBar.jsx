import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { UserAvatar } from './UserAvatar';
import { Button } from '../ui/button';
import { SearchModal } from './SearchModal';
import { Bell, MagnifyingGlass, X, ChatCircle } from '@phosphor-icons/react';
import { ProfileDrawer } from './ProfileDrawer';
import { Popover, PopoverContent, PopoverTrigger } from '../ui/popover';
import { notificationsAPI } from '../../lib/api';
import { toast } from 'sonner';
import { PrimaryNavSidebar } from './PrimaryNavSidebar';
import { SecondarySettingsSidebar } from './SecondarySettingsSidebar';
import { useHapticFeedback } from '../../hooks/useHapticFeedback';

export const MobileTopBar = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { user, isLoggedIn } = useAuth();
  const haptics = useHapticFeedback();
  const [searchOpen, setSearchOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [primaryNavOpen, setPrimaryNavOpen] = useState(false);
  const [secondarySettingsOpen, setSecondarySettingsOpen] = useState(false);

  const isAuthPage = location.pathname === '/login' || 
                     location.pathname === '/register' || 
                     location.pathname === '/forgot-password' ||
                     location.pathname === '/complete-profile' ||
                     location.pathname === '/auth/callback' ||
                     location.pathname === '/auth/google/callback';

  // Add padding to body to prevent content overlap with fixed header
  useEffect(() => {
    document.body.style.paddingTop = '56px';
    return () => {
      document.body.style.paddingTop = '0';
    };
  }, []);

  // Don't show on auth pages or landing page
  if (!isLoggedIn || isAuthPage || location.pathname === '/') {
    return null;
  }

  const fetchNotifications = async () => {
    try {
      const response = await notificationsAPI.list({ limit: 10 });
      setNotifications(response.data.notifications || []);
      setUnreadCount(response.data.unread_count || 0);
    } catch (error) {
      console.error('Failed to fetch notifications:', error);
    }
  };

  const handleNotificationClick = async (notification) => {
    if (!notification.read) {
      try {
        await notificationsAPI.markRead(notification.id);
        setUnreadCount(prev => Math.max(0, prev - 1));
        setNotifications(prev => 
          prev.map(n => n.id === notification.id ? { ...n, read: true } : n)
        );
      } catch (error) {
        console.error('Failed to mark notification read:', error);
      }
    }
    if (notification.link) {
      navigate(notification.link);
      setNotifOpen(false);
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await notificationsAPI.markAllRead();
      setUnreadCount(0);
      setNotifications(prev => prev.map(n => ({ ...n, read: true })));
    } catch (error) {
      console.error('Failed to mark all read:', error);
    }
  };

  return (
    <>
      {/* Mobile Top Bar */}
      <header className="mobile-top-bar fixed top-0 left-0 right-0 z-40 md:hidden" style={{ position: 'fixed' }}>
        <div className="bg-[var(--gcn-bg-surface)] border-b border-[var(--border)] shadow-sm backdrop-blur-lg bg-opacity-95">
          <div className="flex items-center justify-between h-14 px-3">
            {/* Logo - GCN Brand */}
            <Link to="/feed" className="flex items-center gap-2" data-testid="nav-logo-mobile">
              <div className="w-11 h-11 bg-[var(--gcn-brand-primary)] rounded flex items-center justify-center flex-shrink-0">
                <span className="text-white font-bold text-2xl font-serif">G</span>
              </div>
              <span className="hidden sm:block text-xl font-semibold tracking-tight" style={{ color: 'var(--foreground)' }}>GCN</span>
            </Link>

            {/* Search Button */}
            <Button
              variant="ghost"
              size="icon"
              onClick={() => {
                haptics.light();
                setSearchOpen(true);
              }}
              className="flex-shrink-0 h-11 w-11"
              aria-label="Search"
              data-testid="mobile-search-btn"
            >
              <MagnifyingGlass size={24} className="text-[var(--foreground-secondary)]" />
            </Button>

            {/* Messages */}
            <Button
              variant="ghost"
              size="icon"
              onClick={() => {
                haptics.light();
                navigate('/messages');
              }}
              className="flex-shrink-0 h-11 w-11"
              aria-label="Messages"
              data-testid="mobile-messages-btn"
            >
              <ChatCircle size={24} className="text-[var(--foreground-secondary)]" />
            </Button>

            {/* Notifications */}
            <Popover open={notifOpen} onOpenChange={(open) => {
              if (open) {
                haptics.light();
                fetchNotifications();
              }
              setNotifOpen(open);
            }}>
              <PopoverTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="flex-shrink-0 h-11 w-11 relative"
                  aria-label="Notifications"
                >
                  <Bell size={24} className="text-[var(--foreground-secondary)]" />
                  {unreadCount > 0 && (
                    <span className="absolute -top-0.5 -right-0.5 min-w-[16px] h-[16px] bg-red-500 rounded-full text-[10px] font-bold text-white flex items-center justify-center">
                      {unreadCount > 9 ? '9+' : unreadCount}
                    </span>
                  )}
                </Button>
              </PopoverTrigger>
              <PopoverContent align="end" className="w-80 p-0 mr-4">
                <div className="p-3 border-b border-slate-100 flex items-center justify-between">
                  <h3 className="font-semibold text-slate-900">{t('notifications.title')}</h3>
                  {unreadCount > 0 && (
                    <button
                      onClick={handleMarkAllRead}
                      className="text-xs text-[var(--gcn-brand-primary)] hover:underline"
                    >
                      {t('notifications.markAllRead')}
                    </button>
                  )}
                </div>
                <div className="max-h-[300px] overflow-y-auto">
                  {notifications.length === 0 ? (
                    <div className="p-6 text-center text-slate-500 text-sm">
                      {t('notifications.noNotifications')}
                    </div>
                  ) : (
                    notifications.map((notif) => (
                      <div
                        key={notif.id}
                        onClick={() => handleNotificationClick(notif)}
                        className={`p-3 border-b border-slate-50 cursor-pointer hover:bg-slate-50 ${
                          !notif.read ? 'bg-blue-50/50' : ''
                        }`}
                      >
                        <div className="flex items-start gap-2">
                          {!notif.read && (
                            <span className="w-2 h-2 mt-1.5 bg-[var(--gcn-brand-primary)] rounded-full flex-shrink-0" />
                          )}
                          <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium text-slate-900 truncate">{notif.title}</p>
                            <p className="text-xs text-slate-500 truncate">{notif.message}</p>
                          </div>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </PopoverContent>
            </Popover>

            {/* Profile Avatar - opens drawer */}
            <Button
              variant="ghost"
              size="icon"
              onClick={() => setDrawerOpen(true)}
              className="flex-shrink-0 h-11 w-11"
              aria-label="Profile menu"
            >
              {user ? (
                <UserAvatar user={user} size="small" />
              ) : (
                <div className="w-8 h-8 bg-slate-200 rounded-full flex items-center justify-center">
                  <span className="text-slate-500 text-sm">?</span>
                </div>
              )}
            </Button>
          </div>
        </div>
        {/* Safe area padding for iOS */}
        <div className="h-safe-inset-top md:hidden" />
      </header>

      {/* Search Modal */}
      <SearchModal isOpen={searchOpen} onClose={() => setSearchOpen(false)} />

      {/* Profile Drawer */}
      <ProfileDrawer isOpen={drawerOpen} onClose={() => setDrawerOpen(false)} user={user} />

      {/* Primary Navigation Sidebar */}
      <PrimaryNavSidebar open={primaryNavOpen} onClose={() => setPrimaryNavOpen(false)} />

      {/* Secondary Settings Sidebar */}
      <SecondarySettingsSidebar open={secondarySettingsOpen} onClose={() => setSecondarySettingsOpen(false)} />
    </>
  );
};
