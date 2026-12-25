# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Org admins get self-service support bundles limited to their org, with a connectivity check, a server log excerpt, time-limited share links, a browser viewer and signed diagnostic recipes. Server admins keep instance-wide bundles.

The work extends the existing `supportbundles` service. Bundle metadata moves from the key/value store to SQL tables, every access goes through one org-aware check, and every file is redacted before it is archived. Three shared packages gain general-purpose capabilities: run-time log levels and capture (`pkg/infra/log`), bounded and masked HTTP recording (`harcapture`), and token masking in request logs and traces. Replicas coordinate through the database only. Everything is behind the `supportCenter` toggle; the current code path stays in place while it is off.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript and React, Node version per `.nvmrc`

**Primary Dependencies**: Existing only. Backend: Wire, xorm through `db.DB`, `errutil`, `filippo.io/age`, `chromedp/cdproto/har`, `golang.org/x/time/rate`, `hashicorp/golang-lru/v2`, standard `crypto/ed25519` and `encoding/json/jsontext`. Frontend: `@grafana/ui`, `@grafana/runtime`, RTK Query, `@grafana/i18n`.

**Storage**: Grafana database (SQLite, MySQL, PostgreSQL): seven new tables. The existing `kv_store` entries remain readable.

**Testing**: Go `testing` with `synctest` for time-based logic; `TestIntegration*` for the SQL matrix; Jest with React Testing Library; Playwright

**Target Platform**: Grafana server on Linux, macOS and Windows, single-node or several replicas; current browsers

**Project Type**: Web application (Go backend, React frontend, one repository)

**Performance Goals**: Default org bundle in under 1 minute with 20 responsive data sources (SC-001); level changes on all replicas within 15 s; no per-entry logging cost when the toggle is off

**Constraints**: No new external service or dependency; no restart to apply a recipe; per replica at most 3 concurrent builds and 32 MiB of buffered log; 64 KiB per recorded body, 20 MiB of recordings, 8 MiB per file and 64 MiB per bundle; connectivity work limited to 2 minutes

**Scale/Scope**: Up to about 140 orgs per instance; 7 user stories, 55 functional requirements, about 7 pages

