import { useEffect } from 'react';
import { useChatStore } from '../../store/chatStore';
import { AgentActivity } from './AgentActivity';
import { PortfolioWidget } from './PortfolioWidget';
import { MemoryInsights } from './MemoryInsights';
import { SessionInfo } from './SessionInfo';

export function DashboardPanel() {
  const { fetchMemoryData } = useChatStore();

  useEffect(() => {
    fetchMemoryData();
  }, [fetchMemoryData]);

  return (
    <div className="dashboard-container">
      <h2 className="dashboard-title">Dashboard</h2>
      <SessionInfo />
      <AgentActivity />
      <PortfolioWidget />
      <MemoryInsights />
    </div>
  );
}
