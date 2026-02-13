import { create } from 'zustand';
import type {
  ChatMessage,
  AgentStatus,
  UserPreference,
  Decision,
  WSEvent,
  OrchestratorPlan,
} from '../api/types';
import { WebSocketClient } from '../api/websocket';

interface ChatState {
  // Connection
  isConnected: boolean;
  sessionId: string;
  wsClient: WebSocketClient | null;

  // Messages
  messages: ChatMessage[];
  isAgentWorking: boolean;

  // Agent activity
  activeAgents: Record<string, AgentStatus>;
  currentPlan: OrchestratorPlan | null;

  // Memory
  preferences: UserPreference[];
  recentDecisions: Decision[];

  // Actions
  connectWebSocket: () => void;
  disconnectWebSocket: () => void;
  sendMessage: (text: string) => void;
  handleWSEvent: (event: WSEvent) => void;
  fetchMemoryData: () => Promise<void>;
}

function generateSessionId(): string {
  return 'session_' + Math.random().toString(36).substring(2, 10);
}

function generateMessageId(): string {
  return 'msg_' + Date.now().toString(36) + Math.random().toString(36).substring(2, 6);
}

export const useChatStore = create<ChatState>((set, get) => ({
  isConnected: false,
  sessionId: generateSessionId(),
  wsClient: null,
  messages: [],
  isAgentWorking: false,
  activeAgents: {},
  currentPlan: null,
  preferences: [],
  recentDecisions: [],

  connectWebSocket: () => {
    const { sessionId } = get();
    const client = new WebSocketClient(
      sessionId,
      (event) => get().handleWSEvent(event),
      (connected) => set({ isConnected: connected })
    );
    client.connect();
    set({ wsClient: client });
  },

  disconnectWebSocket: () => {
    const { wsClient } = get();
    if (wsClient) {
      wsClient.disconnect();
      set({ wsClient: null, isConnected: false });
    }
  },

  sendMessage: (text: string) => {
    const { wsClient, messages } = get();
    if (!wsClient) return;

    const userMessage: ChatMessage = {
      id: generateMessageId(),
      role: 'user',
      content: text,
      agents_used: [],
      agent_results: {},
      timestamp: Date.now(),
    };

    set({
      messages: [...messages, userMessage],
      isAgentWorking: true,
      activeAgents: {},
      currentPlan: null,
    });

    wsClient.send(text);
  },

  handleWSEvent: (event: WSEvent) => {
    const { messages, activeAgents } = get();

    switch (event.type) {
      case 'processing':
        set({ isAgentWorking: true });
        break;

      case 'routing_complete': {
        const plan = event.data as unknown as OrchestratorPlan;
        const agents: Record<string, AgentStatus> = {};
        for (const name of plan.agents_needed) {
          agents[name] = {
            name,
            display_name: name.replace('_agent', '').replace('_', ' '),
            status: 'pending',
          };
        }
        set({ currentPlan: plan, activeAgents: agents });
        break;
      }

      case 'agent_started': {
        const agentName = event.data.agent as string;
        const displayName = (event.data.display_name as string) || agentName;
        set({
          activeAgents: {
            ...activeAgents,
            [agentName]: {
              name: agentName,
              display_name: displayName,
              status: 'running',
            },
          },
        });
        break;
      }

      case 'agent_retry': {
        const agentName = event.data.agent as string;
        const displayName = (event.data.display_name as string) || agentName;
        set({
          activeAgents: {
            ...get().activeAgents,
            [agentName]: {
              name: agentName,
              display_name: displayName,
              status: 'retrying',
            },
          },
        });
        break;
      }

      case 'agent_complete': {
        const agentName = event.data.agent as string;
        const success = event.data.success as boolean;
        const execTime = event.data.execution_time as number | undefined;
        set({
          activeAgents: {
            ...get().activeAgents,
            [agentName]: {
              ...get().activeAgents[agentName],
              status: success ? 'complete' : 'failed',
              execution_time: execTime,
            },
          },
        });
        break;
      }

      case 'synthesis':
      case 'complete': {
        const response = (event.data.response as string) || '';
        const agentsUsed = (event.data.agents_used as string[]) || [];
        const messageId = (event.data.message_id as string) || generateMessageId();

        if (event.type === 'complete' && response) {
          const assistantMessage: ChatMessage = {
            id: messageId,
            role: 'assistant',
            content: response,
            agents_used: agentsUsed,
            agent_results: { ...get().activeAgents },
            timestamp: Date.now(),
          };
          set({
            messages: [...get().messages, assistantMessage],
            isAgentWorking: false,
          });
          // Refresh memory data after response
          get().fetchMemoryData();
        }
        break;
      }

      case 'error': {
        const error = event.data.error as string;
        const errorMessage: ChatMessage = {
          id: generateMessageId(),
          role: 'assistant',
          content: `An error occurred: ${error}`,
          agents_used: [],
          agent_results: {},
          timestamp: Date.now(),
        };
        set({
          messages: [...get().messages, errorMessage],
          isAgentWorking: false,
        });
        break;
      }
    }
  },

  fetchMemoryData: async () => {
    try {
      const [prefsRes, decisionsRes] = await Promise.all([
        fetch('http://localhost:8000/api/memory/preferences'),
        fetch('http://localhost:8000/api/memory/decisions?limit=10'),
      ]);
      if (prefsRes.ok) {
        const data = await prefsRes.json();
        set({ preferences: data.preferences || [] });
      }
      if (decisionsRes.ok) {
        const data = await decisionsRes.json();
        set({ recentDecisions: data.decisions || [] });
      }
    } catch {
      // Memory data is non-critical
    }
  },
}));
