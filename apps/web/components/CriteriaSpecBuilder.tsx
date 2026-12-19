"use client";

import { useEffect, useState } from "react";

export interface CriteriaPublishPayload {
  version: number;
  criteria_uri: string;
  criteria_hash?: string;
  spec?: Record<string, unknown>;
}

interface PredicateDraft {
  type: string;
  evidence_type: string;
  label: string;
  args: string;
}

interface DeliverableDraft {
  id: string;
  label: string;
  description: string;
  required: boolean;
  evidence_types: string[];
  predicates: PredicateDraft[];
}

const EVIDENCE_TYPE_OPTIONS = [
  ["github_repository", "GitHub repository"],
  ["github_commit", "GitHub commit"],
  ["pull_request", "Pull request"],
  ["github_release", "GitHub release"],
  ["github_actions", "GitHub Actions run"],
  ["solana_transaction", "Solana transaction"],
  ["solana_program_id", "Solana program ID"],
  ["deployment_url", "Deployment URL"],
  ["api_endpoint", "API endpoint"],
  ["technical_documentation", "Technical documentation"],
  ["pdf", "PDF"],
  ["image", "Image"],
  ["video", "Video"],
  ["audit_report", "Audit report"],
  ["other", "Other"],
] as const;

const PREDICATE_OPTIONS = [
  ["evidence.present", "Evidence is present"],
  ["evidence.type_is", "Evidence type is one of"],
  ["evidence.uri_regex", "Evidence URI matches regex"],
  ["evidence.hash_equals", "Evidence SHA-256 equals"],
  ["github.exists", "GitHub resource exists"],
  ["github.pr_merged", "GitHub PR is merged"],
  ["github.actions_success", "GitHub Actions run succeeded"],
  ["github.commit_before_submission", "Commit predates submission"],
  ["github.release_published", "GitHub release is published"],
  ["solana.transaction_success", "Solana transaction succeeded"],
  ["solana.account_executable", "Solana account is executable"],
  ["solana.account_owner_is", "Solana account owner is"],
  ["solana.signer_is", "Solana signer is"],
  ["http.status_equals", "HTTP status equals"],
  ["http.status_2xx", "HTTP status is 2xx"],
  ["http.content_type_in", "HTTP content type is one of"],
  ["http.json_path_equals", "HTTP JSON path equals"],
  ["http.body_contains", "HTTP body contains text"],
  ["document.hash_matches", "Document hash matches"],
  ["document.contains_text", "Document contains text"],
] as const;

function emptyPredicate(): PredicateDraft {
  return {
    type: "evidence.present",
    evidence_type: "",
    label: "",
    args: "{}",
  };
}

function emptyDeliverable(index: number): DeliverableDraft {
  return {
    id: `deliverable-${index + 1}`,
    label: "",
    description: "",
    required: true,
    evidence_types: [],
    predicates: [emptyPredicate()],
  };
}

function solanaExample(): DeliverableDraft[] {
  return [
    {
      id: "devnet-deployment",
      label: "Program deployed and verified on Devnet",
      description: "A successful Devnet transaction and an executable program account.",
      required: true,
      evidence_types: ["solana_transaction", "solana_program_id"],
      predicates: [
        {
          type: "solana.transaction_success",
          evidence_type: "solana_transaction",
          label: "Devnet transaction succeeded",
          args: "{}",
        },
        {
          type: "solana.account_executable",
          evidence_type: "solana_program_id",
          label: "Program account is executable",
          args: "{}",
        },
      ],
    },
  ];
}

