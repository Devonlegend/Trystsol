import { ChevronDown } from "lucide-react";

const FAQS = [
  {
    question: "Is TrystSol investment advice?",
    answer:
      "No. TrystSol does not provide investment advice, buy or avoid signals, safety ratings or rankings. Verification means the published criteria were met at review time. It is not a prediction that a project will succeed, and it is not a statement that a token is safe.",
  },
  {
    question: "What does “verified” actually mean?",
    answer:
      "A founder submits evidence against a published, versioned criteria document. An admin-appointed reviewer checks that evidence and records verify or reject. The verdict, the evidence hash, the reviewer wallet and the transaction are published together. “Verified” only means those criteria were met on that round.",
  },
  {
    question: "Who reviews the milestones?",
    answer:
      "Reviewers are appointed by the admin and recorded on-chain. In every round, a reviewer must first declare whether they have a conflict of interest. If they declare one, they cannot issue a verdict for that round. Reviewer comments are published with the outcome.",
  },
  {
    question: "What is automated, and what is merely declared?",
    answer:
      "Automated facts come from sources such as Solana RPC, GitHub, Jupiter and deployment checks. Every fact carries its source, fetch time and caveat. Team, insider, treasury, vesting and wallet labels are founder declarations; TrystSol compares them with observed balances but does not infer ownership or intent.",
  },
  {
    question: "Does TrystSol score or rank projects?",
    answer:
      "No. There is no score, league table, safety grade or recommendation. Decision pages show reviewed claims and automated facts next to each other so a reader can inspect the record directly. The absence of a number is deliberate.",
  },
  {
    question: "How does milestone-gated funding work?",
    answer:
      "Founders publish a campaign with 1–5 tranches tied to on-chain milestones. Supporters pledge Devnet SOL into a campaign vault. It is keep-what-you-raise: verified milestones release pro-rata from the vault once the milestone’s assigned reviewers approve the release on-chain (an M-of-N reviewer multisig). A 2% sandbox fee is taken from each released tranche, and the rest goes to the founder.",
  },
  {
    question: "Is the funding real money?",
    answer:
      "No. The funding loop is a Devnet test-mode sandbox using valueless test SOL only. TrystSol does not hold real-value funds, and real-money funding, custody or Mainnet are out of scope until legal advice and an explicit decision. Anything labelled test-mode is a demonstration, not an investment product.",
  },
  {
    question: "What happens if a funded milestone is rejected?",
    answer:
      "Nothing refunds automatically. The founder can resubmit the milestone for review while the campaign remains active. Supporters can also cast a refund vote weighted by contribution (a strict majority of contributed weight opens pro-rata refunds for the remaining vault), or the registry admin can open refunds directly. Each contribution can be claimed once.",
  },
  {
    question: "What fee does TrystSol charge?",
    answer:
      "In the Devnet sandbox, 2% of each released tranche goes to the fee recipient; contributions themselves carry no fee and the un-released vault balance is refundable pro-rata if refunds open. Fees on real-money campaigns are not enabled and would require a separate decision.",
  },
  {
    question: "Which chain is this on?",
    answer:
      "Everything runs on Solana Devnet. Project approvals, reviewer appointments, criteria templates, milestone submissions, verdicts, disputes and the milestone-gated funding sandbox are recorded there, with test SOL only. Mainnet and real-money flows are out of scope.",
  },
  {
    question: "Can a verdict be disputed?",
    answer:
      "Yes. Verdicts are immutable, but a dispute can be filed and resolved. The resolution is published next to the original verdict, so both the outcome and the challenge remain visible rather than rewriting history.",
  },
];

export function Faq() {
  return (
    <section id="faq" className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
      <div className="container-page">
        <div className="mx-auto max-w-3xl">
          <div className="text-center">
            <p className="eyebrow">Questions and answers</p>
            <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
              Limits are part of the record.
            </h2>
            <p className="mt-5 text-lg leading-8 text-zinc-600 dark:text-zinc-400">
              What TrystSol proves, what it merely observes, and what it refuses to
              claim.
            </p>
          </div>

          <div className="mt-12 overflow-hidden rounded-xl border border-zinc-900/[0.1] dark:border-white/[0.08] bg-zinc-900/[0.03] dark:bg-white/[0.02]">
            {FAQS.map((item, index) => (
              <details
                key={item.question}
                className="group border-b border-zinc-900/[0.08] dark:border-white/[0.06] last:border-b-0"
              >
                <summary className="flex cursor-pointer list-none items-center gap-4 px-5 py-4 text-left transition hover:bg-zinc-900/[0.04] dark:hover:bg-white/[0.03] [&::-webkit-details-marker]:hidden">
                  <span className="font-mono text-[11px] text-zinc-500 dark:text-zinc-600">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <span className="flex-1 text-sm font-medium text-zinc-800 dark:text-zinc-200">
                    {item.question}
                  </span>
                  <ChevronDown
                    className="size-4 shrink-0 text-zinc-500 transition group-open:rotate-180"
                    aria-hidden
                  />
                </summary>
                <div className="px-5 pb-5 pl-12 text-sm leading-6 text-zinc-600 dark:text-zinc-400">
                  {item.answer}
                </div>
              </details>
            ))}
          </div>

          <p className="mt-6 text-center text-xs text-zinc-500 dark:text-zinc-600">
            More detail lives in the product itself: every decision page shows its
            notices, caveats and source links.
          </p>
        </div>
      </div>
    </section>
  );
}
