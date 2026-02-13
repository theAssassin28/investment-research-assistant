import ReactMarkdown from 'react-markdown';
import type { ChatMessage } from '../../api/types';
import { AgentBadges } from './AgentBadges';
import { FeedbackButtons } from './FeedbackButtons';

interface Props {
  message: ChatMessage;
}

export function MessageBubble({ message }: Props) {
  const isUser = message.role === 'user';

  return (
    <div className={`message-bubble ${isUser ? 'user-message' : 'assistant-message'}`}>
      <div className="message-role">{isUser ? 'You' : 'Research Team'}</div>
      <div className="message-content">
        {isUser ? (
          <p>{message.content}</p>
        ) : (
          <ReactMarkdown>{message.content}</ReactMarkdown>
        )}
      </div>
      {!isUser && message.agents_used.length > 0 && (
        <AgentBadges agents={message.agents_used} results={message.agent_results} />
      )}
      {!isUser && <FeedbackButtons messageId={message.id} />}
    </div>
  );
}