export function CriteriaSpecBuilder({
  nextVersion,
  onPublish,
}: {
  nextVersion: number;
  onPublish: (payload: CriteriaPublishPayload) => Promise<void>;
}) {
  const [mode, setMode] = useState<"structured" | "legacy">("structured");
  const [version, setVersion] = useState(nextVersion);
  const [uri, setUri] = useState("");
  const [legacyHash, setLegacyHash] = useState("");
  const [deliverables, setDeliverables] = useState<DeliverableDraft[]>([
    emptyDeliverable(0),
  ]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setVersion(nextVersion);
  }, [nextVersion]);

  function updateDeliverable(index: number, patch: Partial<DeliverableDraft>) {
    setDeliverables((current) =>
      current.map((item, position) =>
        position === index ? { ...item, ...patch } : item,
      ),
    );
  }

  function updatePredicate(
    deliverableIndex: number,
    predicateIndex: number,
    patch: Partial<PredicateDraft>,
  ) {
    setDeliverables((current) =>
      current.map((item, position) => {
        if (position !== deliverableIndex) return item;
        return {
          ...item,
          predicates: item.predicates.map((predicate, pIndex) =>
            pIndex === predicateIndex ? { ...predicate, ...patch } : predicate,
          ),
        };
      }),
    );
  }

  function toggleEvidenceType(deliverableIndex: number, value: string) {
    setDeliverables((current) =>
      current.map((item, position) => {
        if (position !== deliverableIndex) return item;
        const exists = item.evidence_types.includes(value);
        return {
          ...item,
          evidence_types: exists
            ? item.evidence_types.filter((entry) => entry !== value)
            : [...item.evidence_types, value],
        };
      }),
    );
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      if (mode === "legacy") {
        await onPublish({
          version,
          criteria_uri: uri.trim(),
          criteria_hash: legacyHash.trim(),
        });
        return;
      }
      const specDeliverables = deliverables.map((item) => {
        const predicates = item.predicates.map((predicate) => {
          let args: Record<string, unknown> = {};
          if (predicate.args.trim()) {
            try {
              const parsed = JSON.parse(predicate.args);
              if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
                throw new Error("args must be a JSON object");
              }
              args = parsed as Record<string, unknown>;
            } catch (caught) {
              throw new Error(
                `Predicate '${predicate.label || predicate.type}' args: ${
                  caught instanceof Error ? caught.message : "invalid JSON"
                }`,
              );
            }
          }
          return {
            type: predicate.type,
            ...(predicate.evidence_type
              ? { evidence_type: predicate.evidence_type }
              : {}),
            ...(predicate.label.trim() ? { label: predicate.label.trim() } : {}),
            args,
          };
        });
        return {
          id: item.id.trim(),
          ...(item.label.trim() ? { label: item.label.trim() } : {}),
          ...(item.description.trim() ? { description: item.description.trim() } : {}),
          required: item.required,
          ...(item.evidence_types.length
            ? { evidence_types: item.evidence_types }
            : {}),
          predicates,
        };
      });
      await onPublish({
        version,
        criteria_uri: uri.trim(),
        spec: { schema: 1, deliverables: specDeliverables },
      });
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not build the criteria spec.");
    }
  }

  return (
    <div className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="font-medium">Criteria templates</h3>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Publish an immutable version. A structured spec is hashed canonically
            and becomes the on-chain commitment; founders cannot edit it.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <button
            type="button"
            onClick={() => setMode("structured")}
            className={`rounded px-2 py-1 ${
              mode === "structured"
                ? "bg-cyan-500/15 text-cyan-900 dark:text-cyan-100"
                : "border border-zinc-900/[0.12] dark:border-white/10"
            }`}
          >
            Structured spec
          </button>
          <button
            type="button"
            onClick={() => setMode("legacy")}
            className={`rounded px-2 py-1 ${
              mode === "legacy"
                ? "bg-cyan-500/15 text-cyan-900 dark:text-cyan-100"
                : "border border-zinc-900/[0.12] dark:border-white/10"
            }`}
          >
            Legacy hash + URI
          </button>
        </div>
      </div>

      <form onSubmit={(event) => void submit(event)} className="mt-3 space-y-3">
        <div className="flex flex-wrap items-end gap-3">
          <label className="text-sm">
            Version
            <input
              type="number"
              min={1}
              value={version}
              onChange={(event) => setVersion(Number(event.target.value))}
              className="ml-2 w-16 rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1"
            />
          </label>
          <label className="min-w-72 flex-1 text-sm">
            Criteria URI
            <input
              value={uri}
              onChange={(event) => setUri(event.target.value)}
              placeholder="https://…/criteria.json (public reference, max 128 bytes)"
              className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-sm"
              required
            />
          </label>
        </div>

        {mode === "legacy" ? (
          <label className="block text-sm">
            Criteria SHA-256 (64 hex)
            <input
              value={legacyHash}
              onChange={(event) => setLegacyHash(event.target.value)}
              placeholder="64 hex characters"
              className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 font-mono text-xs"
              required
            />
          </label>
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <button
                type="button"
                onClick={() => setDeliverables(solanaExample())}
                className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1"
              >
                Load Devnet deployment example
              </button>
              <span className="text-zinc-500">
                The server validates the spec and computes the canonical hash.
              </span>
            </div>

            <div className="space-y-3">
              {deliverables.map((deliverable, dIndex) => (
                <div
                  key={dIndex}
                  className="rounded border border-zinc-900/[0.12] dark:border-white/10 p-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-medium uppercase tracking-wide text-zinc-500">
                      Deliverable {dIndex + 1}
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        setDeliverables((current) =>
                          current.filter((_, index) => index !== dIndex),
                        )
                      }
                      disabled={deliverables.length <= 1}
                      className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs disabled:opacity-40"
                    >
                      Remove deliverable
                    </button>
                  </div>
                  <div className="mt-2 grid gap-2 sm:grid-cols-3">
                    <label className="text-xs">
                      Id
                      <input
                        value={deliverable.id}
                        onChange={(event) =>
                          updateDeliverable(dIndex, { id: event.target.value })
                        }
                        placeholder="devnet-deployment"
                        className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 font-mono text-xs"
                        required
                      />
                    </label>
                    <label className="text-xs sm:col-span-2">
                      Label
                      <input
                        value={deliverable.label}
                        onChange={(event) =>
                          updateDeliverable(dIndex, { label: event.target.value })
                        }
                        placeholder="Program deployed on Devnet"
                        className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-sm"
                      />
                    </label>
                    <label className="text-xs sm:col-span-3">
                      Description (optional)
                      <input
                        value={deliverable.description}
                        onChange={(event) =>
                          updateDeliverable(dIndex, {
                            description: event.target.value,
                          })
                        }
                        className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-sm"
                      />
                    </label>
                  </div>
                  <label className="mt-2 flex items-center gap-2 text-xs">
                    <input
                      type="checkbox"
                      checked={deliverable.required}
                      onChange={(event) =>
                        updateDeliverable(dIndex, { required: event.target.checked })
                      }
                    />
                    Required deliverable
                  </label>

                  <div className="mt-2">
                    <p className="text-xs font-medium">Allowed evidence types</p>
                    <p className="text-[11px] text-zinc-500">
                      Leave all unchecked to allow any evidence type.
                    </p>
                    <div className="mt-1 grid gap-1 sm:grid-cols-3">
                      {EVIDENCE_TYPE_OPTIONS.map(([value, label]) => (
                        <label key={value} className="flex items-center gap-1 text-xs">
                          <input
                            type="checkbox"
                            checked={deliverable.evidence_types.includes(value)}
                            onChange={() => toggleEvidenceType(dIndex, value)}
                          />
                          {label}
                        </label>
                      ))}
                    </div>
                  </div>

                  <div className="mt-3 space-y-2">
                    <div className="flex items-center justify-between">
                      <p className="text-xs font-medium">Predicates (all must pass)</p>
                      <button
                        type="button"
                        onClick={() =>
                          updateDeliverable(dIndex, {
                            predicates: [...deliverable.predicates, emptyPredicate()],
                          })
                        }
                        className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
                      >
                        Add predicate
                      </button>
                    </div>
                    {deliverable.predicates.map((predicate, pIndex) => (
                      <div
                        key={pIndex}
                        className="grid gap-2 rounded border border-zinc-900/[0.1] dark:border-white/10 p-2 sm:grid-cols-2"
                      >
                        <label className="text-xs">
                          Predicate
                          <select
                            value={predicate.type}
                            onChange={(event) =>
                              updatePredicate(dIndex, pIndex, {
                                type: event.target.value,
                              })
                            }
                            className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
                          >
                            {PREDICATE_OPTIONS.map(([value, label]) => (
                              <option key={value} value={value}>
                                {value} — {label}
                              </option>
                            ))}
                          </select>
                        </label>
                        <label className="text-xs">
                          Evidence type (optional)
                          <select
                            value={predicate.evidence_type}
                            onChange={(event) =>
                              updatePredicate(dIndex, pIndex, {
                                evidence_type: event.target.value,
                              })
                            }
                            className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
                          >
                            <option value="">Any allowed type</option>
                            {EVIDENCE_TYPE_OPTIONS.map(([value, label]) => (
                              <option key={value} value={value}>
                                {label}
                              </option>
                            ))}
                          </select>
                        </label>
                        <label className="text-xs">
                          Label (optional)
                          <input
                            value={predicate.label}
                            onChange={(event) =>
                              updatePredicate(dIndex, pIndex, {
                                label: event.target.value,
                              })
                            }
                            className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
                          />
                        </label>
                        <label className="text-xs">
                          Args JSON (optional)
                          <input
                            value={predicate.args}
                            onChange={(event) =>
                              updatePredicate(dIndex, pIndex, {
                                args: event.target.value,
                              })
                            }
                            placeholder='{"pattern": "..."}'
                            className="mt-1 w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 font-mono text-xs"
                          />
                        </label>
                        <div className="sm:col-span-2">
                          <button
                            type="button"
                            onClick={() =>
                              updateDeliverable(dIndex, {
                                predicates: deliverable.predicates.filter(
                                  (_, index) => index !== pIndex,
                                ),
                              })
                            }
                            disabled={deliverable.predicates.length <= 1}
                            className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs disabled:opacity-40"
                          >
                            Remove predicate
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
            <button
              type="button"
              onClick={() =>
                setDeliverables((current) => [
                  ...current,
                  emptyDeliverable(current.length),
                ])
              }
              className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
            >
              Add deliverable
            </button>
          </>
        )}

        {error ? (
          <p className="text-sm text-rose-700 dark:text-rose-300">{error}</p>
        ) : null}

        <button className="btn btn-primary" type="submit">
          Publish criteria
        </button>
      </form>
    </div>
  );
}
