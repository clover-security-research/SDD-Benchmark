# Implementation Plan: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Branch**: `001-plugin-hub` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Plugin Hub adds an account-scoped private plugin catalog with a submit → review → approve → install lifecycle, account-level signing, a unified public/private catalog view, shared configuration templates, automatic updates with pinning, and fleet provisioning, gated by the `pluginHub` feature toggle and an Enterprise licence.

Technical approach (details in [research.md](./research.md)):

- A new backend service, `pkg/services/pluginsintegration/pluginhub/`, backed by SQL tables. One instance per account runs in **hub** mode and is authoritative for the catalog, keys, sources and account-level grants; every stack (the hub included) runs a sync worker that pulls an account snapshot, enforces revocation, updates unpinned plugins and performs opted-in provisioning.
- A new signature level `account`. The keyring used for verification is selected by the manifest's level, so account keys can only ever validate `account` manifests and Grafana keys are untouched. Submissions are signed on the hub with a detached, clear-signed v2 manifest.
- **Approval, not signature, gates loading**: a new validation step in the plugin loader pipeline requires an approved, non-revoked entry whose manifest digest matches the plugin on disk.
- A dedicated artifact fetcher (exact-host allow-list, HTTPS only, dial-time address checks, re-validated redirects, size limits, sanitized errors) and a strict install path (fingerprint check before unpacking, hard id/version check, staging and swap).
- Explicit RBAC actions for every route; account-level actions evaluated globally on the hub and backed by an admin-only grant table; self-approval refused.
- Template credentials encrypted on receipt and never serialized; released only to in-scope stacks at template application.
- Frontend additions in the existing plugin catalog UI plus a new Hub administration area, shipped as a separate PR from the backend.

## Technical Context

**Language/Version**: Go 1.27.4 (backend, per `go.mod`); TypeScript / React (frontend), Node 26.13.0 (per `.nvmrc`)

