import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import AdminDashboardLayout from './admin/AdminDashboardLayout';
import AdminDashboard from './admin/AdminDashboard';
import ModerationQueue from './admin/ModerationQueue';
import ReportDetail from './admin/ReportDetail';
import UsersManagement from './admin/UsersManagement';
import SecurityDashboard from './admin/SecurityDashboard';
import ModeratorCrisisDashboard from '../crisis/ModeratorCrisisDashboard';

const AdminDashboardPage = () => {
  return (
    <Routes>
      <Route path="/" element={<AdminDashboardLayout />}>
        <Route index element={<AdminDashboard />} />
        <Route path="users" element={<UsersManagement />} />
        <Route path="moderation" element={<ModerationQueue />} />
        <Route path="moderation/:reportId" element={<ReportDetail />} />
        <Route path="security" element={<SecurityDashboard />} />
        <Route path="crisis" element={<ModeratorCrisisDashboard />} />
        <Route path="analytics" element={<AdminDashboard />} /> {/* TODO: build analytics */}
        <Route path="*" element={<Navigate to="/admin" replace />} />
      </Route>
    </Routes>
  );
};

export default AdminDashboardPage;
