'use client';

interface StatItem {
  label: string;
  value: string | number;
  change?: string;
  changeType?: 'positive' | 'negative' | 'neutral';
  icon: React.ReactNode;
}

interface DashboardStatsProps {
  stats: StatItem[];
  loading?: boolean;
}

function StatCardSkeleton() {
  return (
    <div className="stat-card animate-pulse">
      <div className="flex items-center justify-between">
        <div className="h-4 w-24 rounded bg-gray-200" />
        <div className="h-10 w-10 rounded-lg bg-gray-200" />
      </div>
      <div className="mt-4 h-8 w-20 rounded bg-gray-200" />
      <div className="mt-2 h-3 w-32 rounded bg-gray-200" />
    </div>
  );
}

export default function DashboardStats({ stats, loading }: DashboardStatsProps) {
  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <StatCardSkeleton key={i} />
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
      {stats.map((stat, index) => (
        <div key={index} className="stat-card">
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium text-gray-500">{stat.label}</p>
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
              {stat.icon}
            </div>
          </div>
          <p className="mt-4 text-3xl font-bold text-gray-900">{stat.value}</p>
          {stat.change && (
            <p className="mt-2 flex items-center gap-1 text-sm">
              {stat.changeType === 'positive' && (
                <svg className="h-4 w-4 text-emerald-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M7 11l5-5m0 0l5 5m-5-5v12" />
                </svg>
              )}
              {stat.changeType === 'negative' && (
                <svg className="h-4 w-4 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M17 13l-5 5m0 0l-5-5m5 5V6" />
                </svg>
              )}
              <span
                className={
                  stat.changeType === 'positive'
                    ? 'text-emerald-600'
                    : stat.changeType === 'negative'
                    ? 'text-red-600'
                    : 'text-gray-500'
                }
              >
                {stat.change}
              </span>
            </p>
          )}
        </div>
      ))}
    </div>
  );
}
