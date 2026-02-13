// WebSocket event types
export type WSEventType =
  | 'processing'
  | 'routing_complete'
  | 'agent_started'
  | 'agent_complete'
  | 'agent_retry'
  | 'synthesis'
  | 'complete'
  | 'error';

export interface WSEvent {
  type: WSEventType;
  data: Record<string, unknown>;
}

// Chat messages
export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  agents_used: string[];
  agent_results: Record<string, AgentStatus>;
  timestamp: number;
}

export interface AgentStatus {
  name: string;
  display_name: string;
  status: 'pending' | 'running' | 'complete' | 'failed' | 'retrying';
  execution_time?: number;
}

// Orchestrator plan from routing
export interface OrchestratorPlan {
  agents_needed: string[];
  sub_queries: Record<string, string>;
  reasoning: string;
  requires_fixed_income: boolean;
}

// Memory types
export interface UserPreference {
  key: string;
  value: string;
  confidence: number;
  source: string;
}

export interface Decision {
  decision_type: string;
  tickers: string[];
  strategy_summary: string;
  confidence: number;
  created_at: string;
}

// API responses
export interface PreferencesResponse {
  preferences: UserPreference[];
}

export interface DecisionsResponse {
  decisions: Decision[];
}
