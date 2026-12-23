import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  BadgeCheck,
  Check,
  CircleCheckBig,
  Coins,
  Eye,
  FileCheck2,
  FileText,
  Fingerprint,
  Globe2,
  Link2,
  LockKeyhole,
  ScanSearch,
  Send,
  Server,
  ShieldCheck,
  Users,
  Wallet,
  Waypoints,
} from "lucide-react";
import Link from "next/link";

import { GitHubMark } from "@/components/icons/GitHubMark";
import { TrystWave } from "@/components/TrystWave";
import { Faq } from "@/components/landing/Faq";
import { StackLogos } from "@/components/landing/StackLogos";
import { TabsSection } from "@/components/landing/TabsSection";
import { cn } from "@/lib/cn";

function Tile({
  title,
  description,
  children,
  className,
}: {
  title: string;
  description: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <article
      className={cn(
        "group relative flex flex-col overflow-hidden rounded-xl border border-zinc-900/[0.1] dark:border-white/[0.08] bg-gradient-to-b from-zinc-900/[0.035] dark:from-white/[0.035] to-zinc-900/[0.01] dark:to-white/[0.012] p-6",
        className,
      )}
    >
      <div className="relative z-10 space-y-2">
        <h3 className="text-xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-100">
          {title}
        </h3>
        <p className="max-w-md text-sm leading-6 text-zinc-600 dark:text-zinc-400">{description}</p>
      </div>
      <div className="relative mt-6 flex-1">{children}</div>
    </article>
  );
}

function ClaimsIllustration() {
  return (
    <div className="relative flex h-full min-h-[230px] items-end justify-center">
      <div
        className="absolute inset-x-0 bottom-0 h-48 bg-cyan-400/10 blur-[70px]"
        aria-hidden
      />
      <div className="relative w-full max-w-sm space-y-2 pb-1">
        <div className="translate-x-2 rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-white dark:bg-[#0c0c0f] px-3 py-2.5 opacity-60">
          <p className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
            Criteria v3
          </p>
          <p className="mt-1 font-mono text-[10px] text-zinc-500">
            sha256 c81e…4a09 · immutable
          </p>
        </div>
        <div className="-translate-x-2 rounded-lg border border-zinc-900/[0.1] dark:border-white/[0.08] bg-white dark:bg-[#0c0c0f] px-3 py-2.5">
          <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-500">
            <FileText className="size-3" aria-hidden />
            Evidence
          </p>
          <p className="mt-1 text-[12px] font-medium text-zinc-700 dark:text-zinc-300">
            anchor-upgrade.pdf
          </p>
          <p className="font-mono text-[10px] text-zinc-500 dark:text-zinc-600">
            sha256 9f2a…c41d · 1.2 MB
          </p>
        </div>
        <div className="rounded-lg border border-emerald-600/[0.3] dark:border-emerald-500/20 bg-white dark:bg-[#0c0c0f] px-3 py-3 shadow-[0_0_40px_-8px_rgba(16,185,129,0.25)]">
          <div className="flex items-center justify-between gap-2">
            <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-[0.12em] text-emerald-700 dark:text-emerald-300">
              <Check className="size-3" aria-hidden />
              Verdict
            </p>
            <span className="rounded-full border border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 px-2 py-0.5 text-[10px] text-emerald-700 dark:text-emerald-300">
              Verified
            </span>
          </div>
          <p className="mt-1.5 text-[12px] font-medium text-zinc-800 dark:text-zinc-200">
            Criteria met · round 2
          </p>
          <p className="font-mono text-[10px] text-zinc-500 dark:text-zinc-600">
            reviewer 7xKX…9aQe · tx 3CBgs…Agq4v
          </p>
        </div>
      </div>
    </div>
  );
}

