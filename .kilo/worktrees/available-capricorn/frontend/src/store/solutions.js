/**
 * Solutions Store - Enterprise State Management
 * Version: 1.0.0
 * Date: 2026-04-15
 * 
 * Features:
 * - Normalised state (O(1) lookup by ID)
 * - Optimistic updates for voting and bookmarks
 * - Pagination state per view
 * - Loading states per operation
 * - Error state management
 * - Cache timestamps for staleness detection
 */

import { create } from 'pinia';
import { solutionsAPI } from '../lib/api';

export const useSolutionsStore = create(function() {
  // ============== STATE ==============
  
  // Normalised map - O(1) lookup by id
  const byId = {};
  
  // Ordered lists for different views
  const feedIds = [];
  const myIds = [];
  const trendingIds = [];
  const searchIds = [];
  const featuredIds = [];
  
  // Pagination state per view
  const pagination = {
    feed: { page: 1, totalPages: 1, total: 0, hasMore: true },
    my: { page: 1, totalPages: 1, total: 0, hasMore: true },
    trending: { page: 1, totalPages: 1, total: 0, hasMore: true },
    search: { page: 1, totalPages: 1, total: 0, hasMore: true },
    featured: { page: 1, totalPages: 1, total: 0, hasMore: true },
  };
  
  // Loading states per operation
  const loading = {
    feed: false,
    my: false,
    detail: false,
    creating: false,
    updating: false,
    deleting: false,
    voting: {},      // { [solutionId]: boolean }
    commenting: {}, // { [solutionId]: boolean }
  };
  
  // Error states
  const errors = {
    feed: null,
    detail: null,
    create: null,
    update: null,
    delete: null,
  };
  
  // Active filters
  const filters = {
    status: 'active',
    tags: [],
    hubId: null,
    missionId: null,
    sort: 'recent',
    search: '',
  };
  
  // Cache timestamps
  const fetchedAt = {}; // { [solutionId]: timestamp }
  
  // User votes cache (optimistic)
  const userVotes = {}; // { [solutionId]: 'agree' | 'disagree' | 'abstain' | null }
  
  // User bookmarks cache
  const userBookmarks = new Set(); // Set of solution IDs
  
  // Current view
  const currentView = 'feed';
  
  // Selected solution detail
  const selectedSolution = null;
  
  // ============== GETTERS ==============
  
  const getSolutionById = (id) => byId[id];
  
  const getSolutionsByView = (view) => {
    switch (view) {
      case 'feed': return feedIds.map(id => byId[id]).filter(Boolean);
      case 'my': return myIds.map(id => byId[id]).filter(Boolean);
      case 'trending': return trendingIds.map(id => byId[id]).filter(Boolean);
      case 'search': return searchIds.map(id => byId[id]).filter(Boolean);
      case 'featured': return featuredIds.map(id => byId[id]).filter(Boolean);
      default: return [];
    }
  };
  
  const getPagination = (view) => pagination[view];
  
  const getLoading = (key) => loading[key];
  
  const getError = (key) => errors[key];
  
  const isSolutionBookmarked = (id) => userBookmarks.has(id);
  
  const getUserVote = (solutionId) => userVotes[solutionId];
  
  const isStale = (solutionId, maxAgeMs = 5 * 60 * 1000) => {
    if (!fetchedAt[solutionId]) return true;
    return Date.now() - fetchedAt[solutionId] > maxAgeMs;
  };
  
  // ============== ACTIONS ==============
  
  /**
   * Normalize and cache a solution
   */
  const _normalizeSolution = (solution) => {
    if (!solution) return;
    byId[solution.id] = solution;
    fetchedAt[solution.id] = Date.now();
  };
  
  /**
   * Set solutions list for a view
   */
  const _setSolutionsForView = (view, solutions, meta) => {
    // Normalize each solution
    solutions.forEach(_normalizeSolution);
    
    // Update IDs list based on view
    const ids = solutions.map(s => s.id);
    
    switch (view) {
      case 'feed':
        feedIds.splice(0, feedIds.length, ...ids);
        break;
      case 'my':
        myIds.splice(0, myIds.length, ...ids);
        break;
      case 'trending':
        trendingIds.splice(0, trendingIds.length, ...ids);
        break;
      case 'search':
        searchIds.splice(0, searchIds.length, ...ids);
        break;
      case 'featured':
        featuredIds.splice(0, featuredIds.length, ...ids);
        break;
    }
    
    // Update pagination
    if (meta) {
      pagination[view] = {
        page: meta.page || 1,
        totalPages: meta.totalPages || 1,
        total: meta.total || 0,
        hasMore: meta.hasMore !== undefined ? meta.hasMore : (meta.page < meta.totalPages)
      };
    }
  };
  
  /**
   * Fetch solutions list
   */
  const fetchSolutions = async (view = 'feed', options = {}) => {
    const { page = 1, reset = false } = options;
    const key = view === 'feed' ? 'feed' : view;
    
    loading[key] = true;
    errors.feed = null;
    
    if (reset) {
      pagination[view] = { page: 1, totalPages: 1, total: 0, hasMore: true };
    }
    
    try {
      const params = {
        page,
        limit: 20,
        sort: filters.sort,
        ...options
      };
      
      // Add filters
      if (filters.status) params.status = filters.status;
      if (filters.search) params.search = filters.search;
      
      const response = await solutionsAPI.list(params);
      const { solutions, ...meta } = response.data;
      
      if (reset || page === 1) {
        _setSolutionsForView(view, solutions, meta);
      } else {
        // Append to existing
        solutions.forEach(_normalizeSolution);
        const ids = solutions.map(s => s.id);
        
        switch (view) {
          case 'feed': feedIds.push(...ids); break;
          case 'my': myIds.push(...ids); break;
          case 'trending': trendingIds.push(...ids); break;
          case 'search': searchIds.push(...ids); break;
        }
      }
      
      return solutions;
      
    } catch (error) {
      errors.feed = error.message || 'Failed to fetch solutions';
      console.error('fetchSolutions error:', error);
      throw error;
    } finally {
      loading[key] = false;
    }
  };
  
  /**
   * Fetch single solution detail
   */
  const fetchSolutionDetail = async (solutionId) => {
    loading.detail = true;
    errors.detail = null;
    
    try {
      const response = await solutionsAPI.get(solutionId);
      const solution = response.data;
      
      _normalizeSolution(solution);
      selectedSolution = solution;
      
      // Cache user vote if available
      if (solution.user_vote) {
        userVotes[solutionId] = solution.user_vote;
      }
      
      return solution;
      
    } catch (error) {
      errors.detail = error.message || 'Failed to fetch solution';
      throw error;
    } finally {
      loading.detail = false;
    }
  };
  
  /**
   * Create new solution (optimistic)
   */
  const createSolution = async (data) => {
    loading.creating = true;
    errors.create = null;
    
    try {
      const response = await solutionsAPI.create(data);
      const solution = response.data;
      
      _normalizeSolution(solution);
      
      // Add to feed and my lists
      feedIds.unshift(solution.id);
      myIds.unshift(solution.id);
      
      return solution;
      
    } catch (error) {
      errors.create = error.response?.data?.detail || 'Failed to create solution';
      throw error;
    } finally {
      loading.creating = false;
    }
  };
  
  /**
   * Update solution
   */
  const updateSolution = async (solutionId, data) => {
    loading.updating = true;
    errors.update = null;
    
    try {
      const response = await solutionsAPI.update(solutionId, data);
      const solution = response.data;
      
      _normalizeSolution(solution);
      
      return solution;
      
    } catch (error) {
      errors.update = error.response?.data?.detail || 'Failed to update solution';
      throw error;
    } finally {
      loading.updating = false;
    }
  };
  
  /**
   * Delete solution
   */
  const deleteSolution = async (solutionId) => {
    loading.deleting = true;
    errors.delete = null;
    
    try {
      await solutionsAPI.delete(solutionId);
      
      // Remove from all lists
      const removeFromList = (list) => {
        const idx = list.indexOf(solutionId);
        if (idx > -1) list.splice(idx, 1);
      };
      
      removeFromList(feedIds);
      removeFromList(myIds);
      removeFromList(trendingIds);
      removeFromList(searchIds);
      removeFromList(featuredIds);
      
      // Remove from normalized cache
      delete byId[solutionId];
      
      // Remove bookmark if exists
      userBookmarks.delete(solutionId);
      
    } catch (error) {
      errors.delete = error.response?.data?.detail || 'Failed to delete solution';
      throw error;
    } finally {
      loading.deleting = false;
    }
  };
  
  /**
   * Cast vote with optimistic update
   */
  const castVote = async (solutionId, voteType) => {
    // Optimistic update
    const previousVote = userVotes[solutionId];
    const previousVoteCount = byId[solutionId]?.vote_count || 0;
    
    // Update local state immediately
    userVotes[solutionId] = voteType;
    
    // Update vote count locally
    if (byId[solutionId]) {
      let newCount = previousVoteCount;
      
      // Adjust based on vote change
      if (previousVote === voteType) {
        // Retracting same vote
        newCount = voteType === 'agree' ? previousVoteCount - 1 : 
                   voteType === 'disagree' ? previousVoteCount + 1 : previousVoteCount;
      } else if (previousVote) {
        // Changing vote
        newCount = voteType === 'agree' ? previousVoteCount + 2 :
                   voteType === 'disagree' ? previousVoteCount - 2 : previousVoteCount;
      } else {
        // New vote
        newCount = voteType === 'agree' ? previousVoteCount + 1 :
                   voteType === 'disagree' ? previousVoteCount - 1 : previousVoteCount;
      }
      
      byId[solutionId] = {
        ...byId[solutionId],
        vote_count: newCount
      };
    }
    
    loading.voting[solutionId] = true;
    
    try {
      const response = await solutionsAPI.vote(solutionId, voteType);
      
      // Confirm with server value
      if (response.data.consensus_score !== undefined) {
        byId[solutionId] = {
          ...byId[solutionId],
          consensus_score: response.data.consensus_score,
          votes: response.data.votes
        };
      }
      
      return response.data;
      
    } catch (error) {
      // Rollback on error
      userVotes[solutionId] = previousVote;
      if (byId[solutionId]) {
        byId[solutionId].vote_count = previousVoteCount;
      }
      
      throw error;
    } finally {
      loading.voting[solutionId] = false;
    }
  };
  
  /**
   * Toggle bookmark with optimistic update
   */
  const toggleBookmark = async (solutionId) => {
    const wasBookmarked = userBookmarks.has(solutionId);
    
    // Optimistic update
    if (wasBookmarked) {
      userBookmarks.delete(solutionId);
      if (byId[solutionId]) {
        byId[solutionId].bookmark_count = Math.max(0, (byId[solutionId].bookmark_count || 1) - 1);
      }
    } else {
      userBookmarks.add(solutionId);
      if (byId[solutionId]) {
        byId[solutionId].bookmark_count = (byId[solutionId].bookmark_count || 0) + 1;
      }
    }
    
    try {
      if (wasBookmarked) {
        await solutionsAPI.removeBookmark(solutionId);
      } else {
        await solutionsAPI.bookmark(solutionId);
      }
    } catch (error) {
      // Rollback
      if (wasBookmarked) {
        userBookmarks.add(solutionId);
      } else {
        userBookmarks.delete(solutionId);
      }
      throw error;
    }
  };
  
  /**
   * Fetch trending solutions
   */
  const fetchTrending = async (timeframe = 'week', limit = 10) => {
    loading.trending = true;
    
    try {
      const response = await solutionsAPI.trending({ timeframe, limit });
      const trending = response.data.trending || [];
      
      _setSolutionsForView('trending', trending, { page: 1, total: trending.length });
      
      return trending;
      
    } catch (error) {
      console.error('fetchTrending error:', error);
      throw error;
    } finally {
      loading.trending = false;
    }
  };
  
  /**
   * Search solutions
   */
  const searchSolutions = async (query, options = {}) => {
    if (!query || query.length < 2) {
      searchIds.splice(0, searchIds.length);
      return [];
    }
    
    loading.search = true;
    filters.search = query;
    
    try {
      const response = await solutionsAPI.search({
        q: query,
        ...options
      });
      
      const results = response.data.solutions || [];
      _setSolutionsForView('search', results, response.data.meta);
      
      return results;
      
    } catch (error) {
      console.error('searchSolutions error:', error);
      throw error;
    } finally {
      loading.search = false;
    }
  };
  
  /**
   * Update filters
   */
  const setFilters = (newFilters) => {
    Object.assign(filters, newFilters);
  };
  
  /**
   * Clear search
   */
  const clearSearch = () => {
    filters.search = '';
    searchIds.splice(0, searchIds.length);
    pagination.search = { page: 1, totalPages: 1, total: 0, hasMore: true };
  };
  
  /**
   * Set current view
   */
  const setCurrentView = (view) => {
    currentView = view;
  };
  
  /**
   * Invalidate solution cache
   */
  const invalidateSolution = (solutionId) => {
    delete fetchedAt[solutionId];
  };
  
  /**
   * Clear all state
   */
  const $reset = () => {
    Object.keys(byId).forEach(key => delete byId[key]);
    feedIds.splice(0);
    myIds.splice(0);
    trendingIds.splice(0);
    searchIds.splice(0);
    featuredIds.splice(0);
    Object.keys(pagination).forEach(key => {
      pagination[key] = { page: 1, totalPages: 1, total: 0, hasMore: true };
    });
    Object.keys(loading).forEach(key => {
      loading[key] = key === 'voting' || key === 'commenting' ? {} : false;
    });
    Object.keys(errors).forEach(key => errors[key] = null);
    filters.status = 'active';
    filters.tags = [];
    filters.hubId = null;
    filters.missionId = null;
    filters.sort = 'recent';
    filters.search = '';
    Object.keys(fetchedAt).forEach(key => delete fetchedAt[key]);
    Object.keys(userVotes).forEach(key => delete userVotes[key]);
    userBookmarks.clear();
  };
  
  // ============== EXPOSE STATE & METHODS ==============
  
  return {
    // State
    byId,
    feedIds,
    myIds,
    trendingIds,
    searchIds,
    featuredIds,
    pagination,
    loading,
    errors,
    filters,
    fetchedAt,
    userVotes,
    userBookmarks,
    currentView,
    selectedSolution,
    
    // Getters
    getSolutionById,
    getSolutionsByView,
    getPagination,
    getLoading,
    getError,
    isSolutionBookmarked,
    getUserVote,
    isStale,
    
    // Actions
    fetchSolutions,
    fetchSolutionDetail,
    createSolution,
    updateSolution,
    deleteSolution,
    castVote,
    toggleBookmark,
    fetchTrending,
    searchSolutions,
    setFilters,
    clearSearch,
    setCurrentView,
    invalidateSolution,
    $reset
  };
});