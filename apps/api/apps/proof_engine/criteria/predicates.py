"""Deterministic predicates for structured criteria.

Each predicate receives one bound evidence item and returns an objective
observation. Predicates never make a product or safety judgement, and an
unreachable or malformed input is reported as ``inconclusive`` or ``error`` rather
than silently passing.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import re
from dataclasses import dataclass, field

from apps.chain import rpc
from apps.integrations import github

from ..http import FetchError, safe_get
from ..validators.github import parse_github_ref
from ..validators.solana import parse_solana_ref

PASSED = "passed"
FAILED = "failed"
INCONCLUSIVE = "inconclusive"
ERROR = "error"

MAX_HTTP_BYTES = 10 * 1024 * 1024


@dataclass
class Outcome:
    status: str
    detail: str = ""
    source: str = ""
    source_url: str = ""
    raw: dict = field(default_factory=dict)


def ok(detail: str = "", *, source: str = "", source_url: str = "", raw: dict | None = None) -> Outcome:
    return Outcome(PASSED, detail, source, source_url, raw or {})


def bad(detail: str = "", *, source: str = "", source_url: str = "", raw: dict | None = None) -> Outcome:
    return Outcome(FAILED, detail, source, source_url, raw or {})


def unknown(
    detail: str = "", *, source: str = "", source_url: str = "", raw: dict | None = None
) -> Outcome:
    return Outcome(INCONCLUSIVE, detail, source, source_url, raw or {})


def errored(
    detail: str = "", *, source: str = "", source_url: str = "", raw: dict | None = None
) -> Outcome:
    return Outcome(ERROR, detail, source, source_url, raw or {})


# --- Generic evidence predicates -----------------------------------------


def evidence_present(evidence, args: dict) -> Outcome:
    if not (evidence.uri or "").strip():
        return bad("The evidence has no URI.", source="TrystSol evidence record")
    if not evidence.evidence_type:
        return bad("The evidence has no declared type.", source="TrystSol evidence record")
    return ok(
        f"Evidence of type {evidence.evidence_type} is present.",
        source="TrystSol evidence record",
        source_url=evidence.uri,
    )


def evidence_type_is(evidence, args: dict) -> Outcome:
    expected = args.get("types") or args.get("expected") or []
    if isinstance(expected, str):
        expected = [expected]
    if not isinstance(expected, list) or not expected:
        return errored("evidence.type_is needs a non-empty 'types' list.")
    if evidence.evidence_type in expected:
        return ok(
            f"Evidence type is {evidence.evidence_type}.",
            source="TrystSol evidence record",
            source_url=evidence.uri,
        )
    return bad(
        f"Evidence type is {evidence.evidence_type}; expected one of {expected}.",
        source="TrystSol evidence record",
        source_url=evidence.uri,
    )


def evidence_uri_regex(evidence, args: dict) -> Outcome:
    pattern = args.get("pattern")
    if not isinstance(pattern, str) or not pattern:
        return errored("evidence.uri_regex needs a 'pattern' string.")
    try:
        matched = re.search(pattern, evidence.uri or "")
    except re.error as exc:
        return errored(f"Invalid URI pattern: {exc}.")
    if matched:
        return ok(
            "Evidence URI matches the expected pattern.",
            source="TrystSol evidence record",
            source_url=evidence.uri,
        )
    return bad(
        "Evidence URI does not match the expected pattern.",
        source="TrystSol evidence record",
        source_url=evidence.uri,
    )


def evidence_hash_equals(evidence, args: dict) -> Outcome:
    expected = (args.get("sha256") or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        return errored("evidence.hash_equals needs a 64-character hex 'sha256'.")
    observed = bytes(evidence.sha256).hex() if evidence.sha256 else ""
    if observed == expected:
        return ok("The submitted evidence hash matches.", source="TrystSol evidence record")
    return bad(
        f"Expected {expected[:16]}…, observed {observed[:16] or 'none'}….",
        source="TrystSol evidence record",
    )


# --- GitHub predicates ----------------------------------------------------


def _github_ref(evidence):
    return parse_github_ref(evidence.uri)


def _fetch_github_resource(ref):
    if ref.kind == "repo":
        return github.fetch_repo(ref.owner, ref.repo)
    if ref.kind == "commit":
        return github.fetch_commit(ref.owner, ref.repo, ref.ref or "")
    if ref.kind == "pull":
        return github.fetch_pull_request(ref.owner, ref.repo, int(ref.ref or 0))
    if ref.kind == "release":
        return github.fetch_release(ref.owner, ref.repo, ref.ref)
    if ref.kind == "actions":
        return github.fetch_workflow_run(ref.owner, ref.repo, int(ref.ref or 0))
    raise github.GitHubError("Unsupported GitHub evidence URL.")


def github_exists(evidence, args: dict) -> Outcome:
    try:
        ref = _github_ref(evidence)
    except github.GitHubError as exc:
        return bad(str(exc), source="GitHub URL parser", source_url=evidence.uri)
    try:
        data = _fetch_github_resource(ref)
    except github.GitHubNotFound:
        return bad("GitHub returned 404.", source="GitHub REST API", source_url=ref.canonical)
    except github.GitHubError as exc:
        return errored(str(exc), source="GitHub REST API", source_url=ref.canonical)
    return ok(
        f"The {ref.kind} exists on GitHub.",
        source="GitHub REST API",
        source_url=ref.canonical,
        raw={"kind": ref.kind, "observed": data},
    )


def github_pr_merged(evidence, args: dict) -> Outcome:
    try:
        ref = _github_ref(evidence)
    except github.GitHubError as exc:
        return bad(str(exc), source="GitHub URL parser", source_url=evidence.uri)
    if ref.kind != "pull":
        return bad("Evidence is not a pull request URL.", source="GitHub URL parser", source_url=ref.canonical)
    try:
        data = github.fetch_pull_request(ref.owner, ref.repo, int(ref.ref or 0))
    except github.GitHubNotFound:
        return bad("GitHub returned 404.", source="GitHub REST API", source_url=ref.canonical)
    except github.GitHubError as exc:
        return errored(str(exc), source="GitHub REST API", source_url=ref.canonical)

    source_url = ref.canonical
    if not data.get("merged"):
        return bad(
            f"Pull request #{data.get('number')} is not merged.",
            source="GitHub REST API",
            source_url=source_url,
            raw={"number": data.get("number"), "state": data.get("state")},
        )
    expected_base = args.get("into") or args.get("base")
    if expected_base and data.get("base_ref") != expected_base:
        return bad(
            f"Pull request targets '{data.get('base_ref')}', expected '{expected_base}'.",
            source="GitHub REST API",
            source_url=source_url,
        )
    return ok(
        f"Pull request #{data.get('number')} was merged"
        + (f" into {expected_base}." if expected_base else "."),
        source="GitHub REST API",
        source_url=source_url,
        raw={"number": data.get("number"), "merged_at": data.get("merged_at")},
    )


def github_actions_success(evidence, args: dict) -> Outcome:
    try:
        ref = _github_ref(evidence)
    except github.GitHubError as exc:
        return bad(str(exc), source="GitHub URL parser", source_url=evidence.uri)
    if ref.kind != "actions":
        return bad("Evidence is not a GitHub Actions run URL.", source="GitHub URL parser", source_url=ref.canonical)
    expected = args.get("expected") or "success"
    try:
        data = github.fetch_workflow_run(ref.owner, ref.repo, int(ref.ref or 0))
    except github.GitHubNotFound:
        return bad("GitHub returned 404.", source="GitHub REST API", source_url=ref.canonical)
    except github.GitHubError as exc:
        return errored(str(exc), source="GitHub REST API", source_url=ref.canonical)

    conclusion = data.get("conclusion")
    if conclusion == expected:
        return ok(
            f"Workflow conclusion is '{conclusion}'.",
            source="GitHub REST API",
            source_url=ref.canonical,
            raw={"conclusion": conclusion, "head_sha": data.get("head_sha")},
        )
    return bad(
        f"Workflow conclusion is '{conclusion}', expected '{expected}'.",
        source="GitHub REST API",
        source_url=ref.canonical,
    )


def _parse_iso(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed


def github_commit_before_submission(evidence, args: dict) -> Outcome:
    try:
        ref = _github_ref(evidence)
    except github.GitHubError as exc:
        return bad(str(exc), source="GitHub URL parser", source_url=evidence.uri)
    if ref.kind != "commit":
        return bad("Evidence is not a commit URL.", source="GitHub URL parser", source_url=ref.canonical)
    try:
        data = github.fetch_commit(ref.owner, ref.repo, ref.ref or "")
    except github.GitHubNotFound:
        return bad("GitHub returned 404.", source="GitHub REST API", source_url=ref.canonical)
    except github.GitHubError as exc:
        return errored(str(exc), source="GitHub REST API", source_url=ref.canonical)

    submitted = getattr(getattr(evidence, "submission", None), "submitted_at", None)
    committed = _parse_iso(data.get("committed_at"))
    if submitted is None or committed is None:
        return unknown(
            "Commit or submission timestamp is unavailable.",
            source="GitHub REST API",
            source_url=ref.canonical,
        )
    tolerance = int(args.get("tolerance_seconds", 300))
    if committed > submitted + dt.timedelta(seconds=tolerance):
        return bad(
            f"Commit {committed.isoformat()} is after submission {submitted.isoformat()}.",
            source="GitHub REST API",
            source_url=ref.canonical,
        )
    return ok(
        f"Commit predates the submission (tolerance {tolerance}s).",
        source="GitHub REST API",
        source_url=ref.canonical,
        raw={"committed_at": data.get("committed_at"), "submitted_at": submitted.isoformat()},
    )


def github_release_published(evidence, args: dict) -> Outcome:
    try:
        ref = _github_ref(evidence)
    except github.GitHubError as exc:
        return bad(str(exc), source="GitHub URL parser", source_url=evidence.uri)
    if ref.kind != "release":
        return bad("Evidence is not a release URL.", source="GitHub URL parser", source_url=ref.canonical)
    try:
        data = github.fetch_release(ref.owner, ref.repo, ref.ref)
    except github.GitHubNotFound:
        return bad("GitHub returned 404.", source="GitHub REST API", source_url=ref.canonical)
    except github.GitHubError as exc:
        return errored(str(exc), source="GitHub REST API", source_url=ref.canonical)
    if data.get("draft"):
        return bad("Release is still a draft.", source="GitHub REST API", source_url=ref.canonical)
    if args.get("exclude_prerelease") and data.get("prerelease"):
        return bad("Release is a prerelease.", source="GitHub REST API", source_url=ref.canonical)
    return ok(
        f"Release '{data.get('tag_name')}' is published.",
        source="GitHub REST API",
        source_url=ref.canonical,
        raw={"tag_name": data.get("tag_name"), "published_at": data.get("published_at")},
    )


# --- Solana predicates ----------------------------------------------------


def _solana_ref(evidence):
    return parse_solana_ref(evidence.uri, evidence.evidence_type)


def solana_transaction_success(evidence, args: dict) -> Outcome:
    try:
        ref = _solana_ref(evidence)
    except ValueError as exc:
        return bad(str(exc), source="Solana reference parser", source_url=evidence.uri)
    if ref.kind != "tx":
        return bad("Evidence is not a transaction signature.", source="Solana reference parser")
    try:
        transaction = rpc.get_transaction(ref.value)
    except rpc.RpcError as exc:
        return errored(str(exc), source="Solana RPC")
    if transaction is None:
        return bad("Transaction was not found.", source="Solana RPC")
    meta = transaction.get("meta") or {}
    if meta.get("err") is not None:
        return bad(
            f"Transaction failed: {meta.get('err')}",
            source="Solana RPC",
            raw={"signature": ref.value, "err": meta.get("err")},
        )
    return ok(
        "Transaction succeeded.",
        source="Solana RPC",
        raw={"signature": ref.value, "slot": transaction.get("slot")},
    )


def solana_account_executable(evidence, args: dict) -> Outcome:
    try:
        ref = _solana_ref(evidence)
    except ValueError as exc:
        return bad(str(exc), source="Solana reference parser", source_url=evidence.uri)
    if ref.kind != "address":
        return bad("Evidence is not an account address.", source="Solana reference parser")
    try:
        account = rpc.get_account_info(ref.value)
    except rpc.RpcError as exc:
        return errored(str(exc), source="Solana RPC")
    if account is None:
        return bad("Account was not found.", source="Solana RPC")
    if not account.get("executable"):
        return bad("Account is not an executable program.", source="Solana RPC")
    return ok(
        "Account is an executable program.",
        source="Solana RPC",
        raw={"address": ref.value, "owner": account.get("owner")},
    )


def solana_account_owner_is(evidence, args: dict) -> Outcome:
    expected = (args.get("owner") or "").strip()
    if not expected:
        return errored("solana.account_owner_is needs an 'owner' address.")
    try:
        ref = _solana_ref(evidence)
    except ValueError as exc:
        return bad(str(exc), source="Solana reference parser", source_url=evidence.uri)
    if ref.kind != "address":
        return bad("Evidence is not an account address.", source="Solana reference parser")
    try:
        account = rpc.get_account_info(ref.value)
    except rpc.RpcError as exc:
        return errored(str(exc), source="Solana RPC")
    if account is None:
        return bad("Account was not found.", source="Solana RPC")
    owner = str(account.get("owner") or "")
    if owner != expected:
        return bad(f"Account owner is '{owner}', expected '{expected}'.", source="Solana RPC")
    return ok(f"Account owner is '{owner}'.", source="Solana RPC", raw={"owner": owner})


def solana_signer_is(evidence, args: dict) -> Outcome:
    expected = (args.get("signer") or args.get("address") or "").strip()
    if not expected:
        return errored("solana.signer_is needs a 'signer' address.")
    try:
        ref = _solana_ref(evidence)
    except ValueError as exc:
        return bad(str(exc), source="Solana reference parser", source_url=evidence.uri)
    if ref.kind != "tx":
        return bad("Evidence is not a transaction signature.", source="Solana reference parser")
    try:
        transaction = rpc.get_transaction(ref.value)
    except rpc.RpcError as exc:
        return errored(str(exc), source="Solana RPC")
    if transaction is None:
        return bad("Transaction was not found.", source="Solana RPC")
    message = (transaction.get("transaction") or {}).get("message") or {}
    header = message.get("header") or {}
    required = int(header.get("numRequiredSignatures") or 0)
    keys = message.get("accountKeys") or []
    signers = []
    for key in keys[:required]:
        signers.append(key.get("pubkey") if isinstance(key, dict) else str(key))
    if expected in signers:
        return ok(
            f"Signer '{expected}' signed the transaction.",
            source="Solana RPC",
            raw={"signers": signers},
        )
    return bad(
        f"Signer '{expected}' is not among {signers}.", source="Solana RPC"
    )


# --- HTTP and document predicates ----------------------------------------


def _http_get(evidence, *, max_bytes: int = MAX_HTTP_BYTES):
    try:
        return safe_get(evidence.uri, max_bytes=max_bytes), None
    except FetchError as exc:
        return None, unknown(
            f"{exc.code}: {exc}",
            source="Direct HTTP fetch",
            source_url=evidence.uri,
        )


def http_status_equals(evidence, args: dict) -> Outcome:
    expected = args.get("expected", 200)
    if not isinstance(expected, int):
        return errored("http.status_equals needs an integer 'expected'.")
    response, failure = _http_get(evidence)
    if failure:
        return failure
    if response.status_code == expected:
        return ok(
            f"HTTP status is {response.status_code}.",
            source="Direct HTTP fetch",
            source_url=response.url,
            raw={"status_code": response.status_code},
        )
    return bad(
        f"HTTP status is {response.status_code}, expected {expected}.",
        source="Direct HTTP fetch",
        source_url=response.url,
        raw={"status_code": response.status_code},
    )


def http_status_2xx(evidence, args: dict) -> Outcome:
    response, failure = _http_get(evidence)
    if failure:
        return failure
    if 200 <= response.status_code < 300:
        return ok(
            f"HTTP status is {response.status_code}.",
            source="Direct HTTP fetch",
            source_url=response.url,
        )
    return bad(
        f"HTTP status is {response.status_code}; expected 2xx.",
        source="Direct HTTP fetch",
        source_url=response.url,
    )


def http_content_type_in(evidence, args: dict) -> Outcome:
    allowed = args.get("allowed") or args.get("types") or []
    if isinstance(allowed, str):
        allowed = [allowed]
    if not isinstance(allowed, list) or not allowed:
        return errored("http.content_type_in needs a non-empty 'allowed' list.")
    response, failure = _http_get(evidence)
    if failure:
        return failure
    observed = response.content_type or ""
    if observed in allowed:
        return ok(
            f"Content type is {observed}.",
            source="Direct HTTP fetch",
            source_url=response.url,
        )
    return bad(
        f"Content type is '{observed}', expected one of {allowed}.",
        source="Direct HTTP fetch",
        source_url=response.url,
    )


def _json_path(value: str) -> list[str]:
    path = (value or "").strip()
    if path in ("", "$"):
        return []
    return [part for part in path.lstrip("$").lstrip(".").split(".") if part]


def _json_value(body: bytes, path: list[str]):
    data = json.loads(body.decode("utf-8"))
    current = data
    for part in path:
        if isinstance(current, list):
            current = current[int(part)]
        elif isinstance(current, dict):
            current = current[part]
        else:
            raise KeyError(part)
    return current


def http_json_path_equals(evidence, args: dict) -> Outcome:
    expected = args.get("expected")
    path = args.get("path", "$")
    if not isinstance(path, str):
        return errored("http.json_path_equals needs a string 'path'.")
    response, failure = _http_get(evidence)
    if failure:
        return failure
    try:
        observed = _json_value(response.content, _json_path(path))
    except (ValueError, UnicodeDecodeError, KeyError, IndexError, TypeError):
        return bad(
            f"JSON path '{path}' was not found or the body is not valid JSON.",
            source="Direct HTTP fetch",
            source_url=response.url,
        )
    if observed == expected:
        return ok(
            f"JSON path '{path}' equals {expected!r}.",
            source="Direct HTTP fetch",
            source_url=response.url,
            raw={"path": path, "observed": observed},
        )
    return bad(
        f"JSON path '{path}' is {observed!r}, expected {expected!r}.",
        source="Direct HTTP fetch",
        source_url=response.url,
        raw={"path": path, "observed": observed},
    )


def http_body_contains(evidence, args: dict) -> Outcome:
    needle = args.get("text")
    if not isinstance(needle, str) or not needle:
        return errored("http.body_contains needs a 'text' string.")
    response, failure = _http_get(evidence)
    if failure:
        return failure
    body = response.content.decode("utf-8", errors="replace")
    haystack = body if args.get("case_sensitive") else body.lower()
    target = needle if args.get("case_sensitive") else needle.lower()
    if target in haystack:
        return ok(
            "Response body contains the expected text.",
            source="Direct HTTP fetch",
            source_url=response.url,
        )
    return bad(
        "Response body does not contain the expected text.",
        source="Direct HTTP fetch",
        source_url=response.url,
    )


def document_hash_matches(evidence, args: dict) -> Outcome:
    response, failure = _http_get(evidence)
    if failure:
        return failure
    expected = bytes(evidence.sha256).hex() if evidence.sha256 else ""
    observed = hashlib.sha256(response.content).hexdigest()
    if not expected:
        return unknown("No evidence hash was submitted.", source="Direct HTTP fetch")
    if expected == observed:
        return ok(
            "Document hash matches the submission.",
            source="Direct HTTP fetch",
            source_url=response.url,
            raw={"sha256": observed},
        )
    return bad(
        f"Expected {expected[:16]}…, observed {observed[:16]}….",
        source="Direct HTTP fetch",
        source_url=response.url,
    )


def _document_text(content: bytes) -> tuple[str, bool]:
    """Return (text, is_pdf). Empty text means text was not extractable."""
    if content[:5] == b"%PDF-":
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(content))
            parts = []
            for page in reader.pages[:10]:
                parts.append(page.extract_text() or "")
            return "\n".join(parts).strip(), True
        except Exception:
            return "", True
    try:
        return content.decode("utf-8"), False
    except UnicodeDecodeError:
        return "", False


def document_contains_text(evidence, args: dict) -> Outcome:
    required = args.get("text")
    any_of = args.get("any_of")
    if not required and not any_of:
        return errored("document.contains_text needs 'text' or 'any_of'.")
    response, failure = _http_get(evidence)
    if failure:
        return failure
    text, is_pdf = _document_text(response.content)
    if not text:
        return unknown(
            "No extractable text (a scanned document or binary content).",
            source="Direct HTTP fetch",
            source_url=response.url,
        )
    haystack = text if args.get("case_sensitive") else text.lower()
    if required:
        needle = required if args.get("case_sensitive") else required.lower()
        if needle in haystack:
            return ok("Document contains the required text.", source="Direct HTTP fetch", source_url=response.url)
        return bad("Document does not contain the required text.", source="Direct HTTP fetch", source_url=response.url)
    needles = [str(item) for item in any_of]
    if not args.get("case_sensitive"):
        needles = [item.lower() for item in needles]
    matched = [item for item in needles if item in haystack]
    if matched:
        return ok(
            f"Document contains {len(matched)} of {len(needles)} candidate phrases.",
            source="Direct HTTP fetch",
            source_url=response.url,
        )
    return bad(
        "Document contains none of the candidate phrases.",
        source="Direct HTTP fetch",
        source_url=response.url,
    )


PREDICATE_TYPES = {
    "evidence.present": evidence_present,
    "evidence.type_is": evidence_type_is,
    "evidence.uri_regex": evidence_uri_regex,
    "evidence.hash_equals": evidence_hash_equals,
    "github.exists": github_exists,
    "github.pr_merged": github_pr_merged,
    "github.actions_success": github_actions_success,
    "github.commit_before_submission": github_commit_before_submission,
    "github.release_published": github_release_published,
    "solana.transaction_success": solana_transaction_success,
    "solana.account_executable": solana_account_executable,
    "solana.account_owner_is": solana_account_owner_is,
    "solana.signer_is": solana_signer_is,
    "http.status_equals": http_status_equals,
    "http.status_2xx": http_status_2xx,
    "http.content_type_in": http_content_type_in,
    "http.json_path_equals": http_json_path_equals,
    "http.body_contains": http_body_contains,
    "document.hash_matches": document_hash_matches,
    "document.contains_text": document_contains_text,
}
