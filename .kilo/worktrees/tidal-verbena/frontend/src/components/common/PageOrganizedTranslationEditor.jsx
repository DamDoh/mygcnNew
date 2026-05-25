import React, { useState, useEffect, useMemo, useCallback } from 'react';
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
import { Badge } from '../ui/badge';
import { Checkbox } from '../ui/checkbox';
import { CountryFlag } from '../ui/CountryFlag';
import {
  Globe,
  CheckCircle,
  XCircle,
  Warning,
  MagnifyingGlass,
  CaretRight,
  CaretDown,
  Folder,
  FolderOpen,
  TextAa,
  ChatCircle,
  House,
  User,
  Users,
  Calendar,
  BookOpen,
  Envelope,
  Gear,
  SignIn,
  Cube,
  Star,
  Lightning,
  ChartPie,
  List,
  Funnel,
  ArrowsDownUp,
  DownloadSimple,
  UploadSimple,
  FloppyDisk,
  ArrowCounterClockwise,
  WarningCircle,
  X,
  EnvelopeSimple,
  Copy,
  Translate,
  ArrowsOut,
  ArrowSquareOut as ArrowSquare,
  Square,
  SquaresFour,
  Eye,
  Prohibit
} from '@phosphor-icons/react';

// Define the hierarchical page/section structure
const PAGE_STRUCTURE = {
  header: {
    id: 'header',
    label: 'Header',
    icon: House,
    subsections: {
      navigation: { id: 'navigation', label: 'Navigation' },
      logo: { id: 'logo', label: 'Logo & Brand' },
      menus: { id: 'menus', label: 'Menu Items' },
      search: { id: 'search', label: 'Search Bar' },
      userMenu: { id: 'userMenu', label: 'User Menu' }
    }
  },
  footer: {
    id: 'footer',
    label: 'Footer',
    icon: Folder,
    subsections: {
      links: { id: 'links', label: 'Footer Links' },
      social: { id: 'social', label: 'Social Media' },
      copyright: { id: 'copyright', label: 'Copyright' },
      newsletter: { id: 'newsletter', label: 'Newsletter' }
    }
  },
  common: {
    id: 'common',
    label: 'Common',
    icon: Cube,
    subsections: {
      buttons: { id: 'buttons', label: 'Buttons & Actions' },
      forms: { id: 'forms', label: 'Form Labels' },
      messages: { id: 'messages', label: 'Messages & Alerts' },
      loading: { id: 'loading', label: 'Loading States' },
      errors: { id: 'errors', label: 'Error Messages' },
      validation: { id: 'validation', label: 'Validation' },
      pagination: { id: 'pagination', label: 'Pagination' },
      filtering: { id: 'filtering', label: 'Filters & Sorting' }
    }
  },
  homepage: {
    id: 'homepage',
    label: 'Homepage',
    icon: House,
    subsections: {
      hero: { id: 'hero', label: 'Hero Section' },
      features: { id: 'features', label: 'Features' },
      stats: { id: 'stats', label: 'Statistics' },
      cta: { id: 'cta', label: 'Call to Action' },
      testimonials: { id: 'testimonials', label: 'Testimonials' },
      partners: { id: 'partners', label: 'Partners' }
    }
  },
  auth: {
    id: 'auth',
    label: 'Authentication',
    icon: SignIn,
    subsections: {
      login: { id: 'login', label: 'Login' },
      register: { id: 'register', label: 'Register' },
      password: { id: 'password', label: 'Password Reset' },
      verify: { id: 'verify', label: 'Email Verification' }
    }
  },
  profile: {
    id: 'profile',
    label: 'Profile',
    icon: User,
    subsections: {
      view: { id: 'view', label: 'Profile View' },
      edit: { id: 'edit', label: 'Profile Edit' },
      avatar: { id: 'avatar', label: 'Avatar & Photo' },
      bio: { id: 'bio', label: 'Bio & About' },
      experience: { id: 'experience', label: 'Experience' },
      education: { id: 'education', label: 'Education' },
      skills: { id: 'skills', label: 'Skills' },
      settings: { id: 'settings', label: 'Settings' }
    }
  },
  councilRooms: {
    id: 'councilRooms',
    label: 'Council Rooms',
    icon: Users,
    subsections: {
      list: { id: 'list', label: 'Room List' },
      view: { id: 'view', label: 'Room View' },
      discussion: { id: 'discussion', label: 'Discussion' },
      decisions: { id: 'decisions', label: 'Decisions' },
      actionPlan: { id: 'actionPlan', label: 'Action Plan' },
      resources: { id: 'resources', label: 'Resources' },
      meetings: { id: 'meetings', label: 'Meetings' },
      team: { id: 'team', label: 'Team' }
    }
  },
  events: {
    id: 'events',
    label: 'Events',
    icon: Calendar,
    subsections: {
      list: { id: 'list', label: 'Event List' },
      details: { id: 'details', label: 'Event Details' },
      tickets: { id: 'tickets', label: 'Tickets' },
      registration: { id: 'registration', label: 'Registration' }
    }
  },
  feed: {
    id: 'feed',
    label: 'Feed',
    icon: List,
    subsections: {
      main: { id: 'main', label: 'Main Feed' },
      post: { id: 'post', label: 'Post' },
      comments: { id: 'comments', label: 'Comments' },
      share: { id: 'share', label: 'Share' }
    }
  },
  blog: {
    id: 'blog',
    label: 'Blog',
    icon: BookOpen,
    subsections: {
      list: { id: 'list', label: 'Blog List' },
      post: { id: 'post', label: 'Blog Post' },
      categories: { id: 'categories', label: 'Categories' },
      author: { id: 'author', label: 'Author' }
    }
  },
  solutions: {
    id: 'solutions',
    label: 'Solutions',
    icon: Lightning,
    subsections: {
      list: { id: 'list', label: 'Solutions List' },
      details: { id: 'details', label: 'Solution Details' },
      create: { id: 'create', label: 'Create Solution' },
      voting: { id: 'voting', label: 'Voting' }
    }
  },
  about: {
    id: 'about',
    label: 'About Us',
    icon: User,
    subsections: {
      mission: { id: 'mission', label: 'Mission & Vision' },
      story: { id: 'story', label: 'Our Story' },
      team: { id: 'team', label: 'Team' },
      contact: { id: 'contact', label: 'Contact' },
      faq: { id: 'faq', label: 'FAQ' }
    }
  },
  admin: {
    id: 'admin',
    label: 'Admin Dashboard',
    icon: Gear,
    subsections: {
      overview: { id: 'overview', label: 'Overview' },
      users: { id: 'users', label: 'User Management' },
      moderation: { id: 'moderation', label: 'Moderation' },
      analytics: { id: 'analytics', label: 'Analytics' },
      settings: { id: 'settings', label: 'Settings' },
      security: { id: 'security', label: 'Security' }
    }
  },
  achievements: {
    id: 'achievements',
    label: 'Achievements',
    icon: Star,
    subsections: {
      badges: { id: 'badges', label: 'Badges' },
      progress: { id: 'progress', label: 'Progress' },
      rewards: { id: 'rewards', label: 'Rewards' }
    }
  },
  digest: {
    id: 'digest',
    label: 'Digest Emails',
    icon: EnvelopeSimple,
    subsections: {
      settings: { id: 'settings', label: 'Settings' },
      content: { id: 'content', label: 'Content' },
      analytics: { id: 'analytics', label: 'Analytics' }
    }
  }
};

