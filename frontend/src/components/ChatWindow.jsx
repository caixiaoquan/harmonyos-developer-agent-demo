import { useRef, useEffect } from 'react';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';

/**
 * Main chat window component
 */
export function ChatWindow({ messages, onSend, isLoading, error }) {
  const messagesEndRef = useRef(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages]);

  return (
    <div className="chat-window">
      {error && (
        <div className="error-banner">
          <span>错误: {error}</span>
          <button onClick={() => window.location.reload()}>重试</button>
        </div>
      )}

      <MessageList messages={messages} />
      <div ref={messagesEndRef} />
      <MessageInput onSend={onSend} disabled={isLoading} />
    </div>
  );
}
