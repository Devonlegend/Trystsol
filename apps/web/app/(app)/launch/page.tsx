"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Keypair, Transaction } from "@solana/web3.js";
import { useWallet } from "@solana/wallet-adapter-react";

import { Notice, StatusBadge } from "@/components/Badges";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface ProjectLite {
  id: string;
  name: string;
  slug: string;
  application_status: string;
}

interface LaunchSummary {
  id: string;
  project_id: string;
  provider: string;
  cluster: string;
  status: string;
  name: string;
  symbol: string;
  uri: string;
  description: string;
  creator_wallet: string;
  base_mint: string;
  config_address: string;
  pool_address: string;
  unsigned_transaction: string;
  blockhash: string;
  last_valid_block_height: number | null;
  required_signers: string[];
  signatures: string[];
  provider_payload: Record<string, unknown>;
  error: string;
  created_at: string;
  updated_at: string;
}

const EMPTY_FORM = {
  name: "",
  symbol: "",
  description: "",
  config_address: "",
};

function base64ToBytes(value: string): Uint8Array {
  const binary = atob(value);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return bytes;
}

function bytesToBase64(bytes: Uint8Array): string {
  let binary = "";
  const chunk = 0x8000;
  for (let index = 0; index < bytes.length; index += chunk) {
    binary += String.fromCharCode(...bytes.subarray(index, index + chunk));
  }
  return btoa(binary);
}

function shortAddress(value: string): string {
  if (!value) return "N/A";
  return `${value.slice(0, 4)}…${value.slice(-4)}`;
}

