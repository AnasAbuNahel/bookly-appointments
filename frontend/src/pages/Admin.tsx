import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, ChevronLeft, ChevronRight, DollarSign, LogOut, Percent, Users, X } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Brand } from "../components/Brand";
import { api, ApiError } from "../lib/api";
import { useBusiness, useCatalog } from "../lib/hooks";
import { fmtDate, fmtTime, money, nextDays } from "../lib/time";
import type { Booking } from "../lib/types";

interface Stats { today: number; upcoming: number; week_revenue: string; cancellation_rate: number; popular: { name: string; count: number }[] }

function Login({ onDone }: { onDone: () => void }) {
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState<string | null>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try { await api("/admin/login", { method: "POST", body: form }); onDone(); }
    catch (err) { setError(err instanceof ApiError ? err.message : "Login failed"); }
  };
  return (
    <div className="grid min-h-dvh place-items-center px-5">
      <form onSubmit={submit} className="tile w-full max-w-sm space-y-4 p-8">
        <Brand name="Staff area" />
        <input className="field" type="email" required placeholder="Email" aria-label="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input className="field" type="password" required placeholder="Password" aria-label="Password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        {error && <p role="alert" className="rounded-xl bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
        <button className="btn-pine w-full">Sign in</button>
        <button type="button" className="w-full text-xs text-stone-500" onClick={() => setForm({ email: "admin@bookly.dev", password: "Admin12345!" })}>Use demo account</button>
      </form>
    </div>
  );
}

const DAY_START = 8;
const DAY_END = 20;
const HOUR_PX = 64;

