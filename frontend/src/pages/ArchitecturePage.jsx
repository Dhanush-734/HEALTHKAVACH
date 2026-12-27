import React, { useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import { Lock, Server } from 'lucide-react';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '../components/ui/Card';
import { DataTable } from '../components/ui/DataTable';
import { SelectField, TextInput } from '../components/ui/FormField';
import { NotificationBanner } from '../components/ui/NotificationBanner';
import { StatusBadge } from '../components/ui/StatusBadge';

const LAYER_COLUMNS = [
  {
    key: 'layer_number',
    label: '#',
    render: (row) => (
      <span className="font-mono text-xs font-semibold text-slate-500">
        0{row.layer_number}
      </span>
    ),
  },
  {
    key: 'name',
    label: 'Layer',
    render: (row) => (
      <span className="font-semibold text-navy-900">{row.name}</span>
    ),
  },
  { key: 'responsibility', label: 'Responsibility' },
  {
    key: 'module_path',
    label: 'Module Path',
    render: (row) => (
      <code className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-700">
        {row.module_path}
      </code>
    ),
  },
  {
    key: 'phase0_status',
    label: 'Phase 0 Status',
    render: (row) =>
      row.phase0_status === 'initialized' ? (
        <StatusBadge label="Initialized" tone="success" />
      ) : (
        <StatusBadge label="Interface Ready" tone="cyan" />
      ),
  },
];

export function ArchitecturePage({ architecture }) {
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  const filteredLayers = useMemo(() => {
    const layers = architecture?.layers || [];
    return layers.filter((layer) => {
      const matchesStatus =
        statusFilter === 'all' || layer.phase0_status === statusFilter;
      const q = searchQuery.trim().toLowerCase();
      const matchesSearch =
        !q ||
        layer.name.toLowerCase().includes(q) ||
        layer.responsibility.toLowerCase().includes(q) ||
        layer.module_path.toLowerCase().includes(q);
      return matchesStatus && matchesSearch;
    });
  }, [architecture, searchQuery, statusFilter]);

  const security = architecture?.security_controls;
  const boundaries = architecture?.storage_boundaries;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-6"
    >
      <div>
        <h2 className="text-xl font-bold text-navy-900">
          8-Layer Enterprise Architecture & Security Baseline
        </h2>
        <p className="mt-1 text-sm text-slate-500">
          Clear separation of concerns across presentation, API, ingestion, normalization, privacy, analytics, DuckDB, and audit layers.
        </p>
      </div>

      {security?.compliance_notice && (
        <NotificationBanner
          variant="warning"
          title="Phase 0 Security Notice"
          message={security.compliance_notice}
        />
      )}

      {/* Layer Directory with Functional Filter & Search */}
      <Card>
        <CardHeader>
          <CardTitle>Architectural Layer Registry</CardTitle>
          <CardDescription>
            Filter layers by Phase 0 status or search module boundaries
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="md:col-span-2">
              <TextInput
                id="layer-search"
                label="Search Layers"
                placeholder="Search by layer name, responsibility, or module path..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
            <SelectField
              id="layer-status-filter"
              label="Status Filter"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              options={[
                { value: 'all', label: 'All Statuses' },
                { value: 'initialized', label: 'Initialized' },
                { value: 'interface_ready', label: 'Interface Ready' },
              ]}
            />
          </div>

          <DataTable
            columns={LAYER_COLUMNS}
            rows={filteredLayers.map((item) => ({ ...item, id: item.layer_number }))}
            emptyMessage="No architectural layers match your filter."
          />
        </CardContent>
      </Card>

      {/* Storage & Security Controls */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Storage Isolation Boundaries</CardTitle>
              <CardDescription>
                Environment-driven separation of raw, processed, and report paths
              </CardDescription>
            </div>
            <Server className="h-5 w-5 text-electric-500" />
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {[
              ['Raw Dataset Directory Configured', boundaries?.raw_data_configured],
              ['Raw Dataset External to Git Repo', boundaries?.raw_data_external_to_repo],
              ['Processed Directory Configured', boundaries?.processed_dir_configured],
              ['DuckDB File Path Configured', boundaries?.duckdb_path_configured],
              ['Reports Directory Configured', boundaries?.reports_dir_configured],
            ].map(([label, enabled]) => (
              <div
                key={label}
                className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50/70 px-4 py-2.5"
              >
                <span className="font-medium text-slate-700">{label}</span>
                <StatusBadge
                  label={enabled ? 'Verified' : 'Unverified'}
                  tone={enabled ? 'success' : 'error'}
                />
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Security & Privacy Controls</CardTitle>
              <CardDescription>
                Foundational safeguards active in Phase 0 vs. Phase 1+ pipeline stages
              </CardDescription>
            </div>
            <Lock className="h-5 w-5 text-electric-500" />
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {[
              ['.env Excluded from Git', security?.env_gitignored, 'Active'],
              ['Dataset Excluded from Git', security?.dataset_external_to_git, 'Active'],
              ['PII Logging Redaction Filter', security?.pii_logging_redaction_filter, 'Active'],
              ['Pipeline Ingestion Active', security?.ingestion_active, 'Scheduled Phase 1'],
              ['Pseudonymization Active', security?.pseudonymization_active, 'Scheduled Phase 2'],
            ].map(([label, active, fallbackLabel]) => (
              <div
                key={label}
                className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50/70 px-4 py-2.5"
              >
                <span className="font-medium text-slate-700">{label}</span>
                <StatusBadge
                  label={active ? 'Active' : fallbackLabel}
                  tone={active ? 'success' : 'neutral'}
                />
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </motion.div>
  );
}
