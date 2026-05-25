import React, { useState, useRef, useEffect } from 'react';
import { messagesAPI } from '../../lib/api';
import styles from './MessageInput.module.css';

const MessageInput = ({ 
  onSendMessage, 
  isGroup = false, 
  groupId = null,
  replyingTo = null,
  onCancelReply = null,
  editingMessage = null,
  editContent = '',
  onEditChange = null,
  onSaveEdit = null,
  onCancelEdit = null
}) => {
  const [message, setMessage] = useState('');
  const [mediaFiles, setMediaFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState(null);
  
  const fileInputRef = useRef(null);
  const textareaRef = useRef(null);

  // Sync with editContent when editing
  useEffect(() => {
    if (editingMessage && onEditChange) {
      setMessage(editContent);
    }
  }, [editingMessage, editContent]);

  // Clear message when not editing
  useEffect(() => {
    if (!editingMessage) {
      setMessage('');
    }
  }, [editingMessage]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!message.trim() && mediaFiles.length === 0) return;
    
    let mediaUrls = [];
    
    // Upload media first if any
    if (mediaFiles.length > 0) {
      setUploading(true);
      setError(null);
      
      try {
        const uploadPromises = mediaFiles.map(file => 
          messagesAPI.uploadMedia(file, (progressEvent) => {
            const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            setUploadProgress(progress);
          })
        );
        
        const uploadResults = await Promise.all(uploadPromises);
        mediaUrls = uploadResults.map(res => res.url);
      } catch (err) {
        setError(err.message || 'Failed to upload media');
        setUploading(false);
        return;
      }
    }
    
    // Send message or save edit
    try {
      if (editingMessage && onSaveEdit) {
        // Edit existing message
        await onSaveEdit();
      } else {
        // Send new message or reply
        if (isGroup && groupId) {
          await onSendMessage(message.trim(), mediaUrls, groupId);
        } else {
          await onSendMessage(message.trim(), mediaUrls);
        }
      }
      setMessage('');
      setMediaFiles([]);
      setError(null);
      setUploadProgress(0);
      
      // Reset textarea height
      if (textareaRef.current) {
        textareaRef.current.style.height = 'auto';
      }
    } catch (err) {
      setError(err.message || 'Failed to send message');
    } finally {
      setUploading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleTextareaChange = (e) => {
    const value = e.target.value;
    setMessage(value);
    if (onEditChange) {
      onEditChange(value);
    }
    
    // Auto-resize textarea
    e.target.style.height = 'auto';
    e.target.style.height = Math.min(e.target.scrollHeight, 150) + 'px';
  };

  const handleFileSelect = (e) => {
    const files = Array.from(e.target.files);
    const validFiles = files.filter(file => {
      const maxSize = 50 * 1024 * 1024; // 50MB
      const allowedTypes = ['image/', 'video/', 'application/pdf', 'application/msword', 
                           'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
      
      if (file.size > maxSize) {
        setError(`File ${file.name} is too large (max 50MB)`);
        return false;
      }
      
      const isValidType = allowedTypes.some(type => file.type.startsWith(type) || file.type === type);
      if (!isValidType) {
        setError(`File type not supported: ${file.name}`);
        return false;
      }
      
      return true;
    });
    
    setMediaFiles(prev => [...prev, ...validFiles]);
    setError(null);
    
    // Reset file input
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const removeMedia = (index) => {
    setMediaFiles(prev => prev.filter((_, i) => i !== index));
  };

  const getMediaPreview = (file, index) => {
    if (file.type.startsWith('image/')) {
      return (
        <div key={index} className={styles.mediaPreview}>
          <img 
            src={URL.createObjectURL(file)} 
            alt={`Preview ${index}`}
            onClick={() => setMediaFiles(prev => prev.filter((_, i) => i !== index))}
          />
          <button 
            className={styles.removeMedia}
            onClick={() => removeMedia(index)}
          >
            ×
          </button>
        </div>
      );
    } else {
      return (
        <div key={index} className={styles.filePreview}>
          <span className={styles.fileIcon}>📎</span>
          <span className={styles.fileName}>{file.name}</span>
          <button 
            className={styles.removeMedia}
            onClick={() => removeMedia(index)}
          >
            ×
          </button>
        </div>
      );
    }
  };

  return (
    <form onSubmit={handleSubmit} className={styles.container}>
      {/* Reply preview */}
      {replyingTo && (
        <div className={styles.replyPreview}>
          <div className={styles.replyPreviewContent}>
            <span className={styles.replyPreviewLabel}>Replying to</span>
            <span className={styles.replyPreviewText}>
              {replyingTo.content?.substring(0, 100)}...
            </span>
          </div>
          {onCancelReply && (
            <button 
              type="button"
              className={styles.cancelReply}
              onClick={onCancelReply}
            >
              ×
            </button>
          )}
        </div>
      )}

      {/* Media Previews */}
      {mediaFiles.length > 0 && (
        <div className={styles.mediaPreviews}>
          {mediaFiles.map((file, index) => getMediaPreview(file, index))}
        </div>
      )}

      {/* Upload Progress */}
      {uploading && (
        <div className={styles.progressBar}>
          <div 
            className={styles.progressFill}
            style={{ width: `${uploadProgress}%` }}
          />
          <span className={styles.progressText}>{uploadProgress}%</span>
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className={styles.error}>
          {error}
          <button type="button" onClick={() => setError(null)}>×</button>
        </div>
      )}

      {/* Input Area */}
      <div className={styles.inputArea}>
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept="image/*,video/*,.pdf,.doc,.docx"
          onChange={handleFileSelect}
          className={styles.fileInput}
          id="message-file-input"
        />
        
        <label htmlFor="message-file-input" className={styles.attachBtn}>
          📎
        </label>
        
        <textarea
          ref={textareaRef}
          value={message}
          onChange={handleTextareaChange}
          onKeyDown={handleKeyDown}
          placeholder={editingMessage ? "Edit message..." : replyingTo ? "Reply..." : "Type a message..."}
          className={styles.textarea}
          rows={1}
          disabled={uploading}
        />
        
        {editingMessage ? (
          <>
            <button
              type="button"
              onClick={onCancelEdit}
              className={styles.cancelBtn}
              disabled={uploading}
            >
              Cancel
            </button>
            <button
              type="submit"
              className={styles.saveBtn}
              disabled={!message.trim() || uploading}
            >
              Save
            </button>
          </>
        ) : (
          <button
            type="submit"
            className={styles.sendBtn}
            disabled={(!message.trim() && mediaFiles.length === 0) || uploading}
          >
            {uploading ? '...' : '➤'}
          </button>
        )}
      </div>
    </form>
  );
};

export default MessageInput;
