# Support Center research

## Persistence and compatibility

- **Decision** — Add relational storage via sqlstore. Keep legacy KV data available through an instance-only adapter with stable UIDs, existing response shapes and existing download redirects. Keep legacy data in its original namespace during mixed-version upgrades and gate new surfaces until the new backend is deployed everywhere. Mark archives with a persisted encryption bit. For legacy data inspect the archive format conservatively and allow only legacy download if metadata is insufficient for inspection.
- **Rationale** — The KV store in `pkg/services/supportbundles/supportbundlesimpl/store.go` stores JSON with tar bytes and protects writes using a local mutex. Relational transactions can serialize share mutations, job claims and expiry across replicas. Keep list projections small and read bytes on demand.
- **Alternatives considered** — Extend KV with additional records, or use local files and a distributed lock. Both add coordination and publication failure modes.

## Authorization and UI

- **Decision** — Preserve `fixed:support.bundles:reader` and `fixed:support.bundles:writer`, extend the writer with share permissions, and add a fixed publisher-management role. Gate scope using the authenticated requester and role actions, with `server_admin_only=true` requiring server-admin authority on instance paths. When false, keep the existing instance grants. Grant org Admins and Grafana Admins relevant actions with org access bound to the active org. Add separate navigation entries and reuse Grafana UI, i18n and RTK Query for new pages.
- **Rationale** — Existing access-control registration lives in `pkg/services/supportbundles/supportbundlesimpl/models.go`. The role model supports Enterprise delegated readers. Row authorization is still required for direct IDs and file requests.
- **Alternatives considered** — Sole reliance on page visibility or global roles. Neither enforces record scope.

## Collection and disclosure

- **Decision** — Use org-aware plugin CheckHealth as in `pkg/api/datasources.go` and `pkg/registry/apis/datasource/sub_health.go`. Reuse `pkg/infra/httpclient/harcapture` schema and HTTP client provider transport configuration. Implement a bounded sanitizer before writing artifact bytes. Extra probes require operator approval for target and each redirect and verifiable resolved connections, including through configured proxies. Fail closed when the connection path cannot verify destination policy. Use HTTP GET, ten redirects and one 15-second budget per additional endpoint. Default the configurable endpoint cap to ten, with explicit operator authorization required before any additional probe.
- **Rationale** — The existing HAR recorder handles raw exchanges. Purpose-built capture must bound reads and disclose only reviewed fields. When a plugin performs external or non-HTTP work, retain the normal health outcome and emit an empty HAR with capture availability noted. Omit unobserved network details.
- **Alternatives considered** — Unfiltered HAR serialization and duplicate HTTP probes. Both introduce unnecessary disclosure or change the health check's behavior.

## Logging, recipe verification and scheduling

- **Decision** — Extend `pkg/infra/log` with a bounded per-replica ring of classified, sanitized events and typed org context for supported loggers. Fall back to configured levels and the newest still-active authorized override per event. Track replica boot identities and deployment generation in shared SQL. A rolling restart starts at baseline then reconciles live overrides. A full restart restores the configured baseline and invalidates the prior generation's logging overrides while durable bundle jobs remain eligible. Poll and reconcile in under one minute. Verify Ed25519 over RFC 8785 canonical JSON with a conformant canonicalizer and test vectors. Require a product-owned Grafana Labs Support public key before preview release, with an injected test publisher for development.
- **Rationale** — Existing named loggers and runtime context provide an integration point. Typed scope prevents an org recipe from raising global levels. Fenced jobs and deterministic override precedence handle races and recovery.
- **Alternatives considered** — Global process filters for all recipes, in-memory timers and reserializing JSON through ordinary Go marshaling. These would lose scope, job durability or cross-publisher interoperability.

## Sharing, settings and telemetry

- **Decision** — Use 32 random bytes and store a SHA-256 verifier. Deliver the bearer in a URL fragment and use a dedicated redacted authorization header for public resource requests. Return the bearer once, with any recipe-generated share delivered only through an authorized one-time result claim with atomic creation. Keep expiry fixed at creation and condition retention on live links. Use existing config env overrides, metrics registration and usage metrics provider. Preserve `stats.bundles.count`, and keep metric dimensions limited to bounded enums.
- **Rationale** — A fragment avoids sending secrets in HTTP URLs. Shared SQL provides one source of truth for revocation and expiry. One-time recipe delivery avoids recoverable bearer persistence. If delivery is interrupted after claim, the authorized user can revoke that link and create a replacement.
- **Alternatives considered** — Bearers in URL paths, recoverable bearer storage and rolling expiry. These increase disclosure risk or conflict with the expiry contract.
