"use client";

import { useState } from "react";
import {
  Activity,
  BadgeCheck,
  ChartPie,
  Check,
  CircleAlert,
  CircleDashed,
  Clock4,
  Coins,
  FileCheck2,
  FileText,
  Link2,
  LockKeyhole,
  ScanSearch,
  ShieldCheck,
  Wallet,
} from "lucide-react";

import { cn } from "@/lib/cn";

import { PreviewTag, WindowFrame } from "./WindowFrame";

const TABS = [
  {
    id: "decision",
    label: "Decision page",
    blurb:
      "Reviewed claims and automated facts side by side, each with its source and timestamp.",
    icon: FileCheck2,
  },
  {
    id: "passport",
    label: "Builder Passport",
    blurb:
      "A verified-milestone history for a builder. No score, no ranking, no inferred reputation.",
    icon: BadgeCheck,
  },
  {
    id: "preflight",
    label: "Launch pre-flight",
    blurb:
      "Read-only observations about a mint, wallet or unsigned transaction before you sign.",
    icon: ScanSearch,
  },
  {
    id: "tokenomics",
    label: "Declared tokenomics",
    blurb:
      "Founder-declared allocations compared with observed balances and decoded vesting.",
    icon: ChartPie,
  },
  {
    id: "funding",
    label: "Milestone funding",
    blurb:
      "Devnet supporters pledge test SOL into a vault; verified milestones release slices after reviewer approvals.",
    icon: Coins,
  },
] as const;

type TabId = (typeof TABS)[number]["id"];

function PanelHead({
  eyebrow,
  title,
  right,
}: {
  eyebrow: string;
  title: string;
  right?: React.ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3 border-b border-zinc-900/[0.08] dark:border-white/[0.06] px-4 py-4 sm:px-6">
      <div>
        <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-zinc-500">
          {eyebrow}
        </p>
        <p className="mt-1 text-sm font-semibold text-zinc-900 dark:text-zinc-100">{title}</p>
      </div>
      <div className="flex flex-wrap items-center gap-2">{right}</div>
    </div>
  );
}

function StatusPill({
  tone,
  children,
}: {
  tone: "emerald" | "amber" | "sky" | "rose" | "zinc";
  children: React.ReactNode;
}) {
  const tones = {
    emerald: "border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
    amber: "border-amber-600/[0.35] dark:border-amber-500/25 bg-amber-500/10 text-amber-700 dark:text-amber-300",
    sky: "border-sky-600/[0.35] dark:border-sky-500/25 bg-sky-500/10 text-sky-700 dark:text-sky-300",
    rose: "border-rose-600/[0.35] dark:border-rose-500/25 bg-rose-500/10 text-rose-700 dark:text-rose-300",
    zinc: "border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.05] dark:bg-white/[0.04] text-zinc-600 dark:text-zinc-400",
  } as const;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-medium",
        tones[tone],
      )}
    >
      {children}
    </span>
  );
}

function SourceLine({ children }: { children: React.ReactNode }) {
  return (
    <p className="mt-1 flex items-center gap-1 truncate font-mono text-[10px] text-cyan-600/80 dark:text-cyan-400/80">
      <Link2 className="size-3 shrink-0" aria-hidden />
      {children}
    </p>
  );
}

