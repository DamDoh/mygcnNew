import React, { createContext, useContext, useCallback, useEffect, useState } from 'react';
import { useAuth } from './AuthContext';
import { useWebSocket } from '../lib/useWebSocket';
import { toast } from 'sonner';
import logger from '../lib/logger';

const WebSocketContext = createContext(null);

export const useRealTime = () => {
  const context = useContext(WebSocketContext);
  if (!context) {
    throw new Error('useRealTime must be used within a WebSocketProvider');
  }
  return context;
};

export const WebSocketProvider = ({ children }) => {
  const { isLoggedIn } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [seenNotificationIds, setSeenNotificationIds] = useState(new Set());

  const handleMessage = useCallback((data) => {
    switch (data.type) {
      case 'notification':
        // Prevent duplicate notifications (important for polling mode)
        setSeenNotificationIds(prevSeen => {
          if (data.data?.id && prevSeen.has(data.data.id)) {
            return prevSeen;
          }
          
          // Add to notifications list
          setNotifications(prev => [data.data, ...prev].slice(0, 20));
          setUnreadCount(prev => prev + 1);
          
          // Show toast notification
          toast(data.data.title, {
            description: data.data.message,
            action: data.data.link ? {
              label: 'View',
              onClick: () => window.location.href = data.data.link
            } : undefined
          });
          
          // Add to seen IDs
          if (data.data?.id) {
            return new Set([...prevSeen, data.data.id]);
          }
          return prevSeen;
        });
        break;
      
      case 'war_room_message':
        // Dispatch custom event for war room components to listen
        window.dispatchEvent(new CustomEvent('ws:war_room_message', { 
          detail: data 
        }));
        break;
      
      case 'consensus_update':
        // Dispatch custom event for solution components to listen
        window.dispatchEvent(new CustomEvent('ws:consensus_update', { 
          detail: data 
        }));
        break;
      
      case 'vr_room_event':
        // Dispatch custom event for VR room components to listen
        window.dispatchEvent(new CustomEvent('ws:vr_room_event', { 
          detail: data 
        }));
        break;
      
      case 'pong':
        // Keep-alive response, ignore
        break;
      
      // New real-time event types
      case 'feed:new_post':
        window.dispatchEvent(new CustomEvent('ws:feed:new_post', { 
          detail: data 
        }));
        break;
      
      case 'notification:new':
        // Handle new notification - prevent duplicates
        if (data.data?.id && !prevSeen.has(data.data.id)) {
          setNotifications(prev => [data.data, ...prev].slice(0, 20));
          setUnreadCount(prev => prev + 1);
          toast(data.data.title, {
            description: data.data.message,
            action: data.data.link ? {
              label: 'View',
              onClick: () => window.location.href = data.data.link
            } : undefined
          });
          if (data.data?.id) {
            setSeenNotificationIds(new Set([...prevSeen, data.data.id]));
          }
        }
        break;
      
      case 'mission:progress_updated':
        window.dispatchEvent(new CustomEvent('ws:mission:progress_updated', { 
          detail: data 
        }));
        break;
      
      case 'mission:member_joined':
        window.dispatchEvent(new CustomEvent('ws:mission:member_joined', { 
          detail: data 
        }));
        break;
      
      case 'mission:status_changed':
        window.dispatchEvent(new CustomEvent('ws:mission:status_changed', { 
          detail: data 
        }));
        break;
      
      case 'reminder:status_changed':
        window.dispatchEvent(new CustomEvent('ws:reminder:status_changed', { 
          detail: data 
        }));
        break;
      
      case 'reminder:event_starting':
        window.dispatchEvent(new CustomEvent('ws:reminder:event_starting', { 
          detail: data 
        }));
        break;
      
      case 'council:user_joined':
        window.dispatchEvent(new CustomEvent('ws:council:user_joined', { 
          detail: data 
        }));
        break;
      
      case 'council:user_left':
        window.dispatchEvent(new CustomEvent('ws:council:user_left', { 
          detail: data 
        }));
        break;
      
      case 'council:speaking':
        window.dispatchEvent(new CustomEvent('ws:council:speaking', { 
          detail: data 
        }));
        break;
      
      case 'peers:new_match':
        window.dispatchEvent(new CustomEvent('ws:peers:new_match', { 
          detail: data 
        }));
        break;
      
      case 'profile:points_updated':
        window.dispatchEvent(new CustomEvent('ws:profile:points_updated', { 
          detail: data 
        }));
        break;
      
      case 'profile:badge_upgraded':
        window.dispatchEvent(new CustomEvent('ws:profile:badge_upgraded', { 
          detail: data 
        }));
        break;
      
      case 'subscribed':
      case 'unsubscribed':
        logger.realtime(`${data.type} to ${data.channel}:${data.id}`);
        break;
      
      default:
        logger.realtime('Unknown message type', data.type);
    }
  }, []);

  const ws = useWebSocket(isLoggedIn ? handleMessage : null);

  // Reset when logged out
  useEffect(() => {
    if (!isLoggedIn) {
      setNotifications([]);
      setUnreadCount(0);
      setSeenNotificationIds(new Set());
      ws.disconnect();
    } else {
      ws.connect();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isLoggedIn]); // ws.disconnect and ws.connect are stable refs

  // Get connection status text for UI
  const getConnectionStatus = () => {
    switch (ws.connectionMode) {
      case 'websocket':
        return { label: 'Live', color: 'text-green-500', isLive: true };
      case 'polling':
        return { label: 'Connected', color: 'text-green-400', isLive: true };
      case 'connecting':
        return { label: 'Connecting...', color: 'text-yellow-500', isLive: false };
      default:
        return { label: 'Offline', color: 'text-gray-500', isLive: false };
    }
  };

   const value = {
     isConnected: ws.isConnected,
     connectionMode: ws.connectionMode,
     connectionStatus: getConnectionStatus(),
     notifications,
     unreadCount,
     setUnreadCount,
     subscribeWarRoom: ws.subscribeWarRoom,
     unsubscribeWarRoom: ws.unsubscribeWarRoom,
     subscribeSolution: ws.subscribeSolution,
     unsubscribeSolution: ws.unsubscribeSolution,
     subscribeVRRoom: ws.subscribeVRRoom,
     unsubscribeVRRoom: ws.unsubscribeVRRoom,
     sendTypingIndicator: ws.sendTypingIndicator,
     sendMessage: ws.sendMessage,
   };

  return (
    <WebSocketContext.Provider value={value}>
      {children}
    </WebSocketContext.Provider>
  );
};

export default WebSocketProvider;
