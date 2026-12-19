import { ExternalLink } from "lucide-react";
import Link from "next/link";

const PLATFORM_LINKS = [
  { href: "/explore", label: "Explore records" },
  { href: "/preflight", label: "Launch pre-flight" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/login", label: "Wallet sign-in" },
];

const RECORD_LINKS = [
  {
    href: "/projects/orbit-tools-devnet-e2e-10",
    label: "Example decision page",
    external: false,
  },
  {
    href: "/#inspect",
    label: "Builder Passport",
    external: false,
  },
  {
    href: "https://explorer.solana.com/?cluster=devnet",
    label: "Solana Devnet explorer",
    external: true,
  },
];

const PRINCIPLE_LINKS = [
  { href: "/#how-it-works", label: "How verification works" },
  { href: "/#inspect", label: "What is recorded" },
  { href: "/#faq", label: "Limits and disclaimers" },
];

function FooterColumn({
  title,
  links,
}: {
  title: string;
  links: { href: string; label: string; external?: boolean }[];
}) {
  return (
    <div className="min-w-40 space-y-4">
      <p className="text-sm font-semibold text-zinc-800 dark:text-zinc-200">{title}</p>
      <ul className="space-y-3">
        {links.map((link) => (
          <li key={link.href + link.label}>
            {link.external ? (
              <a
                href={link.href}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-sm text-zinc-500 transition hover:text-cyan-800 dark:hover:text-cyan-200"
              >
                {link.label}
                <ExternalLink className="size-3" aria-hidden />
              </a>
            ) : (
              <Link
                href={link.href}
                className="text-sm text-zinc-500 transition hover:text-cyan-800 dark:hover:text-cyan-200"
              >
                {link.label}
              </Link>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

export function SiteFooter({ variant = "app" }: { variant?: "app" | "marketing" }) {
  if (variant === "app") {
    return (
      <footer className="mt-16 border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-3 px-4 py-8 text-xs text-zinc-500 sm:flex-row sm:items-center sm:justify-between">
          <p>
            TrystSol shows sourced facts and review outcomes. It does not provide
            investment advice, rankings or safety ratings.
          </p>
          <p className="shrink-0">
            Devnet only · © {new Date().getFullYear()} TrystSol
          </p>
        </div>
      </footer>
    );
  }

  return (
    <footer className="border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
      <div className="container-page py-16">
        <div className="flex flex-col gap-12 lg:flex-row lg:justify-between">
          <div className="max-w-sm space-y-4">
            <Link
              href="/"
              className="inline-flex items-center gap-2.5 text-[15px] font-semibold tracking-tight text-zinc-950 dark:text-zinc-50"
            >
              <span className="flex size-8 items-center justify-center rounded-[7px] border border-cyan-700/[0.35] dark:border-cyan-300/25 bg-gradient-to-b from-cyan-300/[0.2] to-blue-500/[0.05] text-cyan-900 dark:text-cyan-100 shadow-[inset_0_1px_0_rgba(165,243,252,0.2),0_0_22px_-8px_rgba(34,211,238,0.6)]">
                <svg viewBox="0 0 24 24" className="size-[18px]" fill="none" aria-hidden>
                  <path
                    d="M4.8 8.35 12 4.6l7.2 3.75v7.3L12 19.4l-7.2-3.75v-7.3Z"
                    stroke="currentColor"
                    strokeWidth="1.35"
                    strokeLinejoin="round"
                  />
                  <path
                    d="m8.4 12.5 2.35 2.25 4.85-5.1"
                    stroke="currentColor"
                    strokeWidth="1.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              </span>
              <span>TrystSol</span>
            </Link>
            <p className="text-sm leading-6 text-zinc-500">
              Proof of build for projects launching on Solana. Sourced evidence,
              independent review, and an on-chain record for every outcome.
            </p>
            <p className="inline-flex items-center gap-2 rounded-full border border-cyan-700/[0.25] dark:border-cyan-300/15 bg-cyan-400/[0.06] px-3 py-1 text-[11px] font-medium text-cyan-800/80 dark:text-cyan-200/80">
              <span className="size-1.5 rounded-full bg-emerald-400/80" aria-hidden />
              Devnet staging
            </p>
          </div>
          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 lg:gap-16">
            <FooterColumn title="Platform" links={PLATFORM_LINKS} />
            <FooterColumn title="Records" links={RECORD_LINKS} />
            <FooterColumn title="Principles" links={PRINCIPLE_LINKS} />
          </div>
        </div>

        <div className="mt-14 rounded-xl border border-amber-600/[0.3] dark:border-amber-500/20 bg-amber-500/[0.06] px-4 py-3 text-xs leading-5 text-amber-800/80 dark:text-amber-200/80">
          Information only. TrystSol does not provide investment advice, buy or avoid
          signals, safety ratings or rankings. Verification means the published
          criteria were met, not that a project is safe. Phase 0–5 records are on
          Solana Devnet; mainnet is out of scope.
        </div>

        <div className="mt-8 flex flex-col gap-3 border-t border-zinc-900/[0.08] dark:border-white/[0.06] pt-6 text-xs text-zinc-500 dark:text-zinc-600 sm:flex-row sm:items-center sm:justify-between">
          <p>© {new Date().getFullYear()} TrystSol. All rights reserved.</p>
          <p className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span>Devnet only</span>
            <span aria-hidden>·</span>
            <span>Not investment advice</span>
            <span aria-hidden>·</span>
            <span>Search engines excluded while in staging</span>
          </p>
        </div>
      </div>
    </footer>
  );
}
