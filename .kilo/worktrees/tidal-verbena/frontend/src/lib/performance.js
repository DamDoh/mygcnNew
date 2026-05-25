/**
 * Performance Monitoring Service
 * Tracks Core Web Vitals and custom performance metrics
 * Integrates with analytics for performance reporting
 */

import logger from './logger';

class PerformanceMonitor {
  constructor() {
    this.metrics = {
      LCP: null,
      FID: null,
      CLS: null,
      INP: null,
      TTFB: null,
    };
    this.observers = [];
    this.isInitialized = false;
    this.reportCallback = null;
  }

  /**
   * Initialize performance monitoring
   * @param {Function} reportCallback - Callback to report metrics
   */
  init(reportCallback) {
    if (this.isInitialized || typeof window === 'undefined') {
      return;
    }

    this.isInitialized = true;
    this.reportCallback = reportCallback;

    // Track Core Web Vitals
    this.trackLCP();
    this.trackFID();
    this.trackCLS();
    this.trackINP();
    this.trackTTFB();

    // Track custom metrics
    this.trackPageLoadTime();
    this.trackMemoryUsage();

    logger.info('Performance monitoring initialized');
  }

  /**
   * Track Largest Contentful Paint (LCP)
   */
  trackLCP() {
    if ('PerformanceObserver' in window) {
      try {
        const observer = new PerformanceObserver((entryList) => {
          const entries = entryList.getEntries();
          const lastEntry = entries[entries.length - 1];
          this.metrics.LCP = lastEntry.startTime;
          this.reportMetric('LCP', this.metrics.LCP);
        });

        observer.observe({ type: 'largest-contentful-paint', buffered: true });
        this.observers.push(observer);
      } catch (err) {
        logger.error('Failed to track LCP:', err);
      }
    }
  }

  /**
   * Track First Input Delay (FID)
   */
  trackFID() {
    if ('PerformanceObserver' in window) {
      try {
        const observer = new PerformanceObserver((entryList) => {
          const entries = entryList.getEntries();
          const firstInput = entries[0];
          if (firstInput) {
            this.metrics.FID = firstInput.processingStart - firstInput.startTime;
            this.reportMetric('FID', this.metrics.FID);
          }
        });

        observer.observe({ type: 'first-input', buffered: true });
        this.observers.push(observer);
      } catch (err) {
        logger.error('Failed to track FID:', err);
      }
    }
  }

  /**
   * Track Cumulative Layout Shift (CLS)
   */
  trackCLS() {
    if ('PerformanceObserver' in window) {
      try {
        let clsValue = 0;
        let clsEntries = [];

        const observer = new PerformanceObserver((entryList) => {
          for (const entry of entryList.getEntries()) {
            if (!entry.hadRecentInput) {
              clsEntries.push(entry);
              clsValue += entry.value;
            }
          }
          this.metrics.CLS = clsValue;
          this.reportMetric('CLS', this.metrics.CLS);
        });

        observer.observe({ type: 'layout-shift', buffered: true });
        this.observers.push(observer);
      } catch (err) {
        logger.error('Failed to track CLS:', err);
      }
    }
  }

  /**
   * Track Interaction to Next Paint (INP)
   */
  trackINP() {
    if ('PerformanceObserver' in window) {
      try {
        const observer = new PerformanceObserver((entryList) => {
          const entries = entryList.getEntries();
          const lastEntry = entries[entries.length - 1];
          this.metrics.INP = lastEntry.duration;
          this.reportMetric('INP', this.metrics.INP);
        });

        observer.observe({ type: 'event', buffered: true, durationThreshold: 40 });
        this.observers.push(observer);
      } catch (err) {
        logger.error('Failed to track INP:', err);
      }
    }
  }

