/**
 * GCN Real-Time WebSocket Client
 * Enhanced WebSocket hook with auto-reconnect, SSE fallback, and event handling
 * 
 * Features:
 * - Auto-reconnect with exponential backoff (1s, 2s, 4s, 8s, ... up to 30s)
 * - SSE fallback after 3 WebSocket retries
 * - Event handlers for all 7 feature areas
 * - UI state management for components
 * 
 * Author: GCN Development Team
 */

import { useEffect, useRef, useCallback, useState, useMemo } from 'react';
import { getToken } from './utils';
import logger from './logger';

// Configuration
const WS_URL = process.env.REACT_APP_BACKEND_URL?.replace('https://', 'wss://').replace('http://', 'ws://');
const SSE_URL = process.env.REACT_APP_BACKEND_URL + '/api/sse';

// Connection settings
const MAX_WS_RETRIES = 3;
const MAX_RECONNECT_DELAY = 30000;
const HEARTBEAT_INTERVAL = 30000;

// Event types
const EventTypes = {
  // Feed
  FEED_NEW_POST: 'feed:new_post',
  FEED_POST_LIKED: 'feed:post_liked',
  FEED_POST_COMMENTED: 'feed:post_commented',
  
  // Notifications
  NOTIFICATION_NEW: 'notification:new',
  NOTIFICATION_READ: 'notification:read',
  
  // Mission
  MISSION_PROGRESS_UPDATED: 'mission:progress_updated',
  MISSION_MEMBER_JOINED: 'mission:member_joined',
  MISSION_STATUS_CHANGED: 'mission:status_changed',
  
  // Reminder
  REMINDER_STATUS_CHANGED: 'reminder:status_changed',
  REMINDER_EVENT_STARTING: 'reminder:event_starting',
  
  // Event Schedule
  EVENT_SCHEDULE_PUBLISHED: 'event:schedule_published',
  EVENT_SCHEDULE_UPDATED: 'event:schedule_updated',
  EVENT_SESSION_ADDED: 'event:session_added',
  EVENT_SESSION_UPDATED: 'event:session_updated',
  EVENT_SESSION_DELETED: 'event:session_deleted',
  EVENT_ACTIVITY_ADDED: 'event:activity_added',
  EVENT_ACTIVITY_UPDATED: 'event:activity_updated',
  EVENT_ACTIVITY_DELETED: 'event:activity_deleted',
  EVENT_TIMING_ADDED: 'event:timing_added',
  EVENT_TIMING_UPDATED: 'event:timing_updated',
  EVENT_TIMING_DELETED: 'event:timing_deleted',
  
  // Council Room
  COUNCIL_USER_JOINED: 'council:user_joined',
  COUNCIL_USER_LEFT: 'council:user_left',
  COUNCIL_SPEAKING: 'council:speaking',
  
  // Peers
  PEERS_NEW_MATCH: 'peers:new_match',
  
  // Profile
  PROFILE_POINTS_UPDATED: 'profile:points_updated',
  PROFILE_BADGE_UPGRADED: 'profile:badge_upgraded',
};

/**
 * Enhanced useRealtimeWebSocket hook
 * Provides comprehensive real-time functionality for all GCN features
 */
