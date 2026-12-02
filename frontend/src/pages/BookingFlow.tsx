import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, CalendarPlus, Check, CheckCircle2, Clock, MapPin, Shield, Sparkles, Star, User } from "lucide-react";
import { useMemo, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Brand } from "../components/Brand";
import { api, ApiError } from "../lib/api";
import { useBusiness, useCatalog } from "../lib/hooks";
import { fmtDate, fmtTime, hourIn, icsFor, money, nextDays } from "../lib/time";
import type { Booking, Service, Slot } from "../lib/types";

const STEPS = ["Service", "Professional", "Date & time", "Your details"];

export default function BookingFlow() {
  const business = useBusiness();
  const catalog = useCatalog();
  const tz = business.data?.timezone ?? "UTC";
  const [step, setStep] = useState(0);
  const [service, setService] = useState<Service | null>(null);
  const [staffId, setStaffId] = useState<number | null>(null); // null = any professional
  const [day, setDay] = useState<string | null>(null);
  const [slot, setSlot] = useState<Slot | null>(null);
  const [form, setForm] = useState({ name: "", email: "", phone: "", notes: "" });
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<{ booking: Booking; manage_token: string } | null>(null);

  const days = useMemo(() => nextDays(14, tz), [tz]);
  const slots = useQuery({
    queryKey: ["slots", service?.id, staffId, day],
    queryFn: () => api<{ slots: Slot[] }>(`/availability?service_id=${service!.id}&date=${day}${staffId ? `&staff_id=${staffId}` : ""}`),
    enabled: !!service && !!day,
  });
  const staffById = new Map(catalog.data?.staff.map((s) => [s.id, s]));
  const grouped = useMemo(() => {
    const g = new Map<string, Service[]>();
    catalog.data?.services.forEach((s) => g.set(s.category, [...(g.get(s.category) ?? []), s]));
    return [...g.entries()];
  }, [catalog.data]);

  const create = useMutation({
    mutationFn: () => api<{ booking: Booking; manage_token: string }>("/bookings", {
      method: "POST",
      body: { service_id: service!.id, staff_id: staffId, start: slot!.start, ...form },
    }),
    onSuccess: setDone,
    onError: (e) => {
      setError(e instanceof ApiError ? e.message : "Booking failed");
      if (e instanceof ApiError && e.status === 409) { setSlot(null); setStep(2); slots.refetch(); }
    },
  });

  const submit = (e: FormEvent) => { e.preventDefault(); setError(null); create.mutate(); };

  if (done) {
    const b = done.booking;
    const manage = `${location.origin}/manage/${done.manage_token}`;
    const ics = `data:text/calendar;charset=utf-8,${encodeURIComponent(icsFor(b, business.data?.name ?? ""))}`;
    return (
      <Page name={business.data?.name}>
        <div className="tile mx-auto max-w-lg p-8 text-center">
          <span className="mx-auto grid size-16 place-items-center rounded-full bg-emerald-50 text-emerald-600"><CheckCircle2 className="size-9" /></span>
          <h1 className="mt-5 font-display text-3xl text-pine-900">You're booked, {b.customer_name.split(" ")[0]}!</h1>
          <p className="mt-2 text-stone-500">A confirmation is on its way to your inbox.</p>
          <div className="mt-6 rounded-2xl bg-sand p-5 text-left text-sm">
            <p className="text-xs uppercase tracking-widest text-stone-500">Reference</p>
            <p className="font-mono text-lg font-bold text-pine-900">{b.reference}</p>
            <p className="mt-3 font-semibold">{b.service.name} · {b.staff.name}</p>
            <p className="text-stone-600">{fmtDate(b.starts_at, tz)} at {fmtTime(b.starts_at, tz)}</p>
          </div>
          <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:justify-center">
            <a className="btn-pine" href={ics} download={`${b.reference}.ics`}><CalendarPlus className="size-4" /> Add to calendar</a>
            <Link className="btn-outline" to={`/manage/${done.manage_token}`}>Manage booking</Link>
          </div>
          <p className="mt-5 break-all text-xs text-stone-400">Keep this private link to change or cancel: {manage}</p>
        </div>
      </Page>
    );
  }

  const canNext = [!!service, true, !!slot, true][step];
  return (
    <Page name={business.data?.name}>
      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0">
          <ol className="mb-8 flex flex-wrap items-center gap-2 text-sm" aria-label="Booking steps">
            {STEPS.map((label, i) => (
              <li key={label} className="flex items-center gap-2">
                <span className={`grid size-7 place-items-center rounded-full text-xs font-bold ${i < step ? "bg-pine-800 text-white" : i === step ? "bg-gold text-pine-900" : "bg-stone-200 text-stone-500"}`}>{i < step ? <Check className="size-3.5" /> : i + 1}</span>
                <span className={i === step ? "font-semibold text-pine-900" : "text-stone-500"}>{label}</span>
                {i < STEPS.length - 1 && <span className="mx-1 hidden h-px w-6 bg-stone-300 sm:block" />}
              </li>
            ))}
          </ol>

          {step === 0 && (
            <section className="space-y-8">
              {grouped.map(([cat, list]) => (
                <div key={cat}>
                  <h2 className="mb-3 text-xs font-bold uppercase tracking-[.2em] text-stone-500">{cat}</h2>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {list.map((s) => (
                      <button key={s.id} type="button" onClick={() => { setService(s); setStaffId(null); setSlot(null); setStep(1); }}
                        className={`tile p-5 text-left transition hover:-translate-y-0.5 hover:border-pine-700/40 hover:shadow-md ${service?.id === s.id ? "border-pine-700 ring-2 ring-pine-700/20" : ""}`}>
                        <div className="flex items-start justify-between gap-3">
                          <h3 className="font-display text-lg text-pine-900">{s.name}</h3>
                          <span className="font-semibold text-pine-800">{money(s.price)}</span>
                        </div>
                        <p className="mt-1 text-sm text-stone-500">{s.description}</p>
                        <p className="mt-3 flex items-center gap-1.5 text-xs font-medium text-stone-500"><Clock className="size-3.5" /> {s.duration_min} min</p>
                      </button>
                    ))}
                  </div>
                </div>
              ))}
              {catalog.isLoading && <div className="grid gap-3 sm:grid-cols-2">{[0, 1, 2, 3].map((i) => <div key={i} className="tile h-32 animate-pulse bg-sand" />)}</div>}
            </section>
          )}

          {step === 1 && service && (
            <section className="grid gap-3 sm:grid-cols-2">
              <button type="button" onClick={() => { setStaffId(null); setStep(2); }} className={`tile flex items-center gap-4 p-5 text-left transition hover:shadow-md ${staffId === null ? "border-pine-700 ring-2 ring-pine-700/20" : ""}`}>
                <span className="grid size-12 place-items-center rounded-full bg-gold text-pine-900"><Sparkles className="size-5" /></span>
                <span><span className="block font-semibold">Any professional</span><span className="text-sm text-stone-500">Most availability</span></span>
              </button>
              {service.staff_ids.map((id) => staffById.get(id)).filter(Boolean).map((s) => (
                <button key={s!.id} type="button" onClick={() => { setStaffId(s!.id); setSlot(null); setStep(2); }} className={`tile flex items-center gap-4 p-5 text-left transition hover:shadow-md ${staffId === s!.id ? "border-pine-700 ring-2 ring-pine-700/20" : ""}`}>
                  <span className="grid size-12 place-items-center rounded-full font-display text-lg text-white" style={{ background: s!.color }}>{s!.name.replace("Dr. ", "")[0]}</span>
                  <span><span className="block font-semibold">{s!.name}</span><span className="text-sm text-stone-500">{s!.title}</span></span>
                </button>
              ))}
            </section>
          )}

          {step === 2 && service && (
            <section>
              <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-3" role="listbox" aria-label="Choose a day">
                {days.map((d) => {
                  const date = new Date(`${d}T12:00:00Z`);
                  const on = d === day;
                  return (
                    <button key={d} type="button" role="option" aria-selected={on} onClick={() => { setDay(d); setSlot(null); }}
                      className={`flex w-16 shrink-0 flex-col items-center rounded-2xl border py-3 transition ${on ? "border-pine-800 bg-pine-800 text-white shadow-lg" : "border-stone-200 bg-white hover:border-stone-400"}`}>
                      <span className="text-[11px] uppercase tracking-wider opacity-70">{date.toLocaleDateString("en-GB", { weekday: "short", timeZone: "UTC" })}</span>
                      <span className="font-display text-2xl">{date.getUTCDate()}</span>
                      <span className="text-[11px] opacity-70">{date.toLocaleDateString("en-GB", { month: "short", timeZone: "UTC" })}</span>
                    </button>
                  );
                })}
              </div>
              {!day && <p className="tile mt-4 p-8 text-center text-stone-500">Pick a day to see available times.</p>}
              {day && slots.isLoading && <div className="mt-4 grid grid-cols-3 gap-2 sm:grid-cols-5">{Array.from({ length: 10 }).map((_, i) => <div key={i} className="h-11 animate-pulse rounded-xl bg-sand" />)}</div>}
              {day && slots.data && (slots.data.slots.length === 0 ? (
                <p className="tile mt-4 p-8 text-center text-stone-500">No availability on this day. Try another date.</p>
              ) : (
                <div className="mt-4 space-y-5">
                  {[["Morning", (h: number) => h < 12], ["Afternoon", (h: number) => h >= 12 && h < 17], ["Evening", (h: number) => h >= 17]].map(([label, test]) => {
                    const list = slots.data!.slots.filter((s) => (test as (h: number) => boolean)(hourIn(s.start, tz)));
                    if (!list.length) return null;
                    return (
                      <div key={label as string}>
                        <h3 className="mb-2 text-xs font-bold uppercase tracking-[.2em] text-stone-500">{label as string}</h3>
                        <div className="grid grid-cols-3 gap-2 sm:grid-cols-5">
                          {list.map((s) => (
                            <button key={s.start} type="button" onClick={() => setSlot(s)} aria-pressed={slot?.start === s.start}
                              className={`rounded-xl border py-2.5 text-sm font-semibold transition ${slot?.start === s.start ? "border-pine-800 bg-pine-800 text-white" : "border-stone-200 bg-white hover:border-pine-700"}`}>
                              {fmtTime(s.start, tz)}
                            </button>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              ))}
            </section>
          )}

          {step === 3 && (
            <form id="details" onSubmit={submit} className="tile grid gap-4 p-6 sm:grid-cols-2">
              <label className="sm:col-span-2"><span className="mb-1.5 block text-sm font-medium">Full name</span><input className="field" required minLength={2} maxLength={120} autoComplete="name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
              <label><span className="mb-1.5 block text-sm font-medium">Email</span><input className="field" type="email" required autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
              <label><span className="mb-1.5 block text-sm font-medium">Phone</span><input className="field" type="tel" required pattern="^\+?[0-9\s\-()]{7,20}$" autoComplete="tel" placeholder="+971 50 123 4567" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></label>
              <label className="sm:col-span-2"><span className="mb-1.5 block text-sm font-medium">Notes <span className="text-stone-400">(optional)</span></span><textarea className="field min-h-24" maxLength={500} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></label>
              <p className="flex items-center gap-2 text-xs text-stone-500 sm:col-span-2"><Shield className="size-4 text-pine-700" /> Your details are only used to manage this appointment.</p>
            </form>
          )}

          {error && <p role="alert" className="mt-4 rounded-xl bg-rose-50 p-4 text-sm text-rose-700">{error}</p>}

          <div className="mt-8 flex items-center justify-between">
            {step > 0 ? <button type="button" className="btn-outline" onClick={() => setStep(step - 1)}><ArrowLeft className="size-4" /> Back</button> : <span />}
            {step < 3 ? (
              <button type="button" className="btn-pine" disabled={!canNext} onClick={() => setStep(step + 1)}>Continue</button>
            ) : (
              <button type="submit" form="details" className="btn-pine" disabled={create.isPending}>{create.isPending ? "Booking…" : "Confirm booking"}</button>
            )}
          </div>
        </div>

        <aside className="h-fit lg:sticky lg:top-6">
          <div className="overflow-hidden rounded-3xl bg-pine-900 text-white shadow-2xl shadow-pine-900/30">
            <div className="bg-[radial-gradient(30rem_12rem_at_0%_0%,rgba(253,230,138,.25),transparent)] p-6">
              <p className="text-xs uppercase tracking-[.2em] text-gold/80">Your appointment</p>
              <h2 className="mt-2 font-display text-2xl">{service?.name ?? "Choose a service"}</h2>
              <dl className="mt-5 space-y-3 text-sm">
                <div className="flex items-center gap-3"><User className="size-4 text-gold" /><dd>{staffId ? staffById.get(staffId)?.name : slot ? `${staffById.get(slot.staff_ids[0])?.name ?? "Any"} or another available` : "Any professional"}</dd></div>
                <div className="flex items-center gap-3"><Clock className="size-4 text-gold" /><dd>{slot ? `${fmtDate(slot.start, tz, { weekday: "short", day: "numeric", month: "short" })} · ${fmtTime(slot.start, tz)}` : "Date & time"}{service ? ` · ${service.duration_min} min` : ""}</dd></div>
                <div className="flex items-center gap-3"><MapPin className="size-4 text-gold" /><dd>{business.data?.name} · times in {tz.split("/")[1]?.replace("_", " ")}</dd></div>
              </dl>
              <div className="mt-6 flex items-end justify-between border-t border-white/10 pt-4">
                <span className="text-sm text-white/70">Pay at the clinic</span>
                <span className="font-display text-3xl">{service ? money(service.price) : "—"}</span>
              </div>
            </div>
          </div>
          <div className="mt-4 flex items-center gap-2 px-2 text-xs text-stone-500"><Star className="size-4 fill-amber-400 text-amber-400" /> Free cancellation up to {business.data?.cancel_cutoff_hours ?? 2} hours before.</div>
        </aside>
      </div>
    </Page>
  );
}

function Page({ name, children }: { name?: string; children: React.ReactNode }) {
  return (
    <div className="min-h-dvh">
      <header className="border-b border-stone-200/70 bg-cream/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4">
          <Brand name={name} />
          <Link to="/admin" className="text-sm font-medium text-stone-500 hover:text-pine-900">Staff login</Link>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10">{children}</main>
    </div>
  );
}
