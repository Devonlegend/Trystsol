import { LockKeyhole } from "lucide-react";

import { cn } from "@/lib/cn";

export function WindowFrame({
  title,
  children,
  className,
}: {
  title: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "overflow-hidden rounded-xl border border-zinc-900/[0.1] dark:border-white/[0.08] bg-white dark:bg-[#0b0b0e] shadow-[0_40px_120px_-40px_rgba(0,0,0,0.95)]",
        className,
      )}
    >
      <div className="flex items-center gap-3 border-b border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.03] dark:bg-white/[0.02] px-4 py-3">
        <div className="flex gap-1.5" aria-hidden>
          <span className="size-2.5 rounded-full bg-zinc-900/[0.1] dark:bg-white/10" />
          <span className="size-2.5 rounded-full bg-zinc-900/[0.08] dark:bg-white/[0.07]" />
          <span className="size-2.5 rounded-full bg-zinc-900/[0.06] dark:bg-white/[0.05]" />
        </div>
        <div className="flex min-w-0 flex-1 justify-center">
          <div className="flex max-w-full items-center gap-2 rounded-md border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.06] dark:bg-black/25 px-3 py-1 font-mono text-[10px] text-zinc-500">
            <LockKeyhole className="size-3 shrink-0 text-cyan-600/80 dark:text-cyan-400/60" aria-hidden />
            <span className="truncate">{title}</span>
          </div>
        </div>
        <span className="hidden w-10 sm:block" aria-hidden />
      </div>
      {children}
    </div>
  );
}

export function PreviewTag({ children = "Example record" }: { children?: React.ReactNode }) {
  return (
    <span className="rounded-full border border-cyan-700/[0.3] dark:border-cyan-300/20 bg-cyan-400/[0.06] px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em] text-cyan-800/80 dark:text-cyan-200/70">
      {children}
    </span>
  );
}
