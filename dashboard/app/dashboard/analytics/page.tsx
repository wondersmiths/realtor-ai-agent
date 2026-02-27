'use client';

import { useEffect, useState, useMemo } from 'react';
import {
  BarChart,
  PieChart,
  FunnelChart,
  type BarChartDataItem,
  type PieChartDataItem,
  type FunnelDataItem,
} from '@/components/AnalyticsChart';

interface Lead {
  id: string;
  name: string;
  status: string;
  intent_label: string | null;
  budget_max: number;
  assigned_agent_id: string | null;
  source: string;
}

interface Agent {
  id: string;
  name: string;
  closing_rate: number;
}

interface Showing {
  id: string;
  agent_id: string;
  status: string;
}

interface FollowUp {
  id: string;
  agent_id: string;
  channel: string;
  response_received: boolean;
  status: string;
}

export default function AnalyticsPage() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [showings, setShowings] = useState<Showing[]>([]);
  const [followUps, setFollowUps] = useState<FollowUp[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchAll() {
      try {
        setLoading(true);
        const [leadsRes, agentsRes, showingsRes, followUpsRes] = await Promise.all([
          fetch('/api/data/leads'),
          fetch('/api/data/agents'),
          fetch('/api/data/showings'),
          fetch('/api/data/follow_ups'),
        ]);

        if (!leadsRes.ok || !agentsRes.ok || !showingsRes.ok || !followUpsRes.ok) {
          throw new Error('Failed to fetch analytics data');
        }

        setLeads((await leadsRes.json()).data ?? []);
        setAgents((await agentsRes.json()).data ?? []);
        setShowings((await showingsRes.json()).data ?? []);
        setFollowUps((await followUpsRes.json()).data ?? []);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred');
      } finally {
        setLoading(false);
      }
    }
    fetchAll();
  }, []);

  // Lead Pipeline Funnel
  const pipelineData: FunnelDataItem[] = useMemo(() => {
    const statusOrder = [
      { key: 'new', label: 'New', color: '#8b5cf6' },
      { key: 'active', label: 'Active', color: '#3b82f6' },
      { key: 'under_contract', label: 'Under Contract', color: '#10b981' },
      { key: 'closed', label: 'Closed', color: '#059669' },
      { key: 'cold', label: 'Cold', color: '#9ca3af' },
      { key: 'lost', label: 'Lost', color: '#ef4444' },
    ];

    return statusOrder
      .map(({ key, label, color }) => {
        const count = leads.filter((l) => l.status === key).length;
        const value = leads
          .filter((l) => l.status === key)
          .reduce((sum, l) => sum + (l.budget_max || 0), 0);
        return {
          label,
          value: count,
          color,
          subLabel: value > 0 ? `$${(value / 1000).toFixed(0)}K` : undefined,
        };
      })
      .filter((d) => d.value > 0);
  }, [leads]);

  // Agent Performance
  const agentPerformanceData: BarChartDataItem[] = useMemo(() => {
    return agents.map((agent) => {
      const agentLeads = leads.filter((l) => l.assigned_agent_id === agent.id);
      const agentShowings = showings.filter(
        (s) => s.agent_id === agent.id && s.status !== 'cancelled'
      );
      // Performance score: weighted combination of leads, showings, and closing rate
      const score =
        agentLeads.length * 10 +
        agentShowings.length * 15 +
        Math.round(agent.closing_rate * 100);
      return {
        label: agent.name.split(' ')[0],
        value: score,
        color: undefined,
      };
    });
  }, [agents, leads, showings]);

  // Channel Effectiveness
  const channelData: PieChartDataItem[] = useMemo(() => {
    const channels: Record<string, { total: number; responded: number }> = {};
    for (const fu of followUps) {
      const ch = fu.channel || 'unknown';
      if (!channels[ch]) channels[ch] = { total: 0, responded: 0 };
      channels[ch].total += 1;
      if (fu.response_received) channels[ch].responded += 1;
    }

    const colorMap: Record<string, string> = {
      email: '#3b82f6',
      sms: '#10b981',
      whatsapp: '#22c55e',
      web: '#f59e0b',
      unknown: '#9ca3af',
    };

    return Object.entries(channels).map(([ch, stats]) => ({
      label: `${ch.charAt(0).toUpperCase() + ch.slice(1)} (${stats.responded}/${stats.total} resp.)`,
      value: stats.total,
      color: colorMap[ch] || '#8b5cf6',
    }));
  }, [followUps]);

  // Lead Source Distribution
  const sourceData: PieChartDataItem[] = useMemo(() => {
    const sources: Record<string, number> = {};
    for (const lead of leads) {
      const src = lead.source || 'unknown';
      sources[src] = (sources[src] || 0) + 1;
    }

    const colorMap: Record<string, string> = {
      zillow: '#3b82f6',
      website: '#10b981',
      referral: '#f59e0b',
      open_house: '#8b5cf6',
      facebook_ad: '#ef4444',
      realtor_com: '#06b6d4',
    };

    return Object.entries(sources).map(([src, count]) => ({
      label: src.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
      value: count,
      color: colorMap[src] || '#9ca3af',
    }));
  }, [leads]);

  // Intent Distribution
  const intentData: BarChartDataItem[] = useMemo(() => {
    const counts = { high: 0, medium: 0, low: 0, unscored: 0 };
    for (const lead of leads) {
      if (lead.intent_label === 'high') counts.high++;
      else if (lead.intent_label === 'medium') counts.medium++;
      else if (lead.intent_label === 'low') counts.low++;
      else counts.unscored++;
    }
    return [
      { label: 'High', value: counts.high, color: '#10b981' },
      { label: 'Medium', value: counts.medium, color: '#f59e0b' },
      { label: 'Low', value: counts.low, color: '#ef4444' },
      { label: 'Unscored', value: counts.unscored, color: '#9ca3af' },
    ];
  }, [leads]);

  // Agent detailed stats
  const agentDetails = useMemo(() => {
    return agents.map((agent) => {
      const agentLeads = leads.filter((l) => l.assigned_agent_id === agent.id);
      const activeLeads = agentLeads.filter((l) => l.status === 'active').length;
      const agentShowings = showings.filter(
        (s) => s.agent_id === agent.id && s.status !== 'cancelled'
      ).length;
      const agentFUs = followUps.filter((f) => f.agent_id === agent.id);
      const responses = agentFUs.filter((f) => f.response_received).length;
      const respRate = agentFUs.length > 0 ? Math.round((responses / agentFUs.length) * 100) : 0;

      return {
        id: agent.id,
        name: agent.name,
        totalLeads: agentLeads.length,
        activeLeads,
        showings: agentShowings,
        followUps: agentFUs.length,
        responseRate: respRate,
        closingRate: Math.round(agent.closing_rate * 100),
      };
    });
  }, [agents, leads, showings, followUps]);

  if (loading) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
          <p className="text-sm text-gray-500 mt-1">Loading analytics data...</p>
        </div>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="card animate-pulse">
              <div className="card-header">
                <div className="h-4 w-32 rounded bg-gray-200" />
              </div>
              <div className="card-body">
                <div className="h-48 rounded bg-gray-100" />
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <div className="rounded-lg bg-red-50 border border-red-200 px-6 py-4 max-w-md text-center">
          <p className="text-sm font-medium text-red-800">Failed to load analytics</p>
          <p className="text-xs text-red-600 mt-1">{error}</p>
          <button onClick={() => window.location.reload()} className="btn-primary mt-4 text-xs">
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
        <p className="text-sm text-gray-500 mt-1">
          Pipeline insights, agent performance, and channel effectiveness
        </p>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Lead Pipeline Funnel */}
        <FunnelChart title="Lead Pipeline" data={pipelineData} />

        {/* Agent Performance */}
        <BarChart
          title="Agent Performance Score"
          data={agentPerformanceData}
          height={260}
          formatValue={(v) => String(v)}
        />

        {/* Channel Effectiveness */}
        <PieChart title="Channel Effectiveness" data={channelData} size={160} />

        {/* Lead Source Distribution */}
        <PieChart title="Lead Sources" data={sourceData} size={160} />

        {/* Intent Distribution */}
        <BarChart
          title="Lead Intent Distribution"
          data={intentData}
          height={200}
        />
      </div>

      {/* Agent Performance Table */}
      <div className="card">
        <div className="card-header">
          <h3 className="text-sm font-semibold text-gray-900">Agent Performance Details</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="table-header px-6 py-3">Agent</th>
                <th className="table-header px-6 py-3">Total Leads</th>
                <th className="table-header px-6 py-3">Active</th>
                <th className="table-header px-6 py-3">Showings</th>
                <th className="table-header px-6 py-3">Follow-ups</th>
                <th className="table-header px-6 py-3">Response Rate</th>
                <th className="table-header px-6 py-3">Closing Rate</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {agentDetails.map((agent) => (
                <tr key={agent.id} className="hover:bg-gray-50">
                  <td className="table-cell font-medium text-gray-900">{agent.name}</td>
                  <td className="table-cell">{agent.totalLeads}</td>
                  <td className="table-cell">{agent.activeLeads}</td>
                  <td className="table-cell">{agent.showings}</td>
                  <td className="table-cell">{agent.followUps}</td>
                  <td className="table-cell">
                    <div className="flex items-center gap-2">
                      <div className="h-2 w-16 rounded-full bg-gray-200 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-brand-500"
                          style={{ width: `${agent.responseRate}%` }}
                        />
                      </div>
                      <span className="text-xs text-gray-500">{agent.responseRate}%</span>
                    </div>
                  </td>
                  <td className="table-cell">
                    <div className="flex items-center gap-2">
                      <div className="h-2 w-16 rounded-full bg-gray-200 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-emerald-500"
                          style={{ width: `${agent.closingRate}%` }}
                        />
                      </div>
                      <span className="text-xs text-gray-500">{agent.closingRate}%</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
