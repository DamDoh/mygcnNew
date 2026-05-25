/**
 * GCN Search Results Page
 * Universal search with entity type filtering and results
 */
import React, { useState, useEffect } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import GlobalSearchBar from '../common/GlobalSearchBar';
import { searchAPI } from '../../lib/api';
import { X, Loader2, SlidersHorizontal } from 'lucide-react';

const ENTITY_TABS = (t) => [
  { id: 'all', label: t('search.filters.all') },
  { id: 'users', label: t('search.filters.people') },
  { id: 'solutions', label: t('search.filters.solutions') },
  { id: 'missions', label: t('search.filters.missions') },
  { id: 'hubs', label: t('search.filters.hubs') },
  { id: 'events', label: t('search.filters.events') },
  { id: 'posts', label: t('search.filters.posts') }
];

const SORT_OPTIONS = (t) => [
  { id: 'relevance', label: t('search.sort.relevance') },
  { id: 'newest', label: t('search.sort.recent') },
  { id: 'most_voted', label: t('search.sort.popular') }
];

// Map backend entity_type to frontend type for icon rendering
const mapEntityType = (result) => {
  // Handle both 'type' and 'entity_type' fields from different API responses
  const type = result.type || result.entity_type || '';
  
  // Normalize type names
  const typeMap = {
    'user': 'user',
    'users': 'user',
    'solution': 'solution',
    'solutions': 'solution',
    'mission': 'mission',
    'missions': 'mission',
    'hub': 'hub',
    'hubs': 'hub',
    'event': 'event',
    'events': 'event',
    'post': 'post',
    'posts': 'post',
    'council_room': 'council_room',
    'council_rooms': 'council_room',
    'group': 'group',
    'groups': 'group',
    'tag': 'tag',
    'tags': 'tag'
  };
  
  return typeMap[type.toLowerCase()] || type.toLowerCase();
};

