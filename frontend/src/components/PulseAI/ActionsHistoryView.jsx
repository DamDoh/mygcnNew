import React, { useState, useEffect } from 'react';
import { Clock, CheckCircle, AlertCircle, ChevronDown, ChevronUp, Trash2 } from 'lucide-react';

export function ActionsHistoryView({ userId }) {
  const [actions, setActions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [expandedId, setExpandedId] = useState(null);

  useEffect(() => {
    loadHistory();
  }, [userId]);

  const loadHistory = async () => {
    try {
      const resp = await fetch(
        `${process.env.REACT_APP_BACKEND_URL}/api/pulse/actions/history`,
        { credentials: 'include' }
      );
      if (resp.ok) {
        const data = await resp.json();
        setActions(data.data?.actions || []);
      }
    } catch (err) {
      console.error('Failed to load action history:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleReverse = async (logId) => {
    if (!window.confirm('Are you sure you want to reverse this action?')) return;
    try {
      const resp = await fetch(
        `${process.env.REACT_APP_BACKEND_URL}/api/pulse/actions/reverse/${logId}`,
        { method: 'POST', credentials: 'include' }
      );
      if (resp.ok) {
        setActions(prev => prev.map(a => a.log_id === logId ? { ...a, status: 'reversed' } : a));
      }
    } catch (err) {
      console.error('Failed to reverse action:', err);
    }
  };

  const statusColors = {
    completed: 'bg-green-100 text-green-700',
    executing: 'bg-blue-100 text-blue-700',
    failed: 'bg-red-100 text-red-700',
    reversed: 'bg-gray-100 text-gray-500',
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-violet-500" />
      </div>
    );
  }

  if (actions.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-8 text-gray-400">
        <CheckCircle className="w-12 h-12 mb-3 opacity-50" />
        <p className="text-sm">No AI actions yet</p>
        <p className="text-xs mt-1">Your autonomous actions will appear here</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      <div className="px-3 pt-2 pb-3 border-b border-gray-100 dark:border-gray-800">
        <h3 className="text-sm font-bold text-gray-900 dark:text-white">AI Action History</h3>
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">Every action Pulse AI takes on your behalf</p>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {actions.map((action) => (
          <div
            key={action.log_id}
            className="bg-white dark:bg-gray-800 rounded-lg border border-gray-100 dark:border-gray-700 overflow-hidden"
          >
            {/* Summary */}
            <div
              className="flex items-center justify-between p-3 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors"
              onClick={() => setExpandedId(expandedId === action.log_id ? null : action.log_id)}
            >
              <div className="flex items-center gap-3">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                  statusColors[action.status] || 'bg-gray-100 text-gray-500'
                }`}>
                  {action.status === 'completed' && <CheckCircle className="w-4 h-4" />}
                  {action.status === 'executing' && <Clock className="w-4 h-4 animate-spin" />}
                  {action.status === 'failed' && <AlertCircle className="w-4 h-4" />}
                  {action.status === 'reversed' && <Trash2 className="w-4 h-4" />}
                </div>
                <div>
                  <p className="text-sm font-medium text-gray-900 dark:text-white capitalize">
                    {action.action_type?.replace(/_/g, ' ')}
                  </p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {new Date(action.executed_at).toLocaleString()}
                  </p>
                </div>
              </div>
              {expandedId === action.log_id ? (
                <ChevronUp className="w-4 h-4 text-gray-400" />
              ) : (
                <ChevronDown className="w-4 h-4 text-gray-400" />
              )}
            </div>

            {/* Expanded details */}
            {expandedId === action.log_id && (
              <div className="px-3 pb-3 border-t border-gray-100 dark:border-gray-700">
                <div className="mt-2 text-xs">
                  <p className="text-gray-600 dark:text-gray-300">
                    <span className="font-medium">Type:</span> {action.action_type}
                  </p>
                  <p className="text-gray-600 dark:text-gray-300 mt-1">
                    <span className="font-medium">Status:</span>{' '}
                    <span className={`font-medium ${
                      statusColors[action.status]?.replace('bg-', 'text-').replace('100', '500')
                    }`}>
                      {action.status}
                    </span>
                  </p>
                  {action.draft_content && (
                    <div className="mt-2 p-2 bg-gray-50 dark:bg-gray-700 rounded">
                      <p className="font-medium text-gray-500 dark:text-gray-400 text-xs">Draft Content:</p>
                      <p className="mt-1 text-gray-700 dark:text-gray-200">{action.draft_content}</p>
                    </div>
                  )}
                  {action.result && (
                    <div className="mt-2 p-2 bg-green-50 dark:bg-green-900/20 rounded">
                      <p className="font-medium text-green-700 dark:text-green-400 text-xs">Result:</p>
                      <p className="mt-1 text-sm">{JSON.stringify(action.result, null, 2)}</p>
                    </div>
                  )}
                  {action.error && (
                    <div className="mt-2 p-2 bg-red-50 dark:bg-red-900/20 rounded">
                      <p className="text-red-600 dark:text-red-400 text-xs">Error: {action.error}</p>
                    </div>
                  )}
                  {action.reversible && action.status === 'completed' && (
                    <button
                      onClick={() => handleReverse(action.log_id)}
                      className="mt-2 px-3 py-1 bg-red-100 dark:bg-red-800 text-red-700 dark:text-red-300 rounded text-xs font-medium hover:bg-red-200 dark:hover:bg-red-700 transition-colors"
                    >
                      Reverse this action
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}