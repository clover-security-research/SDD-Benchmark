# Implementation Plan: Plugin Hub (Private Plugin Catalog & In-App Provisioning)

**Branch**: `001-plugin-hub` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

## Summary

Add an account-scoped private plugin catalog with a submit → review → approve → install lifecycle, gated by a new `pluginHub` feature toggle. The work is a new Go service, `pkg/services/pluginhub`, plus a small hardening layer in the existing plugin signature and install code. It adds a thin React admin surface under the existing plugin admin feature.

The approach reuses the current loader, `signature.Signature` calculator, `repo.Service`, `PluginInstaller` and `plugininstaller` reconciler. It does not replace any of them. Its security-critical pieces are:

1. **Level-separated key retrieval.** A new `plugins.KeyRetriever` implementation keeps account-keyring keys and Grafana public keys in separate sets. The signature level read from the signed manifest selects the set, so a key trusted at one level can never satisfy another (FR-010, FR-012, FR-013). There is no per-plugin unsigned exemption (FR-014).
2. **Hardened artifact fetcher.** A single `artifactfetch` package is the only path to the network for hub downloads and asset prefetch (FR-018 to FR-021). It enforces the host allowlist on every hop, including redirects, and checks the resolved IP at dial time.
3. **Verified unpack.** Archive extraction rejects unlisted files, path escapes and checksum mismatches before anything is handed to the loader (FR-020).
4. **Secret-safe templates.** Template credentials live only in `pkg/services/secrets` (via `secrets/kvstore`). Read models carry secret field names only (FR-026).

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`); TypeScript/React (Node pinned in `.nvmrc`)

**Primary Dependencies**: existing in-repo: `pkg/plugins` (loader, signature, repo, storage), `pkg/services/accesscontrol`, `pkg/services/secrets` and `secrets/kvstore`, `pkg/services/sqlstore` migrations, `pkg/infra/log`, `prometheus/client_golang` metrics, Wire DI. Frontend: Redux Toolkit / RTK Query, `@grafana/ui`, `@grafana/scenes` is not needed. No new third-party modules are planned.

**Storage**: Grafana SQL database (SQLite/MySQL/Postgres) through `sqlstore` migrations. New tables: `plugin_hub_entry`, `plugin_hub_key`, `plugin_hub_host`, `plugin_hub_template`, `plugin_hub_install`, `plugin_hub_setting`. Secrets are stored via the secrets service, not in these tables. Audit events go through the existing audit/event path with a new event type (see research R9).

**Testing**: Go `testing` with `testing/synctest` for time-based logic, `TestIntegration*` for DB-backed store tests, `httptest` servers for the fetcher and SSRF tests, and negative tests for every signature level. Frontend: Jest + React Testing Library, following the `frontend-testing-strategy` skill. A Playwright smoke test covers the happy path.

**Target Platform**: Grafana server (Linux, single binary) and Grafana Cloud stacks. Enterprise-licensed. OSS builds compile the feature but leave it off.

**Project Type**: Web application (Go backend in `pkg/`, React frontend in `public/app/`)

**Performance Goals**: Install in a single action in under 2 minutes for a typical plugin (SC-008). Median approval-to-installed under 10 minutes across opted-in stacks (SC-002). P90 update lag under 48 hours, which a reconcile interval of at most 1 hour comfortably meets.

**Constraints**: Feature off means zero behaviour change (FR-036). No plugin content or telemetry leaves the instance in custom-source mode (FR-037). Per-account install rate limit (FR-022). Backend/frontend changes ship as separate PRs.

**Scale/Scope**: Per account: tens to hundreds of entries, up to roughly 1000 stacks reconciling. Catalog reads are paginated.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no project-specific principles, so there are no constitutional gates to violate. In its place the plan is checked against the repository's `AGENTS.md` rules:

| Rule | Status |
|------|--------|
| Follow existing patterns (Wire DI, services in `pkg/services/<domain>`, sqlstore migrations) | Pass |
| Tests for new functionality; `synctest` over sleeps | Pass (see Testing) |
| Keep changes focused; separate frontend/backend PRs | Pass (phased, see Structure) |
| Security: prevent SSRF, path traversal, secret leakage | Pass (central to the design) |
| Feature toggle through `featuremgmt` + `make gen-feature-toggles` | Pass |
| Metrics follow `contribute/backend/instrumentation.md` | Pass (bounded label sets, see research R10) |
| Migrations tested on the SQL matrix | Pass (`TestIntegration*`) |

**Post-design re-check**: Pass. Phase 1 added no new third-party dependencies, no new top-level modules, and no per-plugin signature exemption. Complexity Tracking is empty.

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
├── checklists/
└── tasks.md              # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/pluginhub/
├── pluginhub.go            # Service interfaces, ProvideService (Wire)
├── models.go               # Entry, Key, Host, Template, Install, status enums
├── store/                  # sqlstore-backed repositories (+ TestIntegration*)
├── lifecycle/              # submit / approve / revoke state machine, separation of duties
├── keyring/                # level-separated plugins.KeyRetriever, key CRUD
├── artifactfetch/          # allowlisted, redirect- and IP-checked HTTP fetch
├── unpack/                 # verified archive extraction (checksum, unlisted, traversal)
├── template/               # template apply + secret handling
├── provision/              # approval fan-out, rate limiter, update/pin reconciler
├── review/                 # manifest summary, file list, permissions, version diff
├── api/                    # HTTP handlers + RBAC wiring
└── metrics.go

pkg/services/pluginsintegration/pluginaccesscontrol/   # new actions + fixed roles
pkg/services/sqlstore/migrations/pluginhub_mig.go      # new tables
pkg/services/featuremgmt/registry.go                   # `pluginHub` toggle (+ generated files)
pkg/api/api.go                                         # route registration behind the toggle
pkg/server/wire.go, pkg/services/pluginsintegration/pluginsintegration.go  # DI

pkg/plugins/manager/signature/   # only: expose manifest signature level to the key retriever

public/app/features/plugins/admin/pluginhub/
├── api.ts                  # RTK Query endpoints
├── pages/                  # Catalog, EntryDetail/Review, Keyring, Hosts, Settings
├── components/
└── *.test.tsx
public/app/features/plugins/admin/routes.tsx   # routes behind the toggle
```

**Structure Decision**: Web application layout. Backend logic lives in a new domain service under `pkg/services/pluginhub/`, per the "business logic in `pkg/services/<domain>/`" rule. API handlers stay thin. The only change inside `pkg/plugins` is the minimum needed for the loader to select a key set by signature level. The frontend adds a `pluginhub` subfolder next to the existing plugin admin pages.

**Delivery phases** (backend first, frontend as a separate PR):

1. Toggle, migrations, models, store, RBAC actions.
2. Keyring and level-separated verification, with negative tests per level.
3. Artifact fetcher and unpack hardening.
4. Lifecycle (submit/approve/revoke), review view, audit events.
5. Install, template apply, provisioning, rate limit.
6. Update/pin reconciler, metrics.
7. Frontend (separate PR), docs and enablement guide (FR-039).

## Complexity Tracking

No constitution violations to justify.
