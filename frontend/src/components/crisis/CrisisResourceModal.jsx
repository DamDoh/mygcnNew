import React from 'react';
import styles from './CrisisResourceModal.module.css';

const CrisisResourceModal = ({ resources, onClose }) => {
  const { country, helplines, text_lines, chat_lines, urgent_message } = resources;

  const handleCall = (phone) => {
    window.location.href = `tel:${phone}`;
  };

  const handleText = (number) => {
    // For SMS links
    window.location.href = `sms:${number}`;
  };

  return (
    <div className={styles.overlay} onClick={onClose}>
      <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
        <div className={styles.header}>
          <h2>Crisis Resources for {country}</h2>
          <button className={styles.closeBtn} onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>

        {urgent_message && (
          <div className={styles.urgent}>
            <span className={styles.urgentIcon}>⚠️</span>
            <p>{urgent_message}</p>
          </div>
        )}

        <div className={styles.content}>
          {/* Helplines Section */}
          {helplines && helplines.length > 0 && (
            <section className={styles.section}>
              <h3>📞 Phone Helplines</h3>
              <div className={styles.resourceList}>
                {helplines.map((helpline, idx) => (
                  <div key={idx} className={styles.resourceCard}>
                    <div className={styles.resourceHeader}>
                      <h4>{helpline.name}</h4>
                      {helpline.available_24_7 && (
                        <span className={styles.badge}>24/7</span>
                      )}
                    </div>
                    <p className={styles.description}>{helpline.description}</p>
                    {helpline.phone && (
                      <button
                        className={styles.actionBtn}
                        onClick={() => handleCall(helpline.phone)}
                      >
                        📞 {helpline.phone}
                      </button>
                    )}
                    {helpline.website && (
                      <a
                        href={helpline.website}
                        target="_blank"
                        rel="noopener noreferrer"
                        className={styles.linkBtn}
                      >
                        🌐 Visit Website
                      </a>
                    )}
                    {helpline.languages && helpline.languages.length > 0 && (
                      <div className={styles.languages}>
                        Languages: {helpline.languages.join(', ')}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* Text Lines Section */}
          {text_lines && text_lines.length > 0 && (
            <section className={styles.section}>
              <h3>💬 Text Lines</h3>
              <div className={styles.resourceList}>
                {text_lines.map((line, idx) => (
                  <div key={idx} className={styles.resourceCard}>
                    <div className={styles.resourceHeader}>
                      <h4>{line.name}</h4>
                      {line.available_24_7 && (
                        <span className={styles.badge}>24/7</span>
                      )}
                    </div>
                    <p className={styles.description}>{line.description}</p>
                    <button
                      className={styles.actionBtn}
                      onClick={() => handleText(line.number)}
                    >
                      📱 Text: {line.number}
                    </button>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* Chat Lines Section */}
          {chat_lines && chat_lines.length > 0 && (
            <section className={styles.section}>
              <h3>💭 Online Chat</h3>
              <div className={styles.resourceList}>
                {chat_lines.map((chat, idx) => (
                  <div key={idx} className={styles.resourceCard}>
                    <div className={styles.resourceHeader}>
                      <h4>{chat.name}</h4>
                      {chat.available_24_7 && (
                        <span className={styles.badge}>24/7</span>
                      )}
                    </div>
                    <p className={styles.description}>{chat.description}</p>
                    <a
                      href={chat.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={styles.linkBtn}
                    >
                      💬 Start Chat
                    </a>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>

        <div className={styles.footer}>
          <p className={styles.disclaimer}>
            If you are in immediate danger, please call emergency services (911 in US/Canada, 999 in UK, 112 in EU)
          </p>
        </div>
      </div>
    </div>
  );
};

export default CrisisResourceModal;
