"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { DataOrigin, Notice, StatusBadge } from "@/components/Badges";
import { TokenLinks } from "@/components/TokenLinks";
import { apiFetch } from "@/lib/api";

interface ProjectRow {
  id: string;
  name: string;
  slug: string;
  description: string;
  website: string;
  deployment_url: string;
  category: string | null;
  application_status: string;
  lifecycle_status: string;
  data_origin: string;
  token_mint: string;
  devnet_token_mint: string;
  founder: { id: string; display_name: string };
  chain: { pda: string };
  created_at: string;
}

export default function ExplorePage() {
  const [projects, setProjects] = useState<ProjectRow[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    apiFetch<{ results: ProjectRow[] }>("/api/projects/")
      .then((data) => {
        if (!cancelled) setProjects(data.results);
      })
      .catch((caught) => {
        if (!cancelled) {
          setError(
            caught instanceof Error ? caught.message : "Could not load projects.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return projects;
    return projects.filter((project) =>
      [project.name, project.description, project.category ?? ""]
        .join(" ")
        .toLowerCase()
        .includes(needle),
    );
  }, [projects, query]);

  return (
    <div className="space-y-8">
      <header className="space-y-3">
        <p className="text-sm uppercase tracking-widest text-zinc-500">Explore</p>
        <h1 className="text-3xl font-semibold tracking-tight">
          Browse Solana project records
        </h1>
        <p className="max-w-3xl text-sm leading-6 text-zinc-600 dark:text-zinc-400">
          Public records show each project&apos;s reviewed claims, milestone evidence,
          automated facts and on-chain receipts, plus Devnet test-mode funding
          campaigns that release tranches only as verified milestones are approved.
          No wallet or sign-in is needed to read them. There are no scores, rankings
          or investment advice.
        </p>
        <div className="flex flex-wrap gap-2">
          <Link href="/preflight" className="btn btn-primary btn-sm">
            Check a token or wallet
          </Link>
          <Link href="/campaigns" className="btn btn-secondary btn-sm">
            Browse funding campaigns
          </Link>
          <Link href="/dashboard" className="btn btn-secondary btn-sm">
            I&apos;m a founder or reviewer
          </Link>
        </div>
      </header>

      <div className="flex flex-wrap items-center gap-3">
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search projects by name or description"
          className="min-w-72 flex-1 rounded border border-zinc-900/[0.12] dark:border-white/10 bg-white dark:bg-[#0b0b0e] px-3 py-2 text-sm"
        />
        <span className="text-xs text-zinc-500">
          {loading
            ? "Loading…"
            : `${filtered.length} of ${projects.length} approved project${
                projects.length === 1 ? "" : "s"
              }`}
        </span>
      </div>

      {error ? <Notice>{error}</Notice> : null}

      {!loading && !error && filtered.length === 0 ? (
        <div className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 p-6 text-sm text-zinc-600 dark:text-zinc-400">
          {projects.length === 0
            ? "No approved project records are published yet."
            : "No projects match that search."}
        </div>
      ) : null}

      <section className="grid gap-4 md:grid-cols-2">
        {filtered.map((project) => (
          <article
            key={project.id}
            className="flex flex-col rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5"
          >
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <Link
                  href={`/projects/${project.slug}`}
                  className="text-lg font-semibold underline decoration-zinc-400/40 underline-offset-4 hover:text-cyan-800 dark:hover:text-cyan-200"
                >
                  {project.name}
                </Link>
                <p className="mt-0.5 text-xs text-zinc-500">
                  {project.category || "Project"}
                  {project.founder?.display_name
                    ? ` · ${project.founder.display_name}`
                    : ""}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge value={project.application_status} />
                <DataOrigin value={project.data_origin} />
              </div>
            </div>
            <p className="mt-3 line-clamp-3 text-sm leading-6 text-zinc-600 dark:text-zinc-400">
              {project.description}
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
              {project.chain?.pda ? (
                <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-emerald-700 dark:text-emerald-300">
                  Registered on Devnet
                </span>
              ) : (
                <span className="rounded-full bg-amber-500/10 px-2 py-0.5 text-amber-800 dark:text-amber-200">
                  Off-chain record
                </span>
              )}
              {project.devnet_token_mint ? (
                <span className="rounded-full bg-cyan-500/10 px-2 py-0.5 text-cyan-800 dark:text-cyan-200">
                  Devnet token launched
                </span>
              ) : null}
              {project.token_mint ? (
                <span className="rounded-full bg-zinc-900/[0.07] dark:bg-white/[0.06] px-2 py-0.5 text-zinc-700 dark:text-zinc-300">
                  Mainnet token linked
                </span>
              ) : null}
            </div>
            {project.token_mint ? (
              <div className="mt-3 border-t border-zinc-900/[0.08] pt-3 dark:border-white/[0.06]">
                <p className="mb-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                  Inspect or trade externally
                </p>
                <TokenLinks mint={project.token_mint} chain="mainnet" compact />
              </div>
            ) : null}
            <div className="mt-auto flex flex-wrap gap-2 pt-5">
              <Link href={`/projects/${project.slug}`} className="btn btn-primary btn-sm">
                Read the record
              </Link>
              <Link
                href={
                  project.devnet_token_mint
                    ? `/preflight?chain=devnet&project=${project.slug}&mint=${project.devnet_token_mint}`
                    : `/preflight?chain=devnet&project=${project.slug}`
                }
                className="btn btn-secondary btn-sm"
              >
                {project.devnet_token_mint ? "Pre-flight token" : "Pre-flight"}
              </Link>
              {project.founder?.id ? (
                <Link
                  href={`/builders/${project.founder.id}`}
                  className="btn btn-secondary btn-sm"
                >
                  Builder passport
                </Link>
              ) : null}
              {project.website ? (
                <a
                  href={project.website}
                  target="_blank"
                  rel="noreferrer"
                  className="btn btn-secondary btn-sm"
                >
                  Website
                </a>
              ) : null}
            </div>
          </article>
        ))}
      </section>
    </div>
  );
}
