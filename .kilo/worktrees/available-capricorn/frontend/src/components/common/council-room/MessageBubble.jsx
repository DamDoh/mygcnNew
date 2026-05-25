import React from 'react';
import { useTranslation } from 'react-i18next';
import { formatRelativeTime } from '../../../lib/utils';
import { HighlightedMessage } from '../MentionInput';
import {
  Lock,
  Users,
  Crown,
  UserCircleGear,
  Lightbulb,
  HandPalm,
  Eye
} from '@phosphor-icons/react';

export const getRoleConfig = (t) => ({
  leader: { name: t('councilRooms.roles.leader'), icon: Crown, color: 'text-amber-600 bg-amber-50' },
  facilitator: { name: t('councilRooms.roles.facilitator'), icon: UserCircleGear, color: 'text-purple-600 bg-purple-50' },
  expert: { name: t('councilRooms.roles.expert'), icon: Lightbulb, color: 'text-blue-600 bg-blue-50' },
  contributor: { name: t('councilRooms.roles.contributor'), icon: HandPalm, color: 'text-green-600 bg-green-50' },
  observer: { name: t('councilRooms.roles.observer'), icon: Eye, color: 'text-slate-600 bg-slate-50' }
});

/**
 * MessageBubble - Renders a single chat message with mention highlighting
 */
export const MessageBubble = ({ message, isOwn, room, currentUserId }) => {
  const { t } = useTranslation();
  const ROLE_CONFIG = getRoleConfig(t);
  const memberRole = room?.members?.find(m => m.user_id === message.user_id)?.role;
  const RoleIcon = ROLE_CONFIG[memberRole]?.icon || Users;
  
  // Build members list for mention highlighting
  const roomMembers = room?.members_details?.map(m => ({
    user_id: m.id,
    full_name: m.full_name
  })) || [];
  
  return (
    <div className={`flex gap-3 ${isOwn ? 'flex-row-reverse' : ''}`}>
      <div className="relative">
        <div className="w-8 h-8 rounded-full bg-[var(--gcn-brand-primary)] flex items-center justify-center text-white text-sm font-medium">
          {message.user_name?.charAt(0) || '?'}
        </div>
        {memberRole && (
          <div className={`absolute -bottom-1 -right-1 w-4 h-4 rounded-full ${ROLE_CONFIG[memberRole]?.color} flex items-center justify-center`}>
            <RoleIcon size={10} weight="fill" />
          </div>
        )}
      </div>
      <div className={`max-w-[70%] ${isOwn ? 'text-right' : ''}`}>
        <div className="flex items-center gap-2 mb-1">
          <span className="text-xs font-medium text-slate-700">{message.user_name}</span>
          <span className="text-xs text-slate-400">{formatRelativeTime(message.created_at)}</span>
          {message.encrypted && <Lock size={10} className="text-green-500" />}
        </div>
        <div className={`inline-block px-4 py-2 rounded-2xl ${
          isOwn 
            ? 'bg-[var(--gcn-brand-primary)] text-white rounded-br-md' 
            : 'bg-slate-100 text-slate-800 rounded-bl-md'
        }`}>
          <p className="text-sm whitespace-pre-wrap">
            <HighlightedMessage 
              content={message.content} 
              currentUserId={currentUserId}
              roomMembers={roomMembers}
            />
          </p>
        </div>
      </div>
    </div>
  );
};

export default MessageBubble;
