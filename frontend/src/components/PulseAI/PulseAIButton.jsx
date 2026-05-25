import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Bot, Sparkles } from 'lucide-react';
import { PulseAIPanel } from './PulseAIPanel';
import { ErrorBoundary } from '../common/ErrorBoundary';

export function PulseAIButton() {
  const [isOpen, setIsOpen] = useState(false);
  const [hasNewBriefing, setHasNewBriefing] = useState(false);
  const [pulseCount, setPulseCount] = useState(0);

  // Check for new briefing periodically
  useEffect(() => {
    const checkBriefing = async () => {
      try {
        const resp = await fetch(
          `${process.env.REACT_APP_BACKEND_URL}/api/pulse/briefing`,
          { credentials: 'include' }
        );
        if (resp.ok) {
          const data = await resp.json();
          if (!data.cached && data.success) {
            setHasNewBriefing(true);
            setPulseCount(prev => prev + 1);
          }
        }
      } catch {
        // Silently fail
      }
    };

    // Check on mount
    checkBriefing();

    // Check every 10 minutes
    const interval = setInterval(checkBriefing, 10 * 60 * 1000);
    return () => clearInterval(interval);
  }, []);

  return (
    <>
      <AnimatePresence>
        {isOpen && (
          <ErrorBoundary componentName="PulseAIPanel">
            <PulseAIPanel onClose={() => setIsOpen(false)} />
          </ErrorBoundary>
        )}
      </AnimatePresence>

      {/* Floating button — bottom right, always visible */}
      <motion.button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 right-6 z-50 flex items-center gap-2
          bg-gradient-to-r from-violet-600 to-indigo-600
          text-white rounded-full px-4 py-3 shadow-2xl
          hover:shadow-violet-500/25 hover:scale-105 transition-all
          focus:outline-none focus:ring-2 focus:ring-violet-400 focus:ring-offset-2"
        whileHover={{ scale: 1.05 }}
        whileTap={{ scale: 0.95 }}
        aria-label="Open Pulse AI assistant"
      >
        {/* Animated pulse dot */}
        <div className="relative">
          <div className="w-2 h-2 bg-green-400 rounded-full" />
          <div className="absolute inset-0 w-2 h-2 bg-green-400 rounded-full animate-ping" />
        </div>
        <span className="font-semibold text-sm hidden sm:inline">Pulse AI</span>
        <Sparkles className="w-4 h-4 sm:hidden" />
        {(hasNewBriefing || pulseCount > 0) && (
          <span className="bg-red-500 text-white text-[10px] rounded-full w-4 h-4 flex items-center justify-center font-bold absolute -top-1 -right-1">
            {pulseCount > 9 ? '9+' : pulseCount}
          </span>
        )}
      </motion.button>
    </>
  );
}