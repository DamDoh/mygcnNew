import React, { useState, useEffect, Suspense } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { toast } from 'sonner';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import { Badge } from '../ui/badge';
import { Input } from '../ui/input';
import {
  Globe,
  CheckCircle,
  XCircle,
  Warning,
  MagnifyingGlass,
  ChartBar,
  List,
  SortAscending,
  SortDescending
} from '@phosphor-icons/react';

// Language name to flag emoji mapping
const LANGUAGE_FLAGS = {
  ar: '🇸🇦',
  bg: '🇧🇬',
  cs: '🇨🇿',
  de: '🇩🇪',
  en: '🇬🇧',
  es: '🇪🇸',
  fil: '🇵🇭',
  fr: '🇫🇷',
  ha: '🇳🇬',
  he: '🇮🇱',
  hi: '🇮🇳',
  hu: '🇭🇺',
  kk: '🇰🇿',
  km: '🇰🇭',
  ko: '🇰🇷',
  ky: '🇰🇬',
  mn: '🇲🇳',
  ms: '🇲🇾',
  ne: '🇳🇵',
  pl: '🇵🇱',
  pt: '🇵🇹',
  ro: '🇷🇴',
  ru: '🇷🇺',
  sw: '🇰🇪',
  tg: '🇹🇯',
  th: '🇹🇭',
  tk: '🇹🇲',
  tr: '🇹🇷',
  uk: '🇺🇦',
  uz: '🇺🇿',
  vi: '🇻🇳',
  yo: '🇳🇬',
  zh: '🇨🇳',
  zu: '🇿🇦'
};

function CompletionBar({ percent, color = 'amber' }) {
  const getColorClass = () => {
    if (percent >= 90) return 'bg-emerald-500';
    if (percent >= 70) return 'bg-amber-500';
    if (percent >= 50) return 'bg-orange-500';
    return 'bg-red-500';
  };

  return (
    <div className="w-full bg-slate-700 rounded-full h-2 overflow-hidden">
      <div
        className={`h-full ${getColorClass()} transition-all duration-500 rounded-full`}
        style={{ width: `${Math.min(percent, 100)}%` }}
      />
    </div>
  );
}

function LanguageCard({ stats, onClick, isSelected }) {
  const { t } = useTranslation();
  
  const getStatusColor = () => {
    if (stats.completion_percent >= 90) return 'text-emerald-400';
    if (stats.completion_percent >= 70) return 'text-amber-400';
    if (stats.completion_percent >= 50) return 'text-orange-400';
    return 'text-red-400';
  };

  const getStatusBadge = () => {
    if (stats.completion_percent >= 90) return { bg: 'bg-emerald-500/20', text: 'bg-emerald-500', label: 'Complete' };
    if (stats.completion_percent >= 70) return { bg: 'bg-amber-500/20', text: 'bg-amber-500', label: 'Good' };
    if (stats.completion_percent >= 50) return { bg: 'bg-orange-500/20', text: 'bg-orange-500', label: 'Partial' };
    return { bg: 'bg-red-500/20', text: 'bg-red-500', label: 'Incomplete' };
  };

  const badge = getStatusBadge();
  const flag = LANGUAGE_FLAGS[stats.code] || '🏳️';

  return (
    <div
      onClick={() => onClick(stats)}
      className={`p-4 rounded-xl border cursor-pointer transition-all duration-200 ${
        isSelected
          ? 'bg-amber-500/10 border-amber-500/50'
          : 'bg-slate-800/50 border-white/10 hover:border-white/30'
      }`}
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="text-2xl">{flag}</span>
          <div>
            <h3 className="text-white font-medium">{stats.name}</h3>
            <p className="text-slate-400 text-xs uppercase">{stats.code}</p>
          </div>
        </div>
        <div className={`px-2 py-1 rounded-full ${badge.bg}`}>
          <Badge className={`${badge.text} text-white text-xs`}>
            {badge.label}
          </Badge>
        </div>
      </div>

      <div className="mb-2">
        <div className="flex justify-between text-sm mb-1">
          <span className="text-slate-400">{t('admin.translation.completion') || 'Completion'}</span>
          <span className={`font-bold ${getStatusColor()}`}>
            {stats.completion_percent.toFixed(1)}%
          </span>
        </div>
        <CompletionBar percent={stats.completion_percent} />
      </div>

      <div className="flex justify-between text-xs text-slate-500">
        <span>
          {stats.translated_keys} / {stats.total_keys} {t('admin.translation.keys') || 'keys'}
        </span>
        <span className="text-red-400">
          {stats.untranslated_keys} {t('admin.translation.missing') || 'missing'}
        </span>
      </div>
    </div>
  );
}

