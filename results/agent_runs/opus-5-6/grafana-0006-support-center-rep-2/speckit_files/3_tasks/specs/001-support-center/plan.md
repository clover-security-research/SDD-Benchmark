# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Org admins get self-service support bundles for their own org, with a connectivity check, a server log excerpt, a browser viewer, links that work without an account, and signed recipes that raise log levels temporarily.

The work extends `pkg/services/supportbundles` and `public/app/features/support-bundles`. Four design choices carry most of the risk:

1. **Ownership is checked in one place** for every item, in addition to the route permission, which today is the only check.
2. **New bundles are stored in SQL tables**, not `kvstore`, which logs full values at debug level and cannot enforce limits across replicas.
3. **All files pass through one masking step** before they are archived. Recordings are masked first with knowledge of each data source's secrets.
4. **The database is the only channel between replicas**, and every replica ends log-level changes on its own timer.

Everything is behind the `supportCenter` toggle. With it off, the current code path runs unchanged.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript and React as pinned in `package.json`; Node from `.nvmrc`

**Primary Dependencies**: Existing only. Backend: Wire, xorm through `pkg/infra/db`, `grafana-plugin-sdk-go` v0.300.0, `chromedp/cdproto/har`, `filippo.io/age`, `golang.org/x/time/rate`, `golang-lru/v2`, `go-kit/log`, `encoding/json/jsontext`. Frontend: `@grafana/ui`, `@grafana/runtime`, RTK Query, `@tanstack/react-virtual`. **No new dependency.**

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL) with five new tables; existing `kvstore` records read until they expire; log lines in memory only

**Testing**: `go test` with `testify` and `testing/synctest`; `TestIntegration*` on all three databases for limits and exactly-once behaviour; Jest with React Testing Library; Playwright

**Target Platform**: Linux, macOS and Windows servers; single node and high availability; evergreen browsers

**Project Type**: Web application, Go backend with React frontend

**Performance Goals**: Default bundle in under 1 minute with 20 data sources and 2 endpoints (SC-001). Log-level changes start and end on all replicas within 60 s. No measurable cost on the logging path while the toggle is off

**Constraints**: Connectivity work at most 60 s per bundle; log buffer at most 32 MiB; archives streamed in 2 MiB chunks, never held whole when downloading; share traffic limited per replica; no Redis or other new service

**Scale/Scope**: 20 stored bundles per org, many orgs per instance; bundles above 25 MB; 68 functional requirements; about 20 API routes and 6 pages

No item is marked NEEDS CLARIFICATION. [research.md](./research.md) records each decision.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below come from the repository's own rules in `AGENTS.md` and the guides it names. If a constitution is adopted, this section needs re-evaluating.

| Gate | Source | Before research | After design |
|---|---|---|---|
| Follow surrounding patterns | `AGENTS.md`, Principles | Pass | Pass: services, Wire, RTK Query, existing package locations |
| Business logic in services, not handlers | `AGENTS.md`, Architecture | Pass | Pass: handlers bind, call the service and map errors |
| Tests for new functionality, `synctest` over sleeps | `AGENTS.md`, Principles | Pass | Pass: see Test strategy |
| Focused changes | `AGENTS.md`, Principles | At risk: large scope | Pass: delivered in independent slices; see Delivery |
| Separate frontend and backend pull requests | `AGENTS.md`, Principles | Pass | Pass: each slice is split |
| No XSS, SQL or command injection | `AGENTS.md`, Principles | At risk: untrusted content | Pass: text only, bound parameters, tested cURL quoting |
| Metric naming and registration | `contribute/backend/instrumentation.md` | Pass | Pass: full names, one bounded label |
| New flags named `component.flagName` | `contribute/feature-toggles.md` | **Violation** | Justified below |
| New migrations are discouraged | `migration_ids_golden_test.go` | **Violation** | Justified below |
| Human approval before `git push` | `AGENTS.md`, Human Review Gates | Applies to implementation | Applies to implementation |

