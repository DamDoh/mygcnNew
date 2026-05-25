import React, { useEffect, useState } from 'react';
import { Button } from '../../ui/button';
import { Card } from '../../ui/card';
import { Input } from '../../ui/input';
import { Textarea } from '../../ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../ui/select';
import { toast } from 'sonner';
import api from '../../../lib/api';

/**
 * Admin: Schedule push broadcasts.
 * - Compose title/body/send_at and target audience
 * - List existing scheduled pushes
 * - Cancel pending ones
 */
const AdminPushSchedulerPage = () => {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    title: '',
    body: '',
    send_at: '',
    audienceType: 'all',
    audienceValue: '',
  });

  const fetchList = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/push/schedule');
      setItems(data.items || []);
    } catch (e) {
      toast.error('Failed to load scheduled pushes');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchList();
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    if (!form.title.trim() || !form.body.trim() || !form.send_at) {
      toast.error('Title, body, and send_at are required');
      return;
    }
    try {
      await api.post('/push/schedule', {
        title: form.title.trim(),
        body: form.body.trim(),
        send_at: new Date(form.send_at).toISOString(),
        audience: {
          type: form.audienceType,
          value: form.audienceType === 'all' ? null : form.audienceValue || null,
        },
      });
      toast.success('Push scheduled');
      setForm({ title: '', body: '', send_at: '', audienceType: 'all', audienceValue: '' });
      fetchList();
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Failed to schedule');
    }
  };

  const cancel = async (id) => {
    if (!window.confirm('Cancel this scheduled push?')) return;
    try {
      await api.delete(`/push/schedule/${id}`);
      toast.success('Cancelled');
      fetchList();
    } catch {
      toast.error('Cancel failed');
    }
  };

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="admin-push-scheduler-page">
      <div className="max-w-4xl mx-auto px-6 py-10 space-y-8">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Push Broadcast Scheduler</h1>
          <p className="text-sm text-slate-500 mt-1">
            Schedule push notifications to be sent to selected users at a future time.
          </p>
        </div>

        <Card className="p-6">
          <form className="space-y-4" onSubmit={submit}>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Title</label>
              <Input
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="e.g. Weekly Council Digest"
                maxLength={120}
                data-testid="push-schedule-title"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Body</label>
              <Textarea
                value={form.body}
                onChange={(e) => setForm({ ...form, body: e.target.value })}
                placeholder="Notification body..."
                rows={3}
                maxLength={500}
                data-testid="push-schedule-body"
              />
            </div>
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Send at (your local time)</label>
                <Input
                  type="datetime-local"
                  value={form.send_at}
                  onChange={(e) => setForm({ ...form, send_at: e.target.value })}
                  data-testid="push-schedule-send-at"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Audience</label>
                <Select value={form.audienceType} onValueChange={(v) => setForm({ ...form, audienceType: v, audienceValue: '' })}>
                  <SelectTrigger data-testid="push-schedule-audience-type">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All users</SelectItem>
                    <SelectItem value="role">By role</SelectItem>
                    <SelectItem value="sector">By sector</SelectItem>
                    <SelectItem value="user">Single user (id)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            {form.audienceType !== 'all' && (
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  {form.audienceType === 'role' ? 'Role name'
                    : form.audienceType === 'sector' ? 'Sector slug'
                    : 'User ID'}
                </label>
                <Input
                  value={form.audienceValue}
                  onChange={(e) => setForm({ ...form, audienceValue: e.target.value })}
                  data-testid="push-schedule-audience-value"
                />
              </div>
            )}
            <div className="pt-2">
              <Button type="submit" data-testid="push-schedule-submit">Schedule push</Button>
            </div>
          </form>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold text-slate-900">Upcoming & recent broadcasts</h2>
            <Button variant="outline" size="sm" onClick={fetchList} disabled={loading}>
              Refresh
            </Button>
          </div>
          <div className="space-y-2">
            {items.length === 0 && (
              <p className="text-sm text-slate-500">No scheduled pushes yet.</p>
            )}
            {items.map((p) => (
              <div
                key={p.id}
                className="flex items-start justify-between gap-4 p-4 border border-slate-200 rounded-lg"
                data-testid={`push-schedule-row-${p.id}`}
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-medium text-slate-900 truncate">{p.title}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${
                      p.status === 'sent' ? 'bg-green-100 text-green-800'
                      : p.status === 'cancelled' ? 'bg-slate-200 text-slate-700'
                      : p.status === 'failed' ? 'bg-red-100 text-red-700'
                      : p.status === 'sending' ? 'bg-amber-100 text-amber-800'
                      : 'bg-blue-100 text-blue-800'
                    }`}>
                      {p.status}
                    </span>
                  </div>
                  <p className="text-sm text-slate-600 mt-1 line-clamp-2">{p.body}</p>
                  <p className="text-xs text-slate-400 mt-1">
                    Send at: {new Date(p.send_at).toLocaleString()} · Audience: {p.audience?.type}
                    {p.audience?.value ? ` (${p.audience.value})` : ''}
                  </p>
                  {p.status === 'sent' && (
                    <p className="text-xs text-slate-500 mt-1">
                      Delivered: {p.delivered_count} · Failed: {p.failed_count}
                    </p>
                  )}
                </div>
                {p.status === 'scheduled' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => cancel(p.id)}
                    data-testid={`push-schedule-cancel-${p.id}`}
                  >
                    Cancel
                  </Button>
                )}
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};

export default AdminPushSchedulerPage;
