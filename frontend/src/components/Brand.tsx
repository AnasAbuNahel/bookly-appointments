import { CalendarCheck } from "lucide-react";
import { Link } from "react-router-dom";

export function Brand({ name }: { name?: string }) {
  return (
    <Link to="/" className="flex items-center gap-2.5">
      <span className="grid size-10 place-items-center rounded-2xl bg-pine-800 text-gold"><CalendarCheck className="size-5" /></span>
      <span>
        <span className="block font-display text-xl leading-none text-pine-900">{name ?? "…"}</span>
        <span className="text-[11px] uppercase tracking-[.2em] text-stone-500">Online booking</span>
      </span>
    </Link>
  );
}
