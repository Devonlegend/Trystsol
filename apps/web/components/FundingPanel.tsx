"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useConnection, useWallet } from "@solana/wallet-adapter-react";

import { DataOrigin, Notice, SourceLink, StatusBadge } from "@/components/Badges";
import { TokenLinks } from "@/components/TokenLinks";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { sendIntent, type Intent } from "@/lib/chain";

interface CampaignTranche {
  id: string;
  order: number;
  milestone: {
    id: string;
    title: string;
    status: string;
    chain_pda: string;
    required_approvals: number;
  };
  amount_lamports: number;
  released: boolean;
  released_at: string | null;
  release_approvals: number;
  released_amount: number;
  fee_amount: number;
  chain_signature: string;
}

interface MyContribution {
  id: string;
  amount_lamports: number;
  voted_refund: boolean;
  claimed: boolean;
  refunded_at: string | null;
  refund_lamports: number;
  chain_signature: string;
  refund_signature: string;
}

export interface CampaignSummary {
  id: string;
  project: { id: string; name: string; slug: string };
  title: string;
  description: string;
  status: string;
  data_origin: string;
  goal_lamports: number;
  total_raised: number;
  total_released: number;
  total_fees: number;
  refund_votes: number;
  refund_pool: number;
  fee_bps: number;
  fee_recipient: string;
  deadline: string;
  founder_wallet: string;
  campaign_pda: string;
  vault_pda: string;
  chain_signature: string;
  contribution_count: number;
  my_contribution: MyContribution | null;
  launch: {
    id: string;
    name: string;
    symbol: string;
    base_mint: string;
    pool_address: string;
    status: string;
  } | null;
  tranches: CampaignTranche[];
}

function fmtSol(lamports: number): string {
  return `${(lamports / 1_000_000_000).toLocaleString(undefined, {
    maximumFractionDigits: 4,
  })} SOL`;
}

function toLamports(value: string): number | null {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed <= 0) return null;
  return Math.round(parsed * 1_000_000_000);
}

