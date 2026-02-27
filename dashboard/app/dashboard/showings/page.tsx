'use client';

import { useEffect, useMemo, useState, useCallback } from 'react';
import ShowingCalendar from '@/components/ShowingCalendar';
import { useShowings, type Showing } from '@/hooks/useShowings';

interface Lead {
  id: string;
  name: string;
}

interface Agent {
  id: string;
  name: string;
}

export default function ShowingsPage() {
  const { showings, properties, loading, error, refetch, cancelShowing } = useShowings();
  const [leads, setLeads] = useState<Lead[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [cancelConfirm, setCancelConfirm] = useState<Showing | null>(null);
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    Promise.all([
      fetch('/api/data/leads').then((r) => r.json()).then((d) => d.data ?? []),
      fetch('/api/data/agents').then((r) => r.json()).then((d) => d.data ?? []),
    ])
      .then(([leadsData, agentsData]) => {
        setLeads(leadsData);
        setAgents(agentsData);
      })
      .catch(() => {});
  }, []);

  const leadNames = useMemo(() => new Map(leads.map((l) => [l.id, l.name])), [leads]);
  const agentNames = useMemo(() => new Map(agents.map((a) => [a.id, a.name])), [agents]);
  const propertyLabels = useMemo(
    () =>
      new Map(
        properties.map((p) => [
          p.id,
          p.address ? `${p.address}, ${p.city || ''}` : p.id,
        ])
      ),
    [properties]
  );

  const stats = useMemo(() => {
    const scheduled = showings.filter((s) => s.status === 'scheduled').length;
    const completed = showings.filter((s) => s.status === 'completed').length;
    const cancelled = showings.filter((s) => s.status === 'cancelled').length;
    const today = showings.filter((s) => {
      const d = new Date(s.scheduled_at);
      const now = new Date();
      return (
        d.getDate() === now.getDate() &&
        d.getMonth() === now.getMonth() &&
        d.getFullYear() === now.getFullYear() &&
        s.status !== 'cancelled'
      );
    }).length;
    return { scheduled, completed, cancelled, today };
  }, [showings]);

  const handleCancel = useCallback((showing: Showing) => {
    setCancelConfirm(showing);
  }, []);

  const confirmCancel = useCallback(async () => {
    if (!cancelConfirm) return;
    setCancelling(true);
    try {
      await cancelShowing(cancelConfirm.id);
      setCancelConfirm(null);
    } finally {
      setCancelling(false);
    }
  }, [cancelConfirm, cancelShowing]);

  const handleReschedule = useCallback((showing: Showing) => {
    // For now, show an alert; could be expanded to a full modal
    const newDate = prompt(
      'Enter new date/time (YYYY-MM-DDTHH:MM):',
      new Date(showing.scheduled_at).toISOString().slice(0, 16)
    );
    if (newDate) {
      fetch(`/api/data/showings/${showing.id}/reschedule`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scheduled_at: new Date(newDate).toISOString() }),
      }).then(() => refetch());
    }
  }, [refetch]);

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <div className="rounded-lg bg-red-50 border border-red-200 px-6 py-4 max-w-md text-center">
          <p className="text-sm font-medium text-red-800">Failed to load showings</p>
          <p className="text-xs text-red-600 mt-1">{error}</p>
          <button onClick={refetch} className="btn-primary mt-4 text-xs">
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Showings</h1>
          <p className="text-sm text-gray-500 mt-1">
            Manage property showings and appointments
          </p>
        </div>
        <button onClick={refetch} className="btn-secondary text-sm" disabled={loading}>
          <svg className={`h-4 w-4 mr-1.5 ${loading ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182" />
          </svg>
          Refresh
        </button>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div className="stat-card">
          <p className="text-sm text-gray-500">Today</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{stats.today}</p>
        </div>
        <div className="stat-card">
          <p className="text-sm text-gray-500">Scheduled</p>
          <p className="text-2xl font-bold text-blue-600 mt-1">{stats.scheduled}</p>
        </div>
        <div className="stat-card">
          <p className="text-sm text-gray-500">Completed</p>
          <p className="text-2xl font-bold text-emerald-600 mt-1">{stats.completed}</p>
        </div>
        <div className="stat-card">
          <p className="text-sm text-gray-500">Cancelled</p>
          <p className="text-2xl font-bold text-gray-400 mt-1">{stats.cancelled}</p>
        </div>
      </div>

      {/* Calendar */}
      <ShowingCalendar
        showings={showings}
        leadNames={leadNames}
        propertyLabels={propertyLabels}
        agentNames={agentNames}
        loading={loading}
        onReschedule={handleReschedule}
        onCancel={handleCancel}
      />

      {/* Cancel Confirmation Modal */}
      {cancelConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="w-full max-w-sm rounded-xl bg-white p-6 shadow-2xl">
            <h3 className="text-lg font-semibold text-gray-900">Cancel Showing</h3>
            <p className="text-sm text-gray-500 mt-2">
              Are you sure you want to cancel showing{' '}
              <span className="font-medium text-gray-700">{cancelConfirm.id}</span>?
              This action cannot be undone.
            </p>
            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setCancelConfirm(null)}
                className="btn-secondary"
                disabled={cancelling}
              >
                Keep
              </button>
              <button
                onClick={confirmCancel}
                disabled={cancelling}
                className="inline-flex items-center justify-center rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition-colors hover:bg-red-700 disabled:opacity-50"
              >
                {cancelling ? 'Cancelling...' : 'Cancel Showing'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
