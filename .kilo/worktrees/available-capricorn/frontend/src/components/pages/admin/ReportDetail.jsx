import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import AdminDashboardLayout from './AdminDashboardLayout';
import { adminAPI } from '../../../lib/api';
import './AdminDashboard.css';

const ReportDetail = () => {
  const { reportId } = useParams();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [action, setAction] = useState('');
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    fetchReport();
  }, [reportId]);

  const fetchReport = async () => {
    try {
      const data = await adminAPI.getReportDetail(reportId);
      setReport(data);
    } catch (error) {
      console.error('Failed to fetch report:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!action) {
      alert('Please select an action');
      return;
    }

    setSubmitting(true);
    try {
      await adminAPI.reviewReport(reportId, {
        action,
        moderator_notes: notes,
        status: action === 'dismiss' ? 'dismissed' : 'actioned'
      });
      alert('Report actioned successfully');
      // Navigate back to moderation queue
      window.location.href = '/admin/moderation';
    } catch (error) {
      console.error('Failed to action report:', error);
      alert('Failed to action report');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <AdminDashboardLayout>
        <div className="loading">Loading report...</div>
      </AdminDashboardLayout>
    );
  }

  if (!report) {
    return (
      <AdminDashboardLayout>
        <div className="loading">Report not found</div>
      </AdminDashboardLayout>
    );
  }

  return (
    <AdminDashboardLayout>
      <div className="admin-header">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h1>Review Report</h1>
            <p>{report.content_type} reported for {report.reason}</p>
          </div>
          <Link to="/admin/moderation" className="btn btn-secondary">
            ← Back to Queue
          </Link>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
        {/* Report Details */}
        <div className="table-container">
          <div className="table-header">
            <h2>Report Information</h2>
          </div>
          <div style={{ padding: '20px' }}>
            <p><strong>Report ID:</strong> {report.id}</p>
            <p><strong>Content Type:</strong> {report.content_type}</p>
            <p><strong>Reason:</strong> {report.reason}</p>
            <p><strong>Severity:</strong> 
              <span className={`badge badge-${report.severity || 'medium'}`} style={{ marginLeft: '8px' }}>
                {report.severity || 'medium'}
              </span>
            </p>
            <p><strong>Reported By:</strong> {report.reporter_name}</p>
            <p><strong>Created:</strong> {new Date(report.created_at).toLocaleString()}</p>
            {report.description && (
              <p><strong>Description:</strong><br />{report.description}</p>
            )}
          </div>
        </div>

        {/* Content Preview */}
        <div className="table-container">
          <div className="table-header">
            <h2>Content Preview</h2>
          </div>
          <div style={{ padding: '20px' }}>
            {report.content_type === 'post' && report.content && (
              <div>
                <p><strong>Author:</strong> {report.content_author_details?.full_name || 'Unknown'}</p>
                <p><strong>Post:</strong></p>
                <div style={{
                  background: 'var(--gcn-bg-muted)',
                  padding: '12px',
                  borderRadius: '8px',
                  marginTop: '8px'
                }}>
                  {report.content.content?.substring(0, 500)}
                  {report.content.content?.length > 500 && '...'}
                </div>
              </div>
            )}
            {report.content_type === 'user' && report.content && (
              <div>
                <p><strong>User:</strong> {report.content.full_name}</p>
                <p><strong>Email:</strong> {report.content.email}</p>
                <p><strong>Sector:</strong> {report.content.sector}</p>
              </div>
            )}
            {report.content_type === 'solution' && report.content && (
              <div>
                <p><strong>Title:</strong> {report.content.title}</p>
                <p><strong>Author:</strong> {report.content_author_details?.full_name || 'Unknown'}</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Action Form */}
      <div className="table-container" style={{ marginTop: '24px' }}>
        <div className="table-header">
          <h2>Take Action</h2>
        </div>
        <form onSubmit={handleSubmit} style={{ padding: '20px' }}>
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '8px', fontWeight: 500 }}>
              Action
            </label>
            <select
              value={action}
              onChange={(e) => setAction(e.target.value)}
              style={{
                width: '100%',
                padding: '8px 12px',
                borderRadius: '6px',
                border: '1px solid var(--gcn-border)',
                background: 'var(--gcn-bg-elevated)',
                color: 'var(--gcn-text-primary)'
              }}
              required
            >
              <option value="">Select an action...</option>
              {report.content_type === 'post' && (
                <>
                  <option value="delete_post">Delete Post</option>
                  <option value="hide_post">Hide Post (soft-delete)</option>
                </>
              )}
              {report.content_type === 'user' && (
                <>
                  <option value="ban_user">Ban User</option>
                  <option value="warn_user">Warn User</option>
                  <option value="suspend_user">Suspend User (7 days)</option>
                </>
              )}
              {report.content_type === 'solution' && (
                <>
                  <option value="delete_solution">Delete Solution</option>
                  <option value="hide_solution">Hide Solution</option>
                </>
              )}
              <option value="dismiss">Dismiss Report (no action)</option>
            </select>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '8px', fontWeight: 500 }}>
              Moderator Notes (internal)
            </label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Explain your decision..."
              rows={4}
              style={{
                width: '100%',
                padding: '12px',
                borderRadius: '6px',
                border: '1px solid var(--gcn-border)',
                background: 'var(--gcn-bg-elevated)',
                color: 'var(--gcn-text-primary)',
                resize: 'vertical'
              }}
            />
          </div>

          <div style={{ display: 'flex', gap: '12px' }}>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting || !action}
            >
              {submitting ? 'Submitting...' : 'Submit Action'}
            </button>
            <Link to="/admin/moderation" className="btn btn-secondary">
              Cancel
            </Link>
          </div>
        </form>
      </div>
    </AdminDashboardLayout>
  );
};

export default ReportDetail;
