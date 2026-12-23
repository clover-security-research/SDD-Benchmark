# Research: Support Center

This research resolves implementation choices from the feature specification against the current Grafana codebase. No unresolved technical choices remain for the plan.

## Codebase evidence

- The support-bundle domain and collector interface are in pkg/services/supportbundles/interface.go; service, API, archive, and KV-backed persistence are in pkg/services/supportbundles/supportbundlesimpl/.
- Current authenticated routes and compatibility behavior are in supportbundlesimpl/api.go. Fixed support-bundle roles are declared in supportbundlesimpl/models.go.
- Current React list and create pages are in public/app/features/support-bundles/, with lazy routes in public/app/routes/routes.tsx and support navigation in public/app/core/navtree/sections/help.navEntry.ts.
- Data-source health checking and request validation are in pkg/api/datasources.go. The CheckHealth result does not expose request/response exchanges.
- Per-logger filters are built from static configuration in pkg/infra/log/log.go; there is no current runtime per-logger level setter.
- Support bundle usage statistics register through usagestats in supportbundlesimpl/service.go. The feature toggle workflow is generated from pkg/services/featuremgmt/toggles_gen.csv.

## Existing support-bundle foundation

**Decision**: Extend the current Go support-bundle domain and service rather than create a separate support-bundle implementation. Keep the existing archive format and download route, extend the bundle and collector models with scope metadata, and treat legacy records without a scope as instance-wide.

**Rationale**: Bundle behavior already lives under pkg/services/supportbundles. supportbundlesimpl registers collectors, performs asynchronous collection, writes tar.gz archives, optionally wraps them with age encryption, serves the /api/support-bundles endpoints, and stores records in the shared SQL-backed KV service. The existing POST request accepts a collectors list. These are direct compatibility points for FR-002 and FR-027.

**Alternatives considered**: A new independent service would duplicate the collector registry, archive behavior, access control, and download path. Replacing the existing API would break clients and is unnecessary.

## Organization and instance scope

**Decision**: Add explicit scope and organization ID to bundle metadata and scope classification to every collector. Resolve scope from the requester and route: organization admins are restricted to their current organization; instance-level operations require server-admin permission. Filter collector discovery and execution using the same scope. Add explicit organization-aware access-control actions and retain separate instance-wide authorization. Grant organization admins create/read and publisher-management actions by default; keep editors and viewers denied by default, while allowing organization admins to grant read access through standard role management.

**Rationale**: Current support bundle actions are global fixed roles in supportbundlesimpl/models.go, and existing collectors do not declare a scope. The collector settings output is instance-wide and therefore cannot be offered to an organization user. Scope must be checked at both API and collection layers to avoid data crossing organization boundaries.

**Alternatives considered**: Frontend-only collector filtering is insufficient because clients can submit collector IDs directly. Treating all current collectors as organization-safe would expose instance settings and other-organization data.

## Persistence and replica behavior

**Decision**: Keep archive bytes and the compatibility-oriented bundle record in the shared KV namespaces already used by the bundle service. Add SQL-backed tables for shares, publisher trust, recipe runs and durable logging actions, plus structured support-center audit records. Use database transactions for share creation/revocation, active-link limits, download accounting, and expiry extension. Every public share request must re-read its share state and bundle state from shared storage. Keep archive contents out of relational audit records.

**Rationale**: The existing KV implementation uses Grafana’s SQL-backed KV service and is shared across replicas. It preserves current records and archive download behavior. Shares, publishers, recipe runs, and audit events need indexed queries, uniqueness checks, and transactional state changes that the KV interface does not provide. Grafana already has shared sqlstore migrations and an internal NATS publisher/subscriber for replica notifications.

**Alternatives considered**: Process memory or local files fail HA and restart requirements. Storing new workflow state as opaque JSON KV values cannot safely enforce concurrent three-link limits or support expiry and audit queries. Moving existing archive bytes to a new SQL schema would add migration risk without improving the archive path.

## Connectivity and data-source diagnostics

**Decision**: Reuse the existing data-source lookup, plugin context, request validation, and CheckHealth call paths. Add opt-in diagnostic capture for the HTTP client exchanges made during health checks; keep this capture request-scoped so normal health checks are unchanged. Use a bounded HTTP client for added endpoints with only HTTP/HTTPS schemes, a 15-second per-target timeout, at most 10 redirects, and at most 64 KB of recorded response content per exchange. Continue other checks after one target fails. Validate each redirect destination and reject unsupported schemes. Apply setting-name redaction plus redact credential-bearing HTTP headers and render all captured bodies as inert text.

**Rationale**: pkg/api/datasources.go already calls the plugin health-check interface with plugin context and URL validation, but its response exposes only status/message/details, not the HTTP exchange history required by FR-009. A separate capture hook at the backend plugin HTTP client boundary is needed to retain request and TLS details. Endpoint validation and response limits keep diagnostic collection bounded and prevent redirect-based scope escape. Inert text rendering follows the spec assumption and avoids executing captured markup.

