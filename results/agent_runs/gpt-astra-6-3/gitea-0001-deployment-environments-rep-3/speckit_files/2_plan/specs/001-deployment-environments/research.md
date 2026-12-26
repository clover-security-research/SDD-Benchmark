# Research and design decisions

## Workflow and trust

**Decision.** Follow [GitHub’s job environment model](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) and [GitLab’s independent deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/). Accept a scalar name or mapping with name and optional display URL. Preserve the declaration from workflow YAML alongside actionslib parsing. Resolve expressions with existing job contexts after matrix expansion and needs, without environment values. Reject malformed or unresolved declarations visibly.

**Rationale.** Ordinary approval and the fork exception for pull_request_target in models/secret cannot establish deployment trust. Retain original event provenance, PR head repository and author, caller chain and pinned workflow sources. Require ordinary execution and secret permission, trusted same-repository changes by writers and trusted workflow revisions throughout. Verify external reusable sources against repository-controlled immutable pins and trusted source ownership. Deny unverifiable provenance. Never infer trust from the retry actor.

**Alternatives considered.** Implicit creation, run-wide consent and a check only in the UI cannot enforce job isolation.

## Scheduling and comparisons

**Decision.** Keep held jobs blocked with a separate attempt record. Use the Actions emitter plus periodic database reconciliation. Match case-sensitive short refs with validated slash-based doublestar.Match patterns, checked separately by kind. Reject unsupported syntax beyond literals, * and **. Use Git tree comparison between recorded commits, including divergent histories. Pin the successful baseline shown and require renewed review if it changes.

**Rationale.** models/actions/run_job_queue.go selects waiting jobs with no task. AttemptJobID survives reruns. A new concrete job and run attempt distinguish fresh decisions. Persisted deadlines survive restarts.

**Alternatives considered.** A new runner result would affect status aggregation and clients. Sleeping workers lose deadlines. Comparing branch tips changes the reviewed content.

## Storage and evidence

**Decision.** Use XORM and separate encrypted environment secrets. Require instance audit enabled for deployment operation. If unavailable, refuse changes and starts, surface an operational error and log sanitized failures. Use a mandatory transactional audit writer and independently retained signed checkpoints for integrity verification.

**Rationale.** models/secret requires one owner or repository. Reusing those rows risks ordinary lookup. services/audit/event.go can skip disabled auditing and suppress insertion errors. Database-only chains cannot detect truncation without a trusted head.

**Alternatives considered.** General activity feeds lack integrity guarantees. Requiring an external deployment orchestrator would duplicate Actions scheduling.

## Shared controls

**Decision.** Resolve inherited names at runtime. Use durable outgoing work with the webhook transport restrictions and a dedicated per-gate signing key for decisions. Reject redirects. Require instance admin session confirmation for emergency release.

**Rationale.** Ownership transfers and name collisions must affect outstanding work. A distinct authenticated request binds consent to a single deployment.

**Alternatives considered.** Copying shared policies permits drift. Run-level callbacks and generic repository admin bypass lack the required scope.