function DecisionPanel() {
  return (
    <div>
      <PanelHead
        eyebrow="Public decision record"
        title="Orbit Tools"
        right={
          <>
            <StatusPill tone="emerald">
              <Check className="size-3" aria-hidden />
              Approved on Devnet
            </StatusPill>
            <PreviewTag />
          </>
        }
      />
      <div className="space-y-3 p-4 sm:p-6">
        <div className="grid grid-cols-3 divide-x divide-zinc-900/[0.08] dark:divide-white/[0.06] rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015]">
          {[
            ["Verified", "4 of 6"],
            ["Reviewers", "2 appointed"],
            ["Progress basis", "Published criteria"],
          ].map(([label, value]) => (
            <div key={label} className="px-3 py-2.5">
              <p className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                {label}
              </p>
              <p className="mt-0.5 text-sm font-semibold text-zinc-900 dark:text-zinc-100">{value}</p>
            </div>
          ))}
        </div>
        <div className="space-y-2">
          {[
            {
              title: "Anchor program upgrade deployed",
              meta: "Round 2 · 2 approvals · reviewer 7xKX…9aQe",
              source: "tx 3CBgs…Agq4v · slot 412,904,112 · confirmed",
              tone: "emerald" as const,
              label: "Verified",
              icon: Check,
            },
            {
              title: "Security checklist published",
              meta: "Round 1 · criteria v2 · evidence sha256 9f2a…c41d",
              source: "tx 8mQ2r…pL9x · slot 411,287,640 · confirmed",
              tone: "emerald" as const,
              label: "Verified",
              icon: Check,
            },
            {
              title: "Token utility documentation",
              meta: "Round 1 · submitted 2h ago · awaiting reviewer",
              source: "evidence 5b1c…e07a · automated checks passed",
              tone: "sky" as const,
              label: "Under review",
              icon: Clock4,
            },
            {
              title: "Mainnet rollout claim",
              meta: "Round 1 · verdict published with reviewer comment",
              source: "tx 5vN1k…tR7c · slot 410,933,408 · confirmed",
              tone: "rose" as const,
              label: "Rejected",
              icon: CircleAlert,
            },
          ].map((row) => (
            <div
              key={row.title}
              className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-3"
            >
              <div className="flex items-start gap-3">
                <span
                  className={cn(
                    "mt-0.5 grid size-7 shrink-0 place-items-center rounded-md border",
                    row.tone === "emerald" &&
                      "border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
                    row.tone === "sky" &&
                      "border-sky-600/[0.35] dark:border-sky-500/25 bg-sky-500/10 text-sky-700 dark:text-sky-300",
                    row.tone === "rose" &&
                      "border-rose-600/[0.35] dark:border-rose-500/25 bg-rose-500/10 text-rose-700 dark:text-rose-300",
                  )}
                >
                  <row.icon className="size-3.5" aria-hidden />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-start justify-between gap-2">
                    <p className="line-clamp-2 min-w-0 text-[13px] font-medium text-zinc-800 dark:text-zinc-200">
                      {row.title}
                    </p>
                    <StatusPill tone={row.tone}>{row.label}</StatusPill>
                  </div>
                  <p className="mt-0.5 truncate text-[11px] text-zinc-500">
                    {row.meta}
                  </p>
                  <SourceLine>{row.source}</SourceLine>
                </div>
              </div>
            </div>
          ))}
        </div>
        <p className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-2 text-[11px] leading-5 text-zinc-500">
          <ShieldCheck className="mr-1 inline size-3 text-zinc-600 dark:text-zinc-400" aria-hidden />
          Verified means the published criteria were met. It is not a safety rating,
          an investment signal, or a prediction.
        </p>
      </div>
    </div>
  );
}