**Result**: pass, with two justified exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── spec.md
├── plan.md                    # this file
├── research.md                # decisions R1–R16
├── data-model.md              # tables, states, limits
├── quickstart.md              # validation scenarios
├── contracts/
│   ├── rest-api.md
│   ├── recipe-format.md
│   ├── bundle-files.md
│   └── configuration.md       # settings, roles, metrics, audit lines, pages
├── checklists/requirements.md
└── tasks.md                   # created by /speckit-tasks
```

### Source Code (repository root)

`+` marks new files or directories; the others are changed.

```text
pkg/
├── infra/
│   ├── log/                               # separate Go module
│   │   ├── log.go, composite_logger.go    # comparable levels, attribution removal
│   │   ├── + overrides.go                 # temporary levels
│   │   ├── + recent.go                    # bounded line buffer
│   │   └── + attribution.go               # org carried by context
│   ├── httpclient/
│   │   ├── + exchangerecorder/            # context-activated recorder
│   │   └── httpclientprovider/http_client_provider.go   # recorder last in chain
│   └── kvstore/sql.go                     # stop logging values
├── middleware/
│   ├── + safe_path.go                     # removes link tokens from URLs
│   └── request_tracing.go, gziper.go, loggermw/logger.go
├── services/
│   ├── supportbundles/
│   │   ├── interface.go                   # Collector.Scope, CollectFn
│   │   ├── bundleregistry/                # filter by scope
│   │   ├── supportbundlesimpl/
│   │   │   ├── service.go, api.go, models.go, service_bundle.go, collectors.go
│   │   │   ├── store.go                   # kept: toggle-off path and legacy reads
│   │   │   ├── + access.go                # the single ownership check
│   │   │   ├── + sqlstore.go              # bundles and chunks
│   │   │   ├── + shares.go, share_api.go, ratelimit.go
│   │   │   ├── + files.go                 # list and read archive files
│   │   │   ├── + log_collector.go, manifest.go
│   │   │   └── + audit.go, metrics.go, cleanup.go
│   │   ├── + redact/                      # masking for all files
│   │   ├── + connectivity/                # checks, guarded client, HAR output
│   │   └── + recipes/                     # verify, publishers, runs, scheduler, level sync
│   │       └── + recipestest/             # signing helper for tests
│   ├── contexthandler/contexthandler.go   # sets org attribution
│   ├── ngalert/models/alert_rule.go       # sets org attribution in WithRuleKey
│   ├── authn/clients/render.go            # URL in error message
│   ├── folder/folderimpl/folder.go        # org scope for folder-stats
│   ├── featuremgmt/registry.go            # toggle; generated files follow
│   ├── navtree/                           # Support entries, "Server admin" section
│   ├── frontend/frontend_service.go       # headers for the share page
│   └── sqlstore/migrations/
│       ├── + support_center_mig.go
│       └── migrations.go, testdata/migration_ids.txt
├── api/
│   ├── index.go, dtos/, frontendsettings/ # settings, no tag manager on share page
├── server/                                # Wire providers; regenerated
└── setting/                               # + setting_support_bundles.go

conf/defaults.ini, conf/sample.ini

public/
├── views/index.html                       # tag manager block made conditional
└── app/
    ├── features/support-bundles/
    │   ├── SupportBundles.tsx, SupportBundlesCreate.tsx, state/   # toggle-off path
    │   ├── + api/supportCenterApi.ts
    │   ├── + pages/                       # org, server and share pages
    │   ├── + bundles/                     # list, create form, share drawer
    │   ├── + viewer/                      # files, recordings, summary, curl.ts
    │   ├── + recipes/                     # paste, review, status card, log levels
    │   └── + publishers/
    ├── core/navtree/sections/admin.navEntry.ts, help.navEntry.ts, constants.ts
    ├── core/services/echo/init.ts         # no backends on the share page
    ├── app.ts                             # no plugin preload on the share page
    ├── routes/routes.tsx
    └── types/accessControl.ts, supportBundles.ts

e2e-playwright/
├── various-suite/+ support-center.spec.ts
└── unauthenticated/+ support-share.spec.ts

