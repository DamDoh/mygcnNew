import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import AdminDashboardLayout from './AdminDashboardLayout';
import { adminAPI } from '../../../lib/api';
import './AdminDashboard.css';

const AdminDashboard = () => {
  const [stats, setStats] = useState({
    totalUsers: 0,
    totalPosts: 0,
    pendingReports: 0,
    crisisFlags: 0,
    activeUsers: 0
  });
  const [recentReports, setRecentReports] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      // Fetch multiple endpoints in parallel
      const [usersRes, reportsRes, crisisRes] = await Promise.all([
        adminAPI.getUsers({ limit: 1 }),
        adminAPI.getReports({ status: 'pending', limit: 5 }),
        fetch('/api/crisis/flags?status=pending&limit=5').then(r => r.json())
      ]);

      setStats({
        totalUsers: usersRes.total || 0,
        totalPosts: 0, // TODO: fetch from feed API
        pendingReports: reportsRes.total || 0,
        crisisFlags: crisisRes.length || 0,
        activeUsers: 0 // TODO: calculate from last_login
      });

      setRecentReports(reportsRes.reports || []);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <AdminDashboardLayout>
        <div className="loading">Loading dashboard...</div>
      </AdminDashboardLayout>
    );
  }

  return (
    <AdminDashboardLayout>
      <div className="admin-header">
        <h1>Admin Dashboard</h1>
        <p>Platform overview and moderation queue</p>
      </div>

      {/* Stats Grid */}
      <div className="stats-grid">
        <div className="stat-card">
          <h3>Total Users</h3>
          <p className="stat-value">{stats.totalUsers.toLocaleString()}</p>
        </div>
        <div className="stat-card">
          <h3>Pending Reports</h3>
          <p className="stat-value">{stats.pendingReports}</p>
          {stats.pendingReports > 0 && (
            <p className="stat-change negative">Requires attention</p>
          )}
        </div>
        <div className="stat-card">
          <h3>Crisis Flags</h3>
          <p className="stat-value">{stats.crisisFlags}</p>
        </div>
        <div className="stat-card">
          <h3>Active Users</h3>
          <p className="stat-value">{stats.activeUsers}</p>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="table-container" style={{ marginBottom: '24px' }}>
        <div className="table-header">
          <h2>Quick Actions</h2>
        </div>
        <div style={{ padding: '20px', display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
          <Link to="/admin/moderation" className="btn btn-primary">
            Review Reports ({stats.pendingReports})
          </Link>
          <Link to="/admin/users" className="btn btn-secondary">
            Manage Users
          </Link>
          <Link to="/admin/security" className="btn btn-secondary">
            Security Dashboard
          </Link>
        </div>
      </div>

      {/* Recent Reports */}
      <div className="table-container">
        <div className="table-header">
          <h2>Recent Reports</h2>
          <Link to="/admin/moderation" className="btn btn-secondary btn-sm">
            View All
          </Link>
        </div>
        {recentReports.length === 0 ? (
          <div style={{ padding: '40px', textAlign: 'center', color: 'var(--gcn-text-secondary)' }}>
            No pending reports. Great job!
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Type</th>
                <th>Reason</th>
                <th>Reported By</th>
                <th>Created</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {recentReports.map(report => (
                <tr key={report.id}>
                  <td>
                    <span className="badge badge-user">
                      {report.content_type}
                    </span>
                  </td>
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

export default AdminDashboard;
