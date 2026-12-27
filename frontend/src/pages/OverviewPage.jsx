import React, { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Activity,
  ArrowUpRight,
  CheckCircle2,
  ChevronRight,
  CopyMinus,
  Database,
  FlaskConical,
  Layers,
  Lock,
  RefreshCw,
  Share2,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  PastelWaveAccent,
  STAGE_THEMES,
  StageStatusPill,
} from '../components/ui/StageVisuals';
import { StatusBadge } from '../components/ui/StatusBadge';
import { ErrorState, LoadingState } from '../components/ui/StatePanel';
import { cn, formatUtcTimestamp } from '../utils/cn';

function CircularRing({ percent, label }) {
  const numeric = typeof percent === 'number' && !Number.isNaN(percent) ? percent : 0;
  const clamped = Math.max(0, Math.min(100, numeric));
  const r = 32;
  const circumference = 2 * Math.PI * r;
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-white/90 bg-white/90 px-2 min-[1400px]:px-2.5 py-3.5 text-center shadow-sm">
      <div className="relative flex h-[70px] w-[70px] min-[1400px]:h-[74px] min-[1400px]:w-[74px] items-center justify-center">
        <svg className="h-[74px] w-[74px] -rotate-90" viewBox="0 0 80 80">
          <circle
            cx="40"
            cy="40"
            r={r}
            fill="none"
            stroke="rgba(32,33,36,0.08)"
            strokeWidth="6"
          />
          <circle
            cx="40"
            cy="40"
            r={r}
            fill="none"
            stroke="#1D7A4B"
            strokeWidth="6"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
          />
        </svg>
        <span className="absolute text-[13px] font-bold tracking-tight tabular-nums text-[#202124]">
          {percent !== null ? `${clamped.toFixed(1)}%` : 'N/A'}
        </span>
      </div>
      <span className="mt-2 text-[11.5px] font-semibold leading-tight text-[#202124]">
        {label}
      </span>
    </div>
  );
}

