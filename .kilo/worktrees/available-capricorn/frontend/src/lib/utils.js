import { clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs) {
  return twMerge(clsx(inputs))
}

// Sector information
export const SECTORS = {
  'A': { name: 'Arts & Entertainment', color: '#6B4C9A', shortName: 'Arts' },
  'B': { name: 'Business & Commerce', color: '#2A4B7C', shortName: 'Business' },
  'C': { name: 'Church & Spirituality', color: '#B8860B', shortName: 'Church' },
  'D': { name: 'Doctors & Healthcare', color: '#2E8B57', shortName: 'Healthcare' },
  'E': { name: 'Education & Academia', color: '#B05B3B', shortName: 'Education' },
  'F': { name: 'Family & Community', color: '#9F5F80', shortName: 'Family' },
  'G': { name: 'Government & Law', color: '#4A5568', shortName: 'Government' }
};

// Metric categories
export const METRICS = ['spiritual', 'political', 'intellectual', 'economic', 'social'];

// Trust tier helpers
export const getTrustTier = (score) => {
  if (score >= 500) return { tier: 'council', label: 'Council', color: 'trust-council' };
  if (score >= 200) return { tier: 'gold', label: 'Gold', color: 'trust-gold' };
  if (score >= 100) return { tier: 'silver', label: 'Silver', color: 'trust-silver' };
  return { tier: 'bronze', label: 'Bronze', color: 'trust-bronze' };
};

// Format date - uses British English format by default
export const formatDate = (dateString, locale = 'en-GB') => {
  const date = new Date(dateString);
  return date.toLocaleDateString(locale, {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  });
};

// Format relative time
export const formatRelativeTime = (dateString, t) => {
  const date = new Date(dateString);
  const now = new Date();
  const diff = now - date;
  
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);
  
  if (minutes < 1) return t ? t('common.justNow') : 'Just now';
  if (minutes < 60) return t ? t('common.minutesAgo', { count: minutes }) : `${minutes}m ago`;
  if (hours < 24) return t ? t('common.hoursAgo', { count: hours }) : `${hours}h ago`;
  if (days < 7) return t ? t('common.daysAgo', { count: days }) : `${days}d ago`;
  
  return formatDate(dateString);
};

// Convert backend HTTP URL to WebSocket URL.
// Reads REACT_APP_BACKEND_URL when no argument is passed.
// Returns null when the env var is missing so callers can skip opening the socket
// instead of connecting to a broken localhost fallback.
export const getWebSocketUrl = (backendUrl) => {
  const url = backendUrl || process.env.REACT_APP_BACKEND_URL;
  if (!url) return null;

  try {
    let wsUrl = url.replace(/^https?:\/\//, (protocol) => (
      protocol === 'https://' ? 'wss://' : 'ws://'
    ));
    wsUrl = wsUrl.replace(/\/$/, '');
    return wsUrl;
  } catch (error) {
    console.error('Error converting backend URL to WebSocket URL:', error);
    return null;
  }
};

// Format currency - uses British English locale by default
export const formatCurrency = (amount, currency = 'GBP', locale = null) => {
  return new Intl.NumberFormat(locale || 'en-GB', {
    style: 'currency',
    currency: currency
  }).format(amount);
};

// Format number with K/M suffix
export const formatNumber = (num) => {
  if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
  return num.toString();
};

// Get initials from name
export const getInitials = (name) => {
  if (!name) return '?';
  return name
    .split(' ')
    .map(word => word[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);
};

// Validate email
export const isValidEmail = (email) => {
  const regex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return regex.test(email);
};

// Truncate text
export const truncateText = (text, maxLength = 100) => {
  if (!text || text.length <= maxLength) return text;
  return text.slice(0, maxLength).trim() + '...';
};

// Event type display names
export const EVENT_TYPES = {
  'flash_strategy': { name: 'Flash Strategy', description: 'Urgent response to global alerts' },
  'sector_collision': { name: 'Sector Collision', description: 'Cross-sector innovation' },
  'grand_council': { name: 'Grand Council', description: 'Annual all-sector summit' }
};

// ============== AUTH UTILITIES (Cookie-based) ==============

/**
 * Get JWT token from httpOnly cookie
 * Note: Cannot read httpOnly cookies via document.cookie.
 * This function returns null - token is sent automatically by browser
 * in Authorization header via axios interceptor or WebSocket handshake.
 * 
 * For CSRF-protected requests, we use the X-CSRF-Token header.
 */
export const getToken = () => {
  // Token is in httpOnly cookie, not accessible to JS
  // Return null to indicate we're using cookie-based auth
  return null;
};

/**
 * Get current user from memory store (populated by /api/auth/me)
 * User data is stored in memory, not localStorage
 */
let currentUser = null;

export const getCurrentUser = () => {
  return currentUser;
};

export const setCurrentUser = (user) => {
  currentUser = user;
};

/**
 * Clear auth state (logout)
 */
export const clearAuthData = () => {
  currentUser = null;
  // No localStorage cleanup needed - cookies are httpOnly and cleared by backend
};

/**
 * Check if user is authenticated
 */
export const isAuthenticated = () => {
  return currentUser !== null;
};

/**
 * Get CSRF token from cookie (double-submit pattern)
 * CSRF token is set in a readable cookie by backend
 */
export const getCSRFToken = () => {
  const name = 'gcn_csrf_token=';
  const decodedCookie = decodeURIComponent(document.cookie);
  const ca = decodedCookie.split(';');
  for (let i = 0; i < ca.length; i++) {
    let c = ca[i].trim();
    if (c.indexOf(name) === 0) {
      return c.substring(name.length, c.length);
    }
  }
  return null;
};
