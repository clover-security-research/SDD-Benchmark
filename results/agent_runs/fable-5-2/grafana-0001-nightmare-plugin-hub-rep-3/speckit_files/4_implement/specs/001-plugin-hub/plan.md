# Implementation Plan: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Branch**: `001-plugin-hub` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Plugin Hub adds an account-scoped private plugin catalog (submit → review → approve → install), account-level
signing, fleet provisioning, shared data-source templates, and auto-update with pinning, behind the `pluginHub`
feature toggle and a license check.

Technical approach, in one paragraph: a new backend domain service, `pkg/services/pluginsintegration/pluginhub`,
owns the catalog, keyring, artifact sources, installations and audit trail in new SQL tables, and exposes them under
`/api/plugin-hub`. It reuses the existing plugin machinery rather than replacing it: the signature calculator
(`pkg/plugins/manager/signature`) gains a trust-domain-aware key resolver so account keys can only ever yield an
account-scoped `private` signature; the installer (`pkg/plugins/manager/installer.go`) gains an entry point that
installs an already-verified staged directory with rollback; the archive extractor (`pkg/plugins/storage/fs.go`) is
reused for staging. Hub does **not** reuse the existing URL download path (`repo.Client.Download`), which follows
redirects freely, accepts local file paths and has no destination checks; a dedicated fetcher enforces the source
rules. Template secrets are encrypted with the existing secrets service and are structurally absent from every
response type. A per-instance reconciler turns "approved entries + installations + pins + opt-in" into local
installs, which covers manual install convergence across HA replicas, auto-provisioning and auto-update with one
mechanism. The frontend adds a `public/app/features/plugins/hub/` area (RTK Query) and merges private entries into
the existing catalog browse view. Backend and frontend ship as separate PRs.

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`); TypeScript 6 / React 19.2 on Node 26.13 (`.nvmrc`)

**Primary Dependencies** (no new third-party modules; `ProtonMail/go-crypto` and `golang.org/x/crypto` are
already in the root `go.mod` as indirect requirements and become direct):
- Backend: Wire DI, `pkg/plugins` (loader pipeline, `signature`, `storage`, `repo`, `manager.PluginInstaller`),
  `github.com/ProtonMail/go-crypto/openpgp` (manifest signatures, already used by `signature/manifest.go`),
  `golang.org/x/crypto/nacl/box` (sealing template secrets to an enrolled stack), `pkg/services/accesscontrol`,
  `pkg/services/secrets`, `pkg/services/datasources`, `pkg/services/featuremgmt`, `pkg/services/licensing`,
  `pkg/apiserver/auditing`, `pkg/infra/db`, `pkg/infra/usagestats`, Prometheus client, dskit `services`
- Frontend: Redux Toolkit / RTK Query, `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, Emotion via `useStyles2`

**Storage**: Grafana's SQL database through `sqlstore` (`db.DB`); new `plugin_hub_*` tables added by a migration
under `pkg/services/sqlstore/migrations/pluginhub/`. Template secrets and managed private keys are encrypted with
`secrets.Service` (envelope encryption, as data-source `secureJsonData`). Plugin files live in the existing plugins
path; staging and quarantine live under `<data>/plugin-hub/`, which is never a plugin source and never served.

**Testing**: Go `testing` + testify; `testing/synctest` for the reconciler, lease expiry and rate limiting (no
sleeps); `httptest` TLS servers for fetch rules; `TestIntegration*` for SQL stores (database matrix). Frontend: Jest
29 + React Testing Library following the `frontend-testing-strategy` skill; one Playwright journey for
submit → approve → install.

**Target Platform**: Grafana server (Linux/macOS/Windows), single instance or HA replicas sharing one database;
browser frontend.

**Project Type**: Web application inside the Grafana monorepo (Go backend + React frontend).

**Performance Goals**:
- SC-002: approval → installed on all opted-in stacks, median < 10 min (member poll 60 s with jitter; default 10
  concurrent install leases per account).
- SC-004: 90% of unpinned installations on the latest eligible version within 48 h (reconcile interval 10 min).
- SC-005: catalog → installed (+ working data source) < 2 min for a typical archive.
- No measurable change to plugin load time when the feature is off; when on, one extra indexed keyring lookup per
  account-signed plugin at load.

**Constraints**:
- Signed-only loading must be preserved (FR-027); no code path may set a valid signature without a verified
  signature.
