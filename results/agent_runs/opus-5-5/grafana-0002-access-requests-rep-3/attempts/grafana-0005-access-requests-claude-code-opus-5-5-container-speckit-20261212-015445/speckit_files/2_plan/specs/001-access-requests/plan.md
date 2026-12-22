# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Signed-in users can request time-boxed access to dashboards, folders, data sources, teams and org role
elevation from the place they were refused. Requests are routed to the owners of that access, decided in
Grafana, from email links or from Slack buttons, and optionally auto-approved by an on-call schedule. The
grant is applied as ordinary Grafana access and reverted automatically.

Technical approach (details in [research.md](./research.md)):

- **Storage**: a new App Platform app `apps/accessrequests` (`accessrequests.grafana.app/v0alpha1`) with
  kinds `AccessRequest`, `AccessGrant`, `AccessPolicy` and `AccessRequestSettings` in unified storage.
  There are **no legacy SQL migrations** (R1). Optimistic concurrency on `resourceVersion` guarantees
  a single terminal state (R8).
- **API**: manifest-declared namespaced custom routes for preview, create, list, decide, cancel, revoke,
  extend and test-oncall. Generic CRUD is used only for policies and settings (R2). One unauthenticated,
  HMAC-verified Slack callback lives in `pkg/api` (R12).
- **Logic** in `pkg/services/accessrequests/`: server-side home derivation and approver re-resolution
  enforce four-eyes and the Admin-elevation restriction (R7). A narrowly scoped **Granter** applies and
  reverts exactly the recorded change through existing services (`resourcepermissions`, team
  permissions, `org.Service`) and uses a compare-before-revert rule (R4). A serverlock-guarded
  **sweeper** handles expiry, reminders and recovery (R9).
- **Integrations**: email via `notifications`, Slack via the alerting contact point's bot token plus a
  new `signing_secret` field (an external grafana/alerting change), and on-call lookups (IRM,
  PagerDuty, Opsgenie, custom JMESPath endpoint) behind an SSRF-safe HTTP client (R14).
- **Frontend**: `public/app/features/accessrequests/` with an RTK Query client generated from the app's
  OpenAPI. The request page replaces 403/404 states, and the feature adds an inbox, policy tabs, org
  settings and an elevation modal (R18).
- **Gating**: feature toggle `accessRequests` plus `[access_requests] enabled = false` by default.

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend and apps. TypeScript/React with Node v26.13.0
(`.nvmrc`) for the frontend.

**Primary Dependencies**: Grafana App SDK (app manifest/CUE kinds, `make gen-apps`), k8s apiserver
integration (`pkg/registry/apps`), `pkg/services/accesscontrol` (+ `resourcepermissions`,
`ossaccesscontrol`), `pkg/services/team`, `pkg/services/org`, `pkg/services/folder`,
`pkg/services/notifications`, ngalert receiver service (Slack contact points), `github.com/grafana/alerting`
(Slack integration schema), `pkg/infra/serverlock`, `pkg/infra/remotecache`, `pkg/infra/localcache`,
`github.com/jmespath-community/go-jmespath` (already a direct dependency), Prometheus client
(`promauto.With(reg)`), Wire DI. Frontend: Redux Toolkit / RTK Query, `@grafana/ui`, `@grafana/runtime`
(OpenFeature hook), Emotion via `useStyles2`.

**Storage**: unified storage through the App Platform (SQLite, MySQL and Postgres backends in OSS). Shared
transient counters and Slack replay keys in `remotecache`. On-call results in the in-process
`localcache`. No new SQL tables or migrations.

**Testing**: Go `testing` + testify. `testing/synctest` for sweeper, reminder, cache TTL and Slack
timestamp windows (AGENTS.md: no sleeps). `TestIntegration*` API tests under
`pkg/tests/apis/accessrequests` for the SQL matrix. Jest + React Testing Library (per the
`frontend-testing-strategy` skill). Playwright e2e in `e2e-playwright/various-suite/`.

**Target Platform**: Grafana server (Linux/macOS/Windows, single instance and HA) and supported browsers.
OSS build (`oss` tag). Data source requests are enabled only where data source permissions are
enforced (Enterprise, R5).

**Project Type**: web application (Go backend + App Platform app + React frontend) inside the existing
monorepo.

