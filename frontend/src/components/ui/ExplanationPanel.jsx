import React from 'react';
import { Info } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './Card';

export function ExplanationPanel({ title, description, items = [] }) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-start justify-between gap-4">
        <div>
          <CardTitle>{title}</CardTitle>
          {description && <CardDescription>{description}</CardDescription>}
        </div>
        <div className="rounded-2xl bg-[#B7C9E8]/60 p-2 text-[#202020] shrink-0">
          <Info className="h-4 w-4" />
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {items.map((item) => (
          <div
            key={item.label}
            className="rounded-2xl bg-[#FAF7F0] px-4 py-3 border border-[#ECE7DA]"
          >
            <p className="text-xs font-bold text-[#202020]">{item.label}</p>
            <p className="mt-1 text-xs leading-relaxed text-[#777777]">{item.text}</p>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
