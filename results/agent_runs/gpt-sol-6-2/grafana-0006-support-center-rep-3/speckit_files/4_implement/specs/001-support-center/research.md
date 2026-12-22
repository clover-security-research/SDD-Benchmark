# Support Center Research

## Scope and compatibility

**Decision** — Keep the existing instance API, collector IDs, archive names, and UIDs. Introduce explicitly org-scoped APIs, deriving the org from the authenticated session. Apply scope and action checks to every metadata, content, and mutation request. Preserve the legacy server-admin-only setting and require explicit instance authority for cross-scope visibility and instance-wide overrides.

**Rationale** — `supportbundlesimpl/api.go` exposes the current routes and `models.go` registers the legacy conditional fixed grants. Current-org delegation needs its own permission boundary.

**Alternatives considered** — Changing the meaning of the old routes would break current callers. Trusting a supplied org ID would allow callers to select the authorization boundary.

## Shared state and legacy archives

**Decision** — Use Grafana SQL migrations and transactional state transitions for new records. Read the org-zero `supportbundle` KV namespace as an instance-only compatibility source, merge it into instance listing, and preserve its download references and usage counter semantics. Apply transactional deletion or a SQL tombstone during coexistence to avoid resurrecting legacy rows. Treat historical archives without verified redaction metadata as download-only.

**Rationale** — The current KV store persists archive bytes inside JSON and depends on a process mutex for its counter. SQL transactions can serialize mutations and enforce uniqueness across replicas. Historical records lack trustworthy per-bundle encryption and viewer eligibility metadata.

**Alternatives considered** — A remote object store introduces an external dependency. Rewriting historical archives could invalidate existing archives and encryption.

## Diagnostics and artifacts

**Decision** — Reuse the normal health check behind `pkg/api/datasources.go`, with an explicitly scoped data source and plugin context. Capture HAR only where the transport is observable. Reuse the Grafana HTTP client provider and operator proxy settings for extra GET checks, with explicit operator-approved destination policy, enforcement at resolution and connection time, and validation on every redirect. Require a compatible outbound proxy enforcement path for proxied targets. Send every collector through a typed redaction and artifact writer before persistence.

**Rationale** — The OSS data source validator alone does not enforce the endpoint policy. Plugin health checks can run outside Grafana's HTTP transport. Existing plugin settings collection across orgs needs an explicit org-filtered projection in org bundles.

**Alternatives considered** — Generic HTTP probes would change data source health semantics. A raw network or log dump cannot enforce the disclosure requirements. Use conservative field allowlists and omit response content or diagnostic fields where safe disclosure cannot be established.

## Signed recipes and replica logging

**Decision** — Version the recipe schema, use RFC 8785 canonical JSON for the signed object, and verify with Go Ed25519. Strictly validate the complete recipe before apply. Store desired logging overrides and reserved collection state in SQL. Use a replica-local reconciler and bounded structured log capture in `pkg/infra/log/`. Restrict org overrides to registered call sites with trusted org attribution. Resolve the built-in Grafana Labs key from the project's authorized release configuration, with a test-only publisher for fixtures.

**Rationale** — Existing named logger filters apply process-wide. An org override must select events by trusted org context. Shared desired state supports startup reconciliation, conflict detection, and expiry across replicas. Use a unique recipe-to-bundle relation and fenced job claims so a retry can only publish the reserved bundle.

**Alternatives considered** — Process-local timers lose state on restart. Arbitrary logger names or script steps would defeat scope and validation. Signing original pasted bytes would make verification depend on formatting.

## Public link and UI

**Decision** — Issue an opaque random bearer token once, store its digest, and authorize each share request against current link and bundle state. Use a signed-out route and isolated read-only API with explicit cache and referrer controls. Build the authenticated screens in the existing support-bundles feature with Grafana UI and RTK Query. Use plain text rendering for logs, JSON, and HAR bodies.

**Rationale** — Shared SQL state makes revocation, retention, and the three-link limit enforceable across replicas. A common viewer can enforce the same redacted file contract for authenticated and signed-out readers.

**Alternatives considered** — Stateless signed download URLs cannot enforce immediate revocation. Browser-persisted tokens enlarge disclosure risk. Rendering captured HTML would expose untrusted content to the viewer.
