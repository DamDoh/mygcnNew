import React, { useState, useEffect } from 'react';
import { crisisAPI } from '../../lib/api';
import styles from './CrisisPlaybookPanel.module.css';

const CrisisPlaybookPanel = ({ reason, severity, onClose }) => {
  const [playbook, setPlaybook] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPlaybook();
  }, [reason, severity]);

  const fetchPlaybook = async () => {
    try {
      const playbooks = await crisisAPI.getPlaybooks(reason);
      const matched = playbooks.data.find(p => p.severity === severity);
      setPlaybook(matched || null);
    } catch (err) {
      console.error('Failed to fetch playbook:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className={styles.loading}>Loading playbook...</div>;
  }

  if (!playbook) {
    return (
      <div className={styles.noPlaybook}>
        <p>No specific playbook found for this crisis type.</p>
        <button onClick={onClose}>Close</button>
      </div>
    );
  }

  return (
    <div className={styles.overlay} onClick={onClose}>
      <div className={styles.panel} onClick={(e) => e.stopPropagation()}>
        <div className={styles.header}>
          <h2>Crisis Response Playbook</h2>
          <div className={tags}>
            <span className={styles.reasonTag}>{playbook.trigger_reason.replace('_', ' ')}</span>
            <span className={`${styles.severityTag} ${styles[playbook.severity]}`}>
              {playbook.severity}
            </span>
          </div>
          <button className={styles.closeBtn} onClick={onClose}>×</button>
        </div>

        <div className={styles.content}>
          <div className={styles.escalationInfo}>
            <h4>Escalation Threshold</h4>
            <p>Auto-escalate after {playbook.escalation_threshold} flags</p>
            <h4>Auto-Notify Roles</h4>
            <p>{playbook.auto_notify.join(', ')}</p>
          </div>

          <div className={styles.steps}>
            <h3>Response Steps</h3>
            {playbook.steps.map((step, idx) => (
              <div key={idx} className={styles.step}>
                <div className={styles.stepNumber}>{step.step_number}</div>
                <div className={styles.stepContent}>
                  <h4>{step.action}</h4>
                  <p>{step.description}</p>
                  <div className={styles.stepMeta}>
                    <span className={styles.responsible}>
                      👤 {step.responsible_role.replace('_', ' ')}
                    </span>
                    {step.time_limit && (
                      <span className={styles.timeLimit}>
                        ⏱️ {step.time_limit} min
                      </span>
                    )}
                  </div>
                  {step.checklist && step.checklist.length > 0 && (
                    <ul className={styles.checklist}>
                      {step.checklist.map((item, i) => (
                        <li key={i}>✓ {item}</li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default CrisisPlaybookPanel;
