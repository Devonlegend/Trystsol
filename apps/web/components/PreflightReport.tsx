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

function ObservedValue({ value }: { value: unknown }) {
  if (value === null || value === undefined) {
    return <span className="text-zinc-500">Not available</span>;
  }
  if (typeof value !== "object") {
    return <span>{String(value)}</span>;
  }
  return (
    <pre className="mt-1 max-h-72 overflow-auto rounded bg-zinc-900/[0.04] dark:bg-white/[0.03] p-2 text-xs text-zinc-700 dark:text-zinc-300">
      {JSON.stringify(value, null, 2)}
    </pre>
  );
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
      </section>

      {report.declared_labels.length > 0 ? (
        <section className="rounded-lg border border-cyan-700/[0.35] dark:border-cyan-500/25 bg-cyan-500/10 p-5">
          <h3 className="text-sm font-semibold">Declared wallet labels</h3>
          <p className="mt-1 text-xs text-cyan-800 dark:text-cyan-200">
            Declared by the project. TrystSol has not verified ownership or control.
          </p>
          <ul className="mt-2 space-y-1 text-xs">
            {report.declared_labels.map((label) => (
              <li key={label.id} className="break-all">
                <span className="font-mono">{label.wallet}</span> —{" "}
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
                        {bucket.observed_amount ?? "—"}
                        {bucket.observed_pct !== null
                          ? ` (${bucket.observed_pct}%)`
                          : ""}
                      </td>
                      <td className="py-1 pr-3">
                        {bucket.vesting
                          ? `${bucket.unvested ?? "?"} unvested${
                              bucket.escrow_backed ? " · backed" : " · not backed"
                            }`
                          : "—"}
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
                          "—"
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
                <div className="mt-1">
                  <ObservedValue value={item.observed} />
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
