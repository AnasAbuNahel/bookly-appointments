/** All display uses the business time zone, so customers abroad see the clinic's local time. */
export function fmtTime(iso: string, tz: string): string {
  return new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: tz }).format(new Date(iso));
}

export function fmtDate(iso: string, tz: string, opts: Intl.DateTimeFormatOptions = { weekday: "long", day: "numeric", month: "long" }): string {
  return new Intl.DateTimeFormat("en-GB", { ...opts, timeZone: tz }).format(new Date(iso));
}

export function hourIn(iso: string, tz: string): number {
  return Number(new Intl.DateTimeFormat("en-GB", { hour: "2-digit", hour12: false, timeZone: tz }).format(new Date(iso)));
}

/** Next `n` calendar days as YYYY-MM-DD, starting today in the business time zone. */
export function nextDays(n: number, tz: string, from = new Date()): string[] {
  const fmt = new Intl.DateTimeFormat("en-CA", { timeZone: tz }); // en-CA gives YYYY-MM-DD
  return Array.from({ length: n }, (_, i) => fmt.format(new Date(from.getTime() + i * 86_400_000)));
}

export function money(v: string | number): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(Number(v));
}

/** Builds an .ics calendar file so customers can add the appointment in one tap. */
export function icsFor(b: { reference: string; starts_at: string; ends_at: string; service: { name: string }; staff: { name: string } }, business: string): string {
  const stamp = (iso: string) => new Date(iso).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
  return [
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Bookly//EN", "BEGIN:VEVENT",
    `UID:${b.reference}@bookly`, `DTSTAMP:${stamp(new Date().toISOString())}`,
    `DTSTART:${stamp(b.starts_at)}`, `DTEND:${stamp(b.ends_at)}`,
    `SUMMARY:${b.service.name} – ${business}`, `DESCRIPTION:With ${b.staff.name}. Ref ${b.reference}`,
    "END:VEVENT", "END:VCALENDAR",
  ].join("\r\n");
}
