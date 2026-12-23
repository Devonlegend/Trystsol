"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useConnection, useWallet } from "@solana/wallet-adapter-react";

import { Notice } from "@/components/Badges";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { sendIntent, type Intent } from "@/lib/chain";

interface FounderMilestone {
  id: string;
  title: string;
  status: string;
  deadline: string;
  chain_pda: string;
}

interface FounderProject {
  id: string;
  name: string;
  slug: string;
  application_status: string;
  milestones: FounderMilestone[];
}

interface ProjectLaunch {
  id: string;
  name: string;
  symbol: string;
  status: string;
  base_mint: string;
  pool_address: string;
}

function toLamports(value: string): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed <= 0) return 0;
  return Math.round(parsed * 1_000_000_000);
}

function defaultDeadline(): string {
  const date = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000);
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours(),
  )}:${pad(date.getMinutes())}`;
}

export default function CampaignsPage() {
  const { session, user } = useAuth();
  const { connection } = useConnection();
  const { publicKey, wallet } = useWallet();

  const [projects, setProjects] = useState<FounderProject[]>([]);
  const [launches, setLaunches] = useState<ProjectLaunch[]>([]);
  const [launchId, setLaunchId] = useState("");
  const [projectId, setProjectId] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [goal, setGoal] = useState("");
  const [deadline, setDeadline] = useState(defaultDeadline);
  const [selected, setSelected] = useState<Record<string, { checked: boolean; amount: string }>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [createdSlug, setCreatedSlug] = useState<string | null>(null);

  const isFounder = user?.role === "founder" || Boolean(user?.is_admin);
  const canSign = Boolean(publicKey && wallet?.adapter);

  useEffect(() => {
    if (!session) return;
    let cancelled = false;
    apiFetch<{ results: FounderProject[] }>("/api/founders/projects/")
      .then((data) => {
        if (cancelled) return;
        setProjects(data.results);
        setProjectId((current) => current || data.results[0]?.id || "");
      })
      .catch((caught) =>
        setError(caught instanceof Error ? caught.message : "Could not load projects."),
      );
    return () => {
      cancelled = true;
    };
  }, [session]);

  useEffect(() => {
    if (!session || !projectId) {
      setLaunches([]);
      return;
    }
    let cancelled = false;
    apiFetch<{ results: ProjectLaunch[] }>(`/api/projects/${projectId}/launches/`)
      .then((data) => {
        if (cancelled) return;
        setLaunches(data.results.filter((item) => item.status === "confirmed"));
        setLaunchId("");
      })
      .catch(() => {
        if (!cancelled) setLaunches([]);
      });
    return () => {
      cancelled = true;
    };
  }, [session, projectId]);

  const project = projects.find((item) => item.id === projectId) ?? null;
  const milestones = useMemo(
    () => (project ? project.milestones.filter((item) => item.chain_pda) : []),
    [project],
  );
  const chosen = milestones.filter((item) => selected[item.id]?.checked);
  const totalLamports = chosen.reduce(
    (sum, item) => sum + toLamports(selected[item.id]?.amount ?? ""),
    0,
  );
  const goalLamports = toLamports(goal);
  const sumMatches = goalLamports > 0 && totalLamports === goalLamports;

  function updateRow(id: string, patch: Partial<{ checked: boolean; amount: string }>) {
    setSelected((current) => ({
      ...current,
      [id]: {
        checked: current[id]?.checked ?? false,
        amount: current[id]?.amount ?? "",
        ...patch,
      },
    }));
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!project) return;
    setError(null);
    setMessage(null);
    if (chosen.length < 1 || chosen.length > 5) {
      setError("Select between 1 and 5 on-chain milestones.");
      return;
    }
    if (!sumMatches) {
      setError("Tranche amounts must add up to the campaign goal.");
      return;
    }
    if (!canSign) {
      setError("Connect your founder wallet to sign the campaign transaction.");
      return;
    }
    setBusy(true);
    try {
      const data = await apiFetch<{ campaign: { id: string }; intent: Intent }>(
        `/api/projects/${project.id}/campaigns/`,
        {
          method: "POST",
          body: JSON.stringify({
            title,
            description,
            goal_lamports: goalLamports,
            deadline: new Date(deadline).toISOString(),
            launch_id: launchId || null,
            tranches: chosen.map((item) => ({
              milestone_id: item.id,
              amount_lamports: toLamports(selected[item.id]?.amount ?? ""),
            })),
          }),
        },
      );
      await sendIntent(data.intent, wallet!.adapter as any, connection);
      setCreatedSlug(project.slug);
      setMessage("Campaign created and confirmed on Devnet (test SOL only).");
      setTitle("");
      setDescription("");
      setGoal("");
      setSelected({});
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not create the campaign.");
    } finally {
      setBusy(false);
    }
  }

  if (!session) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">Funding campaigns</h1>
        <Notice>Sign in with your founder wallet to create a Devnet sandbox campaign.</Notice>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <header className="space-y-2">
        <p className="text-sm uppercase tracking-widest text-zinc-500">Devnet sandbox</p>
        <h1 className="text-2xl font-semibold">Milestone-gated funding campaigns</h1>
        <p className="max-w-3xl text-sm text-zinc-600 dark:text-zinc-400">
          Pledge-based funding with Devnet test SOL only. Supporters contribute to an
          on-chain vault; keep-what-you-raise means verified milestones release pro-rata
          from the vault as their reviewers approve release on-chain (M-of-N multisig). A
          2% platform fee applies to released tranches. If a milestone is rejected the
          founder can resubmit, supporters can vote (weighted by contribution) to open
          refunds, or an admin can open refunds. No real funds are handled.
        </p>
      </header>

      {error ? <Notice>{error}</Notice> : null}
      {message ? (
        <>
          <Notice>{message}</Notice>
          {createdSlug ? (
            <Link href={`/projects/${createdSlug}`} className="text-sm underline">
              View the funding panel on your project page →
            </Link>
          ) : null}
        </>
      ) : null}

      {!isFounder ? <Notice>Only founder accounts can create campaigns.</Notice> : null}

      <form onSubmit={submit} className="space-y-4 rounded-lg border border-zinc-900/[0.12] dark:border-white/10 p-5">
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm">
            <span className="block text-xs uppercase tracking-wide text-zinc-500">Project</span>
            <select
              value={projectId}
              onChange={(event) => {
                setProjectId(event.target.value);
                setSelected({});
              }}
              className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 bg-transparent px-2 py-1.5 text-sm"
            >
              {projects.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name} · {item.application_status}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="block text-xs uppercase tracking-wide text-zinc-500">Title</span>
            <input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              required
              minLength={2}
              maxLength={200}
              placeholder="Indexer tranche raise"
              className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 bg-transparent px-2 py-1.5 text-sm"
            />
          </label>
          <label className="text-sm sm:col-span-2">
            <span className="block text-xs uppercase tracking-wide text-zinc-500">
              Description
            </span>
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={2}
              placeholder="What the campaign funds and how the milestones map to tranches."
              className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 bg-transparent px-2 py-1.5 text-sm"
            />
          </label>
          <label className="text-sm">
            <span className="block text-xs uppercase tracking-wide text-zinc-500">
              Goal (Devnet SOL)
            </span>
            <input
              type="number"
              min="0"
              step="0.0001"
              value={goal}
              onChange={(event) => setGoal(event.target.value)}
              placeholder="1"
              className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 bg-transparent px-2 py-1.5 text-sm"
            />
          </label>
          <label className="text-sm">
            <span className="block text-xs uppercase tracking-wide text-zinc-500">Deadline</span>
            <input
              type="datetime-local"
              value={deadline}
              onChange={(event) => setDeadline(event.target.value)}
              className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 bg-transparent px-2 py-1.5 text-sm"
            />
          </label>
          <label className="text-sm sm:col-span-2">
            <span className="block text-xs uppercase tracking-wide text-zinc-500">
              Optional Devnet token launch link
            </span>
            <select
              value={launchId}
              onChange={(event) => setLaunchId(event.target.value)}
              className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 bg-transparent px-2 py-1.5 text-sm"
            >
              <option value="">No linked token launch (project funding only)</option>
              {launches.map((launch) => (
                <option key={launch.id} value={launch.id}>
                  {launch.name} ({launch.symbol}) · {launch.base_mint.slice(0, 6)}…
                  {launch.base_mint.slice(-4)}
                </option>
              ))}
            </select>
            <span className="mt-1 block text-xs text-zinc-500">
              Launches come from the Devnet DBC adapter at /launch. Linking is optional
              and only attaches a reference; it does not mint a token.
            </span>
          </label>
        </div>

        <div className="space-y-2">
          <p className="text-xs uppercase tracking-wide text-zinc-500">
            Milestone tranches (on-chain milestones only)
          </p>
          {milestones.length === 0 ? (
            <p className="text-sm text-zinc-600 dark:text-zinc-400">
              No on-chain milestones available for this project yet.
            </p>
          ) : null}
          {milestones.map((item) => (
            <div
              key={item.id}
              className="flex flex-wrap items-center gap-3 rounded border border-zinc-900/[0.12] dark:border-white/10 p-3 text-sm"
            >
              <label className="flex flex-1 items-center gap-2">
                <input
                  type="checkbox"
                  checked={selected[item.id]?.checked ?? false}
                  onChange={(event) => updateRow(item.id, { checked: event.target.checked })}
                />
                <span>
                  <strong>{item.title}</strong>{" "}
                  <span className="text-xs text-zinc-500">
                    {item.status} · deadline {item.deadline} · {item.chain_pda.slice(0, 6)}…
                    {item.chain_pda.slice(-4)}
                  </span>
                </span>
              </label>
              <input
                type="number"
                min="0"
                step="0.0001"
                disabled={!(selected[item.id]?.checked ?? false)}
                value={selected[item.id]?.amount ?? ""}
                onChange={(event) => updateRow(item.id, { amount: event.target.value })}
                placeholder="tranche SOL"
                className="w-36 rounded border border-zinc-900/[0.12] dark:border-white/10 bg-transparent px-2 py-1 text-sm disabled:opacity-40"
              />
            </div>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-zinc-900/[0.08] dark:border-white/[0.06] pt-3 text-sm">
          <span>
            Tranche total:{" "}
            <strong>{(totalLamports / 1_000_000_000).toLocaleString(undefined, { maximumFractionDigits: 4 })} SOL</strong>{" "}
            <span className="text-xs text-zinc-500">
              ({chosen.length} milestone{chosen.length === 1 ? "" : "s"} · goal{" "}
              {(goalLamports / 1_000_000_000).toLocaleString(undefined, { maximumFractionDigits: 4 })} SOL)
            </span>
          </span>
          <button
            type="submit"
            className="btn btn-primary btn-sm"
            disabled={busy || !isFounder || !sumMatches || !canSign}
          >
            {busy ? "Confirming…" : "Create & sign campaign"}
          </button>
        </div>
      </form>
    </div>
  );
}
