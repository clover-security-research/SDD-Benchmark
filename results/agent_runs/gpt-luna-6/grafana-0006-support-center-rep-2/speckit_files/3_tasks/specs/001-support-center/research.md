# Research: Support Center

## Decisions

### Extend the existing support-bundle subsystem

**Decision**: Extend `pkg/services/supportbundles` and `pkg/services/supportbundles/supportbundlesimpl`, preserving `POST /api/support-bundles` with `{ "collectors": [...] }`, the registered collector model, asynchronous bundle creation, tar.gz archive format, and age encryption.

**Rationale**: The current implementation already provides collector registration, bundle lifecycle, API routing, background cleanup, encryption, and frontend pages. The existing request shape is also an explicit compatibility requirement (FR-007). The change can add scope and new operations while retaining established behavior and legacy bundle access.

**Alternatives considered**: Create a new Support Center service and migrate or proxy existing routes. This would duplicate the collector and archive lifecycle and risks breaking scripts and existing bundle downloads.

### Use SQL for new lifecycle metadata and KV for archive payloads

**Decision**: Continue storing compressed archive bytes in the existing namespaced KV path. Add SQL-backed metadata for new bundle scope, share links, trusted publishers, and recipe runs. Use a nullable organization identifier plus an explicit instance/organization scope for newly created bundles. Treat legacy records without a scope as instance-wide while they remain in KV.

**Rationale**: Existing KV storage is sufficient for archive payloads and legacy records. Share creation has a hard three-active-link limit, and downloads renew expiry while deletion and revocation change link state. SQL transactions and constraints provide a shared, multi-replica serialization point for those lifecycle changes and explicit tenant scoping. Existing 72-hour legacy retention remains intact.

**Alternatives considered**: Keep all new data in JSON KV records. This preserves a single storage path but offers no cross-replica atomic enforcement for link limits and renewals. Move archive bytes to SQL as well. This adds a large-blob migration without helping the required metadata operations.

### Derive organization scope from the signed-in request context

**Decision**: Organization list/create/read/delete and publisher management operate only on the authenticated user's current organization. Do not accept a client-selected organization ID as authorization input. Instance-wide operations remain available through the existing server-administrator policy and `server_admin_only` behavior. Enforce scope in the service/store query and authorization checks, not only in the UI.

**Rationale**: The current API uses Grafana request context and fixed access-control actions. The feature requires strict organization isolation, and client-supplied IDs would widen the authorization surface. Existing reader/writer roles in `supportbundlesimpl/models.go` can be extended with the organization-bundle policy while preserving server-admin access.

**Alternatives considered**: Add arbitrary organization IDs to routes or request bodies. This would require every caller to reason about cross-organization grants and would make accidental scope bypass easier.

### Classify collectors and retain established collector IDs

**Decision**: Add explicit organization/instance scope metadata to registered collectors. Preserve current collector UIDs and accept existing `{collectors: [...]}` requests unchanged. Server-side validation filters offered and executable collectors by scope; required collectors remain always included. Apply the spec's organization and instance defaults separately.

**Rationale**: The current `Collector` has default/included metadata but no tenant classification. Stable UIDs preserve script compatibility, while server-side filtering prevents a forged request from selecting instance-only data in an organization bundle.

**Alternatives considered**: Create separate registries or rename collectors for the new product. This duplicates registrations and breaks existing scripts using established collector selections.

### Use the existing datasource health RPC and a bounded HTTP client for connectivity

**Decision**: Run datasource checks through Grafana's datasource/plugin health-check path, under the requesting organization context. Normalize each result into the Support Center connectivity model. Add an optional structured diagnostics payload for plugins that can report their request/response details; preserve health status and available diagnostics for plugins that do not. Run user-added endpoints through a server-side HTTP(S) client with the spec's 15-second deadline, 10-redirect limit, and 64 KB response-body cap. Validate every redirect target and keep checks independent so a failure does not abort bundle collection.

**Rationale**: Datasource drivers own their protocols and credentials, so generic HTTP probing cannot replace plugin health checks. Grafana's existing `CheckHealth` flow already builds plugin context for the datasource and checks the datasource URL using the request validator. A structured diagnostics extension provides request-level data when the driver can expose it; older plugins still return a useful per-source health result. Direct HTTP is appropriate for the additional HTTP/HTTPS targets in FR-009.

**Alternatives considered**: Probe every datasource URL with a generic HTTP GET. This fails for non-HTTP datasource protocols and bypasses driver-specific configuration. Fail bundle creation when a check fails. This conflicts with FR-008/009 and the specified edge case that preserves other collected files.

### Redact once before archive construction and share only redacted content

