export function Notice({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-md border border-amber-600/[0.35] dark:border-amber-500/25 bg-amber-500/[0.07] px-4 py-3 text-sm leading-6 text-amber-800/90 dark:text-amber-200/90">
      {children}
    </div>
  );
}

export function StatusBadge({ value }: { value: string }) {
  const tone =
    value === "verified" ||
    value === "approved" ||
    value === "active" ||
    value === "passed"
      ? "border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
      : value === "rejected" ||
          value === "suspended" ||
          value === "failed"
        ? "border-rose-600/[0.35] dark:border-rose-500/25 bg-rose-500/10 text-rose-700 dark:text-rose-300"
        : value === "submitted" ||
            value === "under_review" ||
            value === "pending"
          ? "border-sky-600/[0.35] dark:border-sky-500/25 bg-sky-500/10 text-sky-700 dark:text-sky-300"
          : value === "inconclusive" || value === "error"
            ? "border-amber-600/[0.35] dark:border-amber-500/25 bg-amber-500/10 text-amber-700 dark:text-amber-300"
            : "border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.06] dark:bg-white/[0.05] text-zinc-700 dark:text-zinc-300";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${tone}`}
    >
      {value.replaceAll("_", " ")}
    </span>
  );
}

export function SourceLink({
  signature,
  slot,
}: {
  signature?: string | null;
  slot?: number | null;
}) {
  if (!signature) {
    return <span className="text-xs text-zinc-500">No on-chain source yet</span>;
  }
  return (
    <a
      href={`https://explorer.solana.com/tx/${signature}?cluster=devnet`}
      target="_blank"
      rel="noreferrer"
      className="text-xs text-cyan-600 dark:text-cyan-400 underline decoration-cyan-400/30 underline-offset-2 transition hover:text-cyan-700 dark:hover:text-cyan-300"
    >
      Solana Devnet transaction {signature.slice(0, 8)}…{signature.slice(-6)}
      {slot ? ` · slot ${slot}` : ""}
    </a>
  );
}

export function DataOrigin({ value }: { value: string }) {
  return (
    <span className="rounded border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-zinc-500">
      {value}
    </span>
  );
}
