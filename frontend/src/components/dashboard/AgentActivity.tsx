import { useChatStore } from '../../store/chatStore';

const AGENT_INFO: Record<string, { label: string; color: string }> = {
  equity_agent: { label: 'Equity Analyst', color: '#2563eb' },
  options_agent: { label: 'Options Strategist', color: '#7c3aed' },
  macro_agent: { label: 'Macro Analyst', color: '#059669' },
  fixed_income_agent: { label: 'Fixed Income', color: '#d97706' },
};

export function AgentActivity() {
  const { activeAgents, isAgentWorking } = useChatStore();

  const allAgents = Object.keys(AGENT_INFO);

  return (
    <div className="dashboard-card">
      <h3>Agent Activity</h3>
      <div className="agent-list">
        {allAgents.map((name) => {
          const info = AGENT_INFO[name];
          const status = activeAgents[name];
          const isActive = status?.status === 'running';
          const isComplete = status?.status === 'complete';
          const isFailed = status?.status === 'failed';

          return (
            <div key={name} className="agent-row">
              <span
                className={`agent-indicator ${isActive ? 'active' : isComplete ? 'complete' : isFailed ? 'failed' : 'idle'}`}
                style={{ backgroundColor: isActive || isComplete ? info.color : undefined }}
              />
              <span className="agent-name">{info.label}</span>
              <span className="agent-status-text">
                {isActive ? 'Working...' : isComplete ? `Done (${status.execution_time?.toFixed(1)}s)` : isFailed ? 'Failed' : 'Idle'}
              </span>
            </div>
          );
        })}
      </div>
      {isAgentWorking && (
        <div className="agent-working-indicator">Processing query...</div>
      )}
    </div>
  );
}
