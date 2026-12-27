import axios from 'axios';

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const apiClient = axios.create({
  baseURL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export function extractApiError(err, fallback = 'Unable to communicate with HEALTH KAVACH AI backend.') {
  return err?.response?.data?.detail || err?.message || fallback;
}

// Phase 0 — System & Health
export const fetchHealth = async () => (await apiClient.get('/health')).data;
export const fetchSystemArchitecture = async () => (await apiClient.get('/system/architecture')).data;

// Phase 1 — Ingestion
export const fetchIngestionStatus = async () => (await apiClient.get('/ingestion/status')).data;
export const fetchIngestionReport = async () => (await apiClient.get('/ingestion/report')).data;
export const fetchIngestionFiles = async () => (await apiClient.get('/ingestion/files')).data;

// Phase 2 — Normalization & Quality
export const fetchNormalizationStatus = async () => (await apiClient.get('/normalization/status')).data;
export const fetchNormalizationReport = async () => (await apiClient.get('/normalization/report')).data;
export const fetchNormalizationQuality = async () => (await apiClient.get('/normalization/quality')).data;

// Phase 3 — Privacy Shield
export const fetchPrivacyStatus = async () => (await apiClient.get('/privacy/status')).data;
export const fetchPrivacyReport = async () => (await apiClient.get('/privacy/report')).data;

// Phase 4 — Research Intelligence & Safe Aggregate Queries
export const fetchResearchStatus = async () => (await apiClient.get('/research/status')).data;
export const fetchChallengeResult = async () => (await apiClient.get('/research/challenge-result')).data;
export const fetchResearchExplanation = async () => (await apiClient.get('/research/explanation')).data;
export const fetchResearchFilters = async () => (await apiClient.get('/research/filters')).data;
export const fetchResearchLedger = async () => (await apiClient.get('/research/ledger')).data;

export const queryAggregateDiagnosis = async (params) =>
  (await apiClient.get('/research/aggregate/diagnosis', { params })).data;

export const queryAggregateMedication = async (params) =>
  (await apiClient.get('/research/aggregate/medication', { params })).data;

export const queryAggregateLab = async (params) =>
  (await apiClient.get('/research/aggregate/lab', { params })).data;
