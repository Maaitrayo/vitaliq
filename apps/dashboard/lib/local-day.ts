export type LocalDay = { date: string; nextDate: string; timeZone: string };

export function localDay(now = new Date()): LocalDay {
  const year = now.getFullYear();
  const month = now.getMonth();
  const date = now.getDate();

  // Use UTC for calendar arithmetic so DST cannot change the date boundary.
  return {
    date: new Date(Date.UTC(year, month, date)).toISOString().slice(0, 10),
    nextDate: new Date(Date.UTC(year, month, date + 1)).toISOString().slice(0, 10),
    timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
  };
}

export function selectLocalDay(value: string | string[] | undefined, today: LocalDay): LocalDay | null {
  if (value === undefined || value === today.date) return today;
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value) ||
      value.startsWith("0000") || value > today.date) return null;

  const date = new Date(`${value}T00:00:00Z`);
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== value) return null;

  date.setUTCDate(date.getUTCDate() + 1);
  return { date: value, nextDate: date.toISOString().slice(0, 10), timeZone: today.timeZone };
}

const calendarDate = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeZone: "UTC" });
const dateTime = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

export function formatCalendarDate(date: string) {
  return calendarDate.format(new Date(`${date}T00:00:00Z`));
}

export function formatImportTime(timestamp: string) {
  return dateTime.format(new Date(timestamp));
}
