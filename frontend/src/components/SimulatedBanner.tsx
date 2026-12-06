import { Info } from "lucide-react";

export function SimulatedBanner() {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sky-500/25 bg-sky-950/40 px-4 py-2 text-xs text-sky-200">
      <div className="flex items-center gap-2">
        <Info className="h-4 w-4 shrink-0 text-teal-400" />
        <span>
          <strong className="font-semibold text-teal-300">Simulated Telemetry:</strong>{" "}
          Demo sensor streams and UCI AI4I 2020-trained models only — not real Samsung
          equipment data or a production-certified control system.
        </span>
      </div>
      <span className="rounded border border-sky-500/30 bg-slate-900/80 px-2 py-0.5 font-mono text-[11px] text-sky-300">
        Decision-Support Prototype
      </span>
    </div>
  );
}
