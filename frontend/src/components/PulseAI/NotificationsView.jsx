import React, { useState, useEffect } from 'react';
import { Bell, Check, Loader2 } from 'lucide-react';
import { toast } from '../../components/ui/sonner';

export function NotificationsView({ userId }) {
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadNotifications();
  }, [userId]);

  const loadNotifications = async () => {
    try {
      const resp = await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/pulse/notifications`, {
        credentials: 'include'
      });
      if (resp.ok) {
        const data = await resp.json();
        if (data.success) {
          setNotifications(data.data.notifications || []);
          setUnreadCount(data.data.unread_count || 0);
        }
      }
    } catch (err) {
      console.error('Failed to load notifications:', err);
    } finally {
      setLoading(false);
    }
  };

  const markAsRead = async (id) => {
    try {
      await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/pulse/notifications/${id}/read`, {
        method: 'POST',
        credentials: 'include'
      });
      setNotifications(prev => prev.map(n => n.id === id ? { ...n, read: true } : n));
      setUnreadCount(prev => Math.max(0, prev - 1));
    } catch (err) {
      toast.error('Failed to mark as read');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <Loader2 className="w-6 h-6 animate-spin text-violet-500" />
      </div>
    );
  }

  return (
    <div className="p-3 space-y-3">
      {notifications.length === 0 ? (
        <div className="text-center text-gray-500 py-8">
          <Bell className="w-8 h-8 mx-auto mb-2 opacity-50" />
          <p className="text-sm">No notifications yet</p>
        </div>
      ) : (
        notifications.map(notif => (
          <div
            key={notif.id || notif._id}
            className={`p-3 rounded-lg border ${
              notif.read
                ? 'bg-gray-50 dark:bg-gray-800 border-gray-200 dark:border-gray-700'
                : 'bg-violet-50 dark:bg-violet-900/20 border-violet-200 dark:border-violet-700'
            }`}
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1">
                <h4 className="font-medium text-sm text-gray-900 dark:text-gray-100">
                  {notif.title || 'Pulse AI'}
                </h4>
                <p className="text-sm text-gray-700 dark:text-gray-300 mt-1">
                  {notif.message}
                </p>
                <p className="text-xs text-gray-500 mt-1">
                  {new Date(notif.created_at).toLocaleString()}
                </p>
              </div>
              {!notif.read && (
                <button
                  onClick={() => markAsRead(notif.id || notif._id)}
                  className="p-1.5 rounded-full bg-white dark:bg-gray-700 hover:bg-gray-100 dark:hover:bg-gray-600 transition"
                  title="Mark as read"
                >
                  <Check className="w-4 h-4 text-green-600" />
                </button>
              )}
            </div>
          </div>
        ))
      )}
      {unreadCount > 0 && (
        <div className="text-center">
          <button
            onClick={() => {
              // Mark all as read
              notifications.filter(n => !n.read).forEach(n => markAsRead(n.id || n._id));
            }}
            className="text-xs text-violet-600 hover:underline"
          >
            Mark all as read
          </button>
        </div>
      )}
    </div>
  );
}