function ChainIllustration() {
  const rings = [340, 292, 244, 196, 148];
  return (
    <div className="relative flex h-full min-h-[260px] items-center justify-center">
      <div
        className="absolute size-64 rounded-full bg-cyan-300/15 blur-[80px]"
        aria-hidden
      />
      {rings.map((size) => (
        <div
          key={size}
          className="absolute rounded-full border border-zinc-900/[0.09] dark:border-white/[0.07]"
          style={{ width: size, height: size }}
          aria-hidden
        />
      ))}
      <div className="absolute size-[196px] rounded-full border border-cyan-700/[0.3] dark:border-cyan-300/20 shadow-[inset_0_0_60px_rgba(34,211,238,0.1)]" />
      <div className="relative grid size-16 place-items-center rounded-2xl border border-cyan-700/[0.4] dark:border-cyan-300/30 bg-gradient-to-b from-cyan-300/[0.22] to-blue-500/[0.05] text-cyan-900 dark:text-cyan-100 shadow-[0_0_48px_-6px_rgba(34,211,238,0.35)]">
        <ShieldCheck className="size-7" aria-hidden />
      </div>

      <div className="absolute right-0 top-6 hidden rounded-lg border border-zinc-900/[0.1] dark:border-white/[0.08] bg-white/90 dark:bg-[#0c0c0f]/90 px-3 py-2 sm:block">
        <p className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
          Approved
        </p>
        <p className="mt-0.5 font-mono text-[10px] text-zinc-600 dark:text-zinc-400">
          slot 412,904,112
        </p>
      </div>
      <div className="absolute bottom-6 left-0 hidden rounded-lg border border-zinc-900/[0.1] dark:border-white/[0.08] bg-white/90 dark:bg-[#0c0c0f]/90 px-3 py-2 sm:block">
        <p className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
          Reviewer appointed
        </p>
        <p className="mt-0.5 font-mono text-[10px] text-zinc-600 dark:text-zinc-400">
          tx 8mQ2r…pL9x
        </p>
      </div>
    </div>
  );
}

function ChecksIllustration() {
  const checks = [
    { icon: GitHubMark, label: "GitHub commit", detail: "SHA matches", ok: true },
    { icon: Waypoints, label: "Solana transaction", detail: "Confirmed", ok: true },
    { icon: FileText, label: "Document hash", detail: "Matches evidence", ok: true },
    { icon: Globe2, label: "Deployment", detail: "HTTP 200", ok: true },
    { icon: Server, label: "Metadata", detail: "Mutable flag false", ok: true },
    { icon: Fingerprint, label: "API response", detail: "Content-type ok", ok: true },
  ];
  return (
    <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
      {checks.map((check) => (
        <div
          key={check.label}
          className="rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] p-3 transition group-hover:border-cyan-700/[0.25] dark:group-hover:border-cyan-300/15"
        >
          <div className="flex items-center justify-between">
            <check.icon className="size-3.5 text-zinc-500" aria-hidden />
            <span className="size-1.5 rounded-full bg-emerald-400/80" aria-hidden />
          </div>
          <p className="mt-2 text-[11px] font-medium text-zinc-700 dark:text-zinc-300">{check.label}</p>
          <p className="text-[10px] text-zinc-500 dark:text-zinc-600">{check.detail}</p>
        </div>
      ))}
    </div>
  );
}

