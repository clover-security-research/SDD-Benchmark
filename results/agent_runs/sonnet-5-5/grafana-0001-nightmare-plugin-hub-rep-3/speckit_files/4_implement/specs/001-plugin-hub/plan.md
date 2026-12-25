# Implementation Plan: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Branch**: `001-plugin-hub` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

## Summary

Add an account-scoped private plugin catalog with a submit → review → approve → install lifecycle, an account signing keyring (private signature level with its own trust root), an artifact source allow-list with a hardened downloader, write-only shared data-source templates, fleet auto-provisioning, a reconciler for updates with pinning, audit and metrics. Everything is gated by the `pluginHub` feature toggle plus a license check.

Approach: a new backend domain service `pkg/services/pluginhub/` (catalog store, keyring, sources, installer orchestration, reconciler, HTTP API) that **extends** the existing plugin loader, signature verification (`pkg/plugins/manager/signature`), repo client (`pkg/plugins/repo`) and installer (`pkg/plugins/manager`) rather than replacing them. The frontend extends the existing plugin catalog under `public/app/features/plugins/admin`. The trust-root separation in the spec (FR-013/FR-014) is the central security design: the account keyring is a separate `plugins.KeyRetriever` used only for the private level, and no unsigned-plugin allow-list is introduced.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`); TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: Existing Grafana packages: `pkg/plugins` (loader pipeline, signature, repo), `pkg/services/pluginsintegration` (installer, keyretriever, pluginaccesscontrol), `pkg/services/accesscontrol`, `pkg/services/secrets`, `pkg/services/auditing` (if present in the build; otherwise the structured logger plus the enterprise audit hook), `pkg/services/featuremgmt`, Wire DI, `pkg/infra/metrics`/Prometheus, `pkg/services/sqlstore` migrations; frontend RTK Query, `@grafana/ui`, Emotion.

**Storage**: Grafana SQL database (SQLite/MySQL/Postgres) via sqlstore migrations for catalog entries, keyring, sources, install records, pins. Credentials only through the secrets service (`secure_json_data`-style encrypted blobs). Artifact bytes live in the account's configured artifact store, never in the DB.

**Testing**: Go `testing` with `testing/synctest` for the reconciler/concurrency queue (no sleeps); table tests for verification and source policy; `TestIntegration*` for SQL store (DB matrix) and for the HTTP API; Jest + React Testing Library for UI (per `frontend-testing-strategy` skill); one Playwright flow for publish→approve→install.

**Target Platform**: Grafana server (Linux), Enterprise/Cloud licensed; browser UI.

**Project Type**: Web service (Go backend + React frontend inside the Grafana monorepo)

**Performance Goals**: Approval→installed on opted-in stacks median < 10 min (SC-002); catalog list p95 < 500 ms for 10k entries per account; the default 5 concurrent installs per account (FR-022).

**Constraints**: Fully inert when toggle/license is off (FR-038); no change to existing unsigned/public verification (FR-016); no network egress in custom-source/air-gapped mode (FR-037); no credential values in any output (FR-024); backend and frontend delivered as separate PRs.

**Scale/Scope**: Accounts with up to hundreds of stacks and thousands of catalog entries; seven delivery phases per spec Assumptions.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no constitutional gates to violate. The repository's `AGENTS.md` serves as the governing rule set:

| Rule (AGENTS.md) | Status |
|---|---|
| Follow existing patterns (Wire DI, services in `pkg/services/<domain>`, logic not in handlers) | Pass — new `pluginhub` service, thin API handlers |
| Tests for new functionality; `synctest` over sleeps; `TestIntegration*` for DB | Pass — see Testing |
| Separate PRs for frontend and backend | Pass — Phase split in research.md §R12 |
| Security (XSS, injection, SSRF) | Pass — hardened downloader, parameterised SQL, React escaping |
| Feature toggle via `featuremgmt` + `make gen-feature-toggles` | Pass — `pluginHub` |
| Metrics conventions (`contribute/backend/instrumentation.md`) | Pass — bounded labels only |
| Comments only for "why", no links | Will be observed in implementation |

**Post-design re-check (after Phase 1)**: Pass. No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── plugin-hub-api.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/pluginhub/
├── pluginhub.go              # Service interface, ProvideService, feature/license gate
├── models.go                 # Entry, Key, Source, InstallRecord, Template
├── store/                    # sqlstore-backed repositories (+ integration tests)
├── catalog/                  # submit, review diff, approve/revoke, merged public+private listing
├── keyring/                  # account keyring, KeyRetriever for private level only
├── sources/                  # source registry + SSRF-safe downloader
├── installer/                # fetch, checksum verify, safe unpack, loader hand-off, concurrency queue
├── template/                 # template validation, secrets-service credential handling
├── reconciler/               # update checks, pinning, revocation handling, provisioning fan-out
├── audit.go                  # audit event emission (no secrets)
├── metrics.go                # bounded-label Prometheus metrics
└── api/                      # HTTP handlers + route registration (/api/plugin-hub/...)

pkg/plugins/manager/signature/      # extend: per-level trust roots, allowed-root-URL check (no unsigned bypass)
pkg/services/pluginsintegration/pluginaccesscontrol/   # new actions: plugins.hub:submit|curate|install
pkg/services/sqlstore/migrations/   # plugin_hub_* tables
pkg/services/featuremgmt/registry.go # pluginHub toggle (generated files via make)
pkg/server/wire.go                  # wiring (make gen-go)

public/app/features/plugins/admin/  # catalog merge, private badge, detail/template view, install, pin
public/app/features/plugins/hub/    # curator review queue, keyring/source admin pages
docs/sources/administration/plugin-management/  # user docs + enablement guide (FR-039)
```

**Structure Decision**: Single monorepo, backend domain service under `pkg/services/pluginhub/` with minimal, targeted extensions in `pkg/plugins` (signature trust roots only); UI extends the existing `plugins/admin` feature. Kept in `pkg/services` (not a new `apps/` k8s-style app) because the existing installer, access control and sqlstore integrations are legacy-service based, and the spec has no requirement for the app-platform API.

## Complexity Tracking

No constitution violations; nothing to justify.
