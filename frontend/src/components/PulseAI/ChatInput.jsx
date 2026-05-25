import React, { useState, useRef, useEffect } from 'react';
import { Mic, MicOff, Send, Loader2 } from 'lucide-react';

export function ChatInput({ input, setInput, onSend, isStreaming, userId }) {
  const textareaRef = useRef(null);
  const [isMicActive, setIsMicActive] = useState(false);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 120) + 'px';
    }
  }, [input]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !isStreaming) {
      onSend();
    }
  };

  const toggleMic = () => {
    if (!isMicActive) {
      // Start voice input
      try {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRecognition) {
          const recognition = new SpeechRecognition();
          recognition.continuous = false;
          recognition.interimResults = true;

          recognition.onresult = (event) => {
            const transcript = Array.from(event.results)
              .map(r => r[0].transcript)
              .join('');
            setInput(transcript);
          };

          recognition.onend = () => setIsMicActive(false);
          recognition.start();
          setIsMicActive(true);
        }
      } catch (err) {
        console.warn('Voice recognition not supported:', err);
      }
    } else {
      setIsMicActive(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="border-t border-gray-200 dark:border-gray-700 p-3 bg-white dark:bg-gray-900">
      <div className="flex items-end gap-2">
        {/* Voice button */}
        <button
          type="button"
          onClick={toggleMic}
          className={`p-2 rounded-lg transition-colors flex-shrink-0 ${
            isMicActive
              ? 'bg-red-100 text-red-600 animate-pulse'
              : 'text-gray-400 hover:text-violet-600 hover:bg-violet-50'
          }`}
          title="Toggle voice input"
        >
          {isMicActive ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
        </button>

        {/* Input */}
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask Pulse AI anything about your GCN world..."
          className="flex-1 resize-none border border-gray-200 dark:border-gray-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-violet-500 focus:border-violet-500 dark:bg-gray-800 dark:text-white dark:placeholder-gray-500 max-h-[120px] min-h-[40px]"
          rows={1}
          disabled={isStreaming}
        />

        {/* Send button */}
        <button
          type="submit"
          disabled={!input.trim() || isStreaming}
          className="p-2 bg-violet-600 hover:bg-violet-700 disabled:bg-gray-300 dark:disabled:bg-gray-700 text-white rounded-lg transition-colors flex-shrink-0 disabled:cursor-not-allowed"
          title="Send message"
        >
          {isStreaming ? (
            <Loader2 className="w-5 h-5 animate-spin" />
          ) : (
            <Send className="w-5 h-5" />
          )}
        </button>
      </div>
      <p className="text-[10px] text-gray-400 dark:text-gray-500 mt-1 text-right">
        {isStreaming ? 'Streaming...' : 'Shift+Enter for new line, Enter to send'}
      </p>
    </form>
  );
}