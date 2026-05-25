import React, { Component } from 'react';
import { Button } from '../ui/button';
import { WarningCircle as AlertCircle, ArrowsClockwise as RefreshCw } from '@phosphor-icons/react';
import logger from '../../lib/logger';
import { reportError } from '../../lib/errorReporting';

export class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error, errorInfo: null };
  }

  componentDidCatch(error, errorInfo) {
    logger.error('ErrorBoundary caught an error:', error, errorInfo);
    reportError(error, errorInfo, this.props.componentName);
    if (this.props.onError) this.props.onError(error, errorInfo);
    this.setState({ errorInfo });
  }

  componentDidUpdate(prevProps) {
    if (
      this.state.hasError &&
      this.props.resetKeys &&
      this.props.resetKeys.some((key, index) => key !== prevProps.resetKeys?.[index])
    ) {
      this.setState({ hasError: false, error: null, errorInfo: null });
    }
  }

  handleReset = () => {
    this.setState({ hasError: false, error: null, errorInfo: null });
  };

  handleRetry = () => {
    this.handleReset();
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback;

      return (
        <div className="min-h-screen bg-background flex items-center justify-center p-4" role="alert" aria-live="polite">
          <div className="gcn-card max-w-md w-full text-center p-6">
            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-red-500/10 mb-4">
              <AlertCircle className="h-8 w-8 text-red-500" aria-hidden="true" />
            </div>

            <h2 className="text-xl font-semibold text-foreground mb-2">Something went wrong</h2>

            <p className="text-muted-foreground mb-6 text-sm">
              We encountered an unexpected error. Please try again or contact support if the problem persists.
            </p>

            {process.env.NODE_ENV === 'development' && this.state.error && (
              <details className="text-left mb-4">
                <summary className="cursor-pointer text-sm text-muted-foreground hover:text-foreground mb-2">
                  Error Details (Development)
                </summary>
                <pre className="text-xs bg-muted p-3 rounded-lg overflow-auto max-h-40 text-muted-foreground">
                  {this.state.error.toString()}
                  {this.state.errorInfo?.componentStack}
                </pre>
              </details>
            )}

            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <Button onClick={this.handleReset} variant="outline" aria-label="Try again">
                Try Again
              </Button>
              <Button onClick={this.handleRetry} aria-label="Reload page">
                <RefreshCw className="mr-2 h-4 w-4" aria-hidden="true" />
                Reload Page
              </Button>
            </div>

            <p className="mt-4 text-xs text-muted-foreground">
              Error ID: {Date.now()}
            </p>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export function withErrorBoundary(WrappedComponent, options) {
  const ComponentWithErrorBoundary = (props) => (
    <ErrorBoundary fallback={options?.fallback} componentName={options?.componentName}>
      <WrappedComponent {...props} />
    </ErrorBoundary>
  );
  ComponentWithErrorBoundary.displayName =
    `WithErrorBoundary(${WrappedComponent.displayName || WrappedComponent.name || 'Component'})`;
  return ComponentWithErrorBoundary;
}

export function useErrorHandler() {
  const [hasError, setHasError] = React.useState(false);
  const [error, setError] = React.useState(null);

  const handleError = React.useCallback((err, context) => {
    logger.error(`Error in ${context || 'component'}:`, err);
    reportError(err, undefined, context);
    setError(err);
    setHasError(true);
  }, []);

  const resetError = React.useCallback(() => {
    setHasError(false);
    setError(null);
  }, []);

  React.useEffect(() => {
    if (hasError && error) {
      const timer = setTimeout(() => resetError(), 5000);
      return () => clearTimeout(timer);
    }
  }, [hasError, error, resetError]);

  return { handleError, hasError, resetError };
}
