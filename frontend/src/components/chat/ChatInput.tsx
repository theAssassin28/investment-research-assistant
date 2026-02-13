import { useState, type FormEvent, type KeyboardEvent } from 'react';
import { useChatStore } from '../../store/chatStore';

export function ChatInput() {
  const [text, setText] = useState('');
  const { sendMessage, isAgentWorking, isConnected } = useChatStore();

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (text.trim() && !isAgentWorking && isConnected) {
      sendMessage(text.trim());
      setText('');
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <form className="chat-input" onSubmit={handleSubmit}>
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={
          isConnected
            ? 'Ask about portfolios, stocks, hedging, macro...'
            : 'Connecting to server...'
        }
        disabled={!isConnected || isAgentWorking}
        rows={2}
      />
      <button type="submit" disabled={!text.trim() || isAgentWorking || !isConnected}>
        {isAgentWorking ? 'Analyzing...' : 'Send'}
      </button>
    </form>
  );
}
