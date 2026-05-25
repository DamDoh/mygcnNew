import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { crisisAPI } from '../../lib/api';
import CrisisResourceModal from './CrisisResourceModal';
import CrisisPlaybookPanel from './CrisisPlaybookPanel';
import styles from './ModeratorCrisisDashboard.module.css';

const ModeratorCrisisDashboard = () => {
  const { user } = useAuth();
  const [flags, setFlags] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ status: '', severity: '', reason: '' });
  const [selectedFlag, setSelectedFlag] = useState(null);
  const [showResources, setShowResources] = useState(false);
  const [showPlaybook, setShowPlaybook] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [flagsRes, statsRes] = await Promise.all([
        crisisAPI.getFlags(filter),
        crisisAPI.getDashboardStats()
      ]);
      setFlags(flagsRes.data || []);
      setStats(statsRes);
    } catch (err) {
      console.error('Failed to fetch crisis data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateFlag = async (flagId, updateData) => {
    try {
      await crisisAPI.updateFlag(flagId, updateData);
      fetchData();
      setSelectedFlag(null);
    } catch (err) {
      console.error('Failed to update flag:', err);
    }
  };

  const handleEscalate = async (flagId, reason) => {
    try {
      await crisisAPI.escalateFlag(flagId, reason);
      fetchData();
    } catch (err) {
      console.error('Failed to escalate flag:', err);
    }
  };

  const getSeverityClass = (severity) => {
    switch (severity) {
      case 'critical': return styles.critical;
      case 'high': return styles.high;
      case 'medium': return styles.medium;
      default: return styles.low;
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleString();
  };

  if (loading) {
    return <div className={styles.loading}>Loading crisis dashboard...</div>;
  }

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <h1>Crisis Management Dashboard</h1>
        {stats && (
          <div className={styles.statsGrid}>
            <div className={styles.statCard}>
              <span className={styles.statValue}>{stats.pending_flags}</span>
              <span className={styles.statLabel}>Pending</span>
            </div>
            <div className={styles.statCard}>
              <span className={styles.statValue}>{stats.high_severity_count}</span>
              <span className={styles.statLabel}>High/Critical</span>
            </div>
            <div className={styles.statCard}>
              <span className={styles.statValue}>{stats.resolved_today}</span>
              <span className={styles.statLabel}>Resolved Today</span>
            </div>
          </div>
        )}
      </div>

      {/* Filters */}
      <div className={styles.filters}>
        <select
          value={filter.status}
          onChange={(e) => setFilter({ ...filter, status: e.target.value })}
        >
          <option value="">All Statuses</option>
          <option value="pending">Pending</option>
          <option value="reviewing">Reviewing</option>
          <option value="resolved">Resolved</option>
          <option value="dismissed">Dismissed</option>
        </select>
        <select
          value={filter.severity}
          onChange={(e) => setFilter({ ...filter, severity: e.target.value })}
        >
          <option value="">All Severities</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="critical">Critical</option>
        </select>
        <select
          value={filter.reason}
          onChange={(e) => setFilter({ ...filter, reason: e.target.value })}
        >
          <option value="">All Reasons</option>
          <option value="self_harm">Self Harm</option>
          <option value="suicide">Suicide</option>
          <option value="abuse">Abuse</option>
          <option value="trafficking">Human Trafficking</option>
          <option value="other">Other</option>
        </select>
        <button className={styles.refreshBtn} onClick={fetchData}>
          Refresh
        </button>
      </div>

      {/* Flags Table */}
      <div className={styles.tableContainer}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th>Severity</th>
              <th>Reason</th>
              <th>Content Type</th>
              <th>Flagged By</th>
              <th>Created</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {flags.map((flag) => (
              <tr key={flag.id} className={getSeverityClass(flag.severity)}>
                <td>
                  <span className={`${styles.badge} ${styles[flag.severity]}`}>
                    {flag.severity}
                  </span>
                </td>
                <td>{flag.reason.replace('_', ' ')}</td>
                <td>{flag.content_type}</td>
                <td>{flag.flagged_by}</td>
                <td>{formatDate(flag.created_at)}</td>
                <td>{flag.status}</td>
                <td>
                  <button
                    className={styles.viewBtn}
                    onClick={() => setSelectedFlag(flag)}
                  >
                    Review
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Flag Detail Modal */}
      {selectedFlag && (
        <div className={styles.modalOverlay} onClick={() => setSelectedFlag(null)}>
          <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <h2>Review Crisis Flag</h2>
              <button onClick={() => setSelectedFlag(null)}>×</button>
            </div>

            <div className={styles.modalContent}>
              <div className={styles.flagDetails}>
                <p><strong>ID:</strong> {selectedFlag.id}</p>
                <p><strong>Content Type:</strong> {selectedFlag.content_type}</p>
                <p><strong>Content ID:</strong> {selectedFlag.content_id}</p>
                <p><strong>Reason:</strong> {selectedFlag.reason}</p>
                <p><strong>Severity:</strong> {selectedFlag.severity}</p>
                <p><strong>Status:</strong> {selectedFlag.status}</p>
                <p><strong>Flagged By:</strong> {selectedFlag.flagged_by}</p>
                <p><strong>Created:</strong> {formatDate(selectedFlag.created_at)}</p>
                {selectedFlag.notes && (
                  <p><strong>User Note:</strong> {selectedFlag.notes}</p>
                )}
                {selectedFlag.moderator_id && (
                  <p><strong>Assigned To:</strong> {selectedFlag.moderator_id}</p>
                )}
              </div>

              <div className={styles.actions}>
                {selectedFlag.status === 'pending' && (
                  <>
                    <button
                      className={styles.assignBtn}
                      onClick={() => {
                        // Assign to current user
                        handleUpdateFlag(selectedFlag.id, {
                          moderator_id: user.id,
                          status: 'reviewing'
                        });
                      }}
                    >
                      Assign to Me
                    </button>
                    <button
                      className={styles.escalateBtn}
                      onClick={() => {
                        const reason = prompt('Escalation reason:');
                        if (reason) handleEscalate(selectedFlag.id, reason);
                      }}
                    >
                      Escalate
                    </button>
                    <button
                      className={styles.resolveBtn}
                      onClick={() => {
                        const notes = prompt('Resolution notes:');
                        if (notes !== null) {
                          handleUpdateFlag(selectedFlag.id, {
                            status: 'resolved',
                            notes
                          });
                        }
                      }}
                    >
                      Mark Resolved
                    </button>
                    <button
                      className={styles.dismissBtn}
                      onClick={() => {
                        if (confirm('Dismiss this flag?')) {
                          handleUpdateFlag(selectedFlag.id, { status: 'dismissed' });
                        }
                      }}
                    >
                      Dismiss
                    </button>
                  </>
                )}
                <button
                  className={styles.resourcesBtn}
                  onClick={() => setShowResources(true)}
                >
                  View Resources
                </button>
                <button
                  className={styles.playbookBtn}
                  onClick={() => setShowPlaybook(true)}
                >
                  View Playbook
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Resources Modal */}
      {showResources && (
        <CrisisResourceModal
          resources={crisisAPI.getResources()}
          onClose={() => setShowResources(false)}
        />
      )}

      {/* Playbook Panel */}
      {showPlaybook && selectedFlag && (
        <CrisisPlaybookPanel
          reason={selectedFlag.reason}
          severity={selectedFlag.severity}
          onClose={() => setShowPlaybook(false)}
        />
      )}
    </div>
  );
};

export default ModeratorCrisisDashboard;
