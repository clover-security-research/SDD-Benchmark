# Phase 0 research

Decisions below resolve the design choices left open in [the specification](spec.md).

## Host and credential boundaries

**Decision** Use requests with explicit redirect handling, PyJWT for GitHub App assertions and versioned Fernet keys from deployment secrets. Scope sessions, token caches and CA trust to the connection. Preserve base path and port. Validate each redirect, reject downgrade and strip authorization, cookies and sensitive bodies across origins. Allow private destinations through isolated provider egress with metadata and Plane control services excluded. Disclose plaintext transport risk before accepting HTTP.

**Rationale** All three libraries are pinned in apps/api/pyproject.toml. The helper in plane/license/utils/encryption.py can return empty strings on failure. Fail closed on key errors and retain key versions through rotation.

**Alternatives considered** Global CA changes, per-host allowlists and unrestricted redirect forwarding conflict with private installation support or credential isolation.

## Provider capabilities

**Decision** Use installation tokens for GitHub Apps and OAuth user tokens for personal access. Require a matching installation for GitHub App event coverage or register a repository hook for personal access where authorized. Use GitLab group hooks where available and project hooks otherwise. Probe GitHub API metadata and installation access, or GitLab version and group access. For personal accounts probe identity and repository listing. Bind OAuth state to member, workspace, host and expiry. Use manual registration on insufficient hook privileges.

**Rationale** Read access alone cannot establish delivery or write rights. Preserve pending setup and surface capability errors. A branch with no diff may be refused a draft by the provider. Test with a pushed change and explain that prerequisite on rejection.

**Alternatives considered** Polling cannot meet event latency reliably. Switching to a more privileged account breaks link ownership.

## Routing and automation

**Decision** Resolve within each authenticated workspace using target repository identity. Prefer the item's active link for mappings. For never-linked projects use only an explicit project policy. Copy workspace defaults by state group and name on link creation, resolving unique project states only. Flag unresolved choices as unset. Serialize effects per item and retain unlink snapshots.

**Rationale** State UUIDs are project-specific. Mutable shared activity alone would change frozen history.

**Alternatives considered** Applying the first matching link's states across projects risks incorrect transitions. Restricting discovery to linked projects misses valid mentions.

## Reliability and feedback

**Decision** Persist an inbox and transactional effect records in PostgreSQL. Use Celery for dispatch and Redis for shared rate windows. Schedule one summary flush five seconds after the first dirty change. Reconcile uncertain creates by a stable workspace-specific marker before retry. Hold ambiguous results for reconciliation.

**Rationale** Delivery IDs cannot deduplicate multiple registrations or a remote write whose response was lost. Database uniqueness survives worker restarts.

**Alternatives considered** Inline processing delays acknowledgements. Cache-only locks expire. An indefinitely sliding timer can starve active PRs.

## Rollout

**Decision** Import lazily under a workspace lock with persistent source mappings and run a separate fleet reconciliation before retirement.

**Rationale** The cascading relationships in apps/api/plane/db/models/integration/github.py include issue and comment history. WorkspaceIntegration.api_token identifies Plane access. Import provider material only from verified provider fields.

**Alternatives considered** Destructive schema conversion prevents recovery. Visit counts alone cannot account for dormant workspaces.
