import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { toast } from 'sonner';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '../ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import { Badge } from '../ui/badge';
import { CountryFlag } from '../ui/CountryFlag';
import {
  Code,
  CheckCircle,
  XCircle,
  Warning,
  ArrowCounterClockwise,
  MagnifyingGlass,
  DownloadSimple,
  UploadSimple,
  FileCode as FileJson
} from '@phosphor-icons/react';

const LANGUAGE_MAP = {
  ar: 'Arabic',
  bg: 'Bulgarian', 
  cs: 'Czech',
  de: 'German',
  en: 'English',
  es: 'Spanish',
  fil: 'Filipino',
  fr: 'French',
  ha: 'Hausa',
  he: 'Hebrew',
  hi: 'Hindi',
  hu: 'Hungarian',
  kk: 'Kazakh',
  km: 'Khmer',
  ko: 'Korean',
  ky: 'Kyrgyz',
  mn: 'Mongolian',
  ms: 'Malay',
  ne: 'Nepali',
  pl: 'Polish',
  pt: 'Portuguese',
  ro: 'Romanian',
  ru: 'Russian',
  sw: 'Swahili',
  tg: 'Tajik',
  th: 'Thai',
  tk: 'Turkmen',
  tr: 'Turkish',
  uk: 'Ukrainian',
  uz: 'Uzbek',
  vi: 'Vietnamese',
  yo: 'Yoruba',
  zh: 'Chinese',
  zu: 'Zulu'
};

