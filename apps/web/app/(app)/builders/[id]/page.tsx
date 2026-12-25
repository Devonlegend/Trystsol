"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";

import { DataOrigin, Notice } from "@/components/Badges";
import { apiFetch } from "@/lib/api";

interface GitHubProof {
  repo_url: string;
  repo_owner: string;
  repo_name: string;
  github_login: string;
  proof_method: string;
  verified_at: string;
  caveat: string;
}

interface Passport {
  builder: { id: string; display_name: string };
  verified_milestones: number;
  projects_with_verified_milestones: number;
  proven_repositories: number;
  github_repos: ({ project: { id: string; name: string; slug: string } } & GitHubProof)[];
  entries: {
    project: { id: string; name: string; slug: string };
    role: string;
    milestone: {
      id: string;
      title: string;
      round: number;
      verified_at: string;
      chain: { pda: string; signature: string; slot: number | null };
    };
    reviews: {
      decision: string;
      reviewer_wallet: string;
      created_at: string;
      chain_signature: string;
    }[];
    github: GitHubProof | null;
  }[];
  generated_at: string;
  notice: string;
  github_caveat: string;
}

export default function BuilderPassportPage() {
  const params = useParams<{ id: string }>();
  const userId = Array.isArray(params.id) ? params.id[0] : params.id;
  const [passport, setPassport] = useState<Passport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    if (!userId) return;
    apiFetch<Passport>(`/api/passport/${userId}/`)
      .then(setPassport)
      .catch((caught) =>
        setError(caught instanceof Error ? caught.message : "Builder not found."),
      );
  }, [userId]);

  useEffect(() => {
    load();
  }, [load]);

  if (error) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">What this builder shipped</h1>
        <Notice>{error}</Notice>
      </div>
    );
  }
  if (!passport) return <p className="text-zinc-600 dark:text-zinc-400">Loading…</p>;

  return (
    <div className="space-y-8">
      <header className="space-y-2">
        <p className="text-sm uppercase tracking-widest text-zinc-500">
          Builder Passport
        </p>
        <h1 className="text-3xl font-semibold">What this builder shipped</h1>
        <p className="text-zinc-700 dark:text-zinc-300">
          Verified milestones only. No score.
        </p>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          {passport.builder.display_name} · {passport.verified_milestones} verified
          milestone(s) across {passport.projects_with_verified_milestones} project(s)
          {passport.proven_repositories > 0
            ? ` · ${passport.proven_repositories} proven repository(ies)`
            : ""}
          .
        </p>
        <DataOrigin value="devnet" />
      </header>

      <Notice>{passport.notice}</Notice>

      {passport.github_repos.length > 0 ? (
        <section className="space-y-2">
          <h2 className="text-lg font-semibold">Proven repositories</h2>
          <ul className="space-y-1 text-sm">
            {passport.github_repos.map((repo) => (
              <li key={`${repo.project.id}:${repo.repo_url}`}>
                <a
                  href={repo.repo_url}
                  target="_blank"
                  rel="noreferrer"
                  className="underline"
                >
                  {repo.repo_owner}/{repo.repo_name}
                </a>{" "}
                <span className="text-xs text-zinc-500">
                  for{" "}
                  <Link href={`/projects/${repo.project.slug}`} className="underline">
                    {repo.project.name}
                  </Link>{" "}
                  · verified {new Date(repo.verified_at).toLocaleDateString()}
                  {repo.github_login ? ` · repo owner ${repo.github_login}` : ""}
                </span>
              </li>
            ))}
          </ul>
          <p className="text-xs text-zinc-500">{passport.github_caveat}</p>
        </section>
      ) : null}

      {passport.entries.length === 0 ? (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">No verified milestones yet.</p>
      ) : null}

      {passport.entries.map((entry) => (
        <article key={entry.milestone.id} className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <Link href={`/projects/${entry.project.slug}`} className="font-semibold underline">
                {entry.project.name}
              </Link>
              <p className="text-sm text-zinc-700 dark:text-zinc-300">{entry.milestone.title}</p>
            </div>
            <span className="text-xs text-zinc-500">
              round {entry.milestone.round} · verified{" "}
              {new Date(entry.milestone.verified_at).toLocaleDateString()}
            </span>
          </div>
          {entry.github ? (
            <p className="mt-2 text-xs text-zinc-600 dark:text-zinc-400">
              Repository:{" "}
              <a
                href={entry.github.repo_url}
                target="_blank"
                rel="noreferrer"
                className="underline"
              >
                {entry.github.repo_owner}/{entry.github.repo_name}
              </a>{" "}
              · control proven {new Date(entry.github.verified_at).toLocaleDateString()}
            </p>
          ) : null}
          <ul className="mt-2 space-y-1 text-xs text-zinc-600 dark:text-zinc-400">
            {entry.reviews.map((review) => (
              <li key={`${review.created_at}:${review.reviewer_wallet}`}>
                {review.decision} · reviewer {review.reviewer_wallet.slice(0, 6)}…
                {review.reviewer_wallet.slice(-4)} ·{" "}
                {review.chain_signature ? (
                  <a
                    href={`https://explorer.solana.com/tx/${review.chain_signature}?cluster=devnet`}
                    target="_blank"
                    rel="noreferrer"
                    className="underline"
                  >
                    source
                  </a>
                ) : (
                  "no source"
                )}
              </li>
            ))}
          </ul>
        </article>
      ))}
    </div>
  );
}
