import { TokenLinks } from "@/components/TokenLinks";

export type CheckStatus =
  | "no_issue_observed"
  | "attention"
  | "unknown"
  | "not_applicable";

export interface PreflightCheck {
  id: string;
  label: string;
  status: CheckStatus;
  observed: unknown;
  source: string;
  source_url: string;
  caveat: string;
  fetched_at: string;
}

export interface PreflightSection {
  id: string;
  title: string;
  checks: PreflightCheck[];
}

export interface DeclaredLabel {
  id: string;
  wallet: string;
  role: string;
  evidence_url: string;
  note: string;
  declared_by: string | null;
  created_at: string;
}

export interface TokenomicsBucket {
  index: number;
  bucket: string;
  label: string;
  wallet: string | null;
  token_account: string | null;
  owner: string | null;
  declared_amount: string;
  observed_amount: string | null;
  observed_pct: number | null;
  status: string;
  vested: string | null;
  unvested: string | null;
  escrow_backed: boolean | null;
  allocation_total: string | null;
  vesting_source: string | null;
  recipient_matches: boolean | null;
  escrow: {
    program: string;
    kind: string;
    account: string;
    decoded: boolean;
    recipient?: string;
    total?: string;
    unlocked?: string;
    unvested?: string;
    cancelled?: boolean;
    source_url?: string;
  } | null;
  vesting: {
    start: string;
    cliff_days: number;
    duration_days: number;
  } | null;
}

export interface DeclaredTokenomics {
  plan: {
    id: string;
    mint: string;
    total_supply: string;
    source: string;
    evidence_url: string;
    notes: string;
    proposed_by: string | null;
    decided_by: string | null;
    decided_at: string | null;
  };
  verification: {
    mint: string;
    declared_total_supply: string;
    onchain_supply: string | null;
    supply_source: string;
    declared_total: string;
    coverage_pct: number;
    unaccounted: string;
    buckets: TokenomicsBucket[];
    aggregates: {
      insider_amount: string;
      insider_pct: number;
      treasury_observed: string;
      locked: string;
      circulating: string;
      circulating_complete: boolean;
      circulating_reasons: string[];
    };
  };
}

export interface PreflightReport {
  chain: string;
  generated_at: string;
  subject: {
    mint: string | null;
    wallet: string | null;
    address?: string | null;
    address_kind?: string | null;
    transaction_provided: boolean;
    transaction_bytes: number;
  };
  sections: PreflightSection[];
  status_counts: Record<CheckStatus, number>;
  declared_labels: DeclaredLabel[];
  declared_tokenomics?: DeclaredTokenomics | null;
  notices: string[];
}

const STATUS_STYLES: Record<
  CheckStatus,
  { label: string; className: string }