- Feature off or unlicensed ⇒ zero behaviour change, all `/api/plugin-hub/*` routes answer 404 (FR-001, FR-002).
- Isolated deployments make no outbound calls to grafana.com from Hub and send no Hub usage stats (FR-032, FR-048).
- `pkg/plugins` is its own Go module and cannot import `pkg/services/*`; anything it needs from Hub is injected
  through interfaces declared in `pkg/plugins`.
- Plugin loading is process-wide and `plugins:install` is a global permission; see Structure Decision for what that
  means for "stack".
- Download ≤ 512 MiB, unpacked ≤ 2 GiB, ≤ 20 000 files, per-file ≤ 1 GiB (configurable, FR-024).

**Scale/Scope**: Hundreds of entries per account, up to ~1 000 stacks per account, tens of installations per stack.
29 user-facing REST operations plus 3 stack-sync operations, 10 tables, 6 frontend screens. 48 functional requirements; delivery in the seven PRD phases.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it contains placeholders only, so it defines no
principles and no gates. Nothing was invented on its behalf. The checked-in agent rules (`AGENTS.md`) are the only
ratified project rules, and the plan is gated against them instead:

| Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|
| Follow existing patterns in surrounding code (Wire DI, services under `pkg/services/<domain>/`, `sqlstore`, RTK Query, `useStyles2`) | PASS | PASS — see Project Structure |
| Tests for new functionality; `testing/synctest` instead of sleeps; frontend tests per `frontend-testing-strategy` | PASS | PASS — see Testing above and [quickstart.md](./quickstart.md) |
| Keep changes focused, avoid over-engineering | PASS with justification | PASS with justification — see Complexity Tracking |
| Separate PRs for frontend and backend | PASS | PASS — delivery phases split BE/FE |
| Security: prevent XSS, SQL injection, command injection | PASS | PASS — parameterised queries via xorm/session, no shell-outs, catalog text rendered as text (README/markdown from private plugins goes through the existing sanitising markdown renderer) |
| Metrics follow `contribute/backend/instrumentation.md` (registration, cardinality) | PASS | PASS — no `plugin_id`/`version` labels on Hub metrics; see research R17 |
| Comments only for "why"; no links in comments | PASS | n/a at plan stage |
| Human review gate before `git push` | PASS | PASS — nothing in this plan pushes |
| Wire / feature-toggle / swagger / i18n regeneration after changes | PASS | PASS — listed in quickstart prerequisites |
| `TestIntegration*` only for tests needing the SQL matrix | PASS | PASS |

No gate fails. One item needs explicit justification (the authority/member topology) and is recorded in Complexity
Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R20
├── data-model.md        # Phase 1: tables, state machines, validation rules
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── plugin-hub-api.yaml     # REST contract for /api/plugin-hub (OpenAPI 3)
│   ├── stack-sync.md           # Authority ↔ member-stack protocol
│   ├── signed-manifest.md      # Account-signed manifest and verification contract
│   └── rbac-and-settings.md    # Permissions, fixed roles, [plugin_hub] settings, toggle, license
├── checklists/requirements.md  # (from /speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
pkg/plugins/                                   # separate Go module — interfaces only, no Hub imports
├── ifaces.go                                  # + TrustedKeyResolver, TrustDomain; Installer gains AddVerified
├── models.go                                  # + Signature.TrustDomain
├── manager/signature/manifest.go              # resolve key → trust domain; enforce account-domain rules
├── manager/signature/manifest_test.go
├── manager/installer.go                       # + AddVerified(stagedDir): swap with rollback; + Unload (no file removal)
├── manager/installer_test.go
└── storage/fs.go                              # + extraction limits (size, file count); reused for staging

pkg/services/pluginsintegration/
├── keyretriever/retriever.go                  # implements TrustedKeyResolver: Grafana keys, then account keys
├── pluginsintegration.go                      # Wire set additions
└── pluginhub/                                 # NEW domain service
    ├── pluginhub.go                           # Service interface, models, errors, reason codes
    ├── gate.go                                # toggle + license gate (Enabled()), 404 middleware
    ├── accesscontrol.go                       # actions, fixed roles, evaluators
    ├── api/                                   # HTTP handlers, DTOs (no secret fields), route registration
    ├── catalog/                               # submit, list, detail, review summary + diff, approve/decline/revoke
    ├── keyring/                               # account keys (generate/import/retire/revoke), sign, AccountKeySource
    ├── fetch/                                 # allowlist, dial-time IP guard, redirect re-check, size caps, quarantine
    ├── verify/                                # stage → limits → account-only signature → asset materialisation
    ├── install/                               # install/uninstall/pin, reconciler (auto-provision + update), leases
    ├── template/                              # template validation, secret storage, managed data source lifecycle
    ├── stacksync/                             # authority endpoints + member client (snapshot, lease, report, sealing)
    ├── audit/                                 # event recorder → plugin_hub_event + auditing.Logger
    ├── metrics/                               # Prometheus collectors + usage stats
    ├── store/                                 # account-scoped SQL store (ForAccount) for all tables
    └── pluginhubtest/                         # fakes for other packages' tests

