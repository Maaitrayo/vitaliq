"use client";

import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { HeartDay } from "../../lib/backend-api";

export function HeartChart({ days, unit }: { days: HeartDay[]; unit: string }) {
  const points = days.map((point) => ({
    date: point.date, daily: point.value === null ? null : Number(point.value),
    baseline: point.baseline_median === null ? null : Number(point.baseline_median),
  }));
  if (!points.some((point) => point.daily !== null)) return null;

  return (
    <div className="heart-chart" aria-hidden="true">
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <LineChart data={points} margin={{ left: 4, right: 14, top: 12 }} accessibilityLayer={false}>
          <XAxis dataKey="date" tickFormatter={(date: string) => date.slice(5)} minTickGap={26}
            tick={{ fill: "var(--color-muted)", fontSize: 12 }} />
          <YAxis width={48} domain={["auto", "auto"]} tick={{ fill: "var(--color-muted)", fontSize: 12 }} />
          <Tooltip contentStyle={{ background: "var(--color-canvas)", borderColor: "var(--color-border)" }}
            formatter={(value) => `${Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })} ${unit}`} />
          <Line type="linear" dataKey="daily" name="Daily value" stroke="var(--color-accent)"
            strokeWidth={2} dot={{ r: 3 }} isAnimationActive={false} />
          <Line type="linear" dataKey="baseline" name="Prior baseline" stroke="var(--color-caution)"
            strokeDasharray="5 4" dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