> = {
  no_issue_observed: {
    label: "No issue observed",
    className: "border-emerald-600/[0.35] dark:border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  },
  attention: {
    label: "Needs attention",
    className: "border-amber-600/[0.4] dark:border-amber-500/30 bg-amber-500/10 text-amber-800 dark:text-amber-200",
  },
  unknown: {
    label: "Unknown",
    className: "border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] text-zinc-700 dark:text-zinc-300",
  },
  not_applicable: {
    label: "Not applicable",
    className: "border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] text-zinc-500",
  },
};

function StatusBadge({ status }: { status: CheckStatus }) {
  const style = STATUS_STYLES[status] ?? STATUS_STYLES.unknown;
  return (
    <span
      className={`rounded-full border px-2 py-0.5 text-xs font-medium ${style.className}`}
    >
      {style.label}
    </span>
  );
}

const KEY_LABELS: Record<string, string> = {
  mint_authority: "Mint authority",
  freeze_authority: "Freeze authority",
  token_program: "Token program",
  owner_program: "Owner program",
  extensions: "Extensions",
  attention: "Attention items",
  is_mutable: "Mutable",
  update_authority: "Update authority",
  metadata_account: "Metadata account",
  found: "Found",
  supply: "Supply",
  decimals: "Decimals",
  is_initialized: "Initialized",
  declared_labels: "Declared labels",
  matched_top_holders: "Matched top holders",
  total_supply: "Total supply",
  top1_pct: "Top 1 share (%)",
  top10_pct: "Top 10 share (%)",
  holders_sampled: "Holders sampled",
  thresholds: "Attention thresholds",
  holders: "Holders",
  token_account: "Token account",
  owner: "Owner",
  amount: "Amount",
  pct: "Share (%)",
  balance_sol: "Balance (SOL)",
  signatures_returned: "Signatures returned",
  newest_block_time: "Newest block time",
  oldest_block_time: "Oldest block time",
  capped_at_100: "Capped at 100",
  failures_in_sample: "Failures in sample",
  oldest_signature: "Oldest signature",
  history_capped: "History capped",
  funder: "Funder",
  sampled_funder_transactions: "Funder tx sampled",
  distinct_recipients_in_sample: "Distinct recipients in sample",
  recipients_sample: "Recipients sample",
  version: "Version",
  instructions: "Instructions",
  signatures: "Signatures",
  programs: "Programs",
  outside_allowlist: "Outside allowlist",
  sample: "Sample",
  capped_at_20: "Capped at 20",
  mint: "Mint",
  source: "Source",
  buckets: "Buckets",
  declared_by: "Declared by",
  approved_by: "Approved by",
  approved_at: "Approved at",
  evidence_url: "Evidence URL",
  declared_total: "Declared total",
  declared_supply: "Declared supply",
  onchain_supply: "On-chain supply",
  supply_source: "Supply source",
  coverage_pct: "Coverage (%)",
  unaccounted: "Unaccounted",
  circulating: "Circulating",
  locked: "Locked / unvested",
  treasury_observed: "Treasury observed",
  complete: "Complete",
  reasons: "Reasons",
  basis: "Basis",
  insider_amount: "Insider amount",
  insider_pct: "Insider share (%)",
  bucket: "Bucket",
  label: "Label",
  wallet: "Wallet",
  declared_amount: "Declared",
  observed_amount: "Observed",
  observed_pct: "Observed share (%)",
  verification: "Verification",
  vesting: "Vesting",
  vesting_source: "Vesting source",
  vested: "Vested",
  unvested: "Unvested",
  escrow_backed: "Escrow backed",
  escrow: "Escrow",
  escrow_error: "Escrow error",
  recipient_matches: "Recipient matches",
  escrows: "Escrows",
  program: "Program",
  kind: "Kind",
  account: "Account",
  decoded: "Decoded",
  recipient: "Recipient",
  declared_wallet: "Declared wallet",
  cancelled: "Cancelled",
  balance: "Balance",
  allocation_total: "Allocation total",
  reason: "Reason",
  error: "Error",
  metadata: "Metadata",
  text_preview: "Text preview",
  liquidity_usd: "Liquidity (USD)",
  attention_below_usd: "Attention below (USD)",
  block_id: "Block id",
};

function humanizeKey(key: string): string {
  if (KEY_LABELS[key]) return KEY_LABELS[key];
  return key
    .replace(/_/g, " ")
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .replace(/^./, (char) => char.toUpperCase());
}

function isAddress(value: string): boolean {
  return /^[1-9A-HJ-NP-Za-km-z]{32,88}$/.test(value);
}

function shortAddress(value: string): string {
  if (value.length <= 14) return value;
  return `${value.slice(0, 6)}…${value.slice(-4)}`;
}

const ADDRESS_KIND_LABELS: Record<string, string> = {
  mint: "Mint",
  wallet: "Wallet",
  token_account: "Token account",
  program: "Program address",
  unknown: "Unknown",
};

function addressKindLabel(kind: string | null | undefined): string {
  if (!kind) return "Unknown";
  return ADDRESS_KIND_LABELS[kind] ?? kind.replaceAll("_", " ");
}

function formatTokenAmount(raw: string, decimals: number): string {
  if (!/^\d+$/.test(raw) || decimals < 0) return raw;
  const padded = raw.padStart(decimals + 1, "0");
  const whole = decimals > 0 ? padded.slice(0, -decimals) : padded;
  const fraction = decimals > 0 ? padded.slice(-decimals).replace(/0+$/, "") : "";
  const withCommas = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return fraction ? `${withCommas}.${fraction}` : withCommas;
}

function tokenDecimalsFromReport(report: PreflightReport): number {
  for (const section of report.sections) {
    for (const item of section.checks) {
      const observed = item.observed as Record<string, unknown> | null;
      if (item.id === "tokenomics.supply" && observed && typeof observed.decimals === "number") {
        return observed.decimals;
      }
    }
  }
  return 0;
}

function isTokenAmountKey(key: string): boolean {
  return new Set([
    "supply",
    "total_supply",
    "declared_total",
    "declared_supply",
    "onchain_supply",
    "unaccounted",
    "circulating",
    "locked",
    "treasury_observed",
    "insider_amount",
    "declared_amount",
    "observed_amount",
    "amount",
    "allocation_total",
    "vested",
    "unvested",
    "total",
    "unlocked",
    "balance_tokens",
  ]).has(key);
}

function ScalarValue({
  value,
  keyName,
  decimals = 0,
}: {
  value: unknown;
  keyName?: string;
  decimals?: number;
}) {
  if (value === null || value === undefined) {
    return <span className="text-zinc-500">Not set</span>;
  }
  if (typeof value === "boolean") {
    return (
      <span
        className={
          value
            ? "text-emerald-700 dark:text-emerald-300"
            : "text-zinc-600 dark:text-zinc-400"
        }
      >
        {value ? "Yes" : "No"}
      </span>
    );
  }
  if (typeof value === "number") {
    if (keyName && keyName.endsWith("_usd")) {
      return (
        <span>
          ${value.toLocaleString(undefined, { maximumFractionDigits: 2 })}
        </span>
      );
    }
    if (
      keyName &&
      (keyName.endsWith("_time") || keyName.endsWith("_at")) &&
      value > 1_000_000_000
    ) {
      return <span>{new Date(value * 1000).toLocaleString()}</span>;
    }
    return <span>{String(value)}</span>;
  }
  if (typeof value === "string") {
    if (decimals > 0 && keyName && isTokenAmountKey(keyName) && /^\d+$/.test(value)) {
      return (
        <span title={`${value} base units`} className="font-mono">
          {formatTokenAmount(value, decimals)}{" "}
          <span className="text-[10px] text-zinc-500">tokens</span>
        </span>
      );
    }
    if (isAddress(value)) {
      return (
        <span title={value} className="font-mono">
          {shortAddress(value)}
        </span>
      );
    }
    if (value.startsWith("http://") || value.startsWith("https://")) {
      return (
        <a
          href={value}
          target="_blank"
          rel="noreferrer"
          className="break-all text-cyan-600 underline dark:text-cyan-400"
        >
          {value}
        </a>
      );
    }
    return <span className="break-words">{value}</span>;
  }
  return <span className="text-zinc-500">{String(value)}</span>;
}

function ObjectTable({
  value,
  decimals = 0,
  depth = 0,
}: {
  value: Record<string, unknown>;
  decimals?: number;
  depth?: number;
}) {
  const entries = Object.entries(value);
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[280px] border-collapse text-left text-xs">
        <tbody>
          {entries.map(([key, entry]) => (
            <tr
              key={key}
              className="border-t border-zinc-900/[0.08] align-top dark:border-white/[0.06]"
            >
              <th className="w-44 py-1.5 pr-3 font-medium text-zinc-500">
                {humanizeKey(key)}
              </th>
              <td className="py-1.5 text-zinc-700 dark:text-zinc-300">
                <StructuredValue
                  value={entry}
                  keyName={key}
                  decimals={decimals}
                  depth={depth + 1}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ArrayValue({
  value,
  decimals = 0,
  depth = 0,
}: {
  value: unknown[];
  decimals?: number;
  depth?: number;
}) {
  if (value.length === 0) {
    return <span className="text-zinc-500">None</span>;
  }
  const allPrimitive = value.every(
    (item) => item === null || ["string", "number", "boolean"].includes(typeof item),
  );
  if (allPrimitive) {
    return (
      <div className="flex flex-wrap gap-1.5">
        {value.map((item, index) => (
          <span
            key={index}
            className="rounded bg-zinc-900/[0.05] px-1.5 py-0.5 font-mono text-[11px] dark:bg-white/[0.06]"
          >
            <ScalarValue value={item} decimals={decimals} />
          </span>
        ))}
      </div>
    );
  }
  const objects = value.filter(
    (item): item is Record<string, unknown> =>
      Boolean(item) && typeof item === "object" && !Array.isArray(item),
  );
  if (objects.length === 0 || depth >= 2) {
    return <span className="text-zinc-500">{value.length} item(s)</span>;
  }
  const columns: string[] = [];
  for (const item of objects.slice(0, 10)) {
    for (const key of Object.keys(item)) {
      if (!columns.includes(key)) columns.push(key);
    }
  }
  return (
    <div className="max-h-80 overflow-auto rounded border border-zinc-900/[0.08] dark:border-white/[0.06]">
      <table className="w-full text-left text-[11px]">
        <thead className="sticky top-0 bg-zinc-100 text-zinc-600 dark:bg-[#17171b] dark:text-zinc-400">
          <tr>
            {columns.map((column) => (
              <th key={column} className="whitespace-nowrap px-2 py-1.5 font-medium">
                {humanizeKey(column)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {objects.map((item, index) => (
            <tr
              key={index}
              className="border-t border-zinc-900/[0.07] align-top dark:border-white/[0.06]"
            >
              {columns.map((column) => (
                <td key={column} className="px-2 py-1.5">
                  <StructuredValue
                    value={item[column]}
                    keyName={column}
                    decimals={decimals}
                    depth={depth + 1}
                  />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function StructuredValue({
  value,
  keyName,
  decimals = 0,
  depth = 0,
}: {
  value: unknown;
  keyName?: string;
  decimals?: number;
  depth?: number;
}) {
  if (value === null || value === undefined) {
    return (
      <span className="text-zinc-500">{depth > 0 ? "Not set" : "Not available"}</span>
    );
  }
  if (Array.isArray(value)) {
    return <ArrayValue value={value} decimals={decimals} depth={depth} />;
  }
  if (typeof value === "object") {
    const record = value as Record<string, unknown>;
    const errorText = typeof record.error === "string" ? record.error : null;
    if (errorText) {
      return (
        <div className="rounded border border-amber-600/[0.3] bg-amber-500/10 px-2.5 py-2 text-xs text-amber-800 dark:border-amber-500/20 dark:text-amber-200">
          <span className="font-medium">Could not complete:</span> {errorText}
        </div>
      );
    }
    if (depth >= 3) {
      return (
        <span className="text-zinc-500">
          {Object.entries(record)
            .slice(0, 3)
            .map(([key, entry]) => `${humanizeKey(key)}: ${String(entry)}`)
            .join(" · ")}
        </span>
      );
    }
    return <ObjectTable value={record} decimals={decimals} depth={depth} />;
  }
  return <ScalarValue value={value} keyName={keyName} decimals={decimals} />;
}

function describeCheck(check: PreflightCheck, decimals: number): string {
  const o = (check.observed ?? {}) as Record<string, any>;
  if (o.error) {
    return `Could not complete this check: ${o.error}`;
  }
  const amount = (raw: unknown) =>
    typeof raw === "string" && /^\d+$/.test(raw) && decimals > 0
      ? `${formatTokenAmount(raw, decimals)} tokens`
      : String(raw ?? "unknown");
  const pct = (raw: unknown) => `${raw ?? "?"}%`;
  const addr = (raw: unknown) =>
    typeof raw === "string" && isAddress(raw) ? shortAddress(raw) : String(raw ?? "unknown");

  switch (check.id) {
    case "address.kind": {
      const kind = o.address_kind;
      if (kind === "token_account") {
        return "This is a token account, not a wallet or mint.";
      }
      if (kind === "program") {
        return "This is an executable program address, not a wallet or mint.";
      }
      return "This address is empty or its account type could not be identified. It was not treated as a wallet or mint.";
    }
    case "contract.mint_authority":
      return o.mint_authority
        ? `A mint authority is set (${addr(o.mint_authority)}); that wallet can create more supply.`
        : "No mint authority is set; new supply cannot be minted.";
    case "contract.freeze_authority":
      return o.freeze_authority
        ? `A freeze authority is set (${addr(o.freeze_authority)}); that wallet can freeze token accounts.`
        : "No freeze authority is set; accounts cannot be frozen by an authority.";
    case "contract.token_program":
      return `This mint is owned by ${o.token_program ?? "an unknown program"} (${addr(
        o.owner_program,
      )}).`;
    case "contract.extensions": {
      const attention = Array.isArray(o.attention) ? o.attention : [];
      const extensions = Array.isArray(o.extensions) ? o.extensions : [];
      if (attention.length) {
        return `Token-2022 extension(s) worth reviewing: ${attention.join(", ")}.`;
      }
      if (extensions.length) {
        return `Token-2022 extensions observed: ${extensions.join(", ")}.`;
      }
      return check.status === "not_applicable"
        ? "Token-2022 extensions do not apply to this SPL Token mint."
        : "No Token-2022 extensions were observed.";
    }
    case "contract.metadata":
      if (o.found === false) {
        return "No Metaplex metadata account was found, so mutability could not be checked.";
      }
      if (o.is_mutable === true) {
        return `Metadata is mutable by ${addr(o.update_authority)}; it can be changed later.`;
      }
      if (o.is_mutable === false) {
        return "Metadata is immutable; the update authority cannot change it.";
      }
      return "Metadata was found but could not be decoded; mutability is unknown.";
    case "tokenomics.supply":
      return `On-chain supply is ${amount(o.supply)} with ${o.decimals ?? "?"} decimals.`;
    case "tokenomics.declared_allocation": {
      const labels = Array.isArray(o.declared_labels) ? o.declared_labels : [];
      const matched = Array.isArray(o.matched_top_holders) ? o.matched_top_holders : [];
      if (!labels.length) {
        return "No project wallet labels were declared, so team/insider allocations cannot be inferred from chain data.";
      }
      return `${labels.length} declared wallet label(s); ${matched.length} matched the sampled top holders. Labels are declarations, not ownership proof.`;
    }
    case "market.liquidity": {
      if (check.status === "not_applicable") {
        return "Market liquidity is only observed for Mainnet mints; Devnet tokens have no real trading market.";
      }
      if (o.liquidity_usd === undefined || o.liquidity_usd === null) {
        return "Market liquidity could not be observed from Jupiter, so it is unknown.";
      }
      const usd = (raw: unknown) =>
        Number(raw).toLocaleString(undefined, { maximumFractionDigits: 2 });
      const value = `$${usd(o.liquidity_usd)}`;
      const threshold = `$${usd(o.attention_below_usd ?? 0)}`;
      if (check.status === "attention") {
        return `Jupiter reports about ${value} of liquidity, below the ${threshold} review convention for limited liquidity. Provider-reported pool value is not order-book depth or a verdict.`;
      }
      return `Jupiter reports about ${value} of liquidity, above the ${threshold} review convention. Provider-reported pool value is not order-book depth or a verdict.`;
    }
    case "wallets.concentration":
      if (o.top1_pct === undefined) {
        return "Concentration could not be computed from the available holder data.";
      }
      return `The largest sampled token account holds ${pct(o.top1_pct)} of supply; the top ${o.holders_sampled ?? 10} sampled accounts hold ${pct(
        o.top10_pct,
      )}. Thresholds are display conventions, not a safety line.`;
    case "wallets.creator_history": {
      const balance = Number(o.balance_sol ?? 0).toFixed(4);
      const failures = o.failures_in_sample ?? 0;
      return `Balance is ${balance} SOL; ${o.signatures_returned ?? 0} recent signature(s) returned with ${failures} failure(s). History is capped at the latest 100 signatures.`;
    }
    case "wallets.funding_source": {
      if (!o.funder) {
        return "A funder could not be identified from the oldest observed transaction.";
      }
      return `Oldest observed funding came from ${addr(o.funder)}; ${o.distinct_recipients_in_sample ?? 0} distinct recipient(s) appeared in ${o.sampled_funder_transactions ?? 0} sampled funder transaction(s).`;
    }
    case "transaction.decodable":
      return o.decoded
        ? `${o.instructions ?? 0} instruction(s), ${o.signatures ?? 0} signature(s), ${o.version ?? "unknown"} transaction format.`
        : "The transaction could not be decoded.";
    case "transaction.programs": {
      const outside = Array.isArray(o.outside_allowlist) ? o.outside_allowlist : [];
      return outside.length
        ? `Program(s) outside the reviewed allowlist: ${outside.map(addr).join(", ")}.`
        : `All ${(o.programs ?? []).length} program(s) are in the reviewed allowlist.`;
    }
    case "transaction.instructions":
      return `${(o.sample ?? []).length} instruction(s) listed${
        o.capped_at_20 ? " (capped at 20)" : ""
      }; account and data sizes are shown, not decoded arguments.`;
    case "tokenomics.plan":
      return `Approved plan${o.approved_by ? ` by ${o.approved_by}` : ""} with ${
        o.buckets ?? 0
      } declared bucket(s) and supply ${amount(o.total_supply)}.`;
    case "tokenomics.coverage":
      return `Declared buckets cover ${pct(o.coverage_pct)} of supply${
        o.unaccounted && String(o.unaccounted) !== "0"
          ? `; ${amount(o.unaccounted)} are unaccounted`
          : ""
      }. On-chain supply is ${o.onchain_supply ? amount(o.onchain_supply) : "unavailable"}.`;
    case "tokenomics.circulating":
      return o.complete
        ? `Declared-basis circulating supply is ${amount(o.circulating)} with ${amount(
            o.locked,
          )} locked/unvested.`
        : "Circulating supply is partial or unknown because coverage is incomplete; see the reasons below.";
    case "tokenomics.insider":
      return `Team, insider and advisor buckets declare ${pct(o.insider_pct)} of supply (${amount(
        o.amount,
      )}).`;
    case "tokenomics.escrow": {
      const escrows = Array.isArray(o.escrows) ? o.escrows : [];
      return escrows.length
        ? `${escrows.length} declared bucket(s) are held by programs: ${escrows
            .map((item: any) => `${item.program}${item.decoded ? "" : " (not decoded)"}`)
            .join(", ")}.`
        : "No declared bucket is held by a recognised escrow program.";
    }
    case "tokenomics.vesting":
      return o.buckets?.length
        ? `${o.buckets.length} bucket(s) declare vesting; ${amount(
            o.locked,
          )} are currently unvested and backed.`
        : "No bucket declares a vesting schedule.";
    case "tokenomics.treasury":
      return `Observed ${amount(o.observed)} at declared treasury address(es).`;
    default:
      break;
  }
  if (check.id.startsWith("tokenomics.bucket.")) {
    const verificationLabels: Record<string, string> = {
      observed_match: "declared amount matches the observed balance",
      observed_shortfall: "observed balance is below the declared amount",
      observed_excess: "observed balance is above the declared amount",
      declared_only: "no wallet or token account was observed for this bucket",
      unknown: "the balance could not be observed",
    };
    return `${o.verification ? verificationLabels[o.verification] ?? o.verification : "Declared allocation"} · declared ${amount(
      o.declared_amount,
    )} · observed ${
      o.observed_amount !== null && o.observed_amount !== undefined
        ? amount(o.observed_amount)
        : "not observed"
    }.`;
  }
  if (check.status === "unknown") {
    return "This check could not be completed, so the fact is unknown; unknown is not a clean result.";
  }
  if (check.status === "not_applicable") {
    return "This check does not apply to this mint or subject.";
  }
  if (check.status === "attention") {
    return "Something here is worth reviewing. See the observed values and the caveat below.";
  }
  return "Observed as recorded below. This is a fact, not a verdict or safety rating.";
}

function verificationLabel(status: string) {
  switch (status) {
    case "observed_match":
      return { text: "Observed", className: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300" };
    case "observed_shortfall":
      return { text: "Shortfall", className: "bg-rose-500/10 text-rose-700 dark:text-rose-300" };
    case "observed_excess":
      return { text: "Excess", className: "bg-amber-500/10 text-amber-800 dark:text-amber-200" };
    case "declared_only":
      return { text: "Declared only", className: "bg-zinc-900/[0.07] dark:bg-white/[0.06] text-zinc-700 dark:text-zinc-300" };
    default:
      return { text: "Unknown", className: "bg-zinc-900/[0.07] dark:bg-white/[0.06] text-zinc-700 dark:text-zinc-300" };
  }
}

export function PreflightReport({ report }: { report: PreflightReport }) {
  const decimals = tokenDecimalsFromReport(report);
  const allChecks = report.sections.flatMap((section) => section.checks);
  const attentionChecks = allChecks.filter((item) => item.status === "attention");
  const unknownChecks = allChecks.filter((item) => item.status === "unknown");

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-xl font-semibold">Pre-flight report</h2>
          <span className="text-xs text-zinc-500">
            Generated {new Date(report.generated_at).toLocaleString()}
          </span>
        </div>
        <p className="mt-1 text-xs uppercase tracking-wide text-zinc-500">
          {report.chain} · observed facts only · no score
        </p>
        <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
          <div>
            <dt className="text-zinc-500">Address type</dt>
            <dd className="text-xs">{addressKindLabel(report.subject.address_kind)}</dd>
          </div>
          <div>
            <dt className="text-zinc-500">Mint</dt>
            <dd className="break-all font-mono text-xs">
              {report.subject.mint ?? "Not provided"}
            </dd>
          </div>
          <div>
            <dt className="text-zinc-500">Wallet</dt>
            <dd className="break-all font-mono text-xs">
              {report.subject.wallet ?? "Not provided"}
            </dd>
          </div>
          <div>
            <dt className="text-zinc-500">Unsigned transaction</dt>
            <dd className="text-xs">
              {report.subject.transaction_provided
                ? `Provided (${report.subject.transaction_bytes} base64 characters)`
                : "Not provided"}
            </dd>
          </div>
          <div>
            <dt className="text-zinc-500">Status counts</dt>
            <dd className="text-xs">
              {Object.entries(report.status_counts)
                .map(([status, count]) => `${STATUS_STYLES[status as CheckStatus]?.label ?? status}: ${count}`)
                .join(" · ")}
            </dd>
          </div>
        </dl>

        <div className="mt-4 grid gap-2 sm:grid-cols-4">
          {(
            ["no_issue_observed", "attention", "unknown", "not_applicable"] as CheckStatus[]
          ).map((status) => {
            const style = STATUS_STYLES[status];
            return (
              <div
                key={status}
                className="rounded-md border border-zinc-900/[0.08] bg-white/60 px-3 py-2 dark:border-white/[0.06] dark:bg-white/[0.02]"
              >
                <p className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                  {style.label}
                </p>
                <p className="mt-0.5 text-xl font-semibold">
                  {report.status_counts[status] ?? 0}
                </p>
              </div>
            );
          })}
        </div>

        <div className="mt-4 rounded-md border border-zinc-900/[0.08] bg-white/60 p-3 text-xs dark:border-white/[0.06] dark:bg-white/[0.02]">
          <p className="font-semibold text-zinc-800 dark:text-zinc-200">At a glance</p>
          <p className="mt-1 text-zinc-600 dark:text-zinc-400">
            {allChecks.length} checks were run.{" "}
            {attentionChecks.length > 0
              ? `${attentionChecks.length} item(s) are flagged for attention`
              : "No items were flagged for attention"}
            {unknownChecks.length > 0
              ? ` and ${unknownChecks.length} could not be established (unknown).`
              : " and none are unknown."}{" "}
            These are the labels and findings to review first:
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {attentionChecks.length === 0 && unknownChecks.length === 0 ? (
              <span className="text-emerald-700 dark:text-emerald-300">
                Nothing flagged in this run.
              </span>
            ) : null}
            {attentionChecks.map((item) => (
              <span
                key={item.id}
                className="rounded-full border border-amber-600/[0.3] bg-amber-500/10 px-2 py-0.5 text-amber-800 dark:border-amber-500/20 dark:text-amber-200"
              >
                Attention: {item.label}
              </span>
            ))}
            {unknownChecks.map((item) => (
              <span
                key={item.id}
                className="rounded-full border border-zinc-900/[0.12] bg-zinc-900/[0.04] px-2 py-0.5 text-zinc-700 dark:border-white/10 dark:bg-white/[0.04] dark:text-zinc-300"
              >
                Unknown: {item.label}
              </span>
            ))}
          </div>
          <p className="mt-2 text-zinc-500">
            Facts, not a verdict. “Attention” means look closer. “Unknown” does not mean
            clean.
          </p>
        </div>
      </section>

      {report.subject.mint ? (
        <TokenLinks
          mint={report.subject.mint}
          chain={report.chain === "mainnet" ? "mainnet" : "devnet"}
        />
      ) : null}

      {report.declared_labels.length > 0 ? (
        <section className="rounded-lg border border-cyan-700/[0.35] dark:border-cyan-500/25 bg-cyan-500/10 p-5">
          <h3 className="text-sm font-semibold">Declared wallet labels</h3>
          <p className="mt-1 text-xs text-cyan-800 dark:text-cyan-200">
            Declared by the project. TrystSol has not verified ownership or control.
          </p>
          <ul className="mt-2 space-y-1 text-xs">
            {report.declared_labels.map((label) => (
              <li key={label.id} className="break-all">
                <span className="font-mono">{label.wallet}</span>:{" "}
                <span className="font-medium">{label.role}</span>
                {label.note ? ` · ${label.note}` : ""}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {report.declared_tokenomics ? (
        <section className="rounded-lg border border-blue-600/[0.35] dark:border-blue-500/25 bg-blue-500/10 p-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h3 className="text-sm font-semibold">Declared tokenomics</h3>
            <span className="text-xs text-blue-800 dark:text-blue-200">
              approved plan · declared basis
            </span>
          </div>
          <dl className="mt-2 grid gap-2 text-xs sm:grid-cols-3">
            <div>
              <dt className="text-blue-800/80 dark:text-blue-200/70">Declared supply</dt>
              <dd className="font-mono">
                {report.declared_tokenomics.verification.declared_total_supply}
              </dd>
            </div>
            <div>
              <dt className="text-blue-800/80 dark:text-blue-200/70">Coverage</dt>
              <dd>{report.declared_tokenomics.verification.coverage_pct}%</dd>
            </div>
            <div>
              <dt className="text-blue-800/80 dark:text-blue-200/70">Circulating (declared basis)</dt>
              <dd>
                {report.declared_tokenomics.verification.aggregates.circulating}
                {report.declared_tokenomics.verification.aggregates
                  .circulating_complete ? (
                  <span className="ml-1 text-emerald-700 dark:text-emerald-300">complete</span>
                ) : (
                  <span className="ml-1 text-zinc-600 dark:text-zinc-400">partial</span>
                )}
              </dd>
            </div>
            <div>
              <dt className="text-blue-800/80 dark:text-blue-200/70">Insider + team</dt>
              <dd>
                {report.declared_tokenomics.verification.aggregates.insider_pct}%
              </dd>
            </div>
            <div>
              <dt className="text-blue-800/80 dark:text-blue-200/70">Locked (unvested)</dt>
              <dd className="font-mono">
                {report.declared_tokenomics.verification.aggregates.locked}
              </dd>
            </div>
            <div>
              <dt className="text-blue-800/80 dark:text-blue-200/70">Supply source</dt>
              <dd>{report.declared_tokenomics.verification.supply_source}</dd>
            </div>
          </dl>

          {report.declared_tokenomics.verification.aggregates.circulating_reasons
            .length ? (
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-blue-800/80 dark:text-blue-200/80">
              {report.declared_tokenomics.verification.aggregates.circulating_reasons.map(
                (reason) => (
                  <li key={reason}>{reason}</li>
                ),
              )}
            </ul>
          ) : null}

          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-blue-800/80 dark:text-blue-200/70">
                <tr>
                  <th className="py-1 pr-3">Bucket</th>
                  <th className="py-1 pr-3">Declared</th>
                  <th className="py-1 pr-3">Observed</th>
                  <th className="py-1 pr-3">Vesting</th>
                  <th className="py-1 pr-3">Escrow</th>
                  <th className="py-1">Check</th>
                </tr>
              </thead>
              <tbody>
                {report.declared_tokenomics.verification.buckets.map((bucket) => {
                  const badge = verificationLabel(bucket.status);
                  return (
                    <tr key={bucket.index} className="border-t border-blue-600/[0.35] dark:border-blue-500/25">
                      <td className="py-1 pr-3">
                        {bucket.label} <span className="text-blue-800/80 dark:text-blue-200/60">({bucket.bucket})</span>
                      </td>
                      <td className="py-1 pr-3 font-mono">{bucket.declared_amount}</td>
                      <td className="py-1 pr-3 font-mono">
                        {bucket.observed_amount ?? "N/A"}
                        {bucket.observed_pct !== null
                          ? ` (${bucket.observed_pct}%)`
                          : ""}
                      </td>
                      <td className="py-1 pr-3">
                        {bucket.vesting
                          ? `${bucket.unvested ?? "?"} unvested${
                              bucket.escrow_backed ? " · backed" : " · not backed"
                            }`
                          : "N/A"}
                      </td>
                      <td className="py-1 pr-3">
                        {bucket.escrow ? (
                          <span>
                            {bucket.escrow.program}
                            {bucket.escrow.decoded ? "" : " (not decoded)"}
                            {bucket.recipient_matches === true
                              ? " · recipient match"
                              : bucket.recipient_matches === false
                                ? " · recipient mismatch"
                                : ""}
                          </span>
                        ) : (
                          "N/A"
                        )}
                      </td>
                      <td className="py-1">
                        <span
                          className={`rounded px-1.5 py-0.5 ${badge.className}`}
                        >
                          {badge.text}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="mt-2 text-xs text-blue-800/80 dark:text-blue-200/70">
            Declared by the project and approved by an admin. Balances are observed;
            ownership and intent are not proven. Circulating is shown only when every
            bucket is observed and coverage is complete.
          </p>
        </section>
      ) : null}

      {report.sections.map((section) => (
        <section
          key={section.id}
          className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5"
        >
          <h3 className="text-lg font-semibold">{section.title}</h3>
          <div className="mt-3 space-y-4">
            {section.checks.map((item) => (
              <article
                key={item.id}
                className="border-t border-zinc-900/[0.08] dark:border-white/[0.06] pt-3 text-sm"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium">{item.label}</span>
                  <StatusBadge status={item.status} />
                </div>
                <p className="mt-2 rounded-md border border-cyan-700/[0.2] bg-cyan-500/[0.06] px-3 py-2 text-xs leading-5 text-zinc-700 dark:border-cyan-300/10 dark:text-zinc-300">
                  <span className="font-semibold text-cyan-900 dark:text-cyan-100">In short: </span>
                  {describeCheck(item, decimals)}
                </p>
                <div className="mt-2">
                  <StructuredValue
                    value={item.observed}
                    decimals={item.id.startsWith("tokenomics.") ? decimals : 0}
                  />
                </div>
                <p className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">{item.caveat}</p>
                <div className="mt-1 flex flex-wrap items-baseline gap-3 text-xs text-zinc-500">
                  <span>{new Date(item.fetched_at).toLocaleString()}</span>
                  {item.source_url ? (
                    <a
                      href={item.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-cyan-600 dark:text-cyan-400 underline"
                    >
                      Source: {item.source}
                    </a>
                  ) : (
                    <span>Source: {item.source}</span>
                  )}
                </div>
              </article>
            ))}
          </div>
        </section>
      ))}

      <section className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
        <h3 className="text-sm font-semibold">Notices</h3>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-zinc-600 dark:text-zinc-400">
          {report.notices.map((notice) => (
            <li key={notice}>{notice}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
