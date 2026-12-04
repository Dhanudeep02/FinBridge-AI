import { formatMinorInr } from "../../services/financeService";

interface BarPoint {
  label: string;
  valueMinor: number;
  secondaryMinor?: number;
}

interface MonthlyBarChartProps {
  title: string;
  points: BarPoint[];
  primaryLabel?: string;
  secondaryLabel?: string;
}

export function MonthlyBarChart({
  title,
  points,
  primaryLabel = "Amount",
  secondaryLabel,
}: MonthlyBarChartProps) {
  if (points.length === 0) {
    return <p className="fb-empty-text">No monthly data recorded yet.</p>;
  }

  const maxMinor = Math.max(
    1,
    ...points.flatMap((p) => [p.valueMinor, p.secondaryMinor ?? 0])
  );

  return (
    <div className="fb-chart" role="region" aria-label={title}>
      <div className="fb-chart-legend">
        <span className="fb-legend-item">
          <span className="fb-dot fb-dot--primary" /> {primaryLabel}
        </span>
        {secondaryLabel ? (
          <span className="fb-legend-item">
            <span className="fb-dot fb-dot--secondary" /> {secondaryLabel}
          </span>
        ) : null}
      </div>

      <div className="fb-bar-list">
        {points.map((pt) => {
          const primaryPct = Math.max(2, Math.round((pt.valueMinor / maxMinor) * 100));
          const secondaryPct =
            pt.secondaryMinor !== undefined
              ? Math.max(2, Math.round((pt.secondaryMinor / maxMinor) * 100))
              : null;
          return (
            <div key={pt.label} className="fb-bar-row">
              <span className="fb-bar-label">{pt.label}</span>
              <div className="fb-bar-tracks">
                <div className="fb-bar-track">
                  <div
                    className="fb-bar-fill fb-bar-fill--primary"
                    style={{ width: `${primaryPct}%` }}
                  />
                </div>
                {secondaryPct !== null ? (
                  <div className="fb-bar-track">
                    <div
                      className="fb-bar-fill fb-bar-fill--secondary"
                      style={{ width: `${secondaryPct}%` }}
                    />
                  </div>
                ) : null}
              </div>
              <span className="fb-bar-value">
                {formatMinorInr(pt.valueMinor)}
                {pt.secondaryMinor !== undefined
                  ? ` / ${formatMinorInr(pt.secondaryMinor)}`
                  : ""}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