export function FundingPanel({
  slug,
  founderId,
}: {
  slug: string;
  founderId?: string;
}) {
  const { session, user } = useAuth();
  const { connection } = useConnection();
  const { publicKey, wallet } = useWallet();

  const [campaigns, setCampaigns] = useState<CampaignSummary[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [amounts, setAmounts] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const isAdmin = Boolean(user?.is_admin);
  const isReviewer = user?.role === "reviewer";
  const canManage = Boolean(isAdmin || (user && founderId && user.id === founderId));
  const canSign = Boolean(publicKey && wallet?.adapter);

  const load = useCallback(async () => {
    try {
      const data = await apiFetch<{ results: CampaignSummary[] }>(
        `/api/projects/${slug}/campaigns/`,
      );
      setCampaigns(data.results);
    } catch {
      setCampaigns([]);
    } finally {
      setLoaded(true);
    }
  }, [slug]);

  useEffect(() => {
    void load();
  }, [load, session?.user.id]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await action();
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The action failed.");
    } finally {
      setBusy(false);
    }
  }

  async function signAndConfirm(intent: Intent) {
    if (!canSign) throw new Error("Connect your wallet to sign this transaction.");
    await sendIntent(intent, wallet!.adapter as any, connection);
  }

  function contribute(campaign: CampaignSummary) {
    const lamports = toLamports(amounts[campaign.id] ?? "");
    if (!lamports) {
      setError("Enter a positive SOL amount.");
      return;
    }
    return run(async () => {
      const data = await apiFetch<{ intent: Intent }>(
        `/api/funding/campaigns/${campaign.id}/contribute/`,
        { method: "POST", body: JSON.stringify({ amount_lamports: lamports }) },
      );
      await signAndConfirm(data.intent);
      setAmounts((current) => ({ ...current, [campaign.id]: "" }));
      setMessage(`Contributed ${fmtSol(lamports)} on Devnet.`);
    });
  }

  function approveRelease(campaign: CampaignSummary, index: number) {
    return run(async () => {
      const data = await apiFetch<{ intent: Intent }>(
        `/api/funding/campaigns/${campaign.id}/tranches/${index}/approve/`,
        { method: "POST", body: "{}" },
      );
      await signAndConfirm(data.intent);
      setMessage("Release approval recorded on-chain.");
    });
  }

  function releaseTranche(campaign: CampaignSummary, index: number) {
    return run(async () => {
      const data = await apiFetch<{ intent: Intent }>(
        `/api/funding/campaigns/${campaign.id}/tranches/${index}/release/`,
        { method: "POST", body: "{}" },
      );
      await signAndConfirm(data.intent);
      setMessage("Slice released to the founder (2% platform fee applied).");
    });
  }

  function voteRefund(campaign: CampaignSummary, index: number) {
    return run(async () => {
      const data = await apiFetch<{ intent: Intent }>(
        `/api/funding/campaigns/${campaign.id}/tranches/${index}/vote-refund/`,
        { method: "POST", body: "{}" },
      );
      await signAndConfirm(data.intent);
      setMessage("Your weighted refund vote was recorded on-chain.");
    });
  }

  function adminOpenRefunds(campaign: CampaignSummary, index: number) {
    return run(async () => {
      const data = await apiFetch<{ intent: Intent }>(
        `/api/funding/campaigns/${campaign.id}/tranches/${index}/admin-open-refunds/`,
        { method: "POST", body: "{}" },
      );
      await signAndConfirm(data.intent);
      setMessage("Refunds are now open for supporters.");
    });
  }

  function claimRefund(campaign: CampaignSummary) {
    return run(async () => {
      const data = await apiFetch<{ intent: Intent }>(
        `/api/funding/campaigns/${campaign.id}/refund/`,
        { method: "POST", body: "{}" },
      );
      await signAndConfirm(data.intent);
      setMessage("Refund claimed.");
    });
  }

  if (!loaded) return null;
  if (campaigns.length === 0 && !canManage) return null;

  return (
    <section id="funding" className="space-y-4 scroll-mt-24">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h2 className="text-xl font-semibold">Milestone-gated funding (Devnet sandbox)</h2>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Test SOL only; no real funds. Supporters pledge into an on-chain vault. You
            keep what you raise, even below the goal; verified milestones release in
            proportion to what was raised as reviewers approve release.
          </p>
        </div>
        {canManage ? (
          <Link href="/dashboard/campaigns" className="btn btn-ghost btn-sm">
            Manage campaigns
          </Link>
        ) : null}
      </div>

      <Notice>
        Devnet sandbox · valueless test SOL · you keep what you raise, even below the
        goal · 2% platform fee on released slices · reviewers must approve each release
        on-chain. If a milestone is rejected the founder can resubmit, supporters can
        vote (weighted by contribution) to open refunds, or an admin can open refunds.
        Not investment advice.
      </Notice>

      {error ? <Notice>{error}</Notice> : null}
      {message ? <Notice>{message}</Notice> : null}

      {campaigns.length === 0 ? (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          No funding campaign for this project yet.
        </p>
      ) : null}

      {campaigns.map((campaign) => {
        const deadlinePassed = new Date(campaign.deadline).getTime() < Date.now();
        const remaining = Math.max(campaign.goal_lamports - campaign.total_raised, 0);
        const percent = campaign.goal_lamports
          ? Math.min(100, Math.round((campaign.total_raised / campaign.goal_lamports) * 100))
          : 0;
        const myContribution = campaign.my_contribution;
        const feePercent = (campaign.fee_bps / 100).toLocaleString(undefined, {
          maximumFractionDigits: 2,
        });
        const voteMajority = campaign.total_raised > 0 && campaign.refund_votes * 2 > campaign.total_raised;
        return (
          <article
            key={campaign.id}
            className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold">{campaign.title}</h3>
                {campaign.description ? (
                  <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
                    {campaign.description}
                  </p>
                ) : null}
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge value={campaign.status} />
                <DataOrigin value={campaign.data_origin} />
                <span className="rounded-full border border-amber-600/[0.35] dark:border-amber-500/25 bg-amber-500/10 px-2 py-0.5 text-xs text-amber-700 dark:text-amber-300">
                  test-mode
                </span>
              </div>
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-4">
              <div>
                <p className="text-xs uppercase tracking-wide text-zinc-500">Raised</p>
                <p className="text-lg font-semibold">
                  {fmtSol(campaign.total_raised)}{" "}
                  <span className="text-sm font-normal text-zinc-500">
                    of {fmtSol(campaign.goal_lamports)} target
                  </span>
                </p>
              </div>
              <div>
                <p className="text-xs uppercase tracking-wide text-zinc-500">Released</p>
                <p className="text-lg font-semibold">{fmtSol(campaign.total_released)}</p>
              </div>
              <div>
                <p className="text-xs uppercase tracking-wide text-zinc-500">
                  Fees ({feePercent}%)
                </p>
                <p className="text-lg font-semibold">{fmtSol(campaign.total_fees)}</p>
              </div>
              <div>
                <p className="text-xs uppercase tracking-wide text-zinc-500">Deadline</p>
                <p className="text-sm">{new Date(campaign.deadline).toLocaleString()}</p>
              </div>
            </div>

            <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-zinc-900/10 dark:bg-white/10">
              <div
                className="h-full rounded-full bg-cyan-500"
                style={{ width: `${percent}%` }}
              />
            </div>
            <p className="mt-1 text-xs text-zinc-500">
              {percent}% of target · {campaign.contribution_count} supporter wallet(s)
              {remaining > 0 ? ` · ${fmtSol(remaining)} headroom` : " · target reached"} ·
              you keep what you raise, even below the goal
            </p>

            {campaign.launch ? (
              <div className="mt-3 flex flex-wrap items-center gap-2 rounded border border-cyan-700/[0.25] dark:border-cyan-500/20 bg-cyan-500/[0.05] p-2 text-sm">
                <span className="font-medium">
                  Linked Devnet token: {campaign.launch.name} ({campaign.launch.symbol})
                </span>
                <TokenLinks mint={campaign.launch.base_mint} chain="devnet" compact />
              </div>
            ) : null}

            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-xs uppercase tracking-wide text-zinc-500">
                  <tr>
                    <th className="py-1 pr-3">Slice</th>
                    <th className="py-1 pr-3">Milestone</th>
                    <th className="py-1 pr-3">Budget</th>
                    <th className="py-1 pr-3">Release approvals</th>
                    <th className="py-1 pr-3">Status</th>
                    <th className="py-1" />
                  </tr>
                </thead>
                <tbody>
                  {campaign.tranches.map((tranche, index) => {
                    const approvalsMet =
                      tranche.release_approvals >= tranche.milestone.required_approvals;
                    const canApprove =
                      isReviewer &&
                      campaign.status === "active" &&
                      !tranche.released &&
                      tranche.milestone.status === "verified" &&
                      !approvalsMet;
                    const canRelease =
                      canManage &&
                      campaign.status === "active" &&
                      !tranche.released &&
                      tranche.milestone.status === "verified" &&
                      approvalsMet;
                    const canVote =
                      campaign.status === "active" &&
                      !tranche.released &&
                      tranche.milestone.status === "rejected" &&
                      Boolean(myContribution) &&
                      !myContribution?.voted_refund &&
                      !myContribution?.claimed;
                    const canAdminRefund =
                      isAdmin &&
                      campaign.status === "active" &&
                      !tranche.released &&
                      tranche.milestone.status === "rejected";
                    return (
                      <tr
                        key={tranche.id}
                        className="border-t border-zinc-900/[0.08] dark:border-white/[0.06] align-top"
                      >
                        <td className="py-2 pr-3">#{tranche.order + 1}</td>
                        <td className="py-2 pr-3">
                          <span className="font-medium">{tranche.milestone.title}</span>{" "}
                          <StatusBadge value={tranche.milestone.status} />
                        </td>
                        <td className="py-2 pr-3">{fmtSol(tranche.amount_lamports)}</td>
                        <td className="py-2 pr-3">
                          {tranche.release_approvals}/{tranche.milestone.required_approvals}{" "}
                          reviewer(s)
                        </td>
                        <td className="py-2 pr-3">
                          {tranche.released ? (
                            <div>
                              <span className="text-emerald-600 dark:text-emerald-400">
                                Released {fmtSol(tranche.released_amount)}
                              </span>
                              <span className="block text-xs text-zinc-500">
                                fee {fmtSol(tranche.fee_amount)}
                                {tranche.released_at
                                  ? ` · ${new Date(tranche.released_at).toLocaleDateString()}`
                                  : ""}
                              </span>
                            </div>
                          ) : (
                            <span className="text-zinc-500">Locked in vault</span>
                          )}
                        </td>
                        <td className="py-2 text-right">
                          <div className="flex flex-col items-end gap-1.5">
                            {canApprove ? (
                              <button
                                type="button"
                                className="btn btn-primary btn-sm"
                                disabled={busy || !canSign}
                                onClick={() => approveRelease(campaign, index)}
                              >
                                Approve release (reviewer)
                              </button>
                            ) : null}
                            {canRelease ? (
                              <button
                                type="button"
                                className="btn btn-primary btn-sm"
                                disabled={busy || !canSign}
                                onClick={() => releaseTranche(campaign, index)}
                              >
                                Release slice
                              </button>
                            ) : null}
                            {canVote ? (
                              <button
                                type="button"
                                className="btn btn-ghost btn-sm"
                                disabled={busy || !canSign}
                                onClick={() => voteRefund(campaign, index)}
                              >
                                Vote to refund
                              </button>
                            ) : null}
                            {canAdminRefund ? (
                              <button
                                type="button"
                                className="btn btn-ghost btn-sm"
                                disabled={busy || !canSign}
                                onClick={() => adminOpenRefunds(campaign, index)}
                              >
                                Admin: open refunds
                              </button>
                            ) : null}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {campaign.status === "active" && campaign.tranches.some(
              (tranche) => !tranche.released && tranche.milestone.status === "rejected",
            ) ? (
              <p className="mt-2 text-xs text-zinc-600 dark:text-zinc-400">
                A milestone was rejected: the founder can resubmit it for review.
                Supporters can vote to refund the remaining vault, currently{" "}
                {fmtSol(campaign.refund_votes)} of {fmtSol(campaign.total_raised)} voted
                {voteMajority ? " (majority reached)" : " (>50% needed)"}. An admin can
                also open refunds.
              </p>
            ) : null}

            <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
              {campaign.chain_signature ? (
                <SourceLink signature={campaign.chain_signature} />
              ) : null}
              <span className="break-all font-mono text-[10px] text-zinc-500">
                vault {campaign.vault_pda.slice(0, 8)}…{campaign.vault_pda.slice(-6)}
              </span>
            </div>

            {myContribution ? (
              <div className="mt-3 rounded border border-zinc-900/[0.12] dark:border-white/10 p-3 text-sm">
                <p>
                  Your contribution: <strong>{fmtSol(myContribution.amount_lamports)}</strong>{" "}
                  {myContribution.voted_refund ? "· voted to refund" : ""}{" "}
                  {myContribution.claimed ? (
                    <span className="text-emerald-600 dark:text-emerald-400">
                      · refunded {fmtSol(myContribution.refund_lamports)}
                    </span>
                  ) : null}
                </p>
                <div className="mt-1">
                  <SourceLink signature={myContribution.chain_signature} />
                </div>
              </div>
            ) : null}

            {campaign.status === "active" && !deadlinePassed && remaining > 0 ? (
              <form
                className="mt-4 flex flex-wrap items-end gap-2"
                onSubmit={(event) => {
                  event.preventDefault();
                  void contribute(campaign);
                }}
              >
                <label className="text-sm">
                  <span className="block text-xs text-zinc-500">Contribute (Devnet SOL)</span>
                  <input
                    type="number"
                    min="0"
                    step="0.0001"
                    value={amounts[campaign.id] ?? ""}
                    onChange={(event) =>
                      setAmounts((current) => ({
                        ...current,
                        [campaign.id]: event.target.value,
                      }))
                    }
                    placeholder="0.05"
                    className="mt-1 w-40 rounded border border-zinc-900/[0.12] dark:border-white/10 bg-transparent px-2 py-1 text-sm"
                  />
                </label>
                <button
                  type="submit"
                  className="btn btn-primary btn-sm"
                  disabled={busy || !session || !canSign}
                >
                  {session ? (canSign ? "Contribute & sign" : "Connect wallet") : "Sign in to contribute"}
                </button>
              </form>
            ) : null}

            {campaign.status === "refunding" ? (
              <div className="mt-4 flex flex-wrap items-center gap-2">
                {myContribution && !myContribution.claimed ? (
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={busy || !canSign}
                    onClick={() => claimRefund(campaign)}
                  >
                    Claim refund
                  </button>
                ) : (
                  <p className="text-sm text-zinc-600 dark:text-zinc-400">
                    Refund pool: {fmtSol(campaign.refund_pool)}. Connect the wallet you
                    contributed with to claim.
                  </p>
                )}
              </div>
            ) : null}
          </article>
        );
      })}
    </section>
  );
}
