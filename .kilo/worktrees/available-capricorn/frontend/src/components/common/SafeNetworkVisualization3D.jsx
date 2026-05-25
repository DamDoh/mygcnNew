import React, { Suspense, lazy, useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';

// Error boundary specifically for Three.js/R3F components
class ThreeErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    // Log but don't crash the app
    console.warn('Three.js rendering error (caught):', error.message);
  }

  render() {
    if (this.state.hasError) {
      // Fall back to 2D view silently
      return this.props.fallback || null;
    }
    return this.props.children;
  }
}

// Loading spinner for lazy-loaded 3D component
function ThreeLoadingFallback() {
  return (
    <div className="w-full h-full flex items-center justify-center bg-slate-950 rounded-xl">
      <div className="text-center">
        <div className="w-12 h-12 border-2 border-amber-400 border-t-transparent rounded-full animate-spin mx-auto" />
        <p className="text-slate-400 text-sm mt-3">Loading 3D view...</p>
      </div>
    </div>
  );
}

// 3D Not Available Fallback
function ThreeUnavailableFallback({ onFallback }) {
  const { t } = useTranslation();
  useEffect(() => {
    // Notify parent to switch to 2D
    if (onFallback) {
      const timer = setTimeout(onFallback, 100);
      return () => clearTimeout(timer);
    }
  }, [onFallback]);

  return (
    <div className="w-full h-full flex items-center justify-center bg-slate-950 rounded-xl">
      <div className="text-center p-4">
        <p className="text-slate-400 text-sm">3D view is not available in this environment</p>
        <p className="text-slate-500 text-xs mt-2">Switching to 2D view...</p>
      </div>
    </div>
  );
}

// Lazy load the 3D component to avoid blocking initial render
const NetworkVisualization3DLazy = lazy(() => 
  import('./NetworkVisualization3D').catch(() => ({
    default: () => <ThreeUnavailableFallback />
  }))
);

// Safe wrapper component that handles all R3F edge cases
export function SafeNetworkVisualization3D({ nodes = [], edges = [], fallback = null, onError = null }) {
  const { t } = useTranslation();
  const [canRender3D, setCanRender3D] = useState(true);
  const [renderKey, setRenderKey] = useState(0);

  // Handle errors from R3F
  const handleError = useCallback(() => {
    setCanRender3D(false);
    if (onError) onError();
  }, [onError]);

  useEffect(() => {
    // Check if WebGL is available
    try {
      const canvas = document.createElement('canvas');
      const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
      if (!gl) {
        setCanRender3D(false);
      }
    } catch (e) {
      console.warn('WebGL not available:', e);
      setCanRender3D(false);
    }

    // Suppress specific R3F errors in the error overlay
    // This is a workaround for the "x-line-number" error in development
    const originalError = console.error;
    console.error = (...args) => {
      const message = args[0]?.toString() || '';
      if (message.includes('x-line-number') || 
          message.includes('Cannot convert undefined or null to object')) {
        // Suppress these specific R3F dev-mode errors
        return;
      }
      originalError.apply(console, args);
    };

    return () => {
      console.error = originalError;
    };
  }, []);

  // Handle window resize by forcing re-render
  useEffect(() => {
    const handleResize = () => setRenderKey(k => k + 1);
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  if (!canRender3D) {
    return fallback || <ThreeUnavailableFallback onFallback={handleError} />;
  }

  return (
    <ThreeErrorBoundary fallback={fallback}>
      <Suspense fallback={<ThreeLoadingFallback />}>
        <NetworkVisualization3DLazy 
          key={renderKey}
          nodes={nodes} 
          edges={edges} 
        />
      </Suspense>
    </ThreeErrorBoundary>
  );
}

export default SafeNetworkVisualization3D;
