# Implementation Plan: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Branch**: `001-plugin-hub` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

## Summary

Add an account-scoped private plugin catalog with a publish → review → approve → install lifecycle, gated by the `pluginHub` feature toggle and the Enterprise license. The technical approach extends existing plugin infrastructure rather than creating a parallel path:

- A new backend service `pkg/services/pluginhub/` owns catalog entries, the account keyring, pins, allowed artifact sources, templates and audit emission. It is stored in SQL via `sqlstore` migrations.
- The signature subsystem (`pkg/plugins/manager/signature`) gains a **per-level key trust model**. Grafana public keys validate only public/commercial/community levels and account keys validate only the private level. The existing `UnsignedPluginAuthorizer` is **not** changed. There is no unsigned-load path for Hub.
- All fetches (install, update, prefetch) go through one hardened artifact fetcher: source allowlist, SSRF-safe dialer, redirect re-check, size and time limits. After that, the existing `repo.Client.Download`, checksum validation and `storage` unpack path run.
- Installs reuse `plugins.Installer` and the existing `plugininstaller`/`pluginsautoupdate` flow. Provisioning, update and pin logic are periodic services with a per-account concurrency limiter.
- Template secrets use `secrets.Service` (encrypted) and are never serialised outbound.
- The frontend extends `public/app/features/plugins/admin` (RTK Query, RTL tests) with a Hub catalog view, curator review view, keyring, pin and auto-provisioning settings.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`), TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: Existing `pkg/plugins` (loader, signature, repo, storage), `pkg/services/pluginsintegration`, `pkg/services/accesscontrol` (RBAC), `pkg/services/secrets`, `pkg/services/datasources`, `pkg/services/featuremgmt`, `pkg/services/licensing`, `pkg/infra/log`, Prometheus client, Wire DI; frontend RTK Query, `@grafana/ui`

**Storage**: Grafana SQL DB (SQLite/MySQL/Postgres) via `sqlstore` migrations under `pkg/services/sqlstore/migrations/`. Template secrets go in `secrets.Service` encrypted fields. Artifacts live in the account's own artifact store; Grafana hosts none.

**Testing**: `go test` (use `testing/synctest` for the concurrency limiter, update checks and revocation races; `TestIntegration*` for DB-backed stores); Jest + React Testing Library for the frontend; Playwright E2E for the install flow

**Target Platform**: Grafana server (Linux), Enterprise/Cloud builds. Build tags are respected: the OSS build compiles the interfaces and a disabled implementation, and the Enterprise implementation sits behind the license check.

**Project Type**: Web application (Go backend + React frontend in the existing monorepo)

**Performance Goals**: 95% of installs complete in under 2 min; median approval-to-installed under 10 min across opted-in stacks (SC-006/007); update lag ≤ 48h for 90% of unpinned plugins (SC-008)

**Constraints**: Signed-only loading never weakened; no secrets in any output; no outbound traffic in custom-source/air-gapped mode; feature off ⇒ behavior unchanged; backend and frontend ship as separate PRs

**Scale/Scope**: Per account: hundreds of entries, tens to thousands of stacks; per-account install concurrency default 5 (configurable)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no ratified principles. The gates below are therefore taken from the repository's `AGENTS.md`, which is the binding guidance.

| Gate (AGENTS.md) | Status | Notes |
|---|---|---|
| Follow existing patterns | PASS | Reuses plugin installer, repo client, signature package, sqlstore, RBAC, Wire |
| Tests for new functionality, `synctest` over sleeps | PASS | See Testing; the concurrency limiter and update scheduler use `synctest` |
| Keep changes focused | PASS | Hub is a thin layer over existing install/verify paths; no new sandbox |
| Separate frontend and backend PRs | PASS | Phases B1–B5 backend, F1–F2 frontend |
| Security (XSS, injection, SSRF) | PASS | Dedicated SSRF-safe fetcher, zip-slip checks, secrets never serialised |
| Metrics follow `contribute/backend/instrumentation.md` | PASS | Low-cardinality labels (no plugin ID × stack labels); registered once in the service constructor |
| Wire DI regenerated; feature toggle via `make gen-feature-toggles` | PASS | Listed in tasks |
| DB migrations tested on Postgres/MySQL | PASS | `make test-go-integration-postgres` / mysql |
| Never commit/push without human approval | PASS | Not part of planning |

**Post-design re-check**: PASS. The design adds no new gate violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── hub-api.md       # HTTP API + internal Go interface contracts
└── tasks.md             # Phase 2 output (/speckit-tasks - NOT created here)
```

