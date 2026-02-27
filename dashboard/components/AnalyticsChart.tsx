'use client';

import { useMemo } from 'react';

/* ----- Bar Chart ----- */

export interface BarChartDataItem {
  label: string;
  value: number;
  color?: string;
}

interface BarChartProps {
  title: string;
  data: BarChartDataItem[];
  height?: number;
  showValues?: boolean;
  formatValue?: (val: number) => string;
}

export function BarChart({
  title,
  data,
  height = 240,
  showValues = true,
  formatValue = (v) => String(v),
}: BarChartProps) {
  const maxValue = useMemo(() => Math.max(...data.map((d) => d.value), 1), [data]);

  const defaultColors = [
    '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
    '#06b6d4', '#f97316', '#ec4899',
  ];

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="text-sm font-semibold text-gray-900">{title}</h3>
      </div>
      <div className="card-body">
        <div className="flex items-end gap-3" style={{ height }}>
          {data.map((item, i) => {
            const barHeight = (item.value / maxValue) * 100;
            const color = item.color || defaultColors[i % defaultColors.length];
            return (
              <div key={i} className="flex flex-1 flex-col items-center gap-2">
                <div className="relative w-full flex flex-col items-center justify-end" style={{ height: height - 40 }}>
                  {showValues && (
                    <span className="text-xs font-medium text-gray-600 mb-1">
                      {formatValue(item.value)}
                    </span>
                  )}
                  <div
                    className="w-full max-w-[48px] rounded-t-md animate-bar-grow"
                    style={{
                      height: `${barHeight}%`,
                      backgroundColor: color,
                      minHeight: item.value > 0 ? '4px' : '0',
                    }}
                  />
                </div>
                <span className="text-xs text-gray-500 text-center truncate w-full" title={item.label}>
                  {item.label}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

/* ----- Pie Chart ----- */

export interface PieChartDataItem {
  label: string;
  value: number;
  color?: string;
}

interface PieChartProps {
  title: string;
  data: PieChartDataItem[];
  size?: number;
}

export function PieChart({ title, data, size = 180 }: PieChartProps) {
  const defaultColors = [
    '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
    '#06b6d4', '#f97316', '#ec4899',
  ];

  const total = useMemo(() => data.reduce((sum, d) => sum + d.value, 0), [data]);

  const segments = useMemo(() => {
    let cumulative = 0;
    return data.map((item, i) => {
      const percentage = total > 0 ? (item.value / total) * 100 : 0;
      const start = cumulative;
      cumulative += percentage;
      return {
        ...item,
        color: item.color || defaultColors[i % defaultColors.length],
        percentage,
        start,
        end: cumulative,
      };
    });
  }, [data, total, defaultColors]);

  // Build conic-gradient string
  const gradientStops = segments
    .map((seg) => `${seg.color} ${seg.start}% ${seg.end}%`)
    .join(', ');
  const gradient = total > 0 ? `conic-gradient(${gradientStops})` : 'conic-gradient(#e5e7eb 0% 100%)';

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="text-sm font-semibold text-gray-900">{title}</h3>
      </div>
      <div className="card-body">
        <div className="flex items-center gap-8">
          <div
            className="rounded-full animate-pie-reveal flex-shrink-0"
            style={{
              width: size,
              height: size,
              background: gradient,
            }}
          />
          <div className="space-y-2 flex-1 min-w-0">
            {segments.map((seg, i) => (
              <div key={i} className="flex items-center gap-2">
                <span
                  className="h-3 w-3 rounded-full flex-shrink-0"
                  style={{ backgroundColor: seg.color }}
                />
                <span className="text-sm text-gray-700 truncate flex-1">{seg.label}</span>
                <span className="text-sm font-medium text-gray-900">{seg.value}</span>
                <span className="text-xs text-gray-400">
                  ({seg.percentage.toFixed(0)}%)
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

/* ----- Funnel Chart ----- */

export interface FunnelDataItem {
  label: string;
  value: number;
  color?: string;
  subLabel?: string;
}

interface FunnelChartProps {
  title: string;
  data: FunnelDataItem[];
}

export function FunnelChart({ title, data }: FunnelChartProps) {
  const maxValue = useMemo(() => Math.max(...data.map((d) => d.value), 1), [data]);

  const defaultColors = [
    '#3b82f6', '#60a5fa', '#10b981', '#34d399', '#f59e0b', '#fbbf24',
  ];

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="text-sm font-semibold text-gray-900">{title}</h3>
      </div>
      <div className="card-body space-y-3">
        {data.map((item, i) => {
          const widthPct = Math.max((item.value / maxValue) * 100, 8);
          const color = item.color || defaultColors[i % defaultColors.length];
          return (
            <div key={i}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-gray-700">{item.label}</span>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-gray-900">{item.value}</span>
                  {item.subLabel && (
                    <span className="text-xs text-gray-400">{item.subLabel}</span>
                  )}
                </div>
              </div>
              <div className="h-8 w-full rounded-lg bg-gray-100 overflow-hidden">
                <div
                  className="h-full rounded-lg transition-all duration-700 ease-out"
                  style={{
                    width: `${widthPct}%`,
                    backgroundColor: color,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
