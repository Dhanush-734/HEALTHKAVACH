import { useCallback, useEffect, useState } from 'react';
import {
  extractApiError,
  fetchChallengeResult,
  fetchHealth,
  fetchIngestionFiles,
  fetchIngestionReport,
  fetchNormalizationQuality,
  fetchNormalizationReport,
  fetchPrivacyReport,
  fetchResearchStatus,
  fetchSystemArchitecture,
} from '../services/api';

function unwrap(settled) {
  return settled.status === 'fulfilled' ? settled.value : null;
}

/**
 * Loads live telemetry across Phases 0-4 with explicit challenge loading/error tracking.
 */
export function usePlatformOverview() {
  const [data, setData] = useState({
    health: null,
    architecture: null,
    ingestionReport: null,
    ingestionFiles: null,
    normalizationReport: null,
    normalizationQuality: null,
    privacyReport: null,
    researchStatus: null,
    challengeResult: null,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [challengeError, setChallengeError] = useState(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    setChallengeError(null);
    try {
      const results = await Promise.allSettled([
        fetchHealth(),
        fetchSystemArchitecture(),
        fetchIngestionReport(),
        fetchIngestionFiles(),
        fetchNormalizationReport(),
        fetchNormalizationQuality(),
        fetchPrivacyReport(),
        fetchResearchStatus(),
        fetchChallengeResult(),
      ]);

      const [
        healthRes,
        archRes,
        ingReportRes,
        ingFilesRes,
        normReportRes,
        normQualRes,
        privReportRes,
        resStatusRes,
        challengeRes,
      ] = results;

      if (healthRes.status === 'rejected') {
        setError(extractApiError(healthRes.reason));
      }
      if (challengeRes.status === 'rejected') {
        setChallengeError(
          extractApiError(challengeRes.reason, 'Failed to fetch research challenge result.')
        );
      }

      setData({
        health: unwrap(healthRes),
        architecture: unwrap(archRes),
        ingestionReport: unwrap(ingReportRes),
        ingestionFiles: unwrap(ingFilesRes),
        normalizationReport: unwrap(normReportRes),
        normalizationQuality: unwrap(normQualRes),
        privacyReport: unwrap(privReportRes),
        researchStatus: unwrap(resStatusRes),
        challengeResult: unwrap(challengeRes),
      });
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { ...data, loading, error, challengeError, refresh };
}
