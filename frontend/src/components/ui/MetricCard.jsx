import React from 'react';
import { HelpCircle } from 'lucide-react';
import { Card, CardContent } from './Card';
import { cn } from '../../utils/cn';

const ACCENT_CLASSES = {
  blue: 'bg-[#B9CBE8]/60 text-[#202124]',
  cyan: 'bg-[#F5E17D]/70 text-[#202124]',
  emerald: 'bg-[#B0C48D]/55 text-[#202124]',
  amber: 'bg-[#EDB6D9]/65 text-[#202124]',
  navy: 'bg-[#6245D9]/12 text-[#6245D9]',
};

export function MetricCard({ label, value, subtext, icon: Icon, accent = 'blue', tooltip }) {
  return (
    <Card className="h-full">
      <CardContent className="flex items-start justify-between gap-4 pt-5">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <p className="text-[11px] font-medium uppercase tracking-wider text-[#737373]">
              {label}
            </p>
            {tooltip && (
              <span title={tooltip} className="cursor-help text-[#737373] hover:text-[#202124]">
                <HelpCircle className="h-3.5 w-3.5" />
              </span>
            )}
          </div>
          <p className="mt-2 truncate text-[26px] font-bold tracking-tight text-[#202124]">
            {value}
          </p>
          {subtext && <p className="mt-1 text-xs text-[#737373]">{subtext}</p>}
        </div>
        {Icon && (
          <div
            className={cn(
              'shrink-0 rounded-2xl p-2.5',
              ACCENT_CLASSES[accent] || ACCENT_CLASSES.blue
            )}
          >
            <Icon className="h-5 w-5" />
          </div>
        )}
      </CardContent>
    </Card>
  );
}
