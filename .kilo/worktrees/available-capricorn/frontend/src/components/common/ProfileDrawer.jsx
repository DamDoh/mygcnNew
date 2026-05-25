import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { UserAvatar } from './UserAvatar';
import { Button } from '../ui/button';
import { Separator } from '../ui/separator';
import {
  User,
  ChartLine,
  Gear,
  Trophy,
  Certificate,
  Briefcase,
  GraduationCap,
  Users,
  ShieldWarning,
  Calendar,
  Gift,
  Sparkle,
  Wallet,
  Eye,
  VirtualReality,
  Code,
  CloudCheck,
  SignOut,
  X,
  List as Menu,
  MagnifyingGlass as Search,
  Bell,
  Star,
  CheckCircle,
  Translate,
  PaintBrush,
  Lock,
  Camera,
  Upload,
  ArrowLeft,
  PencilSimple,
  Globe,
  LinkedinLogo,
  MapPin,
  Building,
  UsersThree,
  Article,
  Lightning,
  Hammer,
  Heart,
  Share,
  Flag,
  EyeSlash,
  Trash,
  Copy,
  Link,
  ListBullets,
  Plus,
  Minus,
  Target,
  Chats,
  Handshake,
  BookmarkSimple,
  Fire,
  ArrowRight,
  ArrowSquareOut,
  Video,
  Clock,
  Ticket,
  Image,
  Crop,
  Check,
  PlusCircle,
  Lightbulb,
} from '@phosphor-icons/react';

