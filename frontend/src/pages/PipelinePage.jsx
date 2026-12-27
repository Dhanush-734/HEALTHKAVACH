import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  Database,
  FileText,
  FlaskConical,
  Layers,
  Lock,
  Share2,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { DataTable } from '../components/ui/DataTable';
import { EmptyState, LoadingState } from '../components/ui/StatePanel';
import {
  PastelWaveAccent,
  STAGE_THEMES,
  StageStatusPill,
  formatIntegerCount as formatCount,
} from '../components/ui/StageVisuals';
import { StatusBadge } from '../components/ui/StatusBadge';
import { cn, formatUtcTimestamp } from '../utils/cn';

const INGESTION_FILE_COLUMNS = [
  {
    key: 'source_file',
    label: 'Source File',
    render: (r) => <span className="font-mono text-xs font-bold">{r.source_file}</span>,
  },
  {
    key: 'total_input_rows',
    label: 'Input Rows',
    render: (r) => formatCount(r.total_input_rows),
  },
  {
    key: 'accepted_rows',
    label: 'Accepted',
    render: (r) => formatCount(r.accepted_rows),
  },
  {
    key: 'rejected_rows',
    label: 'Rejected',
    render: (r) => formatCount(r.rejected_rows),
  },
  {
    key: 'status',
    label: 'Status',
    render: (r) => (
      <StatusBadge label={r.status} tone={r.status === 'completed' ? 'success' : 'error'} />
    ),
  },
];

function ResearchCohortMiniBars({ stageMetrics, suppressed }) {
  if (suppressed) {
    return (
      <div className="flex items-end gap-1.5 opacity-60" title="Stage cohort bars suppressed below threshold">
        <span className="h-3 w-3 rounded-t-md bg-[#D6A5CB]" />
        <span className="h-5 w-3 rounded-t-md bg-[#C482BA]" />
        <span className="h-7 w-3 rounded-t-md bg-[#6245D9]" />
      </div>
    );
  }

  const t2d = stageMetrics?.t2d_diagnosed_patients?.count;
  const met18 = stageMetrics?.age_18_plus_eligible_patients?.count;
  const finalQual = stageMetrics?.final_qualifying_patients?.count;
  const hasRealFunnel =
    typeof t2d === 'number' && typeof met18 === 'number' && typeof finalQual === 'number' && t2d > 0;

  if (!hasRealFunnel) {
    return (
      <div className="flex items-end gap-1.5 opacity-65" aria-hidden="true">
        <span className="h-3.5 w-3 rounded-t-md bg-[#E1B9DA] border border-white/70" />
        <span className="h-6 w-3 rounded-t-md bg-[#CC8FC9] border border-white/70" />
        <span className="h-9 w-3 rounded-t-md bg-[#9F7AEA] border border-white/70" />
      </div>
    );
  }

  const bars = [
    { label: `Type 2 Diabetes: ${formatCount(t2d)}`, value: t2d, color: 'bg-[#DFC1DF]' },
    { label: `Metformin + 18+: ${formatCount(met18)}`, value: met18, color: 'bg-[#C49AE0]' },
    { label: `HbA1c > 5.7% Later: ${formatCount(finalQual)}`, value: finalQual, color: 'bg-[#6245D9]' },
  ];

  return (
    <div
      className="flex items-end gap-1.5"
      aria-label="Real research cohort funnel progression"
      title={bars.map((b) => b.label).join(' | ')}
    >
      {bars.map((bar) => {
        const pct = Math.max(24, Math.round((bar.value / t2d) * 100));
        return (
          <div
            key={bar.label}
            title={bar.label}
            style={{ height: `${Math.max(12, Math.round((pct / 100) * 40))}px` }}
            className={cn('w-3 rounded-t-md border border-white/60 transition-all', bar.color)}
          />
        );
      })}
    </div>
  );
}

