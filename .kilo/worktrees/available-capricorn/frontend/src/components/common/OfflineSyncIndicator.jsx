import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { offlineQueue, ACTION_TYPES } from '../../lib/offlineQueue';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import {
  CloudArrowUp,
  WifiSlash,
  WifiHigh,
  Check,
  X,
  ArrowsClockwise,
  Queue,
  Trash,
  CaretDown,
  CaretUp,
  CalendarCheck,
  User,
  Heart,
  UserPlus
} from '@phosphor-icons/react';
import { toast } from 'sonner';

// Floating sync status indicator
export const OfflineSyncIndicator = () => {
  const { t } = useTranslation();
  const [stats, setStats] = useState({ 
    pending: 0, 
    isOnline: true, 
    syncInProgress: false,
    priorityBreakdown: { high: 0, normal: 0, low: 0 },
    completed: 0,
    failed: 0
  });
  const [expanded, setExpanded] = useState(false);
  const [pendingActions, setPendingActions] = useState([]);
  const [syncProgress, setSyncProgress] = useState({ current: 0, total: 0 });

  useEffect(() => {
    // Initial load
    loadStats();
    
    // Subscribe to queue events
    const unsubscribe = offlineQueue.addListener((event, data) => {
      loadStats();
      
      if (event === 'syncStart') {
        setStats(prev => ({ ...prev, syncInProgress: true }));
        if (pendingActions.length > 0) {
          setSyncProgress({ current: 0, total: pendingActions.length });
        }
      }
      
      if (event === 'syncComplete') {
        setStats(prev => ({ ...prev, syncInProgress: false }));
        setSyncProgress({ current: 0, total: 0 });
        if (data.synced > 0) {
          toast.success(`Synced ${data.synced} offline action${data.synced > 1 ? 's' : ''}`);
        }
        if (data.failed > 0) {
          toast.error(`${data.failed} action${data.failed > 1 ? 's' : ''} failed to sync`);
        }
        // Reload actions to show updated status
        loadStats();
      }
      
      if (event === 'online') {
        toast.success(t('toast.back_online_syncing_pending_actions'));
      }
      
      if (event === 'offline') {
        toast.warning(t('toast.youreOfflineActionsWillBeQueued'));
      }
    });
    
    return () => unsubscribe();
  }, []);

  const loadStats = async () => {
    const s = await offlineQueue.getStats();
    setStats(s);
    
    if (expanded || s.pending > 0) {
      const actions = await offlineQueue.getPendingActions();
      setPendingActions(actions);
    }
  };

  const handleSync = async () => {
    if (!stats.isOnline) {
      toast.error(t('toast.cannot_sync_while_offline'));
      return;
    }
    
    // Reset progress
    const actions = await offlineQueue.getPendingActions();
    setSyncProgress({ current: 0, total: actions.length });
    
    // Start polling for progress with exponential backoff
    let pollCount = 0;
    const maxPolls = 60; // Max 30 seconds of polling (60 * 500ms)
    
    const progressInterval = setInterval(async () => {
      pollCount++;
      const currentActions = await offlineQueue.getPendingActions();
      const completed = actions.length - currentActions.length;
      setSyncProgress({ current: completed, total: actions.length });
      
      // Stop polling if all done or max polls reached
      if (completed >= actions.length || currentActions.length === 0 || pollCount >= maxPolls) {
        clearInterval(progressInterval);
        // Give a moment for final state to settle
        setTimeout(() => loadStats(), 500);
      }
    }, 500);
    
    try {
      await offlineQueue.syncAll();
    } finally {
      // Clear interval after sync completes
      setTimeout(() => clearInterval(progressInterval), 1000);
    }
  };

  const handleClearCompleted = async () => {
    const cleared = await offlineQueue.clearCompleted();
    if (cleared > 0) {
      toast.success(`Cleared ${cleared} completed action${cleared > 1 ? 's' : ''}`);
    }
    loadStats();
  };

  const handleRetryAction = async (actionId) => {
    // Get the action details
    const allActions = await offlineQueue.getAllActions();
    const action = allActions.find(a => a.id === actionId);
    if (!action) return;
    
    // Update status to pending and reset retry count
    await offlineQueue.updateAction(actionId, {
      status: 'pending',
      retryCount: 0,
      lastError: null,
      retryDelay: 1000
    });
    
    toast.info(t('toast.action_queued_for_retry'));
    loadStats();
    
    // Trigger sync if online
    if (stats.isOnline) {
      setTimeout(() => offlineQueue.syncAll(), 100);
    }
  };

  const getActionIcon = (type) => {
    switch (type) {
      case ACTION_TYPES.EVENT_RSVP:
      case ACTION_TYPES.TICKET_REGISTER:
        return <CalendarCheck size={14} />;
      case ACTION_TYPES.PROFILE_UPDATE:
        return <User size={14} />;
      case ACTION_TYPES.POST_LIKE:
        return <Heart size={14} />;
      case ACTION_TYPES.CONNECTION_REQUEST:
        return <UserPlus size={14} />;
      default:
        return <Queue size={14} />;
    }
  };

  const getActionLabel = (action) => {
    switch (action.type) {
      case ACTION_TYPES.EVENT_RSVP:
        return 'Event Registration';
      case ACTION_TYPES.TICKET_REGISTER:
        return 'Ticket Purchase';
      case ACTION_TYPES.PROFILE_UPDATE:
        return 'Profile Update';
      case ACTION_TYPES.POST_LIKE:
        return 'Like Post';
      case ACTION_TYPES.CONNECTION_REQUEST:
        return 'Connection Request';
      default:
        return action.metadata?.action || 'Pending Action';
    }
  };

  // Don't show if online and no pending actions
  if (stats.isOnline && stats.pending === 0 && !expanded) {
    return null;
  }

  return (
    <div className="fixed bottom-[calc(5rem+env(safe-area-inset-bottom,0px))] right-4 z-40" data-testid="offline-sync-indicator">
      {/* Collapsed view */}
        <div 
          className={`
            flex items-center gap-2 px-4 py-3 rounded-full shadow-lg cursor-pointer transition-all min-h-[44px]
            ${stats.isOnline 
              ? stats.pending > 0 
                ? 'bg-amber-500 text-white' 
                : 'bg-green-500 text-white'
              : 'bg-slate-700 text-white'
            }
          `}
          onClick={() => setExpanded(!expanded)}
        >
        {stats.isOnline ? (
          stats.syncInProgress ? (
            <ArrowsClockwise size={18} className="animate-spin" />
          ) : stats.pending > 0 ? (
            <CloudArrowUp size={18} />
          ) : (
            <WifiHigh size={18} />
          )
        ) : (
          <WifiSlash size={18} />
        )}
        
        <span className="text-sm font-medium">
          {stats.isOnline 
            ? stats.syncInProgress 
              ? `Syncing ${syncProgress.current}/${syncProgress.total}`
              : stats.pending > 0 
                ? `${stats.pending} pending`
                : 'Online'
            : 'Offline'
          }
        </span>
        
        {stats.pending > 0 && (
          expanded ? <CaretDown size={14} /> : <CaretUp size={14} />
        )}
      </div>

      {/* Expanded view */}
      {expanded && (
        <div className="absolute bottom-full right-0 mb-2 w-80 bg-white rounded-xl shadow-2xl border overflow-hidden">
           {/* Header */}
           <div className="p-3 bg-slate-50 border-b flex items-center justify-between">
             <div className="flex items-center gap-2">
               <Queue size={18} className="text-slate-600" />
               <span className="font-medium text-slate-900">Sync Queue</span>
             </div>
             <div className="flex items-center gap-3 text-sm">
               <span className="font-medium">Priority:</span>
               <span className="px-2 py-1 rounded-full bg-amber-100 text-amber-800">
                 High: {stats.priorityBreakdown?.high || 0}
               </span>
               <span className="px-2 py-1 rounded-full bg-blue-100 text-blue-800">
                 Normal: {stats.priorityBreakdown?.normal || 0}
               </span>
               <span className="px-2 py-1 rounded-full bg-green-100 text-green-800">
                 Low: {stats.priorityBreakdown?.low || 0}
               </span>
             </div>
             <Badge className={stats.isOnline ? 'bg-green-100 text-green-700' : 'bg-slate-100 text-slate-700'}>
               {stats.isOnline ? 'Online' : 'Offline'}
             </Badge>
           </div>

           {/* Sync progress bar */}
           {stats.syncInProgress && syncProgress.total > 0 && (
             <div className="px-3 py-2 bg-blue-50 border-b">
               <div className="flex items-center justify-between text-xs text-blue-700 mb-1">
                 <span>Syncing...</span>
                 <span>{syncProgress.current} / {syncProgress.total}</span>
               </div>
               <div className="w-full bg-blue-200 rounded-full h-2">
                 <div 
                   className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                   style={{ width: `${(syncProgress.current / syncProgress.total) * 100}%` }}
                 />
               </div>
             </div>
           )}

           {/* Actions list */}
           <div className="max-h-60 overflow-y-auto">
             {pendingActions.length === 0 ? (
               <div className="p-4 text-center text-slate-500 text-sm">
                 No pending actions
               </div>
             ) : (
               <div className="divide-y">
                 {pendingActions.map((action) => (
                   <div key={action.id} className="p-3 flex items-center gap-3">
                     <div className={`
                       p-1.5 rounded-full
                       ${action.status === 'pending' ? 'bg-amber-100 text-amber-600' : 
                         action.status === 'completed' ? 'bg-green-100 text-green-600' : 
                         'bg-red-100 text-red-600'}
                     `}>
                       {getActionIcon(action.type)}
                     </div>
                     <div className="flex-1 min-w-0">
                       <p className="text-sm font-medium text-slate-900 truncate">
                         {getActionLabel(action)}
                       </p>
                       <p className="text-xs text-slate-500">
                         {new Date(action.createdAt).toLocaleTimeString()}
                         {action.retryCount > 0 && ` • Retry ${action.retryCount}`}
                         {action.lastError && ` • ${action.lastError.substring(0, 30)}...`}
                       </p>
                     </div>
                     {action.status === 'pending' && (
                       <div className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" />
                     )}
                     {action.status === 'completed' && (
                       <Check size={16} className="text-green-500" />
                     )}
                     {action.status === 'failed' && (
                       <div className="flex items-center gap-1">
                         <X size={16} className="text-red-500" />
                            <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => handleRetryAction(action.id)}
                            className="h-11 w-11 p-0 min-h-[44px]"
                            title="Retry"
                          >
                            <RotateCcw size={18} />
                          </Button>
                       </div>
                     )}
                   </div>
                 ))}
               </div>
             )}
           </div>

           {/* Footer actions */}
           <div className="p-3 bg-slate-50 border-t flex gap-2">
             <Button
               size="sm"
               onClick={handleSync}
               disabled={!stats.isOnline || stats.syncInProgress || stats.pending === 0}
               className="flex-1 bg-[var(--gcn-brand-primary)]"
             >
               {stats.syncInProgress ? (
                 <>
                   <ArrowsClockwise size={14} className="mr-1.5 animate-spin" />
                   Syncing...
                </>
               ) : (
                 <>
                   <CloudArrowUp size={14} className="mr-1.5" />
                   Sync Now
                </>
               )}
             </Button>
             <Button
               size="sm"
               variant="outline"
               onClick={handleClearCompleted}
               className="px-2"
               title={t('offlineSync.clearCompleted')}
             >
               <Trash size={14} />
             </Button>
           </div>
         </div>
       )}
    </div>
  );
};

