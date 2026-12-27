import { useCallback, useEffect, useState } from 'react';
import { fetchHealth, fetchSystemArchitecture } from '../services/api';

/**
 * Polls or refreshes Phase 0 health and architecture endpoints from FastAPI.
 */
export function useSystemStatus() {
  const [health, setHealth] = useState(null);
  const [architecture, setArchitecture] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthData, archData] = await Promise.all([
        fetchHealth(),
        fetchSystemArchitecture(),
      ]);
      setHealth(healthData);
      setArchitecture(archData);
    } catch (err) {
      const message =
        err?.response?.data?.detail ||
        err?.message ||
        'Unable to reach HEALTH KAVACH AI backend service.';
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { health, architecture, loading, error, refresh };
}
