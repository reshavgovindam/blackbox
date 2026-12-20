export function shortIdentifier(value: string): string {
  return value.length > 14
    ? `${value.slice(0, 8)}…${value.slice(-4)}`
    : value;
}

export function evidenceTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unavailable";
  const day = new Intl.DateTimeFormat("en-GB", {
    day: "numeric", month: "short", year: "numeric", timeZone: "UTC",
  }).format(date);
  const time = new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: "UTC",
  }).format(date);
  return `${day} · ${time} UTC`;
}

export function humanize(value: string): string {
  const words = value.replace(/[_-]+/g, " ").trim();
  return words ? words[0].toUpperCase() + words.slice(1) : "";
}

export function eventCount(count: number): string {
  return `${count} ${count === 1 ? "event" : "events"}`;
}
