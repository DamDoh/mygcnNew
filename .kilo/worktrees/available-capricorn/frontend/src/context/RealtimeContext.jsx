/**
 * GCN Real-Time Context
 * React context for real-time WebSocket functionality
 * Provides global access to real-time state and event handlers
 * 
 * Author: GCN Development Team
 */

import React, { createContext, useContext, useEffect, useMemo } from 'react';
import { useRealtimeWebSocket } from '../lib/useRealtimeWebSocket';

// Create context
const RealtimeContext = createContext(null);

/**
 * RealtimeProvider component
 * Wraps the application to provide real-time functionality
 */
export const RealtimeProvider = ({ children, userId }) => {
  // Define event handlers
  const handlers = useMemo(() => ({
    // Feed handlers
    onNewFeedPost: (data) => {
      console.log('[Realtime] New feed post:', data.post_id);
    },
    
    onFeedPostLiked: (data) => {
      console.log('[Realtime] Post liked:', data.post_id);
    },
    
    onFeedPostCommented: (data) => {
      console.log('[Realtime] Post commented:', data.post_id);
    },
    
    // Notification handlers
    onNewNotification: (data) => {
      console.log('[Realtime] New notification:', data.id);
    },
    
    // Mission handlers
    onMissionProgressUpdated: (data) => {
      console.log('[Realtime] Mission progress:', data.mission_id, data.progress_percent);
    },
    
    onMissionMemberJoined: (data) => {
      console.log('[Realtime] Mission member joined:', data.mission_id, data.user.name);
    },
    
    onMissionStatusChanged: (data) => {
      console.log('[Realtime] Mission status:', data.mission_id, data.new_status);
    },
    
    // Reminder handlers
    onReminderStatusChanged: (data) => {
      console.log('[Realtime] Reminder status:', data.reminder_id, data.new_status);
    },
    
    onEventStarting: (data) => {
      console.log('[Realtime] Event starting:', data.event_title);
    },
    
    // Council handlers
    onCouncilUserJoined: (data) => {
      console.log('[Realtime] Council user joined:', data.room_id, data.user.name);
    },
    
    onCouncilUserLeft: (data) => {
      console.log('[Realtime] Council user left:', data.room_id);
    },
    
    onCouncilSpeaking: (data) => {
      console.log('[Realtime] Council speaking:', data.user.name, data.is_speaking);
    },
    
    // Peer handlers
    onNewPeerMatch: (data) => {
      console.log('[Realtime] New peer match:', data.matched_user.name);
    },
    
    // Profile handlers
    onPointsUpdated: (data) => {
      console.log('[Realtime] Points updated:', data.points_earned, data.total_points);
    },
    
    onBadgeUpgraded: (data) => {
      console.log('[Realtime] Badge upgraded:', data.badge_name, data.badge_level);
    },
  }), []);
  
  // Initialize WebSocket
  const realtime = useRealtimeWebSocket(handlers);
  
  // Provide context value
  const value = useMemo(() => ({
    ...realtime,
    // Convenience methods
    subscribe: realtime.subscribe,
    unsubscribe: realtime.unsubscribe,
  }), [realtime]);
  
  return (
    <RealtimeContext.Provider value={value}>
      {children}
    </RealtimeContext.Provider>
  );
};

/**
 * Hook to access real-time context
 */
export const useRealtime = () => {
  const context = useContext(RealtimeContext);
  
  if (!context) {
    // Return mock for backwards compatibility
    return {
      isConnected: false,
      connectionState: 'disconnected',
      showReconnectingIndicator: false,
      uiState: {},
      send: () => false,
      subscribe: () => {},
      unsubscribe: () => {},
    };
  }
  
  return context;
};

/**
 * Hook for feed real-time updates
 */
export const useFeedRealtime = () => {
  const { uiState, loadNewPosts } = useRealtime();
  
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
export const useNotificationsRealtime = () => {
  const { uiState } = useRealtime();
  
  return {
    unreadCount: uiState.unreadCount,
    latestNotification: uiState.latestNotification,
    justFlashed: uiState.notificationJustFlashed,
  };
};

/**
 * Hook for mission updates
 */
export const useMissionRealtime = (missionId) => {
  const { uiState } = useRealtime();
  
  if (!missionId) {
    return {
      progress: null,
      members: [],
      status: null,
    };
  }
  
  return {
    progress: uiState.missionProgress[missionId],
    members: uiState.missionMembers[missionId] || [],
    status: uiState.missionStatus[missionId],
  };
};

/**
 * Hook for council room presence
 */
export const useCouncilPresence = (roomId) => {
  const { uiState } = useRealtime();
  
  if (!roomId) {
    return {
      participantCount: 0,
      activeSpeaker: null,
    };
  }
  
  return {
    participantCount: uiState.participantCount[roomId] || 0,
    activeSpeaker: uiState.activeSpeaker,
  };
};

/**
 * Hook for peer matches
 */
export const usePeerMatchesRealtime = () => {
  const { uiState } = useRealtime();
  
  return {
    newPeerMatch: uiState.newPeerMatch,
  };
};

/**
 * Hook for profile points
 */
export const useProfilePointsRealtime = () => {
  const { uiState } = useRealtime();
  
  return {
    pointsUpdate: uiState.pointsUpdate,
    badgeUpgrade: uiState.badgeUpgrade,
  };
};

export default RealtimeProvider;