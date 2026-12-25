import {
  Activity,
  ArrowUpRight,
  Check,
  CircleX,
  Clock4,
  Coins,
  Globe2,
  Link2,
  ShieldCheck,
  Wallet,
} from "lucide-react";

import { GitHubMark } from "@/components/icons/GitHubMark";
import { cn } from "@/lib/cn";

import { PreviewTag, WindowFrame } from "./WindowFrame";

type MilestoneStatus = "verified" | "under_review" | "rejected";

const STATUS_STYLES: Record<MilestoneStatus, { label: string; className: string }> = {
  verified: {
    label: "Verified",
    className: "border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  },
  under_review: {
    label: "Under review",
    className: "border-sky-600/[0.35] dark:border-sky-500/25 bg-sky-500/10 text-sky-700 dark:text-sky-300",
  },
  rejected: {
    label: "Rejected",
    className: "border-rose-600/[0.35] dark:border-rose-500/25 bg-rose-500/10 text-rose-700 dark:text-rose-300",
  },
};

function StatusIcon({ status }: { status: MilestoneStatus }) {
  if (status === "verified") {
    return <Check className="size-3.5" aria-hidden />;
  }
  if (status === "under_review") {
    return <Clock4 className="size-3.5" aria-hidden />;
  }
  return <CircleX className="size-3.5" aria-hidden />;
}

function MilestoneRow({
  title,
  meta,
  source,
  status,
}: {
  title: string;
  meta: string;
  source: string;
  status: MilestoneStatus;
}) {
  const tone = STATUS_STYLES[status];
  return (
    <div className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-3 transition hover:border-zinc-900/[0.14] dark:hover:border-white/[0.12] hover:bg-zinc-900/[0.04] dark:hover:bg-white/[0.03]">
      <div className="flex items-start gap-3">
        <span
          className={cn(
            "mt-0.5 grid size-7 shrink-0 place-items-center rounded-md border",
            tone.className,
          )}
        >
          <StatusIcon status={status} />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-3">
            <p className="line-clamp-2 min-w-0 text-[13px] font-medium text-zinc-800 dark:text-zinc-200">
              {title}
            </p>
            <span
              className={cn(
                "shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-medium",
                tone.className,
              )}
            >
              {tone.label}
            </span>
          </div>
          <p className="mt-0.5 text-[11px] text-zinc-500">{meta}</p>
          <p className="mt-1.5 flex items-center gap-1 truncate font-mono text-[10px] text-cyan-600/80 dark:text-cyan-400/80">
            <Link2 className="size-3 shrink-0" aria-hidden />
            {source}
          </p>
        </div>
      </div>
    </div>
  );
}

function PulseItem({
  icon,
  label,
  value,
  detail,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  detail: string;
}) {
  return (
    <div className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] p-3">
      <p className="flex items-center gap-1.5 text-[10px] font-medium uppercase tracking-[0.12em] text-zinc-500">
        {icon}
        {label}
      </p>
      <p className="mt-1.5 text-sm font-semibold text-zinc-900 dark:text-zinc-100">{value}</p>
      <p className="mt-0.5 truncate text-[10px] text-zinc-500 dark:text-zinc-600">{detail}</p>
    </div>
  );
}