function PulseIllustration() {
  const rows = [
    {
      time: "6h ago",
      title: "Milestone progress",
      detail: "4 of 6 verified · 0 overdue",
      icon: CircleCheckBig,
    },
    {
      time: "6h ago",
      title: "GitHub activity",
      detail: "18 commits in 30d · 42 stars",
      icon: GitHubMark,
    },
    {
      time: "6h ago",
      title: "Deployment",
      detail: "Reachable · HTTP 200",
      icon: Globe2,
    },
    {
      time: "6h ago",
      title: "Declared treasury",
      detail: "12.4 SOL · not ownership-proven",
      icon: Wallet,
    },
  ];
  return (
    <div className="relative">
      <div
        className="absolute bottom-4 left-[15px] top-4 w-px bg-gradient-to-b from-zinc-900/[0.08] dark:from-white/[0.12] via-zinc-900/[0.07] dark:via-white/[0.06] to-transparent"
        aria-hidden
      />
      <div className="space-y-2">
        {rows.map((row) => (
          <div key={row.title} className="relative flex items-start gap-3">
            <span className="z-10 grid size-8 shrink-0 place-items-center rounded-full border border-zinc-900/[0.1] dark:border-white/[0.08] bg-white dark:bg-[#0b0b0e] text-zinc-500">
              <row.icon className="size-3.5" aria-hidden />
            </span>
            <div className="min-w-0 flex-1 rounded-lg border border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.025] dark:bg-white/[0.015] px-3 py-2">
              <div className="flex items-center justify-between gap-2">
                <p className="text-[11px] font-medium text-zinc-700 dark:text-zinc-300">{row.title}</p>
                <span className="shrink-0 text-[9px] text-zinc-500 dark:text-zinc-600">{row.time}</span>
              </div>
              <p className="truncate text-[10px] text-zinc-500 dark:text-zinc-600">{row.detail}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function BentoSection() {
  return (
    <section className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
      <div className="container-page">
        <div className="max-w-2xl">
          <p className="eyebrow">The record</p>
          <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
            Make every claim checkable.
          </h2>
          <p className="mt-5 text-lg leading-8 text-zinc-600 dark:text-zinc-400">
            TrystSol separates what a project says, what automated checks observed,
            and what an independent reviewer verified. Each has a source, a time and
            a visible limit.
          </p>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-4 lg:grid-cols-5">
          <Tile
            title="Reviewed claims"
            description="A founder submits evidence against published criteria. An appointed reviewer verifies or rejects it. The verdict, evidence hash and reviewer wallet are published."
            className="lg:col-span-2"
          >
            <ClaimsIllustration />
          </Tile>
          <Tile
            title="On-chain records"
            description="Approvals, rejections, reviewer changes and criteria versions are written to a Solana Devnet program. The public page links to the transaction and slot."
            className="lg:col-span-3"
          >
            <ChainIllustration />
          </Tile>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-5">
          <Tile
            title="Automated checks"
            description="GitHub, RPC, document and deployment checks run deterministically after submission. Results are advisory; they never change a reviewer's verdict."
            className="lg:col-span-3"
          >
            <ChecksIllustration />
          </Tile>
          <Tile
            title="Project pulse"
            description="Approved projects are observed every six hours: milestone progress, repository activity, deployment reachability, declared treasury and token facts."
            className="lg:col-span-2"
          >
            <PulseIllustration />
          </Tile>
        </div>
      </div>
    </section>
  );
}

function HowItWorks() {
  const steps = [
    {
      number: "01",
      icon: FileCheck2,
      title: "Publish the criteria",
      description:
        "An admin publishes an immutable, versioned criteria template. Founders attach evidence to that version; they cannot edit its content.",
      footer: "criteria_uri + sha256 · on-chain",
    },
    {
      number: "02",
      icon: Users,
      title: "Declare and review",
      description:
        "An appointed reviewer declares conflicts for the round, then records verify or reject on-chain with a public comment.",
      footer: "reviewer wallet · conflict declaration",
    },
    {
      number: "03",
      icon: Link2,
      title: "Read the receipt",
      description:
        "The decision page shows the verdict, evidence hash, reviewer wallet, transaction and timestamp, plus any dispute and resolution.",
      footer: "tx signature + slot · published",
    },
    {
      number: "04",
      icon: Coins,
      title: "Release, only when verified",
      description:
        "In a Devnet test-mode funding campaign, supporters pledge into a vault. Verified milestones release pro-rata once their reviewers approve on-chain.",
      footer: "vault PDA · 2% sandbox fee · test SOL only",
    },
  ];

  return (
    <section id="how-it-works" className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
      <div className="container-page">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <div className="max-w-2xl">
            <p className="eyebrow">How it works</p>
            <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
              The record is built in four steps.
            </h2>
            <p className="mt-5 text-lg leading-8 text-zinc-600 dark:text-zinc-400">
              No black box and no editorial voice. The same sequence produces every
              published outcome, and, in the Devnet sandbox, unlocks funding only
              after the work is verified.
            </p>
          </div>
          <a
            href="#inspect"
            className="inline-flex shrink-0 items-center gap-2 text-sm font-medium text-zinc-600 dark:text-zinc-400 transition hover:text-cyan-900 dark:hover:text-cyan-100"
          >
            See the record types
            <ArrowRight className="size-4" aria-hidden />
          </a>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {steps.map((step) => (
            <div
              key={step.number}
              className="relative overflow-hidden rounded-xl border border-zinc-900/[0.1] dark:border-white/[0.08] bg-zinc-900/[0.03] dark:bg-white/[0.02] p-6"
            >
              <div
                className="pointer-events-none absolute -right-10 -top-10 size-32 rounded-full bg-cyan-400/[0.08] blur-2xl"
                aria-hidden
              />
              <div className="flex items-center justify-between">
                <span className="grid size-10 place-items-center rounded-lg border border-cyan-700/[0.3] dark:border-cyan-300/20 bg-cyan-400/[0.06] text-cyan-800 dark:text-cyan-200">
                  <step.icon className="size-4" aria-hidden />
                </span>
                <span className="font-mono text-xs text-zinc-500 dark:text-zinc-600">{step.number}</span>
              </div>
              <h3 className="mt-6 text-lg font-semibold text-zinc-900 dark:text-zinc-100">
                {step.title}
              </h3>
              <p className="mt-2 text-sm leading-6 text-zinc-600 dark:text-zinc-400">
                {step.description}
              </p>
              <p className="mt-6 border-t border-zinc-900/[0.08] dark:border-white/[0.06] pt-3 font-mono text-[10px] text-zinc-500 dark:text-zinc-600">
                {step.footer}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function TrustSection() {
  return (
    <section className="relative overflow-hidden border-t border-zinc-900/[0.08] dark:border-white/[0.06] pt-20 sm:pt-24">
      <div className="container-page relative z-10 mx-auto max-w-3xl text-center">
        <p className="eyebrow">Quality you can inspect</p>
        <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-gradient text-glow sm:text-6xl">
          Trust you can inspect. Not a score.
        </h2>
        <p className="mx-auto mt-5 max-w-xl text-lg leading-8 text-zinc-600 dark:text-zinc-400">
          TrystSol publishes what happened, who checked it, and where the source
          lives. It does not rate projects, rank builders, or tell you what to buy.
        </p>
      </div>

      <div className="relative mx-auto mt-6 h-[300px] w-full max-w-5xl overflow-hidden sm:mt-8 sm:h-[420px]">
        <div
          className="absolute left-1/2 top-[44%] h-48 w-[46rem] max-w-[95vw] -translate-x-1/2 -translate-y-1/2 rounded-full bg-cyan-300/[0.12] blur-[100px]"
          aria-hidden
        />
        {[
          { w: 1180, h: 620, top: 120 },
          { w: 980, h: 520, top: 120 },
          { w: 780, h: 420, top: 120 },
          { w: 580, h: 320, top: 120 },
          { w: 380, h: 220, top: 120 },
        ].map((ring) => (
          <div
            key={ring.w}
            className="absolute left-1/2 -translate-x-1/2 rounded-[50%] border border-cyan-700/[0.25] dark:border-cyan-300/[0.12]"
            style={{ width: ring.w, height: ring.h, top: ring.top }}
            aria-hidden
          />
        ))}

        <div className="absolute inset-x-0 top-8 z-10 flex justify-center sm:top-16">
          <div className="animate-float-soft w-[290px] rounded-xl border border-cyan-700/[0.35] dark:border-cyan-300/25 bg-gradient-to-b from-cyan-300/[0.14] to-white dark:to-[#081014] p-4 shadow-[0_30px_80px_-20px_rgba(0,0,0,0.9)] backdrop-blur">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-[10px] font-medium uppercase tracking-[0.12em] text-zinc-600 dark:text-zinc-400">
                <ShieldCheck className="size-3.5 text-emerald-600 dark:text-emerald-400" aria-hidden />
                Verification receipt
              </span>
              <span className="size-1.5 rounded-full bg-emerald-400/80" aria-hidden />
            </div>
            <div className="mt-3 space-y-2 font-mono text-[10px] text-zinc-500">
              <div className="flex justify-between gap-3">
                <span>criteria</span>
                <span className="text-zinc-700 dark:text-zinc-300">v3 · sha256 c81e…</span>
              </div>
              <div className="flex justify-between gap-3">
                <span>evidence</span>
                <span className="text-zinc-700 dark:text-zinc-300">sha256 9f2a…</span>
              </div>
              <div className="flex justify-between gap-3">
                <span>reviewer</span>
                <span className="text-zinc-700 dark:text-zinc-300">7xKX…9aQe</span>
              </div>
              <div className="flex justify-between gap-3">
                <span>source</span>
                <span className="text-cyan-700/80 dark:text-cyan-300/80">tx 3CBgs…Agq4v</span>
              </div>
            </div>
            <div className="mt-3 flex items-center justify-between border-t border-zinc-900/[0.1] dark:border-white/[0.08] pt-2.5">
              <span className="inline-flex items-center gap-1 rounded-full border border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 px-2 py-0.5 text-[10px] text-emerald-700 dark:text-emerald-300">
                <Check className="size-3" aria-hidden />
                Verified
              </span>
              <span className="text-[9px] uppercase tracking-[0.12em] text-zinc-500 dark:text-zinc-600">
                Devnet
              </span>
            </div>
          </div>
        </div>

        <div className="absolute left-[12%] top-28 z-10 hidden rounded-lg border border-zinc-900/[0.1] dark:border-white/[0.08] bg-white/80 dark:bg-[#0c0c0f]/80 px-3 py-2 backdrop-blur md:block">
          <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-500">
            <Activity className="size-3" aria-hidden />
            Observed 6h ago
          </p>
          <p className="mt-0.5 text-[11px] text-zinc-700 dark:text-zinc-300">4 of 6 milestones</p>
        </div>
        <div className="absolute right-[12%] top-44 z-10 hidden rounded-lg border border-zinc-900/[0.1] dark:border-white/[0.08] bg-white/80 dark:bg-[#0c0c0f]/80 px-3 py-2 backdrop-blur md:block">
          <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-500">
            <GitHubMark className="size-3" />
            Automated
          </p>
          <p className="mt-0.5 text-[11px] text-zinc-700 dark:text-zinc-300">18 commits / 30d</p>
        </div>
        <div className="absolute bottom-28 right-[7%] z-10 hidden rounded-lg border border-cyan-700/[0.25] dark:border-cyan-300/20 bg-white/85 dark:bg-[#081014]/85 px-3 py-2 backdrop-blur md:block">
          <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-[0.12em] text-cyan-800/70 dark:text-cyan-200/60">
            <Coins className="size-3" aria-hidden />
            Funding · test mode
          </p>
          <p className="mt-0.5 text-[11px] text-zinc-700 dark:text-zinc-300">
            Verified milestone → tranche released
          </p>
        </div>
        <div className="absolute bottom-8 left-1/2 z-10 hidden -translate-x-1/2 items-center gap-2 rounded-full border border-cyan-700/[0.3] dark:border-cyan-300/20 bg-white/90 dark:bg-[#081014]/90 px-4 py-2 text-[10px] uppercase tracking-[0.14em] text-cyan-800/80 dark:text-cyan-200/60 backdrop-blur sm:flex">
          <LockKeyhole className="size-3" aria-hidden />
          No score · no ranking · no advice
        </div>

        <div
          className="pointer-events-none absolute inset-x-0 bottom-0 h-32 bg-gradient-to-t from-[#f7fbfc] dark:from-[#09090b] via-[#f7fbfc]/85 dark:via-[#09090b]/85 to-transparent sm:h-48"
          aria-hidden
        />
      </div>
    </section>
  );
}

function RolesSection() {
  const roles = [
    {
      icon: Send,
      title: "Founders",
      tagline: "Show the work.",
      description:
        "Turn shipped milestones into a public record without relying on a pitch deck or a follower count.",
      points: [
        "Create projects and roadmaps",
        "Attach evidence to published criteria",
        "See automated checks before review",
      ],
      cta: { href: "/dashboard", label: "Open founder dashboard" },
    },
    {
      icon: BadgeCheck,
      title: "Reviewers",
      tagline: "Check the evidence, not the narrative.",
      description:
        "An appointed reviewer gets a scoped assignment, declares conflicts, and records a verdict that stays public.",
      points: [
        "Admin-appointed wallet identity",
        "Per-round conflict declaration",
        "Verify or reject with a public comment",
      ],
      cta: { href: "/login", label: "Reviewer sign-in" },
      featured: true,
    },
    {
      icon: Coins,
      title: "Supporters",
      tagline: "Back the receipts.",
      description:
        "Pledge Devnet test SOL into a milestone-gated campaign and let verified work unlock each tranche.",
      points: [
        "Keep-what-you-raise vault releases pro-rata",
        "Reviewer approvals required before any release",
        "Vote (weighted by contribution) to open refunds on rejected milestones",
      ],
      cta: {
        href: "/campaigns",
        label: "Browse funding campaigns",
      },
    },
    {
      icon: Eye,
      title: "Readers",
      tagline: "Inspect the source.",
      description:
        "Read the record directly: every claim shows its source, fetch or review time, and its caveats.",
      points: [
        "Reviewed claims and automated facts kept separate",
        "Links to transactions, slots and evidence hashes",
        "No score, ranking or safety rating",
      ],
      cta: {
        href: "/explore",
        label: "Browse public records",
      },
    },
  ];

  return (
    <section id="roles" className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
      <div className="container-page">
        <div className="mx-auto max-w-2xl text-center">
          <p className="eyebrow">Who it's for</p>
          <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
            Built for every side of the claim.
          </h2>
          <p className="mt-5 text-lg leading-8 text-zinc-600 dark:text-zinc-400">
            One shared record for the people doing the work, the people checking it,
            the people backing it, and the people reading it.
          </p>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {roles.map((role) => (
            <article
              key={role.title}
              className={cn(
                "relative flex flex-col overflow-hidden rounded-xl border p-6",
                role.featured
                  ? "border-cyan-700/[0.4] dark:border-cyan-300/30 bg-gradient-to-b from-cyan-400/[0.12] to-blue-500/[0.02] shadow-[0_0_80px_-30px_rgba(34,211,238,0.35)]"
                  : "border-zinc-900/[0.1] dark:border-white/[0.08] bg-zinc-900/[0.03] dark:bg-white/[0.02]",
              )}
            >
              {role.featured ? (
                <div
                  className="pointer-events-none absolute -right-16 -top-20 size-48 rounded-full bg-cyan-400/10 blur-3xl"
                  aria-hidden
                />
              ) : null}
              <div className="flex items-center justify-between">
                <span className="grid size-10 place-items-center rounded-lg border border-cyan-700/[0.3] dark:border-cyan-300/20 bg-cyan-400/[0.06] text-cyan-800 dark:text-cyan-200">
                  <role.icon className="size-4" aria-hidden />
                </span>
                {role.featured ? (
                  <span className="rounded-full border border-cyan-700/[0.3] dark:border-cyan-300/20 bg-cyan-400/10 px-2.5 py-1 text-[10px] font-medium uppercase tracking-[0.12em] text-cyan-800/80 dark:text-cyan-200/80">
                    Independent
                  </span>
                ) : null}
              </div>
              <h3 className="mt-6 text-lg font-semibold text-zinc-900 dark:text-zinc-100">
                {role.title}
              </h3>
              <p className="mt-1 text-sm font-medium text-zinc-700 dark:text-zinc-300">{role.tagline}</p>
              <p className="mt-3 text-sm leading-6 text-zinc-600 dark:text-zinc-400">
                {role.description}
              </p>
              <ul className="mt-6 space-y-2.5">
                {role.points.map((point) => (
                  <li key={point} className="flex items-start gap-2 text-sm text-zinc-600 dark:text-zinc-400">
                    <Check className="mt-0.5 size-3.5 shrink-0 text-zinc-500" aria-hidden />
                    {point}
                  </li>
                ))}
              </ul>
              <div className="mt-8 pt-2">
                <Link
                  href={role.cta.href}
                  className={cn(
                    "btn w-full",
                    role.featured ? "btn-primary" : "btn-secondary",
                  )}
                >
                  {role.cta.label}
                  <ArrowUpRight className="size-3.5" aria-hidden />
                </Link>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

function ClosingCta() {
  return (
    <section className="relative overflow-hidden border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
      <div className="container-page relative py-24 text-center sm:py-28">
        <div
          className="pointer-events-none absolute left-1/2 top-1/2 h-64 w-[52rem] max-w-[95vw] -translate-x-1/2 -translate-y-1/2 rounded-full bg-cyan-400/[0.1] blur-[110px]"
          aria-hidden
        />
        <div className="relative mx-auto max-w-2xl">
          <h2 className="text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
            Start with the evidence.
          </h2>
          <p className="mx-auto mt-5 max-w-xl text-lg leading-8 text-zinc-600 dark:text-zinc-400">
            Read public records, back a builder in the Devnet test-mode funding
            sandbox, or run a token pre-flight without a wallet. Sign in only when
            you submit evidence, review a milestone, or contribute.
          </p>
          <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row sm:flex-wrap">
            <Link href="/explore" className="btn btn-primary btn-lg">
              Explore project records
              <ArrowRight className="size-4" aria-hidden />
            </Link>
            <Link href="/campaigns" className="btn btn-secondary btn-lg">
              Back a builder
              <Coins className="size-4" aria-hidden />
            </Link>
            <Link href="/preflight" className="btn btn-secondary btn-lg">
              Check a token or wallet
              <ScanSearch className="size-4" aria-hidden />
            </Link>
          </div>
          <p className="mt-6 flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-xs text-zinc-500 dark:text-zinc-600">
            <span>Wallet sign-in</span>
            <span aria-hidden>·</span>
            <span>Solana Devnet · test SOL only</span>
            <span aria-hidden>·</span>
            <span>No score, ranking or investment advice</span>
          </p>
        </div>
      </div>
    </section>
  );
}

export default function HomePage() {
  return (
    <>
      <section className="relative flex min-h-[calc(100svh-4.5rem)] items-center overflow-hidden">
        <TrystWave />
        <div className="container-page relative z-10 w-full py-16 sm:py-24">
          <div className="mx-auto max-w-4xl text-center">
            <h1 className="text-balance text-[clamp(3.25rem,8vw,6rem)] font-semibold leading-[0.95] tracking-[-0.045em] text-gradient text-glow">
              Proof, then funding.
            </h1>

            <p className="mx-auto mt-8 max-w-2xl text-lg leading-8 text-zinc-600 dark:text-zinc-400 sm:text-xl">
              TrystSol records development milestones, checks the evidence with
              independent reviewers, and publishes each outcome with its on-chain
              source and timestamp, then lets everyday supporters back builders
              through milestone-gated funding on Devnet.
            </p>

            <div className="translate-y-10 sm:translate-y-16">
              <div className="mt-10 flex flex-col items-center justify-center gap-3 sm:flex-row">
                <Link href="/explore" className="btn btn-primary btn-lg">
                  Explore project records
                  <ArrowRight className="size-4" aria-hidden />
                </Link>
                <Link href="/preflight" className="btn btn-secondary btn-lg">
                  Check a token or wallet
                  <ScanSearch className="size-4" aria-hidden />
                </Link>
              </div>

              <p className="mt-6 flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-xs text-zinc-500 dark:text-zinc-600">
                <span>Wallet sign-in</span>
                <span aria-hidden>·</span>
                <span>Solana Devnet · test SOL only</span>
                <span aria-hidden>·</span>
                <span>No score, ranking or investment advice</span>
              </p>
            </div>
          </div>
        </div>
      </section>

      <StackLogos />
      <BentoSection />
      <HowItWorks />
      <TrustSection />
      <TabsSection />

      <section className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
        <div className="container-page">
          <div className="grid grid-cols-1 gap-4 rounded-xl border border-zinc-900/[0.1] dark:border-white/[0.08] bg-zinc-900/[0.03] dark:bg-white/[0.02] p-6 sm:p-8 lg:grid-cols-[1fr_auto] lg:items-center">
            <div className="flex items-start gap-4">
              <span className="grid size-10 shrink-0 place-items-center rounded-lg border border-cyan-700/[0.3] dark:border-cyan-300/20 bg-cyan-400/[0.06] text-cyan-800 dark:text-cyan-200">
                <Coins className="size-4" aria-hidden />
              </span>
              <div>
                <h3 className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">
                  Declared data is labelled as declared.
                </h3>
                <p className="mt-1 max-w-2xl text-sm leading-6 text-zinc-600 dark:text-zinc-400">
                  Token allocations, treasury wallets and wallet labels come from the
                  project. TrystSol compares them with observed balances where it can,
                  and says so when it cannot. Ownership is never inferred from a label.
                </p>
              </div>
            </div>
            <Link href="/preflight" className="btn btn-secondary w-full lg:w-auto">
              Inspect a token
              <ArrowRight className="size-4" aria-hidden />
            </Link>
          </div>
        </div>
      </section>

      <RolesSection />
      <Faq />
      <ClosingCta />
    </>
  );
}
