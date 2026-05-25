import React, { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Sparkles, Menu, X, Bot, User, Loader2, RefreshCw, Mic, MicOff } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useRealTime } from '../../context/WebSocketContext';

const TABS = [
  { id: 'briefing', label: '📋 Briefing', description: 'Your daily intelligence brief' },
  { id: 'chat', label: '💬 Chat', description: 'Ask Pulse AI anything' },
  { id: 'notifications', label: '🔔 Notifications', description: 'Alerts & updates' },
  { id: 'actions', label: '⚡ Actions', description: 'Recent AI actions & drafts' },
];

// Sub-components imported lazily — modules expose named exports, so map them to `default` for React.lazy
const BriefingView = React.lazy(() => import('./BriefingView').then(m => ({ default: m.BriefingView })));
const ChatView = React.lazy(() => import('./ChatView').then(m => ({ default: m.ChatView })));
const NotificationsView = React.lazy(() => import('./NotificationsView').then(m => ({ default: m.NotificationsView })));
const ActionsHistoryView = React.lazy(() => import('./ActionsHistoryView').then(m => ({ default: m.ActionsHistoryView })));

export function PulseAIPanel({ onClose }) {
  const [view, setView] = useState('briefing');
  const [isStreaming, setIsStreaming] = useState(false);
  const { user } = useAuth();
  const { isConnected, connectionMode, sendMessage } = useRealTime();
  
  const sendWsMessage = useCallback((data) => {
    sendMessage(data);
  }, [sendMessage]);

  return (
    <motion.div
      initial={{ x: '100%', opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      exit={{ x: '100%', opacity: 0 }}
      transition={{ type: 'spring', damping: 25, stiffness: 200 }}
      className="fixed right-0 top-0 h-full w-[440px] bg-white dark:bg-gray-900 shadow-2xl z-50 flex flex-col border-l border-gray-200 dark:border-gray-700"
    >
      {/* Header */}
      <div className="bg-gradient-to-r from-violet-600 to-indigo-600 p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Bot className="w-6 h-6 text-white" />
            <div>
              <h2 className="text-white font-bold text-lg">Pulse AI</h2>
              <p className="text-violet-200 text-xs">Your personal GCN assistant</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-white/70 hover:text-white transition-colors text-2xl p-1"
            aria-label="Close Pulse AI panel"
          >
            ×
          </button>
        </div>
        {/* Tabs */}
        <div className="flex gap-1 mt-3">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setView(tab.id)}
              className={`flex-1 py-1.5 rounded-lg text-xs font-medium transition-all
                ${view === tab.id
                  ? 'bg-white text-violet-700 shadow-sm'
                  : 'text-white/70 hover:text-white hover:bg-white/10'
                }`}
              title={tab.description}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content area with suspense */}
      <div className="flex-1 overflow-y-auto bg-white dark:bg-gray-900">
        <React.Suspense fallback={<LoadingSpinner />}>
          {view === 'briefing' && <BriefingView userId={user?.id} sendWsMessage={sendWsMessage} />}
          {view === 'chat' && (
            <ChatView
              userId={user?.id}
              isStreaming={isStreaming}
              setIsStreaming={setIsStreaming}
              sendWsMessage={sendWsMessage}
            />
          )}
          {view === 'notifications' && <NotificationsView userId={user?.id} />}
          {view === 'actions' && <ActionsHistoryView userId={user?.id} />}
        </React.Suspense>
      </div>
    </motion.div>
  );
}

function LoadingSpinner() {
  return (
    <div className="flex items-center justify-center p-8">
      <Loader2 className="w-6 h-6 animate-spin text-violet-500" />
    </div>
  );
}