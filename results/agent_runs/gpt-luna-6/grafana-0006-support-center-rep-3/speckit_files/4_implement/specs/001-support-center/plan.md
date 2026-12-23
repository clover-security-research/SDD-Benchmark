# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Extend Grafana's existing support-bundles service and browser feature to support organization-scoped and instance-scoped bundles, redacted connectivity diagnostics, anonymous time-limited share links, and signed diagnostic recipes. Preserve the existing collector-only create request and `.tar.gz` archive workflow. Store indexed lifecycle and sharing records in Grafana's SQL store, keep archive content on the existing shared KV path, and use durable claims for scheduled work so HA nodes and restarts do not create duplicate or lost recipe runs.

## Technical Context

**Language/Version**: Go version pinned by repository `go.mod`; TypeScript/React version and tooling pinned by the repository's `package.json` and pnpm lockfile.

**Primary Dependencies**: Existing Grafana HTTP routing, access control, feature management, SQL store/migrator, shared KV store, background service registry/server lock, `filippo.io/age` archive encryption, and React/Redux frontend. Use Go standard `crypto/ed25519` for recipe verification; use a vetted JSON Canonicalization Scheme implementation for the signed payload.

**Storage**: SQL tables for bundle metadata, share links (verifier only), trusted publishers, recipes, and recipe runs/temporary overrides; shared KV for archive bytes, retaining compatibility with current support bundle archives. SQL migrations use Grafana's `pkg/services/sqlstore/migrator` conventions.

**Testing**: Go `testing` package and Grafana service/API integration conventions; frontend Jest/React Testing Library. Add coverage for SQL migrations, org and instance authorization, redaction, outbound target validation including redirects/DNS rebinding, token lifecycle, recipe signature/expiry/step validation, and HA/restart worker behavior.

**Target Platform**: Grafana OSS server installations, including single-server and HA deployments, with the existing browser UI and SQL-backed persistence.

**Project Type**: Existing Go web service and TypeScript/React application in the Grafana monorepo.

**Performance Goals**: Meet spec SC-001: 95% of successful default organization bundle runs on normally responsive instances complete within one minute. Run independent connectivity checks with bounded concurrency and a per-check deadline; user endpoint requests are bounded to 15 seconds. Endpoint input is limited to 10 URLs, redirect chains to 10 hops, and recorded response bodies to 64 KB per exchange. Keep total bundle collection bounded by the existing 20-minute bundle timeout unless product behavior requires a tighter limit.

**Constraints**: No new external service. All organization authorization is enforced server-side. Every archive and preview is redacted before persistence/distribution. User-supplied endpoint probes must validate the initial URL, every redirect, and the resolved destination at dial time; block loopback, private, link-local, and other non-public IP ranges. Configured data-source health checks use the normal authorized plugin health-check path so valid internal data-source targets continue to work; capture is bounded/redacted without turning user-supplied URLs into plugin requests. Share-link tokens are only returned at creation and stored as one-way verifiers. Encrypted archives are download-only for authenticated users. Recipe execution accepts only a versioned allowlist of supported steps and never edits configuration files or requires a restart.

**Scale/Scope**: Extend `pkg/services/supportbundles/` and `pkg/services/supportbundles/supportbundlesimpl/`, collector registration sites, access-control/feature-toggle wiring, and `public/app/features/support-bundles/`. Add durable models for bundles, shares, publishers, and recipe runs; preserve existing API clients and archive format. No new top-level application or service.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit template placeholders, so it defines no project principles or gates to evaluate. Apply repository `AGENTS.md` requirements instead: follow surrounding Go and frontend patterns, keep changes focused, preserve security boundaries, and add tests for new functionality. No design exception is identified at this stage.

**Gate result**: PASS with repository guidance substituted for the unratified placeholder constitution. Re-evaluate after design; no unjustified constitution violation is present.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── support-center.openapi.yaml
└── tasks.md                # Produced by the separate tasks step
```

### Source Code (repository root)

```text
pkg/services/supportbundles/
├── interface.go                         # Bundle/collector contracts and scope metadata
├── bundleregistry/                      # Collector registration and scoped selection
└── supportbundlesimpl/
    ├── api.go                           # Authenticated and share-token HTTP routes
    ├── service.go                       # Bundle lifecycle, orchestration, cleanup
    ├── service_bundle.go                # Collection, encryption, redaction pipeline
    ├── store.go                         # Shared archive KV adapter
    ├── models.go                        # RBAC actions and fixed role grants
    ├── connectivity/                    # Bounded health checks, HAR records, SSRF policy
    ├── recipes/                         # Signature/trust validation and run manager