function PassportPanel() {
  return (
    <div>
      <PanelHead
        eyebrow="Builder Passport"
        title="Sofia G. · verified milestones only"
        right={
          <>
            <StatusPill tone="zinc">
              <Activity className="size-3" aria-hidden />
              No score
            </StatusPill>
            <PreviewTag />
          </>
        }
      />
      <div className="p-4 sm:p-6">
        <div className="grid grid-cols-3 divide-x divide-zinc-900/[0.08] dark:divide-white/[0.06] rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015]">
          {[
            ["Verified milestones", "7"],
            ["Projects", "2"],
            ["Ranking", "None"],
          ].map(([label, value]) => (
            <div key={label} className="px-3 py-2.5">
              <p className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                {label}
              </p>
              <p className="mt-0.5 text-sm font-semibold text-zinc-900 dark:text-zinc-100">{value}</p>
            </div>
          ))}
        </div>

        <div className="mt-4 space-y-2">
          {[
            {
              project: "Orbit Tools",
              milestone: "Anchor program upgrade deployed",
              date: "Verified 12 Mar 2026",
              tx: "3CBgs…Agq4v",
            },
            {
              project: "Orbit Tools",
              milestone: "Security checklist published",
              date: "Verified 28 Feb 2026",
              tx: "8mQ2r…pL9x",
            },
            {
              project: "Lumen Index",
              milestone: "Public roadmap published",
              date: "Verified 19 Feb 2026",
              tx: "2kPq7…dN4s",
            },
          ].map((entry) => (
            <div
              key={entry.milestone}
              className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="grid size-7 place-items-center rounded-md border border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300">
                    <BadgeCheck className="size-3.5" aria-hidden />
                  </span>
                  <div>
                    <p className="text-[13px] font-medium text-zinc-800 dark:text-zinc-200">
                      {entry.milestone}
                    </p>
                    <p className="text-[11px] text-zinc-500">
                      {entry.project} · {entry.date}
                    </p>
                  </div>
                </div>
                <SourceLine>tx {entry.tx} · confirmed</SourceLine>
              </div>
            </div>
          ))}
        </div>

        <p className="mt-4 rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-2 text-[11px] leading-5 text-zinc-500">
          <BadgeCheck className="mr-1 inline size-3 text-zinc-600 dark:text-zinc-400" aria-hidden />
          The passport shows completed, independently reviewed work. It deliberately
          omits totals, grades and rankings.
        </p>
      </div>
    </div>
  );
}

function PreflightPanel() {
  const checks = [
    {
      label: "Mint authority",
      status: "No issue observed",
      tone: "emerald" as const,
      detail: "Authority is a program-derived address; no wallet can mint.",
      source: "getAccountInfo · fetched 14:02 UTC",
      icon: Check,
    },
    {
      label: "Freeze authority",
      status: "Attention",
      tone: "amber" as const,
      detail: "A wallet can still freeze token accounts.",
      source: "getAccountInfo · fetched 14:02 UTC",
      icon: CircleAlert,
    },
    {
      label: "Token-2022 extensions",
      status: "Unknown",
      tone: "zinc" as const,
      detail: "Transfer-fee extension detected; schedule not decoded.",
      source: "getAccountInfo · fetched 14:02 UTC",
      icon: CircleDashed,
    },
    {
      label: "Holder concentration",
      status: "No issue observed",
      tone: "emerald" as const,
      detail: "Largest non-pool holder is below the configured threshold.",
      source: "getTokenLargestAccounts · fetched 14:03 UTC",
      icon: Check,
    },
  ];

  return (
    <div>
      <PanelHead
        eyebrow="Launch pre-flight · Devnet"
        title="Inspect before you sign"
        right={
          <>
            <StatusPill tone="zinc">
              <LockKeyhole className="size-3" aria-hidden />
              Read-only
            </StatusPill>
            <PreviewTag />
          </>
        }
      />
      <div className="p-4 sm:p-6">
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
          {[
            ["Mint", "So1111…1112"],
            ["Wallet", "9xQeWv…VFin"],
            ["Unsigned tx", "Not provided"],
          ].map(([label, value]) => (
            <div
              key={label}
              className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-2"
            >
              <p className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                {label}
              </p>
              <p className="mt-0.5 truncate font-mono text-[11px] text-zinc-700 dark:text-zinc-300">
                {value}
              </p>
            </div>
          ))}
        </div>

        <div className="mt-4 space-y-2">
          {checks.map((check) => (
            <div
              key={check.label}
              className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span
                    className={cn(
                      "grid size-7 place-items-center rounded-md border",
                      check.tone === "emerald" &&
                        "border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
                      check.tone === "amber" &&
                        "border-amber-600/[0.35] dark:border-amber-500/25 bg-amber-500/10 text-amber-700 dark:text-amber-300",
                      check.tone === "zinc" &&
                        "border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.05] dark:bg-white/[0.04] text-zinc-600 dark:text-zinc-400",
                    )}
                  >
                    <check.icon className="size-3.5" aria-hidden />
                  </span>
                  <p className="text-[13px] font-medium text-zinc-800 dark:text-zinc-200">
                    {check.label}
                  </p>
                </div>
                <StatusPill tone={check.tone}>{check.status}</StatusPill>
              </div>
              <p className="mt-2 text-[11px] leading-5 text-zinc-500">
                {check.detail}
              </p>
              <SourceLine>{check.source}</SourceLine>
            </div>
          ))}
        </div>

        <p className="mt-4 rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-2 text-[11px] leading-5 text-zinc-500">
          <LockKeyhole className="mr-1 inline size-3 text-zinc-600 dark:text-zinc-400" aria-hidden />
          Nothing is signed or submitted. Pre-flight returns observations, not a
          verdict, score or ranking.
        </p>
      </div>
    </div>
  );
}

