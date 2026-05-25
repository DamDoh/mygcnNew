import React from 'react';
import styles from './EmptyConversation.module.css';

const EmptyConversation = () => {
  return (
    <div className={styles.container}>
      <div className={styles.content}>
        <div className={styles.icon}>💬</div>
        <h2>Your Messages</h2>
        <p>Select a conversation from the sidebar to start chatting</p>
        <div className={styles.features}>
          <div className={styles.feature}>
            <span>🔒</span>
            <span>Private & Secure</span>
          </div>
          <div className={styles.feature}>
            <span>📎</span>
            <span>Share Photos & Files</span>
          </div>
          <div className={styles.feature}>
            <span>⚡</span>
            <span>Real-time Updates</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default EmptyConversation;
