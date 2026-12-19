"use client";

import { useCallback, useEffect, useState } from "react";

import { apiFetch } from "@/lib/api";

interface PublishedLabel {
  id: string;
  wallet: string;
  role: string;
  evidence_url: string;
  note: string;
  declared_by: string | null;
  created_at: string;
}

interface Proposal {
  id: string;
  wallet: string;
  role: string;
  status: "pending" | "approved" | "rejected";
  note: string;
  decided_at: string | null;
  decision_note: string;
  created_at: string;
}

interface LabelsPayload {
  labels: PublishedLabel[];
  proposals: Proposal[];
  notice: string;
}

const ROLES = ["team", "insider", "treasury", "vesting", "liquidity", "other"];

export function WalletLabelsPanel({ projectId }: { projectId: string }) {
  const [data, setData] = useState<LabelsPayload | null>(null);
  const [wallet, setWallet] = useState("");
  const [role, setRole] = useState("team");
  const [evidence, setEvidence] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(() => {
    apiFetch<LabelsPayload>(`/api/preflight/projects/${projectId}/wallet-labels/`)
      .then(setData)
      .catch((caught) =>
        setError(caught instanceof Error ? caught.message : "Could not load labels."),
      );
  }, [projectId]);

  useEffect(() => {
    load();
  }, [load]);

  async function propose() {
    setError(null);
    setMessage(null);
    try {
      await apiFetch(`/api/preflight/projects/${projectId}/wallet-labels/`, {
        method: "POST",
        body: JSON.stringify({
          wallet: wallet.trim(),
          role,
          evidence_url: evidence.trim(),
          note: note.trim(),
        }),
      });
      setWallet("");
      setEvidence("");
      setNote("");
      setMessage("Proposal submitted. It becomes public only after admin approval.");
      load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not propose label.");
    }
  }

  return (
    <div className="border-t border-zinc-900/[0.12] dark:border-white/10 pt-4">
      <h3 className="font-medium">Declared wallet labels</h3>
      <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
        Team, insider, treasury, vesting and liquidity wallets are declarations.
        TrystSol does not verify ownership. A proposal is published only after
        admin approval.
      </p>

      {data?.labels.length ? (
        <ul className="mt-2 space-y-1 text-sm">
          {data.labels.map((label) => (
            <li key={label.id} className="break-all">
              <span className="font-mono">{label.wallet}</span> —{" "}
              <span className="font-medium">{label.role}</span>
              {label.note ? ` · ${label.note}` : ""}
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-2 text-sm text-zinc-500">No published labels yet.</p>
      )}

      {data?.proposals.some((proposal) => proposal.status === "pending") ? (
        <ul className="mt-2 space-y-1 text-xs text-zinc-600 dark:text-zinc-400">
          {data.proposals
            .filter((proposal) => proposal.status === "pending")
            .map((proposal) => (
              <li key={proposal.id} className="break-all">
                Pending: <span className="font-mono">{proposal.wallet}</span> —{" "}
                {proposal.role}
              </li>
            ))}
        </ul>
      ) : null}

      <form
        className="mt-3 flex flex-wrap gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          void propose();
        }}
      >
        <input
          value={wallet}
          onChange={(event) => setWallet(event.target.value)}
          placeholder="Wallet address"
          className="min-w-72 flex-1 rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 font-mono text-sm"
        />
        <select
          value={role}
          onChange={(event) => setRole(event.target.value)}
          className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-2 text-sm"
        >
          {ROLES.map((value) => (
            <option key={value} value={value}>
              {value}
            </option>
          ))}
        </select>
        <input
          value={evidence}
          onChange={(event) => setEvidence(event.target.value)}
          placeholder="Evidence URL (optional)"
          className="min-w-64 flex-1 rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 text-sm"
        />
        <input
          value={note}
          onChange={(event) => setNote(event.target.value)}
          placeholder="Note (optional)"
          className="min-w-64 flex-1 rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 text-sm"
        />
        <button
          className="btn btn-primary"
          type="submit"
        >
          Propose label
        </button>
      </form>

      {message ? <p className="mt-2 text-sm text-emerald-700 dark:text-emerald-300">{message}</p> : null}
      {error ? <p className="mt-2 text-sm text-rose-700 dark:text-rose-300">{error}</p> : null}
      {data?.notice ? (
        <p className="mt-2 text-xs text-zinc-500">{data.notice}</p>
      ) : null}
    </div>
  );
}
