'use client';

import { useMemo, useState } from 'react';
import type { Showing } from '@/hooks/useShowings';

interface ShowingCalendarProps {
  showings: Showing[];
  leadNames?: Map<string, string>;
  propertyLabels?: Map<string, string>;
  agentNames?: Map<string, string>;
  loading?: boolean;
  onReschedule?: (showing: Showing) => void;
  onCancel?: (showing: Showing) => void;
}

type ViewMode = 'upcoming' | 'past' | 'all';

function ShowingSkeleton() {
  return (
    <div className="animate-pulse space-y-4">
      {Array.from({ length: 3 }).map((_, i) => (
        <div key={i} className="rounded-lg border border-gray-200 p-4">
          <div className="flex items-center justify-between">
            <div className="h-4 w-32 rounded bg-gray-200" />
            <div className="h-4 w-20 rounded bg-gray-200" />
          </div>
          <div className="mt-3 space-y-2">
            <div className="h-3 w-48 rounded bg-gray-200" />
            <div className="h-3 w-36 rounded bg-gray-200" />
          </div>
        </div>
      ))}
    </div>
  );
}

export default function ShowingCalendar({
  showings,
  leadNames = new Map(),
  propertyLabels = new Map(),
  agentNames = new Map(),
  loading,
  onReschedule,
  onCancel,
}: ShowingCalendarProps) {
  const [viewMode, setViewMode] = useState<ViewMode>('upcoming');

  const now = new Date();

  const filteredShowings = useMemo(() => {
    let filtered = [...showings];

    if (viewMode === 'upcoming') {
      filtered = filtered.filter(
        (s) => new Date(s.scheduled_at) >= now && s.status !== 'cancelled'
      );
    } else if (viewMode === 'past') {
      filtered = filtered.filter(
        (s) => new Date(s.scheduled_at) < now || s.status === 'completed'
      );
    }

    filtered.sort((a, b) => {
      const da = new Date(a.scheduled_at).getTime();
      const db = new Date(b.scheduled_at).getTime();
      return viewMode === 'past' ? db - da : da - db;
    });

    return filtered;
  }, [showings, viewMode, now]);

  // Group by date
  const groupedShowings = useMemo(() => {
    const groups: Map<string, Showing[]> = new Map();
    for (const showing of filteredShowings) {
      const date = new Date(showing.scheduled_at).toLocaleDateString('en-US', {
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric',
      });
      if (!groups.has(date)) {
        groups.set(date, []);
      }
      groups.get(date)!.push(showing);
    }
    return groups;
  }, [filteredShowings]);

  const statusBadge = (status: string) => {
    const map: Record<string, string> = {
      scheduled: 'badge-scheduled',
      completed: 'badge-completed',
      cancelled: 'badge-cancelled',
      rescheduled: 'bg-orange-100 text-orange-800',
    };
    return map[status] || 'badge-cold';
  };

  const formatTime = (dateStr: string): string => {
    return new Date(dateStr).toLocaleTimeString('en-US', {
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
    });
  };

  const isToday = (dateStr: string): boolean => {
    const d = new Date(dateStr);
    return (
      d.getDate() === now.getDate() &&
      d.getMonth() === now.getMonth() &&
      d.getFullYear() === now.getFullYear()
    );
  };

  return (
    <div className="card">
      <div className="card-header">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-gray-900">Showings</h3>
          <div className="flex items-center gap-1 rounded-lg bg-gray-100 p-1">
            {(['upcoming', 'past', 'all'] as ViewMode[]).map((mode) => (
              <button
                key={mode}
                onClick={() => setViewMode(mode)}
                className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                  viewMode === mode
                    ? 'bg-white text-gray-900 shadow-sm'
                    : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                {mode.charAt(0).toUpperCase() + mode.slice(1)}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="card-body">
        {loading ? (
          <ShowingSkeleton />
        ) : filteredShowings.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-gray-400">
            <svg className="h-12 w-12 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 012.25-2.25h13.5A2.25 2.25 0 0121 7.5v11.25m-18 0A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75m-18 0v-7.5A2.25 2.25 0 015.25 9h13.5A2.25 2.25 0 0121 11.25v7.5" />
            </svg>
            <p className="text-sm font-medium">No showings found</p>
            <p className="text-xs mt-1">
              {viewMode === 'upcoming'
                ? 'No upcoming showings scheduled'
                : viewMode === 'past'
                ? 'No past showings'
                : 'No showings available'}
            </p>
          </div>
        ) : (
          <div className="space-y-6">
            {Array.from(groupedShowings.entries()).map(([dateLabel, dayShowings]) => (
              <div key={dateLabel}>
                <div className="flex items-center gap-3 mb-3">
                  <h4 className="text-sm font-semibold text-gray-700">{dateLabel}</h4>
                  {dayShowings.some((s) => isToday(s.scheduled_at)) && (
                    <span className="badge bg-brand-100 text-brand-700">Today</span>
                  )}
                  <div className="flex-1 border-t border-gray-200" />
                </div>
                <div className="space-y-3">
                  {dayShowings.map((showing) => (
                    <div
                      key={showing.id}
                      className={`rounded-lg border p-4 transition-colors hover:bg-gray-50 ${
                        showing.status === 'cancelled'
                          ? 'border-gray-200 bg-gray-50 opacity-60'
                          : isToday(showing.scheduled_at)
                          ? 'border-brand-200 bg-brand-50/30'
                          : 'border-gray-200'
                      }`}
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex items-center gap-3">
                          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-50 text-brand-600 text-sm font-bold">
                            {formatTime(showing.scheduled_at).split(':')[0]}
                          </div>
                          <div>
                            <p className="text-sm font-medium text-gray-900">
                              {formatTime(showing.scheduled_at)} ({showing.duration_minutes} min)
                            </p>
                            <p className="text-xs text-gray-500 mt-0.5">
                              {propertyLabels.get(showing.property_id) || showing.property_id}
                            </p>
                          </div>
                        </div>
                        <span className={`badge ${statusBadge(showing.status)}`}>
                          {showing.status.charAt(0).toUpperCase() + showing.status.slice(1)}
                        </span>
                      </div>

                      <div className="mt-3 flex items-center gap-4 text-xs text-gray-500">
                        <span>
                          Lead: {leadNames.get(showing.lead_id) || showing.lead_id}
                        </span>
                        <span>
                          Agent: {agentNames.get(showing.agent_id) || showing.agent_id}
                        </span>
                      </div>

                      {showing.notes && (
                        <p className="mt-2 text-xs text-gray-500 italic">{showing.notes}</p>
                      )}

                      {showing.feedback && (
                        <div className="mt-2 rounded-md bg-emerald-50 px-3 py-2">
                          <p className="text-xs text-emerald-700">
                            <span className="font-medium">Feedback:</span> {showing.feedback}
                          </p>
                        </div>
                      )}

                      {showing.status === 'scheduled' && (
                        <div className="mt-3 flex items-center gap-2">
                          {onReschedule && (
                            <button
                              onClick={() => onReschedule(showing)}
                              className="btn-ghost text-xs"
                            >
                              Reschedule
                            </button>
                          )}
                          {onCancel && (
                            <button
                              onClick={() => onCancel(showing)}
                              className="btn-ghost text-xs text-red-600 hover:text-red-700 hover:bg-red-50"
                            >
                              Cancel
                            </button>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
