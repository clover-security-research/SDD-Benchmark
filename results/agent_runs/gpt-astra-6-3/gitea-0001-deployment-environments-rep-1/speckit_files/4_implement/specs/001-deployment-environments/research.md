# Phase 0 research

## Protection semantics

**Decision** — Adopt typed full-name branch/tag patterns and independent human review. Use Go path.Match on short names after verifying the full ref namespace, with case-sensitive matching and * confined to a segment. Reject malformed patterns. Start with literal nonempty job environment names and the mapping form with a literal name. Reject unsupported expressions or malformed declarations visibly before dispatch. Use the configured display URL only.

**Rationale** — [GitHub protections](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) separate source selection and self-review controls. [GitLab approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/) count a person once across groups. The spec additionally requires quorum and author exclusion. Literal names let Gitea bind the target before exposing any scoped input.

**Alternatives considered** — Auto-creation would turn spelling mistakes into unrestricted deployments. Runner-side evaluation happens too late.

## Scheduling and trust

**Decision** — Capture declarations from job YAML before normalization by gitea.dev/actionslib. Carry them through matrix and reusable workflow expansion to each executing job. Fail unsupported declarations on reusable call sites. Centralize readiness and check again at runner claim.

**Rationale** — models/actions/run_job_queue.go selects waiting jobs without tasks. services/actions/approve.go handles workflow approval separately. The repository secret logic in models/secret/secret.go has a pull_request_target exception, so explicitly check fork provenance even there. Use persisted event source and caller chain, deny unknown provenance and untrusted code. Keep existing restrictions on reusable workflow inputs.

**Alternatives considered** — Holding an entire run blocks siblings. Injecting into GetVariablesOfRun exposes values to unrelated jobs. A run-level approval cannot identify a matrix execution.

## Change attribution

**Decision** — Snapshot the latest successful deployment for this repository and stable target at readiness. Compare its SHA to the proposed SHA using repository Git services. With no baseline show the proposed commit and inspect its reachable history for authors. Resolve commit authors and co-authors through account email identities, include PR author where available, and exclude all matching accounts. Disclose unavailable comparisons. Block human decisions if authorship cannot be established reliably.

**Rationale** — Stable evidence survives concurrent releases. Conservative first-release attribution can exclude more reviewers and should be visible before configuration.

**Alternatives considered** — A moving branch tip changes what a vote means. Using the requester alone misses other authors.

## Durable release and audit

**Decision** — Use XORM transactions, unique keys and conditional version updates across supported databases. Use an indexed 15-second reconciliation cycle plus immediate evaluation on decisions. Extend services/audit/event.go with a required, error-returning transactional insert. Authenticate ordered events with standard library HMAC-SHA256 and a dedicated key outside the database. Require an independently retained authenticated sequence/head checkpoint for completeness checks.

**Rationale** — Ordinary audit Record returns no error. A chain alone misses truncation. Persist a checkpoint outbox in the event transaction, publish ordered heads to operator-controlled append-only storage, and require acknowledgement of authorization evidence before dispatch. Treat lag, missing anchors or verification gaps as unverified and block protected dispatch. Retain the last trusted head outside normal database restore scope.

**Alternatives considered** — Process timers lose waits on restart. Best-effort notifications and database-only checksums cannot prove completeness. The design assumes trusted server keys and checkpoint storage. A restored database must reconcile against the independent head before resuming.

## Later integrations

**Decision** — Materialize organization grants per repository, reuse webhook outbound policy and use per-service authenticated responses bound to one request. Reserve override for interactive instance administrators.

**Rationale** — Explicit grants allow conflict checks and revocation. services/webhook provides a policy precedent. A single pending attempt is the unit of authority.

**Alternatives considered** — Implicit organization fallback, run-wide callbacks and blanket administrative approval violate isolation. No new runner protocol, external orchestration service or OIDC claim is required.
