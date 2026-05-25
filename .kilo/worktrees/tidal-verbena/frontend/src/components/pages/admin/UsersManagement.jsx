import React, { useState, useEffect } from 'react';
import AdminDashboardLayout from './AdminDashboardLayout';
import { adminAPI } from '../../../lib/api';
import './AdminDashboard.css';

const UsersManagement = () => {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const limit = 20;

  useEffect(() => {
    fetchUsers();
  }, [page]);

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const response = await adminAPI.getUsers({
        page,
        limit,
        sort_by: 'created_at',
        sort_order: 'desc'
      });
      setUsers(response.users || []);
      setTotal(response.total || 0);
    } catch (error) {
      console.error('Failed to fetch users:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleBan = async (userId) => {
    if (!confirm('Ban this user? They will be unable to log in.')) return;
    try {
      await adminAPI.banUser(userId, { reason: 'Admin action' });
      fetchUsers(); // Refresh
    } catch (error) {
      alert('Failed to ban user');
    }
  };

  const handleUnban = async (userId) => {
    try {
      await adminAPI.unbanUser(userId, { reason: 'Admin action' });
      fetchUsers(); // Refresh
    } catch (error) {
      alert('Failed to unban user');
    }
  };

  const totalPages = Math.ceil(total / limit);

  return (
    <AdminDashboardLayout>
      <div className="admin-header">
        <h1>User Management</h1>
        <p>View and manage platform users</p>
      </div>

      <div className="table-container">
        {loading ? (
          <div className="loading">Loading users...</div>
        ) : (
          <>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Sector</th>
                  <th>Status</th>
                  <th>Joined</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map(user => (
                  <tr key={user.id}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        {user.avatar_url && (
                          <img src={user.avatar_url} alt="" style={{ width: 32, height: 32, borderRadius: '50%' }} />
                        )}
                        <div>
                          <div>{user.full_name}</div>
                          <div style={{ fontSize: '0.75rem', color: 'var(--gcn-text-secondary)' }}>
                            {user.membership_tier}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td>{user.email}</td>
                    <td>{user.sector}</td>
                    <td>
                      {user.is_banned ? (
                        <span className="badge badge-critical">Banned</span>
                      ) : user.is_verified ? (
                        <span className="badge badge-verified">Verified</span>
                      ) : (
                        <span className="badge badge-user">Active</span>
                      )}
                    </td>
                    <td>{new Date(user.created_at).toLocaleDateString()}</td>
                    <td>
                      <div style={{ display: 'flex', gap: '4px' }}>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => {/* TODO: view user detail */}}
                        >
                          View
                        </button>
                        {user.is_banned ? (
                          <button
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleUnban(user.id)}
                          >
                            Unban
                          </button>
                        ) : (
                          <button
                            className="btn btn-danger btn-sm"
                            onClick={() => handleBan(user.id)}
                          >
                            Ban
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            {/* Pagination */}
            <div style={{ padding: '16px', display: 'flex', justifyContent: 'center', gap: '8px' }}>
              <button
                className="btn btn-secondary btn-sm"
                disabled={page === 1}
                onClick={() => setPage(p => p - 1)}
              >
                Previous
              </button>
              <span style={{ display: 'flex', alignItems: 'center', padding: '0 16px' }}>
                Page {page} of {totalPages}
              </span>
              <button
                className="btn btn-secondary btn-sm"
                disabled={page >= totalPages}
                onClick={() => setPage(p => p + 1)}
              >
                Next
              </button>
            </div>
          </>
        )}
      </div>
    </AdminDashboardLayout>
  );
};

export default UsersManagement;
