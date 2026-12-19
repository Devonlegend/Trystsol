"use client";

import { WalletMultiButton } from "@solana/wallet-adapter-react-ui";
import { useWallet } from "@solana/wallet-adapter-react";
import Link from "next/link";

import { Notice } from "@/components/Badges";
import { useAuth } from "@/lib/auth";

export default function LoginPage() {
  const { connected } = useWallet();
  const { session, user, signIn, busy, error } = useAuth();

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <h1 className="text-3xl font-semibold tracking-tight">Wallet sign-in</h1>
      <p className="text-zinc-700 dark:text-zinc-300">
        Signing proves you control the wallet. It does not create a blockchain
        transaction or cost a fee.
      </p>

      <div className="space-y-4 rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
        <WalletMultiButton />
        <button
          type="button"
          onClick={() => void signIn()}
          disabled={!connected || busy}
          className="btn btn-primary"
        >
          {busy ? "Waiting for wallet…" : "Sign in with Solana"}
        </button>
        {error ? <p className="text-sm text-rose-700 dark:text-rose-300">{error}</p> : null}
        {session ? (
          <div className="space-y-2 text-sm text-emerald-700 dark:text-emerald-300">
            <p>Signed in as {user?.role}.</p>
            <Link href="/dashboard" className="underline">
              Go to dashboard
            </Link>
          </div>
        ) : null}
      </div>

      <Notice>
        Wallets without the Sign In With Solana feature fall back to connect +
        signMessage with the same domain, nonce and expiry. Hardware and mobile wallets
        are untested in Phase 0.
      </Notice>
    </div>
  );
}
