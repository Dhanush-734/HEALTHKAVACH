import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import { FlaskConical, Play, RefreshCw, ShieldCheck } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Button } from '../components/ui/Button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '../components/ui/Card';
import { ExplanationPanel } from '../components/ui/ExplanationPanel';
import { ErrorState, LoadingState } from '../components/ui/StatePanel';
import { StatusBadge } from '../components/ui/StatusBadge';
import { SuppressionAlert } from '../components/ui/SuppressionAlert';
import { extractApiError, fetchChallengeResult } from '../services/api';
import { formatUtcTimestamp } from '../utils/cn';

const STAGE_LABELS = {
  total_secure_patients: 'All Secure Patients',
  t2d_diagnosed_patients: 'Type 2 Diabetes (44054006)',
  verified_metformin_patients: 'Verified Metformin',
  t2d_and_metformin_patients: 'T2D + Metformin',
  age_18_plus_eligible_patients: 'Age >= 18 at Metformin',
  final_qualifying_patients: 'Later HbA1c > 5.7%',
};

export function ResearchExplorerPage() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const runChallenge = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const payload = await fetchChallengeResult();
      setResult(payload);
    } catch (err) {
      setError(extractApiError(err, 'Failed to execute research challenge query.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    runChallenge();
  }, [runChallenge]);

  const funnelData = useMemo(() => {
    if (!result?.stage_metrics) return [];
    return Object.entries(STAGE_LABELS).map(([key, label], index) => {
      const metric = result.stage_metrics[key];
      const palette = ['#F4DF78', '#B7C9E8', '#A9BD83', '#F4DF78', '#B7C9E8', '#EFB6D8'];
      return {
        stage: label,
        count: metric && !metric.suppressed ? metric.count : 0,
        suppressed: metric?.suppressed ?? true,
        fill: palette[index % palette.length],
      };
    });
  }, [result]);

  if (loading && !result) {
    return <LoadingState message="Executing challenge query on secure_* DuckDB tables..." />;
  }

  if (error && !result) {
    return <ErrorState title="Challenge Execution Failed" message={error} onRetry={runChallenge} />;
  }

  const challenge = result?.challenge_result || {};
  const rules = result?.explanation?.rules || {};
  const ruleItems = [
    { label: 'Type 2 Diabetes Diagnosis (SNOMED 44054006)', text: rules.type_2_diabetes_diagnosis },
    { label: 'Earliest Verified Metformin Date', text: rules.first_metformin_date },
    { label: 'Age >= 18 Requirement (Unshifted Dates)', text: rules.age_requirement },
    { label: 'HbA1c > 5.7% (LOINC 4548-4)', text: rules.hba1c_requirement },
    { label: 'Same-Day HbA1c Exclusion', text: rules.same_day_exclusion },
    { label: 'Distinct Patient Counting', text: rules.distinct_patient_counting },
    { label: 'Minimum Cohort Threshold Suppression', text: rules.minimum_cohort_suppression },
  ].filter((item) => Boolean(item.text));

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      {/* Pastel Pink Hero Question Banner */}
      <div className="rounded-[22px] bg-[#EDB6D9] p-6 text-[#202124] shadow-soft">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-white/80 px-3 py-1 text-[11px] font-semibold">
                Query v{result.query_version}
              </span>
              <span className="text-xs font-medium text-[#202124]/75">
                Executed: {formatUtcTimestamp(result.executed_at_utc)} · {result.duration_seconds}s
              </span>
            </div>
            <h1 className="mt-3 text-xl font-semibold leading-snug tracking-tight sm:text-2xl">
              &ldquo;{result.research_question}&rdquo;
            </h1>
          </div>
          <Button variant="primary" onClick={runChallenge} disabled={loading}>
            {loading ? <RefreshCw className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Re-run Query
          </Button>
        </div>
      </div>

      {/* Result Card + Cohort Funnel */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5 flex flex-col justify-between">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Verified Cohort Answer</CardTitle>
              <FlaskConical className="h-5 w-5 text-[#202020]" />
            </div>
            <CardDescription>
              Computed dynamically from pseudonymized, date-shifted secure_* DuckDB tables
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-5">
            {challenge.suppressed ? (
              <SuppressionAlert
                reason={challenge.suppression_reason}
                threshold={challenge.minimum_threshold}
                decision={challenge.disclosure_decision}
              />
            ) : (
              <div className="rounded-3xl bg-[#A9BD83]/45 p-6 text-center text-[#202020]">
                <p className="text-[11px] font-bold uppercase tracking-wider text-[#202020]/70">
                  Qualifying Distinct Patients
                </p>
                <p className="mt-2 text-5xl font-extrabold tracking-tight">
                  {Number(challenge.count).toLocaleString()}
                </p>
                <div className="mt-3 flex items-center justify-center gap-2 text-xs font-semibold">
                  <ShieldCheck className="h-4 w-4 text-emerald-700" />
                  <span>
                    {challenge.disclosure_decision} (threshold &ge; {challenge.minimum_threshold})
                  </span>
                </div>
              </div>
            )}

            <div className="space-y-2">
              <p className="text-[11px] font-bold uppercase tracking-wider text-[#777777]">
                Exclusion Categories
              </p>
              {Object.entries(result.exclusion_metrics || {}).map(([key, metric]) => (
                <div
                  key={key}
                  className="flex items-center justify-between rounded-2xl bg-[#FAF7F0] px-4 py-2.5 text-xs border border-[#ECE7DA]"
                >
                  <span className="font-medium text-[#202020]">
                    {key === 'excluded_under_18'
                      ? 'Excluded: Age < 18 at first metformin'
                      : 'Excluded: Missing age or metformin date'}
                  </span>
                  {metric.suppressed ? (
                    <StatusBadge label={`Suppressed (< ${metric.minimum_threshold})`} tone="warning" />
                  ) : (
                    <span className="font-mono font-bold">{metric.count.toLocaleString()}</span>
                  )}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle>Cohort Inclusion Funnel</CardTitle>
            <CardDescription>
              Safe aggregate patient counts across each sequential eligibility criterion
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-80 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={funnelData}
                  layout="vertical"
                  margin={{ top: 8, right: 24, left: 16, bottom: 8 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#ECE7DA" />
                  <XAxis type="number" tick={{ fill: '#777777', fontSize: 11 }} />
                  <YAxis
                    type="category"
                    dataKey="stage"
                    width={175}
                    tick={{ fill: '#202020', fontSize: 11, fontWeight: 600 }}
                  />
                  <Tooltip
                    formatter={(val, _name, item) =>
                      item.payload.suppressed
                        ? 'Suppressed (< threshold)'
                        : `${Number(val).toLocaleString()} patients`
                    }
                  />
                  <Bar dataKey="count" radius={[0, 10, 10, 0]} barSize={24}>
                    {funnelData.map((entry) => (
                      <Cell key={entry.stage} fill={entry.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      <ExplanationPanel
        title="How Was This Calculated?"
        description="Auditable clinical logic and privacy rules enforced by the Phase 4 Research Engine"
        items={ruleItems}
      />
    </motion.div>
  );
}
