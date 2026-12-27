import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Button } from '../components/ui/Button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '../components/ui/Card';
import { SelectField, TextInput } from '../components/ui/FormField';
import { NotificationBanner } from '../components/ui/NotificationBanner';
import { StatusBadge } from '../components/ui/StatusBadge';

const COLOR_TOKENS = [
  { name: 'Navy 900 (Sidebar)', hex: '#0A1628', className: 'bg-navy-900' },
  { name: 'Navy 800 (Surface)', hex: '#10213A', className: 'bg-navy-800' },
  { name: 'Canvas Soft Blue', hex: '#F4F7FB', className: 'bg-canvas border border-slate-200' },
  { name: 'Electric Blue (Primary)', hex: '#2563EB', className: 'bg-electric-500' },
  { name: 'Clinical Cyan (Viz)', hex: '#06B6D4', className: 'bg-clinicalCyan-500' },
  { name: 'Cyan Highlight', hex: '#22D3EE', className: 'bg-clinicalCyan-400' },
];

export function DesignSystemPage() {
  const [sampleText, setSampleText] = useState('Phase 0 Validation');
  const [sampleVariant, setSampleVariant] = useState('info');
  const [showPreviewBanner, setShowPreviewBanner] = useState(true);

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-6"
    >
      <div>
        <h2 className="text-xl font-bold text-navy-900">
          HEALTH KAVACH AI Product Design System
        </h2>
        <p className="mt-1 text-sm text-slate-500">
          Standardized tokens, typography, interactive controls, and semantic indicators for enterprise healthcare SaaS.
        </p>
      </div>

      {/* Color Palette */}
      <Card>
        <CardHeader>
          <CardTitle>Color Palette</CardTitle>
          <CardDescription>
            Dark navy navigation, soft-blue workspace canvas, electric blue actions, cyan data accents
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
            {COLOR_TOKENS.map((token) => (
              <div key={token.name} className="space-y-2">
                <div className={`h-16 w-full rounded-xl ${token.className}`} />
                <div>
                  <p className="text-xs font-semibold text-navy-900">{token.name}</p>
                  <p className="font-mono text-[11px] text-slate-500">{token.hex}</p>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Buttons & Status Indicators */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Button Hierarchy</CardTitle>
            <CardDescription>Interactive states with consistent focus rings</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap items-center gap-3">
            <Button variant="primary" onClick={() => setShowPreviewBanner(true)}>
              Show Preview Notice
            </Button>
            <Button
              variant="secondary"
              onClick={() => setSampleVariant('success')}
            >
              Set Success Tone
            </Button>
            <Button
              variant="outline"
              onClick={() => setSampleVariant('warning')}
            >
              Set Warning Tone
            </Button>
            <Button
              variant="ghost"
              onClick={() => setSampleVariant('info')}
            >
              Reset Info Tone
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Status Indicators</CardTitle>
            <CardDescription>Semantic pills for pipeline and system telemetry</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap items-center gap-3">
            <StatusBadge label="Online / Verified" tone="success" />
            <StatusBadge label="Phase 0 Active" tone="info" />
            <StatusBadge label="Interface Ready" tone="cyan" />
            <StatusBadge label="Policy Notice" tone="warning" />
            <StatusBadge label="Validation Error" tone="error" />
            <StatusBadge label="Inactive" tone="neutral" />
          </CardContent>
        </Card>
      </div>

      {/* Interactive Form Controls & Notifications */}
      <Card>
        <CardHeader>
          <CardTitle>Form Controls & Notifications</CardTitle>
          <CardDescription>
            Live interactive preview — edit fields below to update the notification banner
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <TextInput
              id="preview-title"
              label="Notification Title"
              value={sampleText}
              onChange={(e) => setSampleText(e.target.value)}
              helperText="Updates the live notification banner below."
            />
            <SelectField
              id="preview-tone"
              label="Notification Variant"
              value={sampleVariant}
              onChange={(e) => setSampleVariant(e.target.value)}
              options={[
                { value: 'info', label: 'Info (Electric Blue)' },
                { value: 'success', label: 'Success (Emerald)' },
                { value: 'warning', label: 'Warning (Amber)' },
                { value: 'error', label: 'Error (Rose)' },
              ]}
            />
          </div>

          {showPreviewBanner ? (
            <NotificationBanner
              variant={sampleVariant}
              title={sampleText || 'HEALTH KAVACH AI Notification'}
              message="This live component demonstrates accessible contrast, semantic iconography, and dismissible state."
              onDismiss={() => setShowPreviewBanner(false)}
            />
          ) : (
            <div className="flex items-center justify-between rounded-xl border border-dashed border-slate-300 px-4 py-3 text-sm text-slate-500">
              <span>Preview banner dismissed.</span>
              <Button size="sm" variant="outline" onClick={() => setShowPreviewBanner(true)}>
                Restore Banner
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