function TokenomicsPanel() {
  const buckets = [
    { label: "Team", declared: "18%", observed: "18.0%", width: "18%", tone: "emerald" as const, status: "Observed" },
    { label: "Insider", declared: "8%", observed: "N/A", width: "8%", tone: "zinc" as const, status: "Declared only" },
    { label: "Treasury", declared: "24%", observed: "24.0%", width: "24%", tone: "emerald" as const, status: "Observed" },
    { label: "Liquidity", declared: "15%", observed: "14.7%", width: "15%", tone: "rose" as const, status: "Shortfall" },
    { label: "Community", declared: "35%", observed: "35.0%", width: "35%", tone: "emerald" as const, status: "Observed" },
  ];

  return (
    <div>
      <PanelHead
        eyebrow="Declared plan vs observed balances"
        title="Orbit Tools tokenomics"
        right={
          <>
            <StatusPill tone="emerald">Plan approved</StatusPill>
            <PreviewTag />
          </>
        }
      />
      <div className="p-4 sm:p-6">
        <div className="space-y-3">
          {buckets.map((bucket) => (
            <div key={bucket.label} className="space-y-1.5">
              <div className="flex items-center justify-between gap-2 text-[11px]">
                <span className="font-medium text-zinc-700 dark:text-zinc-300">{bucket.label}</span>
                <span className="flex items-center gap-2 text-zinc-500">
                  <span className="font-mono">{bucket.declared} declared</span>
                  <span className="text-zinc-500 dark:text-zinc-600">·</span>
                  <span className="font-mono">{bucket.observed} observed</span>
                  <StatusPill tone={bucket.tone}>{bucket.status}</StatusPill>
                </span>
              </div>
              <div className="h-1.5 overflow-hidden rounded-full bg-zinc-900/[0.07] dark:bg-white/[0.06]">
                <div
                  className={cn(
                    "h-full rounded-full",
                    bucket.tone === "emerald" &&
                      "bg-gradient-to-r from-emerald-500/60 to-emerald-400/90",
                    bucket.tone === "zinc" &&
                      "bg-gradient-to-r from-zinc-600 to-zinc-500",
                    bucket.tone === "rose" &&
                      "bg-gradient-to-r from-rose-500/60 to-rose-400/90",
                  )}
                  style={{ width: bucket.width }}
                />
              </div>
            </div>
          ))}
        </div>

        <div className="mt-5 flex flex-col gap-2 rounded-lg border border-amber-600/[0.3] dark:border-amber-500/20 bg-amber-500/[0.06] px-3 py-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-2">
            <LockKeyhole className="mt-0.5 size-3.5 shrink-0 text-amber-700 dark:text-amber-300" aria-hidden />
            <div>
              <p className="text-[11px] font-medium text-amber-800 dark:text-amber-200">
                Jupiter Lock escrow detected
              </p>
              <p className="text-[10px] text-amber-800/80 dark:text-amber-200/60">
                Team allocation · 365d linear · 0d cliff · schedule decoded from the
                official IDL
              </p>
            </div>
          </div>
          <StatusPill tone="amber">Escrow-backed</StatusPill>
        </div>

        <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-3">
          {[
            { icon: Coins, label: "Circulating", value: "Not shown", note: "Coverage incomplete" },
            { icon: Wallet, label: "Escrow programs", value: "Jupiter Lock", note: "Streamflow & Squads identified" },
            { icon: FileText, label: "Supply source", value: "Founder declared", note: "Compared with RPC" },
          ].map((item) => (
            <div
              key={item.label}
              className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-2.5"
            >
              <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                <item.icon className="size-3" aria-hidden />
                {item.label}
              </p>
              <p className="mt-1 text-[12px] font-medium text-zinc-800 dark:text-zinc-200">
                {item.value}
              </p>
              <p className="text-[10px] text-zinc-500 dark:text-zinc-600">{item.note}</p>
            </div>
          ))}
        </div>

        <p className="mt-3 text-[11px] leading-5 text-zinc-500">
          Team, insider, treasury and vesting figures are declared by the founder.
          Observed balances confirm the token account, not ownership or intent.
        </p>
      </div>
    </div>
  );
}


