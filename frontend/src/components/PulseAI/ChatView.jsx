import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Bot, User, Loader2, Send, Mic, MicOff, RefreshCw, ThumbsUp, ThumbsDown } from 'lucide-react';
import { toast } from '../../components/ui/sonner';
import { ChatInput } from './ChatInput';

export function ChatView({ userId, isStreaming, setIsStreaming, sendWsMessage }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [context, setContext] = useState(null);
  const messagesEndRef = useRef(null);

  // Load conversation history on mount
  useEffect(() => {
    loadHistory();
  }, [userId]);

  const loadHistory = async () => {
    try {
      const resp = await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/pulse/chat/history`, {
        credentials: 'include'
      });
      if (resp.ok) {
        const data = await resp.json();
        setMessages(data.conversation || []);
      }
    } catch (err) {
      console.error('Failed to load chat history:', err);
    }
  };

  const sendMessage = useCallback(async () => {
    const trimmed = input.trim();
    if (!trimmed || !userId) return;

    const userMsg = { role: 'user', content: trimmed, timestamp: new Date().toISOString() };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);
    setIsStreaming(true);

    try {
      const resp = await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/pulse/chat`, {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: trimmed,
          history: messages,
        }),
      });

      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }

      const data = await resp.json();

      if (data.success) {
        const aiMsg = {
          role: 'assistant',
          content: data.data.response,
          timestamp: new Date().toISOString(),
          intent: data.data.intent,
          draftContent: data.data.draft_content,
          requiresAction: data.data.requires_user_action,
          suggestedActions: data.data.suggested_actions,
        };
        setMessages(prev => [...prev, aiMsg]);
        setContext(data.data.context);

        // Save to conversation history
        try {
          await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/pulse/chat/history`, {
            method: 'POST',
            credentials: 'include',
            headers: {
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({
              user_id: userId,
              user_message: trimmed,
              ai_response: data.data.response,
              intent: data.data.intent,
            }),
          });
        } catch (e) {
          // Non-critical, just log
          console.warn('Failed to save chat history:', e);
        }

        // Show notification for actionable items
        if (data.data.suggested_actions && data.data.suggested_actions.length > 0) {
          toast.info('Pulse AI has suggested actions for you');
        }
      }
    } catch (err) {
      console.error('Chat error:', err);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date().toISOString(),
        error: true,
      }]);
    } finally {
      setIsLoading(false);
      setIsStreaming(false);
    }
  }, [input, userId, messages]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const handleQuickAction = async (action) => {
    if (action.type === 'COPY_TO_CLIPBOARD') {
      try {
        const lastMsg = messages[messages.length - 1];
        if (lastMsg && lastMsg.role === 'assistant') {
          await navigator.clipboard.writeText(lastMsg.content);
          toast.success('Copied to clipboard');
        }
      } catch (err) {
        toast.error('Failed to copy');
      }
    }
  };

  const sendFeedback = async (responseId, rating) => {
    try {
      await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/pulse/feedback`, {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ response_id: responseId, rating })
      });
      toast.success('Feedback recorded');
    } catch (e) {
      toast.error('Failed to send feedback');
    }
  };

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  return (
    <div className="flex flex-col h-full">
      {/* Quick context bar */}
      {context && (
        <div className="px-3 py-1.5 bg-violet-50 dark:bg-violet-900/20 text-xs text-violet-700 dark:text-violet-300 border-b border-violet-100 dark:border-violet-800">
          <span className="font-medium">Context:</span> {context.profile?.full_name}, {context.profile?.sector} sector
          {context.council_rooms?.active_rooms?.length > 0 && `, ${context.council_rooms.active_rooms.length} active rooms`}
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-gray-400 dark:text-gray-500 space-y-2">
            <Bot className="w-12 h-12 opacity-50" />
            <p className="text-sm">Ask Pulse AI anything about your GCN world</p>
            <div className="flex gap-2 mt-2 text-xs">
              <button className="px-3 py-1 bg-violet-100 dark:bg-violet-800 text-violet-700 dark:text-violet-300 rounded-full hover:bg-violet-200 dark:hover:bg-violet-700 transition-colors">
                What's my briefing?
              </button>
              <button className="px-3 py-1 bg-blue-100 dark:bg-blue-800 text-blue-700 dark:text-blue-300 rounded-full hover:bg-blue-200 dark:hover:bg-blue-700 transition-colors">
                Help me draft a post
              </button>
              <button className="px-3 py-1 bg-amber-100 dark:bg-amber-800 text-amber-700 dark:text-amber-300 rounded-full hover:bg-amber-200 dark:hover:bg-amber-700 transition-colors">
                Find collaborators for my solution
              </button>
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div
            key={i}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[85%] rounded-lg px-3 py-2 text-sm ${
                msg.role === 'user'
                  ? 'bg-violet-600 text-white'
                  : 'bg-gray-100 dark:bg-gray-800 text-gray-900 dark:text-gray-100'
              } ${msg.error ? 'border border-red-200 dark:border-red-800' : ''}`}
            >
              <div className="flex items-start gap-2">
                {msg.role === 'assistant' && (
                  <Bot className="w-4 h-4 mt-1 flex-shrink-0 text-violet-500 opacity-60" />
                )}
                <div>
                  <div className="whitespace-pre-wrap">{msg.content}</div>
                  {msg.draftContent && (
                    <div className="mt-1 p-2 bg-yellow-50 dark:bg-yellow-900/30 rounded border border-yellow-200 dark:border-yellow-800 text-xs">
                      <span className="font-medium text-yellow-700 dark:text-yellow-400">
                        📝 DRAFT — review before sending:
                      </span>
                      <p className="mt-1">{msg.draftContent}</p>
                    </div>
                  )}
                   {msg.suggestedActions && msg.suggestedActions.length > 0 && (
                     <div className="mt-1 flex flex-wrap gap-1">
                       {msg.suggestedActions.map((action, j) => (
                         <button
                           key={j}
                           onClick={() => handleQuickAction(action)}
                           className="px-2 py-0.5 bg-violet-100 dark:bg-violet-800 text-violet-700 dark:text-violet-300 rounded-full text-xs font-medium hover:bg-violet-200 dark:hover:bg-violet-700 transition-colors"
                         >
                           {action.label}
                         </button>
                       ))}
                     </div>
                   )}
                   {msg.role === 'assistant' && (
                     <div className="flex items-center gap-2 mt-2 text-gray-500">
                       <button onClick={() => sendFeedback(msg.timestamp, 'like')} className="hover:text-green-600 transition" title="Good response">
                         <ThumbsUp className="w-4 h-4" />
                       </button>
                       <button onClick={() => sendFeedback(msg.timestamp, 'dislike')} className="hover:text-red-600 transition" title="Poor response">
                         <ThumbsDown className="w-4 h-4" />
                       </button>
                     </div>
                   )}
                 </div>
                {msg.role === 'user' && (
                  <User className="w-4 h-4 mt-1 flex-shrink-0 text-blue-400" />
                )}
              </div>
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex items-start gap-2">
            <Bot className="w-4 h-4 mt-2 flex-shrink-0 text-violet-500 opacity-60 animate-pulse" />
            <div className="bg-gray-100 dark:bg-gray-800 rounded-lg px-3 py-2 text-sm">
              <Loader2 className="w-4 h-4 animate-spin text-violet-500" />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <ChatInput
        input={input}
        setInput={setInput}
        onSend={sendMessage}
        isStreaming={isStreaming}
        userId={userId}
      />
    </div>
  );
}