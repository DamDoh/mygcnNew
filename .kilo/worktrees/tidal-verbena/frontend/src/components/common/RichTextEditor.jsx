import React, { useState, useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { 
  TextAlignLeft, 
  TextAlignCenter, 
  TextAlignRight,
  List,
  LinkSimple,
  ImageSquare,
  Code,
  ChatsCircle,
  ArrowCounterClockwise,
  ArrowClockwise,
  TextB,
  TextItalic,
  TextUnderline,
  TextStrikethrough,
  Plugs,
  Trash,
  Check
} from '@phosphor-icons/react';

export function RichTextEditor({ 
  value, 
  onChange, 
  placeholder = 'Start writing...',
  minHeight = '300px'
}) {
  const { t } = useTranslation();
  const editorRef = useRef(null);
  const [history, setHistory] = useState([]);
  const [historyIndex, setHistoryIndex] = useState(-1);

  useEffect(() => {
    if (editorRef.current && value !== editorRef.current.innerHTML) {
      editorRef.current.innerHTML = value || '';
    }
  }, []);

  const saveHistory = () => {
    const content = editorRef.current?.innerHTML || '';
    const newHistory = history.slice(0, historyIndex + 1);
    newHistory.push(content);
    setHistory(newHistory);
    setHistoryIndex(newHistory.length - 1);
  };

  const execCommand = (command, value = null) => {
    document.execCommand(command, false, value);
    editorRef.current?.focus();
    saveHistory();
    onChange?.(editorRef.current.innerHTML);
  };

  const handleLink = () => {
    const url = prompt('Enter URL:');
    if (url) {
      execCommand('createLink', url);
    }
  };

  const handleImage = () => {
    const url = prompt('Enter image URL:');
    if (url) {
      execCommand('insertImage', url);
    }
  };

  const handleKeyDown = (e) => {
    if ((e.ctrlKey || e.metaKey) && (e.key === 'z' || e.key === 'y')) {
      e.preventDefault();
    }
  };

  const handleInput = () => {
    onChange?.(editorRef.current.innerHTML);
  };

  const insertHTML = (html) => {
    execCommand('insertHTML', html);
  };

  const ToolbarButton = ({ icon: Icon, onClick, active = false, title }) => (
    <button
      type="button"
      onClick={onClick}
      title={title}
      className={`p-2 rounded-lg transition-colors ${
        active 
          ? 'bg-amber-500/20 text-amber-400' 
          : 'hover:bg-white/10 text-slate-400 hover:text-white'
      }`}
    >
      <Icon size={18} />
    </button>
  );

  return (
    <div className="rich-text-editor border border-white/10 rounded-xl overflow-hidden bg-slate-900/50">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center gap-1 p-2 border-b border-white/10 bg-slate-800/50">
        {/* History */}
        <ToolbarButton 
          icon={ArrowCounterClockwise} 
          onClick={() => {
            if (historyIndex > 0) {
              const newIndex = historyIndex - 1;
              editorRef.current.innerHTML = history[newIndex];
              setHistoryIndex(newIndex);
              onChange?.(history[newIndex]);
            }
          }}
          title={t('richTextEditor.undo')}
        />
        <ToolbarButton 
          icon={ArrowClockwise} 
          onClick={() => {
            if (historyIndex < history.length - 1) {
              const newIndex = historyIndex + 1;
              editorRef.current.innerHTML = history[newIndex];
              setHistoryIndex(newIndex);
              onChange?.(history[newIndex]);
            }
          }}
          title={t('richTextEditor.redo')}
        />
        
        <div className="w-px h-6 bg-white/10 mx-1" />
        
        {/* Text Formatting */}
        <ToolbarButton 
          icon={TextB} 
          onClick={() => execCommand('bold')}
          title={t('richTextEditor.bold')}
        />
        <ToolbarButton 
          icon={TextItalic} 
          onClick={() => execCommand('italic')}
          title={t('richTextEditor.italic')}
        />
        <ToolbarButton 
          icon={TextUnderline} 
          onClick={() => execCommand('underline')}
          title={t('richTextEditor.underline')}
        />
        <ToolbarButton 
          icon={TextStrikethrough} 
          onClick={() => execCommand('strikeThrough')}
          title={t('richTextEditor.strikethrough')}
        />
        
        <div className="w-px h-6 bg-white/10 mx-1" />
        
        {/* Alignment */}
        <ToolbarButton 
          icon={TextAlignLeft} 
          onClick={() => execCommand('justifyLeft')}
          title={t('richTextEditor.alignLeft')}
        />
        <ToolbarButton 
          icon={TextAlignCenter} 
          onClick={() => execCommand('justifyCenter')}
          title={t('richTextEditor.alignCenter')}
        />
        <ToolbarButton 
          icon={TextAlignRight} 
          onClick={() => execCommand('justifyRight')}
          title={t('richTextEditor.alignRight')}
        />
        
        <div className="w-px h-6 bg-white/10 mx-1" />
        
        {/* Lists */}
        <ToolbarButton 
          icon={List} 
          onClick={() => execCommand('insertUnorderedList')}
          title={t('richTextEditor.bulletList')}
        />
        
        <div className="w-px h-6 bg-white/10 mx-1" />
        
        {/* Insert */}
        <ToolbarButton 
          icon={LinkSimple} 
          onClick={handleLink}
          title={t('richTextEditor.insertLink')}
        />
        <ToolbarButton 
          icon={ImageSquare} 
          onClick={handleImage}
          title={t('richTextEditor.insertImage')}
        />
        <ToolbarButton 
          icon={ChatsCircle} 
          onClick={() => execCommand('formatBlock', 'blockquote')}
          title={t('richTextEditor.quote')}
        />
        <ToolbarButton 
          icon={Code} 
          onClick={() => execCommand('formatBlock', 'pre')}
          title={t('richTextEditor.codeBlock')}
        />
        <ToolbarButton 
          icon={Plugs} 
          onClick={() => execCommand('formatBlock', 'h1')}
          title={t('richTextEditor.heading')}
        />
        
        <div className="w-px h-6 bg-white/10 mx-1" />
        
        {/* Clear */}
        <ToolbarButton 
          icon={Trash} 
          onClick={() => {
            execCommand('removeFormat');
            execCommand('clearChildren');
          }}
          title={t('richTextEditor.clearFormatting')}
        />
        
        <div className="w-px h-6 bg-white/10 mx-1" />
        
        {/* Quick Insert */}
        <button
          type="button"
          onClick={() => insertHTML('<p><strong>Section Title</strong></p><p>Enter your content here...</p>')}
          className="px-3 py-1 text-xs text-slate-400 hover:text-white hover:bg-white/10 rounded transition-colors"
        >
          Template
        </button>
      </div>
      
      {/* Editor Area */}
      <div
        ref={editorRef}
        contentEditable
        className="p-4 min-h-[300px] text-white prose prose-invert max-w-none focus:outline-none"
        style={{ minHeight }}
        onInput={handleInput}
        onKeyDown={handleKeyDown}
        dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(value || '') }}
        data-placeholder={placeholder}
      />
      
      {/* Editor Help */}
      <div className="px-4 py-2 border-t border-white/10 bg-slate-800/30 text-xs text-slate-500">
        Tip: Use Ctrl+B for bold, Ctrl+I for italic, Ctrl+U for underline
      </div>
    </div>
  );
}

