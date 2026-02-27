'use client';

import { useState } from 'react';
import LeadScoreCard from './LeadScoreCard';
import type { Lead, Agent } from '@/hooks/useLeads';

interface LeadTableProps {
  leads: Lead[];
  agents: Agent[];
  loading?: boolean;
  onScoreLead?: (leadId: string) => void;
  onSendMessage?: (lead: Lead) => void;
  onScheduleShowing?: (lead: Lead) => void;
}

function TableSkeleton() {
  return (
    <div className="animate-pulse">
      {Array.from({ length: 5 }).map((_, i) => (
        <div key={i} className="flex items-center gap-4 border-b border-gray-100 px-6 py-4">
          <div className="h-4 w-32 rounded bg-gray-200" />
          <div className="h-4 w-20 rounded bg-gray-200" />
          <div className="h-4 w-16 rounded bg-gray-200" />
          <div className="h-4 w-28 rounded bg-gray-200" />
          <div className="h-4 w-24 rounded bg-gray-200" />
          <div className="h-4 w-24 rounded bg-gray-200" />
          <div className="h-4 w-20 rounded bg-gray-200" />
        </div>
      ))}
    </div>
  );
}

const STATUS_OPTIONS = ['all', 'new', 'active', 'under_contract', 'closed', 'cold', 'lost'] as const;
const INTENT_OPTIONS = ['all', 'high', 'medium', 'low', 'unscored'] as const;

