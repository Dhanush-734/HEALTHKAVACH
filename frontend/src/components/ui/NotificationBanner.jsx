import React from 'react';
import { AlertCircle, CheckCircle2, Info, TriangleAlert, X } from 'lucide-react';
import { cn } from '../../utils/cn';

const VARIANTS = {
  info: {
    container: 'bg-[#B7C9E8]/40 border-[#B7C9E8] text-[#202020]',
    icon: Info,
    iconColor: 'text-[#202020]',
  },
  success: {
    container: 'bg-[#A9BD83]/30 border-[#A9BD83] text-[#202020]',
    icon: CheckCircle2,
    iconColor: 'text-emerald-700',
  },
  warning: {
    container: 'bg-[#F4DF78]/45 border-[#F4DF78] text-[#202020]',
    icon: TriangleAlert,
    iconColor: 'text-amber-700',
  },
  error: {
    container: 'bg-rose-50 border-rose-200 text-rose-950',
    icon: AlertCircle,
    iconColor: 'text-rose-600',
  },
};

export function NotificationBanner({
  variant = 'info',
  title,
  message,
  onDismiss,
  className = '',
}) {
  const config = VARIANTS[variant] || VARIANTS.info;
  const Icon = config.icon;

  return (
    <div
      role="status"
      className={cn(
        'flex items-start justify-between gap-3 rounded-2xl border px-4 py-3 text-sm',
        config.container,
        className
      )}
    >
      <div className="flex items-start gap-3">
        <Icon className={cn('mt-0.5 h-4 w-4 shrink-0', config.iconColor)} />
        <div>
          {title && <p className="text-xs font-bold">{title}</p>}
          {message && <p className="mt-0.5 text-xs leading-relaxed opacity-85">{message}</p>}
        </div>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss notification"
          className="rounded-full p-1 opacity-60 transition hover:bg-black/5 hover:opacity-100"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      )}
    </div>
  );
}