  /**
   * Track Time to First Byte (TTFB)
   */
  trackTTFB() {
    if ('performance' in window) {
      try {
        const [navigationEntry] = performance.getEntriesByType('navigation');
        if (navigationEntry) {
          this.metrics.TTFB = navigationEntry.responseStart;
          this.reportMetric('TTFB', this.metrics.TTFB);
        }
      } catch (err) {
        logger.error('Failed to track TTFB:', err);
      }
    }
  }

  /**
   * Track page load time
   */
  trackPageLoadTime() {
    if ('performance' in window) {
      window.addEventListener('load', () => {
        const loadTime = performance.now();
        this.reportMetric('pageLoadTime', loadTime);
      });
    }
  }

  /**
   * Track memory usage
   */
  trackMemoryUsage() {
    if ('performance' in window && 'memory' in performance) {
      setInterval(() => {
        const memory = (performance.memory);
        this.reportMetric('memoryUsage', memory.usedJSHeapSize);
      }, 30000); // Report every 30 seconds
    }
  }

  /**
   * Report a metric
   * @param {string} name - Metric name
   * @param {number} value - Metric value
   */
  reportMetric(name, value) {
    logger.debug(`Performance metric: ${name} = ${value}`);

    if (this.reportCallback) {
      this.reportCallback(name, value);
    }

    // Check against performance budgets
    this.checkBudget(name, value);
  }

  /**
   * Check metric against performance budget
   * @param {string} name - Metric name
   * @param {number} value - Metric value
   */
  checkBudget(name, value) {
    const budgets = {
      LCP: 2500, // 2.5 seconds
      FID: 100,  // 100ms
      CLS: 0.1,  // 0.1
      INP: 200,  // 200ms
      TTFB: 800, // 800ms
    };

    const budget = budgets[name];
    if (budget && value > budget) {
      logger.warn(`Performance budget exceeded: ${name} = ${value} (budget: ${budget})`);
      this.reportBudgetViolation(name, value, budget);
    }
  }

  /**
   * Report performance budget violation
   * @param {string} metric - Metric name
   * @param {number} value - Actual value
   * @param {number} budget - Budget limit
   */
  reportBudgetViolation(metric, value, budget) {
    if (this.reportCallback) {
      this.reportCallback('budget_violation', {
        metric,
        value,
        budget,
        timestamp: new Date().toISOString(),
      });
    }
  }

  /**
   * Get current metrics
   * @returns {Object}
   */
  getMetrics() {
    return { ...this.metrics };
  }

  /**
   * Measure component render time
   * @param {string} componentName - Component name
   * @param {Function} renderFn - Render function to measure
   * @returns {any} Render result
   */
  measureComponent(componentName, renderFn) {
    const start = performance.now();
    const result = renderFn();
    const end = performance.now();
    const renderTime = end - start;

    this.reportMetric(`component_${componentName}_render`, renderTime);
    return result;
  }

  /**
   * Cleanup observers
   */
  cleanup() {
    this.observers.forEach((observer) => {
      try {
        observer.disconnect();
      } catch (err) {
        logger.error('Failed to disconnect observer:', err);
      }
    });
    this.observers = [];
    this.isInitialized = false;
  }
}

// Singleton instance
export const performanceMonitor = new PerformanceMonitor();

// React hook for using performance monitoring
export function usePerformanceMonitor(componentName) {
  React.useEffect(() => {
    const start = performance.now();

    return () => {
      const end = performance.now();
      const renderTime = end - start;
      performanceMonitor.reportMetric(`component_${componentName}_mount`, renderTime);
    };
  }, [componentName]);
}

// Higher-order component for performance monitoring
export function withPerformanceMonitoring(WrappedComponent, componentName) {
  const ComponentWithMonitoring = (props) => {
    usePerformanceMonitor(componentName || WrappedComponent.displayName || 'Component');
    return <WrappedComponent {...props} />;
  };

  ComponentWithMonitoring.displayName = 
    `WithPerformanceMonitoring(${WrappedComponent.displayName || WrappedComponent.name || 'Component'})`;

  return ComponentWithMonitoring;
}
