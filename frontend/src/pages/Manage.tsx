import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarX2, Clock, User } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { Brand } from "../components/Brand";
import { api, ApiError } from "../lib/api";
import { useBusiness } from "../lib/hooks";
import { fmtDate, fmtTime, money } from "../lib/time";
import type { Booking } from "../lib/types";

export default function Manage() {
  const { token = "" } = useParams();
  const qc = useQueryClient();
  const business = useBusiness();
  const tz = business.data?.timezone ?? "UTC";
  const q = useQuery({ queryKey: ["manage", token], queryFn: () => api<{ booking: Booking }>(`/bookings/manage/${token}`), retry: false });
  const cancel = useMutation({
    mutationFn: () => api<{ booking: Booking }>(`/bookings/manage/${token}/cancel`, { method: "POST" }),
    onSuccess: (d) => qc.setQueryData(["manage", token], { booking: { ...d.booking, can_cancel: false } }),
  });
  const b = q.data?.booking;

  return (
    <div className="min-h-dvh">
      <header className="mx-auto max-w-6xl px-5 py-4"><Brand name={business.data?.name} /></header>
      <main className="mx-auto max-w-lg px-5 py-10">
        {q.isLoading && <div className="tile h-64 animate-pulse" />}
        {q.error && <div className="tile p-8 text-center"><p className="font-display text-2xl text-pine-900">Booking not found</p><p className="mt-2 text-stone-500">Check the link from your confirmation email.</p></div>}
        {b && (
          <div className="tile p-8">
            <div className="flex items-center justify-between">
              <p className="font-mono text-sm font-bold text-stone-500">{b.reference}</p>
              <span className={`rounded-full px-3 py-1 text-xs font-bold ${b.status === "confirmed" ? "bg-emerald-50 text-emerald-700" : "bg-stone-100 text-stone-500"}`}>{b.status === "confirmed" ? "Confirmed" : "Cancelled"}</span>
            </div>
            <h1 className="mt-4 font-display text-3xl text-pine-900">{b.service.name}</h1>
            <div className="mt-5 space-y-3 text-sm text-stone-600">
              <p className="flex items-center gap-3"><Clock className="size-4 text-pine-700" /> {fmtDate(b.starts_at, tz)} · {fmtTime(b.starts_at, tz)}–{fmtTime(b.ends_at, tz)}</p>
              <p className="flex items-center gap-3"><User className="size-4 text-pine-700" /> {b.staff.name}, {b.staff.title}</p>
            </div>
            <p className="mt-6 flex justify-between border-t border-stone-100 pt-4"><span className="text-stone-500">Price</span><span className="font-semibold">{money(b.price)}</span></p>
            {cancel.error && <p role="alert" className="mt-4 rounded-xl bg-rose-50 p-3 text-sm text-rose-700">{cancel.error instanceof ApiError ? cancel.error.message : "Could not cancel"}</p>}
            {b.status === "confirmed" && (b.can_cancel ? (
              <button type="button" className="btn-outline mt-6 w-full border-rose-200 text-rose-700 hover:border-rose-300" disabled={cancel.isPending} onClick={() => confirm("Cancel this appointment?") && cancel.mutate()}>
                <CalendarX2 className="size-4" /> Cancel appointment
              </button>
            ) : (
              <p className="mt-6 rounded-xl bg-sand p-3 text-sm text-stone-600">Online cancellation has closed for this appointment. Please call us to make changes.</p>
            ))}
            {b.status === "cancelled" && <Link to="/" className="btn-pine mt-6 w-full">Book a new time</Link>}
          </div>
        )}
      </main>
    </div>
  );
}