export const useRealtimeWebSocket = (handlers = {}) => {
  const wsRef = useRef(null);
  const eventSourceRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const heartbeatIntervalRef = useRef(null);
  const lostConnectionTimerRef = useRef(null);
  
  const [connectionState, setConnectionState] = useState('disconnected'); // 'connected', 'connecting', 'reconnecting', 'disconnected', 'sse'
  const [wsAttempts, setWsAttempts] = useState(0);
  const [sseAttempts, setSseAttempts] = useState(0);
  const [showReconnectingIndicator, setShowReconnectingIndicator] = useState(false);
  
   // UI State (for components to subscribe to)
   const [uiState, setUiState] = useState({
     // Feed
     newPostsCount: 0,
     latestPost: null,
     
     // Notifications
     unreadCount: 0,
     latestNotification: null,
     notificationJustFlashed: false,
     
     // Mission
     missionProgress: {},
     missionMembers: {},
     missionStatus: {},
     
     // Reminders
     reminderStatus: {},
     eventStarting: null,
     
     // Event Schedule
     scheduleUpdate: null,
     schedulePublished: null,
     sessionChange: null,
     activityChange: null,
     timingChange: null,
     
     // Council
     participantCount: {},
     activeSpeaker: null,
     
     // Peers
     newPeerMatch: null,
     
     // Profile
     pointsUpdate: null,
     badgeUpgrade: null,
   });
  
  const handlersRef = useRef(handlers);
  
  // Update UI state helper
  const updateUiState = useCallback((updates) => {
    setUiState(prev => ({ ...prev, ...updates }));
  }, []);
  
  // Clear reconnect indicator
  const clearReconnectingIndicator = useCallback(() => {
    setShowReconnectingIndicator(false);
    if (lostConnectionTimerRef.current) {
      clearTimeout(lostConnectionTimerRef.current);
      lostConnectionTimerRef.current = null;
    }
  }, []);
  
  // Show reconnecting indicator (after 5 seconds)
  const showReconnecting = useCallback(() => {
    if (!lostConnectionTimerRef.current) {
      lostConnectionTimerRef.current = setTimeout(() => {
        setShowReconnectingIndicator(true);
      }, 5000);
    }
  }, []);
  
  // ============== WEBSOCKET ==============
  
  const connectWebSocket = useCallback(() => {
    const token = getToken();
    if (!token || !WS_URL) {
      logger.ws('No token or WS URL, skipping connection');
      setConnectionState('disconnected');
      return;
    }
    
    if (wsAttempts >= MAX_WS_RETRIES) {
      logger.ws('Max WS retries, falling back to SSE');
      connectSSE();
      return;
    }
    
    setConnectionState('connecting');
    
    const wsUrl = `${WS_URL}/ws/${token}`;
    logger.ws('Connecting to WebSocket:', wsUrl.substring(0, 50) + '...');
    
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;
    
    ws.onopen = () => {
      logger.ws('WebSocket connected');
      setConnectionState('connected');
      setWsAttempts(0);
      clearReconnectingIndicator();
      
      // Send heartbeat
      startHeartbeat();
    };
    
    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        handleMessage(message);
      } catch (e) {
        logger.error('Failed to parse WS message:', e);
      }
    };
    
    ws.onclose = (event) => {
      logger.ws('WebSocket closed:', event.code, event.reason);
      setConnectionState('disconnected');
      wsRef.current = null;
      
      stopHeartbeat();
      
      if (event.code === 4001) {
        // Invalid token - don't reconnect
        return;
      }
      
      showReconnecting();
      
      setWsAttempts(prev => {
        const newAttempts = prev + 1;
        
        // Calculate delay with exponential backoff
        const delay = Math.min(1000 * Math.pow(2, newAttempts - 1), MAX_RECONNECT_DELAY);
        
        if (newAttempts >= MAX_WS_RETRIES) {
          logger.ws('Max retries, switching to SSE');
          connectSSE();
        } else {
          logger.ws(`Reconnecting in ${delay}ms (attempt ${newAttempts}/${MAX_WS_RETRIES})`);
          reconnectTimeoutRef.current = setTimeout(() => {
            connectWebSocket();
          }, delay);
        }
        
        return newAttempts;
      });
    };
    
    ws.onerror = (error) => {
      logger.error('WebSocket error:', error);
    };
  }, [wsAttempts, clearReconnectingIndicator, showReconnecting]);
  
  // ============== SSE FALLBACK ==============
  
  const connectSSE = useCallback(() => {
    const token = getToken();
    if (!token) {
      setConnectionState('disconnected');
      return;
    }
    
    setConnectionState('sse');
    clearReconnectingIndicator();
    
    const eventSource = new EventSource(`${SSE_URL}/sse/${token}`);
    eventSourceRef.current = eventSource;
    
    eventSource.onopen = () => {
      logger.ws('SSE connected');
      setConnectionState('sse');
      setSseAttempts(0);
    };
    
    eventSource.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        handleMessage(message);
      } catch (e) {
        logger.error('Failed to parse SSE message:', e);
      }
    };
    
    eventSource.onerror = (error) => {
      logger.error('SSE error:', error);
      eventSource.close();
      
      setSseAttempts(prev => {
        const newAttempts = prev + 1;
        if (newAttempts >= 3) {
          logger.ws('Max SSE retries, stopping');
          setConnectionState('disconnected');
        } else {
          setTimeout(() => {
            connectSSE();
          }, 5000 * newAttempts);
        }
        return newAttempts;
      });
    };
  }, [clearReconnectingIndicator]);
  
  // ============== MESSAGE HANDLING ==============
  
  const handleMessage = useCallback((message) => {
    logger.ws('Received:', message.event || message.type);
    
    const { event, data, channel } = message;
    
    // Update UI state based on event type
    switch (event) {
      // Feed events
      case EventTypes.FEED_NEW_POST:
        updateUiState({
          newPostsCount: uiState.newPostsCount + 1,
          latestPost: data,
        });
        handlers.onNewFeedPost?.(data);
        break;
        
      case EventTypes.FEED_POST_LIKED:
        handlers.onFeedPostLiked?.(data);
        break;
        
      case EventTypes.FEED_POST_COMMENTED:
        handlers.onFeedPostCommented?.(data);
        break;
        
      // Notification events
      case EventTypes.NOTIFICATION_NEW:
        updateUiState({
          unreadCount: uiState.unreadCount + 1,
          latestNotification: data,
          notificationJustFlashed: true,
        });
        handlers.onNewNotification?.(data);
        
        // Clear flash after animation
        setTimeout(() => {
          updateUiState({ notificationJustFlashed: false });
        }, 2000);
        break;
        
      case EventTypes.NOTIFICATION_READ:
        updateUiState({
          unreadCount: Math.max(0, uiState.unreadCount - 1),
        });
        break;
        
      // Mission events
      case EventTypes.MISSION_PROGRESS_UPDATED:
        updateUiState({
          missionProgress: {
            ...uiState.missionProgress,
            [data.mission_id]: data.progress_percent,
          },
        });
        handlers.onMissionProgressUpdated?.(data);
        break;
        
      case EventTypes.MISSION_MEMBER_JOINED:
        updateUiState({
          missionMembers: {
            ...uiState.missionMembers,
            [data.mission_id]: [
              ...(uiState.missionMembers[data.mission_id] || []),
              data.user,
            ],
          },
        });
        handlers.onMissionMemberJoined?.(data);
        break;
        
      case EventTypes.MISSION_STATUS_CHANGED:
        updateUiState({
          missionStatus: {
            ...uiState.missionStatus,
            [data.mission_id]: data.new_status,
          },
        });
        handlers.onMissionStatusChanged?.(data);
        break;
        
      // Reminder events
      case EventTypes.REMINDER_STATUS_CHANGED:
        updateUiState({
          reminderStatus: {
            ...uiState.reminderStatus,
            [data.reminder_id]: data.new_status,
          },
        });
        handlers.onReminderStatusChanged?.(data);
        break;
        
      case EventTypes.REMINDER_EVENT_STARTING:
        updateUiState({
          eventStarting: data,
        });
        handlers.onEventStarting?.(data);
        break;
      
      // Event Schedule events
      case EventTypes.EVENT_SCHEDULE_PUBLISHED:
        updateUiState({
          schedulePublished: data,
        });
        handlers.onSchedulePublished?.(data);
        break;
      
      case EventTypes.EVENT_SCHEDULE_UPDATED:
        updateUiState({
          scheduleUpdate: data,
        });
        handlers.onScheduleUpdated?.(data);
        break;
      
      case EventTypes.EVENT_SESSION_ADDED:
      case EventTypes.EVENT_SESSION_UPDATED:
      case EventTypes.EVENT_SESSION_DELETED:
        updateUiState({
          sessionChange: {
            event: data.event_id,
            type: event.split(':')[1], // 'session_added', 'session_updated', 'session_deleted'
            data: data,
          },
        });
        handlers.onSessionChange?.(data);
        break;
      
      case EventTypes.EVENT_ACTIVITY_ADDED:
      case EventTypes.EVENT_ACTIVITY_UPDATED:
      case EventTypes.EVENT_ACTIVITY_DELETED:
        updateUiState({
          activityChange: {
            event: data.event_id,
            type: event.split(':')[1], // 'activity_added', 'activity_updated', 'activity_deleted'
            data: data,
          },
        });
        handlers.onActivityChange?.(data);
        break;
      
      case EventTypes.EVENT_TIMING_ADDED:
      case EventTypes.EVENT_TIMING_UPDATED:
      case EventTypes.EVENT_TIMING_DELETED:
        updateUiState({
          timingChange: {
            event: data.event_id,
            type: event.split(':')[1], // 'timing_added', 'timing_updated', 'timing_deleted'
            data: data,
          },
        });
        handlers.onTimingChange?.(data);
        break;
      
      // Council events
      case EventTypes.COUNCIL_USER_JOINED:
        updateUiState({
          participantCount: {
            ...uiState.participantCount,
            [data.room_id]: (uiState.participantCount[data.room_id] || 0) + 1,
          },
        });
        handlers.onCouncilUserJoined?.(data);
        break;
        
      case EventTypes.COUNCIL_USER_LEFT:
        updateUiState({
          participantCount: {
            ...uiState.participantCount,
            [data.room_id]: Math.max(0, (uiState.participantCount[data.room_id] || 1) - 1),
          },
        });
        handlers.onCouncilUserLeft?.(data);
        break;
        
      case EventTypes.COUNCIL_SPEAKING:
        updateUiState({
          activeSpeaker: data.is_speaking ? data.user : null,
        });
        handlers.onCouncilSpeaking?.(data);
        break;
        
      // Peer events
      case EventTypes.PEERS_NEW_MATCH:
        updateUiState({
          newPeerMatch: data,
        });
        handlers.onNewPeerMatch?.(data);
        break;
        
      // Profile events
      case EventTypes.PROFILE_POINTS_UPDATED:
        updateUiState({
          pointsUpdate: data,
        });
        handlers.onPointsUpdated?.(data);
        break;
        
      case EventTypes.PROFILE_BADGE_UPGRADED:
        updateUiState({
          badgeUpgrade: data,
        });
        handlers.onBadgeUpgraded?.(data);
        break;
        
      default:
        logger.ws('Unknown event:', event);
    }
  }, [handlers, uiState, updateUiState]);
  
  // ============== HEARTBEAT ==============
  
  const startHeartbeat = useCallback(() => {
    if (heartbeatIntervalRef.current) return;
    
    heartbeatIntervalRef.current = setInterval(() => {
      send({ action: 'heartbeat' });
    }, HEARTBEAT_INTERVAL);
  }, []);
  
  const stopHeartbeat = useCallback(() => {
    if (heartbeatIntervalRef.current) {
      clearInterval(heartbeatIntervalRef.current);
      heartbeatIntervalRef.current = null;
    }
  }, []);
  
  // ============== PUBLIC API ==============
  
  const send = useCallback((data) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
      return true;
    }
    return false;
  }, []);
  
  const subscribe = useCallback((channel) => {
    send({ action: 'subscribe', channel });
  }, [send]);
  
  const unsubscribe = useCallback((channel) => {
    send({ action: 'unsubscribe', channel });
  }, [send]);
  
  const disconnect = useCallback(() => {
    clearTimeout(reconnectTimeoutRef.current);
    clearTimeout(lostConnectionTimerRef.current);
    stopHeartbeat();
    
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    
    setConnectionState('disconnected');
  }, [stopHeartbeat]);
  
  const reconnect = useCallback(() => {
    disconnect();
    setWsAttempts(0);
    setSseAttempts(0);
    connectWebSocket();
  }, [disconnect, connectWebSocket]);
  
  // Load new posts (clear counter)
  const loadNewPosts = useCallback(() => {
    updateUiState({ newPostsCount: 0, latestPost: null });
  }, [updateUiState]);
  
  // ============== LIFECYCLE ==============
  
  useEffect(() => {
    handlersRef.current = handlers;
  }, [handlers]);
  
  useEffect(() => {
    // Start connection on mount
    connectWebSocket();
    
    return () => {
      disconnect();
    };
  }, []); // Only run once
  
  // Return public API
  return {
    // Connection state
    isConnected: connectionState === 'connected' || connectionState === 'sse',
    connectionState, // 'connected', 'connecting', 'reconnecting', 'disconnected', 'sse'
    showReconnectingIndicator,
    
    // UI State
    uiState,
    
    // Actions
    send,
    subscribe,
    unsubscribe,
    disconnect,
    reconnect,
    loadNewPosts,
    
    // Event types reference
    EventTypes,
  };
};

