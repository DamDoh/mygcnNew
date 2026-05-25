/**
 * Error Reporting Service
 * Centralized error logging and reporting for the application
 * Sends error data to backend for monitoring and analysis
 */

import logger from './logger';

const API_ENDPOINT = '/api/errors/report';

// Queue for batching error reports
let errorQueue = [];
let isProcessing = false;
const BATCH_SIZE = 5;
const BATCH_INTERVAL = 5000; // 5 seconds

/**
 * Report an error to the backend
 * @param {Error} error - The error object
 * @param {ErrorInfo} errorInfo - React error info (optional)
 * @param {string} componentName - Component where error occurred (optional)
 */
export const reportError = async (error, errorInfo, componentName) => {
  const errorReport = {
    error: error.toString(),
    stack: error.stack,
    componentStack: errorInfo?.componentStack || '',
    timestamp: new Date().toISOString(),
    url: window.location.href,
    userAgent: navigator.userAgent,
    userId: getCurrentUserId(),
    sessionId: getSessionId(),
    componentName,
    environment: process.env.NODE_ENV,
  };

  // Add to queue
  errorQueue.push(errorReport);

  // Process queue if not already processing
  if (!isProcessing) {
    processQueue();
  }

  // Also log to console in development
  if (process.env.NODE_ENV === 'development') {
    logger.error('Error reported:', errorReport);
  }
};

/**
 * Process the error queue in batches
 */
const processQueue = async () => {
  if (isProcessing || errorQueue.length === 0) {
    return;
  }

  isProcessing = true;

  try {
    // Wait for batch size or timeout
    await new Promise((resolve) => setTimeout(resolve, BATCH_INTERVAL));

    // Get batch
    const batch = errorQueue.slice(0, BATCH_SIZE);
    errorQueue = errorQueue.slice(BATCH_SIZE);

    // Send to backend
    await sendBatch(batch);
  } catch (err) {
    logger.error('Failed to process error queue:', err);
    // Re-add failed items to queue
    errorQueue.unshift(...errorQueue.splice(0, BATCH_SIZE));
  } finally {
    isProcessing = false;

    // Continue processing if there are more items
    if (errorQueue.length > 0) {
      processQueue();
    }
  }
};

/**
 * Send a batch of error reports to the backend
 * @param {Array} batch - Array of error reports
 */
const sendBatch = async (batch) => {
  try {
    const response = await fetch(API_ENDPOINT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'CSRF-Token': getCSRFToken(),
      },
      body: JSON.stringify({ errors: batch }),
      credentials: 'include',
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    logger.info(`Successfully sent ${batch.length} error reports`);
  } catch (err) {
    logger.error('Failed to send error reports:', err);
    throw err;
  }
};

/**
 * Get current user ID from auth state
 * @returns {string|null}
 */
const getCurrentUserId = () => {
  try {
    const userData = localStorage.getItem('user');
    if (userData) {
      const user = JSON.parse(userData);
      return user.id || null;
    }
  } catch (err) {
    logger.error('Failed to get user ID:', err);
  }
  return null;
};

/**
 * Get or create session ID
 * @returns {string}
 */
const getSessionId = () => {
  let sessionId = sessionStorage.getItem('sessionId');
  if (!sessionId) {
    sessionId = `sess_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    sessionStorage.setItem('sessionId', sessionId);
  }
  return sessionId;
};

/**
 * Get CSRF token from meta tag
 * @returns {string}
 */
const getCSRFToken = () => {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.getAttribute('content') : '';
};

/**
 * Report a performance issue
 * @param {Object} metrics - Performance metrics
 */
export const reportPerformanceIssue = (metrics) => {
  const report = {
    type: 'performance',
    metrics,
    timestamp: new Date().toISOString(),
    url: window.location.href,
    userId: getCurrentUserId(),
    sessionId: getSessionId(),
  };

  errorQueue.push(report);

  if (!isProcessing) {
    processQueue();
  }
};

/**
 * Report a caught error (non-fatal)
 * @param {string} message - Error message
 * @param {Object} context - Additional context
 */
export const reportCaughtError = (message, context = {}) => {
  const report = {
    type: 'caught_error',
    message,
    context,
    timestamp: new Date().toISOString(),
    url: window.location.href,
    userId: getCurrentUserId(),
    sessionId: getSessionId(),
  };

  errorQueue.push(report);

  if (!isProcessing) {
    processQueue();
  }
};

/**
 * Clear the error queue (for testing or reset)
 */
export const clearErrorQueue = () => {
  errorQueue = [];
  isProcessing = false;
};

/**
 * Get current queue size (for monitoring)
 * @returns {number}
 */
export const getQueueSize = () => errorQueue.length;
