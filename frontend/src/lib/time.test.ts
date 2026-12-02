import { describe, expect, it } from "vitest";
import { fmtTime, hourIn, icsFor, nextDays } from "./time";

describe("time helpers", () => {
  it("formats in the business time zone, not the browser's", () => {
    expect(fmtTime("2030-01-07T05:00:00+00:00", "Asia/Dubai")).toBe("09:00");
    expect(hourIn("2030-01-07T13:30:00+00:00", "Asia/Dubai")).toBe(17);
  });

  it("lists upcoming days in the business zone", () => {
    const days = nextDays(3, "Asia/Dubai", new Date("2030-01-06T21:00:00Z")); // already Jan 7 in Dubai
    expect(days).toEqual(["2030-01-07", "2030-01-08", "2030-01-09"]);
  });

  it("builds a valid calendar event", () => {
    const ics = icsFor({ reference: "BK-ABC123", starts_at: "2030-01-07T05:00:00+00:00", ends_at: "2030-01-07T06:00:00+00:00", service: { name: "Massage" }, staff: { name: "Ana" } }, "Glow");
    expect(ics).toContain("DTSTART:20300107T050000Z");
    expect(ics).toContain("SUMMARY:Massage – Glow");
  });
});