export function PipelinePage({
  ingestionReport,
  normalizationReport,
  privacyReport,
  researchStatus,
  challengeResult,
  loading,
}) {
  const [selectedStageId, setSelectedStageId] = useState('ingestion');

  if (loading && !ingestionReport) {
    return <LoadingState message="Loading pipeline stage telemetry..." />;
  }

  const totalSecureRows = privacyReport?.table_counts
    ? Object.values(privacyReport.table_counts).reduce((a, b) => a + b, 0)
    : null;

  const privacyInputRows =
    normalizationReport?.totals?.normalized_retained_rows ?? totalSecureRows;

  const challengeInfo = challengeResult?.challenge_result;
  const challengeCount = challengeInfo?.count;
  const challengeSuppressed = Boolean(challengeInfo?.suppressed);

  const privacyStatus =
    privacyReport?.status === 'completed' && privacyReport?.leak_scan?.passed
      ? 'completed'
      : privacyReport?.status === 'failed' ||
        (privacyReport?.leak_scan && !privacyReport.leak_scan.passed)
      ? 'failed'
      : privacyReport?.status || 'pending';

  const researchStageStatus = challengeSuppressed
    ? 'suppressed'
    : researchStatus?.secure_tables_ready && challengeInfo
    ? 'completed'
    : 'pending';

  const stages = [
    {
      id: 'ingestion',
      step: 'Stage 1',
      title: 'Ingestion',
      subtitle: 'Import & validate clinical CSVs',
      icon: Database,
      themeKey: 'yellow',
      status: ingestionReport?.status || 'pending',
      inputRecords: formatCount(ingestionReport?.totals?.total_input_rows),
      outputRecords: formatCount(ingestionReport?.totals?.accepted_rows),
      duration: ingestionReport ? `${ingestionReport.duration_seconds}s` : 'N/A',
      lastRun: formatUtcTimestamp(ingestionReport?.finished_at_utc),
      validation: ingestionReport
        ? `Accepted: ${formatCount(ingestionReport.totals.accepted_rows)} | Rejected: ${formatCount(
            ingestionReport.totals.rejected_rows
          )} (INPUT = ACCEPTED + REJECTED)`
        : 'Awaiting ingestion run',
      reportFile: 'reports/ingestion_report.json & reports/rejected_rows.csv',
      tableTarget: 'raw_*',
    },
    {
      id: 'normalization',
      step: 'Stage 2',
      title: 'Normalization',
      subtitle: 'Standardize codes & units',
      icon: Share2,
      themeKey: 'sage',
      status: normalizationReport?.status || 'pending',
      inputRecords: formatCount(normalizationReport?.totals?.input_accepted_rows),
      outputRecords: formatCount(normalizationReport?.totals?.normalized_retained_rows),
      duration: normalizationReport ? `${normalizationReport.duration_seconds}s` : 'N/A',
      lastRun: formatUtcTimestamp(normalizationReport?.finished_at_utc),
      validation: normalizationReport
        ? `Exact duplicates removed: ${formatCount(
            normalizationReport.totals.duplicate_rows_removed
          )} | Unit conversions: ${formatCount(
            normalizationReport.totals.unit_conversions_count
          )}`
        : 'Awaiting normalization run',
      reportFile: 'reports/normalization_report.json & reports/normalization_audit.csv',
      tableTarget: 'norm_*',
    },
    {
      id: 'privacy',
      step: 'Stage 3',
      title: 'Privacy Shield',
      subtitle: 'Pseudonymize & de-identify',
      icon: Lock,
      themeKey: 'blue',
      status: privacyStatus,
      inputRecords: formatCount(privacyInputRows),
      outputRecords: formatCount(totalSecureRows),
      duration: privacyReport ? `${privacyReport.duration_seconds}s` : 'N/A',
      lastRun: formatUtcTimestamp(privacyReport?.finished_at_utc),
      validation: privacyReport
        ? `${formatCount(privacyReport.pseudonymized_patients)} patients pseudonymized | Leak Scan: ${
            privacyReport.leak_scan?.passed ? 'PASSED (0 findings)' : 'FAILED'
          } | Research Invariance: ${
            privacyReport.validation_checks?.research_answer_invariance ? 'VERIFIED' : 'FAILED'
          }`
        : 'Awaiting privacy run',
      reportFile: 'reports/privacy_report.json',
      tableTarget: 'secure_*',
    },
    {
      id: 'research',
      step: 'Stage 4',
      title: 'Research Intelligence',
      subtitle: 'Cohort analysis & insights',
      icon: FlaskConical,
      themeKey: 'pink',
      isResearchCard: true,
      status: researchStageStatus,
      inputRecords: formatCount(researchStatus?.secure_table_counts?.patients),
      outputRecords: challengeSuppressed
        ? 'Suppressed (<10)'
        : challengeCount !== undefined && challengeCount !== null
        ? `${formatCount(challengeCount)} qualifying`
        : 'Pending',
      duration: challengeResult ? `${challengeResult.duration_seconds}s` : 'Real-time SQL',
      lastRun: formatUtcTimestamp(challengeResult?.executed_at_utc),
      validation: challengeSuppressed
        ? `Cohort below minimum disclosure threshold (${challengeInfo?.minimum_threshold ?? 10} patients). Count suppressed.`
        : `Distinct qualifying cohort: ${formatCount(challengeCount)} patients (min threshold: ${
            researchStatus?.minimum_cohort_threshold ?? 10
          })`,
      reportFile: 'reports/research_report.json & reports/query_ledger.json',
      tableTarget: 'Aggregate API',
    },
  ];

  const selectedStage = stages.find((s) => s.id === selectedStageId) || stages[0];
  const selectedTheme = STAGE_THEMES[selectedStage.themeKey];

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      {/* Pipeline Section Header */}
      <div className="flex flex-wrap items-start gap-4">
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#F2E6F7] text-[#352C44] border border-[#E5D3EE] shadow-sm">
          <Layers className="h-5 w-5" />
        </div>
        <div className="min-w-0 flex-1">
          <h1 className="text-[28px] sm:text-[30px] font-semibold leading-tight tracking-tight text-[#202124]">
            Clinical Data Pipeline
          </h1>
          <p className="mt-1 text-sm text-[#6C7078]">
            Track the end-to-end clinical data flow from ingestion to research insights. View input/output counts, validation results, and reports for each stage.
          </p>
        </div>
      </div>

      {/* Horizontally Connected 4-Stage Pipeline Cards (stacks md:2-col & mobile:1-col) */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 md:gap-4 xl:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)_auto_minmax(0,1fr)_auto_minmax(0,1fr)] xl:items-stretch xl:gap-0">
        {stages.map((st, idx) => {
          const Icon = st.icon;
          const theme = STAGE_THEMES[st.themeKey];
          const active = st.id === selectedStage.id;

          return (
            <React.Fragment key={st.id}>
              <motion.button
                type="button"
                onClick={() => setSelectedStageId(st.id)}
                aria-pressed={active}
                whileHover={{ y: -2 }}
                transition={{ duration: 0.15 }}
                className={cn(
                  'group relative flex flex-col justify-between overflow-hidden rounded-[22px] border p-5 xl:p-3.5 min-[1400px]:p-5 text-left transition-all shadow-soft min-w-0 cursor-pointer focus:outline-none',
                  theme.card,
                  active && theme.activeRing
                )}
              >
                {/* Subtle organic bottom curve accent */}
                <PastelWaveAccent fill={theme.waveFill} />

                <div className="relative z-10">
                  {/* Top Row: Stage Number & Completion Status */}
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={cn(
                        'inline-flex shrink-0 items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-[10.5px] min-[1400px]:px-3 min-[1400px]:text-[11px] font-semibold tracking-tight',
                        theme.stepPill
                      )}
                    >
                      {st.step}
                    </span>
                    <StageStatusPill status={st.status} />
                  </div>

                  {/* Middle Row: Icon, Name, Explanation */}
                  <div className="mt-4 flex items-center gap-2.5 min-[1400px]:gap-3">
                    <div
                      className={cn(
                        'flex h-9 w-9 min-[1400px]:h-10 min-[1400px]:w-10 shrink-0 items-center justify-center rounded-full ring-4 ring-white/85 shadow-sm',
                        theme.iconCircle
                      )}
                    >
                      <Icon className="h-[17px] w-[17px] min-[1400px]:h-[18px] min-[1400px]:w-[18px]" />
                    </div>
                    <div className="min-w-0">
                      <h2 className="text-[14px] min-[1400px]:text-[15.5px] font-bold leading-snug text-[#202124]">
                        {st.title}
                      </h2>
                      <p className="text-[11px] min-[1400px]:text-[11.5px] leading-snug text-[#5F636B]">{st.subtitle}</p>
                    </div>
                  </div>
                </div>

                {/* Bottom Row: Input/Output Counts or Prominent Research Result */}
                <div className="relative z-10 mt-6 pt-1">
                  {st.isResearchCard ? (
                    <div className="flex items-end justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-[11px] font-medium text-[#5F636B]">Result</p>
                        {challengeSuppressed ? (
                          <p className="mt-0.5 text-lg font-bold tracking-tight text-[#8A610C]">
                            Suppressed
                          </p>
                        ) : (
                          <p className="mt-0.5 text-[28px] min-[1400px]:text-[30px] font-bold leading-none tracking-tight tabular-nums text-[#202124]">
                            {formatCount(challengeCount)}
                          </p>
                        )}
                        <p className="mt-1 text-[11px] min-[1400px]:text-[11.5px] font-medium text-[#474A52]">
                          {challengeSuppressed
                            ? `Below min threshold (${challengeInfo?.minimum_threshold ?? 10})`
                            : 'Qualifying Patients'}
                        </p>
                      </div>
                      <ResearchCohortMiniBars
                        stageMetrics={challengeResult?.stage_metrics}
                        suppressed={challengeSuppressed}
                      />
                    </div>
                  ) : (
                    <div className="grid grid-cols-2 gap-2.5 min-[1400px]:gap-3">
                      <div className="min-w-0">
                        <p className="text-[11px] font-medium text-[#5F636B]">Input</p>
                        <p className="mt-0.5 whitespace-nowrap text-[17px] xl:text-[13.5px] min-[1400px]:text-[17.5px] font-bold tracking-tight tabular-nums text-[#202124]">
                          {st.inputRecords}
                        </p>
                      </div>
                      <div className="min-w-0">
                        <p className="text-[11px] font-medium text-[#5F636B]">Output</p>
                        <p className="mt-0.5 whitespace-nowrap text-[17px] xl:text-[13.5px] min-[1400px]:text-[17.5px] font-bold tracking-tight tabular-nums text-[#202124]">
                          {st.outputRecords}
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              </motion.button>

              {/* Directional Arrow Connector */}
              {idx < stages.length - 1 && (
                <>
                  {/* Desktop horizontal arrow */}
                  <div
                    aria-hidden="true"
                    className="hidden xl:flex items-center justify-center w-3.5 min-[1400px]:w-5 relative z-20 shrink-0"
                  >
                    <span className="flex h-7 w-7 min-[1400px]:h-8 min-[1400px]:w-8 items-center justify-center rounded-full border border-[#E7E1D4] bg-white text-[#202124] shadow-sm">
                      <ChevronRight className="h-3.5 w-3.5 min-[1400px]:h-4 min-[1400px]:w-4" />
                    </span>
                  </div>
                  {/* Mobile vertical arrow */}
                  <div
                    aria-hidden="true"
                    className="flex md:hidden items-center justify-center -my-1 z-20"
                  >
                    <span className="flex h-7 w-7 items-center justify-center rounded-full border border-[#E7E1D4] bg-white text-[#202124] shadow-sm">
                      <ChevronDown className="h-3.5 w-3.5" />
                    </span>
                  </div>
                </>
              )}
            </React.Fragment>
          );
        })}
      </div>

      {/* Selected Stage Detailed Panel */}
      <Card className={cn('overflow-hidden border', selectedTheme.detailBorder)}>
        <CardHeader
          className={cn(
            'flex flex-wrap items-center justify-between gap-3 border-b border-[#EFECE4]',
            selectedTheme.detailHeader
          )}
        >
          <div className="flex items-center gap-3">
            <div
              className={cn(
                'flex h-9 w-9 shrink-0 items-center justify-center rounded-xl',
                selectedTheme.iconCircle
              )}
            >
              <selectedStage.icon className="h-4 w-4" />
            </div>
            <div>
              <CardTitle>
                {selectedStage.step}: {selectedStage.title} Details
              </CardTitle>
              <CardDescription className="text-[#4E5159]">
                {selectedStage.subtitle} · Last executed: {selectedStage.lastRun}
              </CardDescription>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-white/80 px-2.5 py-0.5 font-mono text-[11px] font-medium text-[#202124]">
              {selectedStage.tableTarget}
            </span>
            <StatusBadge
              label={selectedStage.status}
              tone={
                selectedStage.status === 'completed'
                  ? 'success'
                  : selectedStage.status === 'suppressed'
                  ? 'warning'
                  : selectedStage.status === 'failed'
                  ? 'error'
                  : 'neutral'
              }
            />
          </div>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-4 pt-5 md:grid-cols-4 text-xs">
          <div className="rounded-2xl bg-[#F8F6EF] p-3.5">
            <p className="text-[10px] font-bold uppercase text-[#737373]">Input Records</p>
            <p className="mt-1 text-base font-extrabold tabular-nums text-[#202124]">
              {selectedStage.inputRecords}
            </p>
          </div>
          <div className="rounded-2xl bg-[#F8F6EF] p-3.5">
            <p className="text-[10px] font-bold uppercase text-[#737373]">Output Records</p>
            <p className="mt-1 text-base font-extrabold tabular-nums text-[#202124]">
              {selectedStage.outputRecords}
            </p>
          </div>
          <div className="rounded-2xl bg-[#F8F6EF] p-3.5">
            <p className="text-[10px] font-bold uppercase text-[#737373] flex items-center gap-1">
              <Clock className="h-3 w-3" /> Duration
            </p>
            <p className="mt-1 font-mono text-base font-extrabold text-[#202124]">
              {selectedStage.duration}
            </p>
          </div>
          <div className="rounded-2xl bg-[#F8F6EF] p-3.5">
            <p className="text-[10px] font-bold uppercase text-[#737373] flex items-center gap-1">
              <FileText className="h-3 w-3" /> Associated Report
            </p>
            <p className="mt-1 font-mono text-[11px] font-semibold text-[#202124] break-all">
              {selectedStage.reportFile}
            </p>
          </div>
          <div className="md:col-span-4 rounded-2xl bg-[#F8F6EF] p-4 flex items-center gap-2.5">
            <CheckCircle2 className="h-4 w-4 text-[#299B68] shrink-0" />
            <span className="font-medium text-[#202124]">{selectedStage.validation}</span>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Ingestion File Accounting</CardTitle>
          <CardDescription>
            Verified row accounting per source CSV file (INPUT ROWS = ACCEPTED + REJECTED)
          </CardDescription>
        </CardHeader>
        <CardContent>
          {ingestionReport?.files?.length ? (
            <DataTable
              columns={INGESTION_FILE_COLUMNS}
              rows={ingestionReport.files.map((f) => ({ ...f, id: f.source_file }))}
            />
          ) : (
            <EmptyState
              title="No Ingestion Report Found"
              message="Run Phase 1 ingestion to inspect per-file accounting."
            />
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
