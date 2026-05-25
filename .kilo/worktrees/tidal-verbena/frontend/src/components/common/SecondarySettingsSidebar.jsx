import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../ui/button';
import { Sheet, SheetContent, SheetHeader, SheetTitle } from '../ui/sheet';
import { User, Gear, ShieldWarning, Calendar, Gift, Sparkle, Wallet, Trophy, CloudCheck } from '@phosphor-icons/react';
import { LanguageSelector } from './LanguageSelector';
import ThemeToggle from './ThemeToggle';

export const SecondarySettingsSidebar = ({ open, onClose }) => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { user } = useAuth();

  const handleNavigate = (path) => {
    navigate(path);
    onClose();
  };

  return (
    <Sheet open={open} onOpenChange={onClose}>
      <SheetContent 
        side="right" 
        className="w-[280px] sm:w-[320px] p-0"
      >
        <SheetHeader className="px-6 py-4 border-b border-[var(--border)]">
          <SheetTitle className="text-lg font-semibold">
            {t('nav.settings')}
          </SheetTitle>
        </SheetHeader>
        
        <div className="flex-1 overflow-y-auto py-4">
          {/* Language Selector */}
          <div className="px-6 py-4 border-b border-[var(--border)]">
            <h3 className="text-sm font-medium text-[var(--foreground-secondary)] mb-3">
              {t('nav.language')}
            </h3>
            <div className="flex justify-center">
              <LanguageSelector />
            </div>
          </div>

          {/* Theme Toggle */}
          <div className="px-6 py-4 border-b border-[var(--border)]">
            <h3 className="text-sm font-medium text-[var(--foreground-secondary)] mb-3">
              {t('settings.theme.title') || 'Theme'}
            </h3>
            <div className="flex justify-center">
              <ThemeToggle variant="button" size="icon" />
            </div>
          </div>

          {/* Quick Navigation */}
          <div className="px-6 py-4">
            <h3 className="text-sm font-medium text-[var(--foreground-secondary)] mb-3">
              {t('nav.quickLinks') || 'Quick Links'}
            </h3>
            <div className="space-y-2">
              <Button
                variant="ghost"
                className="w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg"
                onClick={() => handleNavigate(`/profile/${user?.id}`)}
              >
                <User size={20} />
                <span className="text-sm font-medium">{t('nav.profile')}</span>
              </Button>

              <Button
                variant="ghost"
                className="w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg"
                onClick={() => handleNavigate('/settings')}
              >
                <Gear size={20} />
                <span className="text-sm font-medium">{t('nav.settings')}</span>
              </Button>

              {(user?.roles?.includes('moderator') || user?.roles?.includes('admin')) && (
                <Button
                  variant="ghost"
                  className="w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg"
                  onClick={() => handleNavigate('/moderate/crisis')}
                >
                  <ShieldWarning size={20} />
                  <span className="text-sm font-medium">{t('crisis.dashboardTitle') || 'Crisis Dashboard'}</span>
                </Button>
              )}

              <Button
                variant="ghost"
                className="w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg"
                onClick={() => handleNavigate('/impact-calendar')}
              >
                <Calendar size={20} />
                <span className="text-sm font-medium">{t('impactReport.title')}</span>
              </Button>

              <Button
                variant="ghost"
                className="w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg"
                onClick={() => handleNavigate('/referrals')}
              >
                <Gift size={20} />
                <span className="text-sm font-medium">{t('referral.title')}</span>
              </Button>

              <Button
                variant="ghost"
                className="w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg"
                onClick={() => handleNavigate('/impact-story')}
              >
                <Sparkle size={20} />
                <span className="text-sm font-medium">{t('impactStory.title')}</span>
              </Button>

              <Button
                variant="ghost"
                className="w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg"
                onClick={() => handleNavigate('/business-card')}
              >
                <Wallet size={20} />
                <span className="text-sm font-medium">{t('businessCard.title')}</span>
              </Button>

              <Button
                variant="ghost"
                className="w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg"
                onClick={() => handleNavigate('/achievements')}
              >
                <Trophy size={20} />
                <span className="text-sm font-medium">{t('achievements.title')}</span>
              </Button>

              <Button
                variant="ghost"
                className="w-full justify-start gap-3 px-4 py-3 h-auto rounded-lg"
                onClick={() => handleNavigate('/offline-tickets')}
              >
                <CloudCheck size={20} />
                <span className="text-sm font-medium">{t('tickets.offlineTickets')}</span>
              </Button>
            </div>
          </div>
        </div>
      </SheetContent>
    </Sheet>
  );
};
