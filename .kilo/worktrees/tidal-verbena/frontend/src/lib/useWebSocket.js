import { useEffect, useRef, useCallback, useState } from 'react';
import api from './api';
import logger from './logger';

const WS_URL = process.env.REACT_APP_BACKEND_URL?.replace('https://', 'wss://').replace('http://', 'ws://');

// Configuration for hybrid approach
const WS_CONNECT_TIMEOUT = 5000; // 5 seconds to establish connection
const POLLING_INTERVAL = 5000; // 5 seconds polling fallback
const MAX_WS_RETRIES = 1; // Quick fallback to polling in environments without WS support

export const useWebSocket = (onMessage) => {
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const pollingIntervalRef = useRef(null);
  const connectTimeoutRef = useRef(null);
  const onMessageRef = useRef(onMessage);
  const wsAttemptsRef = useRef(0);
  
  const [isConnected, setIsConnected] = useState(false);
  const [connectionMode, setConnectionMode] = useState('disconnected');

  // Keep onMessage ref current without causing reconnects
  useEffect(() => {
    onMessageRef.current = onMessage;
  }, [onMessage]);

  // Polling fallback for notifications
  const startPolling = useCallback(() => {
    if (pollingIntervalRef.current) return;
    
    logger.ws('Starting polling fallback');
    setConnectionMode('polling');
    setIsConnected(true);
    
    const poll = async () => {
      try {
        const response = await api.get('/notifications', { params: { limit: 10 } });
        if (response.data && onMessageRef.current) {
          const notifications = response.data.notifications || response.data;
          if (Array.isArray(notifications)) {
            const unreadNotifications = notifications.filter(n => !n.is_read && !n.read);
            unreadNotifications.forEach(notification => {
              onMessageRef.current({
                type: 'notification',
                data: notification
              });
            });
          }
        }
      } catch (error) {
        logger.ws('Polling error:', error.message);
      }
    };
    
    poll();
    pollingIntervalRef.current = setInterval(poll, POLLING_INTERVAL);
  }, []);

  const stopPolling = useCallback(() => {
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
      pollingIntervalRef.current = null;
    }
  }, []);

  const connect = useCallback(() => {
    if (!WS_URL) {
      logger.ws('No WebSocket URL configured');
      setConnectionMode('disconnected');
      return;
    }

    if (wsAttemptsRef.current >= MAX_WS_RETRIES) {
      logger.ws('Max retries exceeded, falling back to polling');
      startPolling();
      return;
    }

    if (wsRef.current) {
      wsRef.current.close();
    }

    setConnectionMode('connecting');

    const wsUrl = `${WS_URL}/api/ws`;
    logger.ws('Connecting to', wsUrl);
    
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    connectTimeoutRef.current = setTimeout(() => {
      if (ws.readyState !== WebSocket.OPEN) {
        logger.ws('Connection timeout, trying again...');
        ws.close();
        wsAttemptsRef.current += 1;
      }
    }, WS_CONNECT_TIMEOUT);

    ws.onopen = () => {
      logger.ws('Connected');
      clearTimeout(connectTimeoutRef.current);
      setIsConnected(true);
      setConnectionMode('websocket');
      wsAttemptsRef.current = 0;
      stopPolling();
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        logger.ws('Received', data.type);
        if (onMessageRef.current) {
          onMessageRef.current(data);
        }
      } catch (e) {
        logger.error('WebSocket: Failed to parse message', e);
      }
    };

    ws.onclose = (event) => {
      logger.ws('Disconnected', event.code, event.reason);
      clearTimeout(connectTimeoutRef.current);
      setIsConnected(false);
      wsRef.current = null;

      if (event.code === 4001) {
        setConnectionMode('disconnected');
        return;
      }

      wsAttemptsRef.current += 1;
      if (wsAttemptsRef.current >= MAX_WS_RETRIES) {
        startPolling();
      } else {
        const delay = Math.min(1000 * Math.pow(2, wsAttemptsRef.current), 10000);
        logger.ws(`Reconnecting in ${delay}ms (attempt ${wsAttemptsRef.current + 1}/${MAX_WS_RETRIES})`);
        reconnectTimeoutRef.current = setTimeout(() => {
          connect();
        }, delay);
      }
    };

    ws.onerror = (error) => {
      logger.ws('Connection error:', error);
    };
  }, [startPolling, stopPolling]);

  const disconnect = useCallback(() => {
    clearTimeout(reconnectTimeoutRef.current);
    clearTimeout(connectTimeoutRef.current);
    if (wsRef.current) {
      wsRef.current.close();
    }
    stopPolling();
    wsAttemptsRef.current = 0;
    setIsConnected(false);
    setConnectionMode('disconnected');
  }, [stopPolling]);

  const sendMessage = useCallback((message) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
      return true;
    }
    return false;
  }, []);

  // Do NOT auto-connect on mount — WebSocketContext controls when to connect
  // based on isLoggedIn state

  // Room subscription stubs (handled server-side via membership)
  const subscribeWarRoom = useCallback(() => {}, []);
  const unsubscribeWarRoom = useCallback(() => {}, []);
  const subscribeSolution = useCallback(() => {}, []);
  const unsubscribeSolution = useCallback(() => {}, []);
  const subscribeVrRoom = useCallback(() => {}, []);
  const unsubscribeVrRoom = useCallback(() => {}, []);

  return {
    isConnected,
    connectionMode,
    sendMessage,
    disconnect,
    connect,
    subscribeWarRoom,
    unsubscribeWarRoom,
    subscribeSolution,
    unsubscribeSolution,
    subscribeVrRoom,
    unsubscribeVrRoom,
  };
};
