# Implementation Plan: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Branch**: `001-plugin-hub` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Plugin Hub adds an account-scoped private plugin catalog with a submit → review → approve →
install lifecycle, account-key signing, fleet provisioning, shared data source templates, and
automatic updates with pinning, behind the `pluginHub` toggle and an Enterprise license.

Technical approach (details in [research.md](./research.md)):

- A new backend service, `pkg/services/pluginsintegration/pluginhub`, with its own SQL tables, an
  HTTP API under `/api/plugin-hub`, and a per-stack reconciler. A stack is a Grafana instance; one
  instance per account is the catalog authority and the others pull from it over an authenticated
  HTTPS channel (R1).
- Signing reuses the existing clear-signed `MANIFEST.txt` with signature type `private`. The
  authority signs at submission and stores the manifest with the entry; stacks write it next to
  the extracted files. Two small extensions to `pkg/plugins` make account keys safe: a key-origin
  binding in the signature calculator, and a loader validation step that requires a matching
  approved entry (R3).
- Every retrieval on behalf of an entry goes through a new allowlisting fetcher; the existing
  download client is not used for private artifacts because it accepts local paths and follows
  redirects (R4). Archives are fully checked against the signed file list before extraction and
  verified in a staging directory before the running version is replaced (R6).
- Install, pin, unpin and auto-provisioning are requested on, and authorized by, the target stack
  itself, so per-stack permission and account isolation hold by construction (R1, R5).
- Template secrets are encrypted on receipt, write-only in every view, destroyed on
  decline/revoke, and a guard in the data source service stops template credentials from being
  pointed at another destination (R7).
- The frontend adds `public/app/features/plugins/hub/` (RTK Query) and merges private entries into
  the existing plugin catalog page (R10, R13).

## Technical Context

**Language/Version**: Go 1.27 (backend, version pinned in `go.mod`); TypeScript / React (frontend, Node version pinned in `.nvmrc`)

**Primary Dependencies**: Backend — Wire DI, `accesscontrol`, `secrets.Service`, `licensing.Licensing`, `featuremgmt`, `sqlstore` migrator, `serverlock`, `datasources.DataSourceService`, existing plugin manager (`pkg/plugins/manager`, `signature`, `storage`), the OpenPGP library already used by `signature`. Frontend — RTK Query, `@grafana/ui`, `@grafana/runtime`, Emotion via `useStyles2`, i18n. No new third-party dependencies.

**Storage**: Grafana SQL database (SQLite / MySQL / PostgreSQL) through new `plugin_hub_*` tables; `kvstore` for two settings; secrets encrypted with `secrets.Service`; plugin files in the existing plugins directory. See [data-model.md](./data-model.md).

**Testing**: Go `testing` with `testing/synctest` for the reconciler and lease expiry (no sleeps), `httptest` TLS servers for the fetcher, `TestIntegration*` for SQL stores across the database matrix; Jest + React Testing Library for the frontend (per the `frontend-testing-strategy` skill); Playwright for one end-to-end lifecycle once both halves have merged.

**Target Platform**: Grafana server on Linux (self-managed Enterprise and Cloud stacks); modern browsers for the UI.

**Project Type**: Web application inside the existing monorepo — Go backend plus React frontend, delivered as separate backend and frontend PRs.

**Performance Goals**: Median approval → installed on all opted-in stacks under 10 minutes (SC-002; 5-minute reconcile). 90% of unpinned installations on the latest eligible version within 48 hours (SC-004). Catalog to working data source in one action, under 2 minutes for a typical archive (SC-005). The load-time approval check is one indexed lookup per privately signed plugin.

**Constraints**: Fail closed on every verification path. No new path for unsigned plugins; `allow_loading_unsigned_plugins` untouched. No behaviour change when the gate is closed (SC-011). No dependency on external services when only customer hosts are used (FR-053). Secrets never serialized. `pkg/plugins` is a separate Go module and must not import `pkg/services`. Limits: 256 MiB archive, 1 GiB unpacked, 20 000 files, 5 concurrent installs per account, 3 redirect hops (all configurable).

**Scale/Scope**: Hundreds of stacks per account, hundreds of entries per account, tens of installed private plugins per stack. 54 functional requirements, 8 user stories; about 14 new tables, about 35 HTTP routes, 5 frontend pages.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it
imposes no gates. That is recorded here rather than treated as a pass by default; ratifying a
constitution is a separate step (`/speckit-constitution`).