No NEEDS CLARIFICATION items remain; see [research.md](research.md). Its [open items](research.md#open-items) need people outside this step.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns | Pass | Pass: same service, routes and roles; `orgdelete`, `serverlock` and RTK Query used as elsewhere |
| Keep changes focused | Pass, large scope noted | Pass: see [Complexity Tracking](#complexity-tracking) |
| Tests for new behaviour, `synctest` over sleeps | Pass | Pass: clocks, resolver, polling and random source are injectable |
| Backend and frontend in separate PRs | Pass | Pass: see [Delivery](#delivery) |
| Security: XSS, injection, SSRF, tenant isolation | Pass, central to the feature | Pass: research R2, R6, R7, R12, R16 |
| Metrics follow `instrumentation.md` | Pass | Pass: full names, one bounded label, registered once through the injected registerer |
| Backward compatibility | Pass | Pass: existing API, settings, roles and the collector signature preserved |
| Generated code through make targets | Pass | Pass: `gen-go`, `gen-feature-toggles`, `i18n-extract`, migration golden file |

No violations need an exception.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md             # routes, settings, roles, metrics, audit entries
│   ├── bundle-format.md        # files inside a bundle
│   ├── recipe.md               # signed document and step rules
│   ├── internal-interfaces.md  # collectors, logging, capture, plugin SDK
│   └── ui.md
├── checklists/requirements.md
└── tasks.md                    # created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/supportbundles/
├── interface.go                 # + Scope, ScopedFn, CollectRequest
├── bundleregistry/              # scope handling, fail-safe default
└── supportbundlesimpl/
    ├── service.go, api.go, models.go, service_bundle.go, collectors.go   # changed
    ├── store.go                 # existing KV store: toggle off, and legacy reads
    ├── sqlstore.go              # new tables
    ├── access.go                # the single access decision
    ├── archive.go               # manifest, limits, reading files
    ├── redact/                  # file and recording redactors
    ├── connectivity/            # health checks, probe, endpoint client, address policy
    ├── logexcerpt/              # per-org buffers, attribution
    ├── share.go, share_api.go   # links, public routes, rate limits
    ├── recipe/                  # parsing, verification, publishers, runs, scheduler
    ├── audit.go, metrics.go
    └── cleanup.go

pkg/infra/log/                                   # overrides and capture hook (own module)
pkg/infra/httpclient/harcapture/                 # bounded, redacted mode
pkg/services/pluginsintegration/clientmiddleware/ # CheckHealth capture; orgId on plugin logs
pkg/services/folder/folderimpl/folder.go         # org-scoped collector
pkg/services/sqlstore/migrations/                # support_center_mig.go, golden file
pkg/util/uri_sanitize.go                         # share token masking
pkg/middleware/loggermw/, request_tracing.go, gziper.go; pkg/web/context.go
pkg/api/index.go, dtos/, frontendsettings/       # shared page flag, new frontend settings
pkg/services/contexthandler/model/               # shared page flag
pkg/services/frontend/                           # shared page route in the frontend service
pkg/services/navtree/navtreeimpl/                # new entries
pkg/services/featuremgmt/registry.go             # supportCenter
pkg/server/                                      # Wire, regenerated
conf/defaults.ini, conf/sample.ini

public/app/features/support-bundles/
├── SupportBundles.tsx, SupportBundlesCreate.tsx, state/   # unchanged, toggle off
├── api/                         # RTK Query
├── bundles/                     # list, create, share dialog
├── viewer/                      # files, HAR, summary, cURL
├── recipes/, publishers/
└── shared/                      # signed-out page
public/app/core/navtree/sections/                # admin and help entries
public/app/core/services/echo/init.ts, meticulous.ts   # nothing on shared pages
public/app/routes/routes.tsx, public/app/types/accessControl.ts
packages/grafana-data, grafana-runtime           # config types
packages/grafana-e2e-selectors
e2e-playwright/various-suite/support-center.spec.ts
docs/sources/                                    # configuration, roles, usage, upgrade notes
```

**Structure Decision**: Extend `pkg/services/supportbundles` and `public/app/features/support-bundles`. Redaction, connectivity, log excerpt and recipes are sub-packages because each has its own rules and tests, and none needs the HTTP layer. Changes to shared packages stay generic and know nothing about bundles.

## Design Overview

**Creating a bundle.** The handler resolves scope and checks every collector and endpoint before writing anything. It inserts a `pending` row and starts a build that waits for a free slot. The build runs collectors with panic and time limits, takes the log excerpt last, redacts every file, writes the manifest, then compresses, optionally encrypts and stores. The creator's identity is captured at request time and is used for data source permissions.

**Opening a bundle.** Signed-in routes go through `access.go`. Shared routes hash the token and join link and bundle in one query that also checks revocation, expiry and the sharing setting. Both then use the same archive reader.

**Applying a recipe.** The server verifies the document, checks each step against the user's rights, then inserts the run and its overrides in one transaction. The applying replica updates its levels at once and the others at their next poll. The same poll claims due bundles, ends finished runs and finds abandoned builds.

**Security invariants**, each with a dedicated test:

1. No code path returns a bundle without the access decision or a valid token.
2. No file reaches an archive without redaction; failure drops the file.
3. No user-supplied address is contacted outside the endpoint client.
4. Recipe steps execute only from the canonical bytes whose signature was verified.
5. No token appears in logs, traces, metrics or analytics.
6. Log overrides only add detail and always end.

## Delivery

Backend and frontend ship in separate PRs. The toggle stays off until the release that needs it, so partial work is not reachable.

| # | PR | Stories | Depends on |
|---|---|---|---|
| B1 | Toggle, settings, tables, SQL store with legacy reads, access decision, scoped collectors, roles, cleanup | US1, US2 | none |
| B2 | Redaction of every file, manifest, limits | US1, US3 | B1 |
| B3 | `pkg/infra/log` capture and overrides, plugin log attribution, log excerpt | US3, US6 | B1, B2 |
| B4 | `harcapture` bounded mode, `CheckHealth` capture, connectivity collector, endpoint client | US3 | B2 |
| F1 | Navigation, org and server pages, create form | US1, US2, US3 | B1, B4 |
| B5 | File routes, share links, token masking, shared page | US4, US5 | B2 |
| F2 | Viewer, cURL, share dialog, shared page | US4, US5 | B5, F1 |
| B6 | Recipes, publishers, scheduler | US6, US7 | B3, B4, B5 |
| F3 | Recipes and publishers pages | US6, US7 | B6, F2 |
| D1 | Documentation and upgrade notes | all | alongside each |

- **Do not enable `supportCenter` for org admins before B2, B3 and B4 are merged.** Earlier builds lack masking or org filtering.
- US1 to US3 form the first usable release.
- The plugin SDK change is a separate repository and does not block any PR here.
- Turning the toggle on by default in 13.5 and removing it at GA are separate changes.

## Risks

| Risk | Mitigation |
|---|---|
| Few data sources produce recordings until plugins adopt a new SDK | Status, message and probe results are always reported; raise the SDK change early (research R5) |
| A credential in an unforeseen form escapes masking | Header allow-list, all stored secrets masked in several encodings, canary tests per authentication method, review step before sharing |
| Changes to `pkg/infra/log` affect every log call | No cost when unused; benchmark and race tests; own PR |
| MySQL `max_allowed_packet` below the archive size | Bundle becomes `error` with a clear server log entry; documented. Current bundles have the same limit. |
| Endpoint checks unusable where only the proxy resolves names | Host allow-list, documented (research R7) |
| Proxies in front of Grafana log share links | Documented; links expire and can be revoked |

## Complexity Tracking

No gate is violated. These choices add more than the minimum and are kept for the reason given.

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Two bundle stores while the toggle exists | Toggle off must behave exactly as today, and old bundles must stay available | Moving the old path to SQL changes behaviour with the toggle off and loses bundles during rolling upgrades |
| Per-org log buffers | Org bundles need enough of their own entries | One shared 2,000-line buffer leaves almost nothing per org on large instances |
| Own HTTP client for endpoints | Address rules must hold for each connection, redirect and proxy | The data source client has no address rules and adds Grafana headers |
| Connection probe for data sources | Most plugins run outside the server process | Without it, IP and TLS expiry would be missing for most data sources |
