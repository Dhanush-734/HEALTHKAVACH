import React from 'react';
import { ShieldAlert } from 'lucide-react';

export function SuppressionAlert({
  reason = 'Result suppressed because the cohort size is below the minimum privacy threshold.',
  threshold = 10,
  decision,
}) {
  return (
    <div className="rounded-3xl bg-[#F4DF78]/65 p-5 text-[#202020]">
      <div className="flex items-start gap-3">
        <div className="rounded-2xl bg-[#151515] p-2 text-[#F4DF78] shrink-0">
          <ShieldAlert className="h-5 w-5" />
        </div>
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <p className="text-sm font-bold">Privacy Disclosure Suppression</p>
            {decision && (
              <span className="rounded-full bg-white/80 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#202020]">
                {decision}
              </span>
            )}
          </div>
          <p className="text-xs leading-relaxed text-[#202020]/90">{reason}</p>
          <p className="text-[11px] font-semibold text-[#202020]/75">
            Minimum cohort threshold enforced: {threshold} patients.
          </p>
        </div>
      </div>
    </div>
  );
}
