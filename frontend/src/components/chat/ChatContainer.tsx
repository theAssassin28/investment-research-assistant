import { useEffect } from 'react';
import { useChatStore } from '../../store/chatStore';
import { MessageList } from './MessageList';
import { ChatInput } from './ChatInput';

export function ChatContainer() {
  const { isConnected, connectWebSocket, disconnectWebSocket } = useChatStore();

  useEffect(() => {
    connectWebSocket();
    return () => disconnectWebSocket();
  }, [connectWebSocket, disconnectWebSocket]);

  return (
    <div className="chat-container">
      <div className="chat-status">
        <span className={`status-dot ${isConnected ? 'connected' : 'disconnected'}`} />
        <span className="status-text">{isConnected ? 'Connected' : 'Disconnected'}</span>
      </div>
      <MessageList />
      <ChatInput />
    </div>
  );
}