// Map translation keys to page/section
function categorizeKey(key, translations) {
  const keyLower = key.toLowerCase();
  const sections = PAGE_STRUCTURE;
  
  // Check each section
  for (const [sectionKey, section] of Object.entries(sections)) {
    // Check if the key starts with the section name
    if (keyLower.startsWith(sectionKey) || key.startsWith(sectionKey)) {
      // Try to find matching subsection
      const subsections = section.subsections;
      for (const [subKey, subsection] of Object.entries(subsections)) {
        if (keyLower.includes(subKey) || key.startsWith(`${sectionKey}.${subKey}`)) {
          return { section: sectionKey, subsection: subKey };
        }
      }
      return { section: sectionKey, subsection: null };
    }
  }
  
  // Default to 'common' for unmatched keys
  return { section: 'common', subsection: null };
}

// Group translations by page and section
function groupTranslationsByPage(translations, sourceLang = 'en') {
  const grouped = {};
  
  // Get all keys from translations
  const allKeys = new Set();
  if (translations[sourceLang]) {
    const collectKeys = (obj, prefix = '') => {
      for (const key in obj) {
        const fullKey = prefix ? `${prefix}.${key}` : key;
        if (typeof obj[key] === 'object' && obj[key] !== null) {
          collectKeys(obj[key], fullKey);
        } else {
          allKeys.add(fullKey);
        }
      }
    };
    collectKeys(translations[sourceLang]);
  }
  
  // Categorize each key
  allKeys.forEach(key => {
    const { section, subsection } = categorizeKey(key, translations);
    if (!grouped[section]) {
      grouped[section] = { 
        _keys: new Set(),
        _subsections: {} 
      };
    }
    grouped[section]._keys.add(key);
    
    if (subsection) {
      if (!grouped[section]._subsections[subsection]) {
        grouped[section]._subsections[subsection] = new Set();
      }
      grouped[section]._subsections[subsection].add(key);
    }
  });
  
  return grouped;
}