function FundingPanel() {
  const rows = [
    {
      title: "Milestone 1: Indexer backfill",
      meta: "Verified · 2/2 reviewer release approvals",
      source: "tx 4kP2… · slice released 3.2 SOL · fee 0.064 SOL",
      tone: "emerald" as const,
      label: "Released",
    },
    {
      title: "Milestone 2: Dashboard export",
      meta: "Verified · awaiting second reviewer release approval",
      source: "evidence sha256 71c0… · criteria v2",
      tone: "sky" as const,
      label: "1/2 approvals",
    },
    {
      title: "Milestone 3: Public API",
      meta: "Under review · round 1",
      source: "submitted evidence · reviewer wallet 8f3a…",
      tone: "zinc" as const,
      label: "In review",
    },
  ];
  return (
    <div>
      <PanelHead
        eyebrow="Milestone-gated funding · Devnet test mode"
        title="Orbit Tools: Indexer slice raise"
        right={
          <>
            <StatusPill tone="amber">Test SOL only</StatusPill>
            <PreviewTag />
          </>
        }
      />
      <div className="space-y-3 p-4 sm:p-6">
        <div className="grid grid-cols-3 divide-x divide-zinc-900/[0.08] dark:divide-white/[0.06] rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015]">
          {[
            ["Raised", "6.4 / 10 SOL"],
            ["Released", "3.2 SOL"],
            ["Fee (2%)", "0.064 SOL"],
          ].map(([label, value]) => (
            <div key={label} className="px-3 py-2.5">
              <p className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                {label}
              </p>
              <p className="mt-0.5 text-sm font-semibold text-zinc-900 dark:text-zinc-100">
                {value}
              </p>
            </div>
          ))}
        </div>

        <div className="space-y-2">
          {rows.map((row) => (
            <div
              key={row.title}
              className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-3"
            >
              <div className="flex items-start gap-3">
                <span
                  className={cn(
                    "mt-0.5 grid size-7 shrink-0 place-items-center rounded-md border",
                    row.tone === "emerald" &&
                      "border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
                    row.tone === "sky" &&
                      "border-sky-600/[0.35] dark:border-sky-500/25 bg-sky-500/10 text-sky-700 dark:text-sky-300",
                    row.tone === "zinc" &&
                      "border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.05] dark:bg-white/[0.04] text-zinc-600 dark:text-zinc-400",
                  )}
                >
                  {row.tone === "emerald" ? (
                    <Check className="size-3.5" aria-hidden />
                  ) : row.tone === "sky" ? (
                    <Clock4 className="size-3.5" aria-hidden />
                  ) : (
                    <CircleDashed className="size-3.5" aria-hidden />
                  )}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-start justify-between gap-2">
                    <p className="line-clamp-2 min-w-0 text-[13px] font-medium text-zinc-800 dark:text-zinc-200">
                      {row.title}
                    </p>
                    <StatusPill tone={row.tone}>{row.label}</StatusPill>
                  </div>
                  <p className="mt-0.5 truncate text-[11px] text-zinc-500">{row.meta}</p>
                  <SourceLine>{row.source}</SourceLine>
                </div>
              </div>
            </div>
          ))}
        </div>

        <p className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-2 text-[11px] leading-5 text-zinc-500">
          <LockKeyhole className="mr-1 inline size-3 text-zinc-600 dark:text-zinc-400" aria-hidden />
          You keep what you raise, even below the goal · 2% fee on released slices ·
          rejected milestones can be resubmitted, refund-voted by supporters, or opened
          for refunds by an admin. Test SOL only.
        </p>
      </div>
    </div>
  );
}

