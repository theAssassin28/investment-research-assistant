import { useChatStore } from '../../store/chatStore';

export function SessionInfo() {
  const { sessionId, messages, isConnected } = useChatStore();

  return (
    <div className="dashboard-card session-info">
      <div className="session-row">
        <span className="session-label">Session</span>
        <span className="session-value">{sessionId.slice(0, 16)}</span>
      </div>
      <div className="session-row">
        <span className="session-label">Messages</span>
        <span className="session-value">{messages.length}</span>
      </div>
      <div className="session-row">
        <span className="session-label">Status</span>
        <span className={`session-value ${isConnected ? 'text-green' : 'text-red'}`}>
          {isConnected ? 'Connected' : 'Disconnected'}
        </span>
      </div>
    </div>
  );
}
