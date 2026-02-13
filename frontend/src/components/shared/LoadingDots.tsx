import { useChatStore } from '../../store/chatStore';

export function LoadingDots() {
  const { activeAgents } = useChatStore();

  const runningAgents = Object.values(activeAgents).filter((a) => a.status === 'running');
  const retryingAgents = Object.values(activeAgents).filter((a) => a.status === 'retrying');

  let label = 'Thinking...';
  if (retryingAgents.length > 0) {
    label = `Retrying ${retryingAgents.map((a) => a.display_name).join(', ')}...`;
  } else if (runningAgents.length > 0) {
    label = `${runningAgents.map((a) => a.display_name).join(', ')} analyzing...`;
  }

  return (
    <div className="loading-dots">
      <div className="dots">
        <span className="dot" />
        <span className="dot" />
        <span className="dot" />
      </div>
      <span className="loading-label">{label}</span>
    </div>
  );
}
