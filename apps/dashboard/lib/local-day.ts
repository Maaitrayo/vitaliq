export type LocalDay = { date: string; nextDate: string; timeZone: string };

const reportingTimeZone = "Asia/Kolkata";
const reportingDate = new Intl.DateTimeFormat("en-CA", { dateStyle: "short", timeZone: reportingTimeZone });

export function localDay(now = new Date()): LocalDay {
  const date = reportingDate.format(now);
  return { date, nextDate: shiftCalendarDate(date, 1), timeZone: reportingTimeZone };
}

export function shiftCalendarDate(value: string, days: number) {
  const date = new Date(`${value}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

export function selectLocalDay(value: string | string[] | undefined, today: LocalDay): LocalDay | null {
  if (value === undefined || value === today.date) return today;
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value) ||
      value.startsWith("0000") || value > today.date) return null;

  const date = new Date(`${value}T00:00:00Z`);
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== value) return null;

  return { date: value, nextDate: shiftCalendarDate(value, 1), timeZone: today.timeZone };
}

const calendarDate = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeZone: "UTC" });
const dateTime = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });
const reportingDateTime = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium", timeStyle: "short", timeZone: reportingTimeZone,
});

export function formatCalendarDate(date: string) {
  return calendarDate.format(new Date(`${date}T00:00:00Z`));
}

export function formatImportTime(timestamp: string, timeZone?: string) {
  const formatter = timeZone === reportingTimeZone ? reportingDateTime : dateTime;
  return formatter.format(new Date(timestamp));
}
