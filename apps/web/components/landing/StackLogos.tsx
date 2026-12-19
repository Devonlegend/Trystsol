import {
  Anchor,
  Database,
  Server,
  Triangle,
} from "lucide-react";

import { GitHubMark } from "@/components/icons/GitHubMark";

function SolanaMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" aria-hidden>
      <path d="M6.2 16.7h11.1l2.1-2.4H8.3l-2.1 2.4Z" fill="currentColor" />
      <path
        d="M6.2 10.7h11.1l2.1-2.4H8.3l-2.1 2.4Z"
        fill="currentColor"
        opacity="0.7"
      />
      <path
        d="M6.2 4.7h11.1l2.1 2.4H8.3L6.2 4.7Z"
        fill="currentColor"
        opacity="0.5"
      />
    </svg>
  );
}

type StackIcon = React.ComponentType<{ className?: string }>;

const STACK: Array<{ label: string; Icon: StackIcon }> = [
  { label: "Solana", Icon: SolanaMark },
  { label: "Anchor", Icon: Anchor },
  { label: "Next.js", Icon: Triangle },
  { label: "Django", Icon: Server },
  { label: "PostgreSQL", Icon: Database },
  { label: "GitHub Actions", Icon: GitHubMark },
];

export function StackLogos() {
  return (
    <section className="border-y border-zinc-900/[0.08] dark:border-white/[0.06] bg-zinc-900/[0.02] dark:bg-white/[0.01]">
      <div className="container-page py-14">
        <p className="eyebrow text-center">Built on the stack these records depend on</p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-x-10 gap-y-6 sm:gap-x-14">
          {STACK.map(({ label, Icon }) => (
            <div
              key={label}
              className="flex items-center gap-2 text-zinc-500 transition hover:text-cyan-700 dark:hover:text-cyan-300"
            >
              <Icon className="size-5" aria-hidden />
              <span className="text-sm font-medium">{label}</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
