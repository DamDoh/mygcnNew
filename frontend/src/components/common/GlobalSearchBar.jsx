/**
 * GCN Global Search Bar
 * Universal search input with autocomplete
 * Accessible via keyboard shortcut (Cmd+K or Ctrl+K)
 */
import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { searchAPI } from '../../lib/api';

const DEBOUNCE_MS = 300;
const MIN_CHARS = 2;

export default function GlobalSearchBar({ 
  placeholder = '',
  className = '',
  compact = false
}) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  
  // Get translated placeholder or use default
  const searchPlaceholder = placeholder || t('search.placeholder');
  const inputRef = useRef(null);
  const [query, setQuery] = useState('');
  const [suggestions, setSuggestions] = useState({});
  const [showDropdown, setShowDropdown] = useState(false);
  const [loading, setLoading] = useState(false);
  const [recentSearches, setRecentSearches] = useState([]);
  const [trending, setTrending] = useState([]);
  
  // Debounced search
    useEffect(() => {
      if (query.length < MIN_CHARS) {
        setSuggestions({});
        setShowDropdown(false);
        return;
      }
      
      const timer = setTimeout(async () => {
        setLoading(true);
        try {
          const result = await searchAPI.getSuggestions(query, 10);
          setSuggestions(result.data?.suggestions || {});
          setShowDropdown(true);
        } catch (err) {
          console.error('Search error:', err);
        } finally {
          setLoading(false);
        }
      }, DEBOUNCE_MS);
      
      return () => clearTimeout(timer);
    }, [query]);
  
  // Focus input on keyboard shortcut
  useEffect(() => {
    const handleKeyDown = (e) => {
      // Cmd+K or Ctrl+K - focus search
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        inputRef.current?.focus();
      }
      // Escape - close dropdown
      if (e.key === 'Escape' && showDropdown) {
        setShowDropdown(false);
        inputRef.current?.blur();
      }
      // Forward slash - focus search
      if (e.key === '/' && !e.target.matches('input, textarea')) {
        e.preventDefault();
        inputRef.current?.focus();
      }
    };
    
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [showDropdown]);
  
  // Load recent and trending on focus
  useEffect(() => {
    const loadInitial = async () => {
      try {
        const recent = await searchAPI.getRecentSearches(5);
        setRecentSearches(recent.searches || []);
      } catch (e) {
        // Ignore
      }
      
      try {
        const trendingResult = await searchAPI.getTrending(5);
        setTrending(trendingResult.trending || []);
      } catch (e) {
        // Ignore
      }
    };
    
    loadInitial();
  }, []);
  
  const handleSubmit = (e) => {
    e.preventDefault();
    if (query.trim()) {
      navigate(`/search?q=${encodeURIComponent(query.trim())}`);
      setShowDropdown(false);
      // Save to history
      searchAPI.saveSearch(query.trim(), null, 0).catch(() => {});
    }
  };
  
  const handleSuggestionClick = (text) => {
    setQuery(text);
    navigate(`/search?q=${encodeURIComponent(text)}`);
    setShowDropdown(false);
    searchAPI.saveSearch(text, null, 0).catch(() => {});
  };
  
  const renderSuggestionType = (type, items) => {
    if (!items || items.length === 0) return null;
    
    const labels = {
      users: t('search.filters.people'),
      solutions: t('search.filters.solutions'),
      events: t('search.filters.events'),
      missions: t('search.filters.missions'),
      hubs: t('search.filters.hubs'),
      posts: t('search.filters.posts'),
      recent: t('search.recentSearches'),
      trending: t('search.trending')
    };
    
    return (
      <div className="search-suggestion-group">
        <div className="search-suggestion-label">
          {labels[type] || type}
        </div>
        {items.map((item, idx) => (
          <div 
            key={`${type}-${idx}`}
            className="search-suggestion-item"
            onClick={() => handleSuggestionClick(item.text)}
          >
            {item.image_url && (
              <img 
                src={item.image_url} 
                alt="" 
                className="search-suggestion-icon"
              />
            )}
            <div className="search-suggestion-content">
              <div className="search-suggestion-text">{item.text}</div>
              {item.subtitle && (
                <div className="search-suggestion-subtitle">{item.subtitle}</div>
              )}
            </div>
          </div>
        ))}
      </div>
    );
  };
  
  return (
    <div className={`global-search-bar ${className}`}>
      <form onSubmit={handleSubmit} className="search-form">
        <div className="search-input-wrapper">
          <svg 
            className="search-icon" 
            viewBox="0 0 20 20" 
            fill="currentColor"
          >
            <path fillRule="evenodd" d="M8 4a4 4 0 100 8 4 4 0 000-8zM2 8a6 6 0 1110.89 3.249l5.44 5.44a1 1 0 001.41-1.41l-5.44-5.44A6 6 0 012 8z" clipRule="evenodd" />
          </svg>
          
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => setShowDropdown(true)}
            placeholder={searchPlaceholder}
            className="search-input"
            autoComplete="off"
            aria-label="Search"
            role="searchbox"
          />
          
          {query && (
            <button 
              type="button"
              className="search-clear"
              onClick={() => { setQuery(''); inputRef.current?.focus(); }}
              aria-label="Clear search"
            >
              <svg viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
              </svg>
            </button>
          )}
          
          <span className="search-shortcut">⌘K</span>
        </div>
      </form>
      
      {showDropdown && (
        <div className="search-dropdown" role="listbox">
          {loading && (
            <div className="search-loading">
              <div className="spinner" />
            </div>
          )}
          
          {!loading && query.length >= MIN_CHARS && (
            <>
              {Object.entries(suggestions).map(([type, items]) => 
                renderSuggestionType(type, items)
              )}
              
              <div 
                className="search-view-all"
                onClick={handleSubmit}
              >
                {t('search.startTyping')}" {query}"
              </div>
            </>
          )}
          
          {!loading && query.length < MIN_CHARS && (
            <>
              {recentSearches.length > 0 && (
                <div className="search-section">
                  <div className="search-section-label">{t('search.recentSearches')}</div>
                  {recentSearches.map((search, idx) => (
                    <div 
                      key={idx}
                      className="search-recent-item"
                      onClick={() => handleSuggestionClick(search.query)}
                    >
                      <svg className="recent-icon" viewBox="0 0 20 20" fill="currentColor">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.414-1.415L11 5.586V6z" clipRule="evenodd" />
                      </svg>
                      {search.query}
                    </div>
                  ))}
                </div>
              )}
              
              {trending.length > 0 && (
                <div className="search-section">
                  <div className="search-section-label">{t('search.trending')}</div>
                  {trending.map((item, idx) => (
                    <div 
                      key={idx}
                      className="search-trending-item"
                      onClick={() => handleSuggestionClick(item.query)}
                    >
                      <svg className="trending-icon" viewBox="0 0 20 20" fill="currentColor">
                        <path fillRule="evenodd" d="M12 7a1 1 0 100-2h-1v5a5 5 0 0010 0V5h-1a1 1 0 100 2h3v6H8V5h3a1 1 0 100-2H5a1 1 0 00-1 1v7a1 1 0 001 1h7a1 1 0 001-1V7z" clipRule="evenodd" />
                      </svg>
                      {item.query}
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      )}
      
      <style>{`
        .global-search-bar {
          position: relative;
          width: 100%;
          max-width: 600px;
        }
        
        .search-form {
          width: 100%;
        }
        
        .search-input-wrapper {
          display: flex;
          align-items: center;
          background: #f9fafb;
          border: 1px solid #e5e7eb;
          border-radius: 8px;
          padding: 0 12px;
          transition: all 0.2s;
        }
        
        .search-input-wrapper:focus-within {
          border-color: #3b82f6;
          box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
        }
        
        .search-icon {
          width: 18px;
          height: 18px;
          color: #9ca3af;
        }
        
        .search-input {
          flex: 1;
          border: none;
          background: transparent;
          padding: 10px 12px;
          font-size: 14px;
          outline: none;
        }
        
        .search-shortcut {
          font-size: 11px;
          color: #9ca3af;
          background: #e5e7eb;
          padding: 2px 6px;
          border-radius: 4px;
        }
        
        .search-clear {
          background: none;
          border: none;
          padding: 4px;
          cursor: pointer;
          color: #9ca3af;
        }
        
        .search-clear svg {
          width: 16px;
          height: 16px;
        }
        
        .search-dropdown {
          position: absolute;
          top: 100%;
          left: 0;
          right: 0;
          background: white;
          border: 1px solid #e5e7eb;
          border-radius: 8px;
          margin-top: 4px;
          max-height: 400px;
          overflow-y: auto;
          z-index: 50;
          box-shadow: 0 10px 25px rgba(0, 0, 0, 0.1);
        }
        
        .search-section-label,
        .search-suggestion-label {
          font-size: 11px;
          font-weight: 600;
          color: #6b7280;
          padding: 8px 12px 4px;
          text-transform: uppercase;
        }
        
        .search-suggestion-item,
        .search-recent-item,
        .search-trending-item {
          display: flex;
          align-items: center;
          padding: 8px 12px;
          cursor: pointer;
          transition: background 0.15s;
        }
        
        .search-suggestion-item:hover,
        .search-recent-item:hover,
        .search-trending-item:hover {
          background: #f9fafb;
        }
        
        .search-suggestion-icon {
          width: 28px;
          height: 28px;
          border-radius: 50%;
          margin-right: 12px;
          object-fit: cover;
        }
        
        .search-suggestion-text {
          font-size: 14px;
          font-weight: 500;
        }
        
        .search-suggestion-subtitle {
          font-size: 12px;
          color: #6b7280;
        }
        
        .search-view-all {
          padding: 12px;
          text-align: center;
          color: #3b82f6;
          font-size: 14px;
          font-weight: 500;
          cursor: pointer;
          border-top: 1px solid #e5e7eb;
        }
        
        .search-view-all:hover {
          background: #f9fafb;
        }
        
        .recent-icon,
        .trending-icon {
          width: 16px;
          height: 16px;
          color: #9ca3af;
          margin-right: 8px;
        }
        
        .search-loading {
          padding: 20px;
          text-align: center;
        }
        
        .spinner {
          width: 20px;
          height: 20px;
          border: 2px solid #e5e7eb;
          border-top-color: #3b82f6;
          border-radius: 50%;
          animation: spin 0.8s linear infinite;
          margin: 0 auto;
        }
        
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
}