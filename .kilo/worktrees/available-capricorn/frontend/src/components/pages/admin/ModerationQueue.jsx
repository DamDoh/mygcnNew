import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import AdminDashboardLayout from './AdminDashboardLayout';
import { adminAPI } from '../../../lib/api';
import './AdminDashboard.css';

const ModerationQueue = () => {
  const [reports, setReports] = useState([]);
  const [filter, setFilter] = useState('pending');
  const [loading, setLoading] = useState(true);
  const [actioning, setActioning] = useState(null);

  useEffect(() => {
    fetchReports();
  }, [filter]);

  const fetchReports = async () => {
    setLoading(true);
    try {
      const response = await adminAPI.getReports({ status: filter, limit: 50 });
      setReports(response.reports || []);
    } catch (error) {
      console.error('Failed to fetch reports:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleReview = async (reportId, action, details) => {
    setActioning(reportId);
    try {
      await adminAPI.reviewReport(reportId, { action, ...details });
      // Remove from list
      setReports(reports.filter(r => r.id !== reportId));
    } catch (error) {
      console.error('Failed to review report:', error);
      alert('Failed to action report');
    } finally {
      setActioning(null);
    }
  };

  const getSeverityBadge = (severity) => {
    const badges = {
      critical: 'badge-critical',
      high: 'badge-high',
      medium: 'badge-medium',
      low: 'badge-user'
    };
    return badges[severity] || 'badge-user';
  };

  return (
    <AdminDashboardLayout>
      <div className="admin-header">
        <h1>Moderation Queue</h1>
        <p>Review and action user-reported content</p>
      </div>

      {/* Filters */}
      <div style={{ marginBottom: '20px', display: 'flex', gap: '8px' }}>
        {['pending', 'reviewed', 'actioned', 'dismissed'].map(status => (
          <button
            key={status}
            className={`btn ${filter === status ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setFilter(status)}
          >
            {status.charAt(0).toUpperCase() + status.slice(1)}
          </button>
        ))}
      </div>

      {/* Reports Table */}
      <div className="table-container">
        {loading ? (
          <div className="loading">Loading reports...</div>
        ) : reports.length === 0 ? (
          <div style={{ padding: '40px', textAlign: 'center', color: 'var(--gcn-text-secondary)' }}>
            No {filter} reports.
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Severity</th>
                <th>Type</th>
                <th>Reason</th>
                <th>Reported By</th>
                <th>Created</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {reports.map(report => (
                <tr key={report.id}>
                  <td>
                    <span className={`badge ${getSeverityBadge(report.severity || 'medium')}`}>
                      {report.severity || 'medium'}
                    </span>
                  </td>
                  <td>{report.content_type}</td>
                  <td>{report.reason}</td>
                  <td>{report.reporter_name}</td>
                  <td>{new Date(report.created_at).toLocaleDateString()}</td>
                  <td>
                    <Link 
                      to={`/admin/moderation/${report.id}`}
                      className="btn btn-primary btn-sm"
                    >
                      Review
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </AdminDashboardLayout>
  );
};

export default ModerationQueue;