In its place the repository's own rules (`AGENTS.md`) were used as gates:

| Gate (from `AGENTS.md`) | Pre-research | Post-design | How the design meets it |
|-------------------------|--------------|-------------|-------------------------|
| Follow existing patterns | Pass | Pass | Service under `pluginsintegration/`, Wire providers, `routing.RouteRegister` API, fixed roles next to the existing plugin roles, migrations in `sqlstore/migrations/`, RTK Query + `useStyles2` in the UI. |
| Business logic in services, not API handlers | Pass | Pass | Handlers bind, authorize and map errors; lifecycle, signing, fetch and install live in service packages. |
| Tests for new functionality; `synctest` over sleeps | Pass | Pass | Test plan below; reconciler and leases use `synctest`. |
| Keep changes focused | Pass | Pass with justification | See Complexity Tracking for the two places the design goes beyond a single-instance service. |
| Separate frontend and backend PRs | Pass | Pass | Delivery slices below are split; backend lands first, UI stays hidden behind the gate. |
| Security: prevent XSS, injection | Pass | Pass | Submission text rendered as text only; parameterized SQL through the store layer; no shell-outs; dedicated fetcher for SSRF. |
| Metrics follow `contribute/backend/instrumentation.md` | Pass | Pass | Fixed label sets, single registration; see [contracts/rbac-config-metrics.md](./contracts/rbac-config-metrics.md). |
| Feature toggles / Wire / config conventions | Pass | Pass | `make gen-feature-toggles`, `make gen-go`, defaults in `conf/defaults.ini`. |
| Comments explain why; no links in comments | Pass | Pass | Applies at implementation. |
| Human approval before `git push` | Pass | Pass | Nothing is pushed by this plan. |

