import React from 'react';
import { motion } from 'framer-motion';
import { Lock, Server, Shield } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { StatusBadge } from '../components/ui/StatusBadge';

export function SettingsPage({ architecture }) {
  const security = architecture?.security_controls || {};
  const boundaries = architecture?.storage_boundaries || {};

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      <div>
        <h1 className="text-[30px] font-semibold tracking-tight text-[#202124]">
          Platform Configuration & Boundaries
        </h1>
        <p className="mt-1 text-sm text-[#737373]">
          Read-only view of environment-backed storage isolation and privacy policy thresholds.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Storage Boundaries</CardTitle>
              <CardDescription>Raw, processed, and report directories</CardDescription>
            </div>
            <Server className="h-5 w-5 text-[#202020]" />
          </CardHeader>
          <CardContent className="space-y-2.5 text-xs">
            {[
              ['Raw Dataset Configured', boundaries.raw_data_configured],
              ['Raw Dataset External to Git', boundaries.raw_data_external_to_repo],
              ['Processed DuckDB Configured', boundaries.duckdb_path_configured],
              ['Reports Directory Configured', boundaries.reports_dir_configured],
            ].map(([lbl, ok]) => (
              <div key={lbl} className="flex items-center justify-between rounded-2xl bg-[#FAF7F0] px-4 py-2.5 border border-[#ECE7DA]">
                <span className="font-semibold">{lbl}</span>
                <StatusBadge label={ok ? 'Verified' : 'Unverified'} tone={ok ? 'success' : 'error'} />
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Privacy Policy Thresholds</CardTitle>
              <CardDescription>Configured via environment variables</CardDescription>
            </div>
            <Lock className="h-5 w-5 text-[#202020]" />
          </CardHeader>
          <CardContent className="space-y-2.5 text-xs">
            <div className="flex items-center justify-between rounded-2xl bg-[#FAF7F0] px-4 py-2.5 border border-[#ECE7DA]">
              <span className="font-semibold">Minimum Cohort Threshold</span>
              <span className="font-mono font-bold">{security.min_cohort_threshold ?? 10} patients</span>
            </div>
            <div className="flex items-center justify-between rounded-2xl bg-[#FAF7F0] px-4 py-2.5 border border-[#ECE7DA]">
              <span className="font-semibold">PII Logging Redaction Filter</span>
              <StatusBadge label={security.pii_logging_redaction_filter ? 'Active' : 'Inactive'} tone="success" />
            </div>
            <div className="flex items-center justify-between rounded-2xl bg-[#FAF7F0] px-4 py-2.5 border border-[#ECE7DA]">
              <span className="font-semibold flex items-center gap-1.5"><Shield className="h-3.5 w-3.5" /> .env Excluded from Git</span>
              <StatusBadge label={security.env_gitignored ? 'Active' : 'Check'} tone="success" />
            </div>
          </CardContent>
        </Card>
      </div>
    </motion.div>
  );
}
