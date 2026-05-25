import { useState, useEffect, useRef, useCallback } from 'react';

/**
 * Get auth token from cookie (httpOnly cookie set by backend)
 * @returns {string|null}
 */
const getAuthToken = () => {
  // Read from cookie - browser automatically sends cookies to same-origin requests
  const cookies = document.cookie.split(';');
  for (let cookie of cookies) {
    const [name, value] = cookie.trim().split('=');
    if (name === 'gcn_token') {
      return decodeURIComponent(value);
    }
  }
  return null;
};

/**
 * useSSE - Custom hook for Server-Sent Events real-time updates
 * 
 * Uses cookie-based authentication (httpOnly cookie set by backend)
 * instead of localStorage to prevent XSS token theft.
 * 
 * @param {Object} options - Configuration options
 * @param {Function} options.onNewPost - Handler for new posts
 * @param {Function} options.onPostLiked - Handler for likes
 * @param {Function} options.onNewComment - Handler for new comments
 * @param {Function} options.onPostDeleted - Handler for deleted posts
 * @returns {Object} - { connected, connect, disconnect }
 */
export const useSSE = ({ onNewPost, onPostLiked, onNewComment, onPostDeleted }) => {
  const [connected, setConnected] = useState(false);
  const eventSourceRef = useRef(null);
  
  const connect = useCallback(() => {
    if (eventSourceRef.current) return;
    
    // Get token from httpOnly cookie (XSS-safe)
    const token = getAuthToken();
    if (!token) {
      // No token in cookie - user not authenticated
      console.debug('No auth token in cookie, skipping SSE connection');
      return;
    }
    
    try {
      const eventSource = new EventSource(`/api/sse/${token}`);
      
      eventSource.onopen = () => {
        setConnected(true);
      };
      
      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          const { event: eventType, data: eventData } = data;
          
          switch (eventType) {
            case "new_post":
              onNewPost?.(eventData.post);
              break;
            case "post_liked":
              onPostLiked?.(eventData.post_id, eventData.likes, eventData.liked);
              break;
            case "new_comment":
              onNewComment?.(eventData.post_id, eventData.comment);
              break;
            case "post_deleted":
              onPostDeleted?.(eventData.post_id);
              break;
            case "heartbeat":
              break;
            default:
              break;
          }
        } catch (e) {
          console.error("SSE parse error:", e);
        }
      };
      
      eventSource.onerror = () => {
        setConnected(false);
        eventSource.close();
        eventSourceRef.current = null;
        setTimeout(connect, 5000);
      };
      
      eventSourceRef.current = eventSource;
    } catch (e) {
      console.error("SSE connection error:", e);
    }
  }, [onNewPost, onPostLiked, onNewComment, onPostDeleted]);
  
  const disconnect = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
      setConnected(false);
    }
  }, []);
  
  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, []);
  
  return { connected, connect, disconnect };
};

export default useSSE;