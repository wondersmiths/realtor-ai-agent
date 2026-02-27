import { useState, useEffect, useCallback } from 'react';

export interface Showing {
  id: string;
  lead_id: string;
  property_id: string;
  agent_id: string;
  scheduled_at: string;
  duration_minutes: number;
  status: 'scheduled' | 'completed' | 'cancelled' | 'rescheduled';
  reminder_sent: boolean;
  notes: string | null;
  feedback: string | null;
  created_at: string;
}

export interface Property {
  id: string;
  address: string;
  city: string;
  state: string;
  zip_code: string;
  price: number;
  property_type: string;
  bedrooms: number;
  bathrooms: number;
  sqft: number;
  listing_status: string;
  listed_at: string;
}

export interface UseShowingsReturn {
  showings: Showing[];
  properties: Property[];
  loading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
  scheduleShowing: (data: {
    lead_id: string;
    property_id: string;
    agent_id: string;
    scheduled_at: string;
    duration_minutes?: number;
    notes?: string;
  }) => Promise<void>;
  cancelShowing: (showingId: string) => Promise<void>;
}

export function useShowings(): UseShowingsReturn {
  const [showings, setShowings] = useState<Showing[]>([]);
  const [properties, setProperties] = useState<Property[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const [showingsRes, propertiesRes] = await Promise.all([
        fetch('/api/data/showings'),
        fetch('/api/data/properties'),
      ]);

      if (!showingsRes.ok) {
        throw new Error(`Failed to fetch showings: ${showingsRes.status} ${showingsRes.statusText}`);
      }
      if (!propertiesRes.ok) {
        throw new Error(`Failed to fetch properties: ${propertiesRes.status} ${propertiesRes.statusText}`);
      }

      const showingsData = await showingsRes.json();
      const propertiesData = await propertiesRes.json();

      setShowings(showingsData.data ?? []);
      setProperties(propertiesData.data ?? []);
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

  const scheduleShowing = useCallback(async (data: {
    lead_id: string;
    property_id: string;
    agent_id: string;
    scheduled_at: string;
    duration_minutes?: number;
    notes?: string;
  }) => {
    try {
      const res = await fetch('/api/data/showings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
      if (!res.ok) {
        throw new Error(`Failed to schedule showing: ${res.status} ${res.statusText}`);
      }
      await fetchData();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to schedule showing';
      setError(message);
    }
  }, [fetchData]);

  const cancelShowing = useCallback(async (showingId: string) => {
    try {
      const res = await fetch(`/api/data/showings/${showingId}/cancel`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      });
      if (!res.ok) {
        throw new Error(`Failed to cancel showing: ${res.status} ${res.statusText}`);
      }
      await fetchData();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to cancel showing';
      setError(message);
    }
  }, [fetchData]);

  return { showings, properties, loading, error, refetch: fetchData, scheduleShowing, cancelShowing };
}
