"use client";

import { WalletMultiButton } from "@solana/wallet-adapter-react-ui";
import { ArrowUpRight, ChevronRight, Menu, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { ThemeToggle } from "@/components/ThemeToggle";
import { useAuth } from "@/lib/auth";

const MARKETING_LINKS = [
  { href: "/explore", label: "Explore" },
  { href: "/#how-it-works", label: "How it works" },
  { href: "/#inspect", label: "What you can inspect" },
  { href: "/#roles", label: "Who it's for" },
  { href: "/#faq", label: "FAQ" },
];

const APP_LINKS = [
  { href: "/explore", label: "Explore" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/launch", label: "Launch" },
  { href: "/preflight", label: "Pre-flight" },
];

function Brand() {
  return (
    <Link
      href="/"
      className="group flex shrink-0 items-center gap-2.5 rounded-md text-[15px] font-semibold tracking-tight text-zinc-950 dark:text-zinc-50"
      aria-label="TrystSol home"
    >
      <span className="relative flex size-8 items-center justify-center rounded-[7px] border border-cyan-700/[0.35] dark:border-cyan-300/25 bg-gradient-to-b from-cyan-300/[0.2] to-blue-500/[0.05] text-cyan-900 dark:text-cyan-100 shadow-[inset_0_1px_0_rgba(165,243,252,0.2),0_0_22px_-8px_rgba(34,211,238,0.6)] transition group-hover:border-cyan-700/[0.6] dark:group-hover:border-cyan-300/50">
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
  );
}

function MarketingHeader() {
  const [menuOpen, setMenuOpen] = useState(false);
  const links = [...MARKETING_LINKS];

  return (
    <header className="sticky top-0 z-40 border-b border-zinc-900/[0.08] dark:border-white/[0.06] bg-[#f7fbfc]/85 dark:bg-[#09090b]/80 backdrop-blur-xl">
      <div className="container-page flex h-16 items-center justify-between gap-6">
        <Brand />
        <nav className="hidden items-center gap-1 lg:flex" aria-label="Primary">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="rounded-md px-3 py-2 text-sm font-medium text-zinc-600 dark:text-zinc-400 transition hover:bg-cyan-400/[0.06] hover:text-cyan-900 dark:hover:text-cyan-100"
            >
              {link.label}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-2">
          <ThemeToggle />
          <Link href="/login" className="btn btn-ghost btn-sm hidden sm:inline-flex">
            Sign in
          </Link>
          <Link href="/dashboard" className="btn btn-primary btn-sm">
            Open app
            <ArrowUpRight className="size-3.5" aria-hidden />
          </Link>
          <button
            type="button"
            className="btn btn-ghost btn-sm size-9 px-0 lg:hidden"
            aria-label={menuOpen ? "Close navigation" : "Open navigation"}
            aria-expanded={menuOpen}
            aria-controls="marketing-menu"
            onClick={() => setMenuOpen((open) => !open)}
          >
            {menuOpen ? (
              <X className="size-4" aria-hidden />
            ) : (
              <Menu className="size-4" aria-hidden />
            )}
          </button>
        </div>
      </div>
      {menuOpen ? (
        <div id="marketing-menu" className="border-t border-zinc-900/[0.08] dark:border-white/[0.06] lg:hidden">
          <nav className="container-page flex flex-col py-2" aria-label="Mobile">
            {links.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                onClick={() => setMenuOpen(false)}
                className="rounded-md px-3 py-2.5 text-sm font-medium text-zinc-700 dark:text-zinc-300 transition hover:bg-cyan-400/[0.06] hover:text-cyan-900 dark:hover:text-cyan-100"
              >
                {link.label}
              </Link>
            ))}
            <Link
              href="/login"
              onClick={() => setMenuOpen(false)}
              className="rounded-md px-3 py-2.5 text-sm font-medium text-zinc-700 dark:text-zinc-300 transition hover:bg-cyan-400/[0.06] hover:text-cyan-900 dark:hover:text-cyan-100 sm:hidden"
            >
              Sign in
            </Link>
          </nav>
        </div>
      ) : null}
    </header>
  );
}

function AppHeader() {
  const { session, user, signOut } = useAuth();
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b border-zinc-900/[0.08] dark:border-white/[0.06] bg-[#f7fbfc]/85 dark:bg-[#09090b]/80 backdrop-blur-xl">
      <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <div className="flex items-center gap-6">
          <Brand />
          <nav className="flex flex-wrap items-center gap-1" aria-label="Primary">
            {APP_LINKS.map((link) => {
              const active =
                pathname === link.href || pathname.startsWith(`${link.href}/`);
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                    active
                      ? "bg-cyan-400/10 text-cyan-900 dark:text-cyan-100"
                      : "text-zinc-600 dark:text-zinc-400 hover:bg-cyan-400/[0.06] hover:text-cyan-900 dark:hover:text-cyan-100"
                  }`}
                >
                  {link.label}
                </Link>
              );
            })}
          </nav>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <ThemeToggle />
          {user ? (
            <>
              <span className="hidden rounded-full border border-cyan-700/[0.25] dark:border-cyan-300/15 bg-cyan-400/[0.06] px-2.5 py-1 text-[10px] font-medium uppercase tracking-[0.14em] text-cyan-800/80 dark:text-cyan-200/80 sm:inline-flex">
                {user.role}
              </span>
              <button
                type="button"
                onClick={() => void signOut()}
                className="btn btn-secondary btn-sm"
              >
                Sign out
              </button>
            </>
          ) : (
            <Link href="/login" className="btn btn-secondary btn-sm">
              Sign in
            </Link>
          )}
          <WalletMultiButton />
        </div>
      </div>
      {session ? (
        <div className="mx-auto flex w-full max-w-6xl items-center gap-2 px-4 pb-2 text-xs text-zinc-500">
          <span className="size-1.5 rounded-full bg-emerald-400/80" aria-hidden />
          Signed in as {session.wallet.address.slice(0, 4)}…
          {session.wallet.address.slice(-4)}
          <Link
            href="/dashboard"
            className="ml-auto inline-flex items-center gap-1 text-zinc-600 dark:text-zinc-400 transition hover:text-cyan-800 dark:hover:text-cyan-200"
          >
            Workspace
            <ChevronRight className="size-3" aria-hidden />
          </Link>
        </div>
      ) : null}
    </header>
  );
}

export function Header({ variant = "app" }: { variant?: "app" | "marketing" }) {
  return variant === "marketing" ? <MarketingHeader /> : <AppHeader />;
}
