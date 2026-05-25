import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { searchAPI } from '../../lib/api';
import { UserAvatar } from './UserAvatar';
import { 
  MagnifyingGlass, 
  X, 
  Clock, 
  TrendUp, 
  Calendar, 
  Article, 
  Users, 
  ArrowRight, 
  Funnel, 
  Spinner, 
  Fire, 
  Star, 
  MapPin, 
  Sliders, 
  SortDescending,
  Tag,
  Building,
  Globe,
  CheckCircle,
  XCircle
} from '@phosphor-icons/react';

export const SearchModal = ({ isOpen, onClose }) => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  
  // Type labels for display
  const TYPE_LABELS = {
    user: t('search.filters.people'),
    post: t('search.filters.posts'),
    event: t('search.filters.events'),
    solution: t('search.filters.solutions'),
    council_room: t('search.filters.councilRooms'),
    group: t('search.filters.groups'),
    hashtag: t('search.filters.hashtags'),
    recent: t('search.recentSearches'),
    trending: t('search.trending')
  };
  
  // State
  const [query, setQuery] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [recentSearches, setRecentSearches] = useState([]);
  const [trendingSearches, setTrendingSearches] = useState([]);
  const [searchResults, setSearchResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searching, setSearching] = useState(false);
  const [activeFilter, setActiveFilter] = useState('all');
  const [sortBy, setSortBy] = useState('relevance');
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const [error, setError] = useState(null);
  const [showFilters, setShowFilters] = useState(false);
  
  // Facet states
  const [availableFacets, setAvailableFacets] = useState({});
  const [selectedFacets, setSelectedFacets] = useState({});
  const [facetLoading, setFacetLoading] = useState(false);
  
  // Pagination
  const [page, setPage] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  
  // Refs
  const inputRef = useRef(null);
  const resultsRef = useRef(null);
  const debounceRef = useRef(null);
  
  // Focus input when modal opens
  useEffect(() => {
    if (isOpen && inputRef.current) {
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [isOpen]);
  
  // Fetch initial data
  useEffect(() => {
    if (isOpen) {
      fetchRecentSearches();
      fetchTrendingSearches();
    }
  }, [isOpen]);
  
  // Debounced search on query change
  useEffect(() => {
    if (query.trim()) {
      if (debounceRef.current) clearTimeout(debounceRef.current);
      debounceRef.current = setTimeout(() => {
        fetchSuggestions(query);
      }, 300);
    } else {
      setSuggestions([]);
    }
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [query]);
  
  // Fetch facets when search is performed
  const fetchFacets = async (searchQuery, filters) => {
    try {
      setFacetLoading(true);
      const response = await searchAPI.getFacets({
        q: searchQuery,
        entity_type: activeFilter === 'all' ? undefined : activeFilter,
        filters: selectedFacets
      });
      setAvailableFacets(response.data.facets || {});
    } catch (err) {
      console.error('Failed to fetch facets:', err);
    } finally {
      setFacetLoading(false);
    }
  };
  
  const fetchRecentSearches = async () => {
    try {
      const response = await searchAPI.getRecentSearches();
      setRecentSearches(response.data.recent || []);
    } catch (err) {
      console.error('Failed to fetch recent searches:', err);
      setRecentSearches([]);
    }
  };
  
  const fetchTrendingSearches = async () => {
    try {
      const response = await searchAPI.getTrending(10);
      setTrendingSearches(response.data.trending || []);
    } catch (err) {
      console.error('Failed to fetch trending searches:', err);
      setTrendingSearches([]);
    }
  };
  
  const fetchSuggestions = async (searchQuery) => {
    if (!searchQuery.trim()) return;
    
    try {
      setLoading(true);
      const response = await searchAPI.getSuggestions(searchQuery, 8);
      setSuggestions(response.data.suggestions || []);
    } catch (err) {
      console.error('Failed to fetch suggestions:', err);
      setSuggestions([]);
    } finally {
      setLoading(false);
    }
  };
  
  const performSearch = async (searchQuery = query, append = false) => {
    if (!searchQuery.trim() && !append) return;
    
    try {
      if (!append) {
        setSearching(true);
        setPage(0);
        // Clear previous facets
        setAvailableFacets({});
        setSelectedFacets({});
      } else {
        setLoadingMore(true);
      }
      setError(null);
      
      const response = await searchAPI.search({
        q: searchQuery || query,
        search_type: activeFilter,
        sector: selectedFacets.sector || undefined,
        country: selectedFacets.country || undefined,
        status: selectedFacets.status || undefined,
        tags: selectedFacets.tags || undefined,
        sort_by: sortBy,
        skip: append ? (page + 1) * 20 : 0,
        limit: 20
      });
      
      if (append) {
        setSearchResults(prev => [...prev, ...(response.data.results || [])]);
        setPage(prev => prev + 1);
      } else {
        setSearchResults(response.data.results || []);
        setPage(0);
      }
      
      setHasMore(response.data.pagination?.has_more || false);
      
      // Fetch facets for this search
      if (!append && searchQuery.trim()) {
        await fetchFacets(searchQuery, selectedFacets);
      }
      
    } catch (err) {
      console.error('Search failed:', err);
      setError(err.response?.data?.detail || t('search.error'));
    } finally {
      setSearching(false);
      setLoadingMore(false);
    }
  };
  
  const handleSuggestionClick = (suggestion) => {
    setQuery(suggestion.text || suggestion);
    setSuggestions([]);
    performSearch(suggestion.text || suggestion);
  };
  
  const handleResultClick = (result) => {
    // Save to recent searches
    searchAPI.saveRecentSearch({ query: query, result_type: result.type, result_id: result.id });
    
    // Navigate to result
    if (result.url) {
      navigate(result.url);
      onClose();
    }
  };
  
  const handleRecentSearchClick = (recent) => {
    setQuery(recent.query);
    setActiveFilter(recent.result_type || 'all');
    performSearch(recent.query);
  };
  
  const handleTrendingClick = (trending) => {
    setQuery(trending.query);
    performSearch(trending.query);
  };
  
  const handleSearch = (e) => {
    e.preventDefault();
    if (query.trim()) {
      performSearch();
    }
  };
  
  // Facet handling
  const handleFacetChange = (facetName, value) => {
    setSelectedFacets(prev => {
      const current = prev[facetName] || [];
      if (current.includes(value)) {
        // Remove
        const updated = current.filter(v => v !== value);
        return updated.length ? { ...prev, [facetName]: updated } : { ...prev, [facetName]: undefined };
      } else {
        // Add
        return { ...prev, [facetName]: [...current, value] };
      }
    });
    // Trigger new search with updated facets
    if (query.trim()) {
      setTimeout(() => performSearch(query, false), 0);
    }
  };
  
  const clearFacet = (facetName) => {
    setSelectedFacets(prev => {
      const updated = { ...prev };
      delete updated[facetName];
      return updated;
    });
    if (query.trim()) {
      setTimeout(() => performSearch(query, false), 0);
    }
  };
  
  const clearAllFacets = () => {
    setSelectedFacets({});
    if (query.trim()) {
      setTimeout(() => performSearch(query, false), 0);
    }
  };
  
  // Keyboard navigation
  const handleKeyDown = useCallback((e) => {
    const allItems = query.trim() 
      ? (suggestions.length > 0 ? suggestions : searchResults)
      : [...recentSearches, ...trendingSearches];
    
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex(prev => Math.min(prev + 1, allItems.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex(prev => Math.max(prev - 1, -1));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (selectedIndex >= 0 && allItems[selectedIndex]) {
        if (suggestions.length > 0 && query.trim()) {
          handleSuggestionClick(allItems[selectedIndex]);
        } else if (searchResults.length > 0) {
          handleResultClick(allItems[selectedIndex]);
        } else if (recentSearches.length > 0 || trendingSearches.length > 0) {
          const recentItem = recentSearches[selectedIndex];
          if (recentItem) {
            handleRecentSearchClick(recentItem);
          } else {
            const trendingItem = trendingSearches[selectedIndex - recentSearches.length];
            if (trendingItem) handleTrendingClick(trendingItem);
          }
        }
      } else if (query.trim()) {
        performSearch();
      }
    } else if (e.key === 'Escape') {
      onClose();
    }
  }, [selectedIndex, suggestions, searchResults, recentSearches, trendingSearches, query]);
  
  // Filter options
  const filterOptions = [
    { value: 'all', label: t('search.filters.all') },
    { value: 'user', label: t('search.filters.people') },
    { value: 'solution', label: t('search.filters.solutions') },
    { value: 'event', label: t('search.filters.events') },
    { value: 'mission', label: t('search.filters.missions') },
    { value: 'hub', label: t('search.filters.hubs') },
    { value: 'council_room', label: t('search.filters.councilRooms') },
    { value: 'post', label: t('search.filters.posts') },
    { value: 'tag', label: t('search.filters.tags') },
    { value: 'organisation', label: t('search.filters.organizations') }
  ];
  
  const sortOptions = [
    { id: 'relevance', label: t('search.sort.relevance') },
    { id: 'recent', label: t('search.sort.recent') },
    { id: 'popular', label: t('search.sort.popular') }
  ];
  
  const sectors = [
    { value: '', label: t('search.sectors.all') },
    { value: 'A', label: t('search.sectors.A') },
    { value: 'B', label: t('search.sectors.B') },
    { value: 'C', label: t('search.sectors.C') },
    { value: 'D', label: t('search.sectors.D') },
    { value: 'E', label: t('search.sectors.E') },
    { value: 'F', label: t('search.sectors.F') },
    { value: 'G', label: t('search.sectors.G') }
  ];
  
  if (!isOpen) return null;
  
  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* Backdrop */}
      <div 
        className="fixed inset-0 bg-black/50 backdrop-blur-sm transition-opacity"
        onClick={onClose}
      />
      
      {/* Modal */}
      <div className="relative min-h-screen flex items-start justify-center p-4 pt-[10vh]">
        <div className="relative w-full max-w-5xl bg-white dark:bg-slate-900 rounded-xl shadow-2xl border border-slate-200 dark:border-slate-700 overflow-hidden">
          {/* Search Header */}
          <form onSubmit={handleSearch} className="relative border-b border-slate-200 dark:border-slate-700">
            <MagnifyingGlass 
              size={20} 
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              ref={inputRef}
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={t('search.placeholder')}
              className="w-full pl-12 pr-24 py-4 text-lg bg-transparent border-none outline-none placeholder:text-slate-400 dark:placeholder:text-slate-500 dark:text-white"
              autoComplete="off"
            />
            <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-1">
              {/* Close button */}
              <button
                type="button"
                onClick={onClose}
                className="p-1.5 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500"
                aria-label={t('common.close')}
              >
                <X size={18} />
              </button>
              {query.trim() && (
                <button
                  type="button"
                  onClick={() => {
                    setQuery('');
                    setSuggestions([]);
                    setSearchResults([]);
                    setSelectedFacets({});
                  }}
                  className="p-1 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400"
                >
                  <X size={16} />
                </button>
              )}
              <button
                type="button"
                onClick={() => setShowFilters(!showFilters)}
                className={`p-1 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 ${showFilters ? 'text-[var(--gcn-brand-primary)]' : 'text-slate-400'}`}
              >
                <Sliders size={18} />
              </button>
            </div>
          </form>
          
          {/* Advanced Filters Panel with Facets */}
          {showFilters && (
            <div className="p-4 border-b border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50">
              <div className="flex gap-4">
                {/* Left: Basic Filters */}
                <div className="flex flex-wrap gap-3 flex-1">
                  {/* Sort */}
                  <div className="flex items-center gap-2">
                    <SortDescending size={14} className="text-slate-400" />
                    <select
                      value={sortBy}
                      onChange={(e) => {
                        setSortBy(e.target.value);
                        if (query.trim()) performSearch();
                      }}
                      className="text-sm bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 rounded-lg px-2 py-1.5 outline-none"
                    >
                      {sortOptions.map(opt => (
                        <option key={opt.id} value={opt.id}>{opt.label}</option>
                      ))}
                    </select>
                  </div>
                  
                  {/* Sector Filter */}
                  <select
                    value={selectedFacets.sector || ''}
                    onChange={(e) => {
                      const val = e.target.value;
                      setSelectedFacets(prev => val ? { ...prev, sector: [val] } : { ...prev, sector: undefined });
                      if (query.trim()) performSearch();
                    }}
                    className="text-sm bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 rounded-lg px-2 py-1.5 outline-none"
                  >
                    {sectors.map(s => (
                      <option key={s.value} value={s.value}>{s.label}</option>
                    ))}
                  </select>
                  
                  {/* Country/Location Filter */}
                  <div className="flex items-center gap-1">
                    <MapPin size={14} className="text-slate-400" />
                    <input
                      type="text"
                      value={selectedFacets.country?.[0] || ''}
                      onChange={(e) => {
                        const val = e.target.value;
                        setSelectedFacets(prev => val ? { ...prev, country: [val] } : { ...prev, country: undefined });
                        if (query.trim()) performSearch();
                      }}
                      placeholder={t('search.location')}
                      className="text-sm bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 rounded-lg px-2 py-1.5 outline-none w-32"
                    />
                  </div>
                </div>
                
                {/* Clear filters button */}
                {(Object.keys(selectedFacets).length > 0) && (
                  <button
                    type="button"
                    onClick={clearAllFacets}
                    className="text-sm text-red-500 hover:text-red-700 px-2 py-1.5"
                  >
                    {t('search.clearFilters')}
                  </button>
                )}
              </div>
              
              {/* Dynamic Facets from API */}
              {facetLoading ? (
                <div className="mt-3 flex items-center gap-2 text-sm text-slate-500">
                  <Spinner size={16} className="animate-spin" />
                  {t('search.loadingFacets')}
                </div>
              ) : (
                <div className="mt-3 grid grid-cols-2 md:grid-cols-4 gap-4">
                  {/* Render dynamic facets */}
                  {Object.entries(availableFacets).map(([facetName, facetData]) => {
                    if (!facetData || !facetData.values || facetData.values.length === 0) return null;
                    
                    const facetLabel = t(`search.facets.${facetName}`, facetName);
                    const selectedValues = selectedFacets[facetName] || [];
                    
                    return (
                      <div key={facetName} className="space-y-1">
                        <label className="text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase tracking-wide">
                          {facetLabel}
                        </label>
                        <div className="max-h-32 overflow-y-auto space-y-1">
                          {facetData.values.slice(0, 8).map(val => {
                            const isSelected = selectedValues.includes(val.value);
                            const count = val.count || 0;
                            return (
                              <label
                                key={val.value}
                                className={`flex items-center justify-between text-sm cursor-pointer px-2 py-1 rounded hover:bg-slate-100 dark:hover:bg-slate-700 ${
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
                                <span className="text-xs text-slate-400">({count})</span>
                              </label>
                            );
                          })}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
              
              {/* Active facet chips */}
              {Object.keys(selectedFacets).length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {Object.entries(selectedFacets).map(([facetName, values]) => 
                    values?.map(value => (
                      <span
                        key={`${facetName}-${value}`}
                        className="inline-flex items-center gap-1 px-2 py-1 bg-[var(--gcn-brand-primary)]/10 text-[var(--gcn-brand-primary)] text-xs rounded-full"
                      >
                        {t(`search.facets.${facetName}`, facetName)}: {value}
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedFacets(prev => {
                              const updated = { ...prev };
                              updated[facetName] = values.filter(v => v !== value);
                              if (updated[facetName].length === 0) delete updated[facetName];
                              return updated;
                            });
                            if (query.trim()) performSearch();
                          }}
                          className="hover:text-[var(--gcn-brand-primary)]/70"
                        >
                          <X size={12} />
                        </button>
                      </span>
                    ))
                  )}
                </div>
              )}
            </div>
          )}
          
          {/* Type Filter Tabs */}
          <div className="flex items-center gap-1 p-2 border-b border-slate-200 dark:border-slate-700 overflow-x-auto">
            {filterOptions.map(filter => (
              <button
                key={filter.value}
                onClick={() => {
                  setActiveFilter(filter.value);
                  if (query.trim()) performSearch();
                }}
                className={`px-3 py-1.5 text-sm rounded-lg whitespace-nowrap transition-colors ${
                  activeFilter === filter.value
                    ? 'bg-[var(--gcn-brand-primary)] text-white'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                {filter.label}
              </button>
            ))}
          </div>
          
          {/* Content Area */}
          <div ref={resultsRef} className="max-h-[60vh] overflow-y-auto">
            {/* Loading State */}
            {(loading || searching) && (
              <div className="p-4 flex items-center justify-center">
                <Spinner size={24} className="animate-spin text-[var(--gcn-brand-primary)]" />
              </div>
            )}
            
            {/* Error State */}
            {error && !loading && !searching && (
              <div className="p-4 text-center">
                <p className="text-red-500 mb-2">{error}</p>
                <button
                  onClick={() => performSearch()}
                  className="text-sm text-[var(--gcn-brand-primary)] hover:underline"
                >
                  {t('common.retry')}
                </button>
              </div>
            )}
            
            {/* Empty State - No results */}
            {!loading && !searching && !error && query.trim() && searchResults.length === 0 && suggestions.length === 0 && (
              <div className="p-8 text-center">
                <MagnifyingGlass size={48} className="mx-auto text-slate-300 mb-3" />
                <p className="text-slate-500">{t('search.noResults')}</p>
                <p className="text-sm text-slate-400 mt-1">{t('search.noResultsHint')}</p>
              </div>
            )}
            
            {/* Search Results */}
            {!loading && !searching && searchResults.length > 0 && (
              <div className="p-2">
                {searchResults.map((result, index) => {
                  const isSelected = selectedIndex === index;
                  
                  return (
                    <div
                      key={`result-${result.id || index}`}
                      data-index={index}
                      onClick={() => handleResultClick(result)}
                      className={`flex items-center gap-3 p-3 rounded-lg cursor-pointer transition-colors ${
                        isSelected 
                          ? 'bg-[var(--gcn-brand-primary)]/10 dark:bg-[var(--gcn-brand-primary)]/20' 
                          : 'hover:bg-slate-50 dark:hover:bg-slate-800'
                      }`}
                    >
                      {/* Icon/Avatar */}
                      <div className="flex-shrink-0">
                        {result.image_url ? (
                          <img 
                            src={result.image_url} 
                            alt={result.title}
                            className="w-12 h-12 rounded-full object-cover"
                          />
                        ) : result.type === 'user' ? (
                          <UserAvatar user={result} size={48} />
                        ) : (
                          <div className="w-12 h-12 rounded-lg bg-slate-100 dark:bg-slate-700 flex items-center justify-center">
                            {result.type === 'hashtag' ? (
                              <span className="text-[var(--gcn-brand-primary)] font-bold text-lg">#</span>
                            ) : result.type === 'event' ? (
                              <Calendar size={20} className="text-slate-400" />
                            ) : result.type === 'solution' ? (
                              <TrendUp size={20} className="text-slate-400" />
                            ) : (
                              <Article size={20} className="text-slate-400" />
                            )}
                          </div>
                        )}
                      </div>
                      
                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <p className="font-medium text-slate-900 dark:text-slate-100 truncate">
                            {result.title}
                          </p>
                          <span className="text-xs text-slate-400 px-1.5 py-0.5 bg-slate-100 dark:bg-slate-700 rounded">
                            {TYPE_LABELS[result.type] || result.type}
                          </span>
                        </div>
                        {result.subtitle && (
                          <p className="text-sm text-slate-500 dark:text-slate-400 truncate">
                            {result.subtitle}
                          </p>
                        )}
                        {/* Metadata */}
                        {result.metadata && (
                          <div className="flex items-center gap-2 mt-1 text-xs text-slate-400">
                            {result.metadata.connections_count && (
                              <span>{result.metadata.connections_count} connections</span>
                            )}
                            {result.metadata.followers_count && (
                              <span>{result.metadata.followers_count} followers</span>
                            )}
                            {result.metadata.attendees_count && (
                              <span>{result.metadata.attendees_count} attending</span>
                            )}
                          </div>
                        )}
                      </div>
                      
                      {/* Arrow */}
                      <ArrowRight size={16} className="text-slate-400 flex-shrink-0" />
                    </div>
                  );
                })}
              </div>
            )}
            
            {/* Load More */}
            {hasMore && !loadingMore && searchResults.length > 0 && (
              <div className="p-4 border-t border-slate-200 dark:border-slate-700">
                <button
                  onClick={() => performSearch(query, true)}
                  className="w-full py-2 text-sm text-[var(--gcn-brand-primary)] hover:bg-slate-50 dark:hover:bg-slate-800 rounded-lg transition-colors"
                >
                  {t('search.loadMore')}
                </button>
              </div>
            )}
            {loadingMore && (
              <div className="p-4 flex justify-center">
                <Spinner size={20} className="animate-spin text-[var(--gcn-brand-primary)]" />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
