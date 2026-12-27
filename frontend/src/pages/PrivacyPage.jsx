import React from 'react';
import { motion } from 'framer-motion';
import { CalendarClock, CheckCircle2, KeyRound, Lock, UserX } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { ExplanationPanel } from '../components/ui/ExplanationPanel';
import { MetricCard } from '../components/ui/MetricCard';
import { NotificationBanner } from '../components/ui/NotificationBanner';
import { EmptyState, LoadingState } from '../components/ui/StatePanel';
import { StatusBadge } from '../components/ui/StatusBadge';

export function PrivacyPage({ privacyReport, loading }) {
  if (loading && !privacyReport) {
    return <LoadingState message="Loading Privacy Shield audit status..." />;
  }

  if (!privacyReport) {
    return (
      <EmptyState
        title="Privacy Shield Report Unavailable"
        message="Run Phase 3 Privacy Shield to inspect pseudonymization and leak scan results."
      />
    );
  }

  const idCats = privacyReport.identifiers_replaced_by_category || {};
  const checks = privacyReport.validation_checks || {};
  const leakPassed = Boolean(privacyReport.leak_scan?.passed);

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      <div>
        <h1 className="text-[30px] font-semibold tracking-tight text-[#202124]">
          Privacy Shield & Data Protection
        </h1>
        <p className="mt-1 text-sm text-[#737373]">
          HMAC-SHA256 pseudonymization, personal identifier removal, 90-year age capping, and patient-level date shifting.
        </p>
      </div>

      <NotificationBanner
        variant={leakPassed ? 'success' : 'error'}
        title={leakPassed ? 'Automated Privacy Leak Scan Passed' : 'Privacy Leak Scan Failed'}
        message={
          leakPassed
            ? `Scanned ${(privacyReport.leak_scan?.locations_scanned || []).length} locations (DuckDB secure_* tables and report artifacts) with 0 identifier leaks.`
            : 'One or more identifier leaks were detected.'
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Pseudonymized Patients"
          value={privacyReport.pseudonymized_patients.toLocaleString()}
          subtext="Deterministic HMAC-SHA256 IDs"
          icon={KeyRound}
          accent="blue"
        />
        <MetricCard
          label="Birth Dates Removed"
          value={privacyReport.birth_dates_removed_count.toLocaleString()}
          subtext={`Ages calculated: ${privacyReport.ages_calculated_count} (capped at 90: ${privacyReport.ages_capped_at_90_count})`}
          icon={UserX}
          accent="navy"
        />
        <MetricCard
          label="Dates Shifted"
          value={privacyReport.dates_shifted_count.toLocaleString()}
          subtext="Consistent per-patient day offset"
          icon={CalendarClock}
          accent="cyan"
        />
        <MetricCard
          label="Personal Fields Removed"
          value={privacyReport.personal_fields_removed_count.toLocaleString()}
          subtext="Names, SSNs, addresses, geo-coords"
          icon={Lock}
          accent="emerald"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Identifiers Replaced & Validation Checks</CardTitle>
            <CardDescription>Domain-separated pseudonyms across secure_* DuckDB tables</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {[
              ['Patient IDs Replaced (PAT_*)', idCats.patient?.toLocaleString() ?? '0'],
              ['Encounter IDs Replaced (ENC_*)', idCats.encounter?.toLocaleString() ?? '0'],
              ['Payer IDs Replaced (PAY_*)', idCats.payer?.toLocaleString() ?? '0'],
            ].map(([label, val]) => (
              <div
                key={label}
                className="flex items-center justify-between rounded-2xl bg-[#FAF7F0] px-4 py-2.5 border border-[#ECE7DA]"
              >
                <span className="font-semibold text-xs text-[#202020]">{label}</span>
                <span className="font-mono text-xs font-bold text-[#202020]">{val}</span>
              </div>
            ))}

            <div className="pt-2 space-y-2.5">
              {[
                ['Row-Count Parity (norm_* == secure_*)', checks.all_tables_match_norm_counts],
                ['Age Cap (<= 90 years) Enforced', checks.age_cap_enforced],
                ['Research Answer Invariance Under Date Shift', checks.research_answer_invariance],
                ['Automated Leak Scan Passed', leakPassed],
              ].map(([label, passed]) => (
                <div
                  key={label}
                  className="flex items-center justify-between rounded-2xl bg-[#FAF7F0] px-4 py-2.5 border border-[#ECE7DA]"
                >
                  <span className="flex items-center gap-2 font-semibold text-xs text-[#202020]">
                    <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                    {label}
                  </span>
                  <StatusBadge
                    label={passed ? 'Verified' : 'Failed'}
                    tone={passed ? 'success' : 'error'}
                  />
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <ExplanationPanel
          title="Privacy Engineering Architecture"
          description="How HEALTH KAVACH AI protects patient identity while preserving clinical research utility"
          items={[
            {
              label: 'HMAC-SHA256 Deterministic Pseudonymization',
              text: 'Uses an external environment secret (CLINIQ_HMAC_SECRET) to map original IDs to stable pseudonyms. The secret and date-shift offsets are never stored in DuckDB or exposed in APIs.',
            },
            {
              label: 'Domain Separation',
              text: 'Patient (PAT_), Encounter (ENC_), and Payer (PAY_) identifiers are hashed with distinct domain prefixes so identical raw IDs across domains cannot be correlated.',
            },
            {
              label: 'Consistent Patient-Level Date Shifting',
              text: 'Each patient receives one secret-derived day offset applied identically across all four tables, preserving chronological order and same-day relationships without altering derived age.',
            },
            {
              label: 'Why Clinical Codes Are Preserved',
              text: 'SNOMED, RxNorm, and LOINC codes are standardized medical vocabularies, not personal identifiers, and are preserved to enable cohort research.',
            },
            {
              label: 'Pseudonymization Is Not Complete Anonymization',
              text: 'Even with identifiers removed and dates shifted, longitudinal clinical trajectories can remain quasi-identifying; therefore, all query outputs enforce a minimum cohort threshold of 10 and differencing controls.',
            },
          ]}
        />
      </div>
    </motion.div>
  );
}
