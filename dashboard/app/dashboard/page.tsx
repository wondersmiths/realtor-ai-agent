'use client';

import { useEffect, useState, useMemo } from 'react';
import DashboardStats from '@/components/DashboardStats';
import LeadScoreCard from '@/components/LeadScoreCard';
import { useWebSocket } from '@/hooks/useWebSocket';

interface Lead {
  id: string;
  name: string;
  status: string;
  intent_score: number | null;
  intent_label: 'high' | 'medium' | 'low' | null;
  budget_min: number;
  budget_max: number;
  assigned_agent_id: string | null;
  last_contacted: string | null;
  created_at: string;
}

interface Showing {
  id: string;
  lead_id: string;
  property_id: string;
  agent_id: string;
  scheduled_at: string;
  status: string;
}

interface FollowUp {
  id: string;
  lead_id: string;
  channel: string;
  status: string;
  response_received: boolean;
  sent_at: string;
}

interface Agent {
  id: string;
  name: string;
}

export default function DashboardPage() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [showings, setShowings] = useState<Showing[]>([]);
  const [followUps, setFollowUps] = useState<FollowUp[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const { connected, lastMessage } = useWebSocket();

  useEffect(() => {
    async function fetchAll() {
      try {
        setLoading(true);
        setError(null);
        const [leadsRes, showingsRes, followUpsRes, agentsRes] = await Promise.all([
          fetch('/api/data/leads'),
          fetch('/api/data/showings'),
          fetch('/api/data/follow_ups'),
          fetch('/api/data/agents'),
        ]);

        if (!leadsRes.ok || !showingsRes.ok || !followUpsRes.ok || !agentsRes.ok) {
          throw new Error('Failed to fetch dashboard data');
        }

        setLeads((await leadsRes.json()).data ?? []);
        setShowings((await showingsRes.json()).data ?? []);
        setFollowUps((await followUpsRes.json()).data ?? []);
        setAgents((await agentsRes.json()).data ?? []);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred');
      } finally {
        setLoading(false);
      }
    }
    fetchAll();
  }, []);

  // Refresh data on WebSocket updates
  useEffect(() => {
    if (lastMessage) {
      // Re-fetch all data on any real-time update
      fetch('/api/data/leads').then((r) => r.json()).then((d) => setLeads(d.data ?? [])).catch(() => {});
      fetch('/api/data/showings').then((r) => r.json()).then((d) => setShowings(d.data ?? [])).catch(() => {});
      fetch('/api/data/follow_ups').then((r) => r.json()).then((d) => setFollowUps(d.data ?? [])).catch(() => {});
    }
  }, [lastMessage]);

  const agentMap = useMemo(() => new Map(agents.map((a) => [a.id, a.name])), [agents]);

  const activeLeads = useMemo(
    () => leads.filter((l) => l.status === 'active' || l.status === 'new'),
    [leads]
  );

  const scheduledShowings = useMemo(
    () => showings.filter((s) => s.status === 'scheduled'),
    [showings]
  );

  const responseRate = useMemo(() => {
    if (followUps.length === 0) return 0;
    const responded = followUps.filter((f) => f.response_received).length;
    return Math.round((responded / followUps.length) * 100);
  }, [followUps]);

  const pipelineValue = useMemo(() => {
    const total = leads
      .filter((l) => l.status === 'active')
      .reduce((sum, l) => sum + (l.budget_max || 0), 0);
    if (total >= 1_000_000) return `$${(total / 1_000_000).toFixed(1)}M`;
    if (total >= 1_000) return `$${(total / 1_000).toFixed(0)}K`;
    return `$${total}`;
  }, [leads]);

  const stats = [
    {
      label: 'Active Leads',
      value: activeLeads.length,
      change: `${leads.filter((l) => l.status === 'new').length} new this week`,
      changeType: 'positive' as const,
      icon: (
        <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 19.128a9.38 9.38 0 002.625.372 9.337 9.337 0 004.121-.952 4.125 4.125 0 00-7.533-2.493M15 19.128v-.003c0-1.113-.285-2.16-.786-3.07M15 19.128v.106A12.318 12.318 0 018.624 21c-2.331 0-4.512-.645-6.374-1.766l-.001-.109a6.375 6.375 0 0111.964-3.07M12 6.375a3.375 3.375 0 11-6.75 0 3.375 3.375 0 016.75 0zm8.25 2.25a2.625 2.625 0 11-5.25 0 2.625 2.625 0 015.25 0z" />
        </svg>
      ),
    },
    {
      label: 'Scheduled Showings',
      value: scheduledShowings.length,
      change: `${showings.filter((s) => s.status === 'completed').length} completed`,
      changeType: 'neutral' as const,
      icon: (
        <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 012.25-2.25h13.5A2.25 2.25 0 0121 7.5v11.25m-18 0A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75m-18 0v-7.5A2.25 2.25 0 015.25 9h13.5A2.25 2.25 0 0121 11.25v7.5" />
        </svg>
      ),
    },
    {
      label: 'Response Rate',
      value: `${responseRate}%`,
      change: `${followUps.length} follow-ups sent`,
      changeType: responseRate >= 50 ? ('positive' as const) : ('neutral' as const),
      icon: (
        <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M7.5 8.25h9m-9 3H12m-9.75 1.51c0 1.6 1.123 2.994 2.707 3.227 1.087.16 2.185.283 3.293.369V21l4.076-4.076a1.526 1.526 0 011.037-.443 48.282 48.282 0 005.68-.494c1.584-.233 2.707-1.626 2.707-3.228V6.741c0-1.602-1.123-2.995-2.707-3.228A48.394 48.394 0 0012 3c-2.392 0-4.744.175-7.043.513C3.373 3.746 2.25 5.14 2.25 6.741v6.018z" />
        </svg>
      ),
    },
    {
      label: 'Pipeline Value',
      value: pipelineValue,
      change: `${leads.filter((l) => l.status === 'under_contract').length} under contract`,
      changeType: 'positive' as const,
      icon: (
        <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v12m-3-2.818l.879.659c1.171.879 3.07.879 4.242 0 1.172-.879 1.172-2.303 0-3.182C13.536 12.219 12.768 12 12 12c-.725 0-1.45-.22-2.003-.659-1.106-.879-1.106-2.303 0-3.182s2.9-.879 4.006 0l.415.33M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
      ),
    },
  ];

  // Recent leads for quick view
  const recentLeads = useMemo(
    () => [...leads].sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()).slice(0, 5),
    [leads]
  );

  // Upcoming showings for quick view
  const upcomingShowings = useMemo(
    () =>
      scheduledShowings
        .sort((a, b) => new Date(a.scheduled_at).getTime() - new Date(b.scheduled_at).getTime())
        .slice(0, 5),
    [scheduledShowings]
  );

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <div className="rounded-lg bg-red-50 border border-red-200 px-6 py-4 max-w-md text-center">
          <svg className="h-8 w-8 text-red-400 mx-auto mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
          </svg>
          <p className="text-sm font-medium text-red-800">Failed to load dashboard</p>
          <p className="text-xs text-red-600 mt-1">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="btn-primary mt-4 text-xs"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-sm text-gray-500 mt-1">
            Real-time overview of your pipeline and team performance
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${
              connected
                ? 'bg-emerald-100 text-emerald-700'
                : 'bg-gray-100 text-gray-500'
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                connected ? 'bg-emerald-500' : 'bg-gray-400'
              }`}
            />
            {connected ? 'Live' : 'Offline'}
          </span>
        </div>
      </div>

      {/* KPI Stats */}
      <DashboardStats stats={stats} loading={loading} />

      {/* Two-column layout for recent data */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Recent Leads */}
        <div className="card">
          <div className="card-header flex items-center justify-between">
            <h3 className="text-sm font-semibold text-gray-900">Recent Leads</h3>
            <a href="/dashboard/leads" className="text-xs font-medium text-brand-600 hover:text-brand-700">
              View all
            </a>
          </div>
          <div className="divide-y divide-gray-100">
            {loading ? (
              <div className="animate-pulse p-6 space-y-4">
                {Array.from({ length: 3 }).map((_, i) => (
                  <div key={i} className="flex items-center gap-4">
                    <div className="h-10 w-10 rounded-full bg-gray-200" />
                    <div className="flex-1 space-y-2">
                      <div className="h-4 w-32 rounded bg-gray-200" />
                      <div className="h-3 w-48 rounded bg-gray-200" />
                    </div>
                  </div>
                ))}
              </div>
            ) : recentLeads.length === 0 ? (
              <div className="py-8 text-center text-sm text-gray-400">No leads yet</div>
            ) : (
              recentLeads.map((lead) => (
                <div key={lead.id} className="flex items-center gap-4 px-6 py-3 hover:bg-gray-50">
                  <div className="flex h-10 w-10 items-center justify-center rounded-full bg-brand-100 text-brand-700 text-sm font-bold">
                    {lead.name.split(' ').map((n) => n[0]).join('').slice(0, 2)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">{lead.name}</p>
                    <p className="text-xs text-gray-500">
                      {lead.assigned_agent_id
                        ? agentMap.get(lead.assigned_agent_id) || 'Unknown Agent'
                        : 'Unassigned'}{' '}
                      | Budget: ${(lead.budget_max / 1000).toFixed(0)}K
                    </p>
                  </div>
                  <LeadScoreCard score={lead.intent_score} label={lead.intent_label} showScore={false} />
                </div>
              ))
            )}
          </div>
        </div>

        {/* Upcoming Showings */}
        <div className="card">
          <div className="card-header flex items-center justify-between">
            <h3 className="text-sm font-semibold text-gray-900">Upcoming Showings</h3>
            <a href="/dashboard/showings" className="text-xs font-medium text-brand-600 hover:text-brand-700">
              View all
            </a>
          </div>
          <div className="divide-y divide-gray-100">
            {loading ? (
              <div className="animate-pulse p-6 space-y-4">
                {Array.from({ length: 3 }).map((_, i) => (
                  <div key={i} className="flex items-center gap-4">
                    <div className="h-10 w-14 rounded-lg bg-gray-200" />
                    <div className="flex-1 space-y-2">
                      <div className="h-4 w-40 rounded bg-gray-200" />
                      <div className="h-3 w-32 rounded bg-gray-200" />
                    </div>
                  </div>
                ))}
              </div>
            ) : upcomingShowings.length === 0 ? (
              <div className="py-8 text-center text-sm text-gray-400">No upcoming showings</div>
            ) : (
              upcomingShowings.map((showing) => {
                const dt = new Date(showing.scheduled_at);
                return (
                  <div key={showing.id} className="flex items-center gap-4 px-6 py-3 hover:bg-gray-50">
                    <div className="flex flex-col items-center justify-center rounded-lg bg-brand-50 px-3 py-2 min-w-[56px]">
                      <span className="text-xs font-medium text-brand-600">
                        {dt.toLocaleDateString('en-US', { month: 'short' })}
                      </span>
                      <span className="text-lg font-bold text-brand-700">
                        {dt.getDate()}
                      </span>
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900">
                        {dt.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', hour12: true })}
                        {' - '}
                        {showing.property_id}
                      </p>
                      <p className="text-xs text-gray-500">
                        Lead: {showing.lead_id} | Agent: {agentMap.get(showing.agent_id) || showing.agent_id}
                      </p>
                    </div>
                    <span className="badge badge-scheduled">
                      {showing.status.charAt(0).toUpperCase() + showing.status.slice(1)}
                    </span>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
