import { ArrowRight, Coins, Send } from "lucide-react";
import Link from "next/link";

import { HeroBackdrop } from "@/components/HeroBackdrop";
import { Faq } from "@/components/landing/Faq";
import { HeroCheckForm } from "@/components/landing/HeroCheckForm";
import { HeroMockup } from "@/components/landing/HeroMockup";

const STEPS = [
  {
    number: "01",
    title: "Ship it.",
    description: "Post your evidence against rules set up front.",
  },
  {
    number: "02",
    title: "Get checked.",
    description:
      "A reviewer declares conflicts, then says yes or no. In public.",
  },
  {
    number: "03",
    title: "Unlock funds.",
    description: "Verified work releases the next slice. Devnet test SOL only.",
  },
];

const PRODUCT_LAYERS = [
  { label: "Said", description: "what the founder claims." },
  { label: "Seen", description: "what the chain and GitHub show." },
  { label: "Checked", description: "what a reviewer verified." },
];

export default function HomePage() {
  return (
    <>
      <section className="relative isolate flex min-h-[calc(100svh-4.5rem)] items-center overflow-hidden">
        <HeroBackdrop />
        <div className="container-page relative z-10 w-full py-16 sm:py-20">
          <div className="mx-auto max-w-3xl text-center">
            <span className="chip">Devnet test mode</span>
            <h1 className="mt-6 pb-2 text-balance text-[clamp(3.25rem,8vw,6rem)] font-semibold leading-[1.02] tracking-[-0.045em] text-gradient text-glow">
              Proof, then funding.
            </h1>

            <p className="mx-auto mt-3 max-w-xl text-lg leading-8 text-zinc-600 dark:text-zinc-400 sm:text-xl">
              Anyone can launch a token. Few show the work. Paste one in and see
              what the chain says.
            </p>

            <div className="mx-auto mt-8 max-w-xl">
              <HeroCheckForm />
            </div>

            <p className="mt-4 text-sm text-zinc-500 dark:text-zinc-500">
              No wallet needed. Read-only.
            </p>

            <Link
              href="/explore"
              className="mt-6 inline-flex items-center gap-2 text-sm font-medium text-zinc-600 transition hover:text-cyan-900 dark:text-zinc-400 dark:hover:text-cyan-100"
            >
              See who&apos;s shipping
              <ArrowRight className="size-4" aria-hidden />
            </Link>
          </div>
        </div>
      </section>

      <section className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
        <div className="container-page">
          <div className="mx-auto max-w-3xl">
            <p className="eyebrow">The problem</p>
            <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
              Promises are cheap.
            </h2>
            <p className="mt-5 text-lg leading-8 text-zinc-600 dark:text-zinc-400">
              Researchers checked 100,063 new Solana tokens from early 2025. They
              flagged 76,469 as rug pulls.
            </p>
            <p className="mt-4 text-lg leading-8 text-zinc-600 dark:text-zinc-400">
              A roadmap is a promise. A follower count is noise. Ask what actually
              shipped.
            </p>
            <p className="mt-6 text-xs leading-5 text-zinc-500 dark:text-zinc-500">
              Source:{" "}
              <a
                href="https://arxiv.org/abs/2603.24625"
                target="_blank"
                rel="noreferrer"
                className="underline decoration-zinc-400/60 underline-offset-2 hover:text-cyan-800 dark:hover:text-cyan-200"
              >
                SolRugDetector preprint
              </a>
              , tokens on Orca, Raydium and Meteora, H1 2025.
            </p>
          </div>
        </div>
      </section>

      <section
        id="product"
        className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]"
      >
        <div className="container-page">
          <div className="mx-auto max-w-3xl text-center">
            <p className="eyebrow">The product</p>
            <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
              Said. Seen. Checked.
            </h2>
            <ul className="mt-8 grid gap-3 text-left sm:grid-cols-3">
              {PRODUCT_LAYERS.map((layer) => (
                <li
                  key={layer.label}
                  className="rounded-xl border border-zinc-900/[0.1] bg-zinc-900/[0.03] px-4 py-3 text-sm leading-6 text-zinc-600 dark:border-white/[0.08] dark:bg-white/[0.02] dark:text-zinc-400"
                >
                  <span className="font-semibold text-zinc-900 dark:text-zinc-100">
                    {layer.label}:
                  </span>{" "}
                  {layer.description}
                </li>
              ))}
            </ul>
          </div>

          <HeroMockup />
        </div>
      </section>

      <section
        id="how-it-works"
        className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]"
      >
        <div className="container-page">
          <div className="mx-auto max-w-2xl text-center">
            <p className="eyebrow">How it works</p>
            <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
              Ship. Prove. Unlock.
            </h2>
          </div>

          <div className="mt-12 grid gap-4 md:grid-cols-3">
            {STEPS.map((step) => (
              <article
                key={step.number}
                className="relative overflow-hidden rounded-xl border border-zinc-900/[0.1] bg-zinc-900/[0.03] p-6 dark:border-white/[0.08] dark:bg-white/[0.02]"
              >
                <div
                  className="pointer-events-none absolute -right-10 -top-10 size-32 rounded-full bg-cyan-400/[0.08] blur-2xl"
                  aria-hidden
                />
                <span className="font-mono text-xs text-zinc-500 dark:text-zinc-500">
                  {step.number}
                </span>
                <h3 className="mt-6 text-xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-100">
                  {step.title}
                </h3>
                <p className="mt-2 text-sm leading-6 text-zinc-600 dark:text-zinc-400">
                  {step.description}
                </p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section
        id="doors"
        className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]"
      >
        <div className="container-page grid gap-4 md:grid-cols-2">
          <article className="flex flex-col rounded-xl border border-cyan-700/[0.35] bg-gradient-to-b from-cyan-400/[0.1] to-transparent p-6 dark:border-cyan-300/20 sm:p-8">
            <span className="grid size-10 place-items-center rounded-lg border border-cyan-700/[0.3] bg-cyan-400/[0.06] text-cyan-800 dark:border-cyan-300/20 dark:text-cyan-200">
              <Send className="size-4" aria-hidden />
            </span>
            <h2 className="mt-6 text-3xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-4xl">
              Building?
            </h2>
            <p className="mt-3 text-lg leading-8 text-zinc-600 dark:text-zinc-400">
              Show the work. Let your commits do the pitching.
            </p>
            <div className="mt-8 pt-2">
              <Link href="/dashboard" className="btn btn-primary btn-lg">
                Put your project up
                <ArrowRight className="size-4" aria-hidden />
              </Link>
            </div>
          </article>

          <article className="flex flex-col rounded-xl border border-zinc-900/[0.1] bg-zinc-900/[0.03] p-6 dark:border-white/[0.08] dark:bg-white/[0.02] sm:p-8">
            <span className="grid size-10 place-items-center rounded-lg border border-zinc-900/[0.12] bg-zinc-900/[0.03] text-zinc-700 dark:border-white/[0.1] dark:bg-white/[0.04] dark:text-zinc-200">
              <Coins className="size-4" aria-hidden />
            </span>
            <h2 className="mt-6 text-3xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-4xl">
              Backing?
            </h2>
            <p className="mt-3 text-lg leading-8 text-zinc-600 dark:text-zinc-400">
              Back the receipts, not the hype.
            </p>
            <div className="mt-8 pt-2">
              <Link href="/campaigns" className="btn btn-secondary btn-lg">
                See campaigns (test mode)
                <ArrowRight className="size-4" aria-hidden />
              </Link>
            </div>
          </article>
        </div>
      </section>

      <section className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
        <div className="container-page">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
              No score. On purpose.
            </h2>
            <p className="mx-auto mt-5 max-w-xl text-lg leading-8 text-zinc-600 dark:text-zinc-400">
              A number hides the doubt. We show you the facts, and what we
              don&apos;t know.
            </p>
          </div>
        </div>
      </section>

      <Faq />

      <section className="relative overflow-hidden border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
        <div className="container-page relative py-20 text-center sm:py-24">
          <div
            className="pointer-events-none absolute left-1/2 top-1/2 h-64 w-[52rem] max-w-[95vw] -translate-x-1/2 -translate-y-1/2 rounded-full bg-cyan-400/[0.1] blur-[110px]"
            aria-hidden
          />
          <div className="relative mx-auto max-w-2xl">
            <h2 className="text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
              Don&apos;t take their word for it.
            </h2>
            <div className="mt-8">
              <Link href="/preflight" className="btn btn-primary btn-lg">
                Check a token
                <ArrowRight className="size-4" aria-hidden />
              </Link>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