export const ProfileDrawer = ({ isOpen, onClose, user }) => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { logout, updateUser } = useAuth();
  const location = useLocation();

  const [showProfileMenu, setShowProfileMenu] = useState(true);

  const menuItems = [
    {
      section: t('profile.profile'),
      items: [
        { icon: User, label: t('nav.profile'), path: `/profile/${user?.id}`, action: () => navigate(`/profile/${user?.id}`) },
        { icon: ChartLine, label: t('profile.impactDashboard'), path: '/dashboard', action: () => navigate('/dashboard') },
        { icon: Trophy, label: t('achievements.title'), path: '/achievements', action: () => navigate('/achievements') },
        { icon: Certificate, label: t('nav.certificates'), path: '/certificates', action: () => navigate('/certificates') },
      ]
    },
    {
      section: t('nav.connections'),
      items: [
        { icon: Users, label: t('nav.connections'), path: '/network', action: () => navigate('/network') },
        { icon: UsersThree, label: t('nav.councilRooms'), path: '/council-rooms', action: () => navigate('/council-rooms') },
      ]
    },
    {
      section: t('nav.solutions'),
      items: [
        { icon: Lightbulb, label: t('nav.solutions'), path: '/solutions', action: () => navigate('/solutions') },
      ]
    },
    {
      section: t('nav.events'),
      items: [
        { icon: Calendar, label: t('nav.events'), path: '/events', action: () => navigate('/events') },
        { icon: Calendar, label: t('impactReport.title'), path: '/impact-calendar', action: () => navigate('/impact-calendar') },
      ]
    },
    {
      section: t('nav.leaders'),
      items: [
        { icon: Trophy, label: t('nav.leaders'), path: '/leaderboard', action: () => navigate('/leaderboard') },
      ]
    },
    {
      section: t('nav.settings'),
      items: [
        { icon: Gear, label: t('nav.settings'), path: '/settings', action: () => navigate('/settings') },
        { icon: Lock, label: t('twoFactor.title'), path: '/settings?tab=security', action: () => navigate('/settings?tab=security') },
        { icon: Translate, label: t('language.title'), path: '/settings?tab=language', action: () => navigate('/settings?tab=language') },
        { icon: PaintBrush, label: t('theme.title'), path: '/settings?tab=appearance', action: () => navigate('/settings?tab=appearance') },
      ]
    },
    {
      section: t('nav.more'),
      items: [
        { icon: ShieldWarning, label: t('crisis.dashboardTitle'), path: '/moderate/crisis', action: () => navigate('/moderate/crisis'), roles: ['moderator', 'admin'] },
        { icon: Eye, label: t('nav.godsEye'), path: '/gods-eye', action: () => navigate('/gods-eye'), roles: ['admin'] },
        { icon: VirtualReality, label: t('nav.vrChambers'), path: '/vr-chambers', action: () => navigate('/vr-chambers') },
        { icon: Code, label: t('widgets.title'), path: '/widgets', action: () => navigate('/widgets') },
        { icon: CloudCheck, label: t('tickets.offlineTickets'), path: '/offline-tickets', action: () => navigate('/offline-tickets') },
        { icon: Gift, label: t('referral.title'), path: '/referrals', action: () => navigate('/referrals') },
        { icon: Sparkle, label: t('impactStory.title'), path: '/impact-story', action: () => navigate('/impact-story') },
        { icon: Wallet, label: t('businessCard.title'), path: '/business-card', action: () => navigate('/business-card') },
      ]
    }
  ].filter(section => {
    if (section.items.some(item => item.roles)) {
      return section.items.some(item => {
        if (!item.roles) return true;
        return item.roles.some(role => user?.roles?.includes(role));
      });
    }
    return true;
  });

  const handleLogout = async () => {
    await logout();
    onClose();
    navigate('/');
  };

  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/50 z-40 md:hidden"
        onClick={onClose}
        style={{ backdropFilter: 'blur(4px)' }}
      />

      {/* Drawer */}
      <div className="fixed top-0 right-0 h-full w-80 max-w-[90vw] bg-[var(--gcn-bg-surface)] z-50 md:hidden shadow-2xl transform transition-transform duration-300 ease-out translate-x-0">
        {/* Header */}
        <div className="sticky top-0 z-10 bg-[var(--gcn-bg-surface)] border-b border-[var(--border)]">
          <div className="flex items-center justify-between p-4">
            <div className="flex items-center gap-3">
              <UserAvatar user={user} size="large" showSectorRing />
              <div className="min-w-0">
                <h2 className="font-semibold text-[var(--foreground-primary)] truncate">
                  {user?.full_name}
                </h2>
                <p className="text-sm text-[var(--foreground-secondary)] truncate">
                  {user?.headline || user?.email}
                </p>
              </div>
            </div>
            <Button
              variant="ghost"
              size="icon"
              onClick={onClose}
              className="text-[var(--foreground-muted)] hover:text-[var(--foreground)]"
              aria-label="Close menu"
            >
              <X size={20} />
            </Button>
          </div>
        </div>

        {/* Menu Sections */}
        <div className="overflow-y-auto h-[calc(100%-80px)] pb-[calc(6rem+env(safe-area-inset-bottom,0px))]">
          {menuItems.map((section, sectionIdx) => (
            <div key={sectionIdx} className="py-2">
              <div className="px-4 py-2 text-xs font-semibold text-[var(--foreground-muted)] uppercase tracking-wider">
                {section.section}
              </div>
              {section.items.map((item, itemIdx) => (
                <button
                  key={itemIdx}
                  onClick={() => {
                    item.action();
                    onClose();
                  }}
                  className={`w-full flex items-center gap-3 px-4 py-3 text-left transition-colors ${
                    location.pathname === item.path || location.pathname.startsWith(item.path + '/')
                      ? 'bg-[var(--accent-muted)] text-[var(--primary)]'
                      : 'text-[var(--foreground-secondary)] hover:bg-[var(--accent)] hover:text-[var(--foreground)]'
                  }`}
                >
                  <item.icon size={20} weight={location.pathname === item.path ? 'fill' : 'regular'} />
                  <span className="text-sm font-medium">{item.label}</span>
                  {location.pathname === item.path || location.pathname.startsWith(item.path + '/') ? (
                    <div className="ml-auto w-1 h-1 rounded-full bg-[var(--primary)]" />
                  ) : null}
                </button>
              ))}
            </div>
          ))}

          <Separator className="my-4" />

          {/* Logout Button */}
          <div className="px-2 pb-4">
            <Button
              variant="ghost"
              className="w-full flex items-center gap-3 text-red-600 hover:text-red-700 hover:bg-red-50 justify-start"
              onClick={handleLogout}
            >
              <SignOut size={20} />
              <span className="text-sm font-medium">{t('nav.logout')}</span>
            </Button>
          </div>
        </div>
      </div>
    </>
  );
};
