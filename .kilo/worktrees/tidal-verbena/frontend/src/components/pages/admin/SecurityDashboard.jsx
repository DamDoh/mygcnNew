import React, { useState, useEffect } from 'react';
import AdminDashboardLayout from './AdminDashboardLayout';
import { adminAPI } from '../../../lib/api';
import './AdminDashboard.css';

const SecurityDashboard = () => {
  const [stats, setStats] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchSecurityData();
  }, []);

  const fetchSecurityData = async () => {
    try {
      const [statsRes, alertsRes] = await Promise.all([
        fetch('/api/admin/security-dashboard').then(r => r.json()),
        adminAPI.getSecurityAlerts({ limit: 20 })
      ]);
      setStats(statsRes);
      setAlerts(alertsRes.alerts || []);
    } catch (error) {
      console.error('Failed to fetch security data:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <AdminDashboardLayout>
        <div className="loading">Loading security dashboard...</div>
      </AdminDashboardLayout>
    );
  }

  return (
    <AdminDashboardLayout>
      <div className="admin-header">
        <h1>Security Dashboard</h1>
        <p>Platform security metrics and alerts</p>
      </div>

      {/* Security Headers Compliance */}
      <div className="table-container" style={{ marginBottom: '24px' }}>
        <div className="table-header">
          <h2>Security Headers Compliance</h2>
        </div>
        <div style={{ padding: '20px' }}>
          {stats?.header_compliance ? (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
              <div className="stat-card">
                <h3>Headers Present</h3>
                <p className="stat-value">{stats.header_compliance.present}/{stats.header_compliance.total}</p>
              </div>
              <div className="stat-card">
                <h3>Compliance Score</h3>
                <p className="stat-value">{stats.header_compliance.score}%</p>
              </div>
            </div>
          ) : (
            <p>No security header data available</p>
          )}
        </div>
      </div>

      {/* Recent Security Events */}
      <div className="table-container">
        <div className="table-header">
          <h2>Recent Security Events</h2>
          <button className="btn btn-secondary btn-sm" onClick={fetchSecurityData}>
            Refresh
          </button>
        </div>
        {alerts.length === 0 ? (
          <div style={{ padding: '40px', textAlign: 'center', color: 'var(--gcn-text-secondary)' }}>
            No recent security events.
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Type</th>
                <th>IP Address</th>
                <th>User Agent</th>
                <th>Time</th>
              </tr>
            </thead>
            <tbody>
              {alerts.slice(0, 20).map((alert, idx) => (
                <tr key={idx}>
                  <td>{alert.event_type}</td>
                  <td>{alert.ip_address}</td>
                  <td style={{ maxWidth: '300px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {alert.user_agent}
                  </td>
                  <td>{new Date(alert.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </AdminDashboardLayout>
  );
};

export default SecurityDashboard;