export default function SearchPage() {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const query = searchParams.get('q') || '';
  const entity = searchParams.get('entity') || 'all';
  const sort = searchParams.get('sort') || 'relevance';
  const page = parseInt(searchParams.get('page') || '1', 10);
  
  const [results, setResults] = useState([]);
  const [totalResults, setTotalResults] = useState(0);
  const [entityCounts, setEntityCounts] = useState({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  
  // Facet state
  const [showFacets, setShowFacets] = useState(true);
  const [availableFacets, setAvailableFacets] = useState({});
  const [selectedFacets, setSelectedFacets] = useState({});
  const [facetLoading, setFacetLoading] = useState(false);
  
  // Facet configuration with i18n support
  const facetConfig = {
    sector: { label: t('search.facets.sector'), field: 'sector' },
    country: { label: t('search.facets.country'), field: 'country' },
    status: { label: t('search.facets.status'), field: 'status' },
    tags: { label: t('search.facets.tags'), field: 'tags' },
    hub: { label: t('search.facets.hub'), field: 'hub_id' },
    event_type: { label: t('search.facets.eventType'), field: 'event_type' },
    skill: { label: t('search.facets.skills'), field: 'skills' },
    language: { label: t('search.facets.language'), field: 'language' },
    date: { label: t('search.facets.date'), field: 'created_at' }
  };
  
  // Search effect
  useEffect(() => {
    if (!query) {
      setResults([]);
      return;
    }
    
    const fetchResults = async () => {
      setLoading(true);
      setError(null);
      
        try {
          const result = await searchAPI.search(query, {
            entity: entity !== 'all' ? entity : undefined,
            sort,
            page,
            limit: 20,
            // Pass secondary filters to API
            date: searchParams.get('date') || undefined,
            country: searchParams.get('country') || undefined,
            status: searchParams.get('status') || undefined,
            sector: searchParams.get('sector') || undefined
          });
          
          const data = result.data || {};
          
          setResults(data.results || []);
          setTotalResults(data.total || data.total_results || 0);
          
          // Extract entity counts - check both possible locations
          if (data.entity_counts) {
            setEntityCounts(data.entity_counts);
          } else if (data.filters?.entity_counts) {
            setEntityCounts(data.filters.entity_counts);
          }
          
          // Fetch facets for this search
          const filterParams = {};
          if (selectedFacets.sector?.[0]) filterParams.sector = selectedFacets.sector[0];
          if (selectedFacets.country?.[0]) filterParams.country = selectedFacets.country[0];
          if (selectedFacets.status?.[0]) filterParams.status = selectedFacets.status[0];
          if (selectedFacets.tags?.[0]) filterParams.tags = selectedFacets.tags[0];
          await fetchFacets(query, filterParams);
      } catch (err) {
        setError('Search failed. Please try again.');
        console.error('Search error:', err);
      } finally {
        setLoading(false);
      }
    };
    
    fetchResults();
  }, [query, entity, sort, page, searchParams]);
  
  // Fetch available facets for current search
  const fetchFacets = async (searchQuery, filters) => {
    try {
      setFacetLoading(true);
      const response = await searchAPI.getFacets({
        q: searchQuery,
        entity_type: entity !== 'all' ? entity : undefined,
        filters: filters
      });
      setAvailableFacets(response.data.facets || {});
    } catch (err) {
      console.error('Failed to fetch facets:', err);
    } finally {
      setFacetLoading(false);
    }
  };
  
  const handleFacetChange = (facetName, value) => {
    setSelectedFacets(prev => {
      const current = prev[facetName] || [];
      if (current.includes(value)) {
        // Remove
        const updated = current.filter(v => v !== value);
        return updated.length ? { ...prev, [facetName]: updated } : { ...prev, [facetName]: undefined };
      } else {
        // Add (single select for now)
        return { ...prev, [facetName]: [value] };
      }
    });
    // Reset to page 1 when facets change
    updateParams({ page: null });
  };
  
  const clearFacet = (facetName) => {
    setSelectedFacets(prev => {
      const updated = { ...prev };
      delete updated[facetName];
      return updated;
    });
    updateParams({ page: null });
  };
  
  const clearAllFacets = () => {
    setSelectedFacets({});
    updateParams({ page: null });
  };
  
  const updateParams = (updates) => {
    const newParams = new URLSearchParams(searchParams);
    Object.entries(updates).forEach(([key, value]) => {
      if (value === null || value === undefined || value === '') {
        newParams.delete(key);
      } else {
        newParams.set(key, value);
      }
    });
    setSearchParams(newParams);
  };
  
  const handleTabChange = (newEntity) => {
    updateParams({ entity: newEntity, page: null });
  };
  
  const handleSortChange = (newSort) => {
    updateParams({ sort: newSort, page: null });
  };
  
  // Render entity icon - handles both 'type' and 'entity_type' fields
  const renderEntityIcon = (result) => {
    const type = mapEntityType(result);
    const icons = {
      user: '👤',
      solution: '💡',
      mission: '🎯',
      hub: '🏛',
      event: '📅',
      post: '📝',
      council_room: '🏛',
      group: '👥',
      tag: '#️⃣'
    };
    return icons[type] || '📄';
  };
  
  // Highlight search terms in text
  const highlightText = (text, searchQuery) => {
    if (!searchQuery || !text) return text;
    try {
      const escapedQuery = searchQuery.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const regex = new RegExp(`(${escapedQuery})`, 'gi');
      const parts = text.split(regex);
      return parts.map((part, i) => 
        i % 2 === 1 ? <mark key={i} className="search-highlight">{part}</mark> : part
      );
    } catch (e) {
      return text;
    }
  };
  
  return (
    <div className="search-page">
      <div className="search-header">
        <div className="search-bar-large">
          <GlobalSearchBar placeholder={t('search.placeholder')} />
        </div>
      </div>
      
      <div className="search-tabs">
        {ENTITY_TABS(t).map(tab => (
          <button
            key={tab.id}
            className={`search-tab ${entity === tab.id ? 'active' : ''}`}
            onClick={() => handleTabChange(tab.id)}
          >
            {tab.label}
            {entityCounts[tab.id] !== undefined && (
              <span className="tab-count">({entityCounts[tab.id]})</span>
            )}
          </button>
        ))}
      </div>
      
      {/* Facet toggle button */}
      {query && (
        <div className="mb-4 flex items-center gap-2">
          <button
            onClick={() => setShowFacets(!showFacets)}
            className="flex items-center gap-2 px-3 py-1.5 text-sm bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 rounded-lg transition-colors"
          >
            <SlidersHorizontal size={16} />
            {t('search.filters.title')}
            {Object.keys(selectedFacets).length > 0 && (
              <span className="bg-[var(--gcn-brand-primary)] text-white text-xs px-1.5 py-0.5 rounded-full">
                {Object.keys(selectedFacets).length}
              </span>
            )}
          </button>
          {Object.keys(selectedFacets).length > 0 && (
            <button
              onClick={clearAllFacets}
              className="text-sm text-red-500 hover:text-red-700"
            >
              {t('search.clearAllFilters')}
            </button>
          )}
        </div>
      )}
      
      {/* Facet sidebar */}
      {showFacets && query && (
        <div className="mb-6 bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-medium text-slate-900 dark:text-white">{t('search.facets.title')}</h3>
            <button
              onClick={() => setShowFacets(false)}
              className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
            >
              <X size={18} />
            </button>
          </div>
          {facetLoading ? (
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <Loader2 size={16} className="animate-spin" />
              {t('search.loadingFacets')}
            </div>
          ) : (
            <div className="space-y-4">
              {Object.entries(availableFacets).map(([facetName, facetData]) => {
                if (!facetData || !facetData.values || facetData.values.length === 0) return null;
                const config = facetConfig[facetName];
                if (!config) return null;
                const selected = selectedFacets[facetName] || [];
                
                return (
                  <div key={facetName}>
                    <label className="text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase tracking-wide mb-1.5 block">
                      {config.label}
                    </label>
                    <div className="max-h-40 overflow-y-auto space-y-1">
                      {facetData.values.map(val => {
                        const isSelected = selected.includes(val.value);
                        return (
                          <label
                            key={val.value}
                            className={`flex items-center justify-between text-sm cursor-pointer px-2 py-1 rounded hover:bg-slate-50 dark:hover:bg-slate-700 ${
                              isSelected ? 'bg-[var(--gcn-brand-primary)]/10 text-[var(--gcn-brand-primary)]' : 'text-slate-600 dark:text-slate-300'
                            }`}
                          >
                            <div className="flex items-center gap-2">
                              <input
                                type="checkbox"
                                checked={isSelected}
                                onChange={() => handleFacetChange(facetName, val.value)}
                                className="rounded border-slate-300"
                              />
                              <span className="truncate">{val.label || val.value}</span>
                            </div>
                            <span className="text-xs text-slate-400">({val.count || 0})</span>
                          </label>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
          {Object.keys(selectedFacets).length > 0 && (
            <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-700">
              <button
                onClick={clearAllFacets}
                className="text-sm text-red-500 hover:text-red-700"
              >
                {t('search.clearAllFilters')}
              </button>
            </div>
          )}
        </div>
      )}
      
      {/* Main content */}
      <div className="flex-1">
        {/* Secondary Filters Panel */}
        {query && (
        <div className="search-filters">
          <select 
            className="search-filter-select"
            value={searchParams.get('date') || ''}
            onChange={(e) => updateParams({ date: e.target.value || null })}
          >
            <option value="">{t('search.filters.anyTime')}</option>
            <option value="24h">{t('search.filters.past24h')}</option>
            <option value="week">{t('search.filters.pastWeek')}</option>
            <option value="month">{t('search.filters.pastMonth')}</option>
            <option value="year">{t('search.filters.pastYear')}</option>
          </select>
          
          <select 
            className="search-filter-select"
            value={searchParams.get('country') || ''}
            onChange={(e) => updateParams({ country: e.target.value || null })}
          >
            <option value="">{t('search.filters.anyCountry')}</option>
            <option value="Cambodia">{t('countries.cambodia')}</option>
            <option value="Thailand">{t('countries.thailand')}</option>
            <option value="Vietnam">{t('countries.vietnam')}</option>
            <option value="Indonesia">{t('countries.indonesia')}</option>
            <option value="Malaysia">{t('countries.malaysia')}</option>
            <option value="Philippines">{t('countries.philippines')}</option>
            <option value="Singapore">{t('countries.singapore')}</option>
            <option value="Myanmar">{t('countries.myanmar')}</option>
            <option value="Laos">{t('countries.laos')}</option>
          </select>
          
          {entity === 'solutions' && (
            <select 
              className="search-filter-select"
              value={searchParams.get('status') || ''}
              onChange={(e) => updateParams({ status: e.target.value || null })}
            >
              <option value="">{t('search.filters.anyStatus')}</option>
              <option value="published">{t('solutions.status.published')}</option>
              <option value="implemented">{t('solutions.status.implemented')}</option>
              <option value="archived">{t('solutions.status.archived')}</option>
            </select>
          )}
          
          {(entity === 'all' || entity === 'users' || entity === 'missions') && (
            <select 
              className="search-filter-select"
              value={searchParams.get('sector') || ''}
              onChange={(e) => updateParams({ sector: e.target.value || null })}
            >
              <option value="">{t('search.filters.anySector')}</option>
              <option value="A">{t('sectors.A')}</option>
              <option value="B">{t('sectors.B')}</option>
              <option value="C">{t('sectors.C')}</option>
              <option value="D">{t('sectors.D')}</option>
              <option value="E">{t('sectors.E')}</option>
              <option value="F">{t('sectors.F')}</option>
            </select>
          )}
        </div>
      )}
      
      <div className="search-info">
        <span className="result-count">
          {t('search.resultsCount', { count: totalResults, query })}
        </span>
        
        <select 
          value={sort}
          onChange={(e) => handleSortChange(e.target.value)}
          className="sort-select"
        >
          {SORT_OPTIONS(t).map(opt => (
            <option key={opt.id} value={opt.id}>{opt.label}</option>
          ))}
        </select>
      </div>
      
      {loading && (
        <div className="search-loading">
          {[1,2,3,4,5].map(i => (
            <div key={i} className="skeleton-result" />
          ))}
        </div>
      )}
      
      {error && (
        <div className="search-error">
          <span>⚠️ {error}</span>
          <button onClick={() => window.location.reload()}>{t('common.retry')}</button>
        </div>
      )}
      
      {!loading && !error && results.length === 0 && query && (
        <div className="search-empty">
          <span className="empty-icon">🔍</span>
          <h3>{t('search.noResults', { query })}</h3>
          <p>{t('search.tryDifferent')}</p>
        </div>
      )}
      
      {!loading && !error && results.length > 0 && (
        <div className="search-results">
          {results.map((result, idx) => (
            <div key={result.id || idx} className="result-card">
              <div className="result-icon">
                {renderEntityIcon(result)}
              </div>
              
              <div className="result-content">
                <Link to={result.url || '#'} className="result-title">
                  {highlightText(result.title, query)}
                </Link>
                <div className="result-excerpt">
                  {highlightText(result.excerpt, query)}
                </div>
                <div className="result-meta">
                  {result.metadata?.vote_count !== undefined && (
                    <span>👍 {result.metadata.vote_count}</span>
                  )}
                  {result.metadata?.connections_count !== undefined && (
                    <span>👥 {result.metadata.connections_count}</span>
                  )}
                  {result.metadata?.author_name && (
                    <span>By {result.metadata.author_name}</span>
                  )}
                </div>
              </div>
              
              <div className="result-actions">
                <button className="btn-action">{t('common.view')}</button>
              </div>
            </div>
          ))}
        </div>
      )}
      
      {/* Pagination */}
      {!loading && !error && totalResults > 20 && (
        <div className="search-pagination">
          {page > 1 && (
            <button 
              className="page-btn"
              onClick={() => updateParams({ page: page - 1 })}
            >
              ← {t('common.previous')}
            </button>
          )}
          <span className="page-info">{t('common.page')} {page}</span>
          {results.length === 20 && (
            <button 
              className="page-btn"
              onClick={() => updateParams({ page: page + 1 })}
            >
              {t('common.next')} →
            </button>
          )}
        </div>
      )}
      
      <style>{`
        .search-page {
          max-width: 900px;
          margin: 0 auto;
          padding: 24px;
        }
        
        .search-header {
          margin-bottom: 24px;
        }
        
        .search-bar-large :global(.global-search-bar) {
          max-width: 100%;
        }
        
        .search-bar-large :global(.search-input) {
          font-size: 18px;
          padding: 14px;
        }
        
.search-tabs {
  display: flex;
  gap: 8px;
  border-bottom: 1px solid #e5e7eb;
  margin-bottom: 16px;
  flex-wrap: wrap;
}
        
        .search-tab {
          padding: 8px 16px;
          border: none;
          background: none;
          font-size: 14px;
          font-weight: 500;
          color: #6b7280;
          cursor: pointer;
          border-bottom: 2px solid transparent;
          transition: all 0.2s;
        }
        
        .search-tab:hover {
          color: #374151;
        }
        
        .search-tab.active {
          color: #3b82f6;
          border-bottom-color: #3b82f6;
        }
        
        .tab-count {
          margin-left: 4px;
          font-size: 12px;
          color: #9ca3af;
        }
        
        .search-info {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 16px;
        }
        
        .result-count {
          font-size: 14px;
          color: #6b7280;
        }
        
        .sort-select {
          padding: 6px 12px;
          border: 1px solid #e5e7eb;
          border-radius: 6px;
          font-size: 14px;
          background: white;
        }
        
        .search-loading {
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        
        .skeleton-result {
          height: 80px;
          background: #f3f4f6;
          border-radius: 8px;
          animation: pulse 1.5s ease-in-out infinite;
        }
        
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }
        
        .search-highlight {
          background-color: #fef08a;
          padding: 0 2px;
          border-radius: 2px;
        }
        
        .result-title .search-highlight {
          background-color: #fef08a;
        }
        
        .result-excerpt .search-highlight {
          background-color: #fef9c3;
        }
        
        .search-filters {
          display: flex;
          gap: 12px;
          margin-bottom: 16px;
          flex-wrap: wrap;
        }
        
        .search-filter-select {
          padding: 6px 12px;
          border: 1px solid #e5e7eb;
          border-radius: 6px;
          font-size: 13px;
          background: white;
          color: #374151;
        }
        
        .search-filter-select:focus {
          outline: none;
          border-color: #3b82f6;
          box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.1);
        }
        
        .active-filters {
          display: flex;
          gap: 8px;
          flex-wrap: wrap;
          margin-bottom: 16px;
        }
        
        .filter-chip {
          display: inline-flex;
          align-items: center;
          gap: 4px;
          padding: 4px 10px;
          background: #eff6ff;
          border: 1px solid #bfdbfe;
          border-radius: 16px;
          font-size: 12px;
          color: #1e40af;
        }
        
        .filter-chip button {
          background: none;
          border: none;
          padding: 0;
          cursor: pointer;
          color: #1e40af;
          display: flex;
          align-items: center;
        }
        
        .filter-chip button:hover {
          color: #1a3a7a;
        }
        
        .search-error {
          padding: 40px;
          text-align: center;
          color: #ef4444;
        }
        
        .search-error button {
          margin-left: 12px;
          padding: 6px 12px;
          background: #ef4444;
          color: white;
          border: none;
          border-radius: 4px;
          cursor: pointer;
        }
        
        .search-empty {
          padding: 40px;
          text-align: center;
        }
        
        .empty-icon {
          font-size: 48px;
          display: block;
          margin-bottom: 16px;
        }
        
        .search-empty h3 {
          color: #374151;
          margin-bottom: 8px;
        }
        
        .search-empty p {
          color: #6b7280;
        }
        
        .search-results {
          display: flex;
          flex-direction: column;
          gap: 16px;
        }
        
        .result-card {
          display: flex;
          gap: 16px;
          padding: 16px;
          background: white;
          border: 1px solid #e5e7eb;
          border-radius: 8px;
          transition: box-shadow 0.2s;
        }
        
        .result-card:hover {
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
        }
        
        .result-icon {
          font-size: 24px;
          flex-shrink: 0;
        }
        
        .result-content {
          flex: 1;
          min-width: 0;
        }
        
        .result-title {
          font-size: 16px;
          font-weight: 600;
          color: #1f2937;
          text-decoration: none;
          display: block;
          margin-bottom: 4px;
        }
        
        .result-title:hover {
          color: #3b82f6;
        }
        
        .result-excerpt {
          font-size: 14px;
          color: #6b7280;
          margin-bottom: 8px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        
        .result-meta {
          font-size: 12px;
          color: #9ca3af;
          display: flex;
          gap: 12px;
        }
        
        .result-actions {
          display: flex;
          align-items: center;
        }
        
        .btn-action {
          padding: 6px 12px;
          background: #f3f4f6;
          border: 1px solid #e5e7eb;
          border-radius: 4px;
          font-size: 13px;
          color: #374151;
          cursor: pointer;
          transition: all 0.2s;
        }
        
        .btn-action:hover {
          background: #e5e7eb;
        }
        
        .search-pagination {
          display: flex;
          justify-content: center;
          align-items: center;
          gap: 16px;
          margin-top: 24px;
          padding-top: 24px;
          border-top: 1px solid #e5e7eb;
        }
        
        .page-btn {
          padding: 8px 16px;
          background: white;
          border: 1px solid #e5e7eb;
          border-radius: 4px;
          cursor: pointer;
          transition: all 0.2s;
        }
        
        .page-btn:hover {
          background: #f3f4f6;
        }
        
        .page-info {
          font-size: 14px;
          color: #6b7280;
        }
      `}</style>
    </div>
  </div>
  );
}