**Alternatives considered**: Calling the current CheckHealth API alone cannot produce the required exchange records. Replacing plugin health checks with raw network requests would bypass plugin-specific authentication and behavior. Capturing unbounded response bodies or rendering them as HTML would create privacy and content-execution risks.

## Share credentials and anonymous access

**Decision**: Generate each share credential from 32 cryptographically random bytes, encode it as URL-safe unpadded base64, and persist only its SHA-256 digest. Return the full credential only at creation. Serve anonymous review and download through dedicated public routes that resolve the digest, validate expiry/revocation and bundle existence, and expose access only to that bundle. Redact credentials from request/access logs and send no-referrer and no-store response headers on share pages. Enforce no more than three active links with a transaction scoped to the bundle. Successful downloads increment count, set last-download time, and roll expiry to seven days later. Keep a bundle while any active share remains.

**Rationale**: 256-bit random credentials are not feasibly guessable, so a one-way digest can be indexed without storing a reusable bearer credential. Dedicated routes avoid widening normal signed-in bundle authorization. SQL-backed transactions support link limits and download/expiry updates across replicas.

**Alternatives considered**: Persisting the raw URL credential would expose active bearer access in database dumps. Reusing the signed-in download route would not provide account-free access. A process-local counter would allow concurrent replica requests to exceed the per-bundle limit.

## Recipe format, trust, and verification

**Decision**: Define a versioned, strict JSON recipe schema with typed fields and a fixed canonical signature payload. Reject unknown step types, unsupported values, invalid publisher keys, malformed signatures, and expired recipes before creating a run. Verify signatures with Go crypto/ed25519. The canonical payload is produced from the validated typed representation with a fixed field order and no floating-point or free-form map values. Identify publishers by the required first 16 lowercase hexadecimal characters of the SHA-256 public-key fingerprint. Ship the Grafana Labs Support public key as a built-in trusted publisher; persist server and organization publisher records separately, with organization records keyed by org ID.

**Rationale**: The spec requires Ed25519 and canonical recipe content but does not specify a serialization. A versioned typed representation makes the signed bytes deterministic without a new crypto dependency. Keeping publisher scope in the record key makes organization trust isolation enforceable in storage and authorization.

**Alternatives considered**: Signing raw submitted JSON makes insignificant whitespace and key order change the signed bytes. Accepting arbitrary maps or step names would make the signed action surface difficult to validate. Sharing one mutable publisher list across organizations violates the specified trust boundary.

## Temporary logger actions across replicas

**Decision**: Add a runtime per-logger override manager in pkg/infra/log. Persist logger name, requested level, previous configured level, recipe run, expiry, and state in shared storage. Apply overrides locally on every replica through Grafana’s existing internal NATS notification path, with startup and periodic reconciliation from shared state. On expiry, Stop now, or server restart, restore the prior configured level and clear the active override; a restarted server does not resume a temporary override. Restrict logger names and levels to an allowlisted, validated form before applying.

**Rationale**: The current logging package builds filters from static configuration and has no runtime per-logger setter. Updating only one process would violate FR-023. Shared records and internal replica notification provide coordinated changes without an additional external service; startup reconciliation covers missed notifications and restart restoration.

**Alternatives considered**: Editing configuration files does not provide a safe temporary change or reliable restore behavior. Process-local logger updates fail in HA. Introducing an external coordination service conflicts with the deployment constraint.

## Configuration, feature management, and reporting

**Decision**: Add a supportCenter feature toggle through the repository feature-toggle generation workflow, and add Support Center limits to Grafana configuration with the spec defaults: organization bundles enabled, sharing enabled, seven-day share expiry, 2,000 log lines, and 10 additional endpoints. Keep the existing support_bundles enabled and server_admin_only settings meaningful for legacy instance-wide operation. Register aggregate usage metrics through the existing usagestats service and record required action details in the structured support-center audit store.

Keep the existing collector output unchanged. For instance bundles, retain current defaults while always including basic and the new server-logs collector. For organization bundles, use the spec’s organization defaults and always-included collectors, excluding instance-only collectors such as settings.

**Rationale**: The spec names the rollout toggle and configurable limits. Current support_bundles configuration gates bundle registration, frontend settings, and nav visibility. The existing support bundle service registers usage statistics through usagestats, but aggregate usage metrics cannot retain the actor, scope, selected collectors, publisher type, and share label required for operational records.

**Alternatives considered**: Reusing only the legacy supportBundles frontend setting would not implement the named rollout toggle. Metrics alone cannot meet the event detail requirement. Adding a new external metrics or audit system is outside scope.
