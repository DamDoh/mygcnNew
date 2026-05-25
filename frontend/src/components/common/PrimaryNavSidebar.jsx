import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../ui/button';
import { Sheet, SheetContent, SheetHeader, SheetTitle } from '../ui/sheet';
import {
  House,
  Users,
  Article,
  Calendar,
  UsersThree,
  Trophy,
  X,
} from '@phosphor-icons/react';

export const PrimaryNavSidebar = ({ open, onClose }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { isLoggedIn } = useAuth();

  const navLinks = [
    { path: '/feed', label: t('nav.feed'), icon: House },
    { path: '/network', label: t('nav.connections'), icon: Users },
    { path: '/solutions', label: t('nav.solutions'), icon: Article },
    { path: '/events', label: t('nav.events'), icon: Calendar },
    { path: '/council-rooms', label: t('nav.councilRooms'), icon: UsersThree },
    { path: '/leaderboard', label: t('nav.leaders'), icon: Trophy },
  ];

  const isActive = (path) => {
    return location.pathname === path || location.pathname.startsWith(path + '/');
  };

  const handleNavigate = (path) => {
    navigate(path);
    onClose();
  };

  if (!isLoggedIn) {
    return null;
  }

  return (
    <Sheet open={open} onOpenChange={onClose}>
      <SheetContent 
        side="left" 
        className="w-[280px] sm:w-[320px] p-0"
      >
        <SheetHeader className="px-6 py-4 border-b border-[var(--border)]">
          <SheetTitle className="text-lg font-semibold">
            {t('nav.menu')}
          </SheetTitle>
        </SheetHeader>
        
        <nav className="flex-1 overflow-y-auto py-4">
          <div className="space-y-1 px-3">
            {navLinks.map((link) => {
              const Icon = link.icon;
              return (
                <Button
                  key={link.path}
                  variant="ghost"
                  className={`w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg ${
                    isActive(link.path)
                      ? 'bg-[var(--gcn-brand-primary)]/10 text-[var(--gcn-brand-primary)]'
                      : 'hover:bg-[var(--accent)]'
                  }`}
                  onClick={() => handleNavigate(link.path)}
                >
                  <Icon
                    size={20}
                    weight={isActive(link.path) ? 'fill' : 'regular'}
                  />
                  <span className="text-sm font-medium">{link.label}</span>
                </Button>
              );
            })}
          </div>
        </nav>
      </SheetContent>
    </Sheet>
  );
};
