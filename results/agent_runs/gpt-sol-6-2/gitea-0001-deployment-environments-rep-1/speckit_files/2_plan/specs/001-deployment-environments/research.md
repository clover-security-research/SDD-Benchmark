# Research — Deployment Environments

## Workflow and source semantics

**Decision.** Support a literal job-level environment name, as a scalar or a mapping with a literal name. Keep display URLs in repository settings. Match the persisted deployment ref by type and short name, with case-sensitive exact or slash-aware glob matching. With restrictions enabled, deny synthetic PR refs and other ref types outside the configured branch and tag lists. With restrictions off, ordinary trust rules determine eligibility.

**Rationale.** The parser already recognizes the job key. A literal target gives the server a stable binding before runner pickup. GitHub documents job-scoped secret release and typed ref policies. GitLab documents independent deployment approvals and deduplication across groups. The spec requires explicit provisioning, configurable quorum, and automatic release once all applicable gates pass. [GitHub deployments and environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/)

**Alternatives considered.** Automatic creation, expression-driven names, and mapping URL overrides add policy ambiguity to the initial release. Matching a PR head branch by display name can mistake it for a trusted deployment branch.

## Scheduling and retries

**Decision.** Persist each executable job attempt's gate separately from run approval. Use a durable deadline and batched reconciliation. Recheck at the runner claim boundary and bind release to the payload being dispatched. Use existing resolved workflow source metadata and the concrete matrix/reusable job identity. Restart the timer on a protection revision change. Carry an elapsed timer and eligible approvals forward only for a qualifying failed-job retry.

**Rationale.** Job emission and runner pickup already have separate entry points. Existing run approval covers workflow trust. Runner pickup currently claims before assembling its payload, with a cleanup path on assembly failure. Environment authorization must survive restarts and remain synchronized through this handoff.

**Alternatives considered.** Process-local timers lose state across restarts. Reusing run approval conflates independently gated sibling jobs. Adding secrets to the scheduler expression evaluator widens disclosure.

## Scope and observability

**Decision.** Use repository audit-log access for auditors. Expose per-environment measurements through authorized history summaries, derived from durable attempt records. Use bounded aggregate dimensions if exposing Prometheus metrics. Baseline review diffs on the last successful attempt at evaluation time and pin the SHA for that review. Display a separate unavailable state when history exists but Git cannot resolve the baseline.

**Rationale.** Repository audit routes already exist. History supplies reproducible waiting times and outcome counts even after restart. Pinning the baseline makes the reviewed comparison stable.

**Alternatives considered.** Metrics labeled with arbitrary repository or environment names can leak private names and grow cardinality. A dynamically changing comparison undermines consistent review.

## Audit integrity

**Decision.** Reuse the audit family and repository scope for discovery. Make deployment audit writes transactional and persist a per-repository sequence and authenticated chain, with incremental checkpoints in an independently protected append-only archive. Document verification and retention together.

**Rationale.** The general audit model supports filtering and export, and its ordinary event deletion and best-effort recording cannot guarantee integrity or completeness for deployment events. Sequence verification detects missing interior records. A trusted checkpoint detects truncation of the recorded prefix.

**Alternatives considered.** Unkeyed row hashes allow wholesale rewriting. A database-only chain or head cannot independently establish completeness against restoration of an older database snapshot.

Use a versioned canonical event encoding and a stable dedicated integrity key kept outside the database. Provision the protected archive as part of enabling the feature. Persist checkpoint work with the event and retry publication in sequence, reporting the last anchored sequence and any backlog. Exclude these events from ordinary pruning. Verification reports coverage through the last trusted checkpoint and identifies an unanchored suffix.
