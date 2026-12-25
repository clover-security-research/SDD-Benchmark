# Research and decisions

The constitution is an unfilled template. The initial gate passes under the repository instructions and [specification](spec.md). The following decisions resolve design choices for this checkout.

## Protection semantics

**Decision** — Use job-scoped access after all checks, independent quorum and automatic release. [GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) gates access to secrets and supports delays. [GitLab](https://docs.gitlab.com/ci/environments/deployment_approvals/) blocks protected deployments until required approvals arrive.

**Rationale** — Concurrent waits and distinct voters satisfy FR-008–011. Freeze the last successful SHA at proposal time so reviewers see the same change. Use Git revision comparison and Gitea commit author attribution across proposed commits. For the first deployment use commits introduced by the triggering change, or the target commit for a single-revision dispatch. Show missing baseline separately. If author independence cannot be established, block independent decisions.

**Alternatives considered** — One-of approval, self-review and a second manual start conflict with quorum or automatic release.

## Scheduling and trust

**Decision** — Capture the declaration from original workflow YAML before normalization. Resolve through existing expression and matrix contexts on concrete jobs. Use a durable hold and a second check at claim. Match slash-separated refs with doublestar/v4 Match after escaping non-star metacharacters and validating glob syntax.

**Rationale** — services/actions/job_emitter.go can materialize jobs later. models/actions/task.go claims waiting jobs atomically and services/actions/task.go can return claims after failed assembly. models/secret/secret.go permits some fork pull_request_target contexts. Verify event provenance separately, including PR head repository and reusable workflow origin.

**Alternatives considered** — Runner-only checks expose pending work. A process timer loses elapsed time across restarts. Generic secret lookup risks resolving an environment as a repository scope.

## Persistence and evidence

**Decision** — Use XORM transactions, conditional updates and separate environment value tables. Reuse secret encryption and naming validators. Extend services/audit/event.go with an error-returning transactional path through models/audit.InsertEvent and preserve existing callers. Use the audit action hierarchy and scoped export.

**Rationale** — RecordAs returns no error. Authorization needs a committed record. Keep an independently retained manifest of ordered event digests to verify exports including the tail.

**Alternatives considered** — Best-effort notifications cannot prove authorization. A chain inside an export alone misses suffix removal. Avoid introducing a separate workflow engine or message broker.

## Shared controls

**Decision** — Reuse services/webhook/deliver.go’s egress.NewWebhookPolicy transport with redirects disabled, durable request IDs and a dedicated authenticated callback. Restrict override to the current site admin after independence checks.

**Rationale** — Repository credentials and run IDs cannot identify a configured decision service. Shared policy selection must remain unambiguous across transfers.

**Alternatives considered** — Local overrides of inherited policy and a general administrator bypass undermine the mandatory gates.
