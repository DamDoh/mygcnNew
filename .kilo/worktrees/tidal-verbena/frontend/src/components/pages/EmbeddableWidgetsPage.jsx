import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Input } from '../ui/input';
import { toast } from 'sonner';
import {
  ArrowLeft,
  Code,
  Copy,
  Check,
  Image,
  Trophy,
  Users,
  Lightbulb,
  EnvelopeSimple,
  Globe,
  LinkedinLogo
} from '@phosphor-icons/react';

const API_BASE = process.env.REACT_APP_BACKEND_URL || '';
const APP_URL = typeof window !== 'undefined' ? window.location.origin : '';

const WidgetPreview = ({ children, title }) => (
  <div className="border rounded-lg overflow-hidden">
    <div className="bg-slate-100 px-3 py-2 border-b">
      <span className="text-xs text-slate-500">{title}</span>
    </div>
    <div className="p-4 bg-white">
      {children}
    </div>
  </div>
);

const CodeBlock = ({ code, onCopy }) => {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);
  
  const handleCopy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    toast.success(t('widgets.codeCopied'));
    setTimeout(() => setCopied(false), 2000);
    if (onCopy) onCopy();
  };
  
  return (
    <div className="relative">
      <pre className="bg-slate-900 text-slate-100 p-4 rounded-lg text-sm overflow-x-auto">
        <code>{code}</code>
      </pre>
      <Button
        size="sm"
        variant="ghost"
        onClick={handleCopy}
        className="absolute top-2 right-2 text-slate-400 hover:text-white"
      >
        {copied ? <Check size={16} /> : <Copy size={16} />}
      </Button>
    </div>
  );
};

const EmbeddableWidgetsPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [selectedWidget, setSelectedWidget] = useState('profile-badge');

  const profileBadgeCode = `<!-- GCN Profile Badge -->
<a href="${APP_URL}/u/${user?.id}" target="_blank" rel="noopener">
  <img 
    src="${API_BASE}/api/og/profile/${user?.id}" 
    alt="${user?.full_name} - GCN Member"
    width="300"
    style="border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);"
  />
</a>`;

  const impactBadgeCode = `<!-- GCN Impact Badge -->
<a href="${APP_URL}/u/${user?.id}/impact" target="_blank" rel="noopener">
  <img 
    src="${API_BASE}/api/og/impact/${user?.id}" 
    alt="${user?.full_name}'s Impact Story"
    width="300"
    style="border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);"
  />
</a>`;

  const textBadgeCode = `<!-- GCN Text Badge -->
<a href="${APP_URL}/u/${user?.id}" target="_blank" rel="noopener noreferrer" style="display: inline-flex; align-items: center; gap: 8px; padding: 8px 16px; background: linear-gradient(135deg, #0F2C59, #1a4480); color: white; border-radius: 8px; text-decoration: none; font-family: sans-serif; font-size: 14px;">
  <span style="font-weight: bold;">G</span>
  <span>GCN Member</span>
</a>`;

  const emailSignatureHtml = `<!-- Email Signature -->
<table cellpadding="0" cellspacing="0" border="0" style="font-family: Arial, sans-serif;">
  <tr>
    <td style="padding-right: 15px; vertical-align: top;">
      <img src="${API_BASE}/api/og/profile/${user?.id}" width="80" height="80" style="border-radius: 8px;" />
    </td>
    <td style="vertical-align: top;">
      <p style="margin: 0 0 4px; font-size: 16px; font-weight: bold; color: #0F2C59;">${user?.full_name}</p>
      <p style="margin: 0 0 4px; font-size: 13px; color: #64748b;">${user?.title || 'GCN Member'}${user?.organization ? ` at ${user?.organization}` : ''}</p>
      <p style="margin: 0; font-size: 12px;">
        <a href="${APP_URL}/u/${user?.id}" style="color: #D4AF37; text-decoration: none;">View GCN Profile →</a>
      </p>
    </td>
  </tr>
</table>`;

  const markdownBadge = `[![GCN Member](${API_BASE}/api/og/profile/${user?.id})](${APP_URL}/u/${user?.id})`;

  const widgets = [
    {
      id: 'profile-badge',
      name: t('widgets.profileBadge'),
      description: t('widgets.showcaseMembership'),
      icon: Image,
      code: profileBadgeCode
    },
    {
      id: 'impact-badge',
      name: t('widgets.impactBadge'),
      description: t('widgets.displayStats'),
      icon: Trophy,
      code: impactBadgeCode
    },
    {
      id: 'text-badge',
      name: t('widgets.textBadge'),
      description: t('widgets.lightweightBadge'),
      icon: Code,
      code: textBadgeCode
    },
    {
      id: 'email-signature',
      name: t('widgets.emailSignature'),
      description: t('widgets.addToSignature'),
      icon: EnvelopeSimple,
      code: emailSignatureHtml
    },
    {
      id: 'markdown',
      name: t('widgets.markdownBadge'),
      description: t('widgets.forReadme'),
      icon: Globe,
      code: markdownBadge
    }
  ];

  const currentWidget = widgets.find(w => w.id === selectedWidget);

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      
      <main className="max-w-5xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-4"
          >
            <ArrowLeft size={20} />
            <span>{t('common.back')}</span>
          </button>
          
          <div>
            <h1 className="text-2xl font-serif font-bold text-slate-900 flex items-center gap-3">
              <Code size={28} className="text-[#D4AF37]" />
              {t('widgets.title')}
            </h1>
            <p className="text-slate-600 mt-1">
              {t('widgets.subtitle')}
            </p>
          </div>
        </div>

        <div className="grid md:grid-cols-3 gap-6">
          {/* Widget Selector */}
          <div className="md:col-span-1">
            <div className="gcn-card p-4 sticky top-4">
              <h3 className="font-semibold text-slate-900 mb-4">{t('widgets.widgetTypes')}</h3>
              <div className="space-y-2">
                {widgets.map((widget) => (
                  <button
                    key={widget.id}
                    onClick={() => setSelectedWidget(widget.id)}
                    className={`w-full text-left p-3 rounded-lg transition-colors flex items-center gap-3 ${
                      selectedWidget === widget.id
                        ? 'bg-[var(--gcn-brand-primary)] text-white'
                        : 'bg-slate-50 hover:bg-slate-100 text-slate-700'
                    }`}
                  >
                    <widget.icon size={20} />
                    <div>
                      <p className="font-medium text-sm">{widget.name}</p>
                      <p className={`text-xs ${selectedWidget === widget.id ? 'text-blue-100' : 'text-slate-500'}`}>
                        {widget.description}
                      </p>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Preview & Code */}
          <div className="md:col-span-2 space-y-6">
            {/* Preview */}
            <div className="gcn-card p-6">
              <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
                <currentWidget.icon size={20} />
                {currentWidget.name} {t('widgets.preview')}
              </h3>
              
              <WidgetPreview title={t('common.preview')}>
                {selectedWidget === 'profile-badge' && (
                  <a href={`${APP_URL}/u/${user?.id}`} target="_blank" rel="noopener noreferrer">
                    <img 
                      src={`${API_BASE}/api/og/profile/${user?.id}`}
                      alt={`${user?.full_name} - GCN Member`}
                      className="max-w-[300px] rounded-lg shadow-md"
                    />
                  </a>
                )}
                
                {selectedWidget === 'impact-badge' && (
                  <a href={`${APP_URL}/u/${user?.id}/impact`} target="_blank" rel="noopener noreferrer">
                    <img 
                      src={`${API_BASE}/api/og/impact/${user?.id}`}
                      alt={`${user?.full_name}'s Impact Story`}
                      className="max-w-[300px] rounded-lg shadow-md"
                    />
                  </a>
                )}
                
                {selectedWidget === 'text-badge' && (
                  <a 
                    href={`${APP_URL}/u/${user?.id}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-[#0F2C59] to-[#1a4480] text-white rounded-lg no-underline"
                  >
                    <span className="font-bold">G</span>
                    <span>{t('common.gcnMember')}</span>
                  </a>
                )}
                
                {selectedWidget === 'email-signature' && (
                  <div className="flex items-start gap-4">
                    <img 
                      src={`${API_BASE}/api/og/profile/${user?.id}`}
                      className="w-20 h-20 rounded-lg"
                      alt=""
                    />
                    <div>
                      <p className="font-bold text-[#0F2C59] mb-1">{user?.full_name}</p>
                      <p className="text-sm text-slate-500 mb-1">
                        {user?.title || 'GCN Member'}{user?.organization ? ` at ${user?.organization}` : ''}
                      </p>
                      <a 
                        href={`${APP_URL}/u/${user?.id}`}
                        className="text-sm text-[#D4AF37] no-underline hover:underline"
                      >
                        View GCN Profile →
                      </a>
                    </div>
                  </div>
                )}
                
                {selectedWidget === 'markdown' && (
                  <div className="flex items-center gap-2 p-3 bg-slate-100 rounded">
                    <img 
                      src={`${API_BASE}/api/og/profile/${user?.id}`}
                      className="h-16 rounded"
                      alt=""
                    />
                    <span className="text-sm text-slate-600">→ Links to your profile</span>
                  </div>
                )}
              </WidgetPreview>
            </div>

            {/* Code */}
            <div className="gcn-card p-6">
              <h3 className="font-semibold text-slate-900 mb-4">{t('widgets.embedCode')}</h3>
              <CodeBlock code={currentWidget.code} />
              
              <div className="mt-4 p-4 bg-blue-50 rounded-lg border border-blue-100">
                <h4 className="font-medium text-blue-900 mb-2">{t('widgets.howToUse')}</h4>
                <ul className="text-sm text-blue-700 space-y-1">
                  {selectedWidget === 'profile-badge' && (
                    <>
                      <li>• {t('widgets.copyHtmlCode')}</li>
                      <li>• {t('widgets.pasteIntoWebsite')}</li>
                      <li>• {t('widgets.adjustWidth')}</li>
                    </>
                  )}
                  {selectedWidget === 'email-signature' && (
                    <>
                      <li>• {t('widgets.copyHtmlCode')}</li>
                      <li>• {t('widgets.inGmail')}</li>
                      <li>• {t('widgets.inOutlook')}</li>
                    </>
                  )}
                  {selectedWidget === 'markdown' && (
                    <>
                      <li>• {t('widgets.copyMarkdown')}</li>
                      <li>• {t('widgets.pasteIntoReadme')}</li>
                      <li>• {t('widgets.worksOnGitHub')}</li>
                    </>
                  )}
                  {(selectedWidget === 'text-badge' || selectedWidget === 'impact-badge') && (
                    <>
                      <li>• {t('widgets.copyHtmlCode')}</li>
                      <li>• {t('widgets.pasteIntoBlog')}</li>
                      <li>• {t('widgets.customizeStyling')}</li>
                    </>
                  )}
                </ul>
              </div>
            </div>

            {/* Quick Links */}
            <div className="gcn-card p-6">
              <h3 className="font-semibold text-slate-900 mb-4">{t('widgets.directLinks')}</h3>
              <div className="space-y-3">
                <div className="flex items-center gap-3">
                  <span className="text-sm text-slate-500 w-24">{t('widgets.profile')}</span>
                  <Input 
                    value={`${APP_URL}/u/${user?.id}`}
                    readOnly
                    className="flex-1 text-sm"
                  />
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm text-slate-500 w-24">{t('widgets.profileImage')}</span>
                  <Input 
                    value={`${API_BASE}/api/og/profile/${user?.id}`}
                    readOnly
                    className="flex-1 text-sm"
                  />
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm text-slate-500 w-24">{t('widgets.impactCard')}</span>
                  <Input 
                    value={`${API_BASE}/api/og/impact/${user?.id}`}
                    readOnly
                    className="flex-1 text-sm"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default EmbeddableWidgetsPage;