pkg/services/sqlstore/migrations/        # SQL metadata schema, migration registration, and indexes
pkg/services/featuremgmt/               # supportCenter toggle and generated artifacts
pkg/server/wire_core.go                  # Service dependency wiring where required
pkg/server/bootstrap/wire/               # Generated Wire output where required
public/app/features/support-bundles/      # Existing UI extended with viewer, share, and recipe flows
public/app/types/supportBundles.ts        # API models
public/app/types/accessControl.ts         # Frontend action constants
public/app/routes/routes.tsx              # Feature routes
public/app/core/navtree/sections/          # Help navigation and permission visibility
```

Existing collectors under `pkg/services/folder/`, `pkg/services/ldap/`, `pkg/infra/usagestats/`, `pkg/login/social/`, and `pkg/services/user/` will receive explicit scope/default metadata and will retain their current registration interface where practical.

**Structure Decision**: This is an extension of Grafana's existing web application. Keep backend logic in the supportbundles service, use existing collector registration and access-control patterns, register any new service dependencies through Wire, and extend the current React feature. SQL owns queryable and transactional lifecycle metadata; the existing shared KV store continues to hold bundle archive bytes. Avoid a new service boundary because the spec requires operation without an external service.

## Design Decisions

- Organization scope comes from the authenticated request organization; only Grafana administrators can request instance scope. Existing create requests with only `collectors` remain accepted, and a missing scope keeps the current instance-wide behavior for existing server-admin callers. New UI requests send an explicit scope.
- Introduce a SQL metadata store with org/scope and lifecycle indexes. Keep archive bytes in shared KV and migrate/read legacy KV bundle records through a compatibility adapter; use a durable shared work row with an atomic claim/lease for pending collection and delayed recipe work.
- Add a dedicated client for user-supplied endpoint checks with a strict destination policy, validated before requests, after DNS resolution at connection time, and on every redirect. Data-source checks run through their existing configured plugin health-check path, with bounded HAR capture and centralized redaction. Record bounded exchanges, then redact all structured files and HAR fields before storing the archive or exposing viewer/cURL output.
- Reuse `age` for encrypted archive bytes. Persist an encrypted flag on each bundle and gate viewer/share routes on that metadata. Do not infer encryption from file suffix or archive contents.
- Use Ed25519 publisher keys and a versioned recipe payload signed as RFC 8785 canonical JSON. Trust is looked up in the applicable organization or instance scope; built-in Grafana Labs Support is a seeded publisher. Unknown steps, unknown schema versions, expiry, duration limits, and unsupported log levels fail before a run is created.
- Implement temporary log overrides through a narrow runtime log-level override manager with persisted previous levels and expiry; reconcile/restore overrides during service startup and from the durable worker. Do not mutate `grafana.ini`. Recipe run records hold override state and schedule state.
- Use existing access-control fixed roles extended for org bundle/publisher actions, with explicit instance-scope actions restricted to Grafana administrators. When `supportCenter` is available, organization-scoped grants apply to organization administrators by default; legacy `server_admin_only` behavior remains for the existing instance-wide workflow. Unauthenticated share handlers use token verification and bundle/link state checks rather than a signed-in permission bypass.
- Add the `supportCenter` feature toggle through featuremgmt and generated toggle/config artifacts. Keep the existing `supportBundlesEnabled` bridge available during rollout so existing support bundle routes/scripts remain usable while the new feature is gated.
- Add operator settings under `[support_bundles]`: `log_lines` defaults to 2000, and `share_links_enabled` defaults to true when Support Center is available. Turning `share_links_enabled` off blocks both new and existing anonymous-link use. Preserve `enabled` and `server_admin_only` behavior for the legacy instance-wide workflow while the new toggle controls organization access.
- Treat raw share tokens as 256-bit random secrets, store only their SHA-256 verifier, and redact share-token URL segments from request/access logs. Share responses remain `no-store` and `no-referrer`.

## Complexity Tracking

No constitution violation is recorded. SQL metadata plus KV archives and a durable worker are required by org filtering, atomic three-link limits, seven-day renewable retention, restart recovery, and HA execution; the existing single KV record and node-local goroutine cannot safely provide those guarantees.