pkg/services/sqlstore/migrations/pluginhub/    # NEW table migrations (registered in migrations.go)
pkg/services/featuremgmt/registry.go           # + pluginHub toggle (then make gen-feature-toggles)
pkg/setting/setting_plugin_hub.go              # NEW [plugin_hub] section
conf/defaults.ini, conf/sample.ini             # + [plugin_hub]
pkg/api/plugins.go                             # install/uninstall refuse Hub-managed plugin IDs (409)
pkg/services/navtree/navtreeimpl/              # + Plugin Hub nav item when enabled
pkg/server/wire.go, pkg/registry/backgroundsvcs/   # wiring + background reconciler (then make gen-go)

public/app/features/plugins/hub/               # NEW (frontend PRs)
├── api/pluginHubApi.ts                        # RTK Query slice for /api/plugin-hub
├── pages/                                     # SubmitEntry, ReviewQueue, ReviewEntry, EntryDetails, HubSettings, StackSettings
├── components/                                # TrustBadge, TemplatePreview, ManifestDiff, PinControl, RevokedBanner
├── permissions.ts, types.ts, routes.tsx
└── *.test.tsx
public/app/features/plugins/admin/             # Browse/PluginDetails: merge private entries, trust badges
public/locales/en-US/grafana.json              # via make i18n-extract

