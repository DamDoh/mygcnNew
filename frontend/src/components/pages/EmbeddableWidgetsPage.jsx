import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Navigation } from '../common/Navigation';
import { toast } from 'sonner';
import {
  ArrowLeft,
  Code,
  Copy,
  Check,
  Image as ImageIcon,
  Trophy,
  EnvelopeSimple,
  Globe,
} from '@phosphor-icons/react';

const API_BASE = process.env.REACT_APP_BACKEND_URL || '';
const APP_URL = typeof window !== 'undefined' ? window.location.origin : '';

const CodeBlock = ({ code, label }) => {
  const [copied, setCopied] = useState(false);
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      toast.success('Code copied to clipboard');
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error('Could not copy — select manually');
    }
  };
  return (
    <div className="relative" data-testid={`widget-codeblock-${label || ''}`}>
      <pre className="bg-slate-900 text-slate-100 p-4 rounded-lg text-xs sm:text-sm overflow-x-auto max-h-72">
        <code>{code}</code>
      </pre>
      <button
        type="button"
        onClick={handleCopy}
        className="gcn-btn-outline absolute top-2 right-2 !py-1.5 !px-3 text-xs bg-slate-800/80 border-white/10 text-slate-100 hover:bg-slate-700"
        data-testid="widget-copy-btn"
      >
        {copied ? <Check size={14} /> : <Copy size={14} />}
        {copied ? 'Copied' : 'Copy'}
      </button>
    </div>
  );
};

const EmbeddableWidgetsPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [selectedWidget, setSelectedWidget] = useState('profile-badge');

  const userId = user?.id || '';
  const fullName = user?.full_name || 'GCN Member';
  const title = user?.title || 'GCN Member';
  const organization = user?.organization || '';

  const profileBadgeCode = `<!-- GCN Profile Badge -->
<a href="${APP_URL}/u/${userId}" target="_blank" rel="noopener">
  <img
    src="${API_BASE}/api/og/profile/${userId}"
    alt="${fullName} - GCN Member"
    width="300"
    style="border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);"
  />
</a>`;

  const impactBadgeCode = `<!-- GCN Impact Badge -->
<a href="${APP_URL}/u/${userId}/impact" target="_blank" rel="noopener">
  <img
    src="${API_BASE}/api/og/impact/${userId}"
    alt="${fullName}'s Impact Story"
    width="300"
    style="border-radius: 8px;"
  />
</a>`;

  const textBadgeCode = `<a href="${APP_URL}/u/${userId}" target="_blank" rel="noopener noreferrer" style="display:inline-flex;align-items:center;gap:8px;padding:8px 16px;background:linear-gradient(135deg,#0F2C59,#1a4480);color:white;border-radius:8px;text-decoration:none;font-family:sans-serif;font-size:14px;">
  <span style="font-weight:bold;">G</span>
  <span>GCN Member</span>
</a>`;

  const emailSignatureHtml = `<table cellpadding="0" cellspacing="0" border="0" style="font-family:Arial,sans-serif;">
  <tr>
    <td style="padding-right:15px;vertical-align:top;">
      <img src="${API_BASE}/api/og/profile/${userId}" width="80" height="80" style="border-radius:8px;" />
    </td>
    <td style="vertical-align:top;">
      <p style="margin:0 0 4px;font-size:16px;font-weight:bold;color:#0F2C59;">${fullName}</p>
      <p style="margin:0 0 4px;font-size:13px;color:#64748b;">${title}${organization ? ` at ${organization}` : ''}</p>
      <p style="margin:0;font-size:12px;">
        <a href="${APP_URL}/u/${userId}" style="color:#D4AF37;text-decoration:none;">View GCN Profile →</a>
      </p>
    </td>
  </tr>
</table>`;

  const markdownBadge = `[![GCN Member](${API_BASE}/api/og/profile/${userId})](${APP_URL}/u/${userId})`;

  const widgets = [
    { id: 'profile-badge', name: 'Profile Badge', description: 'Showcase your GCN membership on any site', icon: ImageIcon, code: profileBadgeCode },
    { id: 'impact-badge', name: 'Impact Badge', description: 'Display your impact stats publicly', icon: Trophy, code: impactBadgeCode },
    { id: 'text-badge', name: 'Text Badge', description: 'Lightweight badge for blogs & resumes', icon: Code, code: textBadgeCode },
    { id: 'email-signature', name: 'Email Signature', description: 'Add to your Gmail / Outlook signature', icon: EnvelopeSimple, code: emailSignatureHtml },
    { id: 'markdown', name: 'Markdown Badge', description: 'For GitHub READMEs & Markdown sites', icon: Globe, code: markdownBadge },
  ];

  const currentWidget = widgets.find(w => w.id === selectedWidget) || widgets[0];

  return (
    <div className="min-h-screen bg-background">
      <Navigation />
      <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
        <button
          onClick={() => navigate(-1)}
          className="gcn-btn-ghost mb-6 !pl-0"
          data-testid="widgets-back-btn"
        >
          <ArrowLeft size={18} /> Back
        </button>

        <div className="flex items-center gap-3 mb-2">
          <div className="p-2.5 rounded-lg bg-accent/15">
            <Trophy size={28} className="text-amber-500" weight="duotone" />
          </div>
          <div>
            <h1 className="text-3xl font-serif font-bold text-foreground">Profile Badges &amp; Widgets</h1>
            <p className="text-muted-foreground text-sm mt-1">Embed your GCN profile on your website, blog, README, or email signature.</p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr] gap-6 mt-8">
          {/* Widget selector */}
          <aside className="space-y-2" data-testid="widgets-selector">
            {widgets.map(w => {
              const Icon = w.icon;
              const isActive = w.id === currentWidget.id;
              return (
                <button
                  key={w.id}
                  type="button"
                  onClick={() => setSelectedWidget(w.id)}
                  className={`w-full text-left flex items-start gap-3 p-3 rounded-xl border transition-all ${
                    isActive
                      ? 'border-primary bg-primary/5 shadow-sm'
                      : 'border-border bg-card hover:border-primary/40'
                  }`}
                  data-testid={`widget-tab-${w.id}`}
                >
                  <Icon size={20} className={isActive ? 'text-primary' : 'text-muted-foreground'} />
                  <div>
                    <div className="font-semibold text-sm text-foreground">{w.name}</div>
                    <div className="text-xs text-muted-foreground mt-0.5">{w.description}</div>
                  </div>
                </button>
              );
            })}
          </aside>

          {/* Code preview */}
          <section className="gcn-card p-6 min-w-0" data-testid="widgets-preview-panel">
            <div className="flex items-center gap-2 mb-4">
              <currentWidget.icon size={22} className="text-primary" />
              <h2 className="text-xl font-semibold text-foreground">{currentWidget.name}</h2>
            </div>
            <p className="text-sm text-muted-foreground mb-4">{currentWidget.description}</p>

            <div className="space-y-4">
              <div>
                <div className="text-xs uppercase tracking-wider text-muted-foreground mb-2">Code</div>
                <CodeBlock code={currentWidget.code} label={currentWidget.id} />
              </div>

              <div className="text-xs text-muted-foreground">
                Paste this snippet anywhere HTML is allowed. The image is generated on-the-fly from your live profile data.
              </div>
            </div>
          </section>
        </div>
      </main>
    </div>
  );
};

export default EmbeddableWidgetsPage;
