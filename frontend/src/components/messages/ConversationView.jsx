import React, { useState, useRef, useEffect } from 'react';
import MessageBubble from './MessageBubble';
import MessageInput from './MessageInput';
import { messagesAPI } from '../../lib/api';
import styles from './ConversationView.module.css';

const ConversationView = ({
  conversation,
  messages,
  currentUserId,
  loading,
  loadingMore,
  hasMore,
  onSendMessage,
  onDeleteMessage,
  onLoadMore,
  messagesEndRef,
}) => {
  const [selectedMessage, setSelectedMessage] = useState(null);
  const [showActions, setShowActions] = useState(false);
  const [typingUsers, setTypingUsers] = useState([]);
  const [replyingTo, setReplyingTo] = useState(null);
  const [editingMessage, setEditingMessage] = useState(null);
  const [editContent, setEditContent] = useState('');
  const [forwardingMessage, setForwardingMessage] = useState(null);
  const [showForwardDialog, setShowForwardDialog] = useState(false);
  const [forwardSearch, setForwardSearch] = useState('');
  const [forwardResults, setForwardResults] = useState([]);
  const [pinnedMessages, setPinnedMessages] = useState([]);

  // Determine if this is a group conversation
  const isGroup = conversation.is_group || false;
  
  // For groups, we don't have a single other user
  const otherUser = !isGroup && (conversation.participants?.find(p => p.id !== currentUserId) || conversation);

  // Fetch pinned messages for group
  useEffect(() => {
    if (isGroup && conversation.id) {
      loadPinnedMessages();
    }
  }, [isGroup, conversation.id]);

  const loadPinnedMessages = async () => {
    try {
      const response = await messagesAPI.getPinnedMessages(conversation.id, 5);
      setPinnedMessages(response || []);
    } catch (err) {
      console.error('Failed to load pinned messages:', err);
    }
  };

  const handleMessageAction = (messageId, action) => {
    if (action === 'delete') {
      onDeleteMessage(messageId);
    }
    setShowActions(false);
    setSelectedMessage(null);
  };

  const handleReply = (message) => {
    setReplyingTo(message);
    setEditingMessage(null);
    setForwardingMessage(null);
    // Focus the input
    const input = document.getElementById('message-input');
    if (input) input.focus();
  };

  const handleEdit = (message) => {
    setEditingMessage(message);
    setEditContent(message.content);
    setReplyingTo(null);
    setForwardingMessage(null);
    const input = document.getElementById('message-input');
    if (input) input.focus();
  };

  const handleSaveEdit = async () => {
    if (!editingMessage || !editContent.trim()) return;
    
    try {
      await messagesAPI.edit(editingMessage.id, editContent.trim(), editingMessage.media_urls || []);
      // Update local messages
      // The message will be updated via WebSocket, but we can optimistically update
      setEditingMessage(null);
      setEditContent('');
    } catch (err) {
      console.error('Failed to edit message:', err);
      alert('Failed to edit message');
    }
  };

  const handleForward = (message) => {
    setForwardingMessage(message);
    setReplyingTo(null);
    setEditingMessage(null);
    setShowForwardDialog(true);
  };

  const handleForwardSubmit = async () => {
    if (!forwardingMessage || !forwardSearch.trim()) return;
    
    try {
      // Search for conversation
      const searchTerm = forwardSearch.trim();
      // Try to find by user ID or group ID (simplified - in production would have user search)
      await messagesAPI.forward(forwardingMessage.id, searchTerm, `Forwarded from ${conversation.full_name}`);
      setShowForwardDialog(false);
      setForwardingMessage(null);
      setForwardSearch('');
    } catch (err) {
      console.error('Failed to forward message:', err);
      alert('Failed to forward message: ' + (err.message || 'Unknown error'));
    }
  };

  const handlePin = async (message) => {
    try {
      const newPinnedState = !message.pinned;
      await messagesAPI.pin(message.id, newPinnedState);
      // Update local state
      if (newPinnedState) {
        setPinnedMessages(prev => [message, ...prev]);
      } else {
        setPinnedMessages(prev => prev.filter(m => m.id !== message.id));
      }
    } catch (err) {
      console.error('Failed to pin/unpin message:', err);
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return '';
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    
    if (days === 0) return 'Today';
    if (days === 1) return 'Yesterday';
    if (days < 7) return date.toLocaleDateString([], { weekday: 'long' });
    return date.toLocaleDateString([], { month: 'long', day: 'numeric', year: 'numeric' });
  };

  // Handle WebSocket for typing indicators
  useEffect(() => {
    // This would be handled by WebSocket connection in parent
    // For now, we'll rely on the existing typing indicator logic
  }, []);

  const handleSendMessage = async (content, mediaUrls = []) => {
    if (replyingTo) {
      // Send as reply
      await onSendMessage(content, mediaUrls, replyingTo.id);
      setReplyingTo(null);
    } else if (editingMessage) {
      // Edit existing message
      await messagesAPI.edit(editingMessage.id, content, mediaUrls);
      setEditingMessage(null);
    } else {
      // Regular message
      await onSendMessage(content, mediaUrls);
    }
  };

  const cancelEdit = () => {
    setEditingMessage(null);
    setEditContent('');
  };

  const cancelReply = () => {
    setReplyingTo(null);
  };

  if (loading && messages.length === 0) {
    return (
      <div className={styles.loading}>
        <div className={styles.spinner} />
        <p>Loading messages...</p>
      </div>
    );
  }

  return (
    <div className={styles.container}>
      {/* Conversation Header */}
      <div className={styles.header}>
        <div className={styles.userInfo}>
          {isGroup ? (
            <>
              {conversation.group_avatar ? (
                <img src={conversation.group_avatar} alt={conversation.full_name} className={styles.avatar} />
              ) : (
                <div className={styles.avatarPlaceholder}>
                  {conversation.full_name?.charAt(0)?.toUpperCase() || '?'}
                </div>
              )}
              <div>
                <h3>{conversation.full_name || 'Unknown Group'}</h3>
                <p className={styles.groupInfo}>
                  {conversation.member_count || 0} members
                </p>
              </div>
            </>
          ) : (
            <>
              {otherUser.avatar_url ? (
                <img src={otherUser.avatar_url} alt={otherUser.name} className={styles.avatar} />
              ) : (
                <div className={styles.avatarPlaceholder}>
                  {otherUser.name?.charAt(0)?.toUpperCase() || '?'}
                </div>
              )}
              <div>
                <h3>{otherUser.name || 'Unknown User'}</h3>
                {otherUser.headline && (
                  <p className={styles.headline}>{otherUser.headline}</p>
                )}
              </div>
            </>
          )}
        </div>
        
        {/* Typing indicators */}
        {typingUsers.length > 0 && (
          <div className={styles.typingIndicator}>
            {typingUsers.map((userId, index) => (
              <span key={userId} className={styles.typingUser}>
                {index === 0 && typingUsers.length === 1 ? 'is typing' : ''}
                {index === 0 && typingUsers.length > 1 && typingUsers.length < 3 ? 'is typing' : ''}
                {index === 0 && typingUsers.length >= 3 && "are typing"}
                {index > 0 && index < typingUsers.length - 1 && ', '}
                {index === typingUsers.length - 1 && typingUsers.length > 1 && ' and '}
                {index === typingUsers.length - 1 && typingUsers.length > 1 && (
                  // We would need to fetch user names here - simplified for now
                  ''
                )}
              </span>
            ))}
            {typingUsers.length === 1 && (
              <span>is typing...</span>
            )}
            {typingUsers.length > 1 && (
              <span>are typing...</span>
            )}
          </div>
        )}
      </div>

      {/* Pinned Messages Section (for groups) */}
      {isGroup && pinnedMessages.length > 0 && (
        <div className={styles.pinnedSection}>
          <div className={styles.pinnedHeader}>
            <span>📌 Pinned Messages</span>
          </div>
          {pinnedMessages.slice(0, 3).map((pinned) => (
            <div key={pinned.id} className={styles.pinnedItem}>
              <span className={styles.pinnedContent}>
                {pinned.content?.substring(0, 50)}...
              </span>
              <span className={styles.pinnedMeta}>
                by {pinned.sender_name || 'Unknown'}
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Messages Area */}
      <div className={styles.messagesArea}>
        {hasMore && (
          <div className={styles.loadMore}>
            <button 
              onClick={onLoadMore}
              disabled={loadingMore}
              className={styles.loadMoreBtn}
            >
              {loadingMore ? 'Loading...' : 'Load earlier messages'}
            </button>
          </div>
        )}

        {loadingMore && (
          <div className={styles.loadingMore}>
            <div className={styles.smallSpinner} />
          </div>
        )}

        <div className={styles.messagesList}>
          {messages.map((message, index) => {
            const isOwn = message.sender_id === currentUserId;
            const showDateDivider = index === messages.length - 1 || 
              formatDate(message.created_at) !== formatDate(messages[index + 1]?.created_at);
            
            // Get sender info for group messages
            const senderInfo = !isOwn && !isGroup && otherUser;
            let senderName = null;
            let senderAvatar = null;
            
            if (isGroup && !isOwn) {
              // For group messages, we would need to fetch sender info from message or users collection
              // Simplified: using placeholder
              senderName = message.sender_id ? `User ${message.sender_id.substring(0, 8)}` : 'Unknown';
              senderAvatar = null; // Would need to fetch from users collection
            } else if (!isGroup && !isOwn) {
              senderName = otherUser.name;
              senderAvatar = otherUser.avatar_url;
            }
            
            return (
              <React.Fragment key={message.id}>
                {showDateDivider && (
                  <div className={styles.dateDivider}>
                    <span>{formatDate(message.created_at)}</span>
                  </div>
                )}
                <MessageBubble
                  message={message}
                  isOwn={isOwn}
                  senderName={senderName}
                  senderAvatar={senderAvatar}
                  onActionClick={handleMessageAction}
                  onReply={handleReply}
                  onEdit={handleEdit}
                  onForward={handleForward}
                  onPin={handlePin}
                  showReplyIndicator={true}
                />
              </React.Fragment>
            );
          })}
          <div ref={messagesEndRef} />
        </div>

        {/* Reply preview */}
        {replyingTo && (
          <div className={styles.replyPreview}>
            <div className={styles.replyPreviewContent}>
              <span className={styles.replyPreviewLabel}>Replying to</span>
              <span className={styles.replyPreviewText}>
                {replyingTo.content?.substring(0, 100)}...
              </span>
            </div>
            <button 
              className={styles.cancelReply}
              onClick={cancelReply}
            >
              ×
            </button>
          </div>
        )}

        {/* Edit mode */}
        {editingMessage && (
          <div className={styles.editMode}>
            <div className={styles.editHeader}>
              <span>Editing message</span>
              <button onClick={cancelEdit}>Cancel</button>
            </div>
            <textarea
              value={editContent}
              onChange={(e) => setEditContent(e.target.value)}
              className={styles.editTextarea}
              autoFocus
            />
            <button 
              className={styles.saveEditBtn}
              onClick={handleSaveEdit}
              disabled={!editContent.trim()}
            >
              Save
            </button>
          </div>
        )}

        {/* Forward dialog */}
        {showForwardDialog && (
          <div className={styles.forwardDialog}>
            <div className={styles.forwardDialogContent}>
              <h4>Forward Message</h4>
              <p className={styles.forwardOriginal}>
                "{forwardingMessage?.content?.substring(0, 100)}..."
              </p>
              <input
                type="text"
                placeholder="Enter user ID or group ID"
                value={forwardSearch}
                onChange={(e) => setForwardSearch(e.target.value)}
                className={styles.forwardInput}
              />
              <div className={styles.forwardActions}>
                <button onClick={() => setShowForwardDialog(false)}>Cancel</button>
                <button 
                  onClick={handleForwardSubmit}
                  disabled={!forwardSearch.trim()}
                  className={styles.forwardSubmitBtn}
                >
                  Forward
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Message Actions Menu */}
        {showActions && selectedMessage && (
          <div 
            className={styles.actionsMenu}
            onClick={(e) => e.stopPropagation()}
          >
            <button onClick={() => handleMessageAction(selectedMessage, 'delete')}>
              Delete
            </button>
            <button onClick={() => { setShowActions(false); setSelectedMessage(null); }}>
              Cancel
            </button>
          </div>
        )}
      </div>

      {/* Message Input */}
      <MessageInput 
        onSendMessage={onSendMessage}
        isGroup={isGroup}
        groupId={isGroup ? conversation.id : null}
        replyingTo={replyingTo}
        onCancelReply={cancelReply}
        editingMessage={editingMessage}
        editContent={editContent}
        onEditChange={setEditContent}
        onSaveEdit={handleSaveEdit}
        onCancelEdit={cancelEdit}
      />
    </div>
  );
};

export default ConversationView;
