/**
 * Development-only logger utility
 * Wraps console methods to only output in development mode
 * Prevents console noise in production builds
 */

const isDev = process.env.NODE_ENV === 'development';

const logger = {
  log: (...args) => {
    if (isDev) console.log(...args);
  },
  
  info: (...args) => {
    if (isDev) console.info('[INFO]', ...args);
  },
  
  warn: (...args) => {
    if (isDev) console.warn('[WARN]', ...args);
  },
  
  error: (...args) => {
    // Always log errors, even in production
    console.error('[ERROR]', ...args);
  },
  
  debug: (...args) => {
    if (isDev) console.debug('[DEBUG]', ...args);
  },
  
  // Prefixed loggers for specific modules
  ws: (...args) => {
    if (isDev) console.log('[WebSocket]', ...args);
  },
  
  pwa: (...args) => {
    if (isDev) console.log('[PWA]', ...args);
  },
  
  offline: (...args) => {
    if (isDev) console.log('[Offline]', ...args);
  },
  
  realtime: (...args) => {
    if (isDev) console.log('[RealTime]', ...args);
  },

  analytics: (...args) => {
    if (isDev) console.log('[Analytics]', ...args);
  }
};

export default logger;
