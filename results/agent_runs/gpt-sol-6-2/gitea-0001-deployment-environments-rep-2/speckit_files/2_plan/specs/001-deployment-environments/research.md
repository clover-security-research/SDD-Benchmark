# Research: Deployment Environments & Approval Gates

## Rollout and workflow syntax

- **Decision**. Deliver FR-001–011 in 1.28 and extend the same attempt model for FR-012–015 in 1.29. Accept a static YAML string target in 1.28 and fail closed on malformed or unsupported environment declarations. Use case-insensitive ASCII names with a preserved display spelling. Require a new attempt after any protection edit, including edits that restore an earlier policy.
- **Rationale**. Static resolution lets the server establish target identity before task creation. A monotonic revision distinguishes otherwise identical rules applied at different times. GitHub documents pre-execution gates, typed refs and post-approval secrets. GitLab documents separate deployment and approval permissions and inherited protections. [GitHub environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [GitLab protected environments](https://docs.gitlab.com/ci/environments/protected_environments/)
- **Alternatives considered**. Dynamic expressions require server-side evaluation with defined input availability. Implicit target creation makes typos deployable and conflicts with the spec.

## Scheduling and values

- **Decision**. Hold each materialized job after dependencies and its job condition permit execution. Persist timer deadlines and reconcile from the existing Actions scheduling infrastructure, including on restart. Recheck gates at transactional runner claim and merge values in the task payload with environment precedence.
- **Rationale**. The job row is the unit selected by the Actions runner. Existing runner payloads already carry secrets and variables. Review and wait can run concurrently without consuming a runner slot.
- **Alternatives considered**. A runner-side wait would ship context before authorization. A run-level hold cannot isolate siblings or matrix entries.

## Review identity and content

- **Decision**. Use verified Gitea user identities from the candidate commit/range and workflow source changes to exclude authors, alongside initiator and retry requester. Resolve review artifacts from pinned Git objects, including reusable workflow sources. Bind the decision to a server-generated fingerprint of the resolved execution. Block approvals when required evidence or identity attribution cannot be established. Use existing Git ref/glob helpers with explicit branch and tag categories. An empty ref policy allows any otherwise trusted deployment; a configured policy denies ref types it does not list.
- **Rationale**. Branch names and run IDs are mutable or shared across jobs. A fingerprint can bind a vote to exact inputs without returning secret-bearing data.
- **Alternatives considered**. Compare-only review by branch can drift. Git author display names alone do not reliably map to Gitea accounts.

## Audit integrity

- **Decision**. Add the environment action family to existing scoped audit search and export. Commit required events and their integrity entries with the state mutation through an error-propagating audit path. Maintain a sequence and authenticated chained digest per instance for these events, with signed checkpoints and event manifests published to a separately controlled retention store. Verify the retained interval from its trusted starting checkpoint and reconcile against the independently retained head. Record authorized expiry boundaries before pruning. Provision and verify the external checkpoint store before enabling environments, and require a durable independent checkpoint for protected release evidence before handing off the task.
- **Rationale**. Current audit insertion and age-based pruning have no integrity verification. A separate trust boundary exposes suffix deletion and whole-log rollback even when a database actor can rewrite the local chain. Verification depends on the signing key and checkpoint store remaining outside that actor's control.
- **Alternatives considered**. An in-database hash alone cannot expose removal of the tail. Export alone cannot expose tampering between exports. Use a durable ordered checkpoint outbox with idempotent publication and claim confirmation after checkpointing to handle crashes and retries.

## Organization and external gates

- **Decision**. Use explicit org activation, atomically reserve shared names across inheriting repositories, and enforce the shared definition during resolution. Reuse the outbound webhook policy with a dedicated delivery type and a per-gate decision credential bound to a named integration principal and attempt. Use the instance-admin authorization path for overrides and persist the reason and skipped gates before the release.
- **Rationale**. One authoritative rule revision preserves inherited protections. Separate outbound delivery and authenticated decisions support retries without treating receipt as approval.
- **Alternatives considered**. Allowing local shadow definitions risks bypass. Treating a successful delivery as a vote cannot distinguish receipt from a decision.
