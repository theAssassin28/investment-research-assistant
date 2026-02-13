import { useChatStore } from '../../store/chatStore';

export function MemoryInsights() {
  const { preferences, recentDecisions } = useChatStore();

  return (
    <div className="dashboard-card">
      <h3>Memory</h3>

      {preferences.length > 0 && (
        <div className="memory-section">
          <h4>Learned Preferences</h4>
          <ul className="pref-list">
            {preferences.map((p) => (
              <li key={p.key}>
                <span className="pref-key">{p.key}:</span>{' '}
                <span className="pref-value">{p.value}</span>
                <span className="pref-source">({p.source})</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {recentDecisions.length > 0 && (
        <div className="memory-section">
          <h4>Recent Decisions</h4>
          <ul className="decision-list">
            {recentDecisions.slice(0, 5).map((d, i) => (
              <li key={i}>
                <span className="decision-type">[{d.decision_type}]</span>{' '}
                {d.tickers.length > 0 && (
                  <span className="decision-tickers">{d.tickers.join(', ')}</span>
                )}
                <p className="decision-summary">{d.strategy_summary.slice(0, 100)}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {preferences.length === 0 && recentDecisions.length === 0 && (
        <p className="empty-state">Memory is empty. Start chatting to build context.</p>
      )}
    </div>
  );
}
