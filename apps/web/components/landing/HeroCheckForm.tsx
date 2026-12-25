"use client";

import { ScanSearch } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

export function HeroCheckForm() {
  const router = useRouter();
  const [address, setAddress] = useState("");

  function submit(event: React.FormEvent) {
    event.preventDefault();
    const trimmed = address.trim();
    if (!trimmed) return;

    const params = new URLSearchParams({
      chain: "mainnet",
      address: trimmed,
    });
    router.push(`/preflight?${params.toString()}`);
  }

  return (
    <form
      onSubmit={submit}
      className="flex flex-col gap-2 rounded-xl border border-zinc-900/[0.12] bg-white/85 p-2 shadow-[0_20px_60px_-30px_rgba(0,0,0,0.35)] backdrop-blur transition focus-within:border-cyan-600/50 dark:border-white/[0.1] dark:bg-[#0b0b0e]/85 dark:focus-within:border-cyan-300/40 sm:flex-row"
    >
      <label htmlFor="hero-address" className="sr-only">
        Mint or wallet address
      </label>
      <input
        id="hero-address"
        name="address"
        value={address}
        onChange={(event) => setAddress(event.target.value)}
        required
        autoComplete="off"
        spellCheck={false}
        placeholder="Paste a mint or wallet address"
        className="h-11 min-w-0 flex-1 rounded-lg border-0 bg-transparent px-4 font-mono text-sm text-zinc-900 placeholder:text-zinc-500 focus:outline-none dark:text-zinc-100"
      />
      <button type="submit" className="btn btn-primary btn-lg shrink-0">
        Check it
        <ScanSearch className="size-4" aria-hidden />
      </button>
    </form>
  );
}
