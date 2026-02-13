import type { AgentStatus } from '../../api/types';

const AGENT_COLORS: Record<string, string> = {
  equity_agent: '#2563eb',
  options_agent: '#7c3aed',
  macro_agent: '#059669',
  fixed_income_agent: '#d97706',
};

const AGENT_LABELS: Record<string, string> = {
  equity_agent: 'Equity',
  options_agent: 'Options',
  macro_agent: 'Macro',
  fixed_income_agent: 'Fixed Income',
};

interface Props {
  agents: string[];
  results: Record<string, AgentStatus>;
}

export function AgentBadges({ agents, results }: Props) {
  return (
    <div className="agent-badges">
      {agents.map((name) => {
        const result = results[name];
        const time = result?.execution_time;
        return (
          <span
            key={name}
            className="agent-badge"
            style={{ borderColor: AGENT_COLORS[name] || '#6b7280' }}
          >
            <span
              className="badge-dot"
              style={{ backgroundColor: AGENT_COLORS[name] || '#6b7280' }}
            />
            {AGENT_LABELS[name] || name}
            {time != null && <span className="badge-time">{time.toFixed(1)}s</span>}
          </span>
        );
      })}
    </div>
  );
}
