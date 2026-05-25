/**
 * GCN Connection Status Indicator
 * UI component showing real-time connection state
 * 
 * Displays:
 * - Green "Connected" pill when connected
 * - Grey "Reconnecting..." pill when disconnected
 * - Animated transitions
 * 
 * Author: GCN Development Team
 */

import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useRealtime } from '../context/RealtimeContext';

/**
 * ConnectionStatus component
 * Shows real-time connection state in the UI
 */
export const ConnectionStatus = () => {
  const { t } = useTranslation();
  const { isConnected, connectionState, showReconnectingIndicator } = useRealtime();
  const [visible, setVisible] = useState(false);
  const [showConnected, setShowConnected] = useState(false);
  
  // Show "Connected" briefly when connection is restored
  useEffect(() => {
    if (isConnected && showReconnectingIndicator === false) {
      setShowConnected(true);
      setVisible(true);
      
      const timer = setTimeout(() => {
        setShowConnected(false);
        setVisible(false);
      }, 2000);
      
      return () => clearTimeout(timer);
    }
  }, [isConnected, showReconnectingIndicator]);
  
  // Show reconnecting indicator
  useEffect(() => {
    if (showReconnectingIndicator) {
      setVisible(true);
      setShowConnected(false);
    } else {
      // Keep visible briefly to show connected
      if (isConnected) {
        const timer = setTimeout(() => {
          setVisible(false);
        }, 2000);
        return () => clearTimeout(timer);
      }
    }
  }, [showReconnectingIndicator, isConnected]);
  
  if (!visible) {
    return null;
  }
  
  return (
    <div 
      className={`
        fixed bottom-[calc(4rem+env(safe-area-inset-bottom,0px))] right-4 z-50 
        px-4 py-2 rounded-full text-xs font-medium
        transition-all duration-300 ease-in-out
        min-h-[44px] flex items-center justify-center
        ${showConnected 
          ? 'bg-green-500 text-white opacity-100' 
          : 'bg-slate-600 text-white opacity-90'
        }
      `}
      style={{
        animation: showConnected ? 'fadeInOut 2s ease-in-out' : 'pulse 2s infinite'
      }}
    >
      {showConnected ? (
        <span className="flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-white animate-pulse" />
          Connected
        </span>
      ) : (
        <span className="flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-yellow-400 animate-pulse" />
          Reconnecting...
        </span>
      )}
    </div>
  );
};

/**
 * ConnectionStatusInline component
 * For embedding in other components
 */
export const ConnectionStatusInline = ({ className = '' }) => {
  const { isConnected, connectionState } = useRealtime();
  
  if (isConnected) {
    return (
      <span className={`flex items-center gap-1 text-xs text-green-600 ${className}`}>
        <span className="w-2 h-2 rounded-full bg-green-500" />
        Live
      </span>
    );
  }
  
  return (
    <span className={`flex items-center gap-1 text-xs text-slate-500 ${className}`}>
      <span className="w-2 h-2 rounded-full bg-slate-400" />
      Offline
    </span>
  );
};

export default ConnectionStatus;