// Language Editor Dialog
export function LanguageEditorDialog({ isOpen, onClose }) {
  const { t } = useTranslation();
  const [languages, setLanguages] = useState([]);
  const [selectedLang, setSelectedLang] = useState('');
  const [content, setContent] = useState('');
  const [originalContent, setOriginalContent] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [validation, setValidation] = useState(null);
  const [searchKey, setSearchKey] = useState('');
  const [expandedKeys, setExpandedKeys] = useState({});

  // Fetch available languages
  useEffect(() => {
    if (isOpen && languages.length === 0) {
      fetchLanguages();
    }
  }, [isOpen]);

  const fetchLanguages = async () => {
    try {
      const response = await api.get('/admin/languages');
      setLanguages(response.data.languages || []);
    } catch (error) {
      console.error('Failed to fetch languages:', error);
      toast.error(t('toast.failed_to_load_languages'));
    }
  };

  // Load selected language file
  const loadLanguage = useCallback(async (langCode) => {
    if (!langCode) return;
    
    setLoading(true);
    try {
      const response = await api.get(`/admin/languages/${langCode}`);
      const jsonContent = JSON.stringify(response.data.content, null, 2);
      setContent(jsonContent);
      setOriginalContent(jsonContent);
      setSelectedLang(langCode);
      setValidation(null);
      setExpandedKeys({});
    } catch (error) {
      console.error('Failed to load language file:', error);
      toast.error(error.response?.data?.detail || t('toast.failed_to_load_language_file'));
    } finally {
      setLoading(false);
    }
  }, []);

  // Save changes
  const handleSave = async () => {
    if (!selectedLang) return;

    setSaving(true);
    try {
      // Parse and validate JSON
      const parsedContent = JSON.parse(content);
      
      await api.put(`/admin/languages/${selectedLang}`, {
        content: parsedContent
      });
      
      setOriginalContent(content);
      toast.success(`Language file t('toast.language_map_selectedlang_selectedlang') saved successfully`);
      
      // Run validation after save
      handleValidate();
    } catch (error) {
      console.error('Failed to save language file:', error);
      if (error.response?.status === 400) {
        toast.error(error.response.data.detail || t('toast.invalid_json_format'));
      } else {
        toast.error(error.response?.data?.detail || t('toast.failed_to_save_language_file'));
      }
    } finally {
      setSaving(false);
    }
  };

  // Validate language file
  const handleValidate = async () => {
    if (!selectedLang) return;
    
    try {
      const response = await api.post(`/admin/languages/${selectedLang}/validate`);
      setValidation(response.data);
      
      if (response.data.valid) {
        toast.success(t('toast.language_file_is_valid'));
      } else {
        toast.warning(`Found ${response.data.missing_keys?.length || 0} missing keys`);
      }
    } catch (error) {
      console.error('Validation failed:', error);
      toast.error(t('toast.failed_to_validate_language_file'));
    }
  };

  // Reset to original
  const handleReset = () => {
    setContent(originalContent);
    setExpandedKeys({});
    toast.info(t('toast.changes_reset_to_original'));
  };

  // Download as file
  const handleDownload = () => {
    const blob = new Blob([content], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${selectedLang}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    toast.success(t('toast.file_downloaded'));
  };

  // Upload from file
  const handleUpload = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const json = JSON.parse(e.target.result);
        setContent(JSON.stringify(json, null, 2));
        toast.success(t('toast.file_loaded_successfully'));
      } catch (err) {
        toast.error(t('toast.invalid_json_file'));
      }
    };
    reader.readAsText(file);
  };

  // Check for unsaved changes
  const hasChanges = content !== originalContent;

  // Get changed keys
  const getChangedKeys = () => {
    try {
      const original = JSON.parse(originalContent);
      const current = JSON.parse(content);
      const changed = [];
      
      const compare = (obj1, obj2, prefix = '') => {
        for (const key in obj1) {
          const fullKey = prefix ? `${prefix}.${key}` : key;
          if (typeof obj1[key] === 'object' && obj1[key] !== null) {
            compare(obj1[key], obj2[key], fullKey);
          } else if (obj1[key] !== obj2[key]) {
            changed.push(fullKey);
          }
        }
      };
      
      compare(original, current);
      return changed;
    } catch {
      return [];
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="bg-slate-900 border-white/10 text-white max-w-5xl max-h-[90vh] overflow-hidden">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Globe className="text-amber-400" size={24} />
            Language File Editor
          </DialogTitle>
          <DialogDescription className="text-slate-400">
            Edit translation files directly from the admin dashboard
          </DialogDescription>
        </DialogHeader>

        <div className="flex flex-col gap-4 mt-4">
          {/* Language Selector */}
          <div className="flex gap-3 items-center">
            <div className="flex-1">
              <Select 
                value={selectedLang} 
                onValueChange={loadLanguage}
                disabled={loading}
              >
                <SelectTrigger className="bg-slate-800/50 border-white/10 text-white">
                  <div className="flex items-center gap-2">
                    {selectedLang ? (
                      <CountryFlag languageCode={selectedLang} size="sm" />
                    ) : (
                      <CountryFlag languageCode="en" size="sm" />
                    )}
                  </div>
                  <SelectValue placeholder={t('common.selectLanguageToEdit')} />
                </SelectTrigger>
                <SelectContent className="bg-slate-800 border-white/10">
                  {languages.map((lang) => (
                    <SelectItem 
                      key={lang.code} 
                      value={lang.code}
                      className="text-white hover:bg-white/10"
                    >
                      <div className="flex items-center gap-2">
                        <CountryFlag languageCode={lang.code} size="sm" />
                        <span>{lang.name}</span>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            {selectedLang && (
              <Button 
                variant="outline" 
                size="sm"
                onClick={handleDownload}
                className="border-white/10 text-slate-300 hover:bg-white/10"
              >
                <DownloadSimple size={16} />
              </Button>
            )}
            
            <label className="cursor-pointer">
              <input 
                type="file" 
                accept=".json" 
                onChange={handleUpload}
                className="hidden"
                disabled={!selectedLang}
              />
              <Button 
                variant="outline" 
                size="sm"
                disabled={!selectedLang}
                className="border-white/10 text-slate-300 hover:bg-white/10"
              >
                <UploadSimple size={16} />
              </Button>
            </label>
          </div>

          {/* Status Bar */}
          {selectedLang && (
            <div className="flex items-center justify-between text-sm text-slate-400 bg-slate-800/30 p-2 rounded">
              <div className="flex items-center gap-4">
                {hasChanges && (
                  <span className="text-amber-400 flex items-center gap-1">
                    <Warning size={14} />
                    Unsaved changes
                  </span>
                )}
                {!hasChanges && content && (
                  <span className="text-green-400 flex items-center gap-1">
                    <CheckCircle size={14} />
                    All changes saved
                  </span>
                )}
              </div>
              
              <div className="flex items-center gap-2">
                {validation && (
                  <Badge 
                    variant={validation.valid ? 'default' : 'destructive'}
                    className={validation.valid ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}
                  >
                    {validation.valid ? (
                      <>
                        <CheckCircle size={12} className="mr-1" />
                        Valid
                      </>
                    ) : (
                      <>
                        <XCircle size={12} className="mr-1" />
                        {validation.missing_keys?.length || 0} missing keys
                      </>
                    )}
                  </Badge>
                )}
              </div>
            </div>
          )}

          {/* Editor Area */}
          {loading ? (
            <div className="h-96 flex items-center justify-center">
              <div className="w-8 h-8 border-2 border-amber-400 border-t-transparent rounded-full animate-spin" />
            </div>
          ) : selectedLang ? (
            <div className="flex-1 overflow-hidden">
              <Tabs defaultValue="editor" className="h-full">
                <TabsList className="bg-slate-800/50 border-white/10">
                  <TabsTrigger value="editor" className="text-slate-300">
                    <Code size={14} className="mr-1" />
                    JSON Editor
                  </TabsTrigger>
                  <TabsTrigger value="validation" className="text-slate-300">
                    <CheckCircle size={14} className="mr-1" />
                    Validation
                  </TabsTrigger>
                  <TabsTrigger value="changes" className="text-slate-300">
                    <ArrowCounterClockwise size={14} className="mr-1" />
                    Changes
                  </TabsTrigger>
                </TabsList>
                
                <TabsContent value="editor" className="mt-2 h-[400px]">
                  <Textarea
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    className="h-full font-mono text-sm bg-slate-950 border-white/10 text-slate-300 resize-none"
                    spellCheck={false}
                  />
                </TabsContent>
                
                <TabsContent value="validation" className="mt-2 h-[400px] overflow-auto">
                  {validation ? (
                    <div className="space-y-4">
                      <div className="grid grid-cols-3 gap-4">
                        <div className="bg-slate-800/50 p-3 rounded text-center">
                          <p className="text-2xl font-bold text-white">{validation.total_keys_source}</p>
                          <p className="text-slate-400 text-sm">Source Keys</p>
                        </div>
                        <div className="bg-slate-800/50 p-3 rounded text-center">
                          <p className="text-2xl font-bold text-white">{validation.total_keys_target}</p>
                          <p className="text-slate-400 text-sm">Target Keys</p>
                        </div>
                        <div className="bg-slate-800/50 p-3 rounded text-center">
                          <p className={`text-2xl font-bold ${validation.valid ? 'text-green-400' : 'text-red-400'}`}>
                            {validation.valid ? '✓' : '✗'}
                          </p>
                          <p className="text-slate-400 text-sm">Status</p>
                        </div>
                      </div>
                      
                      {validation.missing_keys?.length > 0 && (
                        <div className="bg-red-500/10 border border-red-500/20 rounded p-4">
                          <h4 className="text-red-400 font-medium mb-2 flex items-center gap-2">
                            <XCircle size={16} />
                            Missing Keys ({validation.missing_keys.length})
                          </h4>
                          <div className="max-h-40 overflow-auto">
                            {validation.missing_keys.map((key) => (
                              <code key={key} className="text-red-300 text-sm block font-mono">
                                {key}
                              </code>
                            ))}
                          </div>
                        </div>
                      )}
                      
                      {validation.extra_keys?.length > 0 && (
                        <div className="bg-yellow-500/10 border border-yellow-500/20 rounded p-4">
                          <h4 className="text-yellow-400 font-medium mb-2 flex items-center gap-2">
                            <Warning size={16} />
                            Extra Keys ({validation.extra_keys.length})
                          </h4>
                          <div className="max-h-40 overflow-auto">
                            {validation.extra_keys.slice(0, 20).map((key) => (
                              <code key={key} className="text-yellow-300 text-sm block font-mono">
                                {key}
                              </code>
                            ))}
                            {validation.extra_keys.length > 20 && (
                              <p className="text-yellow-400 text-sm">
                                ...and {validation.extra_keys.length - 20} more
                              </p>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="flex items-center justify-center h-full text-slate-400">
                      <Button 
                        variant="outline" 
                        onClick={handleValidate}
                        className="border-white/10 text-slate-300 hover:bg-white/10"
                      >
                        <CheckCircle size={16} className="mr-2" />
                        Run Validation
                      </Button>
                    </div>
                  )}
                </TabsContent>
                
                <TabsContent value="changes" className="mt-2 h-[400px] overflow-auto">
                  {hasChanges ? (
                    <div className="space-y-2">
                      <p className="text-slate-400 text-sm mb-4">
                        {getChangedKeys().length} key(s) modified
                      </p>
                      {getChangedKeys().slice(0, 50).map((key) => (
                        <div key={key} className="bg-slate-800/50 p-2 rounded text-sm">
                          <code className="text-amber-400 font-mono">{key}</code>
                        </div>
                      ))}
                      {getChangedKeys().length > 50 && (
                        <p className="text-slate-400 text-sm">
                          ...and {getChangedKeys().length - 50} more
                        </p>
                      )}
                    </div>
                  ) : (
                    <div className="flex items-center justify-center h-full text-slate-400">
                      No changes made
                    </div>
                  )}
                </TabsContent>
              </Tabs>
            </div>
          ) : (
            <div className="h-96 flex items-center justify-center text-slate-400">
              <div className="text-center">
                <CountryFlag languageCode="en" size="xl" className="mx-auto mb-4 opacity-50" />
                <p>{t('languageEditor.selectLanguageToEdit')}</p>
              </div>
            </div>
          )}
        </div>

        <DialogFooter className="mt-4">
          <div className="flex gap-2">
            {hasChanges && (
              <Button 
                variant="outline" 
                onClick={handleReset}
                className="border-white/10 text-slate-300 hover:bg-white/10"
              >
                <ArrowCounterClockwise size={16} className="mr-2" />
                Reset
              </Button>
            )}
          </div>
          <div className="flex gap-2">
            <Button 
              variant="outline" 
              onClick={onClose}
              className="border-white/10 text-slate-300 hover:bg-white/10"
            >
              Cancel
            </Button>
            <Button 
              onClick={handleSave}
              disabled={!selectedLang || !hasChanges || saving}
              className="bg-amber-500 hover:bg-amber-600 text-black"
            >
              {saving ? (
                <>
                  <div className="w-4 h-4 border-2 border-black border-t-transparent rounded-full animate-spin mr-2" />
                  Saving...
                </>
              ) : (
                <>
                  <CheckCircle size={16} className="mr-2" />
                  Save Changes
                </>
              )}
            </Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export default LanguageEditorDialog;