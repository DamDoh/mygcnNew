import React, { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { notificationsAPI } from '../../lib/api';
import { UserAvatar } from './UserAvatar';
import { SearchModal } from './SearchModal';
import { Button } from '../ui/button';
import { Icon } from '../ui/icon';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '../ui/dropdown-menu';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '../ui/popover';
import { useHapticFeedback } from '../../hooks/useHapticFeedback';
import {
  House as HouseIcon,
  Users as UsersIcon,
  UsersThree as UsersThreeIcon,
  Article as ArticleIcon,
  Calendar as CalendarIcon,
  Calendar,
  ChartLine as ChartLineIcon,
  Bell as BellIcon,
  Bell,
  MagnifyingGlass as MagnifyingGlassIcon,
  MagnifyingGlass,
  ChatCircle as ChatCircleIcon,
  ChatCircle,
  SignOut as SignOutIcon,
  SignOut,
  Gear as GearIcon,
  Gear,
  User as UserIcon,
  User,
  Sword as SwordIcon,
  Trophy as TrophyIcon,
  Check as CheckIcon,
  Check,
  Eye as EyeIcon,
  Eye,
  Certificate as CertificateIcon,
  Certificate,
  VirtualReality as VirtualRealityIcon,
  VirtualReality,
  CloudCheck as CloudCheckIcon,
  CloudCheck,
  Gift as GiftIcon,
  Gift,
  Sparkle as SparkleIcon,
  Sparkle,
  Wallet as WalletIcon,
  Wallet,
  ShieldWarning as ShieldWarningIcon,
  ShieldWarning,
  X as XIcon,
  X,
} from '@phosphor-icons/react';
import { ChevronRight } from 'lucide-react';
import { LanguageSelector } from './LanguageSelector';
import ThemeToggle from './ThemeToggle';
import { PulseAIButton } from '../PulseAI/PulseAIButton';

export const Navigation = () => {
  const { user, isLoggedIn, logout } = useAuth();
  const { t } = useTranslation();
  const location = useLocation();
  const navigate = useNavigate();
  const haptics = useHapticFeedback();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifOpen, setNotifOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);

  useEffect(() => {
    if (isLoggedIn) {
      fetchNotifications();
      // Poll every 30 seconds for new notifications
      const interval = setInterval(fetchNotifications, 30000);
      return () => clearInterval(interval);
    }
  }, [isLoggedIn]);

  // Keyboard shortcut to open search (Ctrl+K or Cmd+K)
  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        setSearchOpen(true);
      }
    };
    
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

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

   const navLinks = [
     { path: '/feed', label: t('nav.feed'), icon: HouseIcon },
     { path: '/network', label: t('nav.connections'), icon: UsersIcon },
     { path: '/solutions', label: t('nav.solutions'), icon: ArticleIcon },
     { path: '/events', label: t('nav.events'), icon: CalendarIcon },
     { path: '/council-rooms', label: t('nav.councilRooms'), icon: UsersThreeIcon },
     { path: '/leaderboard', label: t('nav.leaders'), icon: TrophyIcon },
   ];

  const isActive = (path) => location.pathname === path || location.pathname.startsWith(path + '/');

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <>
      <header className="nav-header" data-testid="main-navigation">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <Link to={isLoggedIn ? '/feed' : '/'} className="flex items-center gap-2" data-testid="nav-logo">
              <div className="w-11 h-11 bg-[var(--gcn-brand-primary)] rounded flex items-center justify-center">
                <span className="text-white font-bold text-2xl font-serif">{t('brand.logoText')}</span>
              </div>
              <span className="hidden sm:block text-xl font-semibold tracking-tight" style={{ color: 'var(--foreground)' }}>
                {t('brand.fullName')}
              </span>
            </Link>

          {/* Desktop Nav */}
{isLoggedIn && (
             <nav className="hidden md:flex items-center gap-1">
               {navLinks.map((link) => {
                 return (
                   <Link
                     key={link.path}
                     to={link.path}
                     aria-label={link.label}
                     title={link.label}
                     className={`nav-link flex items-center gap-2 px-3 xl:px-4 py-2 text-sm font-medium ${
                       isActive(link.path) ? 'active' : ''
                     }`}
                     data-testid={`nav-${link.label.toLowerCase()}`}
                   >
                     <Icon icon={link.icon} size={24} weight={isActive(link.path) ? 'duotone' : 'light'} />
                     <span className="hidden xl:inline">{link.label}</span>
                   </Link>
                 );
               })}
             </nav>
           )}

          {/* Right Actions */}
          <div className="flex items-center gap-3">
            {isLoggedIn ? (
              <>
                <Button variant="ghost" size="icon" className="hidden sm:flex" onClick={() => setSearchOpen(true)} data-testid="nav-search">
                  <MagnifyingGlass size={20} />
                </Button>

                {/* Messages */}
                <Button variant="ghost" size="icon" className="hidden sm:flex" onClick={() => navigate('/messages')} data-testid="nav-messages">
                  <ChatCircle size={20} />
                </Button>

                {/* Language Selector */}
                <div className="hidden sm:flex">
                  <LanguageSelector />
                </div>

                {/* Theme Toggle */}
                <ThemeToggle variant="button" size="icon" />
                
                 {/* Notifications Popover */}
                 <Popover open={notifOpen} onOpenChange={setNotifOpen}>
                   <PopoverTrigger asChild>
                     <Button variant="ghost" size="icon" className="relative" data-testid="nav-notifications">
                       <Bell size={20} />
                       {unreadCount > 0 && (
                         <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] bg-red-500 rounded-full text-[10px] font-bold text-white flex items-center justify-center">
                           {unreadCount > 9 ? '9+' : unreadCount}
                         </span>
                       )}
                     </Button>
                   </PopoverTrigger>
                   <PopoverContent align="end" className="w-80 p-0">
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
                             data-testid={`notification-${notif.id}`}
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

                 {/* Pulse AI Button */}
                 <PulseAIButton />
                
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <button className="flex items-center gap-2" data-testid="nav-profile-menu" aria-label={t('nav.profile')}>
                      <UserAvatar user={user} size="small" />
                    </button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end" className="w-56">
                    <div className="px-2 py-2">
                      <p className="font-medium text-slate-900">{user?.full_name}</p>
                      <p className="text-xs text-slate-500">{user?.email}</p>
                    </div>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem onClick={() => navigate(`/profile/${user?.id}`)} data-testid="nav-my-profile">
                      <User size={16} className="mr-2" />
                      {t('nav.profile')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/dashboard')} data-testid="nav-dashboard">
                      <ChartLineIcon size={16} className="mr-2" />
                      {t('profile.impactDashboard')}
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuSeparator />
                    {(user?.roles?.includes('moderator') || user?.roles?.includes('admin')) && (
                      <DropdownMenuItem onClick={() => navigate('/moderate/crisis')} data-testid="nav-crisis-dashboard">
                        <ShieldWarning size={16} className="mr-2" />
                        {t('crisis.dashboardTitle') || 'Crisis Dashboard'}
                      </DropdownMenuItem>
                    )}
                    <DropdownMenuItem onClick={() => navigate('/impact-calendar')} data-testid="nav-impact-calendar" className="text-amber-600">
                      <Calendar size={16} className="mr-2" />
                      {t('impactReport.title')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/settings')} data-testid="nav-settings">
                      <Gear size={16} className="mr-2" />
                      {t('nav.settings')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/offline-tickets')} data-testid="nav-offline-tickets" className="text-green-600">
                      <CloudCheck size={16} className="mr-2" />
                      {t('tickets.offlineTickets')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/referrals')} data-testid="nav-referrals" className="text-amber-600">
                      <Gift size={16} className="mr-2" />
                      {t('referral.title')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/impact-story')} data-testid="nav-impact" className="text-purple-600">
                      <Sparkle size={16} className="mr-2" />
                      {t('impactStory.title')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/business-card')} data-testid="nav-business-card" className="text-blue-600">
                      <Wallet size={16} className="mr-2" />
                      {t('businessCard.title')}
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem onClick={() => navigate('/achievements')} data-testid="nav-achievements" className="text-amber-600">
                      <TrophyIcon size={16} className="mr-2" />
                      {t('achievements.title')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/widgets')} data-testid="nav-widgets">
                      <Certificate size={16} className="mr-2" />
                      {t('widgets.title')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/certificates')} data-testid="nav-certificates" className="text-purple-600">
                      <Certificate size={16} className="mr-2" />
                      {t('nav.certificates')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/vr-chambers')} data-testid="nav-vr-chambers" className="text-purple-600">
                      <VirtualReality size={16} className="mr-2" />
                      {t('nav.vrChambers')}
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate('/gods-eye')} data-testid="nav-admin" className="text-amber-600">
                      <Eye size={16} className="mr-2" />
                      {t('nav.godsEye')}
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem onClick={handleLogout} className="text-red-600" data-testid="nav-logout">
                      <SignOut size={16} className="mr-2" />
                      {t('nav.logout')}
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>

                {/* Mobile Logo */}
                <Link to={isLoggedIn ? "/feed" : "/"} className="flex items-center gap-2 md:hidden" data-testid="nav-logo-mobile">
                  <div className="w-11 h-11 bg-[var(--gcn-brand-primary)] rounded flex items-center justify-center">
                    <span className="text-white font-bold text-2xl font-serif">{t('brand.logoText')}</span>
                  </div>
                  <span className="hidden sm:block text-xl font-semibold tracking-tight" style={{ color: "var(--foreground)" }}>
                    {t('brand.fullName')}
                  </span>
                </Link>
              </>
            ) : (
              <div className="flex items-center gap-2">
                <Button variant="ghost" onClick={() => navigate('/login')} data-testid="nav-login">
                  <User size={18} className="mr-2" />
                  {t('auth.login')}
                </Button>
                <Button onClick={() => navigate('/register')} className="btn-primary" data-testid="nav-register">
                  <Check size={18} className="mr-2" />
                  {t('landing.cta.button')}
                </Button>
              </div>
            )}
          </div>
        </div>
      </div>
      </header>

       {/* Mobile Nav */}
       {isLoggedIn && mobileMenuOpen && (
         <>
           {/* Backdrop */}
           <div
             className="fixed inset-0 bg-black/50 z-40 md:hidden"
             onClick={() => setMobileMenuOpen(false)}
             style={{ backdropFilter: 'blur(4px)' }}
             aria-hidden="true"
           />
           {/* Mobile menu panel */}
           <div className="md:hidden border-t border-slate-100 bg-white z-[60] relative">
             {/* Mobile menu header with close button */}
             <div className="sticky top-0 z-10 bg-white border-b border-slate-100 px-4 py-3 flex items-center justify-between">
               <span className="text-lg font-semibold" style={{ color: 'var(--foreground)' }}>{t('nav.menu')}</span>
                <button
                  onClick={() => {
                    haptics?.light();
                    setMobileMenuOpen(false);
                  }}
                  className="h-11 w-11 flex items-center justify-center rounded-lg hover:bg-slate-100 text-slate-600 hover:text-slate-900 transition-colors"
                  aria-label={t('common.close') || 'Close menu'}
                  data-testid="mobile-menu-close"
                >
                  <X size={24} />
                </button>
             </div>
             <nav className="p-4" aria-label={t('nav.menu')}>
              {/* Always show GCN logo as first item in mobile menu */}
              <div className="flex justify-center mb-4">
                <Link
                  to="/feed"
                  className="flex items-center gap-2"
                  data-testid="nav-logo-mobile"
                  onClick={() => setMobileMenuOpen(false)}
                  aria-label="Go to Feed"
                >
                   <div className="w-11 h-11 bg-[var(--gcn-brand-primary)] rounded flex items-center justify-center">
                     <span className="text-white font-bold text-2xl font-serif">{t('brand.logoText')}</span>
                   </div>
                  <span className="text-xl font-semibold tracking-tight" style={{ color: "var(--foreground)" }}>{t('brand.fullName')}</span>
                </Link>
              </div>

             {/* On Feed page, also show right sidebar toggle */}
             {location.pathname.startsWith('/feed') && (
               <div className="flex justify-center mb-4">
                 <button
                   onClick={() => {
                     setMobileMenuOpen(false);
                     window.dispatchEvent(new CustomEvent('openRightSidebar'));
                   }}
                   className="flex flex-col items-center gap-1"
                   aria-label="Open right sidebar"
                   data-testid="open-right-sidebar-btn"
                 >
                   <div className="w-12 h-12 rounded-full bg-[var(--gcn-brand-primary)] text-white shadow-lg flex items-center justify-center">
                     <ChevronRight size={24} />
                   </div>
                   <span className="text-xs text-slate-600">{t('sidebar')}</span>
                 </button>
               </div>
             )}

             {/* Regular navigation links (all pages) */}
             <div className="space-y-1">
{navLinks.map((link) => {
                  return (
                    <Link
                      key={link.path}
                      to={link.path}
                      onClick={() => setMobileMenuOpen(false)}
                      className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium ${
                        isActive(link.path)
                          ? 'bg-slate-100 text-[var(--gcn-brand-primary)]'
                          : 'text-slate-600 hover:bg-slate-50'
                      }`}
                      data-testid={`mobile-nav-${link.label.toLowerCase()}`}
                    >
                      <Icon icon={link.icon} size={20} weight={isActive(link.path) ? 'fill' : 'regular'} />
                      <span>{link.label}</span>
                    </Link>
                  );
                })}
             </div>
             </nav>
           </div>
         </>
       )}
    
    {/* Search Modal */}
    <SearchModal isOpen={searchOpen} onClose={() => setSearchOpen(false)} />
    </>
  );
};
