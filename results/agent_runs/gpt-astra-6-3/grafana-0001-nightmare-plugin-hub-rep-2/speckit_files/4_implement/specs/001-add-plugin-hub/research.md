# Phase 0 research

## Account scope and runtime ownership

**Decision** — Require a deployment adapter for authenticated account membership, admin status, entitlement, stack directory and target permission checks. Use one authoritative account catalog with authenticated pull workers on isolated Grafana stacks. A single-instance Enterprise deployment can bind one account and stack locally. Test with injected providers. Deny missing bindings.

**Rationale** — Grafana organization membership alone cannot identify all stacks. The plugin registry in pkg/plugins/manager/registry operates at server scope. Require an exclusive runtime per stack and explicit destination organization for connections. Reject ambiguous shared runtimes.

**Alternatives considered** — Mapping every org to a stack could expose backend code across tenants. Independent catalog copies would allow stale approvals.

## Roles and UI

**Decision** — Extend pkg/services/pluginsintegration/pluginaccesscontrol with separate submit and curate actions. Reuse ActionInstall directly. Add a member route alongside public/app/features/plugins/admin/routes.tsx with RTK Query and localized Grafana UI components.

**Rationale** — AdminAccessEvaluator also accepts plugins:write and excludes ordinary readers. UI capabilities guide presentation while handlers and workers enforce policy.

**Alternatives considered** — Reusing the admin page guard would conflate rights.

## Trust and distribution

**Decision** — Use the existing MANIFEST.txt verifier primitives with a strict Hub policy. Generate account keys through a server-only signer backed by encrypted storage. Use a signed extension for private asset URLs and hashes. Bind public source and template separately in the immutable approval record. Reject unsupported external references.

**Rationale** — Public artifacts must remain upstream and cannot be re-signed. Existing local exceptions cannot establish Hub trust. Use the Grafana key retriever only in connected mode with authenticated key updates. Offline administrators import authenticated public key bundles locally and use internal private stores. Public downloads are unavailable offline.

**Alternatives considered** — A public mirror violates origin requirements. A shared unsigned allowlist defeats signed-only loading.

## Deployment and recovery

**Decision** — Use durable SQL work rows, fenced leases and stack-local generation journals. Stage files outside discovery. Apply connections through pkg/services/datasources with Grafana secrets services. Require envelope encryption and a supported credential schema.

**Rationale** — SQL cannot atomically switch a process, filesystem and connection. A recoverable activation boundary protects the previous generation across crashes.

**Alternatives considered** — Direct in-place installer calls risk losing the previous release. In-memory queues lose retries and cannot enforce an account limit across replicas.

## Scheduling and reporting

**Decision** — Queue enrollment at approval and reconcile existing installations hourly with jitter and on unpin. Use local aggregate queries over lifecycle records and periodic snapshots.

**Rationale** — Hourly checks leave recovery time within the 48-hour target. Durable timestamps retain outstanding waits without high-cardinality metric labels.

**Alternatives considered** — Completion-only telemetry hides stalled stacks. External analytics would violate offline boundaries.