### Source Code (repository root)

```text
pkg/plugins/manager/signature/
├── manifest.go                 # MODIFY: select trusted key set by signature level (FR-021)
├── keyset.go                   # NEW: LevelKeySet {public, account}; level-bound verification
└── manifest_test.go            # MODIFY: cross-level, wrong-root-URL, revoked-key cases

pkg/services/pluginsintegration/keyretriever/
├── retriever.go                # MODIFY: keep upstream keys separate from account keys (FR-025)
└── dynamic/                    # MODIFY: sync writes only to public key set

pkg/services/pluginhub/
├── pluginhub.go                # Service interface + toggle/license gating (FR-041)
├── models.go                   # Entry, Key, Pin, Source, Template, Installation
├── store/                      # sqlstore-backed repositories (account-scoped queries)
├── catalog/                    # submit, review, approve, revoke, diff (FR-001..010)
├── keyring/                    # account keys: add, rotate, revoke (FR-019..025)
├── artifact/                   # source allowlist, SSRF-safe dialer, fetcher (FR-011..016)
├── provision/                  # install orchestration, auto-provision, limiter (FR-017, 026..029)
├── update/                     # periodic update check, pinning, major-version rule (FR-035..038)
├── template/                   # template validation, secret storage, apply (FR-030..034)
├── audit/                      # audit event emission (FR-040)
├── metrics.go                  # FR-042
└── accesscontrol.go            # plugins.hub:submit / :curate / :install, scopes (FR-039)

pkg/api/
├── plugin_hub.go               # NEW: HTTP handlers (thin; logic stays in service)
└── api.go                      # MODIFY: register routes behind toggle

pkg/services/sqlstore/migrations/
└── pluginhub_mig.go            # NEW: tables, indexes, unique (account, plugin, version)

pkg/services/featuremgmt/registry.go     # MODIFY: add pluginHub toggle (then make gen-feature-toggles)
pkg/server/wire.go                       # MODIFY: provide pluginhub service (then make gen-go)
pkg/setting/setting_plugins.go           # MODIFY: [plugin_hub] concurrency, timeouts, size caps
conf/defaults.ini                        # MODIFY: [plugin_hub] defaults

public/app/features/plugins/admin/
├── api.ts / state/                      # MODIFY: RTK Query endpoints for Hub
├── pages/PluginHub*.tsx                 # NEW: catalog, entry detail, curator review
├── components/Hub*/                     # NEW: diff view, template viewer (secrets by name only), keyring, pin controls
└── routes.tsx                           # MODIFY: Hub routes behind toggle + permission

docs/sources/                            # NEW: GA docs (signing, key rotation, security model) (FR-044)
```

**Structure Decision**: Web application inside the existing monorepo. The Hub domain logic lives in a new `pkg/services/pluginhub/` service (business logic stays out of API handlers per repo convention). Signature-trust changes go in `pkg/plugins/manager/signature`, because the loader owns verification. The UI extends the existing plugin admin feature. Delivery is phased, with separate backend and frontend PRs:

| Phase | Scope |
|---|---|
| B1 | Toggle, migrations, RBAC, store, account keyring, level-bound key trust (security core) |
| B2 | Artifact fetcher + catalog submit/approve/revoke + audit |
| B3 | Install path, concurrency limiter, auto-provision |
| B4 | Templates, update/pinning |
| B5 | Metrics, docs |
| F1–F2 | Catalog/curator UI, then keyring/pin/provisioning UI |

## Complexity Tracking

No constitution violations to justify.