// Language code to name mapping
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

// Completion indicator component
function CompletionIndicator({ percent, size = 'md' }) {
  const getColor = () => {
    if (percent >= 90) return 'bg-emerald-500';
    if (percent >= 70) return 'bg-amber-500';
    if (percent >= 50) return 'bg-orange-500';
    return 'bg-red-500';
  };
  
  const getSize = () => {
    if (size === 'sm') return 'w-2 h-2';
    if (size === 'lg') return 'w-4 h-4';
    return 'w-3 h-3';
  };
  
  return (
    <div className={`${getSize()} rounded-full ${getColor()} flex-shrink-0`} title={`${percent.toFixed(0)}% complete`} />
  );
}

// Expandable category component
function CategorySection({ 
  category, 
  isExpanded, 
  onToggle, 
  translationData,
  targetLang,
  sourceLang 
}) {
  const { t } = useTranslation();
  const categoryInfo = PAGE_STRUCTURE[category];
  const Icon = categoryInfo?.icon || Folder;
  
  // Calculate completion for this category
  const calculateCompletion = useCallback(() => {
    if (!translationData || !translationData[sourceLang] || !translationData[targetLang]) {
      return 100;
    }
    
    const getValue = (obj, key) => {
      const parts = key.split('.');
      let value = obj;
      for (const part of parts) {
        if (value && typeof value === 'object') {
          value = value[part];
        } else {
          return undefined;
        }
      }
      return value;
    };
    
    // Get all keys for this category
    const keys = getCategoryKeys(category, translationData[sourceLang]);
    if (keys.length === 0) return 100;
    
    let translated = 0;
    keys.forEach(key => {
      const sourceValue = getValue(translationData[sourceLang], key);
      const targetValue = getValue(translationData[targetLang], key);
      if (sourceValue && targetValue && targetValue !== sourceValue) {
        translated++;
      } else if (!sourceValue) {
        translated++; // Optional keys
      }
    });
    
    return (translated / keys.length) * 100;
  }, [translationData, sourceLang, targetLang, category]);
  
  const completion = calculateCompletion();
  const subsections = categoryInfo?.subsections || {};
  const subsectionKeys = Object.keys(subsections);
  
  return (
    <div className="border border-white/10 rounded-lg overflow-hidden">
      <button
        onClick={onToggle}
        className="w-full flex items-center gap-3 p-3 bg-slate-800/50 hover:bg-slate-800 transition-colors"
      >
        {isExpanded ? (
          <CaretDown size={18} className="text-slate-400" />
        ) : (
          <CaretRight size={18} className="text-slate-400" />
        )}
        <Icon size={20} className="text-amber-400" />
        <span className="flex-1 text-left font-medium text-white">
          {categoryInfo?.label || category}
        </span>
        <CompletionIndicator percent={completion} size="sm" />
        {subsectionKeys.length > 0 && (
          <Badge variant="outline" className="text-xs border-white/20 text-slate-400">
            {subsectionKeys.length}
          </Badge>
        )}
      </button>
      
      {isExpanded && (
        <div className="bg-slate-900/50 divide-y divide-white/5">
          {subsectionKeys.map(subKey => (
            <SubsectionRow
              key={subKey}
              category={category}
              subsection={subKey}
              label={subsections[subKey]?.label || subKey}
              translationData={translationData}
              targetLang={targetLang}
              sourceLang={sourceLang}
            />
          ))}
        </div>
      )}
    </div>
  );
}

