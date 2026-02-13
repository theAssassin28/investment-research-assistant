import { useChatStore } from '../../store/chatStore';

export function PortfolioWidget() {
  const { messages } = useChatStore();

  // Extract tickers mentioned across all messages
  const mentionedTickers = new Set<string>();
  for (const msg of messages) {
    const matches = msg.content.match(/\b[A-Z]{1,5}\b/g);
    if (matches) {
      const stopWords = new Set([
        'I', 'A', 'THE', 'AND', 'OR', 'FOR', 'TO', 'IN', 'ON', 'IS', 'IT',
        'AT', 'BY', 'AN', 'OF', 'IF', 'DO', 'SO', 'NO', 'UP', 'AM', 'AS',
        'MY', 'WE', 'BE', 'HE', 'HOW', 'ALL', 'CAN', 'HAS', 'MAY', 'NOT',
        'BUT', 'ARE', 'ITS', 'YOU', 'AI', 'ETF', 'IPO', 'CEO', 'GDP', 'CPI',
        'FED', 'SEC', 'FAQ', 'API', 'URL', 'CSS', 'HTML', 'JSON', 'XML',
      ]);
      for (const m of matches) {
        if (!stopWords.has(m)) mentionedTickers.add(m);
      }
    }
  }

  const tickers = Array.from(mentionedTickers).slice(0, 15);

  return (
    <div className="dashboard-card">
      <h3>Discussed Tickers</h3>
      {tickers.length === 0 ? (
        <p className="empty-state">No tickers discussed yet</p>
      ) : (
        <div className="ticker-chips">
          {tickers.map((t) => (
            <span key={t} className="ticker-chip">{t}</span>
          ))}
        </div>
      )}
    </div>
  );
}
