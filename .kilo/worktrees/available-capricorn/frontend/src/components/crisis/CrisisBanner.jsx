import React, { useState, useEffect } from 'react';
import { crisisAPI } from '../../lib/api';
import CrisisResourceModal from './CrisisResourceModal';
import styles from './CrisisBanner.module.css';

const CrisisBanner = ({ countryCode, onDismiss }) => {
  const [resources, setResources] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    fetchResources();
  }, [countryCode]);

  const fetchResources = async () => {
    try {
      const data = await crisisAPI.getResources(countryCode);
      setResources(data);
    } catch (err) {
      console.error('Failed to fetch crisis resources:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDismiss = () => {
    setDismissed(true);
    if (onDismiss) onDismiss();
  };

  if (dismissed || loading || !resources) return null;

  const urgentMessage = resources.urgent_message || 
    "If you are in immediate danger, please call emergency services (911 in US/Canada, 999 in UK, 112 in EU)";

  return (
    <>
      <div className={styles.banner}>
        <div className={styles.icon}>🚨</div>
        <div className={styles.content}>
          <h3>Crisis Support Available</h3>
          <p>You're not alone. Help is available 24/7.</p>
        </div>
        <div className={styles.actions}>
          <button
            className={styles.primaryBtn}
            onClick={() => setShowModal(true)}
          >
            Get Help Now
          </button>
          <button
            className={styles.secondaryBtn}
            onClick={handleDismiss}
          >
            Dismiss
          </button>
        </div>
      </div>

      {showModal && (
        <CrisisResourceModal
          resources={resources}
          onClose={() => setShowModal(false)}
        />
      )}
    </>
  );
};

export default CrisisBanner;