// Offline action wrapper - shows feedback when action is queued
export const OfflineActionButton = ({ 
  children, 
  onClick, 
  offlineAction, 
  className = '',
  ...props 
}) => {
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [queuing, setQueuing] = useState(false);

  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);
    
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const handleClick = async (e) => {
    if (isOnline) {
      // Online - proceed normally
      if (onClick) onClick(e);
    } else if (offlineAction) {
      // Offline - queue the action
      setQueuing(true);
      try {
        await offlineAction();
        toast.info(t('toast.action_queued_will_sync_when_online'));
      } catch (error) {
        toast.error(t('toast.failed_to_queue_action'));
      } finally {
        setQueuing(false);
      }
    } else {
      toast.warning(t('toast.this_action_requires_an_internet_connection'));
    }
  };

  return (
    <Button
      {...props}
      onClick={handleClick}
      disabled={props.disabled || queuing}
      className={`${className} ${!isOnline && offlineAction ? 'opacity-90' : ''}`}
    >
      {queuing ? (
        <>
          <ArrowsClockwise size={16} className="mr-2 animate-spin" />
          Queuing...
        </>
      ) : (
        <>
          {!isOnline && offlineAction && (
            <WifiSlash size={14} className="mr-1.5 opacity-70" />
          )}
          {children}
        </>
      )}
    </Button>
  );
};

export default OfflineSyncIndicator;
