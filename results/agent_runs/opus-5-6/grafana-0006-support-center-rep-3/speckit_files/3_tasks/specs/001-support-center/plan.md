# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Extend the existing support bundle service so org admins can create, inspect and share a bundle for their own org, and apply signed recipes that raise logging for a limited time.

The work stays in `pkg/services/supportbundles` with four additions: an owner check on every item, a recorder and restricted client for connectivity checks, a fail-closed redactor that every file must pass, and one background loop for schedules, level changes and cleanup. `pkg/infra/log` gains org attribution that cannot be forged, a bounded buffer and temporary level changes. State moves from `kv_store` to four tables. The frontend gets a new feature directory; the old pages remain until the toggle is removed.

Details and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript and React as pinned in `package.json`

**Primary Dependencies**: Existing only. Backend: Wire, xorm through `db.DB`, `grafana-plugin-sdk-go`, `filippo.io/age`, `golang.org/x/time/rate`, standard library `crypto/ed25519` and `encoding/json/jsontext`. Frontend: `@grafana/ui`, `@grafana/runtime`, RTK Query, `@tanstack/react-virtual`

**Storage**: Grafana SQL database (SQLite, MySQL, PostgreSQL), four new tables; read and delete access to existing `kv_store` bundles

**Testing**: `go test` with `testify` and `testing/synctest`; `TestIntegration*` for the database matrix; Jest with React Testing Library; Playwright

**Target Platform**: Grafana server on all supported platforms, single node and HA

**Project Type**: Web application (Go backend, React frontend) in the existing monorepo

**Performance Goals**: Default bundle for 20 responsive data sources in under 1 minute; level changes and stops effective on all replicas within 1 minute; no measurable cost for logging while the toggle is off

**Constraints**: 32 MB log buffer; 32 MB maximum archive; 64 KB per recorded response body; 20-minute build limit; no new external dependency

**Scale/Scope**: 140+ orgs per instance; 56 functional requirements; 4 tables; about 20 HTTP routes; 7 pages

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template and sets no rules. The gates below come from `AGENTS.md` and `contribute/`, which are binding for this repository.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns; business logic in `pkg/services/<domain>`; Wire | Pass | Pass. Extends the existing service and background registration |
| Keep changes focused | Pass | Pass. One package extended, no new service or dependency |
| Tests for new functionality; `synctest` instead of sleeps | Pass | Pass. Test plan per PR below |
| Separate backend and frontend PRs | Pass | Pass. See Delivery |
| Security: XSS, SQL injection, command injection | Pass | Pass. Text-only rendering, bound parameters, quoted cURL, SSRF policy at connect time |
| Metrics follow `instrumentation.md` | Pass | Pass. Full names, injected registerer, bounded label |
| Avoid database migrations unless needed | **Justify** | **Justified** below; human review required |
| Feature flags: dotted name, evaluated at runtime | **Justify** | **Justified** below |
| Human approval before `git push` | Pass | Pass. Applies to every PR |

