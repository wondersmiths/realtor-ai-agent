import { useState, useEffect, useCallback } from 'react';

export interface Lead {
  id: string;
  name: string;
  email: string | null;
  phone: string | null;
  whatsapp: string | null;
  source: string;
  status: 'new' | 'active' | 'under_contract' | 'closed' | 'cold' | 'lost';
  intent_score: number | null;
  intent_label: 'high' | 'medium' | 'low' | null;
  confidence: number | null;
  budget_min: number;
  budget_max: number;
  preferred_locations: string[];
  property_type: string | null;
  bedrooms_min: number | null;
  assigned_agent_id: string | null;
  last_contacted: string | null;
  next_follow_up: string | null;
  follow_up_count: number;
  channel_preference: string;
  tags: string[];
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface Agent {
  id: string;
  name: string;
  email: string;
  phone: string;
  license_number: string;
  specializations: string[];
  service_areas: string[];
  active_listings: number;
  leads_assigned: number;
  closing_rate: number;
  availability: Record<string, { start: string; end: string }[]>;
  created_at: string;
}

export interface UseLeadsReturn {
  leads: Lead[];
  agents: Agent[];
  loading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
  scoreLead: (leadId: string) => Promise<void>;
  sendFollowUp: (leadId: string, agentId: string, channel: string, message: string) => Promise<void>;
  createLead: (data: Partial<Lead>) => Promise<void>;
}

export function useLeads(): UseLeadsReturn {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const [leadsRes, agentsRes] = await Promise.all([
        fetch('/api/data/leads'),
        fetch('/api/data/agents'),
      ]);

      if (!leadsRes.ok) {
        throw new Error(`Failed to fetch leads: ${leadsRes.status} ${leadsRes.statusText}`);
      }
      if (!agentsRes.ok) {
        throw new Error(`Failed to fetch agents: ${agentsRes.status} ${agentsRes.statusText}`);
      }

      const leadsData = await leadsRes.json();
      const agentsData = await agentsRes.json();

      setLeads(leadsData.data ?? []);
      setAgents(agentsData.data ?? []);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'An unexpected error occurred';
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const scoreLead = useCallback(async (leadId: string) => {
    try {
      const res = await fetch(`/api/data/leads/${leadId}/score`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      });
      if (!res.ok) {
        throw new Error(`Failed to score lead: ${res.status} ${res.statusText}`);
      }
      await fetchData();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to score lead';
      setError(message);
    }
  }, [fetchData]);

  const sendFollowUp = useCallback(async (
    leadId: string,
    agentId: string,
    channel: string,
    message: string
  ) => {
    try {
      const res = await fetch('/api/data/follow_ups', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          lead_id: leadId,
          agent_id: agentId,
          channel,
          message_content: message,
        }),
      });
      if (!res.ok) {
        throw new Error(`Failed to send follow-up: ${res.status} ${res.statusText}`);
      }
      await fetchData();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to send follow-up';
      setError(message);
    }
  }, [fetchData]);

  const createLead = useCallback(async (data: Partial<Lead>) => {
    try {
      const res = await fetch('/api/data/leads', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
      if (!res.ok) {
        throw new Error(`Failed to create lead: ${res.status} ${res.statusText}`);
      }
      await fetchData();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to create lead';
      setError(message);
    }
  }, [fetchData]);

  return { leads, agents, loading, error, refetch: fetchData, scoreLead, sendFollowUp, createLead };
}
