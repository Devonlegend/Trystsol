type TokenChain = "mainnet" | "devnet";

interface TokenLink {
  label: string;
  href: string;
  hint: string;
}

function linksFor(mint: string, chain: TokenChain): TokenLink[] {
  if (chain === "devnet") {
    return [
      {
        label: "Solana Explorer",
        href: `https://explorer.solana.com/address/${mint}?cluster=devnet`,
        hint: "Devnet mint account",
      },
      {
        label: "Solscan",
        href: `https://solscan.io/token/${mint}?cluster=devnet`,
        hint: "Devnet token view",
      },
    ];
  }
  return [
    {
      label: "Trade on Jupiter",
      href: `https://jup.ag/tokens/${mint}`,
      hint: "Swap route and token page",
    },
    {
      label: "DexScreener",
      href: `https://dexscreener.com/solana/${mint}`,
      hint: "Pairs, liquidity and chart",
    },
    {
      label: "Birdeye",
      href: `https://birdeye.so/token/${mint}?chain=solana`,
      hint: "Chart, trades and holders",
    },
    {
      label: "Solscan",
      href: `https://solscan.io/token/${mint}`,
      hint: "Holders, transfers and authorities",
    },
    {
      label: "GeckoTerminal",
      href: `https://www.geckoterminal.com/solana/tokens/${mint}`,
      hint: "Pools and chart",
    },
    {
      label: "Solana Explorer",
      href: `https://explorer.solana.com/address/${mint}`,
      hint: "On-chain mint account",
    },
  ];
}

export function TokenLinks({
  mint,
  chain = "mainnet",
  compact = false,
}: {
  mint: string;
  chain?: TokenChain;
  compact?: boolean;
}) {
  if (!mint) return null;
  const links = linksFor(mint, chain);

  if (compact) {
    return (
      <div className="flex flex-wrap items-center gap-2 text-xs">
        {links.map((link) => (
          <a
            key={link.label}
            href={link.href}
            target="_blank"
            rel="noreferrer"
            className="rounded border border-zinc-900/[0.12] px-2 py-1 text-zinc-700 transition hover:border-cyan-700/[0.35] hover:text-cyan-900 dark:border-white/10 dark:text-zinc-300 dark:hover:text-cyan-100"
          >
            {link.label} ↗
          </a>
        ))}
      </div>
    );
  }

  return (
    <section className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h2 className="text-lg font-semibold">
            {chain === "mainnet" ? "Inspect or trade elsewhere" : "Inspect on Devnet"}
          </h2>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            {chain === "mainnet"
              ? "TrystSol does not execute trades or custody tokens. These external sites can show market data, liquidity and on-chain activity for this mint."
              : "Devnet tokens have no real trading market. Jupiter and DexScreener links apply to Mainnet; use an explorer or the pre-flight report for Devnet activity."}
          </p>
        </div>
        <span className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
          {chain} · {mint.slice(0, 4)}…{mint.slice(-4)}
        </span>
      </div>
      <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {links.map((link) => (
          <a
            key={link.label}
            href={link.href}
            target="_blank"
            rel="noreferrer"
            className="group rounded-md border border-zinc-900/[0.1] bg-white/60 px-3 py-2.5 transition hover:border-cyan-700/[0.4] dark:border-white/[0.08] dark:bg-white/[0.02] dark:hover:border-cyan-300/30"
          >
            <p className="text-sm font-medium text-zinc-800 group-hover:text-cyan-900 dark:text-zinc-200 dark:group-hover:text-cyan-100">
              {link.label} ↗
            </p>
            <p className="mt-0.5 text-xs text-zinc-500">{link.hint}</p>
          </a>
        ))}
      </div>
      <p className="mt-3 text-xs text-zinc-500">
        External links open third-party sites. Data there is their observation, not a
        TrystSol verdict or endorsement. Information only — not investment advice.
      </p>
    </section>
  );
}