docs/sources/troubleshooting/+ support-center/
```

**Structure Decision**: Extend the two existing feature directories, as the spec's design input suggests. Generic pieces go into shared packages only where they must act: the logger, HTTP client provider and middleware. `connectivity`, `recipes` and `redact` are separate packages so that their rules can be tested without the bundle service. `supportbundlesimpl` depends on them. `recipes` creates bundles and links through a small interface it defines, which avoids an import cycle.

## Design overview

### Building a bundle

1. The handler binds the request. The service decides the scope, checks access and validates collectors and endpoints.
2. The store inserts a `pending` row with its slots. A full limit is refused here.
3. A goroutine starts with a new context holding only the trace, org attribution and a copy of the requester without an ID token. It keeps the heartbeat current.
4. Collectors run in a fixed order. A failure or panic in one is recorded in the manifest and the others continue.
5. Each file goes through `redact`. A file that fails is left out and recorded.
6. The archive is compressed, encrypted if keys are configured, and written in chunks. A conditional update then marks it complete.

### Background work on every replica

| Work | Interval |
|---|---|
| Apply active log-level changes; end those due | 10 s, plus a local timer per change |
| Start due bundle steps | 10 s |
| Mark abandoned builds failed | 1 min |
| Remove expired bundles, links and old runs | 10 min |

These run in the existing background service. Every operation is a conditional update or idempotent delete, so replicas do not need to coordinate. With the feature active, this replaces the cleanup loop that today stops after its second pass (FR-013) and also covers legacy bundles. With the toggle off, today's loop for legacy bundles is left as it is (FR-063), and only the removal of expired rows from the new tables runs.

## Security review points

These deserve a named reviewer, because a mistake is not visible in normal use.

| Risk | Control | Proven by |
|---|---|---|
| Another org's item reached by identifier | `access.go`; org ID in queries | test of every by-identifier route for each caller type |
| Endpoint check used to reach internal services | check on the connected address; refusal when unverifiable through a proxy | table of addresses and spellings, rebinding resolver, redirect and proxy tests |
| Credentials in a recording | allow list of headers, known-secret replacement, masking before cutting | a unique secret per authentication method, searched in all encodings |
| Active content in a viewer | text responses with sandbox policy; React text only | response header tests; Playwright test with a script |
| Shell injection from copied command | quoting function | property test that parses the output with a real shell |
| Token disclosure | redaction helper; no telemetry on the page | integration test capturing logs, spans and metrics; Playwright network assertion |
| Org admin changes logging for the whole server | publisher source rule at verify and apply | recipe tests per publisher source |
| Debug logging exposes stored values | `kvstore` no longer logs values; excerpt masked | unit test on `kvstore` log output |

**Residual risks to document for operators**: private networks are reachable by org admins unless denied; a proxy does its own DNS lookup; masking cannot recognise every sensitive value; reverse proxies may log link addresses; some debug loggers may include data not listed here.

## Test strategy

- **Unit**: masking, address rules, recipe parsing and refusals, level calculation, cURL quoting, access table. RFC 8785 test vectors are included even though the standard library does the work.
- **Time-based**: `testing/synctest` for expiry, heartbeats, schedules and level timers.
- **Database matrix** (`TestIntegration*`): simultaneous bundle creation, link creation and recipe runs; exactly-once claims; cleanup against link creation; org deletion.
- **API**: each route by role and by org; the toggle-off contract compared with today's responses.
- **Frontend**: behaviour tests following the `frontend-testing-strategy` skill, and navigation tests in both trees.
- **End to end**: scenarios in [quickstart.md](./quickstart.md).
- **Performance**: benchmark `ConcreteLogger.FromContext` and `Log` with the buffer off and on.

## Delivery

Each slice is usable on its own and is delivered as separate backend and frontend pull requests, backend first. The toggle stays off until all are complete.

| Slice | Stories | Content |
|---|---|---|
| 0. Foundation | – | toggle, settings, migrations, store, access check, masking, recurring cleanup, `kvstore` logging fix |
| 1. Org bundles | US1, US7 (bundles) | scopes, roles, manifest, log buffer and attribution, org and server pages, navigation, legacy reads |
| 2. Connectivity | US2 | recorder, guarded client, summary, form options |
| 3. Viewer | US3 | file routes, viewer, cURL |
| 4. Links | US4 | shares, public routes, token redaction, share page |
| 5. Recipes | US5, US7 (log levels) | verification, runs, level changes, scheduler, status cards |
| 6. Publishers | US6 | org keys and page |
| 7. Release | – | documentation, release notes, audit and usage review, toggle default for 13.5 |

Slice 2 must not be released before masking in slice 0 is complete. Slice 4 must not be released without token redaction. The migrations for all tables ship together in slice 0, so there is one schema change to review.

The spec's first milestone (2026-12-16) had passed before planning began, so the dates need to be reset by the engineering lead.

**Rolling upgrades**: old replicas read only `kvstore` and new ones read both, so an old replica does not see new bundles. Because the toggle is off by default in 13.4, this matters only for a direct upgrade into 13.5 and ends with the upgrade.

## Requirement coverage

| Requirements | Design | Slice |
|---|---|---|
| FR-001 to FR-006 | R2, R3, R14; rest-api, configuration | 0, 1 |
| FR-007 to FR-012 | data-model (Collector); rest-api | 1 |
| FR-013, FR-014 | R9; data-model (`support_bundle`) | 0 |
| FR-015 to FR-019, FR-024 to FR-026 | R4, R6; bundle-files | 2 |
| FR-020 to FR-023 | R5; configuration | 2 |
| FR-027 to FR-029 | R7; bundle-files | 1 |
| FR-030, FR-031 | R6; warning with a link to the viewer on the create form, finished bundle and share drawer | 0, 1, 4 |
| FR-032 to FR-035 | R13; rest-api | 3 |
| FR-036 to FR-044 | R11, R12; rest-api; data-model (`support_bundle_share`) | 4 |
| FR-045 to FR-050, FR-053, FR-054 | R10, R16; recipe-format | 5 |
| FR-051, FR-052, FR-055 to FR-057 | R8, R9; data-model (runs and steps) | 5 |
| FR-058 to FR-062 | R10; data-model (`support_recipe_publisher`) | 5, 6 |
| FR-063 to FR-065, FR-068 | R1, R3, R9, R14 | 0, 1 |
| FR-066, FR-067 | R15; configuration | each slice, reviewed in 7 |

SC-002 and SC-003 are measured from support tickets after GA and need no code beyond usage statistics.

## Additions beyond the spec's contract

Small additions that the requirements imply but the PRD does not list:

- Routes to list recipe runs (FR-055) and to list and stop log-level changes (FR-056).
- `manifest.json` in bundles, to record failures and omissions.
- `connectivity_allowed_destinations` and `connectivity_denied_destinations`, the names the spec left to planning.
- A "Server admin" section in the menu, which no longer exists in current Grafana.

## Decisions to confirm

Made without a stakeholder, in addition to those already listed in the spec:

1. Checks through a proxy are refused when Grafana cannot resolve the name itself (R5). Sites where only the proxy resolves external names must allow those hosts.
2. Plugins in separate processes get a summary but no recording until the plugin SDK supports it (R4).
3. Turning the feature on needs a restart; turning it off through a runtime provider does not (R3).
4. Bundles created with the toggle on are hidden while it is off (R1).
5. `kvstore` debug lines no longer contain values, even with the toggle off (R8). This is the one deliberate exception to FR-063, and changes only debug output.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Toggle named `supportCenter`, not `component.flagName` | FR-063 fixes the name, and it is used in rollout communication | Renaming to `grafana.supportCenter` contradicts the spec. A legacy generation target allows the name |
| Five new tables | Limits, link revocation and exactly-once steps must hold across replicas on every database | `kvstore` has no conditional writes or suitable unique index, reads all archives to list them, and logs values |
| Changes in the shared logger | Excerpt, org attribution and temporary levels can only be done where lines are written | Reading log files fails on console-only installs and cannot attribute lines |
| A second HTTP recorder beside `harcapture` | It must sit after authentication, limit bodies and support masking | Changing `harcapture` would alter an existing diagnostics feature that is documented as unmasked |
