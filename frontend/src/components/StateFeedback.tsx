import { AlertTriangle, Inbox, Loader2, RefreshCw } from "lucide-react";

export function LoadingState({ label = "Loading factory telemetry..." }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-slate-800 bg-slate-900/60 p-12 text-center">
      <Loader2 className="h-7 w-7 animate-spin text-teal-400" />
      <p className="mt-3 text-sm text-slate-300">{label}</p>
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-rose-500/30 bg-rose-950/20 p-8 text-center">
      <AlertTriangle className="h-7 w-7 text-rose-400" />
      <h3 className="mt-2 text-sm font-semibold text-rose-200">
        Unable to load data from backend
      </h3>
      <p className="mt-1 max-w-md text-xs text-rose-300/90">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-rose-400/30 bg-rose-500/15 px-3 py-1.5 text-xs font-medium text-rose-200 hover:bg-rose-500/25"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-slate-800 bg-slate-900/40 p-10 text-center">
      <Inbox className="h-7 w-7 text-slate-500" />
      <h3 className="mt-2 text-sm font-medium text-slate-200">{title}</h3>
      <p className="mt-1 text-xs text-slate-400">{description}</p>
    </div>
  );
}
