import React from 'react';
import { cn } from '../../utils/cn';

export function DataTable({ columns, rows, emptyMessage = 'No records available.' }) {
  return (
    <div className="overflow-x-auto rounded-2xl border border-[#ECE7DA] bg-white">
      <table className="min-w-full divide-y divide-[#F0ECE1] text-left text-sm">
        <thead className="bg-[#FAF7F0]">
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                scope="col"
                className={cn(
                  'whitespace-nowrap px-4 py-3 text-[11px] font-semibold uppercase tracking-wider text-[#777777]',
                  col.headerClassName
                )}
              >
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#F4F0E6] bg-white">
          {rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="px-4 py-8 text-center text-xs text-[#777777]">
                {emptyMessage}
              </td>
            </tr>
          ) : (
            rows.map((row, idx) => (
              <tr key={row.id ?? idx} className="transition-colors hover:bg-[#FAF7F0]">
                {columns.map((col) => (
                  <td key={col.key} className={cn('px-4 py-3 text-xs text-[#202020]', col.cellClassName)}>
                    {col.render ? col.render(row) : row[col.key]}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
