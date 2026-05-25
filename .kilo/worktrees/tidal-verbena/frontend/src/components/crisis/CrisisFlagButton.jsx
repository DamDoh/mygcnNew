import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useTranslation } from 'react-i18next';
import { crisisAPI } from '../../lib/api';
import styles from './CrisisFlagButton.module.css';

const CrisisFlagButton = ({ contentType, contentId, onFlagSubmitted }) => {
  const { user } = useAuth();
  const { t } = useTranslation();
  const [showModal, setShowModal] = useState(false);
  const [reason, setReason] = useState('');
  const [severity, setSeverity] = useState('medium');
  const [note, setNote] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);

  const reasons = [
    { value: 'self_harm', label: t('crisis.reasons.selfHarm'), description: t('crisis.reasons.selfHarmDesc') },
    { value: 'suicide', label: t('crisis.reasons.suicide'), description: t('crisis.reasons.suicideDesc') },
    { value: 'abuse', label: t('crisis.reasons.abuse'), description: t('crisis.reasons.abuseDesc') },
    { value: 'trafficking', label: t('crisis.reasons.trafficking'), description: t('crisis.reasons.traffickingDesc') },
    { value: 'other', label: t('crisis.reasons.other'), description: t('crisis.reasons.otherDesc') },
  ];

  const severities = [
    { value: 'low', label: t('crisis.severity.low') },
    { value: 'medium', label: t('crisis.severity.medium') },
    { value: 'high', label: t('crisis.severity.high') },
    { value: 'critical', label: t('crisis.severity.critical') },
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!reason) {
      setError('Please select a reason');
      return;
    }

    setSubmitting(true);
    setError(null);

    try {
      await crisisAPI.flagContent(contentType, contentId, reason, severity, note);
      setSuccess(true);
      setShowModal(false);
      if (onFlagSubmitted) onFlagSubmitted();
    } catch (err) {
      setError(err.message || 'Failed to submit flag');
    } finally {
      setSubmitting(false);
    }
  };

  if (!user) return null;

  return (
    <>
      <button
        className={styles.flagButton}
        onClick={() => setShowModal(true)}
        title={t('crisis.flagTitle')}
        aria-label={t('crisis.flagAria')}
        type="button"
      >
        🚨
        <span>Flag Crisis</span>
      </button>

      {showModal && (
        <div className={styles.modalOverlay} onClick={() => setShowModal(false)}>
          <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
            <div className={styles.header}>
              <h2>{t('crisis.modalTitle')}</h2>
              <button 
                className={styles.closeBtn}
                onClick={() => setShowModal(false)}
                aria-label="Close"
              >
                ×
              </button>
            </div>

            {success ? (
              <div className={styles.success}>
                <div className={styles.successIcon}>{t('crisis.checkmark')}</div>
                <h3>{t('crisis.thankYou')}</h3>
                <p>{t('crisis.submitConfirmation')}</p>
                <p className={styles.helpNote}>
                  If this is an emergency, please call emergency services immediately.
                </p>
                <button 
                  className={styles.primaryBtn}
                  onClick={() => setShowModal(false)}
                >
                  Close
                </button>
              </div>
            ) : (
              <form onSubmit={handleSubmit}>
                <div className={styles.formGroup}>
                  <label>{t('crisis.flagReasonLabel')}</label>
                  <div className={styles.reasonOptions}>
                    {reasons.map((r) => (
                      <label
                        key={r.value}
                        className={`${styles.reasonOption} ${reason === r.value ? styles.selected : ''}`}
                      >
                        <input
                          type="radio"
                          name="reason"
                          value={r.value}
                          checked={reason === r.value}
                          onChange={(e) => setReason(e.target.value)}
                        />
                        <div>
                          <strong>{r.label}</strong>
                          <span>{r.description}</span>
                        </div>
                      </label>
                    ))}
                  </div>
                </div>

                <div className={styles.formGroup}>
                  <label htmlFor="severity">{t('crisis.severityLabel')}</label>
                  <select
                    id="severity"
                    value={severity}
                    onChange={(e) => setSeverity(e.target.value)}
                    className={styles.select}
                  >
                    {severities.map((s) => (
                      <option key={s.value} value={s.value}>
                        {s.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className={styles.formGroup}>
                  <label htmlFor="note">{t('crisis.notesLabel')}</label>
                  <textarea
                    id="note"
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                    placeholder={t('crisis.notesPlaceholder')}
                    rows={3}
                    className={styles.textarea}
                  />
                </div>

                {error && <div className={styles.error}>{t('crisis.errorPrefix')}: {error}</div>}

                <div className={styles.actions}>
                  <button
                    type="button"
                    onClick={() => setShowModal(false)}
                    className={styles.secondaryBtn}
                    disabled={submitting}
                  >
                    {t('common.cancel')}
                  </button>
                  <button
                    type="submit"
                    className={styles.primaryBtn}
                    disabled={submitting}
                  >
                    {submitting ? t('crisis.submitting') : t('crisis.submitReport')}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </>
  );
};

export default CrisisFlagButton;