export default function Admin() {
  const qc = useQueryClient();
  const business = useBusiness();
  const catalog = useCatalog();
  const tz = business.data?.timezone ?? "UTC";
  const today = nextDays(1, tz)[0];
  const [day, setDay] = useState(today);
  const me = useQuery({ queryKey: ["admin-me"], queryFn: () => api<{ email: string }>("/admin/me").catch(() => null), retry: false });
  const agenda = useQuery({ queryKey: ["agenda", day], queryFn: () => api<{ bookings: Booking[] }>(`/admin/agenda?date=${day}`), enabled: !!me.data });
  const stats = useQuery({ queryKey: ["stats"], queryFn: () => api<Stats>("/admin/stats"), enabled: !!me.data });
  const [selected, setSelected] = useState<Booking | null>(null);
  const cancel = useMutation({
    mutationFn: (id: number) => api(`/admin/bookings/${id}/cancel`, { method: "POST" }),
    onSuccess: () => { setSelected(null); qc.invalidateQueries({ queryKey: ["agenda"] }); qc.invalidateQueries({ queryKey: ["stats"] }); },
  });

  if (me.isLoading) return null;
  if (!me.data) return <Login onDone={() => qc.invalidateQueries({ queryKey: ["admin-me"] })} />;

  const shift = (n: number) => { const d = new Date(`${day}T12:00:00Z`); d.setUTCDate(d.getUTCDate() + n); setDay(d.toISOString().slice(0, 10)); };
  const staff = catalog.data?.staff ?? [];
  const minutesFromStart = (iso: string) => {
    const [h, m] = fmtTime(iso, tz).split(":").map(Number);
    return (h - DAY_START) * 60 + m;
  };
  const kpis = [
    { label: "Today", value: stats.data?.today ?? "–", icon: CalendarDays },
    { label: "Upcoming", value: stats.data?.upcoming ?? "–", icon: Users },
    { label: "Revenue this week", value: stats.data ? money(stats.data.week_revenue) : "–", icon: DollarSign },
    { label: "Cancellation rate", value: stats.data ? `${stats.data.cancellation_rate}%` : "–", icon: Percent },
  ];

  return (
    <div className="min-h-dvh">
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">
          <Brand name={business.data?.name} />
          <button type="button" className="btn-outline" onClick={async () => { await api("/admin/logout", { method: "POST" }); qc.setQueryData(["admin-me"], null); }}><LogOut className="size-4" /> Sign out</button>
        </div>
      </header>
      <main className="mx-auto max-w-7xl space-y-6 px-5 py-8">
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {kpis.map(({ label, value, icon: Icon }) => (
            <div key={label} className="tile p-5">
              <div className="flex items-center justify-between text-sm text-stone-500">{label}<Icon className="size-4" /></div>
              <p className="mt-2 font-display text-3xl text-pine-900">{value}</p>
            </div>
          ))}
        </div>

        <div className="tile overflow-hidden">
          <div className="flex flex-wrap items-center gap-3 border-b border-stone-100 p-4">
            <h1 className="font-display text-2xl text-pine-900">{fmtDate(`${day}T12:00:00Z`, "UTC")}</h1>
            <div className="ml-auto flex items-center gap-2">
              <button type="button" className="btn-outline px-3" onClick={() => shift(-1)} aria-label="Previous day"><ChevronLeft className="size-4" /></button>
              <button type="button" className="btn-outline" onClick={() => setDay(today)}>Today</button>
              <button type="button" className="btn-outline px-3" onClick={() => shift(1)} aria-label="Next day"><ChevronRight className="size-4" /></button>
              <input type="date" className="field w-auto py-2" value={day} onChange={(e) => e.target.value && setDay(e.target.value)} aria-label="Pick date" />
            </div>
          </div>
          <div className="overflow-x-auto">
            <div className="grid min-w-[720px]" style={{ gridTemplateColumns: `64px repeat(${staff.length}, 1fr)` }}>
              <div />
              {staff.map((s) => (
                <div key={s.id} className="flex items-center gap-2 border-b border-l border-stone-100 px-3 py-3 text-sm font-semibold">
                  <span className="size-2.5 rounded-full" style={{ background: s.color }} />{s.name}
                </div>
              ))}
              <div className="relative" style={{ height: (DAY_END - DAY_START) * HOUR_PX }}>
                {Array.from({ length: DAY_END - DAY_START }).map((_, i) => (
                  <span key={i} className="absolute right-2 -translate-y-2 text-[11px] text-stone-400" style={{ top: i * HOUR_PX }}>{String(DAY_START + i).padStart(2, "0")}:00</span>
                ))}
              </div>
              {staff.map((s) => (
                <div key={s.id} className="relative border-l border-stone-100" style={{ height: (DAY_END - DAY_START) * HOUR_PX, backgroundImage: `repeating-linear-gradient(to bottom, #f5f5f4 0 1px, transparent 1px ${HOUR_PX}px)` }}>
                  {agenda.data?.bookings.filter((b) => b.staff.id === s.id).map((b) => {
                    const top = (minutesFromStart(b.starts_at) / 60) * HOUR_PX;
                    const height = Math.max((b.service.duration_min / 60) * HOUR_PX - 4, 28);
                    const off = b.status === "cancelled";
                    return (
                      <button key={b.reference} type="button" onClick={() => setSelected(b)}
                        className={`absolute inset-x-1.5 overflow-hidden rounded-lg border-l-4 px-2 py-1 text-left text-xs shadow-sm transition hover:shadow-md ${off ? "bg-stone-100 text-stone-400 line-through" : "bg-white"}`}
                        style={{ top, height, borderColor: off ? "#d6d3d1" : s.color, background: off ? undefined : `${s.color}14` }}>
                        <p className="font-semibold text-stone-800">{fmtTime(b.starts_at, tz)} · {b.customer_name}</p>
                        <p className="truncate text-stone-500">{b.service.name}</p>
                      </button>
                    );
                  })}
                </div>
              ))}
            </div>
          </div>
          {agenda.data && agenda.data.bookings.length === 0 && <p className="border-t border-stone-100 p-4 text-center text-sm text-stone-500">No bookings on this day yet.</p>}
        </div>

        {!!stats.data?.popular.length && (
          <div className="tile p-5">
            <h2 className="font-semibold">Most booked services (last 4 weeks)</h2>
            <ul className="mt-4 space-y-3">
              {stats.data.popular.map((p) => (
                <li key={p.name}>
                  <div className="flex justify-between text-sm"><span>{p.name}</span><span className="text-stone-500">{p.count}</span></div>
                  <div className="mt-1 h-2 rounded-full bg-sand"><div className="h-2 rounded-full bg-pine-700" style={{ width: `${(p.count / stats.data!.popular[0].count) * 100}%` }} /></div>
                </li>
              ))}
            </ul>
          </div>
        )}
      </main>

      {selected && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-pine-900/40 p-4 backdrop-blur-sm" onMouseDown={(e) => e.target === e.currentTarget && setSelected(null)}>
          <div role="dialog" aria-modal="true" className="tile w-full max-w-md p-6">
            <div className="flex items-start justify-between">
              <div><p className="font-mono text-xs text-stone-500">{selected.reference}</p><h2 className="font-display text-2xl text-pine-900">{selected.customer_name}</h2></div>
              <button type="button" onClick={() => setSelected(null)} aria-label="Close" className="rounded-full p-1 hover:bg-sand"><X className="size-5" /></button>
            </div>
            <dl className="mt-4 space-y-2 text-sm">
              <div className="flex justify-between"><dt className="text-stone-500">Service</dt><dd>{selected.service.name}</dd></div>
              <div className="flex justify-between"><dt className="text-stone-500">When</dt><dd>{fmtTime(selected.starts_at, tz)}–{fmtTime(selected.ends_at, tz)}</dd></div>
              <div className="flex justify-between"><dt className="text-stone-500">With</dt><dd>{selected.staff.name}</dd></div>
              <div className="flex justify-between"><dt className="text-stone-500">Phone</dt><dd><a className="text-pine-700 underline" href={`tel:${selected.customer_phone}`}>{selected.customer_phone}</a></dd></div>
              <div className="flex justify-between"><dt className="text-stone-500">Email</dt><dd>{selected.customer_email}</dd></div>
              {selected.notes && <div><dt className="text-stone-500">Notes</dt><dd className="mt-1 rounded-lg bg-sand p-2">{selected.notes}</dd></div>}
            </dl>
            {selected.status === "confirmed" && <button type="button" className="btn-outline mt-6 w-full text-rose-700" onClick={() => cancel.mutate(selected.id!)} disabled={cancel.isPending}>Cancel booking</button>}
          </div>
        </div>
      )}
    </div>
  );
}
