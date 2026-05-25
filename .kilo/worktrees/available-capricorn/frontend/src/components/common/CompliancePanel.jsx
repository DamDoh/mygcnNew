import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { 
  FileText, 
  Shield, 
  Globe, 
  Link as LinkIcon,
  Seal,
  Download,
  Plus,
  Pencil,
  Trash,
  Eye,
  Bell,
  Calendar,
  Warning,
  CheckCircle,
  Clock,
  ArrowClockwise
} from '@phosphor-icons/react';
import api from '../../lib/api';
import { RichTextEditor, ComplianceDocumentEditor } from '../common/RichTextEditor';

export function CompliancePanel() {
  const { t } = useTranslation();
  const [activeSubTab, setActiveSubTab] = useState('documents');
  const [documents, setDocuments] = useState([]);
  const [footerLinks, setFooterLinks] = useState([]);
  const [badges, setBadges] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [showEditor, setShowEditor] = useState(false);
  const [editMode, setEditMode] = useState('create');
  const [consents, setConsents] = useState([]);
  const [exportLoading, setExportLoading] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [docsResponse, linksResponse, badgesResponse, consentsResponse] = await Promise.all([
        api.get('/compliance/documents'),
        api.get('/compliance/footer-links'),
        api.get('/compliance/badges'),
        api.get('/compliance/consents').catch(() => ({ data: { consents: [] } }))
      ]);
      
      setDocuments(docsResponse.data.documents || []);
      setFooterLinks(linksResponse.data.links || []);
      setBadges(badgesResponse.data.badges || []);
      setConsents(consentsResponse.data.consents || []);
    } catch (error) {
      console.error('Failed to load compliance data:', error);
    }
    setLoading(false);
  };

  const handleSaveDocument = async (docData) => {
    try {
      if (editMode === 'create') {
        await api.post('/compliance/documents', docData);
      } else {
        await api.put(`/compliance/documents/${selectedDoc.id}`, docData);
      }
      setShowEditor(false);
      setSelectedDoc(null);
      loadData();
    } catch (error) {
      console.error('Failed to save document:', error);
    }
  };

  const handleDeleteDocument = async (docId) => {
    if (!confirm('Are you sure you want to delete this document?')) return;
    try {
      await api.delete(`/compliance/documents/${docId}`);
      loadData();
    } catch (error) {
      console.error('Failed to delete document:', error);
    }
  };

  const handlePreview = async (docId) => {
    try {
      const response = await api.get(`/compliance/preview/${docId}`);
      // Open preview in modal or new tab
      const previewWindow = window.open('', '_blank');
      if (previewWindow) {
        previewWindow.document.write(`
          <html>
            <head>
              <title>Preview: ${response.data.title}</title>
              <style>
                body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
                       max-width: 800px; margin: 0 auto; padding: 40px 20px; line-height: 1.6; }
                h2 { color: #1e293b; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.5rem; }
                h3 { color: #334155; }
                p { color: #475569; }
                ul { color: #475569; }
                li { margin-bottom: 0.5rem; }
              </style>
            </head>
            <body>${response.data.content}</body>
          </html>
        `);
      }
    } catch (error) {
      console.error('Failed to preview document:', error);
    }
  };

  const handlePublish = async (docId) => {
    if (!confirm('Are you sure you want to publish this document? It will become visible to all users.')) return;
    try {
      await api.post(`/compliance/publish/${docId}`);
      alert('Document published successfully!');
      loadData();
    } catch (error) {
      console.error('Failed to publish document:', error);
    }
  };

  const handleArchive = async (docId) => {
    if (!confirm('Are you sure you want to archive this document? It will no longer be visible to users.')) return;
    try {
      await api.post(`/compliance/archive/${docId}`);
      alert('Document archived successfully!');
      loadData();
    } catch (error) {
      console.error('Failed to archive document:', error);
    }
  };

  const handleSendNotification = async (docId) => {
    const message = prompt('Enter notification message for users:');
    if (!message) return;
    try {
      const response = await api.post('/compliance/notify', {
        document_id: docId,
        notification_type: 'update',
        message: message,
        channels: ['email', 'in_app'],
        target_users: 'pending'
      });
      alert(`Notification sent to ${response.data.sent_count} users!`);
    } catch (error) {
      console.error('Failed to send notification:', error);
    }
  };

  const handleExport = async (exportType) => {
    setExportLoading(true);
    try {
      const response = await api.post('/compliance/export', {
        export_type: exportType,
        format: 'csv'
      });
      // In production, would trigger download
      alert(`Export generated with ${response.data.record_count} records`);
    } catch (error) {
      console.error('Failed to export:', error);
    }
    setExportLoading(false);
  };

  // Footer Link Management
  const [showLinkEditor, setShowLinkEditor] = useState(false);
  const [linkForm, setLinkForm] = useState({ title: '', url: '', order: 0, is_visible: true, region: '' });

  const handleSaveLink = async () => {
    try {
      await api.post('/compliance/footer-links', linkForm);
      setShowLinkEditor(false);
      setLinkForm({ title: '', url: '', order: 0, is_visible: true, region: '' });
      loadData();
    } catch (error) {
      console.error('Failed to save link:', error);
    }
  };

  const handleDeleteLink = async (linkId) => {
    if (!confirm('Delete this footer link?')) return;
    try {
      await api.delete(`/compliance/footer-links/${linkId}`);
      loadData();
    } catch (error) {
      console.error('Failed to delete link:', error);
    }
  };

  // Badge Management
  const [showBadgeEditor, setShowBadgeEditor] = useState(false);
  const [badgeForm, setBadgeForm] = useState({ name: '', description: '', image_url: '', order: 0, is_visible: true, region: '' });

  const handleSaveBadge = async () => {
    try {
      await api.post('/compliance/badges', badgeForm);
      setShowBadgeEditor(false);
      setBadgeForm({ name: '', description: '', image_url: '', order: 0, is_visible: true, region: '' });
      loadData();
    } catch (error) {
      console.error('Failed to save badge:', error);
    }
  };

  const handleDeleteBadge = async (badgeId) => {
    if (!confirm('Delete this compliance badge?')) return;
    try {
      await api.delete(`/compliance/badges/${badgeId}`);
      loadData();
    } catch (error) {
      console.error('Failed to delete badge:', error);
    }
  };

  const docTypeLabels = {
    terms_of_service: 'Terms of Service',
    privacy_policy: 'Privacy Policy',
    cookie_policy: 'Cookie Policy',
    acceptable_use: 'Acceptable Use Policy',
    custom: 'Custom Policy'
  };

  const SubTabButton = ({ id, icon: Icon, label }) => (
    <button
      onClick={() => setActiveSubTab(id)}
      className={`px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 ${
        activeSubTab === id 
          ? 'bg-amber-500 text-slate-900' 
          : 'text-slate-400 hover:text-white hover:bg-white/5'
      }`}
    >
      <Icon size={18} />
      {label}
    </button>
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-amber-500" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Sub-Tab Navigation */}
      <div className="flex items-center gap-2 bg-slate-800/30 p-1 rounded-xl w-fit">
        <SubTabButton id="documents" icon={FileText} label="Documents" />
        <SubTabButton id="links" icon={LinkIcon} label="Footer Links" />
        <SubTabButton id="badges" icon={Seal} label="Badges" />
        <SubTabButton id="audit" icon={Download} label="Audit & Export" />
      </div>

      {/* Documents Tab */}
      {activeSubTab === 'documents' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white">Compliance Documents</h3>
            <button
              onClick={() => {
                setEditMode('create');
                setSelectedDoc(null);
                setShowEditor(true);
              }}
              className="px-4 py-2 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-lg transition-colors flex items-center gap-2"
            >
              <Plus size={18} />
              New Document
            </button>
          </div>

          {documents.length === 0 ? (
            <div className="text-center py-12 text-slate-400">
              <FileText size={48} className="mx-auto mb-4 opacity-50" />
              <p>{t('compliance.noDocuments')}</p>
            </div>
          ) : (
            <div className="grid gap-4">
              {documents.map(doc => (
                <div
                  key={doc.id}
                  className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur-xl border border-white/10 rounded-xl p-4 hover:border-white/20 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <h4 className="text-lg font-semibold text-white">{doc.title}</h4>
                        <span className="px-2 py-1 text-xs rounded-full bg-slate-700 text-slate-300">
                          {docTypeLabels[doc.document_type] || doc.document_type}
                        </span>
                        {doc.is_active ? (
                          <span className="px-2 py-1 text-xs rounded-full bg-emerald-500/20 text-emerald-400 flex items-center gap-1">
                            <CheckCircle size={12} /> Active
                          </span>
                        ) : (
                          <span className="px-2 py-1 text-xs rounded-full bg-slate-600 text-slate-400 flex items-center gap-1">
                            <Clock size={12} /> Inactive
                          </span>
                        )}
                        {doc.region && (
                          <span className="px-2 py-1 text-xs rounded-full bg-blue-500/20 text-blue-400">
                            {doc.region}
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-slate-400">Version {doc.version}</p>
                      {doc.effective_date && (
                        <p className="text-sm text-slate-500 mt-1">
                          Effective: {new Date(doc.effective_date).toLocaleDateString()}
                        </p>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => {
                          setEditMode('edit');
                          setSelectedDoc(doc);
                          setShowEditor(true);
                        }}
                        className="p-2 text-slate-400 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
                        title={t('compliance.editBtn')}
                      >
                        <Pencil size={18} />
                      </button>
                      <button
                        onClick={() => handlePreview(doc.id)}
                        className="p-2 text-slate-400 hover:text-blue-400 hover:bg-blue-500/10 rounded-lg transition-colors"
                        title={t('compliance.previewBtn')}
                      >
                        <Eye size={18} />
                      </button>
                      {!doc.is_active ? (
                        <button
                          onClick={() => handlePublish(doc.id)}
                          className="p-2 text-slate-400 hover:text-emerald-400 hover:bg-emerald-500/10 rounded-lg transition-colors"
                          title={t('compliance.publishBtn')}
                        >
                          <Globe size={18} />
                        </button>
                      ) : (
                        <button
                          onClick={() => handleArchive(doc.id)}
                          className="p-2 text-slate-400 hover:text-amber-400 hover:bg-amber-500/10 rounded-lg transition-colors"
                          title={t('compliance.archiveBtn')}
                        >
                          <Seal size={18} />
                        </button>
                      )}
                      <button
                        onClick={() => handleDeleteDocument(doc.id)}
                        className="p-2 text-slate-400 hover:text-red-400 hover:bg-red-500/10 rounded-lg transition-colors"
                        title={t('compliance.deleteBtn')}
                      >
                        <Trash size={18} />
                      </button>
                    </div>
                  </div>
                  {doc.changelog && (
                    <div className="mt-3 pt-3 border-t border-white/10">
                      <p className="text-sm text-slate-500">{doc.changelog}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Footer Links Tab */}
      {activeSubTab === 'links' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white">{t('compliance.footerLinks')}</h3>
            <button
              onClick={() => setShowLinkEditor(true)}
              className="px-4 py-2 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-lg transition-colors flex items-center gap-2"
            >
              <Plus size={18} />
              Add Link
            </button>
          </div>

          {footerLinks.length === 0 ? (
            <div className="text-center py-12 text-slate-400">
              <LinkIcon size={48} className="mx-auto mb-4 opacity-50" />
              <p>{t('compliance.noFooterLinks')}</p>
            </div>
          ) : (
            <div className="grid gap-3">
              {footerLinks.map(link => (
                <div
                  key={link.id}
                  className="flex items-center justify-between bg-slate-800/30 border border-white/10 rounded-lg p-4"
                >
                  <div>
                    <h4 className="text-white font-medium">{link.title}</h4>
                    <p className="text-sm text-slate-400">{link.url}</p>
                    {link.region && (
                      <span className="text-xs text-slate-500">Region: {link.region}</span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => {
                        setLinkForm(link);
                        setShowLinkEditor(true);
                      }}
                      className="p-2 text-slate-400 hover:text-white hover:bg-white/10 rounded-lg"
                    >
                      <Pencil size={16} />
                    </button>
                    <button
                      onClick={() => handleDeleteLink(link.id)}
                      className="p-2 text-slate-400 hover:text-red-400 hover:bg-red-500/10 rounded-lg"
                    >
                      <Trash size={16} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Badges Tab */}
      {activeSubTab === 'badges' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white">Compliance Badges</h3>
            <button
              onClick={() => setShowBadgeEditor(true)}
              className="px-4 py-2 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-lg transition-colors flex items-center gap-2"
            >
              <Plus size={18} />
              Add Badge
            </button>
          </div>

          {badges.length === 0 ? (
            <div className="text-center py-12 text-slate-400">
              <Seal size={48} className="mx-auto mb-4 opacity-50" />
              <p>{t('compliance.noBadges')}</p>
            </div>
          ) : (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
              {badges.map(badge => (
                <div
                  key={badge.id}
                  className="bg-slate-800/30 border border-white/10 rounded-lg p-4 text-center"
                >
                  {badge.image_url && (
                    <img src={badge.image_url} alt={badge.name} className="w-16 h-16 mx-auto mb-2 object-contain" />
                  )}
                  <h4 className="text-white font-medium">{badge.name}</h4>
                  <p className="text-sm text-slate-400 mt-1">{badge.description}</p>
                  <div className="flex items-center justify-center gap-2 mt-3">
                    <button
                      onClick={() => {
                        setBadgeForm(badge);
                        setShowBadgeEditor(true);
                      }}
                      className="p-1.5 text-slate-400 hover:text-white hover:bg-white/10 rounded"
                    >
                      <Pencil size={14} />
                    </button>
                    <button
                      onClick={() => handleDeleteBadge(badge.id)}
                      className="p-1.5 text-slate-400 hover:text-red-400 hover:bg-red-500/10 rounded"
                    >
                      <Trash size={14} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Audit & Export Tab */}
      {activeSubTab === 'audit' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-slate-800/30 border border-white/10 rounded-xl p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-3 bg-amber-500/20 rounded-xl">
                  <Download size={24} className="text-amber-400" />
                </div>
                <div>
                  <h4 className="text-white font-semibold">Export All Consents</h4>
                  <p className="text-sm text-slate-400">Download all user consent records</p>
                </div>
              </div>
              <button
                onClick={() => handleExport('all_consents')}
                disabled={exportLoading}
                className="w-full py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg transition-colors"
              >
                {exportLoading ? 'Exporting...' : 'Export CSV'}
              </button>
            </div>

            <div className="bg-slate-800/30 border border-white/10 rounded-xl p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-3 bg-blue-500/20 rounded-xl">
                  <Shield size={24} className="text-blue-400" />
                </div>
                <div>
                  <h4 className="text-white font-semibold">Audit Log</h4>
                  <p className="text-sm text-slate-400">Complete audit trail of all consents</p>
                </div>
              </div>
              <button
                onClick={() => handleExport('audit_log')}
                disabled={exportLoading}
                className="w-full py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg transition-colors"
              >
                {exportLoading ? 'Exporting...' : 'Export Audit Log'}
              </button>
            </div>
          </div>

          {/* Recent Consents */}
          <div className="bg-slate-800/30 border border-white/10 rounded-xl p-6">
            <h4 className="text-white font-semibold mb-4">Recent Consent Records</h4>
            {consents.length === 0 ? (
              <p className="text-slate-400 text-center py-8">No consent records yet</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="text-left text-sm text-slate-400 border-b border-white/10">
                      <th className="pb-3">User</th>
                      <th className="pb-3">Document</th>
                      <th className="pb-3">Version</th>
                      <th className="pb-3">Accepted</th>
                      <th className="pb-3">IP Address</th>
                    </tr>
                  </thead>
                  <tbody>
                    {consents.slice(0, 10).map(consent => (
                      <tr key={consent.id} className="text-sm border-b border-white/5">
                        <td className="py-3 text-white">{consent.user_id}</td>
                        <td className="py-3 text-slate-300">{consent.document_title}</td>
                        <td className="py-3 text-slate-400">{consent.accepted_version}</td>
                        <td className="py-3 text-slate-400">
                          {new Date(consent.accepted_at).toLocaleString()}
                        </td>
                        <td className="py-3 text-slate-500 font-mono text-xs">{consent.ip_address}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Document Editor Modal */}
      <ComplianceDocumentEditor
        isOpen={showEditor}
        onClose={() => {
          setShowEditor(false);
          setSelectedDoc(null);
        }}
        document={selectedDoc}
        onSave={handleSaveDocument}
        mode={editMode}
      />

      {/* Link Editor Modal */}
      {showLinkEditor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <div className="w-full max-w-md bg-slate-800 rounded-2xl border border-white/10 p-6">
            <h3 className="text-lg font-semibold text-white mb-4">
              {linkForm.id ? 'Edit Footer Link' : 'Add Footer Link'}
            </h3>
            <div className="space-y-4">
              <input
                type="text"
                placeholder={t('compliance.titlePlaceholder')}
                value={linkForm.title}
                onChange={(e) => setLinkForm({ ...linkForm, title: e.target.value })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white"
              />
              <input
                type="url"
                placeholder={t('compliance.urlPlaceholder')}
                value={linkForm.url}
                onChange={(e) => setLinkForm({ ...linkForm, url: e.target.value })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white"
              />
              <input
                type="number"
                placeholder={t('compliance.orderPlaceholder')}
                value={linkForm.order}
                onChange={(e) => setLinkForm({ ...linkForm, order: parseInt(e.target.value) || 0 })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white"
              />
              <select
                value={linkForm.region}
                onChange={(e) => setLinkForm({ ...linkForm, region: e.target.value })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white"
              >
                <option value="">{t('compliance.allRegions')}</option>
                <option value="US">{t('compliance.unitedStates')}</option>
                <option value="EU">{t('compliance.europeanUnion')}</option>
                <option value="GB">{t('compliance.unitedKingdom')}</option>
              </select>
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={linkForm.is_visible}
                  onChange={(e) => setLinkForm({ ...linkForm, is_visible: e.target.checked })}
                  className="w-5 h-5 rounded border-white/20 bg-slate-900 text-amber-500"
                />
                <span className="text-slate-300">Visible</span>
              </label>
            </div>
            <div className="flex justify-end gap-4 mt-6">
              <button
                onClick={() => {
                  setShowLinkEditor(false);
                  setLinkForm({ title: '', url: '', order: 0, is_visible: true, region: '' });
                }}
                className="px-4 py-2 text-slate-400 hover:text-white"
              >
                Cancel
              </button>
              <button
                onClick={handleSaveLink}
                className="px-4 py-2 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-lg"
              >
                Save
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Badge Editor Modal */}
      {showBadgeEditor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <div className="w-full max-w-md bg-slate-800 rounded-2xl border border-white/10 p-6">
            <h3 className="text-lg font-semibold text-white mb-4">
              {badgeForm.id ? 'Edit Badge' : 'Add Compliance Badge'}
            </h3>
            <div className="space-y-4">
              <input
                type="text"
                placeholder={t('compliance.namePlaceholder')}
                value={badgeForm.name}
                onChange={(e) => setBadgeForm({ ...badgeForm, name: e.target.value })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white"
              />
              <textarea
                placeholder={t('compliance.descPlaceholder')}
                value={badgeForm.description}
                onChange={(e) => setBadgeForm({ ...badgeForm, description: e.target.value })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white"
                rows={2}
              />
              <input
                type="url"
                placeholder={t('compliance.imageUrlPlaceholder')}
                value={badgeForm.image_url}
                onChange={(e) => setBadgeForm({ ...badgeForm, image_url: e.target.value })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white"
              />
              <input
                type="number"
                placeholder={t('compliance.orderPlaceholder')}
                value={badgeForm.order}
                onChange={(e) => setBadgeForm({ ...badgeForm, order: parseInt(e.target.value) || 0 })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white"
              />
              <select
                value={badgeForm.region}
                onChange={(e) => setBadgeForm({ ...badgeForm, region: e.target.value })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white"
              >
                <option value="">{t('compliance.allRegions')}</option>
                <option value="US">{t('compliance.unitedStates')}</option>
                <option value="EU">{t('compliance.europeanUnion')}</option>
                <option value="GB">{t('compliance.unitedKingdom')}</option>
              </select>
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={badgeForm.is_visible}
                  onChange={(e) => setBadgeForm({ ...badgeForm, is_visible: e.target.checked })}
                  className="w-5 h-5 rounded border-white/20 bg-slate-900 text-amber-500"
                />
                <span className="text-slate-300">Visible</span>
              </label>
            </div>
            <div className="flex justify-end gap-4 mt-6">
              <button
                onClick={() => {
                  setShowBadgeEditor(false);
                  setBadgeForm({ name: '', description: '', image_url: '', order: 0, is_visible: true, region: '' });
                }}
                className="px-4 py-2 text-slate-400 hover:text-white"
              >
                Cancel
              </button>
              <button
                onClick={handleSaveBadge}
                className="px-4 py-2 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-lg"
              >
                Save
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}