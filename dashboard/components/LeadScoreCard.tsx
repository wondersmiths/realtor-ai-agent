'use client';

interface LeadScoreCardProps {
  score: number | null;
  label: 'high' | 'medium' | 'low' | null;
  confidence?: number | null;
  showScore?: boolean;
}

export default function LeadScoreCard({
  score,
  label,
  confidence,
  showScore = true,
}: LeadScoreCardProps) {
  if (!label) {
    return (
      <span className="badge bg-gray-100 text-gray-500">
        Unscored
      </span>
    );
  }

  const colorMap: Record<string, { bg: string; text: string; ring: string }> = {
    high: { bg: 'bg-emerald-100', text: 'text-emerald-800', ring: 'ring-emerald-600/20' },
    medium: { bg: 'bg-amber-100', text: 'text-amber-800', ring: 'ring-amber-600/20' },
    low: { bg: 'bg-red-100', text: 'text-red-800', ring: 'ring-red-600/20' },
  };

  const colors = colorMap[label] || colorMap.low;

  return (
    <div className="inline-flex items-center gap-1.5">
      <span
        className={`badge ${colors.bg} ${colors.text} ring-1 ring-inset ${colors.ring}`}
      >
        {label.charAt(0).toUpperCase() + label.slice(1)}
        {showScore && score !== null && (
          <span className="ml-1 opacity-75">({score})</span>
        )}
      </span>
      {confidence !== null && confidence !== undefined && (
        <span className="text-xs text-gray-400" title={`Confidence: ${Math.round(confidence * 100)}%`}>
          {Math.round(confidence * 100)}%
        </span>
      )}
    </div>
  );
}