No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── recipe-format.md
│   ├── bundle-format.md
│   ├── configuration.md
│   └── ui.md
├── checklists/requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/
├── infra/log/
│   ├── log.go                        # one composite per logger replaces the filter chain
│   ├── attribution.go                # NEW WithOrgAttribution and private marker
│   ├── ring.go                       # NEW bounded buffer
│   └── overrides.go                  # NEW temporary levels, registered logger names
├── infra/kvstore/sql.go              # stop logging values at debug
├── setting/setting_support_bundles.go            # NEW parsing and validation
├── middleware/shared_support_link.go             # NEW takes the token out of the request first
├── api/
│   ├── http_server.go                # register that middleware before tracing
│   ├── index.go, frontendsettings/   # settings; no analytics or plugins on the share page
│   └── pluginproxy/                  # attribution coverage
├── services/
│   ├── supportbundles/
│   │   ├── interface.go              # Scope, BundleRequest
│   │   ├── redact/                   # NEW the only way into an archive
│   │   ├── recording/                # NEW HAR recorder
│   │   ├── connectivity/             # NEW checks, endpoint client, address policy
│   │   ├── recipes/                  # NEW format, canonical form, signature, publishers
│   │   └── supportbundlesimpl/
│   │       ├── service.go, service_bundle.go, collectors.go, models.go
│   │       ├── access.go             # NEW authorizeOwner
│   │       ├── store.go              # existing kv_store access, now the legacy store
│   │       ├── sqlstore.go           # NEW
│   │       ├── api*.go               # bundles, shares, shared, recipes, publishers
│   │       ├── scheduler.go          # NEW background loop
│   │       └── metrics.go, audit.go  # NEW
│   ├── contexthandler/               # set attribution after authentication
│   ├── pluginsintegration/clientmiddleware/
│   │   ├── contextual_logger_middleware.go       # set attribution
│   │   └── health_recording_middleware.go        # NEW
│   ├── folder/folderimpl/folder.go   # org-limited folder-stats
│   ├── ngalert/                      # set attribution
│   ├── navtree/                      # Support entries
│   ├── featuremgmt/registry.go       # supportCenter
│   └── sqlstore/migrations/support_center_mig.go # NEW
├── login/social/socialimpl/, services/ldap/api/,
│   services/user/userimpl/, infra/usagestats/    # declare collector scope
└── tests/api/supportcenter/                      # NEW integration tests

public/app/
├── features/support-center/          # NEW
│   ├── api.ts, types.ts, routes.tsx
│   ├── bundles/                      # list, create, share dialog
│   ├── viewer/                       # text, HAR, summary, curl.ts
│   ├── recipes/                      # verify, steps, status card
│   ├── publishers/
│   └── shared/                       # anonymous page
├── features/support-bundles/         # unchanged; used while the toggle is off
├── core/navtree/, core/utils/navBarItem-translations.ts
├── routes/routes.tsx
└── types/accessControl.ts