export function OverviewPage({
  health,
  ingestionReport,
  normalizationReport,
  normalizationQuality,
  privacyReport,
  researchStatus,
  challengeResult,
  loading,
  error,
  challengeError,
  onRefresh,
}) {
  const navigate = useNavigate();
  const [selectedStageId, setSelectedStageId] = useState('ingestion');

  const datasetChartData = useMemo(() => {
    const ingFiles = ingestionReport?.files || [];
    const defs = [
      { key: 'patients.csv', label: 'Patients' },
      { key: 'conditions.csv', label: 'Conditions' },
      { key: 'medications.csv', label: 'Medications' },
      { key: 'observations.csv', label: 'Observations' },
    ];
    return defs.map((d) => {
      const match = ingFiles.find((f) => f.source_file === d.key);
      const count = match?.accepted_rows ?? 0;
      return {
        name: d.label,
        records: count,
        logScore: count > 0 ? Number(Math.log10(count).toFixed(3)) : 0,
      };
    });
  }, [ingestionReport]);

  const pipelineRows = useMemo(() => {
    const totalSecure = privacyReport?.table_counts
      ? Object.values(privacyReport.table_counts).reduce((a, b) => a + b, 0)
      : 0;
    const challengeVal = challengeResult?.challenge_result?.count;

    return [
      {
        id: 'ingestion',
        stage: 'Ingestion',
        dataset: '4 source CSVs',
        records: ingestionReport?.totals?.accepted_rows ?? 0,
        recordsDisplay: (ingestionReport?.totals?.accepted_rows ?? 0).toLocaleString('en-US'),
        duration: ingestionReport ? `${ingestionReport.duration_seconds}s` : 'N/A',
        status: ingestionReport?.status === 'completed' ? 'Completed' : 'Pending',
        tone: ingestionReport?.status === 'completed' ? 'success' : 'warning',
        runId: ingestionReport?.run_id || 'N/A',
        timestamp: formatUtcTimestamp(ingestionReport?.finished_at_utc),
        validation: ingestionReport
          ? `Accepted ${ingestionReport.totals.accepted_rows.toLocaleString('en-US')} rows; ${ingestionReport.totals.rejected_rows} rejected.`
          : 'Awaiting ingestion run.',
        reportPath: 'reports/ingestion_report.json',
      },
      {
        id: 'normalization',
        stage: 'Normalization',
        dataset: 'norm_* tables',
        records: normalizationReport?.totals?.normalized_retained_rows ?? 0,
        recordsDisplay: (normalizationReport?.totals?.normalized_retained_rows ?? 0).toLocaleString('en-US'),
        duration: normalizationReport ? `${normalizationReport.duration_seconds}s` : 'N/A',
        status: normalizationReport?.status === 'completed' ? 'Completed' : 'Pending',
        tone: normalizationReport?.status === 'completed' ? 'success' : 'warning',
        runId: normalizationReport?.run_id || 'N/A',
        timestamp: formatUtcTimestamp(normalizationReport?.finished_at_utc),
        validation: normalizationReport
          ? `${normalizationReport.totals.duplicate_rows_removed.toLocaleString('en-US')} exact duplicates removed; ${normalizationReport.totals.unit_conversions_count.toLocaleString('en-US')} unit conversions.`
          : 'Awaiting normalization run.',
        reportPath: 'reports/normalization_report.json',
      },
      {
        id: 'privacy',
        stage: 'Privacy Shield',
        dataset: 'secure_* tables',
        records: totalSecure,
        recordsDisplay: totalSecure.toLocaleString('en-US'),
        duration: privacyReport ? `${privacyReport.duration_seconds}s` : 'N/A',
        status:
          privacyReport?.status === 'completed' && privacyReport?.leak_scan?.passed
            ? 'Completed'
            : privacyReport?.status === 'failed'
              ? 'Failed'
              : 'Pending',
        tone:
          privacyReport?.status === 'completed' && privacyReport?.leak_scan?.passed
            ? 'success'
            : privacyReport?.status === 'failed'
              ? 'error'
              : 'warning',
        runId: privacyReport?.run_id || 'N/A',
        timestamp: formatUtcTimestamp(privacyReport?.finished_at_utc),
        validation: privacyReport
          ? `${privacyReport.pseudonymized_patients.toLocaleString('en-US')} patients pseudonymized; leak scan ${privacyReport.leak_scan?.passed ? 'passed (0 findings)' : 'failed'}.`
          : 'Awaiting Privacy Shield run.',
        reportPath: 'reports/privacy_report.json',
      },
      {
        id: 'research',
        stage: 'Research Intelligence',
        dataset: 'T2D + Metformin + HbA1c',
        records: challengeVal ?? 0,
        recordsDisplay:
          challengeVal !== undefined && challengeVal !== null
            ? `${challengeVal.toLocaleString('en-US')} pts`
            : challengeResult?.challenge_result?.suppressed
              ? 'Suppressed'
              : 'Pending',
        duration: challengeResult ? `${challengeResult.duration_seconds}s` : 'N/A',
        status: challengeResult ? 'Completed' : challengeError ? 'Failed' : 'Pending',
        tone: challengeResult ? 'success' : challengeError ? 'error' : 'warning',
        runId: challengeResult?.run_id || researchStatus?.latest_run_id || 'N/A',
        timestamp: formatUtcTimestamp(challengeResult?.executed_at_utc),
        validation: challengeResult
          ? `Distinct qualifying cohort: ${challengeResult.challenge_result.count} patients (threshold >= ${challengeResult.challenge_result.minimum_threshold}).`
          : challengeError || 'Awaiting challenge execution.',
        reportPath: 'reports/research_report.json',
      },
    ];
  }, [ingestionReport, normalizationReport, privacyReport, challengeResult, challengeError, researchStatus]);

  const selectedRow =
    pipelineRows.find((r) => r.id === selectedStageId) || pipelineRows[0];

  const systemEvents = useMemo(
    () => [
      {
        id: 'ev-ingest',
        title: 'Data ingestion completed',
        timestamp: formatUtcTimestamp(ingestionReport?.finished_at_utc),
        description: ingestionReport
          ? `Loaded ${ingestionReport.totals.accepted_rows.toLocaleString('en-US')} clinical records across 4 CSV files into raw_* DuckDB tables.`
          : 'Ingestion report not yet generated.',
        ok: ingestionReport?.status === 'completed',
        icon: Database,
      },
      {
        id: 'ev-norm',
        title: 'Normalization completed',
        timestamp: formatUtcTimestamp(normalizationReport?.finished_at_utc),
        description: normalizationReport
          ? `Standardized ${normalizationReport.totals.dates_normalized_count.toLocaleString('en-US')} timestamps, removed ${normalizationReport.totals.duplicate_rows_removed.toLocaleString('en-US')} exact duplicates, and converted ${normalizationReport.totals.unit_conversions_count.toLocaleString('en-US')} lab units.`
          : 'Normalization report not yet generated.',
        ok: normalizationReport?.status === 'completed',
        icon: Sparkles,
      },
      {
        id: 'ev-priv',
        title: 'Privacy validation completed',
        timestamp: formatUtcTimestamp(privacyReport?.finished_at_utc),
        description: privacyReport
          ? `Applied HMAC-SHA256 pseudonyms to ${privacyReport.pseudonymized_patients.toLocaleString('en-US')} patients, shifted ${privacyReport.dates_shifted_count.toLocaleString('en-US')} dates, and verified 0 identifier leaks.`
          : 'Privacy report not yet generated.',
        ok: Boolean(privacyReport?.leak_scan?.passed),
        icon: ShieldCheck,
      },
      {
        id: 'ev-res',
        title: 'Research query executed',
        timestamp: formatUtcTimestamp(challengeResult?.executed_at_utc),
        description: challengeResult
          ? `Evaluated Type 2 Diabetes + Metformin + HbA1c > 5.7% cohort (v${challengeResult.query_version}) with disclosure control active.`
          : 'Research challenge not yet executed.',
        ok: Boolean(challengeResult),
        icon: FlaskConical,
      },
    ],
    [ingestionReport, normalizationReport, privacyReport, challengeResult]
  );

  if (loading && !health) {
    return <LoadingState message="Loading HEALTH KAVACH AI workspace..." />;
  }

  if (error && !health) {
    return <ErrorState title="Backend Unreachable" message={error} onRetry={onRefresh} />;
  }

  const totalInput = ingestionReport?.totals?.total_input_rows ?? null;
  const acceptedRows = ingestionReport?.totals?.accepted_rows ?? null;
  const normalizedRows = normalizationReport?.totals?.normalized_retained_rows ?? null;
  const secureRows = privacyReport?.table_counts
    ? Object.values(privacyReport.table_counts).reduce((a, b) => a + b, 0)
    : null;
  const duplicatesRemoved = normalizationReport?.totals?.duplicate_rows_removed ?? null;

  const challengeCount = challengeResult?.challenge_result?.count;
  const challengeSuppressed = challengeResult?.challenge_result?.suppressed;
  const stages = challengeResult?.stage_metrics || {};

  const qualitySource = normalizationQuality || normalizationReport?.quality_summary || null;
  const completenessVal = qualitySource
    ? qualitySource.overall_completeness * 100
    : null;
  const validityVal = qualitySource
    ? qualitySource.overall_validity * 100
    : null;
  const consistencyVal = qualitySource
    ? qualitySource.overall_consistency * 100
    : null;
  const rxnormVal = qualitySource
    ? qualitySource.terminology_resolution_rate * 100
    : null;

  const privacyChecks = privacyReport?.validation_checks || {};
  const leakPassed = Boolean(privacyReport?.leak_scan?.passed);
  const leakFindings = privacyReport?.leak_scan?.total_findings ?? 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6 p-1 sm:p-2 min-w-0 max-w-full"
    >
      {/* 5. PAGE INTRODUCTION */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[28px] sm:text-[30px] font-semibold leading-tight tracking-tight text-[#202124]">
            HEALTH KAVACH AI Overview
          </h1>
          <p className="mt-1.5 max-w-3xl text-sm text-[#737373]">
            Protecting Data. Empowering Research. Transform raw clinical CSVs into normalized, privacy-protected and research-ready insights.
          </p>
        </div>
        <div className="inline-flex items-center gap-2 rounded-full border border-[#E8E2D5] bg-white px-3.5 py-1.5 text-xs font-medium text-[#202124] shadow-soft">
          <span
            className={cn(
              'h-2 w-2 rounded-full',
              researchStatus?.secure_tables_ready ? 'bg-[#299B68]' : 'bg-[#D69B35]'
            )}
          />
          <span>
            {researchStatus?.secure_tables_ready ? 'Platform Ready' : 'Syncing Pipeline'}
          </span>
        </div>
      </div>

      {/* 6. TOP KPI SECTION (4 Equal White Cards in 1 Aligned Row) */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
        {[
          {
            label: 'Input Records',
            value: totalInput !== null ? totalInput.toLocaleString('en-US') : '—',
            icon: Database,
            iconClass: STAGE_THEMES.yellow.kpiIcon,
            to: '/pipeline',
          },
          {
            label: 'Normalized Records',
            value: normalizedRows !== null ? normalizedRows.toLocaleString('en-US') : '—',
            icon: Layers,
            iconClass: STAGE_THEMES.sage.kpiIcon,
            to: '/quality',
          },
          {
            label: 'Secure Records',
            value: secureRows !== null ? secureRows.toLocaleString('en-US') : '—',
            icon: Lock,
            iconClass: STAGE_THEMES.blue.kpiIcon,
            to: '/privacy',
          },
          {
            label: 'Duplicates Removed',
            value: duplicatesRemoved !== null ? duplicatesRemoved.toLocaleString('en-US') : '—',
            icon: CopyMinus,
            iconClass: STAGE_THEMES.pink.kpiIcon,
            to: '/quality',
          },
        ].map((kpi) => {
          const Icon = kpi.icon;
          return (
            <button
              key={kpi.label}
              type="button"
              onClick={() => navigate(kpi.to)}
              className="flex h-full items-center justify-between gap-2 rounded-[22px] border border-[#E7E1D4] bg-white p-4 min-[1400px]:p-5 text-left shadow-soft transition hover:-translate-y-0.5 hover:shadow-card"
            >
              <div className="min-w-0">
                <p className="text-[22px] min-[1400px]:text-[28px] font-bold leading-none tracking-tight tabular-nums text-[#202124]">
                  {kpi.value}
                </p>
                <p className="mt-2 text-xs font-medium text-[#737373]">{kpi.label}</p>
              </div>
              <div
                className={cn(
                  'flex h-10 w-10 min-[1400px]:h-11 min-[1400px]:w-11 shrink-0 items-center justify-center rounded-2xl shadow-sm',
                  kpi.iconClass
                )}
              >
                <Icon className="h-[18px] w-[18px] min-[1400px]:h-5 min-[1400px]:w-5" />
              </div>
            </button>
          );
        })}
      </div>

      {/* 7. MAIN DASHBOARD GRID (2x2 Balanced Pastel Grid) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* LEFT TOP — Clinical Data Overview (#F5E17D) */}
        <div
          onClick={() => navigate('/pipeline')}
          className={cn(
            'relative min-w-0 flex h-full cursor-pointer flex-col justify-between overflow-hidden rounded-[22px] border p-5 sm:p-6 text-[#202124] shadow-soft transition hover:-translate-y-0.5',
            STAGE_THEMES.yellow.card
          )}
        >
          <PastelWaveAccent fill={STAGE_THEMES.yellow.waveFill} />

          <div className="relative z-10">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div
                  className={cn(
                    'flex h-9 w-9 shrink-0 items-center justify-center rounded-full ring-4 ring-white/85 shadow-sm',
                    STAGE_THEMES.yellow.iconCircle
                  )}
                >
                  <Database className="h-4 w-4" />
                </div>
                <h2 className="text-[17px] font-semibold tracking-tight text-[#202124]">
                  Clinical Data Overview
                </h2>
              </div>
              <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-white/90 bg-white/85 text-[#202124] shadow-sm">
                <ArrowUpRight className="h-4 w-4" />
              </span>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-2.5 min-[1400px]:gap-3 sm:grid-cols-4">
              {[
                ['Total Input', totalInput],
                ['Accepted', acceptedRows],
                ['Normalized', normalizedRows],
                ['Secure', secureRows],
              ].map(([lbl, val]) => (
                <div
                  key={lbl}
                  className="rounded-2xl border border-white/90 bg-white/90 px-2.5 min-[1400px]:px-3 py-2.5 shadow-sm"
                >
                  <p className="whitespace-nowrap text-[13.5px] min-[1400px]:text-base font-bold leading-tight tabular-nums text-[#202124]">
                    {val !== null ? val.toLocaleString('en-US') : '—'}
                  </p>
                  <p className="mt-0.5 text-[11px] font-medium text-[#5F636B]">{lbl}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="relative z-10 mt-5 h-52 w-full rounded-2xl border border-white/90 bg-white/90 p-3.5 shadow-sm">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={datasetChartData}
                layout="vertical"
                margin={{ top: 6, right: 78, left: 6, bottom: 2 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(32,33,36,0.08)" horizontal={false} />
                <XAxis
                  type="number"
                  domain={[0, 7]}
                  ticks={[3, 4, 5, 6]}
                  tickFormatter={(v) => ({ 3: '1k', 4: '10k', 5: '100k', 6: '1M' }[v] || v)}
                  tick={{ fill: '#5F636B', fontSize: 11, fontWeight: 500 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={90}
                  tick={{ fill: '#202124', fontSize: 12, fontWeight: 600 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  formatter={(_v, _name, item) => [
                    Number(item?.payload?.records || 0).toLocaleString('en-US'),
                    'Accepted Records',
                  ]}
                  contentStyle={{
                    borderRadius: '14px',
                    border: '1px solid #E7E1D4',
                    boxShadow: '0 8px 24px rgba(32,33,36,0.08)',
                    fontSize: '12px',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px', color: '#5F636B' }} />
                <Bar
                  dataKey="logScore"
                  name="Accepted Records (log10 scale)"
                  fill="#202124"
                  radius={[0, 8, 8, 0]}
                  barSize={19}
                  isAnimationActive={false}
                >
                  <LabelList
                    dataKey="records"
                    position="right"
                    formatter={(v) => Number(v).toLocaleString('en-US')}
                    style={{ fill: '#202124', fontSize: 11, fontWeight: 700 }}
                  />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* RIGHT TOP — Research Intelligence (#EDB6D9) */}
        <div
          onClick={() => navigate('/research')}
          className={cn(
            'relative min-w-0 flex h-full cursor-pointer flex-col justify-between overflow-hidden rounded-[22px] border p-5 sm:p-6 text-[#202124] shadow-soft transition hover:-translate-y-0.5',
            STAGE_THEMES.pink.card
          )}
        >
          <PastelWaveAccent fill={STAGE_THEMES.pink.waveFill} />

          <div className="relative z-10">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-3">
                <div
                  className={cn(
                    'flex h-9 w-9 shrink-0 items-center justify-center rounded-full ring-4 ring-white/85 shadow-sm',
                    STAGE_THEMES.pink.iconCircle
                  )}
                >
                  <FlaskConical className="h-4 w-4" />
                </div>
                <h2 className="text-[17px] font-semibold tracking-tight text-[#202124]">
                  Research Intelligence
                </h2>
              </div>
              <div className="flex items-center gap-2">
                {challengeResult && (
                  <span className="rounded-full border border-[#EBC4DD] bg-white/90 px-2.5 py-0.5 text-[11px] font-semibold text-[#202124]">
                    v{challengeResult.query_version}
                  </span>
                )}
                <StageStatusPill
                  status={
                    challengeSuppressed
                      ? 'suppressed'
                      : challengeError
                      ? 'failed'
                      : challengeResult
                      ? 'completed'
                      : 'pending'
                  }
                  customLabels={{
                    completed: privacyReport?.validation_checks?.research_answer_invariance
                      ? 'Reference Validated'
                      : 'Live API',
                  }}
                />
              </div>
            </div>

            {/* Dynamic Result / Skeleton / Error / Suppression State */}
            <div className="mt-4 min-h-[52px]">
              {loading && !challengeResult && !challengeError ? (
                <div className="space-y-2 animate-pulse">
                  <div className="h-8 w-56 rounded-xl bg-white/75" />
                  <div className="h-3 w-40 rounded-lg bg-white/60" />
                </div>
              ) : challengeError ? (
                <div
                  onClick={(e) => e.stopPropagation()}
                  className="flex items-center justify-between rounded-2xl border border-[#D75C5C]/25 bg-white/90 px-4 py-2.5 text-xs text-[#B93838] shadow-sm"
                >
                  <span className="font-medium">{challengeError}</span>
                  <button
                    type="button"
                    onClick={onRefresh}
                    className="inline-flex items-center gap-1 rounded-full bg-[#202124] px-3 py-1 text-[11px] text-white"
                  >
                    <RefreshCw className="h-3 w-3" /> Retry
                  </button>
                </div>
              ) : challengeSuppressed ? (
                <div className="rounded-2xl border border-[#D69B35]/30 bg-white/90 px-4 py-2.5 text-xs font-medium text-[#7A5908] shadow-sm">
                  Result suppressed (cohort below minimum threshold of{' '}
                  {challengeResult?.challenge_result?.minimum_threshold ?? 10}).
                </div>
              ) : challengeCount !== undefined && challengeCount !== null ? (
                <div className="flex flex-wrap items-baseline gap-2.5">
                  <span className="text-[28px] sm:text-[32px] font-bold leading-tight tracking-tight tabular-nums text-[#202124]">
                    {challengeCount.toLocaleString('en-US')} qualifying patients
                  </span>
                  <span className="rounded-full border border-white/90 bg-white/80 px-2.5 py-0.5 text-[11px] font-semibold text-[#5F636B]">
                    {challengeResult.challenge_result.disclosure_decision}
                  </span>
                </div>
              ) : null}
            </div>

            {/* Readable Secondary Panel for Question */}
            <div className="mt-3 rounded-2xl border border-white/90 bg-white/90 p-4 text-xs leading-relaxed text-[#202124] shadow-sm">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-[#737373]">
                Challenge Research Question
              </p>
              <p className="mt-1 font-medium">
                &ldquo;
                {challengeResult?.research_question ||
                  'How many patients aged 18 or over when they started metformin, with type 2 diabetes, had at least one HbA1c above 5.7% after their first metformin date?'}
                &rdquo;
              </p>
            </div>
          </div>

          {/* 4-Stage Connected Cohort Eligibility Flow */}
          <div className="relative z-10 mt-4">
            <p className="mb-2.5 text-[11px] font-semibold text-[#5F636B]">
              Cohort Eligibility Flow
            </p>
            <div className="grid grid-cols-2 gap-2.5 xl:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)_auto_minmax(0,1fr)_auto_minmax(0,1fr)] xl:items-stretch xl:gap-0">
              {[
                {
                  num: '1',
                  step: 'Type 2 Diabetes',
                  count: stages.t2d_diagnosed_patients?.count,
                  icon: Activity,
                },
                {
                  num: '2',
                  step: 'Verified Metformin',
                  count: stages.verified_metformin_patients?.count,
                  icon: FlaskConical,
                },
                {
                  num: '3',
                  step: 'Age 18+',
                  count: stages.age_18_plus_eligible_patients?.count,
                  icon: CheckCircle2,
                },
                {
                  num: '4',
                  step: 'HbA1c > 5.7%',
                  count: stages.final_qualifying_patients?.count,
                  icon: ShieldCheck,
                },
              ].map((st, idx, arr) => {
                const Icon = st.icon;
                return (
                  <React.Fragment key={st.step}>
                    <div className="flex min-w-0 flex-col justify-between rounded-2xl border border-white/90 bg-white/90 p-3 shadow-sm">
                      <div>
                        <div className="flex items-center justify-between gap-1">
                          <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-[#EBC4DD] bg-[#FDF0F7] text-[10px] font-bold text-[#202124]">
                            {st.num}
                          </span>
                          <Icon className="h-3.5 w-3.5 shrink-0 text-[#5F636B]" />
                        </div>
                        <p className="mt-2 text-[11px] font-semibold leading-snug text-[#202124]">
                          {st.step}
                        </p>
                      </div>
                      <p className="mt-2 text-[17px] font-bold leading-none tabular-nums text-[#202124]">
                        {st.count !== undefined && st.count !== null
                          ? `${st.count.toLocaleString('en-US')}`
                          : '—'}
                      </p>
                    </div>
                    {idx < arr.length - 1 && (
                      <div
                        aria-hidden="true"
                        className="hidden xl:flex w-3.5 items-center justify-center relative z-20 shrink-0"
                      >
                        <span className="flex h-6 w-6 items-center justify-center rounded-full border border-[#E7E1D4] bg-white text-[#202124] shadow-sm">
                          <ChevronRight className="h-3.5 w-3.5" />
                        </span>
                      </div>
                    )}
                  </React.Fragment>
                );
              })}
            </div>
          </div>
        </div>

        {/* LEFT MIDDLE — Data Quality Intelligence (#B0C48D) */}
        <div
          onClick={() => navigate('/quality')}
          className={cn(
            'relative min-w-0 flex h-full cursor-pointer flex-col justify-between overflow-hidden rounded-[22px] border p-5 sm:p-6 text-[#202124] shadow-soft transition hover:-translate-y-0.5',
            STAGE_THEMES.sage.card
          )}
        >
          <PastelWaveAccent fill={STAGE_THEMES.sage.waveFill} />

          <div className="relative z-10">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div
                  className={cn(
                    'flex h-9 w-9 shrink-0 items-center justify-center rounded-full ring-4 ring-white/85 shadow-sm',
                    STAGE_THEMES.sage.iconCircle
                  )}
                >
                  <Share2 className="h-4 w-4" />
                </div>
                <h2 className="text-[17px] font-semibold tracking-tight text-[#202124]">
                  Data Quality Intelligence
                </h2>
              </div>
              <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-white/90 bg-white/85 text-[#202124] shadow-sm">
                <ArrowUpRight className="h-4 w-4" />
              </span>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
              <CircularRing percent={completenessVal} label="Completeness" />
              <CircularRing percent={validityVal} label="Validity" />
              <CircularRing percent={consistencyVal} label="Consistency" />
              <CircularRing percent={rxnormVal} label="Terminology" />
            </div>
          </div>

          <div className="relative z-10 mt-4 grid grid-cols-3 gap-2.5">
            <div className="rounded-2xl border border-white/90 bg-white/90 px-3 py-2.5 shadow-sm">
              <p className="text-[15px] font-bold tabular-nums text-[#202124]">
                {(normalizationReport?.totals?.duplicate_rows_removed ?? 0).toLocaleString('en-US')}
              </p>
              <p className="mt-0.5 text-[11px] font-medium text-[#5F636B]">Duplicates Removed</p>
            </div>
            <div className="rounded-2xl border border-white/90 bg-white/90 px-3 py-2.5 shadow-sm">
              <p className="text-[15px] font-bold tabular-nums text-[#202124]">
                {(normalizationReport?.totals?.unit_conversions_count ?? 0).toLocaleString('en-US')}
              </p>
              <p className="mt-0.5 text-[11px] font-medium text-[#5F636B]">Unit Conversions</p>
            </div>
            <div className="rounded-2xl border border-white/90 bg-white/90 px-3 py-2.5 shadow-sm">
              <p className="text-[15px] font-bold tabular-nums text-[#202124]">
                {(normalizationReport?.totals?.medications_unresolved ?? 0).toLocaleString('en-US')}
              </p>
              <p className="mt-0.5 text-[11px] font-medium text-[#5F636B]">Unresolved Meds</p>
            </div>
          </div>
        </div>

        {/* RIGHT MIDDLE — Privacy Shield (#B9CBE8) */}
        <div
          onClick={() => navigate('/privacy')}
          className={cn(
            'relative min-w-0 flex h-full cursor-pointer flex-col justify-between overflow-hidden rounded-[22px] border p-5 sm:p-6 text-[#202124] shadow-soft transition hover:-translate-y-0.5',
            STAGE_THEMES.blue.card
          )}
        >
          <PastelWaveAccent fill={STAGE_THEMES.blue.waveFill} />

          <div className="relative z-10">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-3">
                <div
                  className={cn(
                    'flex h-9 w-9 shrink-0 items-center justify-center rounded-full ring-4 ring-white/85 shadow-sm',
                    STAGE_THEMES.blue.iconCircle
                  )}
                >
                  <Lock className="h-4 w-4" />
                </div>
                <h2 className="text-[17px] font-semibold tracking-tight text-[#202124]">
                  Privacy Shield
                </h2>
              </div>
              <StageStatusPill
                status={leakPassed ? 'completed' : 'pending'}
                customLabels={{ completed: 'Leak Scan Passed' }}
              />
            </div>

            <div className="mt-4 grid grid-cols-2 gap-2.5 min-[1400px]:gap-3 sm:grid-cols-4">
              <div className="rounded-2xl border border-white/90 bg-white/90 p-2.5 min-[1400px]:p-3.5 shadow-sm">
                <p className="whitespace-nowrap text-[14px] min-[1400px]:text-base font-bold tabular-nums text-[#202124]">
                  {(privacyReport?.pseudonymized_patients ?? 0).toLocaleString('en-US')}
                </p>
                <p className="mt-0.5 text-[11px] font-medium text-[#5F636B]">Pseudonymized</p>
              </div>
              <div className="rounded-2xl border border-white/90 bg-white/90 p-2.5 min-[1400px]:p-3.5 shadow-sm">
                <p className="whitespace-nowrap text-[14px] min-[1400px]:text-base font-bold tabular-nums text-[#202124]">
                  {(privacyReport?.birth_dates_removed_count ?? 0).toLocaleString('en-US')}
                </p>
                <p className="mt-0.5 text-[11px] font-medium text-[#5F636B]">DOB Removed</p>
              </div>
              <div className="rounded-2xl border border-white/90 bg-white/90 p-2.5 min-[1400px]:p-3.5 shadow-sm">
                <p className="whitespace-nowrap text-[14px] min-[1400px]:text-base font-bold tabular-nums text-[#202124]">
                  {(privacyReport?.dates_shifted_count ?? 0).toLocaleString('en-US')}
                </p>
                <p className="mt-0.5 text-[11px] font-medium text-[#5F636B]">Dates Shifted</p>
              </div>
              <div className="rounded-2xl border border-white/90 bg-white/90 p-2.5 min-[1400px]:p-3.5 shadow-sm">
                <p className="whitespace-nowrap text-[14px] min-[1400px]:text-base font-bold tabular-nums text-[#202124]">{leakFindings}</p>
                <p className="mt-0.5 text-[11px] font-medium text-[#5F636B]">Leak Findings</p>
              </div>
            </div>
          </div>

          <div className="relative z-10 mt-4 flex flex-wrap gap-2">
            {[
              ['HMAC-SHA256', privacyReport?.status === 'completed'],
              ['Age Cap <= 90', Boolean(privacyChecks.age_cap_enforced)],
              ['Date Shift Invariance', Boolean(privacyChecks.research_answer_invariance)],
              ['Row Parity', Boolean(privacyChecks.all_tables_match_norm_counts)],
              ['Leak Scan', leakPassed],
            ].map(([label, ok]) => (
              <span
                key={label}
                className="inline-flex items-center gap-1.5 rounded-full border border-white/90 bg-white/90 px-3 py-1 text-[11px] font-semibold text-[#202124] shadow-sm"
              >
                <span
                  className={cn(
                    'h-1.5 w-1.5 rounded-full',
                    ok ? 'bg-[#299B68]' : 'bg-[#D69B35]'
                  )}
                />
                {label}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* 8. BOTTOM SECTION — Pipeline Activity Table & Selected Activity Details */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* LEFT — Recent Pipeline Activity */}
        <div className="min-w-0 rounded-[22px] border border-[#E7E1D4] bg-white p-5 sm:p-6 shadow-soft lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-[18px] font-semibold tracking-tight text-[#202124]">
              Recent Pipeline Activity
            </h2>
            <span className="text-xs text-[#737373]">Select a stage to inspect</span>
          </div>

          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-[13px]">
              <thead>
                <tr className="border-b border-[#EFECE4] text-[11px] font-semibold uppercase tracking-wider text-[#737373]">
                  <th className="py-2.5 pr-3">Stage</th>
                  <th className="py-2.5 px-3">Dataset</th>
                  <th className="py-2.5 px-3 text-right">Records</th>
                  <th className="py-2.5 px-3 text-right">Duration</th>
                  <th className="py-2.5 pl-3 text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F4F1EA]">
                {pipelineRows.map((row) => {
                  const selected = row.id === selectedRow.id;
                  return (
                    <tr
                      key={row.id}
                      onClick={() => setSelectedStageId(row.id)}
                      className={cn(
                        'cursor-pointer transition-colors h-12',
                        selected ? 'bg-[#FDF0F7]' : 'hover:bg-[#F8F6EF]'
                      )}
                    >
                      <td className="py-3 pr-3 font-medium text-[#202124]">{row.stage}</td>
                      <td className="py-3 px-3 text-xs text-[#737373]">{row.dataset}</td>
                      <td className="py-3 px-3 text-right font-mono text-xs font-medium tabular-nums text-[#202124]">
                        {row.recordsDisplay}
                      </td>
                      <td className="py-3 px-3 text-right font-mono text-xs tabular-nums text-[#737373]">
                        {row.duration}
                      </td>
                      <td className="py-3 pl-3 text-right">
                        <StatusBadge label={row.status} tone={row.tone} />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* RIGHT — Selected Activity Details */}
        <div className="min-w-0 flex flex-col justify-between rounded-[22px] border border-[#EBC4DD] bg-white p-5 sm:p-6 shadow-soft lg:col-span-5">
          <div>
            <div className="flex items-start justify-between gap-3 rounded-2xl border border-[#EBC4DD]/70 bg-gradient-to-r from-[#FFF9FC] to-[#EDB6D9]/45 px-4 py-3">
              <div>
                <p className="text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                  Selected Activity Details
                </p>
                <h3 className="mt-0.5 text-[17px] font-semibold text-[#202124]">
                  {selectedRow.stage}
                </h3>
              </div>
              <StatusBadge label={selectedRow.status} tone={selectedRow.tone} />
            </div>

            <div className="mt-4 grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
              <div className="min-w-0 rounded-xl border border-[#EDE7DA] bg-[#F8F6EF] p-3">
                <p className="text-[11px] text-[#737373]">Execution ID</p>
                <p className="mt-1 truncate font-mono font-semibold text-[#202124]">{selectedRow.runId}</p>
              </div>
              <div className="min-w-0 rounded-xl border border-[#EDE7DA] bg-[#F8F6EF] p-3">
                <p className="text-[11px] text-[#737373]">Duration</p>
                <p className="mt-1 font-mono font-semibold tabular-nums text-[#202124]">{selectedRow.duration}</p>
              </div>
              <div className="min-w-0 rounded-xl border border-[#EDE7DA] bg-[#F8F6EF] p-3">
                <p className="text-[11px] text-[#737373]">Records Processed</p>
                <p className="mt-1 font-mono font-semibold tabular-nums text-[#202124]">
                  {selectedRow.recordsDisplay}
                </p>
              </div>
              <div className="min-w-0 rounded-xl border border-[#EDE7DA] bg-[#F8F6EF] p-3">
                <p className="text-[11px] text-[#737373]">Timestamp</p>
                <p className="mt-1 truncate font-mono text-[11px] font-medium text-[#202124]">
                  {selectedRow.timestamp}
                </p>
              </div>
            </div>

            <div className="mt-3 rounded-xl border border-[#EDE7DA] bg-[#F8F6EF] p-3.5 text-xs">
              <p className="text-[11px] font-medium text-[#737373]">Validation Result</p>
              <p className="mt-1 leading-relaxed text-[#202124]">{selectedRow.validation}</p>
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 pt-2 text-xs">
            <span className="truncate font-mono text-[11px] text-[#737373]">{selectedRow.reportPath}</span>
            <button
              type="button"
              onClick={() => navigate('/pipeline')}
              className="rounded-full bg-[#202124] px-4 py-1.5 text-xs font-medium text-white transition hover:bg-[#35373C]"
            >
              Inspect Stage
            </button>
          </div>
        </div>
      </div>

      {/* 9. DEDICATED LOWER PANEL — Recent System Activity (Clean Vertical Timeline, No Calendar) */}
      <div className="min-w-0 rounded-[22px] border border-[#E7E1D4] bg-white p-5 sm:p-6 shadow-soft">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-[18px] font-semibold tracking-tight text-[#202124]">
              Recent System Activity
            </h2>
            <p className="text-xs text-[#737373]">
              Real execution milestones recorded across the pipeline
            </p>
          </div>
        </div>

        <div className="relative space-y-4 pl-6 before:absolute before:left-[11px] before:top-2 before:bottom-2 before:w-[2px] before:bg-[#EFECE4]">
          {systemEvents.map((ev) => {
            const Icon = ev.icon;
            return (
              <div key={ev.id} className="relative flex flex-wrap items-start justify-between gap-2">
                <span
                  className={cn(
                    'absolute -left-6 top-0.5 flex h-6 w-6 items-center justify-center rounded-full border-2 border-white',
                    ev.ok ? 'bg-[#299B68] text-white' : 'bg-[#D69B35] text-white'
                  )}
                >
                  <Icon className="h-3 w-3" />
                </span>
                <div className="min-w-0 flex-1 pl-2">
                  <p className="text-sm font-medium text-[#202124]">{ev.title}</p>
                  <p className="mt-0.5 text-xs text-[#737373]">{ev.description}</p>
                </div>
                <span className="font-mono text-[11px] text-[#737373] shrink-0">
                  {ev.timestamp}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </motion.div>
  );
}
