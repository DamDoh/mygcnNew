import React, { useState, useEffect } from 'react';
import { messagesAPI } from '../../lib/api';
import styles from './ConversationList.module.css';

const ConversationList = ({ 
  conversations, 
  activeConversation, 
  onSelect, 
  currentUserId,
  unreadCount: propUnreadCount,
  refreshing = false,
  onRefresh
}) => {
  const [onlineUsers, setOnlineUsers] = useState(new Set());
  const [localUnreadCount, setLocalUnreadCount] = useState(0);

  // Use prop unread count or local state
  const unreadCount = propUnreadCount !== undefined ? propUnreadCount : localUnreadCount;

  // Fetch online status for users in conversations
  useEffect(() => {
    const fetchOnlineStatus = async () => {
      // Extract user IDs from conversations (non-group)
      const userIds = conversations
        .filter(conv => !conv.is_group && conv.user_id)
        .map(conv => conv.user_id);
      
      if (userIds.length === 0) return;
      
      try {
        // Fetch presence for all users
        const response = await messagesAPI.getBulkPresence(userIds);
        const onlineSet = new Set();
        response.forEach(presence => {
          if (presence.status === 'online') {
            onlineSet.add(presence.user_id);
          }
        });
        setOnlineUsers(onlineSet);
      } catch (err) {
        console.error('Failed to fetch online status:', err);
      }
    };

    fetchOnlineStatus();
    
    // Set up polling for online status (every 30 seconds)
    const interval = setInterval(fetchOnlineStatus, 30000);
    return () => clearInterval(interval);
  }, [conversations]);

  const formatTime = (dateString) => {
    if (!dateString) return '';
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    
    if (days === 0) {
      return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } else if (days === 1) {
      return 'Yesterday';
    } else if (days < 7) {
      return date.toLocaleDateString([], { weekday: 'short' });
    } else {
      return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
    }
  };

  const truncateText = (text, maxLength = 50) => {
    if (!text) return '';
    return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
  };

  return (
    <div className={styles.conversationList}>
      {refreshing && (
        <div className={styles.refreshing}>
          <div className={styles.spinner}></div>
          <span>Refreshing...</span>
        </div>
      )}
      {conversations.length === 0 ? (
        <div className={styles.empty}>
          <p>No conversations yet</p>
          <span>Start connecting with people to message them</span>
        </div>
      ) : (
        <div className={styles.list}>
          {conversations.map((conversation) => {
            const isActive = activeConversation?.id === conversation.id;
            const hasUnread = conversation.unread_count > 0;
            
            // Determine if this is a group conversation
            const isGroup = conversation.is_group || false;
            
            // For groups, use group name and avatar; for 1:1, use other user's info
            const displayName = isGroup 
              ? (conversation.group_name || conversation.full_name || 'Unknown Group') 
              : (conversation.full_name || 'Unknown User');
              
            const displayAvatar = isGroup
              ? (conversation.group_avatar || conversation.avatar_url)
              : (conversation.avatar_url);
            
            const isOnline = !isGroup && onlineUsers.has(conversation.user_id);
            
            return (
              <div
                key={conversation.id}
                className={`${styles.conversationItem} ${isActive ? styles.active : ''} ${isGroup ? styles.groupItem : ''}`}
                onClick={() => onSelect(conversation)}
              >
                <div className={styles.avatar}>
                  {displayAvatar ? (
                    <img src={displayAvatar} alt={displayName} />
                  ) : (
                    <div className={styles.avatarPlaceholder}>
                      {displayName?.charAt(0)?.toUpperCase() || '?'}
                    </div>
                  )}
                  {hasUnread && <span className={styles.unreadDot} />}
                  {!isGroup && isOnline && (
                    <span className={styles.onlineIndicator} title="Online" />
                  )}
                  {isGroup && hasUnread && (
                    <span className={styles.groupMemberCount}>
                      +{conversation.unread_count > 99 ? '99+' : conversation.unread_count}
                    </span>
                  )}
                </div>
                
                <div className={styles.content}>
                  <div className={styles.header}>
                    <span className={styles.name}>{displayName}</span>
                    <div className={styles.timeWrapper}>
                      {conversation.last_message_at && (
                        <span className={styles.time}>
                          {formatTime(conversation.last_message_at)}
                        </span>
                      )}
                      {isGroup && (
                        <span className={styles.groupIndicator}>
                          {/* Group icon */}
                          👥
                        </span>
                      )}
                    </div>
                  </div>
                  <div className={styles.preview}>
                    {conversation.last_message ? (
                      <p>{truncateText(conversation.last_message)}</p>
                    ) : (
                      <p className={styles.noMessages}>No messages yet</p>
                    )}
                    {hasUnread && !isGroup && (
                      <span className={styles.unreadBadge}>
                        {conversation.unread_count}
                      </span>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default ConversationList;