const PANELS: Record<TabId, React.ReactNode> = {
  decision: <DecisionPanel />,
  passport: <PassportPanel />,
  preflight: <PreflightPanel />,
  tokenomics: <TokenomicsPanel />,
  funding: <FundingPanel />,
};

export function TabsSection() {
  const [active, setActive] = useState<TabId>("decision");

  return (
    <section id="inspect" className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
      <div className="container-page">
        <div className="mx-auto max-w-2xl text-center">
          <p className="eyebrow">Five records, one source of truth</p>
          <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
            One record. Five ways to inspect it.
          </h2>
          <p className="mt-5 text-lg leading-8 text-zinc-600 dark:text-zinc-400">
            The same evidence appears as a public decision page, a builder history,
            a launch pre-flight, a declared tokenomics comparison, and a Devnet
            milestone-gated funding campaign. Nothing is reduced to a single number.
          </p>
        </div>

        <div className="mt-12 flex flex-col gap-4 lg:flex-row">
          <div
            role="tablist"
            aria-label="TrystSol record types"
            aria-orientation="vertical"
            className="flex shrink-0 flex-col gap-2 lg:w-[360px]"
          >
            {TABS.map((tab) => {
              const selected = active === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  id={`tab-${tab.id}`}
                  aria-selected={selected}
                  aria-controls={`panel-${tab.id}`}
                  tabIndex={selected ? 0 : -1}
                  onClick={() => setActive(tab.id)}
                  className={cn(
                    "group flex w-full items-start gap-3 rounded-lg border p-3 text-left transition",
                    selected
                      ? "border-cyan-700/[0.35] dark:border-cyan-300/25 bg-gradient-to-b from-cyan-400/[0.12] to-cyan-400/[0.02] shadow-[inset_0_1px_0_rgba(165,243,252,0.12)]"
                      : "border-transparent hover:border-cyan-700/[0.25] dark:hover:border-cyan-300/10 hover:bg-cyan-400/[0.03]",
                  )}
                >
                  <span
                    className={cn(
                      "mt-0.5 grid size-9 shrink-0 place-items-center rounded-lg border transition",
                      selected
                        ? "border-cyan-700/[0.35] dark:border-cyan-300/25 bg-cyan-400/10 text-cyan-900 dark:text-cyan-100"
                        : "border-zinc-900/[0.1] dark:border-white/[0.08] bg-zinc-900/[0.03] dark:bg-white/[0.02] text-zinc-500 group-hover:border-cyan-700/[0.3] dark:group-hover:border-cyan-300/20 group-hover:text-cyan-700 dark:group-hover:text-cyan-300",
                    )}
                  >
                    <tab.icon className="size-4" aria-hidden />
                  </span>
                  <span className="min-w-0">
                    <span
                      className={cn(
                        "block text-sm font-semibold transition",
                        selected
                          ? "text-cyan-950 dark:text-cyan-50"
                          : "text-zinc-600 dark:text-zinc-400 group-hover:text-cyan-900 dark:group-hover:text-cyan-100",
                      )}
                    >
                      {tab.label}
                    </span>
                    <span className="mt-0.5 block text-xs leading-5 text-zinc-500">
                      {tab.blurb}
                    </span>
                  </span>
                </button>
              );
            })}
          </div>

          <div
            role="tabpanel"
            id={`panel-${active}`}
            aria-labelledby={`tab-${active}`}
            className="min-w-0 flex-1 rounded-xl border border-cyan-700/[0.25] dark:border-cyan-300/10 bg-cyan-400/[0.015] p-1.5 sm:p-2"
          >
            <WindowFrame title={`trystsol.xyz/${active}`} className="rounded-lg">
              <div className="min-h-[430px]">{PANELS[active]}</div>
            </WindowFrame>
          </div>
        </div>
      </div>
    </section>
  );
}