**Performance Goals**: on-call auto-approval p95 ≤ 10 s, with a 5 s lookup timeout (SC-002). Revert ≤
end time + one sweep interval (SC-003). Preview and create p95 < 300 ms excluding on-call. Request page
status visible within 5 s (polling). The sweeper processes ≥ 1,000 active grants per org per tick in
< 5 s.

**Constraints**: no access may outlive `endTime + sweep_interval` in normal operation (FR-023). No
self-approval and no Admin elevation by non-org-admins (SC-004). No leakage of connection details,
emails or cross-org existence (SC-006). No unauthenticated Slack decisions (SC-005). Metric labels are
bounded (FR-039). Secrets are never logged or returned. `sweep_interval` ≥ 60 s to match
`PermissionCacheTTL` (R9). Backend and frontend ship in separate PRs (AGENTS.md).

**Scale/Scope**: about 4 kinds, about 9 custom routes, 1 Slack callback, 1 background service, 4 on-call
providers, about 7 frontend pages/components, 4 email templates. Expected volume: hundreds of requests
per org per day, and active grants per org in the hundreds to low thousands.

All Technical Context items are resolved. No `NEEDS CLARIFICATION` remains (see research.md R1–R19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it defines no
enforceable principles. As the governing rules, this plan uses the repository's binding guidance from
`AGENTS.md` and `contribute/` instead:

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Follow existing patterns (AGENTS.md *Principles*) | PASS: app layout copies `apps/shorturl`/`apps/annotation`, installer copies `pkg/registry/apps/shorturl`, settings copy `pkg/setting/setting_*.go` | PASS |
| G2 | Business logic in `pkg/services/<domain>/`, thin handlers (AGENTS.md *Architecture*) | PASS: `pkg/services/accessrequests/*`. Route handlers and Slack handler only parse and delegate | PASS |
| G3 | Tests for new functionality; `testing/synctest` instead of sleeps; frontend testing skill (AGENTS.md) | PASS: planned per package. Time-dependent logic designed around an injectable clock + synctest | PASS: quickstart lists test entry points |
| G4 | Separate frontend and backend PRs (AGENTS.md) | PASS: PR split in research R19 | PASS |
| G5 | Security: no XSS/SQLi/command injection; report security issues privately (AGENTS.md) | PASS: no raw SQL (unified storage), allow-list DTOs, React escaping, SSRF guard, HMAC verification | PASS: contracts specify redaction and verification order |
| G6 | Avoid new legacy DB migrations; agents must not regenerate migration golden file (`contribute/backend/database.md`, `migration_ids_golden_test.go`) | PASS: no migrations (R1, R6) | PASS |
| G7 | Metrics conventions: injected registerer, no package-level collectors, bounded labels, no prefix wrapping (`contribute/backend/instrumentation.md`) | PASS: R17 | PASS |
| G8 | Feature toggle conventions (`contribute/feature-toggles.md`) | **DEVIATION**: name `accessRequests` without a `component.` prefix, required by spec FR-036 (see Complexity Tracking) | Justified, unchanged |
| G9 | Wire DI regenerated after service init changes (`make gen-go`); `make gen-apps` for app kinds; `make gen-feature-toggles`; `make i18n-extract` | PASS: listed in Project Structure / codegen | PASS |
| G10 | Comments only for "why", no links in comments (AGENTS.md *Comments*) | PASS: implementation guideline | PASS |
| G11 | Human review gate before `git push` (AGENTS.md) | PASS: plan doesn't push. Implementation must stop for approval | PASS |
| G12 | Unified storage compatibility (`pkg/storage/unified/AGENTS.md`) | PASS: uses only public App Platform APIs, no changes in `pkg/storage/unified/` | PASS |

Result: **gates pass**. One justified deviation (G8).

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── accessrequests-api.md
│   ├── slack-interactivity.md
│   ├── oncall-sources.md
│   ├── configuration.md
│   └── ui.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/accessrequests/                         # new App SDK app (own go.mod; add to go.work via make update-workspace)
├── Makefile
├── go.mod
├── kinds/
│   ├── manifest.cue                         # appName accessrequests, group accessrequests.grafana.app, custom routes
│   ├── accessrequest.cue
│   ├── accessgrant.cue
│   ├── accesspolicy.cue                     # (Go types hand-written if secure values need it, R14)
│   └── accessrequestsettings.cue
└── pkg/
    ├── apis/accessrequests/v0alpha1/        # generated (make gen-apps)
    └── app/
        ├── app.go
        ├── authorizer.go                    # policy/settings CRUD auth; deny user writes on requests/grants
        └── validate.go                      # AccessPolicy / settings admission validation

pkg/registry/apps/accessrequests/            # installer + custom route handlers (thin)
├── register.go
└── routes.go
pkg/registry/apps/apps.go, wireset.go        # register installer

pkg/services/accessrequests/
├── service.go                               # Service interface: Preview, Create, Decide, Cancel, Revoke, Extend, List, Get
├── model.go                                 # internal types, errutil errors (messageIds)
├── accesscontrol.go                         # fixed role fixed:accessrequests:admin + admin-of-home evaluators
├── routing/                                 # DeriveHome, ResolveApprovers, policy inheritance
├── grants/                                  # Granter: Apply/Revert, compare-before-revert
├── sweeper/                                 # BackgroundService: expiry, reminders, repair (serverlock)
├── oncall/                                  # providers + cache
│   └── safehttp/                            # SSRF-safe transport
├── slack/                                   # post/update, verify, action handler
├── notify/                                  # email + notification fan-out
├── summary/                                 # RequesterCard / ApproverSummary allow-list DTOs
├── ratelimit/                               # remotecache counters
└── metrics/                                 # collectors (promauto.With(reg))

pkg/api/api.go                               # POST /api/access-requests/slack/actions (unauthenticated, feature-gated)
pkg/api/dtos/frontend_settings.go            # config.accessRequests
pkg/setting/setting_access_requests.go       # [access_requests] parsing + caps
conf/defaults.ini, conf/sample.ini           # [access_requests]
pkg/services/featuremgmt/registry.go         # accessRequests toggle (+ generated files)
pkg/services/navtree/navtreeimpl/            # Access requests nav item
pkg/server/wire.go (+ wire_gen.go)           # DI
emails/templates/access_request_*.{html,txt} → public/emails/  # email templates
pkg/tests/apis/accessrequests/               # TestIntegrationAccessRequests* API tests

public/app/features/accessrequests/
├── AccessRequestPage.tsx                    # request card + form + live status
├── AccessRequestsInboxPage.tsx
├── AccessRequestDetailsPage.tsx
├── AccessPolicyEditor.tsx                   # folder/team/datasource tabs + org default
├── OrgAccessRequestSettingsPage.tsx
├── RequestElevationModal.tsx
├── hooks/ (useAccessRequestsEnabled, usePreview)
└── *.test.tsx
public/app/api/clients/accessrequests/v0alpha1/   # generated RTK Query client
public/app/routes/routes.tsx                 # routes
public/app/features/dashboard-scene/pages/DashboardScenePage.tsx  # 403/404 → AccessRequestPage
public/app/features/browse-dashboards/…      # folder 403/404 + Access requests tab
public/app/features/datasources/…            # data source 403/404 + tab (where supported)
public/app/features/teams/…                  # Request to join + Access requests tab
packages/grafana-e2e-selectors/              # new selectors
public/locales/en-US/grafana.json            # make i18n-extract
e2e-playwright/various-suite/access-requests.spec.ts

External prerequisite (separate repo/PR): github.com/grafana/alerting – Slack integration
`signing_secret` secure field; then bump in go.mod.
```

**Structure Decision**: a web application split along existing monorepo lines. Persisted kinds and API
schema go in a new App SDK module `apps/accessrequests`. Integration with legacy Grafana services and all
business logic goes in `pkg/services/accessrequests` and is exposed through an installer in
`pkg/registry/apps/accessrequests`. The single unauthenticated Slack callback is in `pkg/api`. UI is in
`public/app/features/accessrequests` with hooks into the existing dashboard, folder, data source and
team pages.

## Phase 0: Research (complete)

See [research.md](./research.md). It resolves storage (R1), API shape (R2), service placement (R3),
grant application and revert (R4), OSS data source limitation (R5), authorization without migrations
(R6), routing and four-eyes (R7), concurrency (R8), sweeper and HA (R9), request page and oracle
protection (R10), notifications (R11), Slack verification (R12), rate limits (R13), on-call and SSRF
(R14), toggle naming (R15), configuration (R16), observability (R17), frontend (R18) and delivery order
(R19).

Decisions made without stakeholder input (recorded in research.md):
- "In-app notification" = inbox + nav badge + live request page, with no new notification centre (R11).
- Policy `maxDuration` above the instance ceiling is **rejected** on save (Story 2 #4 allowed either
  option).
- Contact-point announcements are Slack only in v1 (R11).
- Data source requests are hidden in OSS builds (R5).
- `sweep_interval` floor of 60 s (R9).

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, fields, validation, state machines, labels.
- [contracts/accessrequests-api.md](./contracts/accessrequests-api.md): custom routes, kind CRUD, error IDs, RBAC.
- [contracts/slack-interactivity.md](./contracts/slack-interactivity.md): outbound messages and inbound verification order.
- [contracts/oncall-sources.md](./contracts/oncall-sources.md): provider calls, custom endpoint rules, Test source.
- [contracts/configuration.md](./contracts/configuration.md): toggle and `[access_requests]` keys.
- [contracts/ui.md](./contracts/ui.md): routes, entry points, request page behaviour.
- [quickstart.md](./quickstart.md): automated and manual validation scenarios S1–S8.

Agent context update: this repository has no Spec Kit agent-context script under `.specify/scripts/`,
and `AGENTS.md` is hand-maintained (and has an unrelated local modification), so it was intentionally
left untouched.

### Requirement traceability

| Requirements | Design element |
|---|---|
| FR-001..FR-005 | `POST /requests`, `GET /preview`, data-model §1 validation, ui.md request page |
| FR-006..FR-010, FR-016 | `routing` (R7), decide re-resolution |
| FR-011, FR-012 | decide route, Decision entity, optimistic concurrency (R8) |
| FR-013..FR-015, FR-017 | `summary` allow-list DTOs, identical 404s (R10) |
| FR-018..FR-021, FR-032 | Granter (R4), cache invalidation (R9) |
| FR-022, FR-023 | duration validation, sweeper (R9), settings caps |
| FR-024, FR-025, FR-033 | `oncall` + `safehttp` (R14), contracts/oncall-sources.md |
| FR-026..FR-029 | `slack` (R12), contracts/slack-interactivity.md |
| FR-030, FR-031 | `notify` (R11), email templates |
| FR-034 | timeline, logs, k8s audit (R17) |
| FR-035 | cross-org path in Granter + preview (R4, R10) |
| FR-036..FR-038 | toggle, `[access_requests]`, AccessRequestSettings, fixed role (R6, R15, R16) |
| FR-039 | metrics (R17) |
| FR-040 | `GET /requests`, inbox |
| FR-041 | `ratelimit` (R13) |

### Post-design Constitution Check

Re-evaluated after Phase 1: all gates G1–G12 still pass. The design adds no migrations, no new
permission levels, no package-level metrics, and no unauthenticated state-changing route without
cryptographic verification. G8 deviation unchanged.

### Risks and follow-ups for implementation

- **grafana/alerting dependency** for `signing_secret`. Until it ships, Slack is link-only (still
  meets FR-027).
- **Revert indistinguishability**: a separate change that sets the *identical* value during the window
  is reverted (R4). Document it.
- **Email trust**: on-call/Slack matching relies on account emails. The admin UI warns when email
  verification isn't enforced.
- **Approver enumeration cost**: `SearchUsersPermissions` per request. Capped at 50 for display, and
  decision checks evaluate the single deciding user instead.
- **Humans must approve** any change that would add a migration (none planned) and the `git push`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature toggle `accessRequests` uses a legacy generation target to keep a name without `component.` prefix (G8) | Spec FR-036 and the PRD name the toggle `accessRequests`, and operator docs and Cloud overrides will reference it | `grafana.accessRequests` follows the convention but contradicts the spec. Renaming is free before first release if reviewers prefer it (research R15) |
| New Go module `apps/accessrequests` | App Platform kinds require an App SDK module (R1) | Legacy SQL tables need migrations that repository policy treats as a last resort |
| Unauthenticated HTTP route for Slack | Slack can't send Grafana sessions | Interactivity is required by Story 3. The route is gated by HMAC, freshness, replay and message-match checks (contracts/slack-interactivity.md) |
