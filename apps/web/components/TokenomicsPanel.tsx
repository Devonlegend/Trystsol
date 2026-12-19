"use client";

import { useCallback, useEffect, useState } from "react";

import { apiFetch } from "@/lib/api";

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

interface Plan {
  id: string;
  mint: string;
  total_supply: string;
  source: string;
  buckets: PlanBucket[];
  evidence_url: string;
  notes: string;
  status: "pending" | "approved" | "rejected";
  decided_at: string | null;
  decision_note: string;
}

interface PlanPayload {
  plan: Plan | null;
  pending: Plan[];
  notice: string;
}

interface BucketRow {
  bucket: string;
  label: string;
  wallet: string;
  tokenAccount: string;
  amount: string;
  vesting: boolean;
  start: string;
  cliff: string;
  duration: string;
}

const ROLES = [
  "team",
  "insider",
  "advisor",
  "treasury",
  "liquidity",
  "public_sale",
  "community",
  "ecosystem",
  "other",
];

function emptyRow(): BucketRow {
  return {
    bucket: "team",
    label: "",
    wallet: "",
    tokenAccount: "",
    amount: "",
    vesting: false,
    start: "",
    cliff: "0",
    duration: "365",
  };
}

function rawToHuman(raw: string, decimals: number): string {
  if (!/^\d+$/.test(raw)) return "";
  const padded = raw.padStart(decimals + 1, "0");
  const whole = decimals > 0 ? padded.slice(0, -decimals) : padded;
  const fraction = decimals > 0 ? padded.slice(-decimals).replace(/0+$/, "") : "";
  return fraction ? `${whole}.${fraction}` : whole;
}

function parseHumanToRaw(value: string, decimals: number): bigint | null {
  const cleaned = value.trim().replace(/[,_\s]/g, "");
  if (!/^\d+(\.\d+)?$/.test(cleaned)) return null;
  const [whole, fraction = ""] = cleaned.split(".");
  if (decimals === 0 && fraction) return null;
  if (fraction.length > decimals) return null;
  try {
    const raw = BigInt(whole + fraction.padEnd(decimals, "0"));
    return raw > 0n ? raw : null;
  } catch {
    return null;
  }
}

function percentOf(amount: bigint, supply: bigint | null): string {
  if (!supply || supply <= 0n) return "0%";
  const basisPoints = (amount * 10000n) / supply;
  return `${(Number(basisPoints) / 100).toFixed(2)}%`;
}

