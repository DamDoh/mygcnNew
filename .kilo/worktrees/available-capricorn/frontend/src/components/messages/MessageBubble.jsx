import React, { useState, useRef, useEffect } from 'react';
import styles from './MessageBubble.module.css';

const MessageBubble = ({ 
  message, 
  isOwn, 
  onActionClick, 
  onReply,
  onEdit,
  onForward,
  onPin,
  senderName, 
  senderAvatar,
  showReplyIndicator = true 
}) => {
  const [showMedia, setShowMedia] = useState(false);
  const [currentMediaIndex, setCurrentMediaIndex] = useState(0);
  const [imageErrors, setImageErrors] = useState({});
  const [showContextMenu, setShowContextMenu] = useState(false);
  const [contextMenuPosition, setContextMenuPosition] = useState({ x: 0, y: 0 });
  const [isLongPress, setIsLongPress] = useState(false);
  const longPressTimer = useRef(null);
  const bubbleRef = useRef(null);

  const formatTime = (dateString) => {
    if (!dateString) return '';
    return new Date(dateString).toLocaleTimeString([], { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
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

  const getMediaType = (url) => {
    const ext = url.split('.').pop()?.toLowerCase();
    const imageExts = ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg'];
    const videoExts = ['mp4', 'webm', 'mov', 'avi', 'mkv'];
    
    if (imageExts.includes(ext)) return 'image';
    if (videoExts.includes(ext)) return 'video';
    return 'file';
  };

  const renderMedia = (urls) => {
    if (!urls || urls.length === 0) return null;

    return (
      <div className={styles.mediaContainer}>
        {urls.map((url, index) => {
          const mediaType = getMediaType(url);
          
          if (mediaType === 'image') {
            return (
              <div key={index} className={styles.mediaItem}>
                <img
                  src={url}
                  alt={`Shared image ${index + 1}`}
                  className={styles.mediaImage}
                  onClick={(e) => {
                    e.stopPropagation();
                    setCurrentMediaIndex(index);
                    setShowMedia(true);
                  }}
                  onError={() => setImageErrors(prev => ({ ...prev, [index]: true }))}
                />
                {imageErrors[index] && (
                  <div className={styles.mediaError}>
                    Failed to load image
                  </div>
                )}
              </div>
            );
          } else if (mediaType === 'video') {
            return (
              <div key={index} className={styles.mediaItem}>
                <video
                  src={url}
                  controls
                  className={styles.mediaVideo}
                />
              </div>
            );
          } else {
            return (
              <a
                key={index}
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className={styles.fileLink}
                onClick={(e) => e.stopPropagation()}
              >
                📎 {url.split('/').pop() || 'Attachment'}
              </a>
            );
          }
        })}
      </div>
    );
  };

  const renderReactions = (reactions) => {
    if (!reactions || reactions.length === 0) return null;
    
    // Group reactions by type
    const reactionGroups = {};
    reactions.forEach(reaction => {
      const type = reaction.reaction;
      if (!reactionGroups[type]) {
        reactionGroups[type] = [];
      }
      reactionGroups[type].push(reaction);
    });
    
    return (
      <div className={styles.reactionsContainer}>
        {Object.entries(reactionGroups).map(([reactionType, reactionList]) => (
          <div key={reactionType} className={styles.reactionGroup}>
            <span className={styles.reactionEmoji}>{reactionType}</span>
            <span className={styles.reactionCount}>{reactionList.length}</span>
            {/* Show avatars of users who reacted (up to 3) */}
            <div className={styles.reactionAvatars}>
              {reactionList.slice(0, 3).map((reaction, index) => (
                <img 
                  key={index} 
                  src={`https://ui-avatars.com/api/?name=${reaction.user_id.substring(0, 2)}&background=random`}
                  alt={`User ${reaction.user_id}`}
                  className={styles.reactionAvatar}
                />
              ))}
              {reactionList.length > 3 && (
                <span className={styles.reactionMore}>
                  +{reactionList.length - 3}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    );
  };

  const renderReadReceipt = () => {
    if (!isOwn) return null;
    
    const { delivery_status, read_at, delivered_at } = message;
    
    // Determine status icon
    let statusIcon = '✓'; // sent
    let statusClass = styles.sent;
    
    if (delivery_status === 'delivered' || read_at) {
      statusIcon = '✓✓';
      statusClass = styles.delivered;
    }
    
    if (read_at) {
      statusClass = styles.read;
    }
    
    return (
      <span className={`${styles.status} ${statusClass}`}>
        {statusIcon}
      </span>
    );
  };

  const handleContextMenu = (e) => {
    e.preventDefault();
    const { clientX, clientY } = e;
    setContextMenuPosition({ x: clientX, y: clientY });
    setShowContextMenu(true);
  };

  const handleLongPressStart = (e) => {
    // Only for non-own messages (to avoid accidental edit triggers)
    if (!isOwn) {
      longPressTimer.current = setTimeout(() => {
        setIsLongPress(true);
        handleContextMenu(e);
      }, 500); // 500ms long press
    }
  };

  const handleLongPressEnd = () => {
    if (longPressTimer.current) {
      clearTimeout(longPressTimer.current);
      longPressTimer.current = null;
    }
    if (isLongPress) {
      setIsLongPress(false);
    }
  };

  const handleClick = (e) => {
    // If it's a long press, don't trigger click
    if (isLongPress) {
      setIsLongPress(false);
      return;
    }
    // For non-own messages, trigger action menu on click
    if (!isOwn && onActionClick) {
      onActionClick(message.id);
    }
  };

  // Close context menu when clicking outside
  useEffect(() => {
    const handleClickOutside = () => {
      if (showContextMenu) {
        setShowContextMenu(false);
      }
    };
    
    if (showContextMenu) {
      document.addEventListener('click', handleClickOutside);
      return () => document.removeEventListener('click', handleClickOutside);
    }
  }, [showContextMenu]);

  const getDeliveryStatusText = () => {
    if (!isOwn) return '';
    const { delivery_status, read_at, delivered_at } = message;
    if (read_at) return 'Read';
    if (delivered_at || delivery_status === 'delivered') return 'Delivered';
    return 'Sent';
  };

  return (
    <div 
      ref={bubbleRef}
      className={`${styles.messageBubble} ${isOwn ? styles.own : styles.other} ${!isOwn && !senderName ? styles.groupMessage : ''}`}
      onClick={handleClick}
      onContextMenu={handleContextMenu}
      onMouseDown={handleLongPressStart}
      onMouseUp={handleLongPressEnd}
      onMouseLeave={handleLongPressEnd}
      onTouchStart={handleLongPressStart}
      onTouchEnd={handleLongPressEnd}
      style={{ cursor: !isOwn ? 'pointer' : 'default' }}
    >
      {/* Sender info for group messages */}
      {!isOwn && !senderName && senderAvatar ? (
        <div className={styles.groupMessageSender}>
          {senderAvatar ? (
            <img src={senderAvatar} alt={senderName || 'Unknown'} className={styles.groupMessageAvatar} />
          ) : (
            <div className={styles.groupMessageAvatarPlaceholder}>
              {senderName?.charAt(0)?.toUpperCase() || '?'}
            </div>
          )}
          <span className={styles.groupMessageSenderName}>{senderName || 'Unknown'}</span>
        </div>
      ) : null}
      
      {/* Reply indicator (if this message is a reply to another) */}
      {message.parent_message_id && showReplyIndicator && (
        <div className={styles.replyIndicator}>
          <span className={styles.replyIcon}>↩</span>
          <span className={styles.replyText}>Reply</span>
        </div>
      )}

      {/* Forwarded indicator */}
      {message.is_forward && (
        <div className={styles.forwardedIndicator}>
          <span className={styles.forwardedIcon}>↪</span>
          <span className={styles.forwardedText}>Forwarded</span>
        </div>
      )}

      {/* Pinned indicator */}
      {message.pinned && (
        <div className={styles.pinnedIndicator}>
          <span className={styles.pinnedIcon}>📌</span>
          <span className={styles.pinnedText}>Pinned</span>
        </div>
      )}

      {message.content && (
        <p className={styles.content}>{message.content}</p>
      )}
      
      {message.media_urls && renderMedia(message.media_urls)}
      
      {message.reactions && renderReactions(message.reactions)}
      
      <div className={styles.meta}>
        <span className={styles.time}>
          {formatTime(message.created_at)}
        </span>
        {message.edited_at && (
          <span className={styles.edited}>
            Edited
          </span>
        )}
        {renderReadReceipt()}
      </div>
    
    {/* Media lightbox */}
    {showMedia && message.media_urls?.[currentMediaIndex] && 
     getMediaType(message.media_urls[currentMediaIndex]) === 'image' && (
      <div 
        className={styles.mediaModal}
        onClick={() => setShowMedia(false)}
      >
        <img 
          src={message.media_urls[currentMediaIndex]} 
          alt="Full size" 
          onClick={(e) => e.stopPropagation()}
        />
        {message.media_urls.length > 1 && (
          <div className={styles.mediaNav}>
            <button 
              onClick={(e) => {
                e.stopPropagation();
                setCurrentMediaIndex(prev => 
                  prev === 0 ? message.media_urls.length - 1 : prev - 1
                );
              }}
            >
              ‹
            </button>
            <span>{currentMediaIndex + 1} / {message.media_urls.length}</span>
            <button 
              onClick={(e) => {
                e.stopPropagation();
                setCurrentMediaIndex(prev => 
                  prev === message.media_urls.length - 1 ? 0 : prev + 1
                );
              }}
            >
              ›
            </button>
          </div>
        )}
        <button 
          className={styles.closeModal}
          onClick={() => setShowMedia(false)}
        >
          ×
        </button>
      </div>
    )}

    {/* Context Menu */}
    {showContextMenu && (
      <>
        <div
          className={styles.contextMenu}
          style={{
            left: contextMenuPosition.x,
            top: contextMenuPosition.y
          }}
          onClick={(e) => e.stopPropagation()}
        >
          {!isOwn && (
            <button onClick={() => {
              if (onReply) onReply(message);
              setShowContextMenu(false);
            }}>
              ↩ Reply
            </button>
          )}
          
          {isOwn && message.edited_at === null && (
            <button onClick={() => {
              if (onEdit) onEdit(message);
              setShowContextMenu(false);
            }}>
              ✏️ Edit
            </button>
          )}
          
          <button onClick={() => {
            if (onForward) onForward(message);
            setShowContextMenu(false);
          }}>
            ↗ Forward
          </button>
          
          <button onClick={() => {
            if (onPin) onPin(message);
            setShowContextMenu(false);
          }}>
            {message.pinned ? '📌 Unpin' : '📌 Pin'}
          </button>
          
          <button onClick={() => {
            if (onActionClick) onActionClick(message.id, 'delete');
            setShowContextMenu(false);
          }} className={styles.deleteOption}>
            🗑 Delete
          </button>
        </div>
      </>
    )}
    </div>
  );
};

export default MessageBubble;
