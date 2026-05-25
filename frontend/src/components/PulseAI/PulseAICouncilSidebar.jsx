import React, { useState } from 'react';
import { motion } from 'framer-motion';

const FEATURES = [
  { id: 'assist', icon: '🤖', label: 'Live Assist', desc: 'Real-time discussion intelligence' },
  { id: 'agenda', icon: '📋', label: 'Build Agenda', desc: 'AI-structured meeting agenda' },
  { id: 'experts', icon: '🎯', label: 'Find Experts', desc: 'Who can help with this challenge?' },
  { id: 'summary', icon: '📝', label: 'Summarise', desc: 'Meeting summary & action items' },
  { id: 'brief', icon: '⚡', label: 'Onboarding Brief', desc: 'Quick start for new members' },
];

export function PulseAICouncilSidebar({ roomId, roomTitle, onClose }) {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [activeFeature, setActiveFeature] = useState('assist');
  const [featureResult, setFeatureResult] = useState({});
  const [loading, setLoading] = useState(false);

  const runFeature = async (featureId) => {
    setLoading(true);
    setActiveFeature(featureId);
    setFeatureResult({});

    try {
      const token = localStorage.getItem('gcn_token');
      let url = '';
      let method = 'POST';
      let body = {};

      switch (featureId) {
        case 'assist':
          url = `/api/council-rooms/${roomId}/ai/live-assist`;
          body = { action: 'summarize' };
          break;
        case 'agenda':
          url = `/api/council-rooms/${roomId}/ai/build-agenda`;
          body = { duration_minutes: 60, objectives: [] };
          break;
        case 'experts':
          url = `/api/council-rooms/${roomId}/ai/recommend-experts`;
          body = { challenge: '' };
          break;
        case 'summary':
          url = `/api/council-rooms/${roomId}/ai/summary`;
          method = 'POST';
          break;
        case 'brief':
          url = `/api/council-rooms/${roomId}/ai/onboarding-brief`;
          break;
        default:
          return;
      }

      const resp = await fetch(url, {
        method,
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: method === 'POST' ? JSON.stringify(body) : undefined,
      });

      if (resp.ok) {
        const data = await resp.json();
        setFeatureResult(data);
      }
    } catch (err) {
      setFeatureResult({ error: 'Failed to load' });
    } finally {
      setLoading(false);
    }
  };

  const renderContent = () => {
    if (loading) {
      return (
        <div className="flex items-center justify-center p-8">
          <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-violet-500" />
        </div>
      );
    }

    const result = featureResult;

    switch (activeFeature) {
      case 'assist':
        return renderLiveAssist(result);
      case 'agenda':
        return renderAgenda(result);
      case 'experts':
        return renderExperts(result);
      case 'summary':
        return renderSummary(result);
      case 'brief':
        return renderBrief(result);
      default:
        return <p className="text-sm text-gray-500">Select a feature to begin</p>;
    }
  };

  const renderLiveAssist = (data) => {
    if (!data.data) return <p className="text-sm text-gray-500">Click "Live Assist" to analyze the discussion</p>;
    return (
      <div className="space-y-3 text-sm">
        {data.data.themes?.length > 0 && (
          <div>
            <h4 className="font-semibold text-violet-700 dark:text-violet-300 mb-1">Key Themes</h4>
            <ul className="list-disc pl-4 space-y-1 text-gray-700 dark:text-gray-300">
              {data.data.themes.map((t, i) => <li key={i}>{t}</li>)}
            </ul>
          </div>
        )}
        {data.data.unanswered_questions?.length > 0 && (
          <div>
            <h4 className="font-semibold text-amber-700 dark:text-amber-300 mb-1">Unanswered Questions</h4>
            <ul className="list-disc pl-4 space-y-1 text-gray-700 dark:text-gray-300">
              {data.data.unanswered_questions.map((q, i) => <li key={i}>{q}</li>)}
            </ul>
          </div>
        )}
        {data.data.tensions?.length > 0 && (
          <div>
            <h4 className="font-semibold text-red-700 dark:text-red-300 mb-1">Tensions</h4>
            <ul className="list-disc pl-4 space-y-1 text-gray-700 dark:text-gray-300">
              {data.data.tensions.map((t, i) => <li key={i}>⚡ {t}</li>)}
            </ul>
          </div>
        )}
      </div>
    );
  };

  const renderAgenda = (data) => (
    <div className="text-sm">{data.agenda || 'Click to generate an agenda'}</div>
  );

  const renderExperts = (data) => {
    if (!data.recommendations) return <p className="text-sm">Click to find experts</p>;
    return (
      <div className="space-y-3 text-sm">
        <p className="text-gray-600">{data.recommendations}</p>
        {data.suggested_users?.length > 0 && (
          <div>
            <h4 className="font-semibold mb-1">Suggested Members</h4>
            {data.suggested_users.map((u, i) => (
              <div key={i} className="flex items-center gap-2 p-1.5 bg-gray-50 dark:bg-gray-700 rounded mb-1">
                <div className="w-6 h-6 rounded-full bg-violet-100 dark:bg-violet-800 flex items-center justify-center text-xs font-bold text-violet-700 dark:text-violet-300">
                  {u.full_name?.[0]}
                </div>
                <div>
                  <p className="text-xs font-medium">{u.full_name}</p>
                  <p className="text-[10px] text-gray-500">{u.sector}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  };

  const renderSummary = (data) => (
    <div className="text-sm whitespace-pre-wrap">
      {data.summary || 'Click to generate a summary'}
    </div>
  );

  const renderBrief = (data) => (
    <div className="text-sm whitespace-pre-wrap">
      {data.brief || 'Click to generate onboarding brief'}
    </div>
  );

  return (
    <div className={`border-l border-gray-200 bg-gray-50 dark:bg-gray-900 transition-all duration-300 ${
      isCollapsed ? 'w-12' : 'w-80'
    } flex flex-col`}>
      {/* Toggle */}
      <button
        onClick={() => setIsCollapsed(!isCollapsed)}
        className="p-2 flex items-center gap-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors text-sm"
      >
        <span className="text-violet-600 font-bold text-xs">{isCollapsed ? '✨' : '✨ Pulse AI'}</span>
        {!isCollapsed && (
          <span className="text-gray-400 ml-auto text-xs">←</span>
        )}
      </button>

      {!isCollapsed && (
        <>
          {/* Feature tabs */}
          <div className="grid grid-cols-2 gap-px p-1 bg-gray-100 dark:bg-gray-800">
            {FEATURES.map((f) => (
              <button
                key={f.id}
                onClick={() => setActiveFeature(f.id)}
                className={`p-2 rounded text-center transition-all text-[10px]
                  ${activeFeature === f.id
                    ? 'bg-violet-100 dark:bg-violet-900 border border-violet-300 dark:border-violet-700'
                    : 'bg-white dark:bg-gray-800 border border-transparent hover:border-gray-200 dark:hover:border-gray-700'
                  }`}
              >
                <div className="text-base mb-0.5">{f.icon}</div>
                <div className="font-medium">{f.label}</div>
              </button>
            ))}
          </div>

          {/* Result area */}
          <div className="flex-1 overflow-y-auto p-3">
            <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
              {FEATURES.find(f => f.id === activeFeature)?.label}
            </h3>
            {featureResult.error ? (
              <div className="text-red-500 text-sm p-2 bg-red-50 dark:bg-red-900/20 rounded">
                {featureResult.error}
              </div>
            ) : (
              renderContent()
            )}
          </div>

          {/* Generate button */}
          <div className="p-2 border-t border-gray-200 dark:border-gray-700">
            <button
              onClick={() => runFeature(activeFeature)}
              disabled={loading}
              className="w-full py-2 bg-violet-600 hover:bg-violet-700 disabled:opacity-50 text-white text-xs font-medium rounded-lg transition-colors"
            >
              {loading ? 'Generating...' : `Generate ${FEATURES.find(f => f.id === activeFeature)?.label}`}
            </button>
          </div>
        </>
      )}
    </div>
  );
}