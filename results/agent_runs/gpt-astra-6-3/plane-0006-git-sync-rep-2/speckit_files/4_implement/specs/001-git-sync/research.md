# Phase 0 research

Decisions below resolve the design choices in [the specification](spec.md).

## Access and deployment

**Decision.** Use DRF adapters for app and v1 over shared scoped queries. Mirror active membership and restricted guest creator visibility in `apps/api/plane/app/views/issue/base.py`. Use separate workspace-bound OAuth grants with single-use state bound to user, workspace, provider and expiry. Keep provider identities separate from sign-in.

**Rationale.** A valid API key or provider login alone conveys no project rights. Instance settings in plane/license can supply hosted app and OAuth configuration. Use its Fernet encryption utility and reject empty encryption results.

**Alternatives considered.** Reusing login tokens conflates consent with login. Separate v1 authorization logic risks diverging guest visibility.

## Host transport

**Decision.** Build GitHub and GitLab adapters over requests using pinning patterns in `plane/utils/url_security.py`. Isolate Git traffic in a deployment egress boundary with routes to customer private networks and no access to platform services, metadata or loopback. Validate every DNS result and redirect hop, pin the selected IP retaining TLS hostname and optional CA, reject userinfo, query and fragment in configured bases. Preserve path prefixes. Follow bounded redirects within authorized provider scope only. Warn before HTTP because transport is cleartext.

**Rationale.** Private routing must work without per-host Plane edits. Bind credentials to approved origins and prefixes. Require fresh credentials on base change. Keep general URL safety defaults intact.

**Alternatives considered.** Public-only fetch excludes internal GitLab. Unrestricted redirects expose secrets. A global CA change affects unrelated tenants.

## Delivery and projections

**Decision.** Use PostgreSQL as durable inbox and effect ledger, Celery for fan-out and periodic recovery, Redis for atomic rolling rate windows and short-lived panel invalidation counters. Maintain shared identity and immutable revisions with workspace-scoped observations and item-specific revision pointers.

**Rationale.** The receiving grant determines eligible links. Mutable global artifact fields would update frozen projects. Durable item effects survive queue redelivery and diagnostic expiry.

**Alternatives considered.** Synchronous provider calls threaten acknowledgment latency. Redis-only deduplication loses correctness on eviction. Per-project ingestion duplicates shared history.

## Attribution and comments

**Decision.** Extend the existing issue activity pipeline with Git provenance. Use a durable, serialized summary job per workspace and base PR with an opaque marker for remote reconciliation. Select the first still-eligible originating link deterministically and retain its grant while valid.

**Rationale.** Fork authors need no Plane identity. An ambiguous provider timeout requires checking the base PR for the marker before retry. Pause if ownership or write outcome cannot be verified.

**Alternatives considered.** Per-link comments duplicate summaries. Blind retries can create duplicates. Silent credential fallback violates account selection.

## Upgrade

**Decision.** Copy and reconcile by source UUID from `apps/api/plane/db/models/integration/{base,github}.py` on first settings entry. Treat WorkspaceIntegration.api_token as Plane authentication. Validate provider material separately from integration config and repository sync credentials.

**Rationale.** Legacy repositories are project scoped and GitHub issues are distinct from PRs. Preserve those mappings independently.

**Alternatives considered.** A destructive schema migration cannot recover incomplete grants or demonstrate source-level parity. A background-only import before first access changes rollout timing.
