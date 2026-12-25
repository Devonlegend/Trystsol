import { ChevronDown } from "lucide-react";

const FAQS = [
  {
    question: "Is this investment advice?",
    answer: "No. Facts and reviews. You decide.",
  },
  {
    question: "What does “verified” mean?",
    answer:
      "The work met the published rules. It doesn’t mean the token is safe.",
  },
  {
    question: "Who reviews?",
    answer:
      "Reviewers appointed by TrystSol. They declare conflicts before every verdict.",
  },
  {
    question: "Is the money real?",
    answer: "No. Devnet test SOL only.",
  },
  {
    question: "Can a verdict be challenged?",
    answer: "Yes. The dispute and the answer stay public beside it.",
  },
];

export function Faq() {
  return (
    <section id="faq" className="section border-t border-zinc-900/[0.08] dark:border-white/[0.06]">
      <div className="container-page">
        <div className="mx-auto max-w-3xl">
          <div className="text-center">
            <p className="eyebrow">FAQ</p>
            <h2 className="mt-4 text-balance text-4xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 sm:text-5xl">
              Questions, answered.
            </h2>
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
        </div>
      </div>
    </section>
  );
}
