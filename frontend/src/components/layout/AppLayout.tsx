import { ChatContainer } from '../chat/ChatContainer';
import { DashboardPanel } from '../dashboard/DashboardPanel';

export function AppLayout() {
  return (
    <div className="app-layout">
      <header className="app-header">
        <h1>MoE Investment Research</h1>
        <p className="app-subtitle">Multi-agent AI chatbot powered by Mixture of Experts</p>
      </header>
      <div className="app-panels">
        <div className="chat-panel">
          <ChatContainer />
        </div>
        <div className="dashboard-panel">
          <DashboardPanel />
        </div>
      </div>
      <footer className="app-footer">
        <p>For educational and research purposes only. Not financial advice.</p>
      </footer>
    </div>
  );
}
