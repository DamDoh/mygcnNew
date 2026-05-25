import React from 'react';
import { useTranslation } from 'react-i18next';
import { Avatar, AvatarFallback, AvatarImage } from '../ui/avatar';
import { getInitials, SECTORS } from '../../lib/utils';

export const UserAvatar = ({ user, size = 'default', showSectorRing = false }) => {
  const { t } = useTranslation();
  const sizeClasses = {
    small: 'h-8 w-8',
    default: 'h-10 w-10',
    large: 'h-16 w-16',
    xl: 'h-24 w-24'
  };
  
  const textSizes = {
    small: 'text-xs',
    default: 'text-sm',
    large: 'text-xl',
    xl: 'text-2xl'
  };
  
  const sectorColor = user?.sector ? SECTORS[user.sector]?.color : '#6B7280';

  const avatarContent = (
    <Avatar className={sizeClasses[size]} data-testid="user-avatar">
      <AvatarImage src={user?.avatar_url} alt={user?.full_name} />
      <AvatarFallback 
        className={`${textSizes[size]} font-semibold bg-slate-100 text-slate-600`}
      >
        {getInitials(user?.full_name)}
      </AvatarFallback>
    </Avatar>
  );

  if (showSectorRing) {
    return (
      <div 
        className="p-0.5 rounded-full"
        style={{ background: `linear-gradient(135deg, ${sectorColor}, #D4AF37)` }}
      >
        {avatarContent}
      </div>
    );
  }

  return avatarContent;
};

export const UserCard = ({ user, compact = false, onClick }) => {
  if (compact) {
    return (
      <div 
        className="flex items-center gap-3 p-2 hover:bg-slate-50 rounded-lg cursor-pointer transition-colors"
        onClick={onClick}
        data-testid={`user-card-${user?.id}`}
      >
        <UserAvatar user={user} size="small" />
        <div className="min-w-0">
          <p className="font-medium text-slate-900 text-sm truncate">{user?.full_name}</p>
          <p className="text-xs text-slate-500 truncate">{user?.headline}</p>
        </div>
      </div>
    );
  }

  return (
    <div 
      className="gcn-card p-4 cursor-pointer"
      onClick={onClick}
      data-testid={`user-card-${user?.id}`}
    >
      <div className="flex items-start gap-4">
        <UserAvatar user={user} size="large" showSectorRing />
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-slate-900 truncate">{user?.full_name}</h3>
          <p className="text-sm text-slate-600 mt-0.5 truncate">{user?.headline}</p>
          <div className="flex items-center gap-2 mt-2">
            <span 
              className={`sector-badge sector-${user?.sector}`}
              data-testid={`user-sector-${user?.sector}`}
            >
              {t(`sectors.${user?.sector}.shortName`, { defaultValue: SECTORS[user?.sector]?.shortName || user?.sector })}
            </span>
            {user?.country && (
              <span className="text-xs text-slate-500">{user?.country}</span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
