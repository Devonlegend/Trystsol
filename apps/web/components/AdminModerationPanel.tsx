"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { StatusBadge } from "@/components/Badges";
import { apiFetch } from "@/lib/api";

interface ProjectRef {
  id: string;
  name: string;
  slug: string;
}

interface LabelProposalRow {
  id: string;
  project: ProjectRef;
  wallet: string;
  role: string;
  evidence_url: string;
  note: string;
  status: string;
  proposed_by: string | null;
  created_at: string;
}

interface PlanBucket {
  bucket: string;
  label: string;
  wallet: string;
  token_account: string;
  amount: string;
  vesting: {
    start: string;
    cliff_days: number;
    duration_days: number;
  } | null;
}

interface TokenomicsPlanRow {
  id: string;
  project: ProjectRef;
  mint: string;
  total_supply: string;
  source: string;
  buckets: PlanBucket[];
  evidence_url: string;
  notes: string;
  status: string;
  proposed_by: string | null;
  created_at: string;
}

export function AdminModerationPanel() {
  const [labelProposals, setLabelProposals] = useState<LabelProposalRow[]>([]);
  const [plans, setPlans] = useState<TokenomicsPlanRow[]>([]);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [labelsResponse, plansResponse] = await Promise.all([
        apiFetch<{ results: LabelProposalRow[] }>(
          "/api/preflight/admin/wallet-label-proposals/?status=pending",
        ),
        apiFetch<{ results: TokenomicsPlanRow[] }>(
          "/api/preflight/admin/tokenomics-plans/?status=pending",
        ),
      ]);
      setLabelProposals(labelsResponse.results);
      setPlans(plansResponse.results);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not load moderation queue.");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function moderate(
    kind: "label" | "tokenomics",
    id: string,
    decision: "approve" | "reject",
  ) {
    setError(null);
    setMessage(null);
    const path =
      kind === "label"
        ? `/api/preflight/proposals/${id}/decision/`
        : `/api/preflight/tokenomics/${id}/decision/`;
    try {
      await apiFetch(path, {
        method: "POST",
        body: JSON.stringify({ decision, note: (notes[id] ?? "").trim() }),
      });
      setNotes((current) => ({ ...current, [id]: "" }));
      setMessage(
        kind === "label"
          ? `Wallet label ${decision === "approve" ? "approved and published" : "rejected"}.`
          : `Tokenomics plan ${decision === "approve" ? "approved" : "rejected"}.`,
      );
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Decision failed.");
    }
  }

  return (
    <div className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h3 className="font-medium">Declarations awaiting review</h3>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Approve or reject founder-declared wallet labels and tokenomics plans.
            Approved items are published with a declared-not-verified label.
          </p>
        </div>
        <button type="button" onClick={() => void load()} className="btn btn-secondary btn-sm">
          Refresh queue
        </button>
      </div>

      {message ? (
        <p className="mt-2 text-sm text-emerald-700 dark:text-emerald-300">{message}</p>
      ) : null}
      {error ? (
        <p className="mt-2 text-sm text-rose-700 dark:text-rose-300">{error}</p>
      ) : null}

      <div className="mt-4 space-y-3">
        <h4 className="text-sm font-medium">Wallet label proposals ({labelProposals.length})</h4>
        {labelProposals.length === 0 ? (
          <p className="text-sm text-zinc-500">No pending wallet label proposals.</p>
        ) : null}
        {labelProposals.map((proposal) => (
          <article
            key={proposal.id}
            className="rounded border border-zinc-900/[0.12] dark:border-white/10 p-3 text-sm"
          >
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge value={proposal.status} />
              <Link
                href={`/dashboard/projects/${proposal.project.id}`}
                className="font-medium underline"
              >
                {proposal.project.name}
              </Link>
              <span className="rounded-full bg-zinc-900/[0.07] dark:bg-white/[0.06] px-2 py-0.5 text-xs">
                {proposal.role}
              </span>
            </div>
            <p className="mt-1 break-all font-mono text-xs">{proposal.wallet}</p>
            {proposal.note ? (
              <p className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">{proposal.note}</p>
            ) : null}
            {proposal.evidence_url ? (
              <p className="mt-1 text-xs">
                Evidence:{" "}
                <a
                  href={proposal.evidence_url}
                  target="_blank"
                  rel="noreferrer"
                  className="underline"
                >
                  {proposal.evidence_url}
                </a>
              </p>
            ) : null}
            <p className="mt-1 text-xs text-zinc-500">
              Proposed by {proposal.proposed_by || "unknown"} ·{" "}
              {new Date(proposal.created_at).toLocaleString()}
            </p>
            <DecisionControls
              id={proposal.id}
              value={notes[proposal.id] ?? ""}
              onChange={(value) =>
                setNotes((current) => ({ ...current, [proposal.id]: value }))
              }
              onDecide={(decision) => void moderate("label", proposal.id, decision)}
            />
          </article>
        ))}
      </div>

      <div className="mt-6 space-y-3">
        <h4 className="text-sm font-medium">Tokenomics plans ({plans.length})</h4>
        {plans.length === 0 ? (
          <p className="text-sm text-zinc-500">No pending tokenomics plans.</p>
        ) : null}
        {plans.map((plan) => (
          <article
            key={plan.id}
            className="rounded border border-zinc-900/[0.12] dark:border-white/10 p-3 text-sm"
          >
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge value={plan.status} />
              <Link
                href={`/dashboard/projects/${plan.project.id}`}
                className="font-medium underline"
              >
                {plan.project.name}
              </Link>
              <span className="break-all font-mono text-xs">{plan.mint}</span>
            </div>
            <p className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">
              Supply {plan.total_supply} base units · source{" "}
              {plan.source.replaceAll("_", " ")} · {plan.buckets.length} bucket(s)
            </p>
            <ul className="mt-2 space-y-1 text-xs">
              {plan.buckets.map((bucket, index) => (
                <li key={`${bucket.bucket}-${index}`} className="break-all">
                  <span className="font-medium">{bucket.label || bucket.bucket}</span> ·{" "}
                  {bucket.bucket} · {bucket.amount} base units
                  {bucket.wallet ? ` · ${bucket.wallet}` : ""}
                  {bucket.token_account ? ` · escrow ${bucket.token_account}` : ""}
                  {bucket.vesting
                    ? ` · ${bucket.vesting.cliff_days}d cliff / ${bucket.vesting.duration_days}d`
                    : ""}
                </li>
              ))}
            </ul>
            {plan.notes ? (
              <p className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">{plan.notes}</p>
            ) : null}
            {plan.evidence_url ? (
              <p className="mt-1 text-xs">
                Evidence:{" "}
                <a
                  href={plan.evidence_url}
                  target="_blank"
                  rel="noreferrer"
                  className="underline"
                >
                  {plan.evidence_url}
                </a>
              </p>
            ) : null}
            <p className="mt-1 text-xs text-zinc-500">
              Proposed by {plan.proposed_by || "unknown"} ·{" "}
              {new Date(plan.created_at).toLocaleString()}
            </p>
            <DecisionControls
              id={plan.id}
              value={notes[plan.id] ?? ""}
              onChange={(value) =>
                setNotes((current) => ({ ...current, [plan.id]: value }))
              }
              onDecide={(decision) => void moderate("tokenomics", plan.id, decision)}
            />
          </article>
        ))}
      </div>
    </div>
  );
}

function DecisionControls({
  id,
  value,
  onChange,
  onDecide,
}: {
  id: string;
  value: string;
  onChange: (value: string) => void;
  onDecide: (decision: "approve" | "reject") => void;
}) {
  return (
    <div className="mt-3 flex flex-wrap items-center gap-2">
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Decision note (optional)"
        aria-label={`Decision note for ${id}`}
        className="min-w-64 flex-1 rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
      />
      <button
        type="button"
        onClick={() => onDecide("approve")}
        className="btn btn-primary btn-sm"
      >
        Approve
      </button>
      <button
        type="button"
        onClick={() => onDecide("reject")}
        className="btn btn-secondary btn-sm"
      >
        Reject
      </button>
    </div>
  );
}