export function HeroMockup() {
  return (
    <figure className="relative mx-auto mt-16 max-w-6xl overflow-x-clip sm:mt-20">
      <div
        className="pointer-events-none absolute -inset-x-24 -top-40 bottom-0 -z-10 opacity-80"
        aria-hidden
      >
        <div className="absolute left-1/2 top-24 h-64 w-[42rem] max-w-full -translate-x-1/2 rounded-full bg-cyan-400/20 blur-[150px]" />
        <div className="absolute left-1/2 top-28 h-32 w-[30rem] max-w-full -translate-x-1/2 rounded-full bg-sky-300/25 blur-[70px]" />
      </div>

      <div className="relative rounded-2xl border border-cyan-700/[0.25] dark:border-cyan-300/10 bg-gradient-to-b from-cyan-300/[0.14] to-blue-500/[0.01] p-1.5 shadow-[0_50px_140px_-40px_rgba(0,0,0,0.9)] sm:p-2">
        <WindowFrame title="trystsol.xyz/projects/orbit-tools" className="rounded-[10px]">
          <div className="grid grid-cols-1 lg:grid-cols-[1.6fr_1fr]">
            <div className="min-w-0 p-4 sm:p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="grid size-10 shrink-0 place-items-center rounded-lg border border-cyan-700/[0.35] dark:border-cyan-300/25 bg-gradient-to-b from-cyan-300/[0.18] to-blue-500/[0.04] text-xs font-semibold text-cyan-900 dark:text-cyan-100">
                    OT
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">Orbit Tools</p>
                      <span className="rounded-full border border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-medium text-emerald-700 dark:text-emerald-300">
                        Approved
                      </span>
                      <PreviewTag />
                    </div>
                    <p className="mt-0.5 text-[11px] text-zinc-500">
                      Developer tooling · Solana Devnet
                    </p>
                  </div>
                </div>
                <span className="hidden items-center gap-1.5 rounded-full border border-zinc-900/[0.1] dark:border-white/[0.08] bg-zinc-900/[0.04] dark:bg-white/[0.03] px-2.5 py-1 text-[10px] text-zinc-600 dark:text-zinc-400 sm:inline-flex">
                  <ShieldCheck className="size-3 text-emerald-600 dark:text-emerald-400" aria-hidden />
                  Registered on-chain
                </span>
              </div>

              <div className="mt-5 grid grid-cols-3 divide-x divide-zinc-900/[0.08] dark:divide-white/[0.06] rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015]">
                {[
                  { label: "Verified", value: "4 / 6" },
                  { label: "Reviewers", value: "2" },
                  { label: "Data origin", value: "Devnet" },
                ].map((metric) => (
                  <div key={metric.label} className="px-3 py-2.5">
                    <p className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                      {metric.label}
                    </p>
                    <p className="mt-0.5 text-sm font-semibold text-zinc-900 dark:text-zinc-100">
                      {metric.value}
                    </p>
                  </div>
                ))}
              </div>

              <div className="mt-5 flex items-center justify-between">
                <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-zinc-500">
                  Milestones
                </p>
                <span className="flex items-center gap-1 text-[10px] text-zinc-500">
                  Published criteria only
                  <ArrowUpRight className="size-3" aria-hidden />
                </span>
              </div>

              <div className="mt-2.5 space-y-2">
                <MilestoneRow
                  title="Anchor program upgrade deployed"
                  meta="Round 2 · 2 approvals · criteria v3"
                  source="tx 3CBgs…Agq4v · slot 412,904,112"
                  status="verified"
                />
                <MilestoneRow
                  title="Security checklist published"
                  meta="Round 1 · 2 approvals · criteria v2"
                  source="tx 8mQ2r…pL9x · slot 411,287,640"
                  status="verified"
                />
                <MilestoneRow
                  title="Token utility documentation"
                  meta="Round 1 · awaiting independent review"
                  source="Evidence 9f2a…c41d · submitted 2h ago"
                  status="under_review"
                />
                <MilestoneRow
                  title="Mainnet rollout claim"
                  meta="Round 1 · verdict published with comment"
                  source="tx 5vN1k…tR7c · slot 410,933,408"
                  status="rejected"
                />
              </div>
            </div>

            <aside className="min-w-0 border-t border-zinc-900/[0.08] dark:border-white/[0.06] p-4 sm:p-6 lg:border-l lg:border-t-0">
              <div className="flex items-center justify-between">
                <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-zinc-500">
                  Project pulse
                </p>
                <span className="inline-flex items-center gap-1 rounded-full border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.04] dark:bg-white/[0.03] px-2 py-0.5 text-[10px] text-zinc-500">
                  <span className="size-1.5 rounded-full bg-emerald-400/80" aria-hidden />
                  Observed 6h ago
                </span>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-2">
                <PulseItem
                  icon={<GitHubMark className="size-3" />}
                  label="GitHub"
                  value="18 commits"
                  detail="30d · source GitHub API"
                />
                <PulseItem
                  icon={<Globe2 className="size-3" aria-hidden />}
                  label="Deployment"
                  value="Reachable"
                  detail="HTTP 200 · 6h ago"
                />
                <PulseItem
                  icon={<Wallet className="size-3" aria-hidden />}
                  label="Treasury"
                  value="12.4 SOL"
                  detail="Declared wallet · not ownership-proven"
                />
                <PulseItem
                  icon={<Coins className="size-3" aria-hidden />}
                  label="Token"
                  value="Mint observed"
                  detail="Freeze authority renounced"
                />
              </div>

              <div className="mt-5 border-t border-zinc-900/[0.08] dark:border-white/[0.06] pt-4">
                <div className="flex items-center justify-between">
                  <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-zinc-500">
                    Reviewers
                  </p>
                  <span className="text-[10px] text-zinc-500 dark:text-zinc-600">2 appointed</span>
                </div>
                <div className="mt-2.5 space-y-2">
                  {[
                    { initials: "SG", name: "Sofia G.", wallet: "7xKX…9aQe" },
                    { initials: "ED", name: "Erik D.", wallet: "9xQe…VFin" },
                  ].map((reviewer) => (
                    <div
                      key={reviewer.wallet}
                      className="flex items-center gap-2.5 rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-2.5 py-2"
                    >
                      <span className="grid size-7 place-items-center rounded-full border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.07] dark:bg-white/[0.06] text-[10px] font-semibold text-zinc-700 dark:text-zinc-300">
                        {reviewer.initials}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-[11px] font-medium text-zinc-700 dark:text-zinc-300">
                          {reviewer.name}
                        </p>
                        <p className="truncate font-mono text-[10px] text-zinc-500 dark:text-zinc-600">
                          {reviewer.wallet}
                        </p>
                      </div>
                      <span className="text-[9px] uppercase tracking-wide text-emerald-600/80 dark:text-emerald-400/70">
                        No conflict
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-4 rounded-lg border border-cyan-700/[0.25] dark:border-cyan-300/15 bg-gradient-to-b from-cyan-400/[0.08] to-transparent p-3">
                <p className="flex items-center gap-1.5 text-[10px] font-medium uppercase tracking-[0.12em] text-zinc-500">
                  <Activity className="size-3" aria-hidden />
                  Evidence receipt
                </p>
                <p className="mt-2 font-mono text-[10px] leading-5 text-zinc-600 dark:text-zinc-400">
                  sha256 9f2a…c41d
                  <br />
                  criteria v3 · immutable
                  <br />
                  reviewer 7xKX…9aQe
                </p>
              </div>
            </aside>
          </div>
        </WindowFrame>
      </div>

      <div
        className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#f7fbfc] dark:from-[#09090b] via-[#f7fbfc]/75 dark:via-[#09090b]/75 to-transparent"
        aria-hidden
      />
      <figcaption className="sr-only">
        Example TrystSol decision record for Orbit Tools. It shows published
        milestones with verified, under-review and rejected outcomes, each with an
        on-chain source, plus project pulse observations and appointed reviewers.
      </figcaption>
    </figure>
  );
}
