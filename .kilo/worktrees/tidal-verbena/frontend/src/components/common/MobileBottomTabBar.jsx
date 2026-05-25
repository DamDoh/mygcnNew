import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { House, Users, Article, Calendar, UsersThree } from '@phosphor-icons/react';
import { useAuth } from '../../context/AuthContext';
import { cn } from '../../lib/utils';
import { useHapticFeedback } from '../../hooks/useHapticFeedback';

/**
 * Mobile bottom tab bar.
 *
 * 5 slots, LinkedIn/Facebook-style curation:
 *   1. Feed         — primary surface
 *   2. Connections  — /network
 *   3. Council      — Council Rooms (domain-specific groups)
 *   4. Solutions    — /solutions
 *   5. Events       — GCN domain-specific
 *
 * Secondary destinations (Leaders, Profile, Settings) are reached
 * via the hamburger menu (PrimaryNavSidebar) and the profile avatar in
 * MobileTopBar (ProfileDrawer).
 */
const navItems = [
  { path: '/feed', label: 'nav.feed', icon: House },
  { path: '/network', label: 'nav.connections', icon: Users },
  { path: '/council-rooms', label: 'nav.councilRooms', icon: UsersThree },
  { path: '/solutions', label: 'nav.solutions', icon: Article },
  { path: '/events', label: 'nav.events', icon: Calendar },
];

export const MobileBottomTabBar = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { isLoggedIn } = useAuth();
  const haptics = useHapticFeedback();

  const isAuthPage =
    location.pathname === '/login' ||
    location.pathname === '/register' ||
    location.pathname === '/forgot-password' ||
    location.pathname === '/complete-profile' ||
    location.pathname.startsWith('/auth/');

  if (!isLoggedIn || isAuthPage || location.pathname === '/') {
    return null;
  }

  const isActive = (path) => {
    if (path === '/feed') {
      return location.pathname === '/feed' || location.pathname.startsWith('/feed/post/');
    }
    return location.pathname === path || location.pathname.startsWith(path + '/');
  };

  const handleNavigation = (path) => {
    haptics.light();
    navigate(path);
  };

  return (
    <div className="mobile-bottom-tab-bar fixed bottom-0 left-0 right-0 z-50 md:hidden" data-testid="mobile-bottom-tab-bar">
      <div className="bg-[var(--gcn-bg-surface)] border-t border-[var(--border)] shadow-lg backdrop-blur-lg bg-opacity-95">
        <div className="flex items-stretch justify-around h-16 px-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = isActive(item.path);
            return (
               <button
                 key={item.path}
                 onClick={() => handleNavigation(item.path)}
                 data-testid={`mobile-tab-${item.path.slice(1).replace(/\//g, '-')}`}
                 className={cn(
                   'flex flex-col items-center justify-center flex-1 min-w-0 rounded-xl transition-all duration-200 mx-0.5 my-1 px-1',
                   active
                     ? 'bg-[var(--gcn-brand-primary)] text-white shadow-md scale-105'
                     : 'text-[var(--foreground-secondary)] hover:bg-[var(--accent)] hover:text-[var(--foreground)]'
                 )}
                 aria-label={t(item.label)}
               >
                <Icon
                  size={22}
                  weight={active ? 'fill' : 'regular'}
                  className="transition-transform duration-200"
                />
                <span className="text-[10px] font-medium mt-0.5 leading-tight truncate max-w-full">
                  {t(item.label)}
                </span>
              </button>
            );
          })}
        </div>
      </div>
      {/* Safe area padding for iOS */}
      <div className="h-safe-inset-bottom md:hidden" />
    </div>
  );
};
