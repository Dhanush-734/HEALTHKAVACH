import React from 'react';
import { AlertTriangle, CheckCircle2, Clock } from 'lucide-react';
import { cn } from '../../utils/cn';

/**
 * Shared pastel stage theme tokens unifying Clinical Data Pipeline and Overview Dashboard.
 */
export const STAGE_THEMES = {
  yellow: {
    card: 'bg-gradient-to-b from-[#FFFDF4] via-[#FEF8DC] to-[#F5E17D]/60 border-[#EADCA0] hover:border-[#DEC96D]',
    activeRing: 'ring-2 ring-[#202124] ring-offset-2 ring-offset-[#F8F6EF]',
    stepPill: 'bg-[#F5E17D]/85 text-[#202124]',
    iconCircle: 'bg-[#F5E17D] text-[#202124]',
    waveFill: '#EFE092',
    detailHeader: 'bg-[#F5E17D]/35',
    detailBorder: 'border-[#EADCA0]',
    kpiIcon: 'bg-[#FEF8DC] border border-[#EADCA0]/80 text-[#202124]',
  },
  sage: {
    card: 'bg-gradient-to-b from-[#FAFCF7] via-[#F2F7EB] to-[#B0C48D]/55 border-[#C5D5AA] hover:border-[#A4BC7B]',
    activeRing: 'ring-2 ring-[#202124] ring-offset-2 ring-offset-[#F8F6EF]',
    stepPill: 'bg-[#B0C48D]/55 text-[#202124]',
    iconCircle: 'bg-[#B0C48D]/90 text-[#202124]',
    waveFill: '#C5D8A9',
    detailHeader: 'bg-[#B0C48D]/30',
    detailBorder: 'border-[#C5D5AA]',
    kpiIcon: 'bg-[#F2F7EB] border border-[#C5D5AA]/80 text-[#202124]',
  },
  blue: {
    card: 'bg-gradient-to-b from-[#F8FBFF] via-[#EEF4FC] to-[#B9CBE8]/65 border-[#C6D6EE] hover:border-[#9EB9E2]',
    activeRing: 'ring-2 ring-[#202124] ring-offset-2 ring-offset-[#F8F6EF]',
    stepPill: 'bg-[#B9CBE8]/75 text-[#202124]',
    iconCircle: 'bg-[#B9CBE8] text-[#202124]',
    waveFill: '#C4D7F2',
    detailHeader: 'bg-[#B9CBE8]/35',
    detailBorder: 'border-[#C6D6EE]',
    kpiIcon: 'bg-[#EEF4FC] border border-[#C6D6EE]/80 text-[#202124]',
  },
  pink: {
    card: 'bg-gradient-to-b from-[#FFF9FC] via-[#FDF0F7] to-[#EDB6D9]/60 border-[#EBC4DD] hover:border-[#DFA0C9]',
    activeRing: 'ring-2 ring-[#202124] ring-offset-2 ring-offset-[#F8F6EF]',
    stepPill: 'bg-[#EDB6D9]/80 text-[#202124]',
    iconCircle: 'bg-[#EDB6D9] text-[#202124]',
    waveFill: '#F1C5E1',
    detailHeader: 'bg-[#EDB6D9]/40',
    detailBorder: 'border-[#EBC4DD]',
    kpiIcon: 'bg-[#FDF0F7] border border-[#EBC4DD]/80 text-[#202124]',
  },
};

export function formatIntegerCount(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—';
  }
  return Number(value).toLocaleString('en-US');
}

export function PastelWaveAccent({ fill, className = '' }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 300 56"
      preserveAspectRatio="none"
      className={cn(
        'pointer-events-none absolute bottom-0 left-0 right-0 h-14 w-full opacity-50',
        className
      )}
    >
      <path
        d="M0,38 C75,14 140,48 220,24 C255,14 282,18 300,26 L300,56 L0,56 Z"
        fill={fill}
      />
    </svg>
  );
}

export function StageStatusPill({ status, customLabels = {} }) {
  if (status === 'completed') {
    return (
      <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-[#D9F2E4] px-2.5 py-0.5 text-[10.5px] min-[1400px]:text-[11px] font-semibold text-[#1D7A4B] border border-[#299B68]/20">
        <CheckCircle2 className="h-3 w-3 shrink-0" />
        {customLabels.completed || 'Completed'}
      </span>
    );
  }
  if (status === 'suppressed') {
    return (
      <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-[#F5E17D]/90 px-2.5 py-0.5 text-[10.5px] min-[1400px]:text-[11px] font-semibold text-[#7A5908] border border-[#D69B35]/25">
        <AlertTriangle className="h-3 w-3 shrink-0" />
        {customLabels.suppressed || 'Suppressed'}
      </span>
    );
  }
  if (status === 'failed') {
    return (
      <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-[#D75C5C]/15 px-2.5 py-0.5 text-[10.5px] min-[1400px]:text-[11px] font-semibold text-[#B93838] border border-[#D75C5C]/25">
        <AlertTriangle className="h-3 w-3 shrink-0" />
        {customLabels.failed || 'Failed'}
      </span>
    );
  }
  return (
    <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-white/90 px-2.5 py-0.5 text-[10.5px] min-[1400px]:text-[11px] font-semibold text-[#737373] border border-[#E7E1D4]">
      <Clock className="h-3 w-3 shrink-0" />
      {customLabels.pending || 'Pending'}
    </span>
  );
}
