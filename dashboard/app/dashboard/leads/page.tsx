'use client';

import { useState, useCallback } from 'react';
import LeadTable from '@/components/LeadTable';
import { useLeads, type Lead } from '@/hooks/useLeads';

export default function LeadsPage() {
  const { leads, agents, loading, error, refetch, scoreLead, sendFollowUp, createLead } = useLeads();
  const [messageModal, setMessageModal] = useState<Lead | null>(null);
  const [showingModal, setShowingModal] = useState<Lead | null>(null);
  const [addModal, setAddModal] = useState(false);
  const [messageText, setMessageText] = useState('');
  const [sending, setSending] = useState(false);

  const handleScoreLead = useCallback(
    (leadId: string) => {
      scoreLead(leadId);
    },
    [scoreLead]
  );

  const handleSendMessage = useCallback((lead: Lead) => {
    setMessageModal(lead);
    setMessageText('');
  }, []);

  const handleScheduleShowing = useCallback((lead: Lead) => {
    setShowingModal(lead);
  }, []);

  const submitMessage = useCallback(async () => {
    if (!messageModal || !messageText.trim()) return;
    setSending(true);
    try {
      await sendFollowUp(
        messageModal.id,
        messageModal.assigned_agent_id || 'system',
        messageModal.channel_preference || 'email',
        messageText
      );
      setMessageModal(null);
      setMessageText('');
    } finally {
      setSending(false);
    }
  }, [messageModal, messageText, sendFollowUp]);

  const submitShowing = useCallback(async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!showingModal) return;

    const formData = new FormData(e.currentTarget);
    const scheduledAt = formData.get('scheduled_at') as string;
    const propertyId = formData.get('property_id') as string;

    if (!scheduledAt || !propertyId) return;

    setSending(true);
    try {
      const res = await fetch('/api/data/showings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          lead_id: showingModal.id,
          property_id: propertyId,
          agent_id: showingModal.assigned_agent_id || 'agent_001',
          scheduled_at: new Date(scheduledAt).toISOString(),
          duration_minutes: 30,
        }),
      });
      if (res.ok) {
        setShowingModal(null);
        await refetch();
      }
    } finally {
      setSending(false);
    }
  }, [showingModal, refetch]);

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <div className="rounded-lg bg-red-50 border border-red-200 px-6 py-4 max-w-md text-center">
          <p className="text-sm font-medium text-red-800">Failed to load leads</p>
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
          <h1 className="text-2xl font-bold text-gray-900">Leads</h1>
          <p className="text-sm text-gray-500 mt-1">
            Manage and track all your real estate leads
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={() => setAddModal(true)} className="btn-primary text-sm bg-emerald-600 hover:bg-emerald-700">
            <svg className="h-4 w-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
            </svg>
            + Add Lead
          </button>
          <button onClick={refetch} className="btn-secondary text-sm" disabled={loading}>
            <svg className={`h-4 w-4 mr-1.5 ${loading ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182" />
            </svg>
            Refresh
          </button>
        </div>
      </div>

      {/* Summary badges */}
      <div className="flex flex-wrap gap-2">
        <span className="badge bg-gray-100 text-gray-700">
          Total: {leads.length}
        </span>
        <span className="badge bg-blue-100 text-blue-700">
          Active: {leads.filter((l) => l.status === 'active').length}
        </span>
        <span className="badge bg-purple-100 text-purple-700">
          New: {leads.filter((l) => l.status === 'new').length}
        </span>
        <span className="badge bg-emerald-100 text-emerald-700">
          Under Contract: {leads.filter((l) => l.status === 'under_contract').length}
        </span>
        <span className="badge bg-gray-100 text-gray-500">
          Cold: {leads.filter((l) => l.status === 'cold').length}
        </span>
      </div>

      {/* Lead Table */}
      <LeadTable
        leads={leads}
        agents={agents}
        loading={loading}
        onScoreLead={handleScoreLead}
        onSendMessage={handleSendMessage}
        onScheduleShowing={handleScheduleShowing}
      />

      {/* Send Message Modal */}
      {messageModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900">
                Send Message to {messageModal.name}
              </h3>
              <button
                onClick={() => setMessageModal(null)}
                className="text-gray-400 hover:text-gray-600"
              >
                <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <div className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Channel: {messageModal.channel_preference || 'email'}
                </label>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Message
                </label>
                <textarea
                  value={messageText}
                  onChange={(e) => setMessageText(e.target.value)}
                  className="input-field h-32 resize-none"
                  placeholder="Type your message..."
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button onClick={() => setMessageModal(null)} className="btn-secondary">
                  Cancel
                </button>
                <button
                  onClick={submitMessage}
                  disabled={!messageText.trim() || sending}
                  className="btn-primary"
                >
                  {sending ? 'Sending...' : 'Send'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Schedule Showing Modal */}
      {showingModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900">
                Schedule Showing for {showingModal.name}
              </h3>
              <button
                onClick={() => setShowingModal(null)}
                className="text-gray-400 hover:text-gray-600"
              >
                <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <form onSubmit={submitShowing} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Property ID
                </label>
                <input
                  name="property_id"
                  type="text"
                  className="input-field"
                  placeholder="e.g., prop_001"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Date & Time
                </label>
                <input
                  name="scheduled_at"
                  type="datetime-local"
                  className="input-field"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Agent
                </label>
                <input
                  type="text"
                  className="input-field bg-gray-50"
                  value={
                    showingModal.assigned_agent_id
                      ? agents.find((a) => a.id === showingModal.assigned_agent_id)?.name || showingModal.assigned_agent_id
                      : 'Unassigned'
                  }
                  disabled
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button type="button" onClick={() => setShowingModal(null)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={sending} className="btn-primary">
                  {sending ? 'Scheduling...' : 'Schedule'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Lead Modal */}
      {addModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="w-full max-w-lg rounded-xl bg-white p-6 shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900">Add New Lead</h3>
              <button
                onClick={() => setAddModal(false)}
                className="text-gray-400 hover:text-gray-600"
              >
                <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                const fd = new FormData(e.currentTarget);
                const locationsRaw = (fd.get('preferred_locations') as string) || '';
                const locations = locationsRaw
                  .split(',')
                  .map((s) => s.trim())
                  .filter(Boolean);
                const data: Record<string, unknown> = {
                  name: fd.get('name') as string,
                };
                const email = fd.get('email') as string;
                if (email) data.email = email;
                const phone = fd.get('phone') as string;
                if (phone) data.phone = phone;
                const source = fd.get('source') as string;
                if (source) data.source = source;
                const budgetMin = fd.get('budget_min') as string;
                if (budgetMin) data.budget_min = Number(budgetMin);
                const budgetMax = fd.get('budget_max') as string;
                if (budgetMax) data.budget_max = Number(budgetMax);
                const propertyType = fd.get('property_type') as string;
                if (propertyType) data.property_type = propertyType;
                const bedroomsMin = fd.get('bedrooms_min') as string;
                if (bedroomsMin) data.bedrooms_min = Number(bedroomsMin);
                if (locations.length > 0) data.preferred_locations = locations;
                const assignedAgent = fd.get('assigned_agent_id') as string;
                if (assignedAgent) data.assigned_agent_id = assignedAgent;
                const channel = fd.get('channel_preference') as string;
                if (channel) data.channel_preference = channel;
                const notes = fd.get('notes') as string;
                if (notes) data.notes = notes;

                setSending(true);
                try {
                  await createLead(data as Partial<Lead>);
                  setAddModal(false);
                } finally {
                  setSending(false);
                }
              }}
              className="space-y-4"
            >
              {/* Name */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Name <span className="text-red-500">*</span>
                </label>
                <input name="name" type="text" className="input-field" placeholder="Full name" required />
              </div>

              {/* Email & Phone side by side */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
                  <input name="email" type="email" className="input-field" placeholder="email@example.com" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Phone</label>
                  <input name="phone" type="tel" className="input-field" placeholder="(555) 123-4567" />
                </div>
              </div>

              {/* Source */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Source</label>
                <select name="source" className="input-field" defaultValue="manual">
                  <option value="manual">Manual</option>
                  <option value="zillow">Zillow</option>
                  <option value="website">Website</option>
                  <option value="referral">Referral</option>
                  <option value="open_house">Open House</option>
                  <option value="facebook_ad">Facebook Ad</option>
                  <option value="realtor_com">Realtor.com</option>
                </select>
              </div>

              {/* Budget Min / Max side by side */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Budget Min ($)</label>
                  <input name="budget_min" type="number" min="0" className="input-field" placeholder="0" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Budget Max ($)</label>
                  <input name="budget_max" type="number" min="0" className="input-field" placeholder="0" />
                </div>
              </div>

              {/* Property Type */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Property Type</label>
                <select name="property_type" className="input-field" defaultValue="">
                  <option value="">-- Select --</option>
                  <option value="single_family">Single Family</option>
                  <option value="condo">Condo</option>
                  <option value="townhouse">Townhouse</option>
                  <option value="multi_family">Multi Family</option>
                </select>
              </div>

              {/* Bedrooms Min */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Bedrooms Min</label>
                <input name="bedrooms_min" type="number" min="0" className="input-field" placeholder="e.g., 2" />
              </div>

              {/* Preferred Locations */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Preferred Locations</label>
                <input
                  name="preferred_locations"
                  type="text"
                  className="input-field"
                  placeholder="Downtown, Suburbs, Westside (comma-separated)"
                />
              </div>

              {/* Assigned Agent */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Assigned Agent</label>
                <select name="assigned_agent_id" className="input-field" defaultValue="">
                  <option value="">-- Unassigned --</option>
                  {agents.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Channel Preference */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Channel Preference</label>
                <select name="channel_preference" className="input-field" defaultValue="email">
                  <option value="email">Email</option>
                  <option value="sms">SMS</option>
                  <option value="whatsapp">WhatsApp</option>
                  <option value="phone">Phone</option>
                </select>
              </div>

              {/* Notes */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Notes</label>
                <textarea name="notes" className="input-field h-20 resize-none" placeholder="Additional notes..." />
              </div>

              {/* Actions */}
              <div className="flex justify-end gap-3 pt-2">
                <button type="button" onClick={() => setAddModal(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={sending} className="btn-primary">
                  {sending ? 'Creating...' : 'Create Lead'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
