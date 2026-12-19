"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useConnection, useWallet } from "@solana/wallet-adapter-react";

import { AdminModerationPanel } from "@/components/AdminModerationPanel";
import { DataOrigin, Notice, StatusBadge } from "@/components/Badges";
import {
  CriteriaSpecBuilder,
  type CriteriaPublishPayload,
} from "@/components/CriteriaSpecBuilder";
import { apiFetch, refreshCurrentUser } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { sendIntent, type Intent } from "@/lib/chain";

interface ProjectMilestone {
  id: string;
  title: string;
  status: string;
  deadline: string;
  current_round: number;
  required_approvals: number;
  chain_pda: string;
}

interface ProjectSummary {
  id: string;
  name: string;
  slug: string;
  description: string;
  application_status: string;
  lifecycle_status: string;
  data_origin: string;
  devnet_token_mint?: string;
  chain: { pda: string; signature: string; slot: number | null };
  milestones?: ProjectMilestone[];
}

interface ReviewerRow {
  id: string;
  wallet_address: string;
  active: boolean;
  display_name: string;
  onchain_pda: string;
}

interface CriteriaRow {
  id: string;
  version: number;
  criteria_uri: string;
  criteria_hash: string;
  spec?: Record<string, unknown>;
  onchain_pda: string;
}

interface DisputeRow {
  id: string;
  status: string;
  reason: string;
  resolution: string;
  created_at: string;
  filed_by: string;
  project: { id: string; name: string; slug: string };
  milestone: { id: string; title: string };
  review_id: string;
}

interface AssignmentRow {
  milestone_id: string;
  title: string;
  status: string;
  round: number;
  required_approvals: number;
  deadline: string;
  conflict_declaration: {
    id: string;
    round: number;
    has_conflict: boolean;
    details: string;
    declared_at: string;
  } | null;
  conflict_declaration_required: boolean;
  project: { id: string; name: string; slug: string };
}

interface ValidationCheck {
  key: string;
  label: string;
  status: string;
  detail: string;
}

interface ValidationEvidence {
  evidence_id: string;
  kind: string;
  evidence_type: string;
  uri: string;
  status: string;
  validator: string;
  summary: string;
  checks: ValidationCheck[];
  source: string;
  source_url: string;
  fetched_at: string | null;
  validated_at: string | null;
}

interface ValidationRound {
  round: number;
  overall: string;
  evidence: ValidationEvidence[];
  notice: string;
}

interface ValidationReport {
  milestone_id: string;
  overall: string;
  rounds: ValidationRound[];
  notice: string;
}