// Subsection row component
function SubsectionRow({ 
  category, 
  subsection, 
  label,
  translationData,
  targetLang,
  sourceLang,
  onSelect,
  isSelected
}) {
  const { t } = useTranslation();
  
  const calculateCompletion = useCallback(() => {
    if (!translationData || !translationData[sourceLang] || !translationData[targetLang]) {
      return 100;
    }
    
    const getValue = (obj, key) => {
      const parts = key.split('.');
      let value = obj;
      for (const part of parts) {
        if (value && typeof value === 'object') {
          value = value[part];
        } else {
          return undefined;
        }
      }
      return value;
    };
    
    // Get keys for this subsection
    const keys = getSubsectionKeys(category, subsection, translationData[sourceLang]);
    if (keys.length === 0) return 100;
    
    let translated = 0;
    keys.forEach(key => {
      const sourceValue = getValue(translationData[sourceLang], key);
      const targetValue = getValue(translationData[targetLang], key);
      if (sourceValue && targetValue && targetValue !== sourceValue) {
        translated++;
      } else if (!sourceValue) {
        translated++;
      }
    });
    
    return (translated / keys.length) * 100;
  }, [translationData, sourceLang, targetLang, category, subsection]);
  
  const completion = calculateCompletion();
  const keyCount = getSubsectionKeys(category, subsection, translationData[sourceLang] || {}).length;
  
  return (
    <button
      onClick={() => onSelect && onSelect(category, subsection)}
      className={`w-full flex items-center gap-3 p-2 px-4 hover:bg-white/5 transition-colors ${
        isSelected ? 'bg-amber-500/10' : ''
      }`}
    >
      <span className="flex-1 text-left text-sm text-slate-300">{label}</span>
      <span className="text-xs text-slate-500">{keyCount} keys</span>
      <CompletionIndicator percent={completion} size="sm" />
    </button>
  );
}

// Helper functions
function getCategoryKeys(category, translations) {
  if (!translations) return [];
  
  const prefix = `${category}.`;
  const keys = [];
  
  const collectKeys = (obj, prefix = '') => {
    for (const key in obj) {
      const fullKey = prefix ? `${prefix}.${key}` : key;
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        collectKeys(obj[key], fullKey);
      } else {
        if (fullKey.startsWith(prefix.replace(/\.$/, ''))) {
          keys.push(fullKey);
        }
      }
    }
  };
  
  collectKeys(translations);
  return keys;
}

function getSubsectionKeys(category, subsection, translations) {
  if (!translations) return [];
  
  const prefix = `${category}.${subsection}.`;
  const keys = [];
  
  const collectKeys = (obj, prefix = '') => {
    for (const key in obj) {
      const fullKey = prefix ? `${prefix}.${key}` : key;
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        collectKeys(obj[key], fullKey);
      } else {
        keys.push(fullKey);
      }
    }
  };
  
  const sectionData = translations[category];
  if (sectionData && typeof sectionData === 'object') {
    const subsectionData = sectionData[subsection];
    if (subsectionData && typeof subsectionData === 'object') {
      collectKeys(subsectionData, `${category}.${subsection}`);
    }
  }
  
  return keys;
}

