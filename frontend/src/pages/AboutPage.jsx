import React from 'react';
import { motion } from 'framer-motion';
import { BrandLogo } from '../components/brand/BrandLogo';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { DataTable } from '../components/ui/DataTable';
import { StatusBadge } from '../components/ui/StatusBadge';

const LAYER_COLUMNS = [
  { key: 'layer_number', label: 'Layer', render: (r) => <span className="font-mono text-xs font-bold">0{r.layer_number}</span> },
  { key: 'name', label: 'Name', render: (r) => <span className="font-bold text-[#202020]">{r.name}</span> },
  { key: 'responsibility', label: 'Responsibility' },
  { key: 'module_path', label: 'Module Path', render: (r) => <code className="font-mono text-xs text-[#777777]">{r.module_path}</code> },
];

export function AboutPage({ health, architecture }) {
  const deps = health?.dependencies || {};

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      <div className="rounded-[28px] bg-[#151515] p-6 text-white shadow-soft">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-3">
            <BrandLogo />
            <p className="max-w-2xl text-sm text-neutral-300 leading-relaxed">
              HEALTH KAVACH AI is a modular clinical data intelligence platform built for Dumroo Hackathon 2026 (Problem 3 · Mini Clinical Data Platform). It transforms raw clinical CSVs into normalized, HMAC-pseudonymized, date-shifted DuckDB tables and serves privacy-guarded aggregate research insights.
            </p>
          </div>
          <StatusBadge label="Protecting Data. Empowering Research." tone="cyan" />
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Runtime Technology Stack</CardTitle>
          <CardDescription>Verified backend dependencies and frontend frameworks</CardDescription>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-4 sm:grid-cols-5">
          {[
            ['Python', deps.python || '3.14'],
            ['FastAPI', deps.fastapi || '0.169'],
            ['DuckDB', deps.duckdb || '1.5'],
            ['Pandas', deps.pandas || '3.1'],
            ['React + Vite', '18.3 / 7.3'],
          ].map(([name, ver]) => (
            <div key={name} className="rounded-2xl bg-[#FAF7F0] border border-[#ECE7DA] p-3.5">
              <p className="text-xs font-semibold text-[#777777]">{name}</p>
              <p className="mt-1 font-mono text-sm font-bold text-[#202020]">{ver}</p>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>8-Layer Platform Architecture</CardTitle>
          <CardDescription>Strict separation between presentation, API, data engineering, privacy, and storage</CardDescription>
        </CardHeader>
        <CardContent>
          <DataTable
            columns={LAYER_COLUMNS}
            rows={(architecture?.layers || []).map((l) => ({ ...l, id: l.layer_number }))}
            emptyMessage="Architecture metadata unavailable."
          />
        </CardContent>
      </Card>
    </motion.div>
  );
}
