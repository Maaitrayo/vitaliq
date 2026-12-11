"use client";

import { useState, type CSSProperties } from "react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ActivityGoal, ActivityTrendDay } from "../../lib/backend-api";
import { activityNumber } from "./activity-metrics";

const trendDate = new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeZone: "UTC" });
const goalLabels = { move: "Move", exercise: "Exercise", stand: "Stand" };
const trendMetrics = {
  steps: { label: "Steps", unit: "" },
  exercise_minutes: { label: "Exercise minutes", unit: " min" },
  workout_count: { label: "Workout count", unit: "" },
} as const;

function formatTrendDate(date: string) {
  return trendDate.format(new Date(`${date}T00:00:00Z`));
}

export function ActivityGoalRings({ goals }: { goals: ActivityGoal[] }) {
  return (
    <ul className="activity-rings">
      {goals.map(({ kind, unit, value, goal }) => {
        const percentage = value === null || goal === null ? null : Math.floor(Number(value) / Number(goal) * 100);
        const progress = percentage === null ? 0 : Math.min(percentage, 100);
        return (
          <li key={kind} data-ring={kind}>
            <div className="activity-ring" aria-hidden="true" style={{ "--ring-progress": `${progress}%` } as CSSProperties}>
              <span>{percentage === null ? "—" : `${activityNumber(percentage)}%`}</span>
            </div>
            <h3>{goalLabels[kind]}</h3>
            {value !== null && goal !== null ? (
              <p>{activityNumber(value)} / {activityNumber(goal)} {unit}<span className="sr-only">, {percentage}% of goal</span></p>
            ) : (
              <p>
                {value === null ? "Total unavailable" : `${activityNumber(value)} ${unit}`}
                <small className="activity-note">{goal === null ? "Goal unavailable" : `Goal: ${activityNumber(goal)} ${unit}`}</small>
              </p>
            )}
          </li>
        );
      })}
    </ul>
  );
}

export function ActivityTrend({ days, selectedDate }: { days: ActivityTrendDay[]; selectedDate: string }) {
  const [metric, setMetric] = useState<keyof typeof trendMetrics>("steps");
  const { label, unit } = trendMetrics[metric];
  const points = days.map((day) => ({
    date: day.date, value: day[metric] === null ? null : Number(day[metric]),
  }));
  const hasValues = points.some((point) => point.value !== null);

  return (
    <>
      <div className="coverage-date-field activity-trend-control">
        <label htmlFor="activity-trend-metric">Trend metric</label>
        <select id="activity-trend-metric" value={metric}
          onChange={(event) => setMetric(event.target.value as keyof typeof trendMetrics)}>
          {Object.entries(trendMetrics).map(([key, option]) => <option key={key} value={key}>{option.label}</option>)}
        </select>
      </div>
      {hasValues ? (
        <div className="activity-trend-chart" aria-hidden="true">
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <BarChart data={points} margin={{ top: 12, right: 12, bottom: 2, left: 4 }}
              accessibilityLayer={false}>
              <XAxis dataKey="date" tickFormatter={(date: string) => date.slice(-2)} minTickGap={22}
                tick={{ fill: "var(--color-muted)", fontSize: 12 }} />
              <YAxis width={48} allowDecimals={metric === "exercise_minutes"}
                tick={{ fill: "var(--color-muted)", fontSize: 12 }} />
              <Tooltip labelFormatter={(date) => formatTrendDate(String(date))}
                contentStyle={{ background: "var(--color-canvas)", borderColor: "var(--color-border)" }}
                formatter={(value) => `${activityNumber(Number(value))}${unit}`} />
              <Bar dataKey="value" name={label} maxBarSize={32} radius={[4, 4, 0, 0]} isAnimationActive={false}>
                {points.map((point) => <Cell key={point.date} fill={point.date === selectedDate
                  ? "var(--color-accent)" : "var(--activity-trend-bar)"} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : <p className="message">No observations for this trend.</p>}
      <details className="activity-trend-values">
        <summary>Daily trend values</summary>
        <table>
          <thead><tr><th scope="col">Date</th><th scope="col">{label}</th></tr></thead>
          <tbody>
            {points.map((point) => (
              <tr key={point.date} aria-current={point.date === selectedDate ? "date" : undefined}>
                <th scope="row"><time dateTime={point.date}>{formatTrendDate(point.date)}</time></th>
                <td>{point.value === null ? "No observations" : `${activityNumber(point.value)}${unit}`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </>
  );
}