export default function LaunchPage() {
  const { session, user } = useAuth();
  const { publicKey, signTransaction } = useWallet();

  const [projects, setProjects] = useState<ProjectLite[]>([]);
  const [projectId, setProjectId] = useState("");
  const [launches, setLaunches] = useState<LaunchSummary[]>([]);
  const [active, setActive] = useState<LaunchSummary | null>(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [mintKeypair, setMintKeypair] = useState<Keypair | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const isFounder = user?.role === "founder" || Boolean(user?.is_admin);

  useEffect(() => {
    setMintKeypair(Keypair.generate());
  }, []);

  const loadLaunches = useCallback(async (nextProjectId: string) => {
    if (!nextProjectId) {
      setLaunches([]);
      return;
    }
    const data = await apiFetch<{ results: LaunchSummary[] }>(
      `/api/projects/${nextProjectId}/launches/`,
    );
    setLaunches(data.results);
    setActive((current) => {
      if (!current) return data.results[0] ?? null;
      return (
        data.results.find((launch) => launch.id === current.id) ??
        data.results[0] ??
        null
      );
    });
  }, []);

  useEffect(() => {
    if (!session) return;
    let cancelled = false;
    apiFetch<{ results: ProjectLite[] }>("/api/founders/projects/")
      .then((data) => {
        if (cancelled) return;
        setProjects(data.results);
        setProjectId((current) => current || data.results[0]?.id || "");
      })
      .catch((caught) => {
        if (!cancelled) {
          setError(caught instanceof Error ? caught.message : "Could not load projects.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  useEffect(() => {
    if (!projectId) return;
    void loadLaunches(projectId).catch((caught) =>
      setError(caught instanceof Error ? caught.message : "Could not load launches."),
    );
  }, [projectId, loadLaunches]);

  function regenerateMint() {
    setMintKeypair(Keypair.generate());
    setError(null);
    setMessage("A new base mint keypair was generated in this tab.");
  }

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await action();
      if (projectId) await loadLaunches(projectId);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The action failed.");
    } finally {
      setBusy(false);
    }
  }

  async function createAndBuild(event: React.FormEvent) {
    event.preventDefault();
    if (!projectId) {
      setError("Choose a project first.");
      return;
    }
    if (!mintKeypair) {
      setError("A base mint keypair is not ready yet. Try again in a moment.");
      return;
    }
    await run(async () => {
      const created = await apiFetch<LaunchSummary>(
        `/api/projects/${projectId}/launches/`,
        {
          method: "POST",
          body: JSON.stringify({
            ...form,
            base_mint: mintKeypair.publicKey.toBase58(),
          }),
        },
      );
      setActive(created);
      const built = await apiFetch<LaunchSummary>(
        `/api/launches/${created.id}/build/`,
        { method: "POST", body: "{}" },
      );
      setActive(built);
      setForm(EMPTY_FORM);
      setMessage(
        "Transaction built. Sign it with your wallet and the base mint keypair before reloading.",
      );
    });
  }

  async function buildActive() {
    if (!active) return;
    await run(async () => {
      const built = await apiFetch<LaunchSummary>(
        `/api/launches/${active.id}/build/`,
        { method: "POST", body: "{}" },
      );
      setActive(built);
      setMessage(
        "Transaction built. Sign it with your wallet and the base mint keypair before reloading.",
      );
    });
  }

  async function signAndSubmit() {
    if (!active) return;
    if (!signTransaction || !publicKey) {
      setError("Connect the founder wallet before signing.");
      return;
    }
    if (publicKey.toBase58() !== active.creator_wallet) {
      setError("Connect the project founder wallet that created this launch.");
      return;
    }
    if (!mintKeypair || mintKeypair.publicKey.toBase58() !== active.base_mint) {
      setError(
        "The base mint keypair for this launch is not in this tab. Reloading " +
          "loses it; rebuild the launch to generate a new mint.",
      );
      return;
    }
    await run(async () => {
      const transaction = Transaction.from(base64ToBytes(active.unsigned_transaction));
      const signed = (await signTransaction(transaction)) as Transaction;
      signed.partialSign(mintKeypair);
      const encoded = bytesToBase64(new Uint8Array(signed.serialize()));
      const submitted = await apiFetch<LaunchSummary>(
        `/api/launches/${active.id}/submit/`,
        {
          method: "POST",
          body: JSON.stringify({ signed_transactions: [encoded] }),
        },
      );
      setActive(submitted);
      setMintKeypair(Keypair.generate());
      setMessage(
        "Launch submitted and confirmed on Devnet. A new mint keypair is ready " +
          "for the next launch.",
      );
    });
  }

  async function refreshStatus() {
    if (!active) return;
    await run(async () => {
      const refreshed = await apiFetch<LaunchSummary>(
        `/api/launches/${active.id}/status/`,
      );
      setActive(refreshed);
      setMessage("Launch status refreshed.");
    });
  }

  if (!session) {
    return (
      <div className="mx-auto max-w-2xl space-y-4">
        <h1 className="text-3xl font-semibold tracking-tight">Launch a token</h1>
        <Notice>Sign in with a wallet to use the launch adapter.</Notice>
        <Link href="/login" className="inline-block underline">
          Go to sign-in
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Launch a token</h1>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-zinc-600 dark:text-zinc-400">
          Devnet pilot for the provider-neutral launch adapter. The server builds an
          unsigned Meteora DBC transaction; you sign it in your wallet and with a
          client-side base mint keypair. No key is sent to the server.
        </p>
      </div>

      <Notice>
        Devnet only. This does not close Gate S or enable a mainnet launch. The DBC
        pool config must already exist and allow new pools. See{" "}
        <Link href="/preflight" className="underline">
          pre-flight
        </Link>{" "}
        for token inspection.
      </Notice>

      {!isFounder ? (
        <Notice>Only a founder or administrator can create a launch.</Notice>
      ) : null}

      {error ? (
        <div className="rounded-md border border-rose-600/[0.4] bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:text-rose-300">
          {error}
        </div>
      ) : null}
      {message ? (
        <div className="rounded-md border border-emerald-600/[0.4] bg-emerald-500/10 px-4 py-3 text-sm text-emerald-700 dark:border-emerald-500/30 dark:text-emerald-300">
          {message}
        </div>
      ) : null}

      {isFounder ? (
        <section className="grid gap-6 lg:grid-cols-[1.15fr_0.85fr]">
          <form
            onSubmit={createAndBuild}
            className="space-y-3 rounded-lg border border-zinc-900/[0.12] bg-zinc-900/[0.04] p-5 dark:border-white/10 dark:bg-white/[0.03]"
          >
            <h2 className="font-medium">New launch</h2>
            <label className="block text-sm">
              Project
              <select
                value={projectId}
                onChange={(event) => {
                  setProjectId(event.target.value);
                  setActive(null);
                }}
                className="mt-1 w-full rounded border border-zinc-900/[0.12] px-3 py-2 dark:border-white/10"
              >
                <option value="">Choose a project…</option>
                {projects.map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.name} ({project.application_status})
                  </option>
                ))}
              </select>
            </label>
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-sm">
                Token name
                <input
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value })}
                  required
                  minLength={2}
                  maxLength={64}
                  className="mt-1 w-full rounded border border-zinc-900/[0.12] px-3 py-2 dark:border-white/10"
                />
              </label>
              <label className="block text-sm">
                Symbol
                <input
                  value={form.symbol}
                  onChange={(event) =>
                    setForm({ ...form, symbol: event.target.value.toUpperCase() })
                  }
                  required
                  minLength={1}
                  maxLength={16}
                  placeholder="ORBIT"
                  className="mt-1 w-full rounded border border-zinc-900/[0.12] px-3 py-2 dark:border-white/10"
                />
              </label>
            </div>
            <label className="block text-sm">
              Description (optional)
              <textarea
                value={form.description}
                onChange={(event) =>
                  setForm({ ...form, description: event.target.value })
                }
                rows={2}
                placeholder="What is this token for? Shown in wallets that read token metadata."
                className="mt-1 w-full rounded border border-zinc-900/[0.12] px-3 py-2 dark:border-white/10"
              />
              <span className="mt-1 block text-xs text-zinc-500">
                Token metadata is generated automatically from the name, symbol and
                description, so no URL is needed.
              </span>
            </label>
            <label className="block text-sm">
              Pool config address (optional)
              <input
                value={form.config_address}
                onChange={(event) =>
                  setForm({ ...form, config_address: event.target.value.trim() })
                }
                placeholder="Leave blank to use the server's Devnet DBC pool config"
                className="mt-1 w-full rounded border border-zinc-900/[0.12] px-3 py-2 font-mono text-xs dark:border-white/10"
              />
              <span className="mt-1 block text-xs text-zinc-500">
                Advanced. Only set this if you need a different Meteora DBC config
                that permits new pools on Devnet.
              </span>
            </label>

            <div className="rounded border border-zinc-900/[0.12] p-3 text-sm dark:border-white/10">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-medium">Base mint keypair</span>
                <button
                  type="button"
                  onClick={regenerateMint}
                  className="btn btn-secondary btn-sm"
                >
                  Regenerate
                </button>
              </div>
              <p className="mt-1 break-all font-mono text-xs text-zinc-600 dark:text-zinc-400">
                {mintKeypair?.publicKey.toBase58() ?? "generating…"}
              </p>
              <p className="mt-2 text-xs text-amber-700 dark:text-amber-300">
                This keypair lives only in this browser tab. Do not reload before
                signing. The server only receives the public key.
              </p>
            </div>

            <button className="btn btn-primary" type="submit" disabled={busy || !mintKeypair}>
              {busy ? "Working…" : "Create and build transaction"}
            </button>
          </form>

          <section className="space-y-4">
            {active ? (
              <div className="rounded-lg border border-zinc-900/[0.12] bg-zinc-900/[0.04] p-5 dark:border-white/10 dark:bg-white/[0.03]">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="font-medium">
                      {active.name} · {active.symbol}
                    </h2>
                    <p className="text-xs text-zinc-500">
                      {active.provider} · {active.cluster}
                    </p>
                  </div>
                  <StatusBadge value={active.status} />
                </div>
                <dl className="mt-3 grid gap-2 text-xs sm:grid-cols-2">
                  <div>
                    <dt className="text-zinc-500">Base mint</dt>
                    <dd className="break-all font-mono">{shortAddress(active.base_mint)}</dd>
                  </div>
                  <div>
                    <dt className="text-zinc-500">Pool</dt>
                    <dd className="break-all font-mono">{shortAddress(active.pool_address)}</dd>
                  </div>
                  <div>
                    <dt className="text-zinc-500">Config</dt>
                    <dd className="break-all font-mono">
                      {shortAddress(active.config_address)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-zinc-500">Required signers</dt>
                    <dd className="break-all font-mono">
                      {active.required_signers.length || "N/A"}
                    </dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-zinc-500">Token metadata</dt>
                    <dd className="break-all">
                      <a
                        href={active.uri}
                        target="_blank"
                        rel="noreferrer"
                        className="font-mono text-xs underline"
                      >
                        {active.uri}
                      </a>
                    </dd>
                  </div>
                </dl>
                {active.error ? (
                  <p className="mt-3 rounded border border-rose-600/30 bg-rose-500/10 px-2 py-1 text-xs text-rose-700 dark:text-rose-300">
                    {active.error}
                  </p>
                ) : null}
                {active.status === "draft" || active.status === "failed" ? (
                  <button
                    type="button"
                    onClick={() => void buildActive()}
                    disabled={busy}
                    className="btn btn-primary mt-4"
                  >
                    {busy ? "Building…" : "Build transaction"}
                  </button>
                ) : null}
                {active.status === "awaiting_signature" ? (
                  <button
                    type="button"
                    onClick={() => void signAndSubmit()}
                    disabled={busy}
                    className="btn btn-primary mt-4"
                  >
                    {busy ? "Signing…" : "Sign with wallet + mint keypair"}
                  </button>
                ) : null}
                {active.status === "confirmed" ? (
                  <div className="mt-4 flex flex-wrap gap-2">
                    <Link
                      href={`/dashboard/projects/${active.project_id}`}
                      className="btn btn-primary btn-sm"
                    >
                      Project tokenomics & pre-flight
                    </Link>
                    {active.pool_address ? (
                      <a
                        href={`https://explorer.solana.com/address/${active.pool_address}?cluster=devnet`}
                        target="_blank"
                        rel="noreferrer"
                        className="btn btn-secondary btn-sm"
                      >
                        View pool on Explorer
                      </a>
                    ) : null}
                    {active.signatures[0] ? (
                      <a
                        href={`https://explorer.solana.com/tx/${active.signatures[0]}?cluster=devnet`}
                        target="_blank"
                        rel="noreferrer"
                        className="btn btn-secondary btn-sm"
                      >
                        View transaction
                      </a>
                    ) : null}
                  </div>
                ) : null}
                <button
                  type="button"
                  onClick={() => void refreshStatus()}
                  disabled={busy}
                  className="btn btn-secondary btn-sm mt-3"
                >
                  Refresh status
                </button>
              </div>
            ) : (
              <Notice>
                Create a launch to see the unsigned transaction and signing status.
              </Notice>
            )}

            <div className="rounded-lg border border-zinc-900/[0.12] bg-zinc-900/[0.04] p-5 dark:border-white/10 dark:bg-white/[0.03]">
              <h2 className="font-medium">Project launches</h2>
              {launches.length === 0 ? (
                <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
                  No launches for this project yet.
                </p>
              ) : (
                <ul className="mt-2 space-y-2 text-sm">
                  {launches.map((launch) => (
                    <li key={launch.id}>
                      <button
                        type="button"
                        onClick={() => setActive(launch)}
                        className="flex w-full flex-wrap items-center justify-between gap-2 rounded border border-zinc-900/[0.12] px-3 py-2 text-left dark:border-white/10"
                      >
                        <span>
                          {launch.name} · {launch.symbol}
                          <span className="ml-2 text-xs text-zinc-500">
                            {shortAddress(launch.base_mint)}
                          </span>
                        </span>
                        <StatusBadge value={launch.status} />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        </section>
      ) : null}
    </div>
  );
}
