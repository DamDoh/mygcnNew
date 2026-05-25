import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { Badge } from '../ui/badge';
import api from '../../lib/api';
import { SectorBadge } from './SectorBadge';
import { At, User } from '@phosphor-icons/react';

/**
 * MentionInput - A text input with @mention autocomplete
 * 
 * Usage:
 * <MentionInput
 *   roomId="xxx"
 *   value={message}
 *   onChange={setMessage}
 *   onSubmit={handleSend}
 *   placeholder="Type a message... Use @ to mention"
 * />
 */
export const MentionInput = ({ 
  roomId, 
  value, 
  onChange, 
  onSubmit, 
  placeholder = "Type a message...",
  disabled = false,
  className = ""
}) => {
  const { t } = useTranslation();
  const [mentionableUsers, setMentionableUsers] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [mentionQuery, setMentionQuery] = useState('');
  const [mentionStartPos, setMentionStartPos] = useState(-1);
  const inputRef = useRef(null);
  const suggestionsRef = useRef(null);

  // Fetch mentionable users
  useEffect(() => {
    const fetchMentionableUsers = async () => {
      try {
        const response = await api.get(`/council-rooms/${roomId}/mentionable-users`);
        setMentionableUsers(response.data.mentionable_users || []);
      } catch (error) {
        console.error('Failed to fetch mentionable users:', error);
      }
    };
    
    if (roomId) {
      fetchMentionableUsers();
    }
  }, [roomId]);

  // Handle input change and detect @mentions
  const handleChange = (e) => {
    const newValue = e.target.value;
    const cursorPos = e.target.selectionStart;
    
    onChange(newValue);
    
    // Check for @ mention trigger
    const textBeforeCursor = newValue.slice(0, cursorPos);
    const mentionMatch = textBeforeCursor.match(/@(\w*)$/);
    
    if (mentionMatch) {
      const query = mentionMatch[1].toLowerCase();
      setMentionQuery(query);
      setMentionStartPos(cursorPos - mentionMatch[0].length);
      
      // Filter suggestions
      const filtered = mentionableUsers.filter(user => {
        const name = user.full_name.toLowerCase();
        const firstName = name.split(' ')[0];
        return firstName.startsWith(query) || name.includes(query);
      });
      
      setSuggestions(filtered.slice(0, 5));
      setShowSuggestions(filtered.length > 0);
      setSelectedIndex(0);
    } else {
      setShowSuggestions(false);
      setSuggestions([]);
    }
  };

  // Handle keyboard navigation
  const handleKeyDown = (e) => {
    if (showSuggestions) {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setSelectedIndex(prev => Math.min(prev + 1, suggestions.length - 1));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setSelectedIndex(prev => Math.max(prev - 1, 0));
      } else if (e.key === 'Enter' && suggestions.length > 0) {
        e.preventDefault();
        selectMention(suggestions[selectedIndex]);
      } else if (e.key === 'Escape') {
        setShowSuggestions(false);
      } else if (e.key === 'Tab' && suggestions.length > 0) {
        e.preventDefault();
        selectMention(suggestions[selectedIndex]);
      }
    } else if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      onSubmit?.();
    }
  };

  // Select a mention
  const selectMention = (user) => {
    const firstName = user.full_name.split(' ')[0];
    const hasSpace = user.full_name.includes(' ');
    const mentionText = hasSpace ? `@"${user.full_name}"` : `@${firstName}`;
    
    const beforeMention = value.slice(0, mentionStartPos);
    const afterMention = value.slice(mentionStartPos + mentionQuery.length + 1); // +1 for @
    
    const newValue = beforeMention + mentionText + ' ' + afterMention;
    onChange(newValue);
    
    setShowSuggestions(false);
    setSuggestions([]);
    
    // Focus back on input
    setTimeout(() => {
      if (inputRef.current) {
        const newCursorPos = beforeMention.length + mentionText.length + 1;
        inputRef.current.focus();
        inputRef.current.setSelectionRange(newCursorPos, newCursorPos);
      }
    }, 0);
  };

  // Click outside to close suggestions
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (suggestionsRef.current && !suggestionsRef.current.contains(e.target) &&
          inputRef.current && !inputRef.current.contains(e.target)) {
        setShowSuggestions(false);
      }
    };
    
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <div className={`relative ${className}`}>
      <div className="relative">
        <input
          ref={inputRef}
          type="text"
          value={value}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={disabled}
          className="w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:border-blue-400 focus:ring-2 focus:ring-blue-100 outline-none transition-all text-sm"
          data-testid="mention-input"
        />
        <div className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
          <At size={18} />
        </div>
      </div>
      
      {/* Suggestions Dropdown */}
      {showSuggestions && suggestions.length > 0 && (
        <div 
          ref={suggestionsRef}
          className="absolute bottom-full left-0 mb-2 w-64 max-w-[85vw] sm:w-72 bg-white rounded-lg shadow-lg border border-slate-200 overflow-hidden z-50"
          data-testid="mention-suggestions"
        >
          <div className="px-3 py-2 bg-slate-50 border-b border-slate-100">
            <span className="text-xs text-slate-500 font-medium">Mention someone</span>
          </div>
          <div className="max-h-48 overflow-y-auto">
            {suggestions.map((user, index) => (
              <button
                key={user.user_id}
                onClick={() => selectMention(user)}
                className={`w-full px-3 py-3 flex items-center gap-3 text-left hover:bg-slate-50 transition-colors min-h-[44px] ${
                  index === selectedIndex ? 'bg-blue-50' : ''
                }`}
                data-testid={`mention-suggestion-${index}`}
              >
                <div className="w-8 h-8 rounded-full bg-[var(--gcn-brand-primary)] flex items-center justify-center text-white text-sm font-medium">
                  {user.full_name.charAt(0)}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-800 truncate">
                    {user.full_name}
                  </p>
                  <p className="text-xs text-slate-500">
                    {user.mention_hints[0]}
                  </p>
                </div>
                <SectorBadge sector={user.sector} size="small" />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

/**
 * Highlight mentions in message content
 */
export const HighlightedMessage = ({ content, currentUserId, roomMembers = [] }) => {
  // Pattern to find @mentions
  const mentionPattern = /@(?:"([^"]+)"|(\w+))/g;
  
  const parts = [];
  let lastIndex = 0;
  let match;
  
  while ((match = mentionPattern.exec(content)) !== null) {
    // Add text before mention
    if (match.index > lastIndex) {
      parts.push({
        type: 'text',
        content: content.slice(lastIndex, match.index)
      });
    }
    
    const mentionName = match[1] || match[2];
    const isSelfMention = roomMembers.some(m => 
      m.user_id === currentUserId && 
      (m.full_name?.toLowerCase() === mentionName.toLowerCase() ||
       m.full_name?.split(' ')[0].toLowerCase() === mentionName.toLowerCase())
    );
    
    parts.push({
      type: 'mention',
      content: match[0],
      name: mentionName,
      isSelf: isSelfMention
    });
    
    lastIndex = match.index + match[0].length;
  }
  
  // Add remaining text
  if (lastIndex < content.length) {
    parts.push({
      type: 'text',
      content: content.slice(lastIndex)
    });
  }
  
  return (
    <span>
      {parts.map((part, i) => {
        // Use combination of index and content for key since parts may repeat
        const partKey = part.type === 'mention' 
          ? `mention-${part.id || part.name}-${i}` 
          : `text-${i}`;
        
        if (part.type === 'mention') {
          return (
            <span 
              key={partKey}
              className={`inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded font-medium ${
                part.isSelf 
                  ? 'bg-amber-100 text-amber-800' 
                  : 'bg-blue-100 text-blue-700'
              }`}
            >
              <At size={12} weight="bold" />
              {part.name}
            </span>
          );
        }
        return <span key={partKey}>{part.content}</span>;
      })}
    </span>
  );
};

export default MentionInput;