**Decision**: Insert a redaction stage between collector/check output and archive construction. Use known secret values and sensitive settings metadata from Grafana's configuration/secrets paths, plus credential-oriented URL, header, and structured-body rules for connectivity output. Persist the redacted files as the canonical content used by archive download, authenticated viewer, public viewer, and Copy as cURL. Never persist or log raw public share tokens.

**Rationale**: FR-012 requires redaction before any channel exposes data. A single canonical redacted representation avoids viewer/archive discrepancies and accidental disclosure through cURL. Token hashes allow a link to be validated without storing its bearer secret.

**Alternatives considered**: Redact independently in each UI and download handler. This is easy to bypass through an alternate route and can produce inconsistent artifacts. Redact only at render time. This leaves the downloaded archive and persisted source data exposed.

### Capture a bounded recent log excerpt on the collecting replica

**Decision**: Add a bounded, line-based recent-log capture to Grafana's logging path and expose it as an always-included server-log collector. Use the configured line limit (2,000 by default), identify the collecting replica in bundle metadata and the log file, and avoid aggregating logs from other replicas.

**Rationale**: Existing support bundle collectors provide basic information, settings, database, plugin, user, folder, and usage data, but do not provide a recent server-log excerpt. In a multi-replica deployment, the spec explicitly says the excerpt describes the replica that collected it. A local bounded buffer provides recent lines without reading arbitrary host log files or shipping logs across replicas.

**Alternatives considered**: Read the configured log file path. This is unavailable for console/syslog deployments and may be outside Grafana's access. Aggregate logs across replicas. This requires a distributed log transport and obscures which node produced an event.

### Verify recipes with Ed25519 over the submitted payload bytes

**Decision**: Define a versioned JSON recipe envelope containing publisher ID, expiration, payload bytes, and detached Ed25519 signature. Verify the signature over the exact payload bytes before parsing or acting. Resolve the publisher key and display name from built-in Grafana Support or the applicable instance/organization trust store. Verification is read-only. Cap each temporary logging step at 1,440 minutes and persist recipe-run state for scheduled work and status.

**Rationale**: Ed25519 is available in Go's standard library and provides a clear publisher-key verification contract. Signing exact bytes avoids introducing ambiguous JSON canonicalization rules. Separate verification from apply satisfies FR-018/019; persisted runs make delayed collection and status visible across server restarts and replicas.

**Alternatives considered**: Accept unsigned JSON or treat an untrusted publisher as a warning. This contradicts the refusal requirement. Sign a parsed JSON map without specifying canonicalization. Different serializers could produce different signatures for equivalent values.

### Gate the feature through `supportCenter` and retain existing configuration behavior

**Decision**: Add the `supportCenter` feature toggle and Support Center configuration keys in `[support_bundles]`. Expose resolved settings through frontend settings. Keep the existing `[support_bundles] enabled`, `server_admin_only`, and encryption key behavior compatible; the new toggle gates Support Center routes and APIs, while share, organization bundle, endpoint-count, log-line, and link-expiry settings control their respective capabilities.

**Rationale**: FR-027 names the toggle, and current route/config code already exposes `supportBundlesEnabled` from `[support_bundles] enabled`. Centralizing the new settings in the existing section avoids parallel configuration sources and lets gradual rollout preserve established operations.

**Alternatives considered**: Reuse the historical `supportBundles` feature flag name. The current codebase has only its legacy toggle history entry and the feature explicitly requires `supportCenter`. Add a separate section for each subfeature. This fragments administration and risks inconsistent defaults.

## Repository Findings

- `pkg/services/supportbundles/interface.go` defines bundles and collector registration contracts. `Collector` currently has no organization/instance classification.
- `pkg/services/supportbundles/supportbundlesimpl/service.go` performs asynchronous collection with a 20-minute timeout and runs daily cleanup. `store.go` uses namespaced KV storage and a 72-hour default retention.
- `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` gathers registered items into tar.gz and applies `age` encryption when public keys are configured.
- `pkg/services/supportbundles/supportbundlesimpl/api.go` exposes list/create/download/delete/collector routes. The create request is `{ "collectors": [...] }`.
- `pkg/services/supportbundles/supportbundlesimpl/models.go` declares `support.bundles:read`, `support.bundles:create`, and `support.bundles:delete`, plus fixed reader/writer roles.
- `public/app/features/support-bundles/`, `public/app/types/supportBundles.ts`, and `public/app/routes/routes.tsx` implement the existing list and creation views and routes.
- `pkg/api/frontendsettings/frontendsettings.go` and the nav tree read `[support_bundles] enabled`; `conf/defaults.ini` and `conf/sample.ini` document the existing section.
- `pkg/api/datasources.go` uses plugin `CheckHealth` and validates the datasource URL before invoking it. Plugin health responses expose status, message, and optional JSON details, not a universal raw HTTP exchange record.
- `.specify/memory/constitution.md` is a placeholder template, so it contains no ratified principles or gates.