// Main translation editor component
export function PageOrganizedTranslationEditor({ isOpen, onClose }) {
  const { t } = useTranslation();
  const [languages, setLanguages] = useState([]);
  const [selectedLang, setSelectedLang] = useState('en');
  const [sourceLang, setSourceLang] = useState('en');
  const [translations, setTranslations] = useState({});
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedCategories, setExpandedCategories] = useState({});
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [selectedSubsection, setSelectedSubsection] = useState(null);
  const [editingKey, setEditingKey] = useState(null);
  const [editValue, setEditValue] = useState('');
  const [hasChanges, setHasChanges] = useState(false);
  const [showMissingOnly, setShowMissingOnly] = useState(false);
  const [viewMode, setViewMode] = useState('split'); // 'split' or 'grid'
  const [compareLanguages, setCompareLanguages] = useState([]);
  const [selectedKeys, setSelectedKeys] = useState(new Set());
  
  // Fetch languages and translations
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
  
  // Load translations for source and target languages
  useEffect(() => {
    if (selectedLang && sourceLang) {
      loadTranslations();
    }
  }, [selectedLang, sourceLang]);
  
  const loadTranslations = async () => {
    setLoading(true);
    try {
      const [sourceResponse, targetResponse] = await Promise.all([
        api.get(`/admin/languages/${sourceLang}`),
        selectedLang !== sourceLang ? api.get(`/admin/languages/${selectedLang}`) : Promise.resolve({ data: { content: {} } })
      ]);
      
      setTranslations({
        [sourceLang]: sourceResponse.data.content,
        [selectedLang]: selectedLang !== sourceLang ? targetResponse.data.content : sourceResponse.data.content
      });
    } catch (error) {
      console.error('Failed to load translations:', error);
      toast.error(t('toast.failed_to_load_translation_data'));
    } finally {
      setLoading(false);
    }
  };
  
  // Get display value for a translation key
  const getValue = useCallback((lang, key) => {
    const translationsLang = translations[lang];
    if (!translationsLang) return '';
    
    const parts = key.split('.');
    let value = translationsLang;
    for (const part of parts) {
      if (value && typeof value === 'object') {
        value = value[part];
      } else {
        return '';
      }
    }
    return value || '';
  }, [translations]);
  
  // Get all keys for selected section
  const getSelectedKeys = useCallback(() => {
    if (!selectedCategory) return [];
    
    const allKeys = getCategoryKeys(selectedCategory, translations[sourceLang]);
    
    if (selectedSubsection) {
      return allKeys.filter(key => 
        key.startsWith(`${selectedCategory}.${selectedSubsection}.`)
      );
    }
    
    return allKeys;
  }, [selectedCategory, selectedSubsection, translations, sourceLang]);
  
  // Filter keys by search query and missing only
  const filteredKeys = useMemo(() => {
    const keys = getSelectedKeys();
    if (!searchQuery && !showMissingOnly) return keys;
    
    const query = searchQuery.toLowerCase();
    return keys.filter(key => {
      const sourceValue = getValue(sourceLang, key).toLowerCase();
      const targetValue = getValue(selectedLang, key).toLowerCase();
      const matchesSearch = !searchQuery || 
        key.toLowerCase().includes(query) || 
        sourceValue.includes(query) || 
        targetValue.includes(query);
      const isMissing = !targetValue || targetValue === getValue(sourceLang, key).toLowerCase();
      return matchesSearch && (!showMissingOnly || isMissing);
    });
  }, [getSelectedKeys, searchQuery, showMissingOnly, getValue, sourceLang, selectedLang]);
  
  // Get category/section order
  const categoryOrder = Object.keys(PAGE_STRUCTURE);
  
  // Handle category expand/collapse
  const toggleCategory = (category) => {
    setExpandedCategories(prev => ({
      ...prev,
      [category]: !prev[category]
    }));
  };
  
  // Handle subsection selection
  const handleSubsectionSelect = (category, subsection) => {
    setSelectedCategory(category);
    setSelectedSubsection(subsection);
  };
  
  // Handle key edit
  const handleEditKey = (key) => {
    setEditingKey(key);
    setEditValue(getValue(selectedLang, key));
  };

  // Copy value to clipboard
  const copyToClipboard = async (text) => {
    try {
      await navigator.clipboard.writeText(text);
      toast.success(t('toast.copied_to_clipboard'));
    } catch (err) {
      toast.error(t('toast.failed_to_copy'));
    }
  };

  // Handle keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        if (editingKey) {
          setEditingKey(null);
        } else if (onClose) {
          onClose(false);
        }
      }
      if (e.ctrlKey || e.metaKey) {
        if (e.key === 's') {
          e.preventDefault();
          if (hasChanges) handleSaveAll();
        }
        if (e.key === 'f') {
          e.preventDefault();
          document.querySelector('[placeholder="Search translations..."]')?.focus();
        }
      }
    };
    
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [editingKey, hasChanges, onClose]);

  // Expand all categories
  const expandAllCategories = () => {
    const expanded = {};
    categoryOrder.forEach(cat => {
      expanded[cat] = true;
    });
    setExpandedCategories(expanded);
  };

  // Collapse all categories
  const collapseAllCategories = () => {
    setExpandedCategories({});
  };
  
  // Save edited value
  const handleSaveEdit = () => {
    if (!editingKey) return;
    
    const parts = editingKey.split('.');
    const newTranslations = { ...translations };
    
    // Deep clone and update
    let current = newTranslations[selectedLang];
    for (let i = 0; i < parts.length - 1; i++) {
      current[parts[i]] = current[parts[i]] ? { ...current[parts[i]] } : {};
      current = current[parts[i]];
    }
    current[parts[parts.length - 1]] = editValue;
    
    setTranslations(newTranslations);
    setHasChanges(true);
    setEditingKey(null);
    toast.success(t('toast.translation_updated'));
  };
  
  // Save all changes
  const handleSaveAll = async () => {
    setSaving(true);
    try {
      await api.put(`/admin/languages/${selectedLang}`, {
        content: translations[selectedLang]
      });
      setHasChanges(false);
      toast.success(`Language file t('toast.language_map_selectedlang_selectedlang') saved successfully`);
    } catch (error) {
      console.error('Failed to save language file:', error);
      toast.error(error.response?.data?.detail || t('toast.failed_to_save_language_file'));
    } finally {
      setSaving(false);
    }
  };
  
  // Check for incomplete translations
  const checkCompleteness = (key) => {
    const source = getValue(sourceLang, key);
    const target = getValue(selectedLang, key);
    return !target || target === source || target.trim() === '';
  };
  
  // Render
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="bg-slate-900 border-white/10 text-white max-w-7xl max-h-[95vh] overflow-hidden">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Globe className="text-amber-400" size={24} />
            Page-Organized Translation Editor
          </DialogTitle>
          <DialogDescription className="text-slate-400">
            Edit translations organized by website pages and sections
          </DialogDescription>
        </DialogHeader>
        
        {/* Language Selection Row */}
        <div className="flex gap-3 items-center p-4 bg-slate-800/50 rounded-lg">
          <div className="flex items-center gap-2">
            <span className="text-sm text-slate-400">Source:</span>
            <Select value={sourceLang} onValueChange={setSourceLang}>
              <SelectTrigger className="w-40 bg-slate-700 border-white/10">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-slate-800 border-white/10">
                {languages.map((lang) => (
                  <SelectItem key={lang.code} value={lang.code} className="text-white">
                    {LANGUAGE_MAP[lang.code] || lang.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          
          <ArrowsDownUp size={16} className="text-slate-500" />
          
          <div className="flex items-center gap-2">
            <span className="text-sm text-slate-400">Translate to:</span>
            <Select value={selectedLang} onValueChange={setSelectedLang}>
              <SelectTrigger className="w-40 bg-slate-700 border-white/10">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-slate-800 border-white/10">
                {languages.map((lang) => (
                  <SelectItem key={lang.code} value={lang.code} className="text-white">
                    {LANGUAGE_MAP[lang.code] || lang.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="flex items-center gap-2 ml-4">
            <button
              onClick={() => setShowMissingOnly(!showMissingOnly)}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm transition-colors ${
                showMissingOnly 
                  ? 'bg-red-500/20 text-red-400 border border-red-500/30' 
                  : 'bg-slate-700/50 text-slate-400 hover:text-white'
              }`}
            >
              <Warning size={16} />
              Missing Only
            </button>
            
            <button
              onClick={() => setViewMode(viewMode === 'split' ? 'grid' : 'split')}
              className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm bg-slate-700/50 text-slate-400 hover:text-white transition-colors"
              title={viewMode === 'split' ? 'Grid View' : 'Split View'}
            >
              {viewMode === 'split' ? <SquaresFour size={16} /> : <ArrowsOut size={16} />}
            </button>
          </div>
          
          <div className="flex-1" />
          
          {hasChanges && (
            <Button 
              onClick={handleSaveAll}
              disabled={saving}
              className="bg-emerald-600 hover:bg-emerald-700"
            >
              <FloppyDisk size={16} className="mr-2" />
              {saving ? 'Saving...' : 'Save Changes'}
            </Button>
          )}
        </div>
        
        {/* Main Content Area */}
        <div className="flex flex-1 min-h-0 mt-4">
          {/* Left Sidebar - Category Navigation */}
          <div className="w-72 flex-shrink-0 border-r border-white/10 overflow-y-auto">
            <div className="p-2 flex items-center justify-between border-b border-white/10">
              <span className="text-xs font-medium text-slate-400 uppercase">Categories</span>
              <div className="flex items-center gap-1">
                <button
                  onClick={expandAllCategories}
                  className="p-1 hover:bg-white/10 rounded text-slate-400 hover:text-white"
                  title="Expand All"
                >
                  <CaretDown size={14} />
                </button>
                <button
                  onClick={collapseAllCategories}
                  className="p-1 hover:bg-white/10 rounded text-slate-400 hover:text-white"
                  title="Collapse All"
                >
                  <CaretRight size={14} />
                </button>
              </div>
            </div>
            <div className="p-2 space-y-1">
              {categoryOrder.map(category => (
                <CategorySection
                  key={category}
                  category={category}
                  isExpanded={!!expandedCategories[category]}
                  onToggle={() => toggleCategory(category)}
                  translationData={translations}
                  targetLang={selectedLang}
                  sourceLang={sourceLang}
                />
              ))}
            </div>
          </div>
          
          {/* Middle - Translation List */}
          <div className="flex-1 flex flex-col min-w-0 border-r border-white/10">
            {/* Search */}
            <div className="p-3 border-b border-white/10">
              <div className="relative">
                <MagnifyingGlass className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
                <Input
                  placeholder="Search translations..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10 bg-slate-800 border-white/10"
                />
              </div>
            </div>
            
            {/* Selected Section Header */}
            {selectedCategory && (
              <div className="p-3 bg-slate-800/30 border-b border-white/10 flex items-center gap-2">
                <FolderOpen size={18} className="text-amber-400" />
                <span className="font-medium text-white">
                  {PAGE_STRUCTURE[selectedCategory]?.label || selectedCategory}
                </span>
                {selectedSubsection && (
                  <>
                    <CaretRight size={14} className="text-slate-500" />
                    <span className="text-slate-300">
                      {PAGE_STRUCTURE[selectedCategory]?.subsections?.[selectedSubsection]?.label || selectedSubsection}
                    </span>
                  </>
                )}
                <span className="ml-auto text-sm text-slate-500">
                  {filteredKeys.length} keys
                </span>
              </div>
            )}
            
            {/* Translation Keys List */}
            <div className="flex-1 overflow-y-auto">
              {loading ? (
                <div className="flex items-center justify-center h-64">
                  <div className="w-8 h-8 border-2 border-amber-400 border-t-transparent rounded-full animate-spin" />
                </div>
              ) : !selectedCategory ? (
                <div className="flex flex-col items-center justify-center h-64 text-slate-400">
                  <Folder size={48} className="mb-4 opacity-50" />
                  <p>Select a category from the left to view translations</p>
                </div>
              ) : filteredKeys.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-64 text-slate-400">
                  <WarningCircle size={48} className="mb-4 opacity-50" />
                  <p>No translations found</p>
                </div>
              ) : (
                <div className="divide-y divide-white/5">
                  {filteredKeys.map((key) => {
                    const isIncomplete = checkCompleteness(key);
                    const sourceValue = getValue(sourceLang, key);
                    const targetValue = getValue(selectedLang, key);
                    
                    return (
                      <div 
                        key={key} 
                        className={`p-3 hover:bg-white/5 ${isIncomplete ? 'bg-red-500/5' : ''}`}
                      >
                        <div className="flex items-start gap-3">
                          {isIncomplete && (
                            <Warning size={16} className="text-red-400 mt-1 flex-shrink-0" />
                          )}
                          <div className="flex-1 min-w-0">
                            <code className="text-amber-400 text-sm font-mono block mb-2">
                              {key}
                            </code>
                            
                            {/* Source value */}
                            <div className="mb-2">
                              <label className="text-xs text-slate-500 uppercase">Source ({LANGUAGE_MAP[sourceLang]})</label>
                              <p className="text-slate-300 text-sm">{sourceValue || '(empty)'}</p>
                            </div>
                            
                            {/* Target value */}
                            <div>
                              <label className="text-xs text-slate-500 uppercase">Translation ({LANGUAGE_MAP[selectedLang]})</label>
                              {editingKey === key ? (
                                <div className="flex gap-2 mt-1">
                                  <Textarea
                                    value={editValue}
                                    onChange={(e) => setEditValue(e.target.value)}
                                    className="flex-1 bg-slate-800 border-white/10 text-white text-sm"
                                    rows={2}
                                    autoFocus
                                  />
                                  <div className="flex flex-col gap-1">
                                    <Button size="sm" onClick={handleSaveEdit} className="bg-emerald-600">
                                      <CheckCircle size={14} />
                                    </Button>
                                    <Button size="sm" variant="outline" onClick={() => setEditingKey(null)}>
                                      <X size={14} />
                                    </Button>
                                  </div>
                                </div>
                              ) : (
                                <div 
                                  onClick={() => handleEditKey(key)}
                                  className={`text-sm p-2 rounded mt-1 cursor-pointer transition-colors ${
                                    isIncomplete 
                                      ? 'bg-red-500/10 border border-red-500/20 text-red-300 hover:bg-red-500/20' 
                                      : 'bg-slate-800/50 text-slate-300 hover:bg-slate-800'
                                  }`}
                                >
                                  {targetValue || (
                                    <span className="text-slate-500 italic">Click to add translation...</span>
                                  )}
                                </div>
                              )}
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
          
          {/* Right - Language Overview */}
          <div className="w-56 flex-shrink-0 bg-slate-800/30 overflow-y-auto">
            <div className="p-3 border-b border-white/10">
              <h3 className="text-sm font-medium text-slate-400 uppercase">Other Languages</h3>
            </div>
            <div className="p-2 space-y-1">
              {languages.filter(l => l.code !== selectedLang).map(lang => {
                const langTranslations = translations[lang.code];
                const totalKeys = sourceLang ? Object.keys(translations[sourceLang] || {}).length : 0;
                const translatedKeys = langTranslations ? Object.keys(langTranslations).length : 0;
                const percent = totalKeys > 0 ? (translatedKeys / totalKeys) * 100 : 0;
                
                return (
                  <button
                    key={lang.code}
                    onClick={() => {
                      // Could implement side-by-side comparison
                    }}
                    className="w-full flex items-center gap-2 p-2 rounded hover:bg-white/5"
                  >
                    <CountryFlag languageCode={lang.code} size="sm" />
                    <span className="flex-1 text-left text-sm text-slate-300">{lang.name}</span>
                    <CompletionIndicator percent={percent} size="sm" />
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}

export default PageOrganizedTranslationEditor;