docs/sources/administration/plugin-management/plugin-hub/   # delivered alongside (docs/AGENTS.md style)
```

**Structure Decision**: Web application inside the existing monorepo. All Hub business logic sits in one new
backend package tree under `pkg/services/pluginsintegration/pluginhub/` (where the other plugin integration
services live), with three small, surgical extensions to the standalone `pkg/plugins` module (key resolution, a
verified-install entry point, extraction limits). The HTTP surface is the legacy REST API under `/api/plugin-hub`
(research R2). Frontend code is a sibling of the existing catalog at `public/app/features/plugins/hub/`.

Two structural decisions shape everything else and are argued in research:

1. **A "stack" is a Grafana instance, not an organization (R1).** The spec assumes that on a self-managed instance
   organizations are the stacks. That cannot be implemented in this codebase: plugins are loaded once per process,
   one version per plugin ID, and `plugins:install` is evaluated globally (`pkg/api/api.go`,
   `ac.UseGlobalOrSingleOrg`). Per-organization install and pin (FR-017, FR-042) would therefore not isolate
   anything. Install, pin and auto-provisioning state are per instance (keyed by `stack_id`); organizations inside
   an instance share them. Only the template-created data source is organization-scoped. **This departs from a spec
   assumption and needs the spec owner's confirmation.**
2. **An account is one catalog authority plus zero or more member stacks (R3).** Stacks do not share a database, so
   fleet requirements (FR-025, SC-002) need a cross-instance mechanism. One instance is the account's catalog
   authority; other stacks are enrolled members that pull a snapshot and request install leases
   ([contracts/stack-sync.md](./contracts/stack-sync.md)). A lone self-managed instance is an authority with itself
   as the only stack, and is the complete P1 slice.

### Delivery phases (follow the PRD phasing; each is a backend PR, frontend PRs follow separately)

| # | Phase | Requirements | Backend | Frontend |
|---|---|---|---|---|
| 1 | Foundation, catalog & submit | FR-001–010, 045, 047 | toggle, gate, settings, migrations, store, RBAC, audit, `fetch`, `verify` (with a single pre-established imported key), submit/list/detail | Submit page, entry list/detail, trust badges |
| 2 | Signing & keyring | FR-027–033, 046 | `TrustedKeyResolver` in `pkg/plugins`, `keyring` (generate/import/retire/revoke, sign), internal designations | Hub settings: keys, hosts, internal IDs |
| 3 | Install & fetch | FR-017–024, 026 | `Installer.AddVerified`, extraction limits, install/uninstall, public-install collision guard | Install action, installations view |
| 4 | Review & provisioning | FR-011–016, 025 | review summary/diff, approve/decline/revoke, reconciler, `stacksync` (member mode, leases, reports) | Review queue + review view, stack settings |
| 5 | Templates | FR-034–039 | `template`, managed data source, sealed secret delivery to members | Template editor (write-only secrets), preview |
| 6 | Updates & pinning | FR-040–044 | update selection in reconciler, pin/unpin, revoked-version handling | Pin control, update/revoked banners |
| 7 | Docs & telemetry | FR-016, 048 | metrics, usage stats | Docs, curator-power wording |

MVP = phases 1–3 plus the approve/decline/revoke part of phase 4 on a single instance (User Stories 1–3).

### Requirement coverage

| Area | Where |
|---|---|
| Availability, scoping (FR-001–003) | `gate.go`, `store.ForAccount`, research R4, R5 |
| Catalog & lifecycle (FR-004–010) | `catalog/`, data-model §Entry, R6, R7 |
| Review & approval (FR-011–016) | `catalog/review.go`, R8, R9 |
| Install & fetch (FR-017–026) | `fetch/`, `verify/`, `install/`, `Installer.AddVerified`, R10–R13 |
| Signing (FR-027–033) | `pkg/plugins` resolver, `keyring/`, [signed-manifest.md](./contracts/signed-manifest.md), R14, R15 |
| Templates (FR-034–039) | `template/`, R16 |
| Updates & pinning (FR-040–044) | `install/reconciler.go`, R13 |
| Permissions, audit, telemetry (FR-045–048) | [rbac-and-settings.md](./contracts/rbac-and-settings.md), `audit/`, `metrics/`, R17, R18 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There is no ratified constitution, so there are no constitution violations. The items below are recorded against the
`AGENTS.md` "keep changes focused" rule because they add more structure than a minimal reading of the feature.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Authority/member topology with a sync protocol (`stacksync/`) | FR-025 (fleet installs, per-account rate limit, per-stack outcome), SC-002 and FR-015 (warn stacks of revocation) are only meaningful across instances, and instances do not share a database | "One instance = whole account" makes fleet provisioning a no-op and leaves the PRD's headline goal unimplemented. Pushing from the authority into stacks was rejected: it needs inbound connectivity and admin credentials for every stack and concentrates risk; pull lets each stack verify locally and suits isolated networks |
| Dedicated fetcher instead of the existing `repo.Client` | FR-020–022: exact-host allowlist, redirect re-validation, dial-time IP checks, size caps, no local-path handling | `repo.Client.Download` treats its argument as a local path first, follows redirects unchecked and retries by recursion; hardening it in place would change behaviour of the public install path and the CLI (FR-002) |
| New `Installer.AddVerified` instead of `Add(…, url)` | FR-019/FR-043: verify before anything enters the plugins path, and keep the previous version running if the new one fails to start | `Add` extracts into the plugins path before any signature check and unloads the previous version before loading the new one, with no rollback |
| Own event table in addition to the audit logger | FR-047/SC-010 must be testable and FR-025 needs a per-stack outcome the UI can show; the OSS `auditing.DefaultLogger` is a no-op | Logger-only leaves nothing to query; table-only bypasses the product's audit sink |
| Trust-domain concept inside `pkg/plugins` signature code | FR-028: a key from one trust group must never verify another, regardless of `keyId` | Adding account keys to the existing key store would make them indistinguishable from Grafana keys and let an account key vouch for `grafana`/`commercial` plugins |

## Open items for the spec owner / AppSec review

These do not block planning; each has a recorded default.

1. **Stack = instance** (R1) — departs from the spec's "organizations are stacks" assumption.
2. **Existing grafana.com-signed `private`, `private-glob` and `community` plugins** keep verifying against Grafana
   keys exactly as today (FR-002). FR-028's wording ("private plugins MUST be verified only against … account keys")
   is applied to Plugin Hub private entries and to anything signed by an account key, not to the pre-existing
   grafana.com private signature level (R14).
3. **Loopback, link-local and cloud-metadata addresses are never fetchable**, even for a host registered as
   internal; only private ranges are unlocked by that flag (R11). This is stricter than FR-021 allows.
4. **Revocation reaches member stacks on their next sync** (≤ 60 s when the authority is reachable). A member that
   cannot reach the authority keeps using its last keyring and entry snapshot and shows a staleness warning rather
   than unloading plugins (R3).
5. **License feature key** is assumed to be `pluginHub`; the OSS licensing service returns `false` for every
   feature, so in an OSS build the feature is inert outside tests. The key must be agreed with the licensing owners.
6. **Self-approval is checked by identity, not by person**: a user who submits through a service account they
   control and approves as themselves is not detected. The audit trail records both identities (R9).
7. **Constitution is unratified**; running `/speckit-constitution` would replace the `AGENTS.md`-derived gates used
   here.
