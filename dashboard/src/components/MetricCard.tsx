interface MetricCardProps {
  title: string;
  value: string;
  subtitle?: string;
  trend?: "up" | "down" | "neutral";
}

export function MetricCard({ title, value, subtitle, trend }: MetricCardProps) {
  const trendColor =
    trend === "up"
      ? "text-green-500"
      : trend === "down"
        ? "text-red-500"
        : "text-slate-500";

  return (
    <div className="bg-white rounded-lg p-4 shadow-sm border">
      <div className="text-xs text-slate-500 uppercase tracking-wide">
        {title}
      </div>
      <div className="text-3xl font-bold mt-1">{value}</div>
      {subtitle && (
        <div className={`text-xs mt-1 ${trendColor}`}>{subtitle}</div>
      )}
    </div>
  );
}
