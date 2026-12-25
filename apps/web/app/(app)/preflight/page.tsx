"use client";

import { useEffect, useRef, useState } from "react";

import {
  PreflightReport as ReportView,
  type PreflightReport,
} from "@/components/PreflightReport";
import { Notice } from "@/components/Badges";
import { apiFetch } from "@/lib/api";

type AddressMode = "mint" | "wallet";
type Chain = "devnet" | "mainnet";

export default function PreflightPage() {
  const [chain, setChain] = useState<Chain>("devnet");
  const [mode, setMode] = useState<AddressMode>("mint");
  const [autoSubject, setAutoSubject] = useState(false);
  const [address, setAddress] = useState("");
  const [project, setProject] = useState("");
  const [transaction, setTransaction] = useState("");
  const [report, setReport] = useState<PreflightReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const autoRan = useRef(false);

  async function submitPreflight({
    chain: runChain,
    mode: runMode,
    address: runAddress,
    auto,
    project: runProject,
    transaction: runTransaction,
  }: {
    chain: Chain;
    mode: AddressMode;
    address: string;
    auto: boolean;
    project: string;
    transaction: string;
  }) {
    setError(null);
    const trimmed = runAddress.trim();
    const trimmedTransaction = runTransaction.trim();
    if (!trimmed && !trimmedTransaction) {
      setError("Paste a Solana mint or wallet address (or an unsigned transaction).");
      return;
    }
    setLoading(true);
    try {
      const body: Record<string, string> = { chain: runChain };
      if (trimmed) {
        if (auto) body.address = trimmed;
        else body[runMode] = trimmed;
      }
      if (runProject.trim()) body.project = runProject.trim();
      if (trimmedTransaction) body.transaction = trimmedTransaction;
      const result = await apiFetch<PreflightReport>("/api/preflight/", {
        method: "POST",
        body: JSON.stringify(body),
      });
      setReport(result);
    } catch (caught) {
      setReport(null);
      setError(caught instanceof Error ? caught.message : "Pre-flight failed.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const requestedChain = params.get("chain");
    const runChain: Chain =
      requestedChain === "mainnet" || requestedChain === "devnet"
        ? requestedChain
        : "devnet";
    setChain(runChain);

    const addressParam = params.get("address") ?? "";
    const mint = params.get("mint") ?? "";
    const wallet = params.get("wallet") ?? "";
    const projectParam = params.get("project") ?? "";
    const transactionParam = params.get("transaction") ?? "";

    let runAddress = "";
    let runMode: AddressMode = "mint";
    let runAuto = false;
    if (addressParam) {
      setAutoSubject(true);
      runAddress = addressParam;
      runAuto = true;
    } else if (mint) {
      setMode("mint");
      runMode = "mint";
      runAddress = mint;
    } else if (wallet) {
      setMode("wallet");
      runMode = "wallet";
      runAddress = wallet;
    }
    if (runAddress) setAddress(runAddress);
    if (projectParam) setProject(projectParam);
    if (transactionParam) setTransaction(transactionParam);

    if (
      !autoRan.current &&
      (runAddress || projectParam || transactionParam)
    ) {
      autoRan.current = true;
      void submitPreflight({
        chain: runChain,
        mode: runMode,
        address: runAddress,
        auto: runAuto,
        project: projectParam,
        transaction: transactionParam,
      });
    }
    // Run once on mount from URL parameters.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function run(event: React.FormEvent) {
    event.preventDefault();
    await submitPreflight({
      chain,
      mode,
      address,
      auto: autoSubject,
      project,
      transaction,
    });
  }

  return (
    <div className="space-y-8">
      <header className="space-y-2">
        <p className="text-sm uppercase tracking-widest text-zinc-500">
          Launch pre-flight · Solana
        </p>
        <h1 className="text-2xl font-semibold">Check before you interact</h1>
        <p className="max-w-3xl text-sm text-zinc-600 dark:text-zinc-400">
          Paste a token mint or wallet address (Devnet or Mainnet) to see sourced
          facts: authorities, Token-2022 extensions, holder concentration, Mainnet
          market liquidity, declared labels and tokenomics. Every check shows its
          source and fetch time. There
          is no score, ranking or verdict, and TrystSol never signs or submits
          anything.
        </p>
      </header>

      <form
        className="space-y-4 rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5"
        onSubmit={(event) => void run(event)}
      >
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex gap-1 rounded-md border border-zinc-900/[0.12] dark:border-white/10 p-1 text-sm">
            {(["devnet", "mainnet"] as const).map((value) => (
              <button
                key={value}
                type="button"
                onClick={() => setChain(value)}
                className={`rounded px-3 py-1 font-medium capitalize transition ${
                  chain === value
                    ? "bg-cyan-500/15 text-cyan-900 dark:text-cyan-100"
                    : "text-zinc-600 dark:text-zinc-400"
                }`}
              >
                {value}
              </button>
            ))}
          </div>
          <div className="flex gap-1 rounded-md border border-zinc-900/[0.12] dark:border-white/10 p-1 text-sm">
            {(["mint", "wallet"] as const).map((value) => (
              <button
                key={value}
                type="button"
                onClick={() => {
                  setMode(value);
                  setAutoSubject(false);
                }}
                className={`rounded px-3 py-1 font-medium transition ${
                  !autoSubject && mode === value
                    ? "bg-cyan-500/15 text-cyan-900 dark:text-cyan-100"
                    : "text-zinc-600 dark:text-zinc-400"
                }`}
              >
                {value === "mint" ? "Token mint" : "Wallet"}
              </button>
            ))}
          </div>
        </div>

        <label className="block text-sm">
          <span className="font-medium">
            {autoSubject
              ? "Mint or wallet address"
              : mode === "mint"
                ? "Token mint address"
                : "Wallet address"}
          </span>
          <input
            value={address}
            onChange={(event) => setAddress(event.target.value)}
            placeholder={
              autoSubject
                ? `Paste a ${chain === "mainnet" ? "Mainnet" : "Devnet"} mint or wallet address`
                : mode === "mint"
                  ? `Paste a ${chain === "mainnet" ? "Mainnet" : "Devnet"} mint address`
                  : `Paste a ${chain === "mainnet" ? "Mainnet" : "Devnet"} wallet address`
            }
            className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-3 font-mono text-sm"
          />
        </label>

        <div className="flex flex-wrap items-center gap-3">
          <button type="submit" disabled={loading} className="btn btn-primary">
            {loading ? "Running pre-flight…" : "Run pre-flight"}
          </button>
          <span className="text-xs text-zinc-500">
            Read-only {chain === "mainnet" ? "Mainnet" : "Devnet"} facts. Nothing is
            signed or sent.
          </span>
        </div>

        <details className="rounded border border-zinc-900/[0.12] dark:border-white/10 p-3 text-sm">
          <summary className="cursor-pointer text-xs font-medium text-zinc-600 dark:text-zinc-400">
            Advanced options
          </summary>
          <div className="mt-3 grid gap-3">
            <label className="block text-sm">
              <span className="font-medium">Project slug (optional)</span>
              <span className="mt-1 block text-xs text-zinc-500">
                Includes that project&apos;s approved declared wallet labels and
                tokenomics plan.
              </span>
              <input
                value={project}
                onChange={(event) => setProject(event.target.value)}
                placeholder="orbit-tools"
                className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 text-sm"
              />
            </label>
            <label className="block text-sm">
              <span className="font-medium">Unsigned transaction (optional)</span>
              <span className="mt-1 block text-xs text-zinc-500">
                Base64 transaction. It is decoded to list programs and instructions;
                it is never signed or sent.
              </span>
              <textarea
                value={transaction}
                onChange={(event) => setTransaction(event.target.value)}
                rows={3}
                placeholder="AQABAg..."
                className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 font-mono text-xs"
              />
            </label>
          </div>
        </details>
      </form>

      {error ? <Notice>{error}</Notice> : null}
      {report ? <ReportView report={report} /> : null}
    </div>
  );
}