packages/grafana-data, grafana-runtime, grafana-e2e-selectors   # settings types, selectors
conf/defaults.ini, conf/sample.ini
docs/sources/                         # pages, settings, roles, recipe format, upgrade notes
e2e-playwright/various-suite/support-center.spec.ts
.github/CODEOWNERS                    # new directories → identity-access-team
```

**Structure Decision**: Extend the existing web application layout. Security-critical parts (redaction, address policy, recipe verification) are separate packages without HTTP or database dependencies, so they can be tested exhaustively and reviewed on their own.

## Key Design Rules

These are the points where a mistake breaks tenant isolation or leaks credentials. Reviewers should check each one.

1. **One owner check.** Handlers get items only through functions that take the requester and call `authorizeOwner`. The store's unchecked lookups are unexported and used by the background loop only. (FR-003 to FR-005)
2. **Toggle and grants agree.** The toggle is read once; roles and handlers use the same value. (FR-048, FR-051)
3. **Undeclared means instance.** A collector without a scope is never available to orgs. (FR-006 to FR-008)
4. **Redact before storing, fail closed.** The archive writer accepts only the redactor's output type, so raw bytes do not compile. (FR-022, FR-023)
5. **Check the address when connecting**, on every hop. (FR-016)
6. **Attribution comes from an unexported type**, never from a log key or text. (FR-020, FR-039)
7. **The token leaves the request first**, before tracing, metrics and logging. (FR-021)
8. **Conditional updates only.** State changes name the expected state; counters never rewrite the row. (FR-027, FR-030, FR-042)
9. **Deadlines are enforced locally** on every log line. (FR-040)
10. **Permissions are checked again** when a delayed step runs and when a link is revealed. (FR-037, FR-044)

## Delivery

Backend and frontend PRs are separate. The toggle stays off until PR 9 is merged, so each PR can be released alone.

| PR | Side | Content | Stories |
|---|---|---|---|
| 1 | Backend | Fixes from research R5; stop logging KV values | base |
| 2 | Backend | Toggle, settings, migration, SQL store, legacy store, owner check, roles, collector scopes, expiry and pending limit | US1, US2 |
| 3 | Backend | `redact` and its use for all files, `manifest.json` | US1, US3, US4 |
| 4 | Backend | Log attribution, buffer, `server-logs`, coverage measurement | US4 |
| 5 | Backend | Recorder, data source probe, external plugin capture channel, address policy, `connectivity` | US3 |
| 6 | Backend | File access, share links, token middleware, rate limits | US5, US6 |
| 7 | Backend | Recipes, publishers, level changes, scheduler | US7, US8 |
| 8 | Frontend | Navigation, bundle list and creation, viewer, cURL | US1, US2, US3, US5 |
| 9 | Frontend | Sharing, shared page, recipes, publishers, e2e | US6 to US8 |
| 10 | Docs | User and administrator documentation, upgrade notes | all |

PR 3 must be merged before 5 and 6. PR 4 starts early because the usefulness of org-scoped excerpts depends on its coverage result. Org bundles must not be enabled in any environment before PRs 2 and 3 are both in.

## Test Strategy

| Area | Approach |
|---|---|
| Owner check | Table test over role × `server_admin_only` × `org_bundles_enabled` × owner × every route; new routes must be added or the test fails |
| Isolation | Two-org integration test over all collectors, links, runs and publishers |
| Redaction | Unique values per authentication method and encoding; fuzzing for panics and for secrets at the truncation boundary |
| Address policy | Address-form table, rebinding resolver, redirect chains, proxy cases; a local listener proves nothing connected |
| Recipes | RFC 8785 vectors, altered, duplicate, unknown and expired documents, wrong-scope publishers |
| Time | `testing/synctest` for expiry, deadlines, schedule, restart and 20-minute limit |
| Concurrency | Parallel link creation, bundle creation and step claims on all three databases |
| Logging | Race detector; benchmark of `Log` with the toggle off compared with today; forged `orgId` keys |
| Frontend | Component tests per page, cURL quoting executed in a real shell, navigation parity |

## Risks

| Risk | Mitigation |
|---|---|
| Few log lines carry an org, so excerpts are thin | Measured in PR 4 before UI work; the excerpt states how many lines were withheld |
| Almost all data sources are external plugins, whose health-check traffic and internal logs Grafana cannot see today | A labelled probe from Grafana gives DNS, address, certificate and status for every HTTP data source; the capture channel is ready for an SDK change; the UI and documentation state the limit |
| The change in `pkg/infra/log` affects every log line | Benchmarked; with the toggle off neither buffer nor level snapshot exists |
| Broad key rule hides useful settings | Required by the spec; names and structure stay visible |
| Support key not available | Built-in list ships empty; instance and org publishers cover testing |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Database migration (four tables) although `migrations.go` calls it a last resort | Revocation, limits and once-only scheduling need unique constraints and conditional updates | `kv_store` has no conditional update and logs values; App Platform storage does not suit large archives and anonymous lookup. **A human must approve the migration and regenerate the golden file deliberately** |
| Toggle `supportCenter` without a dot, read once at startup | Name fixed by the approved PRD; role grants are declared at startup | A runtime change could leave org admins with permissions while the old, permission-only handlers are active |
| Two bundle stores for a time | Existing bundles and links must keep working, and the toggle-off path must not change | Copying old bundles would need a data migration of large, unredacted archives. The old store can be removed at GA, 72 hours after the last old bundle |
| New recorder beside `harcapture` | Credentials must never be retained unredacted | `harcapture` is deliberately verbatim and covers queries, not health checks |
| Probe request in addition to the health check | Only three plugins run in-process, so most checks leave no visible exchange | Reporting only the health message would not show DNS, certificate or status, which US3 needs |
