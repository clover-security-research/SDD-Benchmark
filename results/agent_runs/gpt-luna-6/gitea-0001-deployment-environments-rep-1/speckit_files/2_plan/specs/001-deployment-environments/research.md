# Research: Deployment Environments and Approval Gates

## Decisions

### Reuse Gitea's Actions environment direction

**Decision**: Extend the Actions environment work under review in [Gitea PR #38149](https://github.com/go-gitea/gitea/pull/38149): persist a job's environment name, represent environment as an Actions secret/variable scope, and manage it through Actions settings and repository REST endpoints. Treat the PR as prior art only; it is open and its implementation is not part of this checkout. Add explicit deployment-attempt, approval, gate-decision, and audit-event records for this feature.

**Rationale**: The PR follows Gitea's current Actions structure and migration path. Its review history also documents concrete correctness cases: reusable workflow secret scoping must be applied before environment secrets are layered, and matrix environment data must not be mutated across evaluations. The plan will cover both as invariants.

**Alternatives considered**: Treating the open PR as merged code would be inaccurate. Replacing the existing Actions scope model with a separate environment-only secret system would duplicate validation, encryption, and resolution behavior.

### Hold jobs before runner task construction

**Decision**: Create the deployment attempt when the job is expanded, evaluate basic eligibility and rules before runner assignment, and keep held jobs out of task creation. Fetch environment secrets and variables only from the runner task assembly path after the persisted attempt is released.

**Rationale**: Gitea currently builds the runner payload in `services/actions/task.go`; that path loads secrets and variables immediately before returning the runner task. Placing the release check before that point gives a clear fail-closed boundary and avoids sending credentials to a runner while a job is held.

**Alternatives considered**: Sending the job to the runner and pausing there would expose a task and risk environment values being materialized before approval. Sleeping a worker for a wait timer would be fragile across process restarts and waste worker capacity.

### Match the spec's gate semantics

**Decision**: Require every configured protection to pass and require the configured number of distinct eligible reviewers. Team overlap counts once per person. Self-approval is denied. A reviewer must still have repository write access at decision time. Use a persisted deadline for wait timers, bounded to 30 days, following GitHub's documented timer maximum.

**Rationale**: GitHub provides precedent for required reviewers, wait timers, ref policies, and withholding environment secrets until rules pass ([GitHub environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)). GitLab blocks deployments until required approval rules are met ([GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/)). The spec sets stricter project-specific behavior than either product in some areas, so its explicit N-distinct-approver and all-gates requirements take precedence.

**Alternatives considered**: GitHub's reviewer configuration can allow one member of a reviewer set to approve, and GitLab's model includes multiple approval rules. Neither is sufficient as-is for this spec's minimum N distinct approvals. Automatically creating unknown environments on first workflow reference is also rejected because FR-003 requires fail-safe failure for unavailable names.

### Keep environment ownership and precedence explicit

**Decision**: Store repository and organization ownership in the environment model with a unique name per owner scope. Resolve a repository environment first, then an organization environment for that repository. Persist which environment ID was resolved on the deployment attempt.

**Rationale**: The spec explicitly defines repository precedence over a same-named shared organization environment. The open Gitea PR provides repository-environment and migration prior art; organization ownership extends that model in the later rollout.

**Alternatives considered**: Copying organization configuration into every repository would make updates inconsistent and obscure the source of a shared environment. Resolving by name on each later task retry could silently change the rules for an existing attempt.

### Use an append-only, verifiable environment event stream

**Decision**: Persist environment and deployment events as immutable records with an ordered per-scope sequence, previous-event digest, and current-event digest. Commit event writes in the same transaction as the environment or gate-state change. Support `actions:environment` filtering and keep deployment history addressable even after the environment is deleted.

**Rationale**: Gitea's current audit subsystem provides event attribution and action-family filtering, but the feature additionally requires tamper evidence, no ordinary-operation deletion, and durable per-deployment history. A domain event stream can meet those requirements without treating configurable audit retention as the source of truth.

**Alternatives considered**: Reusing only the general audit table would inherit its optional recording and retention behavior and has no event hash chain today. Storing a mutable JSON history field on the environment would make pagination, concurrent event writes, and verification harder.

### Verify external decisions and constrain outbound requests

**Decision**: Deliver the configured gate request through Gitea's safe outbound HTTP path with a signed request ID, then accept an authenticated callback only for the matching pending deployment attempt. Reject duplicate, stale, mismatched, and terminal-state callbacks. Reject local and sensitive instance destinations.

**Rationale**: GitHub's custom deployment protection rules show the request-and-decision pattern for third-party deployment gates ([GitHub custom protection rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)). The spec explicitly requires verification and resistance to late, duplicate, or unrelated decisions, and restricts unsafe destinations.

**Alternatives considered**: Trusting an unauthenticated callback or accepting a decision keyed only by environment name would permit spoofed or misdirected releases. Requiring the destination to be in the general outbound allow-list is not required by the spec; the implementation instead applies the stated local/sensitive endpoint restriction.

### Use existing Gitea interfaces and database workflow

**Decision**: Implement persistence in `models/actions`, services in `services/actions`, UI/API handlers in existing `routers` packages, request/response types in `modules/structs`, and schema updates through `modelmigration`. Generate Swagger/OpenAPI artifacts as part of the eventual API implementation.

**Rationale**: This follows `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, and `docs/development.md`, and works with Gitea's XORM and supported SQL engines. The current checkout's v29 migration registry ends at migration 369.

**Alternatives considered**: A new service or framework would add dependencies and violate the current package architecture without helping the feature.

## Repository Findings

- Actions runner tasks are assembled in `services/actions/task.go`; secrets and variables are fetched immediately before a task is returned.
- Actions secret data is encrypted with the configured secret key in `models/secret`; variables already have repository and organization scopes in `models/actions`.
- The API guide requires request/response structs in `modules/structs`, Swagger registration, and pagination for list endpoints.
- Migration functions are registered centrally in `modelmigration/migrations.go`; this checkout uses `modelmigration/v29` for migrations after the v1.28 boundary.
- Web pages use Go templates for standard settings pages, with Vue/TypeScript for more interactive behaviors.
- The constitution file is still the Spec Kit placeholder template and has no ratified principles.

## References

- [Gitea PR #38149: deployment environments for scoped secrets and variables](https://github.com/go-gitea/gitea/pull/38149)
- [GitHub deployment environments and protection rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
- [GitHub REST API: deployment environments](https://docs.github.com/en/rest/deployments/environments)
- [GitHub REST API: pending deployment review](https://docs.github.com/en/rest/actions/workflow-runs)
- [GitLab protected environments](https://docs.gitlab.com/ci/environments/protected_environments/)
- [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/)
- [GitLab protected environments API](https://docs.gitlab.com/api/protected_environments/)
