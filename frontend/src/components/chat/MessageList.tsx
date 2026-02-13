import { useEffect, useRef } from 'react';
import { useChatStore } from '../../store/chatStore';
import { MessageBubble } from './MessageBubble';
import { LoadingDots } from '../shared/LoadingDots';

export function MessageList() {
  const { messages, isAgentWorking } = useChatStore();
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isAgentWorking]);

  return (
    <div className="message-list">
      {messages.length === 0 && (
        <div className="welcome-message">
          <h2>Welcome to MoE Research</h2>
          <p>Ask complex investment questions and get multi-expert analysis.</p>
          <div className="example-queries">
            <p className="example-label">Try asking:</p>
            <button
              className="example-btn"
              onClick={() => useChatStore.getState().sendMessage('How do I build an AI-forward portfolio and hedge the downside risk?')}
            >
              How do I build an AI-forward portfolio and hedge the downside risk?
            </button>
            <button
              className="example-btn"
              onClick={() => useChatStore.getState().sendMessage('Analyze NVDA, MSFT, and GOOGL for a tech-heavy portfolio')}
            >
              Analyze NVDA, MSFT, and GOOGL for a tech-heavy portfolio
            </button>
            <button
              className="example-btn"
              onClick={() => useChatStore.getState().sendMessage('What does the macro environment look like for growth stocks?')}
            >
              What does the macro environment look like for growth stocks?
            </button>
          </div>
        </div>
      )}
      {messages.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}
      {isAgentWorking && <LoadingDots />}
      <div ref={endRef} />
    </div>
  );
}
