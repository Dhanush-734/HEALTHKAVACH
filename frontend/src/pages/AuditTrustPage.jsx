import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, FileCheck2, ShieldCheck } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { DataTable } from '../components/ui/DataTable';
import { ExplanationPanel } from '../components/ui/ExplanationPanel';
import { MetricCard } from '../components/ui/MetricCard';
import { EmptyState, LoadingState } from '../components/ui/StatePanel';
import { StatusBadge } from '../components/ui/StatusBadge';
import { fetchResearchLedger } from '../services/api';
import { formatUtcTimestamp } from '../utils/cn';

const LEDGER_COLUMNS = [
  {
    key: 'timestamp_utc',
    label: 'Timestamp',
    render: (r) => <span className="font-mono text-xs">{formatUtcTimestamp(r.timestamp_utc)}</span>,
  },
  {
    key: 'query_type',
    label: 'Query Type',
    render: (r) => <span className="font-mono text-xs font-bold">{r.query_type}</span>,
  },
  {
    key: 'base_target',
    label: 'Target Code/Drug',
    render: (r) => <span className="font-mono text-xs">{r.base_target}</span>,
  },
  {
    key: 'query_fingerprint',
    label: 'SHA-256 Fingerprint',
    render: (r) => <code className="text-xs text-[#777777]">{r.query_fingerprint}</code>,
  },
  {
    key: 'decision',
    label: 'Decision',
    render: (r) => <StatusBadge label={r.decision} tone={r.suppressed ? 'warning' : 'success'} />,
  },
];

export function AuditTrustPage({
  ingestionReport,
  normalizationReport,
  privacyReport,
  researchStatus,
}) {
  const [ledger, setLedger] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    fetchResearchLedger()
      .then((res) => {
        if (active) setLedger(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const reports = [
    { name: 'Phase 1 Ingestion Report', status: ingestionReport?.status || 'missing', runId: ingestionReport?.run_id },
    { name: 'Phase 2 Normalization Report', status: normalizationReport?.status || 'missing', runId: normalizationReport?.run_id },
    { name: 'Phase 3 Privacy Report', status: privacyReport?.status || 'missing', runId: privacyReport?.run_id },
    {
      name: 'Phase 4 Research Report',
      status: researchStatus?.latest_report_available ? 'completed' : 'missing',
      runId: researchStatus?.latest_run_id,
    },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      <div>
        <h1 className="text-[30px] font-semibold tracking-tight text-[#202124]">
          Audit, Governance & Trust
        </h1>
        <p className="mt-1 text-sm text-[#737373]">
          Pipeline audit report status, privacy leak scan verification, safe query ledger activity, and explicit system limitations.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {reports.map((rep) => (
          <Card key={rep.name}>
            <CardContent className="space-y-2 pt-5">
              <div className="flex items-center justify-between">
                <FileCheck2 className="h-4 w-4 text-[#202020]" />
                <StatusBadge
                  label={rep.status === 'completed' ? 'Verified' : rep.status}
                  tone={rep.status === 'completed' ? 'success' : 'neutral'}
                />
              </div>
              <p className="text-sm font-bold text-[#202020]">{rep.name}</p>
              <p className="font-mono text-xs text-[#777777]">{rep.runId || 'Not executed'}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MetricCard
          label="Ledger Queries Logged"
          value={ledger ? ledger.total_entries.toLocaleString() : '0'}
          subtext="Safe fingerprint metadata only"
          icon={FileCheck2}
          accent="blue"
        />
        <MetricCard
          label="Permitted Queries"
          value={ledger ? ledger.permitted_count.toLocaleString() : '0'}
          subtext="Met threshold & differencing rules"
          icon={ShieldCheck}
          accent="emerald"
        />
        <MetricCard
          label="Suppressed Queries"
          value={ledger ? ledger.suppressed_count.toLocaleString() : '0'}
          subtext="Threshold (<10) or differencing guard"
          icon={AlertTriangle}
          accent="amber"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Safe Query Ledger Activity</CardTitle>
          <CardDescription>
            Records query fingerprints, timestamps, and disclosure decisions without storing patient IDs or suppressed counts
          </CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <LoadingState message="Loading query ledger..." />
          ) : ledger?.recent_entries?.length ? (
            <DataTable
              columns={LEDGER_COLUMNS}
              rows={ledger.recent_entries.map((e, i) => ({ ...e, id: `${e.query_fingerprint}-${i}` }))}
            />
          ) : (
            <EmptyState
              title="No Query Ledger Entries"
              message="Execute a research or Query Studio query to inspect disclosure ledger activity."
            />
          )}
        </CardContent>
      </Card>

      <ExplanationPanel
        title="System Limitations & Engineering Transparency"
        description="Honest boundaries of the current platform"
        items={[
          {
            label: 'Unresolved Medication Mappings',
            text: 'Medications lacking a verified RxNorm code or standard clinical drug strength/form structure are classified as unresolved rather than guessed, and are excluded from metformin cohort matching.',
          },
          {
            label: 'Stateful Heuristic Differencing Protection',
            text: 'QueryLedger enforces a minimum cohort threshold of 10, limits demographic refinements, and blocks narrow subtraction deltas. It is NOT formal differential privacy (no calibrated Laplace/Gaussian noise).',
          },
          {
            label: 'Pseudonymization Is Not Complete Anonymization',
            text: 'HMAC-SHA256 removes direct identifiers and shifts dates, but longitudinal clinical trajectories can remain quasi-identifying; therefore, patient-level records are never exposed via the API.',
          },
          {
            label: 'Synthetic-Data-Only Validation',
            text: 'All automated tests and hackathon dataset runs operate exclusively on synthetic Coherent/Synthea-style data; no real patient records or clinical diagnoses are used.',
          },
        ]}
      />
    </motion.div>
  );
}
