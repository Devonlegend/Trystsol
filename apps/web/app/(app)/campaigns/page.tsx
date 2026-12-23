"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { DataOrigin, Notice, StatusBadge } from "@/components/Badges";
import type { CampaignSummary } from "@/components/FundingPanel";
import { apiFetch } from "@/lib/api";

function fmtSol(lamports: number): string {
  return `${(lamports / 1_000_000_000).toLocaleString(undefined, {
    maximumFractionDigits: 4,
  })} SOL`;
}

export default function CampaignsPage() {
  const [campaigns, setCampaigns] = useState<CampaignSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    apiFetch<{ results: CampaignSummary[] }>("/api/campaigns/")
      .then((data) => {
        if (!cancelled) setCampaigns(data.results);
      })
      .catch((caught) => {
        if (!cancelled) {
          setError(
            caught instanceof Error ? caught.message : "Could not load campaigns.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="space-y-8">
      <header className="space-y-3">
        <p className="text-sm uppercase tracking-widest text-zinc-500">Funding</p>
        <h1 className="text-3xl font-semibold tracking-tight">
          Back builders milestone by milestone
        </h1>
        <p className="max-w-3xl text-sm leading-6 text-zinc-600 dark:text-zinc-400">
          Devnet test-mode campaigns let everyday supporters pledge valueless test SOL
          into an on-chain vault. Funds release pro-rata as milestones are Verified and
          their reviewers approve release on-chain; a 2% sandbox fee applies to released
          tranches. No wallet or sign-in is needed to browse.
        </p>
        <div className="flex flex-wrap gap-2">
          <Link href="/explore" className="btn btn-secondary btn-sm">
            Browse project records
          </Link>
          <Link href="/dashboard/campaigns" className="btn btn-primary btn-sm">
            Founders: create a campaign
          </Link>
        </div>
      </header>

      <Notice>
        Devnet test-mode sandbox · valueless test SOL only · keep-what-you-raise · 2%
        fee on released tranches · no real-money funding, no investment advice. If a
        milestone is rejected, the founder can resubmit, supporters can vote to open
        refunds, or an admin can open refunds.
      </Notice>

      {error ? <Notice>{error}</Notice> : null}

      {loading ? (
        <p className="text-sm text-zinc-500">Loading campaigns…</p>
      ) : null}

      {!loading && !error && campaigns.length === 0 ? (
        <div className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 p-6 text-sm text-zinc-600 dark:text-zinc-400">
          No Devnet funding campaigns have been opened yet. Founders of approved,
          on-chain-registered projects can create one from the campaign builder.
        </div>
      ) : null}

      <section className="grid gap-4 lg:grid-cols-2">
        {campaigns.map((campaign) => {
          const percent = campaign.goal_lamports
            ? Math.min(
                100,
                Math.round((campaign.total_raised / campaign.goal_lamports) * 100),
              )
            : 0;
          return (
            <article
              key={campaign.id}
              className="flex flex-col rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <Link
                    href={`/projects/${campaign.project.slug}#funding`}
                    className="text-lg font-semibold underline decoration-zinc-400/40 underline-offset-4 hover:text-cyan-800 dark:hover:text-cyan-200"
                  >
                    {campaign.title}
                  </Link>
                  <p className="mt-0.5 text-xs text-zinc-500">
                    {campaign.project.name}
                    {campaign.launch
                      ? ` · linked token ${campaign.launch.symbol}`
                      : ""}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge value={campaign.status} />
                  <DataOrigin value={campaign.data_origin} />
                  <span className="rounded-full border border-amber-600/[0.35] dark:border-amber-500/25 bg-amber-500/10 px-2 py-0.5 text-xs text-amber-700 dark:text-amber-300">
                    test-mode
                  </span>
                </div>
              </div>

              {campaign.description ? (
                <p className="mt-3 line-clamp-2 text-sm leading-6 text-zinc-600 dark:text-zinc-400">
                  {campaign.description}
                </p>
              ) : null}

              <div className="mt-4 grid grid-cols-3 gap-3 text-sm">
                <div>
                  <p className="text-[10px] uppercase tracking-wide text-zinc-500">Raised</p>
                  <p className="font-semibold">{fmtSol(campaign.total_raised)}</p>
                  <p className="text-[11px] text-zinc-500">
                    of {fmtSol(campaign.goal_lamports)} target
                  </p>
                </div>
                <div>
                  <p className="text-[10px] uppercase tracking-wide text-zinc-500">Released</p>
                  <p className="font-semibold">{fmtSol(campaign.total_released)}</p>
                  <p className="text-[11px] text-zinc-500">
                    fees {fmtSol(campaign.total_fees)}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] uppercase tracking-wide text-zinc-500">Deadline</p>
                  <p className="text-xs font-medium">
                    {new Date(campaign.deadline).toLocaleDateString()}
                  </p>
                  <p className="text-[11px] text-zinc-500">
                    {campaign.contribution_count} supporter wallet(s)
                  </p>
                </div>
              </div>

              <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-zinc-900/10 dark:bg-white/10">
                <div
                  className="h-full rounded-full bg-cyan-500"
                  style={{ width: `${percent}%` }}
                />
              </div>
              <p className="mt-1 text-xs text-zinc-500">
                {percent}% of target · keep-what-you-raise
              </p>

              <ul className="mt-4 space-y-1.5 text-xs">
                {campaign.tranches.map((tranche) => (
                  <li
                    key={tranche.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded border border-zinc-900/[0.08] dark:border-white/[0.06] px-2.5 py-1.5"
                  >
                    <span>
                      #{tranche.order + 1} · {tranche.milestone.title}
                    </span>
                    <span className="flex items-center gap-2">
                      <StatusBadge value={tranche.milestone.status} />
                      <span className="text-zinc-500">
                        {tranche.released
                          ? `released ${fmtSol(tranche.released_amount)}`
                          : `${tranche.release_approvals}/${tranche.milestone.required_approvals} release approvals`}
                      </span>
                    </span>
                  </li>
                ))}
              </ul>

              <div className="mt-4 flex items-center justify-between gap-2 text-xs">
                <Link
                  href={`/projects/${campaign.project.slug}#funding`}
                  className="btn btn-secondary btn-sm"
                >
                  View campaign
                </Link>
                <span className="text-zinc-500">Test SOL only</span>
              </div>
            </article>
          );
        })}
      </section>
    </div>
  );
}