function UntranslatedList({ keys, languageName, onTranslate }) {
  const { t } = useTranslation();
  const [search, setSearch] = useState('');
  const [visibleKeys, setVisibleKeys] = useState(20);

  const filteredKeys = keys?.filter(k => 
    search === '' || k.toLowerCase().includes(search.toLowerCase())
  ) || [];

  const displayedKeys = filteredKeys.slice(0, visibleKeys);

  return (
    <div className="space-y-4">
      <div className="relative">
        <MagnifyingGlass className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
        <Input
          placeholder={t('admin.translation.searchKeys') || 'Search translation keys...'}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="pl-10 bg-slate-800 border-white/10"
        />
      </div>

      <div className="bg-slate-800/50 rounded-xl border border-white/10 overflow-hidden">
        <div className="max-h-96 overflow-y-auto">
          {displayedKeys.length === 0 ? (
            <div className="p-8 text-center text-slate-400">
              <CheckCircle size={48} className="mx-auto mb-4 text-emerald-400" />
              <p>{t('admin.translation.allTranslated') || 'All keys are translated!'}</p>
            </div>
          ) : (
            <div className="divide-y divide-white/5">
              {displayedKeys.map((key, index) => (
                <div
                  key={index}
                  className="p-3 flex items-center justify-between hover:bg-white/5"
                >
                  <div className="flex-1 min-w-0">
                    <code className="text-amber-400 text-sm font-mono break-all">
                      {key}
                    </code>
                  </div>
                  <button
                    onClick={() => onTranslate(key, languageName)}
                    className="ml-4 px-3 py-1 bg-amber-500/20 text-amber-400 rounded-lg text-sm hover:bg-amber-500/30 transition-colors"
                  >
                    {t('admin.translation.translate') || 'Translate'}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {filteredKeys.length > visibleKeys && (
          <div className="p-3 border-t border-white/10 text-center">
            <button
              onClick={() => setVisibleKeys(v => v + 20)}
              className="text-amber-400 text-sm hover:underline"
            >
              {t('admin.translation.showMore') || 'Show more'} ({filteredKeys.length - visibleKeys} remaining)
            </button>
          </div>
        )}
      </div>

      <div className="text-sm text-slate-500">
        {t('admin.translation.showing') || 'Showing'} {displayedKeys.length} {t('admin.translation.of') || 'of'} {filteredKeys.length} {t('admin.translation.untranslatedKeys') || 'untranslated keys'}
      </div>
    </div>
  );
}

export function TranslationCompletenessPanel({ onOpenLanguageEditor, onOpenPageOrganizedEditor }) {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState(null);
  const [selectedLanguage, setSelectedLanguage] = useState(null);
  const [sortBy, setSortBy] = useState('completion'); // 'completion' or 'name'
  const [tab, setTab] = useState('overview');

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      setLoading(true);
      const response = await api.get('/admin/translations/stats');
      setStats(response.data);
      
      // Auto-select the least complete language if none selected
      if (!selectedLanguage && response.data.languages?.length > 0) {
        const sorted = [...response.data.languages].sort(
          (a, b) => a.completion_percent - b.completion_percent
        );
        setSelectedLanguage(sorted[0]);
      }
    } catch (error) {
      console.error('Failed to fetch translation stats:', error);
      toast.error(t('admin.translation.fetchError') || 'Failed to load translation statistics');
    } finally {
      setLoading(false);
    }
  };

  const handleSortChange = (newSort) => {
    setSortBy(newSort);
  };

  const getSortedLanguages = () => {
    if (!stats?.languages) return [];
    
    const languages = [...stats.languages];
    
    if (sortBy === 'completion') {
      return languages.sort((a, b) => b.completion_percent - a.completion_percent);
    } else {
      return languages.sort((a, b) => a.name.localeCompare(b.name));
    }
  };

  const handleTranslate = (key, languageName) => {
    // Open the page-organized language editor for the selected language
    if (onOpenPageOrganizedEditor) {
      onOpenPageOrganizedEditor(selectedLanguage?.code, key);
    } else if (onOpenLanguageEditor) {
      onOpenLanguageEditor(selectedLanguage?.code, key);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-amber-400" />
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="text-center text-slate-400 p-8">
        <Warning size={48} className="mx-auto mb-4" />
        <p>{t('admin.translation.noData') || 'No translation data available'}</p>
      </div>
    );
  }

  const sortedLanguages = getSortedLanguages();

  return (
    <div className="space-y-6">
      {/* Header Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-slate-800/50 rounded-xl border border-white/10 p-4">
          <div className="flex items-center gap-2 mb-2">
            <Globe className="text-amber-400" size={20} />
            <span className="text-slate-400 text-sm">{t('admin.translation.languages') || 'Languages'}</span>
          </div>
          <p className="text-2xl font-bold text-white">{stats.languages_count}</p>
        </div>

        <div className="bg-slate-800/50 rounded-xl border border-white/10 p-4">
          <div className="flex items-center gap-2 mb-2">
            <List className="text-amber-400" size={20} />
            <span className="text-slate-400 text-sm">{t('admin.translation.totalKeys') || 'Total Keys'}</span>
          </div>
          <p className="text-2xl font-bold text-white">{stats.total_keys}</p>
        </div>

        <div className="bg-slate-800/50 rounded-xl border border-white/10 p-4">
          <div className="flex items-center gap-2 mb-2">
            <ChartBar className="text-amber-400" size={20} />
            <span className="text-slate-400 text-sm">{t('admin.translation.avgCompletion') || 'Avg Completion'}</span>
          </div>
          <p className="text-2xl font-bold text-white">{stats.average_completion.toFixed(1)}%</p>
        </div>

        <div className="bg-slate-800/50 rounded-xl border border-white/10 p-4">
          <div className="flex items-center gap-2 mb-2">
            <Globe className="text-amber-400" size={20} />
            <span className="text-slate-400 text-sm">{t('admin.translation.overall') || 'Overall'}</span>
          </div>
          <p className="text-2xl font-bold text-white">{stats.overall_completion.toFixed(1)}%</p>
        </div>
      </div>

      {/* Tabs */}
      <Tabs value={tab} onValueChange={setTab}>
        <TabsList className="bg-slate-800 border border-white/10">
          <TabsTrigger value="overview" className="text-slate-300">
            <ChartBar size={16} className="mr-2" />
            {t('admin.translation.overview') || 'Overview'}
          </TabsTrigger>
          <TabsTrigger value="missing" className="text-slate-300">
            <XCircle size={16} className="mr-2" />
            {t('admin.translation.missingKeys') || 'Missing Keys'}
          </TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          {/* Sort controls */}
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white">
              {t('admin.translation.languageCompletion') || 'Language Completion'}
            </h3>
            <div className="flex items-center gap-2">
              <button
                onClick={() => handleSortChange('completion')}
                className={`flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm transition-colors ${
                  sortBy === 'completion'
                    ? 'bg-amber-500/20 text-amber-400'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <ChartBar size={16} />
                {t('admin.translation.byCompletion') || 'By Completion'}
              </button>
              <button
                onClick={() => handleSortChange('name')}
                className={`flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm transition-colors ${
                  sortBy === 'name'
                    ? 'bg-amber-500/20 text-amber-400'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {sortBy === 'name' ? <SortDescending size={16} /> : <SortAscending size={16} />}
                {t('admin.translation.byName') || 'By Name'}
              </button>
            </div>
          </div>

          {/* Language grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {sortedLanguages.map((langStats) => (
              <LanguageCard
                key={langStats.code}
                stats={langStats}
                onClick={setSelectedLanguage}
                isSelected={selectedLanguage?.code === langStats.code}
              />
            ))}
          </div>
        </TabsContent>

        <TabsContent value="missing" className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white">
              {t('admin.translation.untranslatedKeys') || 'Untranslated Keys'}
              {selectedLanguage && (
                <span className="ml-2 text-amber-400">
                  ({selectedLanguage.name})
                </span>
              )}
            </h3>
            
            {/* Language selector for missing keys */}
            <select
              value={selectedLanguage?.code || ''}
              onChange={(e) => {
                const lang = stats.languages.find(l => l.code === e.target.value);
                setSelectedLanguage(lang);
              }}
              className="bg-slate-800 border border-white/10 rounded-lg px-3 py-2 text-white"
            >
              {sortedLanguages.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {LANGUAGE_FLAGS[lang.code] || '🏳️'} {lang.name} ({lang.completion_percent.toFixed(1)}%)
                </option>
              ))}
            </select>
          </div>

          {selectedLanguage && (
            <UntranslatedList
              keys={selectedLanguage.missing_keys}
              languageName={selectedLanguage.name}
              onTranslate={handleTranslate}
            />
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

export default TranslationCompletenessPanel;