export default function DashboardPage() {
  const { connection } = useConnection();
  const { wallet, publicKey } = useWallet();
  const { session, user, signOut } = useAuth();

  const [founderProjects, setFounderProjects] = useState<ProjectSummary[]>([]);
  const [adminProjects, setAdminProjects] = useState<ProjectSummary[]>([]);
  const [reviewers, setReviewers] = useState<ReviewerRow[]>([]);
  const [assignments, setAssignments] = useState<AssignmentRow[]>([]);
  const [criteria, setCriteria] = useState<CriteriaRow[]>([]);
  const [adminDisputes, setAdminDisputes] = useState<DisputeRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [website, setWebsite] = useState("");
  const [reviewerWallet, setReviewerWallet] = useState("");
  const [criteriaVersion, setCriteriaVersion] = useState(1);
  const [reviewComments, setReviewComments] = useState<Record<string, string>>({});
  const [conflictFlags, setConflictFlags] = useState<Record<string, boolean>>({});
  const [conflictDetails, setConflictDetails] = useState<Record<string, string>>({});
  const [validationReports, setValidationReports] = useState<
    Record<string, ValidationReport | null>
  >({});
  const [disputeResolutions, setDisputeResolutions] = useState<Record<string, string>>({});

  const canSign = Boolean(publicKey && wallet?.adapter);

  const load = useCallback(async () => {
    if (!user) return;
    setError(null);
    setLoading(true);
    try {
      const founder = await apiFetch<{ results: ProjectSummary[] }>("/api/founders/projects/");
      setFounderProjects(founder.results);
      if (user.is_admin || user.role === "admin") {
        const admin = await apiFetch<{ results: ProjectSummary[] }>(
          "/api/admin/projects/?status=submitted",
        );
        setAdminProjects(admin.results);
        const registry = await apiFetch<{ results: ReviewerRow[] }>("/api/admin/reviewers/");
        setReviewers(registry.results);
      } else {
        setAdminProjects([]);
        setReviewers([]);
      }
      const reviewerRows = await apiFetch<{ results: AssignmentRow[] }>(
        "/api/reviewer/assignments/",
      );
      setAssignments(reviewerRows.results);
      const openAssignments = reviewerRows.results.filter(
        (row) => row.status === "submitted" || row.status === "under_review",
      );
      const reportEntries = await Promise.all(
        openAssignments.map(async (row) => {
          try {
            const report = await apiFetch<ValidationReport>(
              `/api/milestones/${row.milestone_id}/validation/`,
            );
            return [row.milestone_id, report] as const;
          } catch {
            return [row.milestone_id, null] as const;
          }
        }),
      );
      setValidationReports(Object.fromEntries(reportEntries));
      const criteriaRows = await apiFetch<{ results: CriteriaRow[] }>("/api/criteria/");
      setCriteria(criteriaRows.results);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not load dashboard.");
    } finally {
      setLoading(false);
    }
  }, [user]);

  const refreshValidation = useCallback(async (milestoneId: string) => {
    try {
      const report = await apiFetch<ValidationReport>(
        `/api/milestones/${milestoneId}/validation/`,
      );
      setValidationReports((current) => ({ ...current, [milestoneId]: report }));
    } catch {
      // The report is optional UI; a failed refresh keeps the previous one.
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function signAndConfirm(intent: Intent | null | undefined) {
    if (!intent) return;
    if (!wallet?.adapter) throw new Error("Connect a wallet before signing.");
    await sendIntent(intent, wallet.adapter as any, connection);
  }

  async function run(action: () => Promise<void>) {
    setError(null);
    setMessage(null);
    try {
      await action();
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Action failed.");
    }
  }

  async function createProject(event: React.FormEvent) {
    event.preventDefault();
    await run(async () => {
      await apiFetch("/api/projects/", {
        method: "POST",
        body: JSON.stringify({ name, description, website }),
      });
      setName("");
      setDescription("");
      setWebsite("");
      setMessage("Project created as a draft. Submit it for admin review next.");
    });
  }

  if (!session) {
    return (
      <div className="mx-auto max-w-xl space-y-4">
        <h1 className="text-3xl font-semibold">Dashboard</h1>
        <Notice>Sign in with a wallet to continue.</Notice>
        <Link href="/login" className="inline-block underline">
          Go to sign-in
        </Link>
      </div>
    );
  }

  const isAdmin = Boolean(user?.is_admin || user?.role === "admin");

  return (
    <div className="space-y-10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Dashboard</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400">
            Role: {user?.role} · Wallet {publicKey?.toBase58().slice(0, 6) ?? "not connected"}
            {publicKey ? "…" : ""}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => void run(refreshCurrentUser)}
            className="rounded-md border border-zinc-900/[0.12] dark:border-white/10 px-3 py-1.5 text-sm hover:bg-zinc-900/[0.07] dark:hover:bg-white/[0.06]"
          >
            Refresh role
          </button>
          {loading ? <span className="text-sm text-zinc-500">Loading…</span> : null}
        </div>
      </div>

      {error ? (
        <div className="rounded-md border border-rose-600/[0.4] dark:border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
          {error}
        </div>
      ) : null}
      {message ? (
        <div className="rounded-md border border-emerald-600/[0.4] dark:border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
          {message}
        </div>
      ) : null}
      {!canSign ? (
        <Notice>Connect the wallet that owns this role before signing any transaction.</Notice>
      ) : null}

      {(user?.role === "founder" || isAdmin) ? (
        <section className="space-y-4">
          <h2 className="text-xl font-semibold">Founder</h2>
          <form onSubmit={createProject} className="space-y-3 rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
            <h3 className="font-medium">Register a project</h3>
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Project name"
              required
              className="w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2"
            />
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="What the project is building (at least 20 characters)"
              required
              rows={3}
              className="w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2"
            />
            <input
              value={website}
              onChange={(event) => setWebsite(event.target.value)}
              placeholder="https://… (optional)"
              className="w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2"
            />
            <button className="btn btn-primary" type="submit">
              Create draft
            </button>
          </form>

          <div className="space-y-3">
            {founderProjects.length === 0 ? (
              <p className="text-sm text-zinc-600 dark:text-zinc-400">No projects yet.</p>
            ) : null}
            {founderProjects.map((project) => (
              <div key={project.id} className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <Link href={`/projects/${project.slug}`} className="font-medium underline">
                      {project.name}
                    </Link>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-zinc-600 dark:text-zinc-400">
                      <StatusBadge value={project.application_status} />
                      <DataOrigin value={project.data_origin} />
                      {project.chain.pda ? (
                        <span className="text-emerald-600 dark:text-emerald-400">Registered on Devnet</span>
                      ) : (
                        <span className="text-amber-700 dark:text-amber-300">Not registered on-chain yet</span>
                      )}
                      {project.devnet_token_mint ? (
                        <span className="text-cyan-700 dark:text-cyan-300">
                          Devnet token launched
                        </span>
                      ) : null}
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {project.application_status === "draft" ||
                    project.application_status === "rejected" ? (
                      <button
                        type="button"
                        onClick={() =>
                          void run(async () => {
                            await apiFetch(`/api/projects/${project.id}/submit/`, { method: "POST" });
                            setMessage("Application submitted for admin review.");
                          })
                        }
                        className="btn btn-secondary btn-sm"
                      >
                        Submit application
                      </button>
                    ) : null}
                    <Link
                      href={`/dashboard/projects/${project.id}`}
                      className="btn btn-secondary btn-sm"
                    >
                      Manage
                    </Link>
                  </div>
                </div>
                {project.milestones?.length ? (
                  <ul className="mt-3 space-y-1 text-sm text-zinc-700 dark:text-zinc-300">
                    {project.milestones.map((milestone) => (
                      <li key={milestone.id} className="flex flex-wrap items-center gap-2">
                        <span>{milestone.title}</span>
                        <StatusBadge value={milestone.status} />
                        <span className="text-xs text-zinc-500">
                          round {milestone.current_round} · {milestone.required_approvals} approval(s)
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {isAdmin ? (
        <section className="space-y-4">
          <h2 className="text-xl font-semibold">Admin</h2>
          <div className="space-y-3">
            {adminProjects.length === 0 ? (
              <p className="text-sm text-zinc-600 dark:text-zinc-400">No applications awaiting a decision.</p>
            ) : null}
            {adminProjects.map((project) => (
              <div key={project.id} className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-medium">{project.name}</p>
                    <p className="mt-1 max-w-2xl text-sm text-zinc-600 dark:text-zinc-400">{project.description}</p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        void run(async () => {
                          const response = await apiFetch<any>(
                            `/api/projects/${project.id}/decision/`,
                            {
                              method: "POST",
                              body: JSON.stringify({ decision: "approve", notes: "" }),
                            },
                          );
                          await signAndConfirm(response.intent);
                          setMessage("Project approved and registered on Devnet.");
                        })
                      }
                      className="btn btn-primary btn-sm"
                    >
                      Approve + register
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        void run(async () => {
                          await apiFetch(`/api/projects/${project.id}/decision/`, {
                            method: "POST",
                            body: JSON.stringify({ decision: "reject", notes: "" }),
                          });
                          setMessage("Project rejected. Rejections are published like approvals.");
                        })
                      }
                      className="btn btn-secondary btn-sm"
                    >
                      Reject
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <CriteriaSpecBuilder
            nextVersion={criteriaVersion}
            onPublish={async (payload: CriteriaPublishPayload) => {
              await run(async () => {
                const response = await apiFetch<any>("/api/admin/criteria/", {
                  method: "POST",
                  body: JSON.stringify(payload),
                });
                await signAndConfirm(response.intent);
                setCriteriaVersion(payload.version + 1);
                setMessage("Criteria template published on Devnet.");
              });
            }}
          />

          <div className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
            <h3 className="font-medium">Published criteria</h3>
            <ul className="mt-3 space-y-1 text-sm">
              {criteria.map((row) => (
                <li key={row.id} className="flex flex-wrap items-center gap-2">
                  <span>v{row.version}</span>
                  <a href={row.criteria_uri} className="underline" target="_blank" rel="noreferrer">
                    {row.criteria_uri}
                  </a>
                  {row.spec && Object.keys(row.spec).length ? (
                    <span className="rounded-full bg-cyan-500/10 px-2 py-0.5 text-[11px] text-cyan-800 dark:text-cyan-200">
                      structured
                    </span>
                  ) : null}
                  <StatusBadge value={row.onchain_pda ? "verified" : "pending"} />
                </li>
              ))}
            </ul>
          </div>

          <AdminModerationPanel />

          <div className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
            <h3 className="font-medium">Disputes</h3>
            <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
              Verdicts are immutable; resolutions are published next to them.
            </p>
            {adminDisputes.length === 0 ? (
              <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">No disputes filed.</p>
            ) : null}
            <ul className="mt-3 space-y-3 text-sm">
              {adminDisputes.map((dispute) => (
                <li key={dispute.id} className="rounded border border-zinc-900/[0.12] dark:border-white/10 p-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge value={dispute.status} />
                    <span className="font-medium">
                      {dispute.project.name} · {dispute.milestone.title}
                    </span>
                    <span className="text-xs text-zinc-500">
                      filed by {dispute.filed_by}
                    </span>
                  </div>
                  <p className="mt-1">{dispute.reason}</p>
                  {dispute.resolution ? (
                    <p className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">
                      Resolution: {dispute.resolution}
                    </p>
                  ) : (
                    <div className="mt-2 flex flex-wrap gap-2">
                      <input
                        value={disputeResolutions[dispute.id] ?? ""}
                        onChange={(event) =>
                          setDisputeResolutions((current) => ({
                            ...current,
                            [dispute.id]: event.target.value,
                          }))
                        }
                        placeholder="Resolution (min 5 characters)"
                        className="min-w-64 flex-1 rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-sm"
                      />
                      {(["upheld", "rejected"] as const).map((status) => (
                        <button
                          key={status}
                          type="button"
                          onClick={() =>
                            void run(async () => {
                              await apiFetch(`/api/disputes/${dispute.id}/resolve/`, {
                                method: "POST",
                                body: JSON.stringify({
                                  status,
                                  resolution: disputeResolutions[dispute.id] ?? "",
                                }),
                              });
                              setMessage(`Dispute ${status}.`);
                            })
                          }
                          className="rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-xs"
                        >
                          {status}
                        </button>
                      ))}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5">
            <h3 className="font-medium">Reviewer registry</h3>
            <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
              The reviewer must sign in once before they can be appointed.
            </p>
            <form
              className="mt-3 flex flex-wrap gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                void run(async () => {
                  const response = await apiFetch<any>("/api/admin/reviewers/", {
                    method: "POST",
                    body: JSON.stringify({ wallet_address: reviewerWallet }),
                  });
                  await signAndConfirm(response.intent);
                  setReviewerWallet("");
                  setMessage("Reviewer appointed and recorded on Devnet.");
                });
              }}
            >
              <input
                value={reviewerWallet}
                onChange={(event) => setReviewerWallet(event.target.value)}
                placeholder="Reviewer wallet address"
                className="min-w-72 flex-1 rounded border border-zinc-900/[0.12] dark:border-white/10 px-3 py-2 font-mono text-sm"
                required
              />
              <button className="btn btn-primary" type="submit">
                Appoint reviewer
              </button>
            </form>
            <ul className="mt-3 space-y-1 text-sm">
              {reviewers.map((reviewer) => (
                <li key={reviewer.id} className="flex flex-wrap items-center gap-2">
                  <code className="text-xs">{reviewer.wallet_address}</code>
                  <StatusBadge value={reviewer.onchain_pda ? "verified" : "pending"} />
                  <span className="text-xs text-zinc-500">
                    {reviewer.onchain_pda ? "on-chain" : "not on-chain"}
                  </span>
                  {reviewer.onchain_pda ? (
                    <button
                      type="button"
                      onClick={() =>
                        void run(async () => {
                          const response = await apiFetch<any>(
                            `/api/admin/reviewers/${reviewer.id}/deactivate/`,
                            { method: "POST" },
                          );
                          await signAndConfirm(response.intent);
                          setMessage("Reviewer deactivated on Devnet.");
                        })
                      }
                      className="btn btn-danger btn-sm"
                    >
                      Deactivate
                    </button>
                  ) : null}
                </li>
              ))}
            </ul>
          </div>
        </section>
      ) : null}

      {user?.role === "reviewer" ? (
        <section className="space-y-4">
          <h2 className="text-xl font-semibold">Reviewer</h2>
          {assignments.length === 0 ? (
            <p className="text-sm text-zinc-600 dark:text-zinc-400">No assigned milestones.</p>
          ) : null}
          {assignments.map((assignment) => (
            <div
              key={assignment.milestone_id}
              className="rounded-lg border border-zinc-900/[0.12] dark:border-white/10 bg-zinc-900/[0.04] dark:bg-white/[0.03] p-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-medium">{assignment.title}</p>
                  <p className="text-sm text-zinc-600 dark:text-zinc-400">
                    {assignment.project.name} · round {assignment.round} · deadline{" "}
                    {assignment.deadline}
                  </p>
                </div>
                <StatusBadge value={assignment.status} />
              </div>
              {assignment.conflict_declaration_required ? (
                assignment.conflict_declaration ? (
                  <p
                    className={`mt-3 text-sm ${
                      assignment.conflict_declaration.has_conflict
                        ? "text-rose-700 dark:text-rose-300"
                        : "text-emerald-600 dark:text-emerald-400"
                    }`}
                  >
                    {assignment.conflict_declaration.has_conflict
                      ? `You declared a conflict for round ${assignment.round}. You cannot issue a verdict in this round.`
                      : `No conflict declared for round ${assignment.round}.`}
                  </p>
                ) : (
                  <div className="mt-3 space-y-2 rounded border border-amber-600/[0.35] dark:border-amber-500/25 bg-amber-500/10 p-3">
                    <p className="text-sm font-medium">Conflict declaration required</p>
                    <label className="flex items-start gap-2 text-sm">
                      <input
                        type="checkbox"
                        checked={conflictFlags[assignment.milestone_id] ?? false}
                        onChange={(event) =>
                          setConflictFlags((current) => ({
                            ...current,
                            [assignment.milestone_id]: event.target.checked,
                          }))
                        }
                        className="mt-0.5"
                      />
                      <span>I have a conflict of interest for this milestone.</span>
                    </label>
                    <input
                      value={conflictDetails[assignment.milestone_id] ?? ""}
                      onChange={(event) =>
                        setConflictDetails((current) => ({
                          ...current,
                          [assignment.milestone_id]: event.target.value,
                        }))
                      }
                      placeholder="Describe the conflict (required if declared)"
                      className="w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-sm"
                    />
                    <button
                      type="button"
                      onClick={() =>
                        void run(async () => {
                          await apiFetch(
                            `/api/milestones/${assignment.milestone_id}/conflict-declaration/`,
                            {
                              method: "POST",
                              body: JSON.stringify({
                                has_conflict:
                                  conflictFlags[assignment.milestone_id] ?? false,
                                details: conflictDetails[assignment.milestone_id] ?? "",
                              }),
                            },
                          );
                          setMessage("Conflict declaration recorded.");
                          await load();
                        })
                      }
                      className="btn btn-primary btn-sm"
                    >
                      Declare and continue
                    </button>
                  </div>
                )
              ) : null}
              {assignment.conflict_declaration &&
              !assignment.conflict_declaration.has_conflict &&
              (assignment.status === "submitted" ||
                assignment.status === "under_review") ? (
                <div className="mt-3 space-y-2">
                  <textarea
                    value={reviewComments[assignment.milestone_id] ?? ""}
                    onChange={(event) =>
                      setReviewComments((current) => ({
                        ...current,
                        [assignment.milestone_id]: event.target.value,
                      }))
                    }
                    placeholder="Review comment (published with the verdict)"
                    rows={2}
                    className="w-full rounded border border-zinc-900/[0.12] dark:border-white/10 px-2 py-1 text-sm"
                  />
                  <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      void run(async () => {
                        const response = await apiFetch<any>(
                          `/api/milestones/${assignment.milestone_id}/review/`,
                          {
                            method: "POST",
                            body: JSON.stringify({
                              decision: "verify",
                              comment: reviewComments[assignment.milestone_id] ?? "",
                            }),
                          },
                        );
                        await signAndConfirm(response.intent);
                        setMessage("Verification recorded on Devnet.");
                      })
                    }
                    className="btn btn-success btn-sm"
                  >
                    Verify
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      void run(async () => {
                        const response = await apiFetch<any>(
                          `/api/milestones/${assignment.milestone_id}/review/`,
                          {
                            method: "POST",
                            body: JSON.stringify({
                              decision: "reject",
                              comment: reviewComments[assignment.milestone_id] ?? "",
                            }),
                          },
                        );
                        await signAndConfirm(response.intent);
                        setMessage("Rejection recorded on Devnet. Rejections are published.");
                      })
                    }
                    className="btn btn-danger btn-sm"
                  >
                    Reject
                  </button>
                  </div>
                </div>
              ) : null}
              {validationReports[assignment.milestone_id] ? (
                <div className="mt-3 rounded border border-zinc-900/[0.12] dark:border-white/10 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sm font-medium">Automated validation</p>
                    <StatusBadge
                      value={validationReports[assignment.milestone_id]!.overall}
                    />
                  </div>
                  <p className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">
                    {validationReports[assignment.milestone_id]!.notice}
                  </p>
                  {validationReports[assignment.milestone_id]!.rounds.map((round) => (
                    <div key={round.round} className="mt-2 space-y-2">
                      <p className="text-xs font-medium">
                        Round {round.round} · {round.overall}
                      </p>
                      {round.evidence.map((item) => (
                        <div
                          key={item.evidence_id}
                          className="rounded border border-zinc-900/[0.12] dark:border-white/10 p-2 text-xs"
                        >
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="uppercase text-zinc-500">
                              {item.evidence_type}
                            </span>
                            <StatusBadge value={item.status} />
                            {item.validator ? (
                              <span className="text-zinc-500">{item.validator}</span>
                            ) : null}
                          </div>
                          <a
                            href={item.uri}
                            target="_blank"
                            rel="noreferrer"
                            className="mt-1 block break-all underline"
                          >
                            {item.uri}
                          </a>
                          {item.summary ? (
                            <p className="mt-1 text-zinc-600 dark:text-zinc-400">{item.summary}</p>
                          ) : null}
                          {item.checks.length > 0 ? (
                            <ul className="mt-1 space-y-0.5 text-zinc-600 dark:text-zinc-400">
                              {item.checks.map((check) => (
                                <li key={check.key}>
                                  <span
                                    className={
                                      check.status === "failed"
                                        ? "text-rose-700 dark:text-rose-300"
                                        : check.status === "passed"
                                          ? "text-emerald-600 dark:text-emerald-400"
                                          : ""
                                    }
                                  >
                                    {check.status}
                                  </span>{" "}
                                  {check.label}
                                  {check.detail ? ` — ${check.detail}` : ""}
                                </li>
                              ))}
                            </ul>
                          ) : null}
                        </div>
                      ))}
                    </div>
                  ))}
                  {assignment.status === "submitted" ||
                  assignment.status === "under_review" ? (
                    <button
                      type="button"
                      onClick={() =>
                        void run(async () => {
                          await apiFetch(
                            `/api/milestones/${assignment.milestone_id}/validation/`,
                            { method: "POST" },
                          );
                          setMessage("Validation queued. Refreshing in a moment.");
                          setTimeout(
                            () => void refreshValidation(assignment.milestone_id),
                            3000,
                          );
                        })
                      }
                      className="mt-2 btn btn-secondary btn-sm"
                    >
                      Run checks again
                    </button>
                  ) : null}
                </div>
              ) : assignment.status === "submitted" ||
                assignment.status === "under_review" ? (
                <p className="mt-3 text-xs text-zinc-500">
                  Automated validation has not run for this round.
                </p>
              ) : null}
            </div>
          ))}
        </section>
      ) : null}

      <button type="button" onClick={() => void signOut()} className="text-sm underline">
        Sign out
      </button>
    </div>
  );
}
