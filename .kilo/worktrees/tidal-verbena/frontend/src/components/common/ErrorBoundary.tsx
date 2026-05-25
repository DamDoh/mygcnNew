import React, { Component, ErrorInfo } from 'react';
import { Button } from '../ui/button';
import { WarningCircle as AlertCircle, ArrowsClockwise as RefreshCw } from '@phosphor-icons/react';
import { logger } from '../../lib/logger';
import { reportError } from '../../lib/errorReporting';

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

interface ErrorBoundaryProps {
  children: React.ReactNode;
  fallback?: React.ReactNode;
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
  resetKeys?: any[];
  componentName?: string;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = {
      hasError: false,
      error: null,
      errorInfo: null,
    };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      error,
      errorInfo: null,
    };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    logger.error('ErrorBoundary caught an error:', error, errorInfo);
    
    // Report error to backend
    reportError(error, errorInfo, this.props.componentName);
    
    // Call onError callback if provided
    if (this.props.onError) {
      this.props.onError(error, errorInfo);
    }
    
    this.setState({
      errorInfo,
    });
  }

  componentDidUpdate(prevProps: ErrorBoundaryProps): void {
    // Reset error state if resetKeys change
    if (
      this.state.hasError &&
      this.props.resetKeys &&
      this.props.resetKeys.some((key, index) => key !== prevProps.resetKeys?.[index])
    ) {
      this.setState({
        hasError: false,
        error: null,
        errorInfo: null,
      });
    }
  }

  handleReset = (): void => {
    this.setState({
      hasError: false,
      error: null,
      errorInfo: null,
    });
  };

  handleRetry = (): void => {
    this.handleReset();
    // Force a re-render by triggering a state update in parent if needed
    window.location.reload();
  };

  render(): React.ReactNode {
    if (this.state.hasError) {
      // Custom fallback UI
      if (this.props.fallback) {
        return this.props.fallback;
      }

      // Default fallback UI
      return (
        <div className="min-h-screen bg-[var(--gcn-bg-base)] flex items-center justify-center p-4" role="alert" aria-live="polite">
          <div className="gcn-card max-w-md w-full text-center p-6">
            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-red-500/10 mb-4">
              <AlertCircle className="h-8 w-8 text-red-500" aria-hidden="true" />
            </div>
            
            <h2 className="text-xl font-semibold text-[var(--foreground)] mb-2">
              Something went wrong
            </h2>
            
            <p className="text-[var(--foreground-secondary)] mb-6 text-sm">
              We encountered an unexpected error. Please try again or contact support if the problem persists.
            </p>

            {process.env.NODE_ENV === 'development' && this.state.error && (
              <details className="text-left mb-4">
                <summary className="cursor-pointer text-sm text-[var(--foreground-secondary)] hover:text-[var(--foreground)] mb-2">
                  Error Details (Development)
                </summary>
                <pre className="text-xs bg-[var(--gcn-bg-surface)] p-3 rounded-lg overflow-auto max-h-40 text-[var(--foreground-secondary)]">
                  {this.state.error.toString()}
                  {this.state.errorInfo?.componentStack}
                </pre>
              </details>
            )}

            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <Button
                onClick={this.handleReset}
                variant="outline"
                className="btn-secondary"
                aria-label="Try again"
              >
                Try Again
              </Button>
              
              <Button
                onClick={this.handleRetry}
                className="btn-primary"
                aria-label="Reload page"
              >
                <RefreshCw className="mr-2 h-4 w-4" aria-hidden="true" />
                Reload Page
              </Button>
            </div>

            <p className="mt-4 text-xs text-[var(--foreground-secondary)]">
              Error ID: {Date.now()}
            </p>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

// Higher-order component for wrapping components with error boundary
export function withErrorBoundary<P extends object>(
  WrappedComponent: React.ComponentType<P>,
  options?: {
    fallback?: React.ReactNode;
    componentName?: string;
  }
): React.FC<P> {
  const ComponentWithErrorBoundary: React.FC<P> = (props) => (
    <ErrorBoundary fallback={options?.fallback} componentName={options?.componentName}>
      <WrappedComponent {...props} />
    </ErrorBoundary>
  );

  ComponentWithErrorBoundary.displayName = 
    `WithErrorBoundary(${WrappedComponent.displayName || WrappedComponent.name || 'Component'})`;

  return ComponentWithErrorBoundary;
}

// Hook for error handling in functional components
export function useErrorHandler(): {
  handleError: (error: Error, context?: string) => void;
  hasError: boolean;
  resetError: () => void;
} {
  const [hasError, setHasError] = React.useState(false);
  const [error, setError] = React.useState<Error | null>(null);

  const handleError = React.useCallback((error: Error, context?: string) => {
    logger.error(`Error in ${context || 'component'}:`, error);
    reportError(error, undefined, context);
    setError(error);
    setHasError(true);
  }, []);

  const resetError = React.useCallback(() => {
    setHasError(false);
    setError(null);
  }, []);

  React.useEffect(() => {
    if (hasError && error) {
      // Auto-reset after 5 seconds
      const timer = setTimeout(() => {
        resetError();
      }, 5000);
      return () => clearTimeout(timer);
    }
  }, [hasError, error, resetError]);

  return {
    handleError,
    hasError,
    resetError,
  };
}
