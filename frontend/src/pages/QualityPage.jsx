import React from 'react';
import { motion } from 'framer-motion';
import { Activity, CheckCircle2, CopyMinus, FlaskConical, Pill } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { DataTable } from '../components/ui/DataTable';
import { ExplanationPanel } from '../components/ui/ExplanationPanel';
import { MetricCard } from '../components/ui/MetricCard';
import { EmptyState, LoadingState } from '../components/ui/StatePanel';

const TABLE_QUALITY_COLUMNS = [
  {
    key: 'table_name',
    label: 'Table',
    render: (r) => <span className="font-mono text-xs font-bold">norm_{r.table_name}</span>,
  },
  { key: 'completeness', label: 'Completeness', render: (r) => `${(r.completeness * 100).toFixed(2)}%` },
  { key: 'validity', label: 'Validity', render: (r) => `${(r.validity * 100).toFixed(2)}%` },
  { key: 'consistency', label: 'Consistency', render: (r) => `${(r.consistency * 100).toFixed(2)}%` },
  { key: 'missing_cells', label: 'Blank/Optional Cells', render: (r) => r.missing_cells.toLocaleString() },
];

export function QualityPage({ normalizationReport, normalizationQuality, loading }) {
  if (loading && !normalizationQuality) {
    return <LoadingState message="Loading normalization quality metrics..." />;
  }

  if (!normalizationQuality || !normalizationReport) {
    return (
      <EmptyState
        title="Data Quality Report Unavailable"
        message="Run Phase 2 normalization to generate quality intelligence metrics."
      />
    );
  }

  const totals = normalizationReport.totals || {};
  const formulas = normalizationQuality.formulas || {};

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      <div>
        <h1 className="text-[30px] font-semibold tracking-tight text-[#202124]">
          Data Quality Intelligence
        </h1>
        <p className="mt-1 text-sm text-[#737373]">
          Formula-documented completeness, validity, consistency, and terminology metrics from Phase 2 normalization.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Completeness"
          value={`${(normalizationQuality.overall_completeness * 100).toFixed(2)}%`}
          subtext="Non-blank cells across expected columns"
          icon={Activity}
          accent="blue"
          tooltip={formulas.completeness}
        />
        <MetricCard
          label="Validity"
          value={`${(normalizationQuality.overall_validity * 100).toFixed(2)}%`}
          subtext="Retained rows passing date & unit rules"
          icon={CheckCircle2}
          accent="emerald"
          tooltip={formulas.validity}
        />
        <MetricCard
          label="Consistency"
          value={`${(normalizationQuality.overall_consistency * 100).toFixed(2)}%`}
          subtext="Rows conforming to canonical standards"
          icon={FlaskConical}
          accent="cyan"
          tooltip={formulas.consistency}
        />
        <MetricCard
          label="Terminology Resolution"
          value={`${(normalizationQuality.terminology_resolution_rate * 100).toFixed(2)}%`}
          subtext={`${(totals.medications_unresolved ?? 0).toLocaleString()} unresolved med rows`}
          icon={Pill}
          accent="amber"
          tooltip={formulas.terminology_resolution_rate}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <MetricCard
          label="Exact Duplicates Removed"
          value={(totals.duplicate_rows_removed ?? 0).toLocaleString()}
          subtext="Identical source rows removed; repeated labs preserved"
          icon={CopyMinus}
          accent="amber"
        />
        <MetricCard
          label="Unit Conversions Applied"
          value={(totals.unit_conversions_count ?? 0).toLocaleString()}
          subtext={`Unknown units rejected: ${(totals.unknown_units_rejected ?? 0).toLocaleString()}`}
          icon={FlaskConical}
          accent="blue"
        />
        <MetricCard
          label="Dates Standardized"
          value={(totals.dates_normalized_count ?? 0).toLocaleString()}
          subtext="Timestamps normalized to YYYY-MM-DD without TZ shift"
          icon={Activity}
          accent="cyan"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle>Per-Table Quality Breakdown</CardTitle>
            <CardDescription>
              Blank optional fields (e.g., ongoing STOP dates, text observation units) are preserved, not imputed
            </CardDescription>
          </CardHeader>
          <CardContent>
            <DataTable
              columns={TABLE_QUALITY_COLUMNS}
              rows={normalizationQuality.tables.map((t) => ({ ...t, id: t.table_name }))}
            />
          </CardContent>
        </Card>

        <div className="lg:col-span-5">
          <ExplanationPanel
            title="How Each Metric Is Calculated"
            description="Transparent formulas directly from the backend Quality Analyzer (not clinical accuracy scores)"
            items={[
              { label: 'Completeness', text: formulas.completeness || 'N/A' },
              { label: 'Validity', text: formulas.validity || 'N/A' },
              { label: 'Consistency', text: formulas.consistency || 'N/A' },
              { label: 'Terminology Resolution Rate', text: formulas.terminology_resolution_rate || 'N/A' },
            ]}
          />
        </div>
      </div>
    </motion.div>
  );
}