**Primary Dependencies**: Existing only — Wire DI, `pkg/plugins` loader pipeline and installer, `github.com/ProtonMail/go-crypto/openpgp` (already used for manifests), `pkg/services/accesscontrol`, `pkg/services/secrets`, `pkg/services/licensing`, `pkg/services/featuremgmt`, `pkg/infra/serverlock`, `pkg/services/datasources`; frontend `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, Redux Toolkit / RTK Query. No new third-party dependency is planned.

**Storage**: Grafana SQL database (SQLite / MySQL / PostgreSQL) through `sqlstore` migrations in `pkg/services/sqlstore/migrations/pluginhub/`; secrets via envelope encryption; plugin files in the existing plugins directory. See [data-model.md](./data-model.md).

**Testing**: `go test` (unit, `testing/synctest` for timers, `httptest` TLS servers, `TestIntegration*` for the SQL matrix); Jest + React Testing Library; Playwright (`e2e-playwright/plugin-catalog-suite/`).

**Target Platform**: Grafana server on Linux (also builds for the other supported platforms); browsers supported by Grafana.

**Project Type**: Web application — Go backend service plus React frontend in the existing monorepo.

**Performance Goals**: Approval → installed on opted-in stacks: median < 10 min (SC-002) via a 2-minute sync interval; update lag p90 < 48 h (SC-004); catalog → working data source < 2 min (SC-005); bounded rollout concurrency (default 10 concurrent stacks per entry).

**Constraints**: Entire feature inert unless toggle and licence are both on (FR-007, SC-011); no behaviour change for existing signature levels, public installs or the unsigned setting (FR-024); no outbound traffic except to registered sources, the hub and — unless air-gapped — the existing public catalog; credential and key material never leave the secrets store except to the signer and to in-scope stacks applying a template; limits of 512 MiB archive / 2 GiB expanded / 50 000 entries by default.

**Scale/Scope**: Tens to low hundreds of stacks per account, hundreds of entries per account; ~11 hub tables and 4 stack tables; ~30 HTTP routes; one new signature type; frontend: changes to 2 existing pages and ~8 new views.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: no principles have been ratified, so there are no constitutional gates to evaluate. The gates below are taken from the repository's own contributor rules (`AGENTS.md`), which this plan treats as binding.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|----------------------------|:------------:|:-----------:|
| Follow existing patterns (Wire DI, services under `pkg/services/<domain>`, logic out of API handlers, `sqlstore` migrations, RTK slices, function components, Emotion via `useStyles2`) | PASS | PASS — see Project Structure |
| Tests for new functionality; `testing/synctest` instead of sleeps; frontend testing skill conventions; `TestIntegration*` only for SQL-matrix tests | PASS | PASS — R-19, quickstart |
| Keep changes focused | PASS | PASS — shared plugin code gets additive, level-scoped changes only (R-04, R-06, R-10) |
| Separate PRs for frontend and backend | PASS | PASS — delivery order below |
| Security: prevent XSS, SQL/command injection | PASS | PASS — parameterized store queries, no shelling out, plugin-supplied text rendered as text; SSRF, archive and trust-separation controls in R-04/R-08/R-10 |
| Metrics per `contribute/backend/instrumentation.md` | PASS | PASS — R-17 (single registration, low-cardinality labels) |
| Feature toggles via `pkg/services/featuremgmt` + `make gen-feature-toggles`; Wire changes need `make gen-go`; Swagger via `make swagger-gen`; i18n via `make i18n-extract` | PASS | PASS — listed in structure |
| Comments only for non-obvious "why"; no links in code comments | PASS | PASS (implementation rule) |
| No `git push` without explicit human approval | PASS | PASS (not part of this step) |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── hub-api.md
│   ├── stack-api.md
│   ├── permissions.md
│   └── signed-manifest.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/pluginsintegration/pluginhub/        # NEW — all Hub business logic
├── pluginhub.go            # Service interfaces, ProvideService, Gate (toggle + licence)
├── models.go               # Entry, Template, Key, Source, Installation, reason codes
├── accesscontrol.go        # Actions, fixed roles, evaluators
├── catalog/                # Hub: submit, review/diff, approve, decline, revoke, tiered serializers
├── signing/                # Hub: key lifecycle, manifest builder, signer; stack: AccountKeyRetriever
├── artifact/               # Fetcher: source allow-list, dial-time address checks, redirects, limits
├── install/                # Stack: strict install/update/uninstall, pinning, template application
├── stacksync/              # Stack: snapshot sync, revocation enforcement, updates, provisioning, reports
├── rollout/                # Hub: leases, per-stack reports
├── audit/                  # Recorder interface, SQL + structured-log implementation
├── metrics/                # Prometheus collectors
├── store/                  # SQL stores (hub and stack tables)
└── api/                    # HTTP routes + DTOs: hub API, stack API, sync API

pkg/services/sqlstore/migrations/pluginhub/        # NEW — table migrations (registered in migrations.go)

pkg/plugins/models.go                              # + SignatureTypeAccount
pkg/plugins/ifaces.go                              # + AccountKeyRetriever, approval checker interface
pkg/plugins/manager/signature/manifest.go          # level-selected keyring, exact rootUrls for account, assets field
pkg/plugins/manager/pipeline/validation/steps.go   # + HubApprovalValidationStep
pkg/plugins/storage/fs.go                          # + optional size / entry-count limits
pkg/services/pluginsintegration/pipeline/pipeline.go      # wire the new validation step
pkg/services/pluginsintegration/pluginsintegration.go     # Wire set additions
pkg/services/pluginsintegration/pluginaccesscontrol/      # declare the new fixed roles
pkg/services/updatemanager/plugins.go              # skip Hub-managed ids
pkg/api/plugins.go                                 # legacy install/uninstall refuse Hub-managed ids
pkg/services/featuremgmt/registry.go               # + pluginHub toggle (then make gen-feature-toggles)
pkg/setting/setting_plugins.go, conf/defaults.ini, conf/sample.ini   # [plugin_hub] section
pkg/server/wire.go (+ make gen-go)                 # service and background worker registration
public/api-merged.json, public/openapi3.json       # make swagger-gen

public/app/features/plugins/admin/                 # origin + signature badges, private entries, install/pin UI
public/app/features/plugins/hub/                   # NEW — submissions, review + diff, keys, sources,
│                                                  #       internal ids, stacks, grants, rollout, provisioning, notices
├── api/                    # RTK Query endpoints for /api/plugin-hub
├── components/
├── pages/
└── routes.tsx
packages/grafana-data/src/types/plugin.ts          # PluginSignatureType.account
public/locales/en-US/grafana.json                  # make i18n-extract

e2e-playwright/plugin-catalog-suite/plugin-hub.spec.ts   # submit → approve → install journey
docs/sources/administration/plugin-management/     # user documentation (follows docs/AGENTS.md)
```

**Structure Decision**: Web application inside the existing monorepo. Backend logic is concentrated in one new package under `pkg/services/pluginsintegration/`, following how other plugin services are organised and wired; shared plugin-loader code receives only additive changes that take effect for the new `account` signature level. Frontend work extends `public/app/features/plugins/admin/` and adds a sibling `hub/` feature folder. No new Go module, workspace or app is introduced.

## Delivery order

Each step is independently testable and keeps the feature dark behind the gate. Backend and frontend land as separate PRs.

1. **Foundation** — toggle, `[plugin_hub]` settings, `Gate`, migrations, stores, RBAC actions and roles, audit recorder, metrics.
2. **Trust core** — `SignatureTypeAccount`, level-selected keyring, key lifecycle and signer, artifact fetcher, extraction limits. (US4 baseline, FR-017–026)
3. **Lifecycle on the hub** — submit, tiered read, review + diff, approve, decline, revoke. (US1, US2, US6 hub side)
4. **Stack side** — snapshot sync, approval load gate, strict install, legacy-endpoint guards. (US3, US5 backend, US10)
5. **Operations** — revocation enforcement, updates and pinning, provisioning opt-in, rollout leases and reports. (US6, US8, US9)
6. **Templates** — storage, redacted serializers, credential release, data source creation. (US7)
7. **Frontend** — unified catalog, install/pin flows, Hub administration and review UI, notices; docs. (US5 and UI for all stories)

## Phase outputs

- **Phase 0**: [research.md](./research.md) — 19 decisions; no `NEEDS CLARIFICATION` remains. Six items are flagged **[CONFIRM]** for the PRD author / AppSec review; none blocks task generation.
- **Phase 1**: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).
- **Constitution re-check after design**: PASS (table above).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