// Modal for editing compliance documents
export function ComplianceDocumentEditor({ 
  isOpen, 
  onClose, 
  document,
  onSave,
  mode = 'create'
}) {
  const [formData, setFormData] = useState({
    title: '',
    document_type: 'terms_of_service',
    content: '',
    version: '1.0.0',
    region: '',
    effective_date: '',
    is_active: true,
    requires_acceptance: true,
    notify_users: true,
    notification_channels: ['email', 'in_app'],
    advance_notice_days: 7,
    changelog: ''
  });

  useEffect(() => {
    if (document && mode === 'edit') {
      setFormData({
        title: document.title || '',
        document_type: document.document_type || 'terms_of_service',
        content: document.content || '',
        version: document.version || '1.0.0',
        region: document.region || '',
        effective_date: document.effective_date ? document.effective_date.split('T')[0] : '',
        is_active: document.is_active ?? true,
        requires_acceptance: document.requires_acceptance ?? true,
        notify_users: document.notify_users ?? true,
        notification_channels: document.notification_channels || ['email', 'in_app'],
        advance_notice_days: document.advance_notice_days ?? 7,
        changelog: document.changelog || ''
      });
    } else {
      setFormData({
        title: '',
        document_type: 'terms_of_service',
        content: '',
        version: '1.0.0',
        region: '',
        effective_date: '',
        is_active: true,
        requires_acceptance: true,
        notify_users: true,
        notification_channels: ['email', 'in_app'],
        advance_notice_days: 7,
        changelog: ''
      });
    }
  }, [document, mode, isOpen]);

  const handleSubmit = (e) => {
    e.preventDefault();
    const submitData = {
      ...formData,
      effective_date: formData.effective_date ? new Date(formData.effective_date).toISOString() : null
    };
    onSave(submitData);
  };

  const documentTypes = [
    { value: 'terms_of_service', label: 'Terms of Service' },
    { value: 'privacy_policy', label: 'Privacy Policy' },
    { value: 'cookie_policy', label: 'Cookie Policy' },
    { value: 'acceptable_use', label: 'Acceptable Use Policy' },
    { value: 'custom', label: 'Custom Policy' }
  ];

  const regions = [
    { value: '', label: 'Global (All Regions)' },
    { value: 'US', label: 'United States' },
    { value: 'EU', label: 'European Union' },
    { value: 'GB', label: 'United Kingdom' },
    { value: 'CA', label: 'Canada' },
    { value: 'AU', label: 'Australia' },
    { value: 'JP', label: 'Japan' },
    { value: 'DE', label: 'Germany' },
    { value: 'FR', label: 'France' }
  ];

  const notificationChannels = [
    { value: 'email', label: 'Email' },
    { value: 'sms', label: 'SMS' },
    { value: 'push', label: 'Push Notifications' },
    { value: 'in_app', label: 'In-App Messages' }
  ];

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
      <div className="w-full max-w-4xl max-h-[90vh] overflow-hidden bg-slate-800 rounded-2xl border border-white/10 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-white/10">
          <h2 className="text-xl font-semibold text-white">
            {mode === 'create' ? 'Create Compliance Document' : 'Edit Compliance Document'}
          </h2>
          <button
            onClick={onClose}
            className="p-2 text-slate-400 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
          >
            <Trash size={20} />
          </button>
        </div>
        
        {/* Form */}
        <form onSubmit={handleSubmit} className="overflow-y-auto max-h-[calc(90vh-180px)]">
          <div className="p-6 space-y-6">
            {/* Title and Type */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-2">
                  Document Title
                </label>
                <input
                  type="text"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-amber-500/50"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-2">
                  Document Type
                </label>
                <select
                  value={formData.document_type}
                  onChange={(e) => setFormData({ ...formData, document_type: e.target.value })}
                  className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-amber-500/50"
                >
                  {documentTypes.map(type => (
                    <option key={type.value} value={type.value}>{type.label}</option>
                  ))}
                </select>
              </div>
            </div>
            
            {/* Version and Region */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-2">
                  Version
                </label>
                <input
                  type="text"
                  value={formData.version}
                  onChange={(e) => setFormData({ ...formData, version: e.target.value })}
                  className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-amber-500/50"
                  placeholder="1.0.0"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-2">
                  Region
                </label>
                <select
                  value={formData.region}
                  onChange={(e) => setFormData({ ...formData, region: e.target.value })}
                  className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-amber-500/50"
                >
                  {regions.map(region => (
                    <option key={region.value} value={region.value}>{region.label}</option>
                  ))}
                </select>
              </div>
            </div>
            
            {/* Effective Date */}
            <div>
              <label className="block text-sm font-medium text-slate-400 mb-2">
                Effective Date (for scheduled updates)
              </label>
              <input
                type="date"
                value={formData.effective_date}
                onChange={(e) => setFormData({ ...formData, effective_date: e.target.value })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-amber-500/50"
              />
            </div>
            
            {/* Content Editor */}
            <div>
              <label className="block text-sm font-medium text-slate-400 mb-2">
                Document Content
              </label>
              <RichTextEditor
                value={formData.content}
                onChange={(content) => setFormData({ ...formData, content })}
                minHeight="400px"
              />
            </div>
            
            {/* Changelog */}
            <div>
              <label className="block text-sm font-medium text-slate-400 mb-2">
                Changelog / Version Notes
              </label>
              <textarea
                value={formData.changelog}
                onChange={(e) => setFormData({ ...formData, changelog: e.target.value })}
                className="w-full px-4 py-3 bg-slate-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-amber-500/50"
                rows={3}
                placeholder={t('solutions.versionDescPlaceholder')}
              />
            </div>
            
            {/* Settings */}
            <div className="grid grid-cols-2 gap-6">
              <div className="space-y-4">
                <h4 className="text-sm font-medium text-white">Settings</h4>
                
                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.is_active}
                    onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                    className="w-5 h-5 rounded border-white/20 bg-slate-900 text-amber-500 focus:ring-amber-500"
                  />
                  <span className="text-slate-300">Active</span>
                </label>
                
                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.requires_acceptance}
                    onChange={(e) => setFormData({ ...formData, requires_acceptance: e.target.checked })}
                    className="w-5 h-5 rounded border-white/20 bg-slate-900 text-amber-500 focus:ring-amber-500"
                  />
                  <span className="text-slate-300">Requires User Acceptance</span>
                </label>
                
                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.notify_users}
                    onChange={(e) => setFormData({ ...formData, notify_users: e.target.checked })}
                    className="w-5 h-5 rounded border-white/20 bg-slate-900 text-amber-500 focus:ring-amber-500"
                  />
                  <span className="text-slate-300">Notify Users on Update</span>
                </label>
              </div>
              
              <div className="space-y-4">
                <h4 className="text-sm font-medium text-white">Notification Channels</h4>
                {notificationChannels.map(channel => (
                  <label key={channel.value} className="flex items-center gap-3 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formData.notification_channels.includes(channel.value)}
                      onChange={(e) => {
                        const channels = e.target.checked
                          ? [...formData.notification_channels, channel.value]
                          : formData.notification_channels.filter(c => c !== channel.value);
                        setFormData({ ...formData, notification_channels: channels });
                      }}
                      className="w-5 h-5 rounded border-white/20 bg-slate-900 text-amber-500 focus:ring-amber-500"
                    />
                    <span className="text-slate-300">{channel.label}</span>
                  </label>
                ))}
                
                <div className="pt-2">
                  <label className="block text-sm font-medium text-slate-400 mb-2">
                    Advance Notice (days)
                  </label>
                  <input
                    type="number"
                    value={formData.advance_notice_days}
                    onChange={(e) => setFormData({ ...formData, advance_notice_days: parseInt(e.target.value) || 7 })}
                    className="w-full px-4 py-2 bg-slate-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-amber-500/50"
                    min={1}
                    max={90}
                  />
                </div>
              </div>
            </div>
          </div>
          
          {/* Footer */}
          <div className="flex items-center justify-end gap-4 p-6 border-t border-white/10 bg-slate-800/50">
            <button
              type="button"
              onClick={onClose}
              className="px-6 py-3 text-slate-400 hover:text-white transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-6 py-3 bg-amber-500 hover:bg-amber-600 text-slate-900 font-medium rounded-lg transition-colors flex items-center gap-2"
            >
              <Check size={18} />
              {mode === 'create' ? 'Create Document' : 'Save Changes'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}