No unjustified violations. No unresolved NEEDS CLARIFICATION items remain (see research.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   ├── fleet-sync-api.md
│   └── rbac-config-metrics.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/pluginsintegration/pluginhub/        # NEW — all Plugin Hub backend logic
├── pluginhub.go            # Service interfaces, Gate (toggle + license + setting), Wire providers
├── models.go               # Entry, Template, SigningKey, Installation, Pin, errors and codes
├── accesscontrol.go        # actions, fixed roles, audited authorize middleware
├── api/                    # /api/plugin-hub routes, DTOs, visibility projection (summary/detail)
├── fleetapi/               # /api/plugin-hub/fleet routes, stack-credential authentication
├── catalog/                # lifecycle: submit, approve, decline, revoke, review diff, ID reservation
│   └── client.go           # catalog.Client: in-process and HTTPS (member) implementations
├── signing/                # key generation, keyring, manifest building and signing, re-signing
├── fetch/                  # allowlisting HTTPS fetcher (host rules, redirects, dial check, limits)
├── archive/                # pre-extraction scan: limits, hashes vs signed file map, paths, links
├── install/                # stack installer: lease → fetch → scan → stage → preflight → swap → template
├── reconcile/              # background service: sync, revoke, re-sign refresh, update, auto-provision
├── template/               # template storage, data source creation, binding, update guard, detach
├── adoption/               # internal-plugin designation and legacy build adoption
├── audit/                  # append-only audit store + structured log
├── metrics/                # Prometheus collectors
└── store/                  # SQL stores for the tables in data-model.md

pkg/services/sqlstore/migrations/pluginhub/        # NEW — table migrations, registered in migrations.go

pkg/plugins/                                       # CHANGED — small, interface-level extensions
├── ifaces.go               # key origin reporting on KeyRetriever; approval checker interface
├── models.go               # Signature carries the verifying key ID and origin
├── manager/signature/manifest.go    # bind account keys to signatureType "private"
├── manager/installer.go             # strict add-from-verified-archive entry point with staging preflight
└── manager/pipeline/validation/     # approval-binding step (no-op unless an account key verified)

pkg/services/pluginsintegration/                    # CHANGED
├── pluginsintegration.go   # Wire set: pluginhub providers, account keyring as a key source
├── keyretriever/           # consult account keyring last, only when the gate is open
├── pipeline/pipeline.go    # add the approval step to the validation stage
└── pluginaccesscontrol/    # register the two new fixed roles

pkg/services/datasources/service/                   # CHANGED — update guard hook for template-bound data sources
pkg/services/featuremgmt/registry.go                # CHANGED — `pluginHub` toggle (+ generated files)
pkg/setting/                                        # CHANGED — `[plugin_hub]` section
pkg/api/plugins.go                                  # CHANGED — refuse public install/uninstall of a private installation
pkg/server/wire.go, wire_gen.go                     # CHANGED — generated by `make gen-go`
conf/defaults.ini, conf/sample.ini                  # CHANGED — `[plugin_hub]` defaults

public/app/features/plugins/hub/                   # NEW — frontend
├── api/pluginHubApi.ts     # RTK Query endpoints for contracts/http-api.md
├── pages/                  # SubmissionsPage, ReviewQueuePage, ReviewEntryPage, StackPage, SettingsPage
├── components/             # SubmitForm, ReviewSummary, FileList, VersionDiff, HighTrustFlags,
│                           # TemplateFields, OriginBadge, PinControl, KeyList, AllowedHosts, StackRegister
├── routes.tsx, types.ts, permissions.ts
└── *.test.tsx

public/app/features/plugins/admin/                 # CHANGED — merge private entries into Browse/Details, origin badge
public/app/types/accessControl.ts                  # CHANGED — two new actions
public/locales/en-US/grafana.json                  # CHANGED — via `make i18n-extract`
```

**Structure Decision**: Web application inside the existing monorepo. All new backend logic sits
in one package tree, `pkg/services/pluginsintegration/pluginhub/`, alongside the existing plugin
integration services it builds on. Changes to `pkg/plugins` are limited to interfaces and two
verification hooks because that module cannot import service code. The frontend lives in
`public/app/features/plugins/hub/` next to the existing plugin admin feature. The App Platform
(`apps/plugins`) was considered and deferred (research R1).

## Design Overview

### Trust chain for a private plugin

A private plugin loads on a stack only if **all** of the following hold; each is enforced in a
different place, so no single mistake opens the path:

| # | Condition | Enforced by |
|---|-----------|-------------|
| 1 | Toggle on and license valid | `pluginhub.Gate`, consulted by the key source and the approval step |
| 2 | `MANIFEST.txt` signature verifies with a key in the account keyring that is `active` | `signature` calculator via the key retriever |
| 3 | That key is an account key **and** the manifest's type is `private` | key-origin binding in `validateManifest` |
| 4 | The stack's configured root URL exactly equals one of the manifest's `rootUrls` | existing `urlMatch` (exact for `private`) |
| 5 | Every file on disk is in the manifest with the same hash, and nothing extra is present | existing `Calculate` |
| 6 | An approved, non-revoked entry exists with the same plugin ID, version and content digest | new approval validation step |

At install time, before any of that runs on the final location: the entry is approved, the
location is on an allowed host, the archive hash matches the reviewed one, the zip passes the
pre-extraction scan, and the staged copy passes checks 2–6.

### Requirement coverage

| Requirements | Where |
|--------------|-------|
| FR-001 | `pluginhub.Gate`; route middleware; key source; reconciler `IsDisabled`; frontend gate |
| FR-002, FR-003, FR-005, FR-006 | `accesscontrol.go`, role registrations, server-admin middleware on `/admin`; stack-local authorization (R1, R5) |
| FR-004 | `catalog.Approve` compares actor to stored submitter |
| FR-007 – FR-011 | `catalog` + `store`; conditional status updates; unique `(plugin_id, version)`; ID reservation |
| FR-012, FR-013 | `api` projection (summary vs detail); uniform 404; one account per authority; stack ID from credential |
| FR-014, FR-015 | review document + diff; `ReviewEntryPage` renders text nodes only |
| FR-016, FR-019, FR-025, FR-026 | `install` + `archive`; body carries `entryUid` only |
| FR-017 | `catalog.Revoke` + reconciler removal |
| FR-018 | permissions come from the same hash-verified `plugin.json` that was reviewed; no extra grants are made by Plugin Hub |
| FR-020 – FR-024 | `fetch`; declared assets in the signed file map |
| FR-027 | install leases |
| FR-028 – FR-035 | `signing`, key-origin binding, approval step, rotation and re-signing |
| FR-036 | `adoption` |
| FR-037 – FR-041 | `template`, data source update guard, secret deletion on decline/revoke |
| FR-042 – FR-047 | `reconcile` update selection, pins, staged preflight |
| FR-048, FR-049 | per-stack setting, pull model, per-plugin error isolation |
| FR-050 | Browse merge with origin badge; public path untouched |
| FR-051, FR-052 | `audit`, `metrics` |
| FR-053 | no outbound calls except allowed hosts and the configured authority; `public_catalog_check` |
| FR-054 | all new verification behaviour is conditional on an account key having verified |

### Delivery slices

Each backend slice is mergeable on its own with the gate closed; frontend slices follow as
separate PRs.

| Slice | Content | Stories |
|-------|---------|---------|
| B1 | Toggle, settings, gate, migrations, RBAC roles, audit store, metrics skeleton | foundation |
| B2 | `signing` (keys, manifests), key-origin binding, approval validation step | US3, US7 |
| B3 | `fetch` + `archive` | US1, US3, US7 |
| B4 | `catalog`: submit, review document, approve / decline / revoke; catalog API | US1, US2 |
| B5 | `install` on the authority's own stack; strict installer entry point; public-path refusal | US3 |
| B6 | `template`: storage, apply on install, update guard, detach, secret destruction | US4 |
| B7 | `reconcile`: revocation effect, updates, pins, auto-provisioning, leases | US5, US8 |
| B8 | Fleet API, member `catalog.Client`, stack register, re-signing on register | US8 |
| B9 | Key rotation and retirement impact; allowed hosts and artifact store admin; adoption | US7 |
| F1 | Submit and "my submissions"; review queue and review page | US1, US2 |
| F2 | Catalog merge, origin badge, install, template preview | US3, US4, US6 |
| F3 | Stack page: installations, pins, auto-provisioning, failures | US5, US8 |
| F4 | Settings: keys, hosts, artifact store, internal plugins, policy, stacks, audit | US7 |

### Test strategy

- **Acceptance matrices as table tests**: SC-006 (unsigned / altered / untrusted key / wrong level /
  wrong root URL / no approved entry → never loaded); SC-008 (direct, redirect and asset attempts
  against a decoy TLS server that must record zero requests); SC-007 (serialize every DTO, audit
  row and captured log for a template with known secret values and assert the values are absent).
- **Unit**: status transitions including concurrent approve/revoke; self-approval; visibility
  projection per role; host matching (case, port, IDN, suffix look-alikes, userinfo, IP literals);
  zip scan (unlisted file, traversal, symlink escape, bombs by size and count); update selection
  (pin, major, downgrade, revoked, origin); lease cap and expiry; data source guard.
- **Integration (`TestIntegration*`)**: stores and migrations on SQLite, MySQL, PostgreSQL.
- **Regression for FR-054**: existing signature, installer and loader test suites must pass
  unchanged with the gate closed, and a Grafana-signed `private` fixture must still load with the
  gate open.
- **Frontend**: RTL tests for permission-dependent rendering, the high-trust flags preceding the
  approve action, inert rendering of hostile strings, secret fields shown as "set", pin and
  auto-provisioning controls.

### Risks

| Risk | Mitigation |
|------|------------|
| FR-029 applied literally would break today's Grafana-signed private plugins | Resolved as described in research R3; flagged for AppSec |
| A member trusts keys and approvals from its authority | Operator-configured HTTPS URL and per-stack credential; documented trust root; flagged for AppSec (R1) |
| Adoption signs file hashes reported by a member stack | Server-admin only, designated IDs only, audited; flagged for AppSec (R9) |
| No proxy support for artifact fetches in the first version | Called out in R4; follow-up if required |
| Changes inside `pkg/plugins` affect every plugin load | Hooks are no-ops unless an account key verified; regression suite above |
| Re-signing lag after registering a stack | New stack cannot verify until re-signing completes; surfaced as pending in the stack register |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution principles exist to violate. Two design choices go beyond the simplest possible
implementation and are justified against the repository rule "keep changes focused":

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Authority / member split with a machine-to-machine API | The spec requires one catalog shared by many stacks (US8, FR-048, SC-002) and leaves the mechanism to planning | A single-instance catalog cannot provision a fleet; treating organizations as stacks is wrong because plugins install per instance (research R1) |
| A second artifact fetcher beside `pkg/plugins/repo` | FR-020 – FR-022 need exact-host matching, redirect re-checking and destination checks | The existing client opens local paths and follows redirects; changing it would alter the public install path and the CLI (FR-054) |