export function TokenomicsPanel({
  projectId,
  defaultMint = "",
  defaultSupply = "",
  defaultDecimals = 6,
}: {
  projectId: string;
  defaultMint?: string;
  defaultSupply?: string;
  defaultDecimals?: number;
}) {
  const [data, setData] = useState<PlanPayload | null>(null);
  const [mint, setMint] = useState(defaultMint);
  const [decimals, setDecimals] = useState(defaultDecimals);
  const [supply, setSupply] = useState(
    defaultSupply ? rawToHuman(defaultSupply, defaultDecimals) : "",
  );
  const [source, setSource] = useState("founder_declared");
  const [evidence, setEvidence] = useState("");
  const [notes, setNotes] = useState("");
  const [rows, setRows] = useState<BucketRow[]>([emptyRow()]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(() => {
    apiFetch<PlanPayload>(`/api/preflight/projects/${projectId}/tokenomics/`)
      .then(setData)
      .catch((caught) =>
        setError(
          caught instanceof Error ? caught.message : "Could not load tokenomics.",
        ),
      );
  }, [projectId]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (defaultMint) {
      setMint((current) => current || defaultMint);
    }
  }, [defaultMint]);

  useEffect(() => {
    if (defaultSupply) {
      setSupply(
        (current) => current || rawToHuman(defaultSupply, defaultDecimals),
      );
    }
  }, [defaultSupply, defaultDecimals]);

  function updateRow(index: number, patch: Partial<BucketRow>) {
    setRows((current) =>
      current.map((row, position) =>
        position === index ? { ...row, ...patch } : row,
      ),
    );
  }

  const supplyRaw = supply.trim() ? parseHumanToRaw(supply, decimals) : null;
  const rowRaws = rows.map((row) => parseHumanToRaw(row.amount, decimals));
  const bucketsValid = rowRaws.every((value) => value !== null);
  const bucketTotal = bucketsValid
    ? rowRaws.reduce((total, value) => total + (value as bigint), 0n)
    : null;
  const invalid = supplyRaw === null || !bucketsValid;
  const mismatch = !invalid && supplyRaw !== bucketTotal;

  async function submit() {
    if (invalid || bucketTotal === null || supplyRaw === null) {
      setError("Enter a positive supply and bucket amounts with valid decimals.");
      return;
    }
    setError(null);
    setMessage(null);
    try {
      const buckets = rows.map((row, index) => ({
        bucket: row.bucket,
        label: row.label.trim() || row.bucket.replaceAll("_", " "),
        wallet: row.wallet.trim(),
        token_account: row.tokenAccount.trim(),
        amount: (rowRaws[index] as bigint).toString(),
        vesting: row.vesting
          ? {
              start: row.start,
              cliff_days: Number(row.cliff || 0),
              duration_days: Number(row.duration || 0),
            }
          : null,
      }));
      await apiFetch(`/api/preflight/projects/${projectId}/tokenomics/`, {
        method: "POST",
        body: JSON.stringify({
          mint: mint.trim(),
          total_supply: supplyRaw.toString(),
          source,
          evidence_url: evidence.trim(),
          notes: notes.trim(),
          buckets,
        }),
      });
      setMessage("Plan submitted. It becomes public only after admin approval.");
      load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not submit plan.");
    }
  }

  return (
    <div className="border-t border-zinc-900/[0.12] dark:border-white/10 pt-4">
      <h3 className="font-medium">Tokenomics plan</h3>
      {defaultMint || defaultSupply ? (
        <p className="mt-1 text-xs text-cyan-700 dark:text-cyan-300">
          Mint, supply and decimals are prefilled from the confirmed Devnet launch.
          Buckets, wallets and vesting are still your declarations.
        </p>
      ) : null}
      <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
        Enter token amounts in human units (for example 250,000,000 tokens), not raw
        base units. Team, insider, vesting, treasury and circulating figures only
        exist because you declare them. The pre-flight compares each bucket with the
        observed token balance and checks the declared vesting schedule.
      </p>

      {data?.plan ? (
        <div className="mt-3 rounded border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-3 text-sm">
          <div className="flex flex-wrap justify-between gap-2">
            <span className="font-medium">Approved plan</span>
            <span className="break-all font-mono text-xs">{data.plan.mint}</span>
          </div>
          <p className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">
            Supply {rawToHuman(data.plan.total_supply, decimals) || data.plan.total_supply}{" "}
            tokens · source {data.plan.source.replaceAll("_", " ")}
          </p>
          <ul className="mt-2 space-y-1 text-xs">
            {data.plan.buckets.map((bucket, index) => {
              const raw = /^\d+$/.test(bucket.amount)
                ? BigInt(bucket.amount)
                : null;
              const planSupply = /^\d+$/.test(data.plan!.total_supply)
                ? BigInt(data.plan!.total_supply)
                : null;
              return (
                <li key={`${bucket.wallet}-${index}`}>
                  {bucket.label || bucket.bucket} ·{" "}
                  {rawToHuman(bucket.amount, decimals) || bucket.amount} tokens
                  {raw ? ` (${percentOf(raw, planSupply)})` : ""}
                  {bucket.token_account ? " · escrow" : ""}
                  {bucket.vesting
                    ? ` · ${bucket.vesting.cliff_days}d cliff / ${bucket.vesting.duration_days}d`
                    : ""}
                </li>
              );
            })}
          </ul>
        </div>
      ) : (
        <p className="mt-2 text-sm text-zinc-500">No approved plan yet.</p>
      )}

      {data?.pending.length ? (
        <p className="mt-2 text-xs text-amber-700 dark:text-amber-300">
          Pending review: {data.pending.length} plan
          {data.pending.length === 1 ? "" : "s"}.
        </p>
      ) : null}

      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        <input
          value={mint}
          onChange={(event) => setMint(event.target.value)}
          placeholder="Devnet mint address"
          className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 font-mono text-sm"
        />
        <div className="flex gap-2">
          <input
            value={supply}
            onChange={(event) => setSupply(event.target.value)}
            placeholder="Total supply, e.g. 1000000000"
            className="min-w-0 flex-1 rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 text-sm"
          />
          <label className="flex items-center gap-1 text-xs text-zinc-600 dark:text-zinc-400">
            Decimals
            <input
              type="number"
              min={0}
              max={18}
              value={decimals}
              onChange={(event) => setDecimals(Number(event.target.value))}
              className="w-16 rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-2 text-sm"
            />
          </label>
        </div>
        <select
          value={source}
          onChange={(event) => setSource(event.target.value)}
          className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-2 text-sm"
        >
          <option value="founder_declared">Founder declaration</option>
          <option value="provider_config">Provider config (supplied)</option>
          <option value="other">Other</option>
        </select>
        <input
          value={evidence}
          onChange={(event) => setEvidence(event.target.value)}
          placeholder="Evidence URL (optional)"
          className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 text-sm"
        />
      </div>
      <p className="mt-1 text-xs text-zinc-500">
        Supply is displayed in tokens; the API receives raw base units using the
        decimals above.
      </p>

      <div className="mt-3 space-y-2">
        {rows.map((row, index) => (
          <div
            key={index}
            className="grid gap-2 rounded border border-zinc-900/[0.12] dark:border-white/10 p-2 sm:grid-cols-7"
          >
            <select
              value={row.bucket}
              onChange={(event) => updateRow(index, { bucket: event.target.value })}
              className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-sm"
            >
              {ROLES.map((role) => (
                <option key={role} value={role}>
                  {role.replaceAll("_", " ")}
                </option>
              ))}
            </select>
            <input
              value={row.label}
              onChange={(event) => updateRow(index, { label: event.target.value })}
              placeholder="Label"
              className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-sm"
            />
            <input
              value={row.wallet}
              onChange={(event) => updateRow(index, { wallet: event.target.value })}
              placeholder="Beneficiary wallet (optional)"
              className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 font-mono text-xs"
            />
            <input
              value={row.tokenAccount}
              onChange={(event) =>
                updateRow(index, { tokenAccount: event.target.value })
              }
              placeholder="Escrow token account (optional)"
              className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 font-mono text-xs"
            />
            <div>
              <input
                value={row.amount}
                onChange={(event) => updateRow(index, { amount: event.target.value })}
                placeholder="Tokens, e.g. 250000000"
                className="w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
              />
              <span className="mt-0.5 block text-[10px] text-zinc-500">
                {rowRaws[index] !== null
                  ? percentOf(rowRaws[index] as bigint, supplyRaw)
                  : "enter an amount"}
              </span>
            </div>
            <label className="flex items-center gap-1 text-xs">
              <input
                type="checkbox"
                checked={row.vesting}
                onChange={(event) =>
                  updateRow(index, { vesting: event.target.checked })
                }
              />
              Vesting
            </label>
            <button
              type="button"
              onClick={() =>
                setRows((current) => current.filter((_, i) => i !== index))
              }
              disabled={rows.length <= 1}
              className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs disabled:opacity-40"
            >
              Remove
            </button>
            {row.vesting ? (
              <div className="grid grid-cols-3 gap-2 sm:col-span-7">
                <input
                  value={row.start}
                  onChange={(event) =>
                    updateRow(index, { start: event.target.value })
                  }
                  placeholder="Start (YYYY-MM-DD)"
                  className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
                />
                <input
                  value={row.cliff}
                  onChange={(event) =>
                    updateRow(index, { cliff: event.target.value })
                  }
                  placeholder="Cliff days"
                  className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
                />
                <input
                  value={row.duration}
                  onChange={(event) =>
                    updateRow(index, { duration: event.target.value })
                  }
                  placeholder="Duration days"
                  className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
                />
              </div>
            ) : null}
          </div>
        ))}
      </div>

      <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-zinc-600 dark:text-zinc-400">
        <button
          type="button"
          onClick={() => setRows((current) => [...current, emptyRow()])}
          className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1"
        >
          Add bucket
        </button>
        <span>
          Bucket total:{" "}
          {bucketTotal !== null
            ? `${rawToHuman(bucketTotal.toString(), decimals)} tokens`
            : "invalid"}
          {bucketTotal !== null && supplyRaw
            ? ` (${percentOf(bucketTotal, supplyRaw)})`
            : ""}
          {mismatch ? ` — does not match total supply` : ""}
          {!invalid && !mismatch ? " — matches total supply" : ""}
        </span>
      </div>

      <textarea
        value={notes}
        onChange={(event) => setNotes(event.target.value)}
        rows={2}
        placeholder="Notes (optional)"
        className="mt-2 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 text-sm"
      />

      <button
        type="button"
        onClick={() => void submit()}
        disabled={invalid || mismatch}
        className="mt-2 btn btn-primary disabled:opacity-50"
      >
        Submit plan for review
      </button>

      {message ? <p className="mt-2 text-sm text-emerald-700 dark:text-emerald-300">{message}</p> : null}
      {error ? <p className="mt-2 text-sm text-rose-700 dark:text-rose-300">{error}</p> : null}
      {data?.notice ? (
        <p className="mt-2 text-xs text-zinc-500">{data.notice}</p>
      ) : null}
    </div>
  );
}