export default function LeadTable({
  leads,
  agents,
  loading,
  onScoreLead,
  onSendMessage,
  onScheduleShowing,
}: LeadTableProps) {
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [intentFilter, setIntentFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');

  const agentMap = new Map(agents.map((a) => [a.id, a.name]));

  const filteredLeads = leads.filter((lead) => {
    if (statusFilter !== 'all' && lead.status !== statusFilter) return false;
    if (intentFilter !== 'all') {
      if (intentFilter === 'unscored' && lead.intent_label !== null) return false;
      if (intentFilter !== 'unscored' && lead.intent_label !== intentFilter) return false;
    }
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return (
        lead.name.toLowerCase().includes(q) ||
        (lead.email && lead.email.toLowerCase().includes(q)) ||
        lead.id.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const formatBudget = (min: number, max: number): string => {
    const fmt = (n: number) => {
      if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
      if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
      return `$${n}`;
    };
    if (min === 0 && max === 0) return 'N/A';
    return `${fmt(min)} - ${fmt(max)}`;
  };

  const formatDate = (dateStr: string | null): string => {
    if (!dateStr) return 'Never';
    const d = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - d.getTime();
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Yesterday';
    if (diffDays < 7) return `${diffDays}d ago`;
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  const statusBadgeClass = (status: string): string => {
    const map: Record<string, string> = {
      new: 'badge-new',
      active: 'badge-active',
      under_contract: 'badge-under_contract',
      closed: 'badge-completed',
      cold: 'badge-cold',
      lost: 'badge-cancelled',
    };
    return map[status] || 'badge-cold';
  };

  return (
    <div className="card">
      {/* Filters */}
      <div className="card-header">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <input
              type="text"
              placeholder="Search leads..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="input-field w-64"
            />
          </div>
          <div className="flex items-center gap-3">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="input-field w-auto"
            >
              {STATUS_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt === 'all' ? 'All Statuses' : opt.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase())}
                </option>
              ))}
            </select>
            <select
              value={intentFilter}
              onChange={(e) => setIntentFilter(e.target.value)}
              className="input-field w-auto"
            >
              {INTENT_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt === 'all' ? 'All Intents' : opt.charAt(0).toUpperCase() + opt.slice(1)}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        {loading ? (
          <TableSkeleton />
        ) : filteredLeads.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-gray-400">
            <svg className="h-12 w-12 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M15 19.128a9.38 9.38 0 002.625.372 9.337 9.337 0 004.121-.952 4.125 4.125 0 00-7.533-2.493M15 19.128v-.003c0-1.113-.285-2.16-.786-3.07M15 19.128v.106A12.318 12.318 0 018.624 21c-2.331 0-4.512-.645-6.374-1.766l-.001-.109a6.375 6.375 0 0111.964-3.07M12 6.375a3.375 3.375 0 11-6.75 0 3.375 3.375 0 016.75 0zm8.25 2.25a2.625 2.625 0 11-5.25 0 2.625 2.625 0 015.25 0z" />
            </svg>
            <p className="text-sm font-medium">No leads found</p>
            <p className="text-xs mt-1">Try adjusting your filters</p>
          </div>
        ) : (
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="table-header px-6 py-3">Name</th>
                <th className="table-header px-6 py-3">Status</th>
                <th className="table-header px-6 py-3">Intent Score</th>
                <th className="table-header px-6 py-3">Budget</th>
                <th className="table-header px-6 py-3">Agent</th>
                <th className="table-header px-6 py-3">Last Contact</th>
                <th className="table-header px-6 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {filteredLeads.map((lead) => (
                <tr key={lead.id} className="hover:bg-gray-50 transition-colors">
                  <td className="table-cell">
                    <div>
                      <p className="font-medium text-gray-900">{lead.name}</p>
                      <p className="text-xs text-gray-400 mt-0.5">{lead.email || lead.phone || lead.id}</p>
                    </div>
                  </td>
                  <td className="table-cell">
                    <span className={`badge ${statusBadgeClass(lead.status)}`}>
                      {lead.status.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase())}
                    </span>
                  </td>
                  <td className="table-cell">
                    <LeadScoreCard
                      score={lead.intent_score}
                      label={lead.intent_label}
                      confidence={lead.confidence}
                    />
                  </td>
                  <td className="table-cell">
                    <span className="text-gray-700">
                      {formatBudget(lead.budget_min, lead.budget_max)}
                    </span>
                  </td>
                  <td className="table-cell">
                    <span className="text-gray-700">
                      {lead.assigned_agent_id
                        ? agentMap.get(lead.assigned_agent_id) || lead.assigned_agent_id
                        : 'Unassigned'}
                    </span>
                  </td>
                  <td className="table-cell">
                    <span className="text-gray-500">{formatDate(lead.last_contacted)}</span>
                  </td>
                  <td className="table-cell">
                    <div className="flex items-center gap-1">
                      {onSendMessage && (
                        <button
                          onClick={() => onSendMessage(lead)}
                          className="btn-ghost"
                          title="Send Message"
                        >
                          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M21.75 6.75v10.5a2.25 2.25 0 01-2.25 2.25h-15a2.25 2.25 0 01-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0019.5 4.5h-15a2.25 2.25 0 00-2.25 2.25m19.5 0v.243a2.25 2.25 0 01-1.07 1.916l-7.5 4.615a2.25 2.25 0 01-2.36 0L3.32 8.91a2.25 2.25 0 01-1.07-1.916V6.75" />
                          </svg>
                        </button>
                      )}
                      {onScheduleShowing && (
                        <button
                          onClick={() => onScheduleShowing(lead)}
                          className="btn-ghost"
                          title="Schedule Showing"
                        >
                          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 012.25-2.25h13.5A2.25 2.25 0 0121 7.5v11.25m-18 0A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75m-18 0v-7.5A2.25 2.25 0 015.25 9h13.5A2.25 2.25 0 0121 11.25v7.5" />
                          </svg>
                        </button>
                      )}
                      {onScoreLead && !lead.intent_label && (
                        <button
                          onClick={() => onScoreLead(lead.id)}
                          className="btn-ghost text-brand-600"
                          title="Score Lead"
                        >
                          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09zM18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 00-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 002.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 002.455 2.456L21.75 6l-1.036.259a3.375 3.375 0 00-2.455 2.456z" />
                          </svg>
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Footer */}
      {!loading && filteredLeads.length > 0 && (
        <div className="border-t border-gray-200 px-6 py-3">
          <p className="text-sm text-gray-500">
            Showing {filteredLeads.length} of {leads.length} leads
          </p>
        </div>
      )}
    </div>
  );
}
