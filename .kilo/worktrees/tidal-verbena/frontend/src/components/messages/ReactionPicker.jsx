import React, { useState, useEffect, useRef } from 'react';
import { messagesAPI } from '../../lib/api';
import styles from './ReactionPicker.module.css';

const REACTIONS = ['👍', '❤️', '😂', '😮', '😢', '😡', '🎉', '🔥', '💯', '🙏'];

const ReactionPicker = ({ messageId, position, onClose }) => {
  const [show, setShow] = useState(false);
  const pickerRef = useRef(null);

  useEffect(() => {
    // Trigger animation after mount
    requestAnimationFrame(() => setShow(true));
  }, []);

  const handleReactionSelect = async (emoji) => {
    try {
      await messagesAPI.addReaction(messageId, emoji);
      onClose();
    } catch (err) {
      console.error('Failed to add reaction:', err);
    }
  };

  // Close on outside click
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (pickerRef.current && !pickerRef.current.contains(e.target)) {
        onClose();
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [onClose]);

  return (
    <div 
      ref={pickerRef}
      className={styles.picker}
      style={{
        left: position.x,
        top: position.y,
        opacity: show ? 1 : 0,
        transform: show ? 'translate(-50%, -100%) scale(1)' : 'translate(-50%, -100%) scale(0.8)'
      }}
    >
      <div className={styles.reactions}>
        {REACTIONS.map((emoji) => (
          <button
            key={emoji}
            className={styles.reactionBtn}
            onClick={() => handleReactionSelect(emoji)}
            title={emoji}
          >
            {emoji}
          </button>
        ))}
      </div>
    </div>
  );
};

export default ReactionPicker;
