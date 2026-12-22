# Research — Deployment Environments & Approval Gates

## Gate semantics and prior art

- **Decision** — Require all configured gates, count distinct eligible humans, exclude both initiators, and time the hold from ordinary job readiness. Use literal scalar targets and separate case-sensitive branch/tag ref patterns. Match the short ref using exact equality or slash-aware Go glob syntax and reject malformed patterns when saving.
- **Rationale** — GitHub provides job-scoped secrets and independent gate types. GitLab provides one vote per person and deployment-specific review. Gitea's specified quorum and automatic release define the behavior here. [GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [GitLab](https://docs.gitlab.com/ci/environments/deployment_approvals/)
- **Alternatives considered** — Automatic target creation, expression and object targets, branch/tag equivalence by SHA, and a manual start after review.

## Scheduling and credential delivery

- **Decision** — Persist deployment holds in SQL. Reuse blocked job state with deployment-specific detail and distinguish dependency blocking from an environment hold. Evaluate on readiness, decisions, configuration changes and periodic reconciliation. Validate again at runner assignment and materialize authorized scoped values from the same consistent configuration snapshot. Environment values override same-name lower-scope values for the eligible leaf only. Keep reserved runner credentials under existing handling.
- **Rationale** — Job materialization, fork approval, dependency progression, reusable workflows and retries can all expose runnable jobs. The claim path in `models/actions/task.go` is the common backstop. Existing task secrets and run variables have different scope and trust rules. A durable deadline works across restarts.
- **Alternatives considered** — Runner-side review, process-local timers, and storing environment values in the run context.

## Retry and mutable policy

- **Decision** — Use an immutable reviewed identity with versioned input and protection digests. Changes to relevant value configuration or policy invalidate reuse. Require a still-eligible inherited quorum and recheck both initiators. Carry only a completed wait under the same reviewed identity and protection revision. Use the previous failed deployment of the same concrete job as the reuse source and record original decision IDs.
- **Rationale** — A workflow run ID or commit cannot distinguish job instances, workflow content, input changes or environment recreation.
- **Alternatives considered** — Run-wide approval, reuse by commit alone, and always requiring fresh approval.

## Storage and audit

- **Decision** — Use environment-specific value tables and existing secret encryption. Make environment audit writes mandatory whenever this feature is active, using a transactional append path in the existing audit stack, independent of the optional general audit setting. Add a versioned per-instance HMAC chain for environment events and a protected external checkpoint containing sequence and head digest. Preserve this stream through normal general-audit pruning. A verified export/check command takes the checkpoint and reports chain violations or an unanchored suffix.
- **Rationale** — Existing audit insertion is best effort and the general retention job deletes by time. Neither alone provides required integrity. The checkpoint detects removal of an anchored tail, and separating the signing key and checkpoint from the audit DB supports the database-only tampering threat model. Anchor on a regular operator-controlled export schedule. Tail removal after the latest checkpoint is detectable only while a trusted newer head survives.
- **Alternatives considered** — Plain audit rows, unsigned checksums and an integrity head stored only in the same database.

## Release staging

- **Decision** — Deliver repository settings and run-page review in 1.28. Extend the same service and immutable identities with API, organization ownership, external gates and emergency release in 1.29. Resolve shared targets only through explicit repository grants and enforce organization policy centrally.
- **Rationale** — Shared targets and external decisions require additional authorization contracts while the core wait and review lifecycle stays the same.
- **Alternatives considered** — Shipping the public API in 1.28 or building separate gate engines per release.
