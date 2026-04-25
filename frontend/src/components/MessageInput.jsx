import { useState } from 'react';
import { Send, Loader2 } from 'lucide-react';

/**
 * Message input component
 */
export function MessageInput({ onSend, disabled }) {
  const [input, setInput] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !disabled) {
      onSend(input.trim());
      setInput('');
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <form className="message-input-form" onSubmit={handleSubmit}>
      <textarea
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="输入您的问题..."
        disabled={disabled}
        rows={1}
        className="message-input"
      />
      <button
        type="submit"
        className="send-button"
        disabled={!input.trim() || disabled}
      >
        {disabled ? (
          <Loader2 className="icon spin" size={20} />
        ) : (
          <Send size={20} />
        )}
      </button>
    </form>
  );
}
