import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useAuth } from '../../context/AuthContext';
import { messagesAPI } from '../../lib/api';
import { getWebSocketUrl } from '../../lib/utils';
import ConversationList from './ConversationList';
import ConversationView from './ConversationView';
import EmptyConversation from './EmptyConversation';
import styles from './MessagesPage.module.css';

const MessagesPage = () => {
  const { user } = useAuth();
  const [conversations, setConversations] = useState([]);
  const [activeConversation, setActiveConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [error, setError] = useState(null);
  const [unreadCount, setUnreadCount] = useState(0);
  const [searchQuery, setSearchQuery] = useState('');
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  
  const messagesEndRef = useRef(null);
  const ws = useRef(null);

  const fetchConversations = useCallback(async () => {
    try {
      if (!refreshing) {
        setLoading(true);
      }
      const response = await messagesAPI.getConversations({ 
        limit: 50,
        search: searchQuery 
      });
      setConversations(response.data || []);
      setUnreadCount(response.unread_count || 0);
    } catch (err) {
      setError(err.message || 'Failed to load conversations');
    } finally {
      if (!refreshing) {
        setLoading(false);
      }
      setRefreshing(false);
    }
  }, [searchQuery, refreshing]);

  const handleRefresh = useCallback(() => {
    setRefreshing(true);
    fetchConversations();
  }, [fetchConversations]);

  const fetchMessages = useCallback(async (userId, pageNum = 1, append = false) => {
    if (!userId) return;
    
    try {
      if (pageNum === 1) {
        setLoadingMessages(true);
      } else {
        setLoadingMore(true);
      }
      
      const response = await messagesAPI.getConversation(userId, {
        limit: 50,
        page: pageNum,
      });
      
      if (append) {
        setMessages(prev => [...response.messages || [], ...prev]);
      } else {
        setMessages(response.messages || []);
      }
      
      setHasMore(response.has_more || false);
      
      await messagesAPI.markRead([], userId);
      
      const countResponse = await messagesAPI.getUnreadCount();
      setUnreadCount(countResponse.count || 0);
    } catch (err) {
      console.error('Failed to load messages:', err);
    } finally {
      setLoadingMessages(false);
      setLoadingMore(false);
    }
  }, []);

  const initWebSocket = useCallback(() => {
    if (!user?.id) return;
    
    const wsUrl = getWebSocketUrl();
    if (!wsUrl) {
      console.warn('REACT_APP_BACKEND_URL missing — skipping messages WebSocket');
      return;
    }
    ws.current = new WebSocket(`${wsUrl}/ws/messages/${user.id}`);
    
    ws.current.onopen = () => {
      console.log('Messages WebSocket connected');
    };
    
    ws.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        if (data.type === 'new_message') {
          const newMessage = data.message;
          
          if (activeConversation && 
              (newMessage.sender_id === activeConversation.id || 
               newMessage.recipient_id === activeConversation.id)) {
            setMessages(prev => [...prev, newMessage]);
          }
          
          setConversations(prev => {
            const existing = prev.find(c => c.id === newMessage.sender_id || c.id === newMessage.recipient_id);
            if (existing) {
              return prev.map(c => 
                c.id === newMessage.sender_id || c.id === newMessage.recipient_id
                  ? { 
                      ...c, 
                      last_message: newMessage.content,
                      last_message_time: newMessage.created_at,
                      unread: c.id !== user.id ? c.unread + 1 : c.unread
                    }
                  : c
              );
            } else {
              fetchConversations();
              return prev;
            }
          });
          
          setUnreadCount(prev => prev + 1);
        }
      } catch (err) {
        console.error('WebSocket message error:', err);
      }
    };
    
    ws.current.onclose = () => {
      console.log('Messages WebSocket disconnected, reconnecting...');
      setTimeout(initWebSocket, 3000);
    };
    
    ws.current.onerror = (err) => {
      console.error('WebSocket error:', err);
    };
  }, [user?.id, activeConversation, fetchConversations]);

  useEffect(() => {
    fetchConversations();
  }, [fetchConversations]);

  useEffect(() => {
    initWebSocket();
    
    return () => {
      if (ws.current) {
        ws.current.close();
      }
    };
  }, [initWebSocket]);

  useEffect(() => {
    if (activeConversation) {
      fetchMessages(activeConversation.id);
    }
  }, [activeConversation, fetchMessages]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSelectConversation = (conversation) => {
    setActiveConversation(conversation);
    setPage(1);
  };

  const handleSendMessage = async (content, mediaUrls = []) => {
    if (!activeConversation || !content.trim()) return;
    
    try {
      const response = await messagesAPI.send(
        activeConversation.id,
        content.trim(),
        mediaUrls
      );
      
      if (response.message) {
        setMessages(prev => [...prev, response.message]);
      }
    } catch (err) {
      setError(err.message || 'Failed to send message');
    }
  };

  const handleLoadMore = useCallback(async () => {
    if (!activeConversation || loadingMore || !hasMore) return;
    
    const nextPage = page + 1;
    setPage(nextPage);
    await fetchMessages(activeConversation.id, nextPage, true);
  }, [activeConversation, page, loadingMore, hasMore, fetchMessages]);

  const handleSearch = useCallback((query) => {
    setSearchQuery(query);
    setActiveConversation(null);
    setMessages([]);
  }, []);

  const handleDeleteMessage = useCallback(async (messageId) => {
    try {
      await messagesAPI.delete(messageId);
      setMessages(prev => prev.filter(m => m.id !== messageId));
    } catch (err) {
      setError(err.message || 'Failed to delete message');
    }
  }, []);

  if (loading && !conversations.length) {
    return <div className={styles.loading}>Loading conversations...</div>;
  }

  if (error && !conversations.length) {
    return <div className={styles.error}>{error}</div>;
  }

  return (
    <div className={styles.container}>
      <div className={styles.sidebar}>
        <div className={styles.sidebarHeader}>
          <h2>Messages</h2>
          <div className={styles.searchBox}>
            <input
              type="text"
              placeholder="Search conversations..."
              value={searchQuery}
              onChange={(e) => handleSearch(e.target.value)}
              className={styles.searchInput}
            />
          </div>
        </div>
        
        <ConversationList
          conversations={conversations}
          activeConversation={activeConversation}
          onSelect={handleSelectConversation}
          currentUserId={user?.id}
          unreadCount={unreadCount}
          refreshing={refreshing}
          onRefresh={handleRefresh}
        />
      </div>

      <div className={styles.chatArea}>
        {activeConversation ? (
          <ConversationView
            conversation={activeConversation}
            messages={messages}
            currentUserId={user?.id}
            loading={loadingMessages}
            loadingMore={loadingMore}
            hasMore={hasMore}
            onSendMessage={handleSendMessage}
            onDeleteMessage={handleDeleteMessage}
            onLoadMore={handleLoadMore}
            messagesEndRef={messagesEndRef}
          />
        ) : (
          <EmptyConversation />
        )}
      </div>
    </div>
  );
};

export default MessagesPage;
