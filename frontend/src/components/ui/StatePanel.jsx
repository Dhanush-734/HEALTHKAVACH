import React from 'react';
import { AlertCircle, Inbox, Loader2, RefreshCw } from 'lucide-react';
import { Button } from './Button';
import { Card, CardContent } from './Card';

export function LoadingState({ message = 'Loading live platform telemetry...' }) {
  return (
    <Card>
      <CardContent className="flex flex-col items-center justify-center py-12 text-center">
        <Loader2 className="h-7 w-7 animate-spin text-[#202020]" />
        <p className="mt-3 text-xs font-medium text-[#777777]">{message}</p>
      </CardContent>
    </Card>
  );
}

export function EmptyState({ title = 'No Data Available', message, action }) {
  return (
    <Card>
      <CardContent className="flex flex-col items-center justify-center py-12 text-center">
        <div className="rounded-2xl bg-[#F8F4EA] p-3 text-[#777777]">
          <Inbox className="h-6 w-6" />
        </div>
        <h3 className="mt-3 text-sm font-bold text-[#202020]">{title}</h3>
        {message && <p className="mt-1 max-w-md text-xs text-[#777777]">{message}</p>}
        {action && <div className="mt-4">{action}</div>}
      </CardContent>
    </Card>
  );
}

export function ErrorState({ title = 'Request Failed', message, onRetry }) {
  return (
    <Card className="border-rose-200 bg-rose-50/60">
      <CardContent className="flex flex-col items-center justify-center py-10 text-center">
        <div className="rounded-2xl bg-rose-100 p-3 text-rose-600">
          <AlertCircle className="h-6 w-6" />
        </div>
        <h3 className="mt-3 text-sm font-bold text-rose-950">{title}</h3>
        <p className="mt-1 max-w-lg text-xs text-rose-800">{message}</p>
        {onRetry && (
          <Button variant="outline" size="sm" onClick={onRetry} className="mt-4">
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </Button>
        )}
      </CardContent>
    </Card>
  );
}