/**
 * Hook for subscribing to specific channels
 */
export const useChannelSubscription = (channel, isConnected) => {
  const subscribe = useCallback(() => {
    if (!isConnected || !channel) return;
    
    // This would be called by the parent hook
  }, [channel, isConnected]);
  
  return { subscribe };
};

/**
 * Hook for feed real-time updates
 */
export const useFeedRealtime = (uiState, loadNewPosts) => {
  return {
    hasNewPosts: uiState.newPostsCount > 0,
    newPostsCount: uiState.newPostsCount,
    latestPost: uiState.latestPost,
    loadNewPosts,
  };
};

/**
 * Hook for notification bell
 */
export const useNotificationsRealtime = (uiState) => {
  const clearFlash = useCallback(() => {
    // This is handled automatically after animation
  }, []);
  
  return {
    unreadCount: uiState.unreadCount,
    latestNotification: uiState.latestNotification,
    justFlashed: uiState.notificationJustFlashed,
  };
};

/**
 * Hook for mission updates
 */
export const useMissionRealtime = (missionId, uiState) => {
  const progress = uiState.missionProgress[missionId];
  const members = uiState.missionMembers[missionId];
  const status = uiState.missionStatus[missionId];
  
  return {
    progress,
    members,
    status,
  };
};

/**
 * Hook for council room presence
 */
export const useCouncilPresence = (roomId, uiState) => {
  return {
    participantCount: uiState.participantCount[roomId] || 0,
    activeSpeaker: uiState.activeSpeaker,
  };
};

/**
 * Hook for peer matches
 */
export const usePeerMatchesRealtime = () => {
  // This would integrate with the peer suggestions component
  return {};
};

/**
 * Hook for profile points
 */
export const useProfilePointsRealtime = () => {
  // This would integrate with the profile card component
  return {};
};

export default useRealtimeWebSocket;