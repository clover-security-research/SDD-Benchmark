# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Support Center extends the existing support bundle service so that org admins can create, review
and share bundles for their own org, bundles answer "can Grafana reach it?", and support can send
back a signed recipe that raises logging for a limited time.

Technical approach, in one paragraph: the existing Go service in `pkg/services/supportbundles`
gains an org and a scope on every bundle, held in new SQL tables; scope is fixed by which route
tree a request arrives on, and one authorisation function guards every single-bundle operation.
Collectors declare a scope, enforced at request and at build. A connectivity collector runs data
source health checks with a per-check HTTP recorder and probes extra endpoints through a client
that validates the address it actually connects to. Every file passes a redaction pipeline before
it is archived. Share links are random tokens stored only as hashes and carried in the URL
fragment, so they never reach a log. Recipes are Ed25519-signed envelopes verified against
publishers looked up within the applying org plus the instance; logging changes are rows in a
table that every replica polls and layers over its configured levels. The React frontend adds org
pages, a viewer and an anonymous share page with RTK Query. Everything is behind the
`supportCenter` toggle. Decisions and their reasons are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (backend, per `go.mod`); TypeScript with React (frontend), Node v26.13.0 (per `.nvmrc`)

**Primary Dependencies**: Existing only. Backend: Wire DI, `pkg/web` routing, `accesscontrol`, `featuremgmt`, `sqlstore` + migrator, `serverlock`, `grafana-plugin-sdk-go` (`httpclient`, `backend`), `pkg/infra/httpclient/harcapture`, `chromedp/cdproto/har`, `filippo.io/age`, `golang.org/x/time/rate`, `hashicorp/golang-lru/v2`, `golang.org/x/text`, standard-library `crypto/ed25519`, `net/http/httptrace`. Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/data`, `@grafana/i18n`, Redux Toolkit / RTK Query, Emotion. No new module is added.

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL) through `sqlstore`; six new tables created by migrations ([data-model.md](./data-model.md)). Bundles created before the feature stay in `kv_store` and are read through until they expire.

**Testing**: Go `testing` with `testify`, `testing/synctest` for anything time-based (link expiry, override expiry, scheduler, timeouts); `TestIntegration*` for store tests that need the database matrix; `httptest` servers for capture, redaction and destination rules. Frontend: Jest + React Testing Library following the `frontend-testing-strategy` skill; Playwright for the share-page journey.

**Target Platform**: Grafana server on Linux, macOS and Windows; single node with SQLite and HA with a shared database; modern browsers

**Project Type**: Web application inside the Grafana monorepo (Go backend in `pkg/`, React frontend in `public/app/`)

**Performance Goals**: Default org bundle for an org with 25 data sources completes in under 1 minute (SC-001): 10 checks in parallel, 15 s cap each. Share link revocation, deletion and expiry effective on the next request on every replica (SC-008). Logging changes applied and reverted on every replica within 10 s typical, 1 minute bound (SC-011).

**Constraints**: No new external dependency; any replica serves any request (FR-063). Recorded response bodies ≤ 64 KiB; stored bundle ≤ 50 MiB; log ring ≤ 2,000 lines × 4 KiB by default. Backend and frontend ship in separate pull requests. Toggle off means current behaviour, unchanged. Existing `/api/support-bundles` request and response fields keep working (SC-013).

**Scale/Scope**: Instances with hundreds of orgs; up to 100 data sources checked per bundle; 2 bundles in progress per org; 3 links per bundle; 20 steps per recipe. Roughly 25 new HTTP routes, 6 tables, 3 new frontend pages plus a viewer, 1 feature toggle, 14 new settings.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles. The
gates below are therefore taken from the repository's own binding rules in `AGENTS.md` (Principles,
Comments, Human Review Gates, Key Notes). If a constitution is ratified later, this section must be
re-evaluated against it.

| # | Gate (source: `AGENTS.md`) | Before research | After design |
|---|----------------------------|-----------------|--------------|
| 1 | Follow existing patterns in the surrounding code | PASS | PASS: extends `supportbundles`, `bundleregistry`, `harcapture`, the `httpclientprovider` middleware chain, fixed roles, nav tree, migrator, usage stats. Frontend uses RTK Query, hooks, `useStyles2` |
| 2 | Write tests for new functionality; `testing/synctest` over sleeps; frontend testing skill | PASS | PASS: test approach per area listed in Technical Context and in each phase below |
| 3 | Keep changes focused; avoid over-engineering | PASS | PASS with two justified additions, see Complexity Tracking |
| 4 | Separate pull requests for frontend and backend | PASS | PASS: delivery is one backend and one frontend change per user story |
| 5 | Security: prevent XSS, SQL injection, command injection | PASS | PASS: inert-text delivery and rendering (R11); parameterised queries through `sqlstore`; file names matched against a manifest, never used as paths; destination rules for server-side requests (R8); no shell use |
| 6 | Business logic in `pkg/services/<domain>/`, not in API handlers; Wire DI; database through `sqlstore` | PASS | PASS: `make gen-go` after provider changes |
| 7 | Feature toggles defined in `featuremgmt` and generated | PASS | PASS: `supportCenter`, `make gen-feature-toggles` |
| 8 | Migrations in `pkg/services/sqlstore/migrations/`, tested on the database matrix | PASS | PASS |
| 9 | Metrics follow `contribute/backend/instrumentation.md` | PASS | PASS: full names, snake_case, `_total`, one registration, low-cardinality labels (R18) |
| 10 | Comments explain why only; no links in comments | PASS | PASS: carried into implementation |
| 11 | No `git push` without explicit human approval | PASS | PASS: not part of this step; carried into implementation |
| 12 | Config defaults in `conf/defaults.ini` | PASS | PASS: [contracts/configuration.md](./contracts/configuration.md) |

**Result**: no violations. No unresolved NEEDS CLARIFICATION. Six decisions are flagged **REVIEW**
in [research.md](./research.md) (R3 twice, R6, R8, R12, R14); they are recorded choices, not
blockers.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md              # This file
├── research.md          # Phase 0: findings and decisions R1–R19
├── data-model.md        # Phase 1: tables, states, permissions
├── quickstart.md        # Phase 1: how to run and validate each story
├── contracts/
│   ├── http-api.md          # Signed-in API
│   ├── public-share-api.md  # Share page and public API
│   ├── recipe-format.md     # Recipe envelope, payload, verification order
│   ├── bundle-contents.md   # Files inside a bundle
│   └── configuration.md     # Toggle, settings, roles, navigation, telemetry
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
pkg/services/supportbundles/
├── interface.go                      # + CollectorScope, CollectFn, CollectRequest, Bundle org/scope fields
├── bundleregistry/                   # unchanged API; collectors carry Scope
├── supportbundlesimpl/
│   ├── service.go                    # settings, startup wiring, cleanup loop (fixed), scheduler tick
│   ├── service_bundle.go             # scope filter at build, manifest, redaction pipeline, size limit
│   ├── api.go                        # legacy routes + entitlement enforcement
│   ├── api_org.go                    # /api/support/... and /api/admin/support/... route trees
│   ├── api_public.go                 # /support/share and /api/public/support/share...
│   ├── authz.go                      # instance entitlement, authorizeBundle
│   ├── models.go                     # actions, fixed roles, grants
│   ├── store.go                      # existing kv_store store (legacy read-through)
│   ├── store_sql.go                  # bundles, chunks
│   ├── collectors.go                 # basic, settings, plugins (org-aware CollectFn)
│   ├── serverlog_collector.go
│   ├── audit.go, metrics.go, usagestats.go
│   └── *_test.go
├── connectivity/                     # collector, health-check runner, extra-endpoint client,
│   │                                 # destination rules, summary
│   └── *_test.go
├── redact/                           # exchange-record, known-value and text passes
├── sharelinks/                       # token, store, rate limiter
├── publishers/                       # built-in, instance (config), org store, name skeleton
├── recipes/                          # envelope, strict decode, verify, runs store, scheduler
│   └── builtin_publishers.go
├── logoverrides/                     # table store, 10 s poller, startup reset
└── supportbundlestest/

pkg/infra/log/
├── log.go                            # + level overrides layered over configured filters
└── ringbuffer.go                     # recent-lines sink

pkg/infra/httpclient/
├── harcapture/harcapture.go          # + phase timings, resolved address, certificates, body cap
└── httpclientprovider/
    └── capture_middleware.go         # transport-nearest recorder, inert without a buffer

pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go   # CheckHealth pass-through
pkg/services/sqlstore/migrations/supportbundles/                               # six tables
pkg/services/sqlstore/migrations/migrations.go                                 # register them
pkg/services/featuremgmt/registry.go                                           # supportCenter
pkg/services/navtree/navtreeimpl/{navtree.go,admin.go}                         # Support entries
pkg/services/org/orgimpl/store.go                                              # delete org rows
pkg/services/folder/folderimpl/folder.go                                       # org-aware folder stats collector
pkg/api/{frontendsettings/frontendsettings.go,dtos/frontend_settings.go}       # supportCenter settings
conf/{defaults.ini,sample.ini}

public/app/features/support-bundles/
├── SupportBundles.tsx, SupportBundlesCreate.tsx      # existing; org/scope columns, relabel
├── state/                                            # existing slice, kept for the two pages above
├── api/supportApi.ts                                 # RTK Query: bundles, links, publishers, recipes, share
├── org/
│   ├── SupportPage.tsx                               # tabs: Bundles, Recipes, Trusted publishers
│   ├── BundleList.tsx, CreateBundleForm.tsx, ShareLinksModal.tsx
│   ├── RecipesTab.tsx, RecipeReview.tsx, RecipeRunCard.tsx
│   └── PublishersTab.tsx
├── viewer/
│   ├── BundleViewerPage.tsx, FileList.tsx, TextFileView.tsx
│   ├── ExchangeRecordView.tsx, ConnectivitySummaryTable.tsx
│   └── curl.ts                                       # Copy as cURL with placeholders
├── share/SharePage.tsx                               # anonymous; reuses viewer/
└── **/*.test.tsx

public/app/routes/routes.tsx                          # /support, /support/bundles/:uid, /support/share
public/app/core/navtree/sections/                     # Support entries
public/app/types/{supportBundles.ts,accessControl.ts}
packages/grafana-data/src/types/config.ts, packages/grafana-runtime/src/config.ts
public/locales/en-US/grafana.json                     # via make i18n-extract
e2e-playwright/                                       # share-page journey

docs/sources/troubleshooting/                         # Support Center pages
docs/sources/setup-grafana/configure-grafana/         # new settings
docs/sources/administration/roles-and-permissions/access-control/   # new action and role
```

**Structure Decision**: Extend the existing support bundle service and frontend feature folder in
place. New backend concerns (connectivity, redaction, share links, publishers, recipes, log
overrides) are sub-packages of `pkg/services/supportbundles/` so each can be tested alone and the
existing `supportbundlesimpl` stays the single place that registers routes and roles. Two small
additions go into shared infrastructure because they cannot live elsewhere: the log ring and level
overrides in `pkg/infra/log` (its own Go module), and the recorder in
`pkg/infra/httpclient`. Docs follow `docs/AGENTS.md`.

## Design overview

Detail is in the Phase 1 documents; this section says how the parts fit.

**Request path for a bundle**

```text
route tree (org | instance) ─▶ place + entitlement middleware ─▶ handler
   ─▶ service.create(place, requester, request)
        validate collectors against scope · validate data sources and endpoints · check org limit
        insert support_bundle(pending, org, scope)
   ─▶ background build
        collectors filtered again from the stored row ─▶ CollectFn / Fn
        every file ─▶ redact ─▶ manifest ─▶ tar.gz ─▶ (age) ─▶ size check ─▶ chunks ─▶ complete
```

**Security-relevant invariants** (each has a named test in its phase)

1. Scope and org are never read from a request body or query.
2. `authorizeBundle` is the only way a handler obtains a bundle by UID; its refusals are
   indistinguishable from "not found".
3. The legacy routes enforce instance entitlement whenever org Admins were granted the roles at
   startup, whatever the toggle says later.
4. An org bundle's build can only run collectors with `Scope == org` and a `CollectFn`, plus the
   allowlisted always-included ones.
5. No file reaches the archive without passing `redact`.
6. The extra-endpoint client connects only to an address it has checked, on every hop.
7. A share token exists in full only in the create response and in the holder's URL fragment and
   request header; the server stores a hash and logs neither.
8. A link's `expires_at` is written once.
9. `apply` verifies the envelope it is given; no state from `verify` is consulted.
10. Publisher lookup is limited to built-in, instance and the applying org.
11. A logging step needs an instance-trusted publisher and an applier allowed to change instance
    logging; overrides can only raise verbosity and always end by themselves.
12. File content is delivered as `text/plain` with `nosniff` and a sandbox policy, and rendered
    only as text.

## Delivery phases

Each phase is one backend change and, where there is UI, one frontend change. All are behind
`supportCenter`. A phase is shippable alone and matches the spec's independent test for its story.

| Phase | Story | Backend | Frontend | Requirements |
|-------|-------|---------|----------|--------------|
| A. Foundation | (enables all) | Toggle; settings; migrations; SQL store with `kv_store` read-through; `Scope`/`CollectFn` on collectors; redaction pipeline skeleton (text pass); cleanup loop and timeout-write fixes; stale-pending sweep; metrics and usage-stat hooks | Toggle and settings types | FR-002, FR-010, FR-011, FR-025, FR-061 to FR-063, FR-065 |
| B. Org bundles | US1 (P1) | Route trees and entitlement; `authorizeBundle`; grants; org-aware plugin and folder collectors; scope enforcement at request and build; org limits; audit lines; nav entries; org deletion | `/support` Bundles tab, create form with scoped picker, list columns; instance page relabel and org/scope columns | FR-001 to FR-009, FR-057 to FR-059, FR-064 |
| C. Connectivity | US2 (P2) | Recorder extensions and transport-nearest middleware; health-check runner; exchange-record and known-value redaction; extra-endpoint client and destination rules; summary | Data source and endpoint inputs on the create form | FR-012 to FR-022 |
| D. Viewer | US3 (P3) | Manifest; file endpoint with inert delivery; encrypted-bundle handling | Viewer page, exchange-record view, summary table, Copy as cURL | FR-017, FR-026 to FR-029 |
| E. Share links | US4 (P4) | Token, store, limits; public routes, headers, rate limiter; retention hold | Share dialog with pre-share notice, link list, revoke; anonymous share page | FR-024, FR-030 to FR-039, FR-060 |
| F. Server log | US5 (P5) | Log ring; `serverlog` collector; operator setting; log-line redaction patterns | Note on the org page | FR-008, FR-023, FR-025 |
| G. Recipes | US6 (P6) | Envelope and verification; built-in and instance publishers; log level overrides and poller; runs, scheduler and due-time re-checks; stop | Recipes tab, review, status card with countdown, Stop now, Share action | FR-040 to FR-050, FR-051, FR-054 |
| H. Org publishers | US7 (P7) | Org publisher store and validation; scoped lookup; publishers role | Trusted publishers tab | FR-052, FR-053, FR-055, FR-056 |
| I. Docs and preview | (rollout) | Flip toggle default and stage for 13.5; upgrade notes | Documentation pages | FR-061 |

Order rationale: A and B draw the tenant boundary before anything sensitive is added to a bundle;
C and D decide and expose what a bundle holds before E makes it reachable without sign-in; F adds
instance-wide content only after access rules exist; G and H change the running server and come
last, as in the spec.

## Test strategy

| Area | What must be proven | How |
|------|---------------------|-----|
| Tenant isolation | SC-005, SC-007: every single-bundle, link, publisher and run route refuses another org identically to "not found"; scope cannot be claimed | Table-driven handler tests over all routes × {own org, other org, instance bundle, unknown UID}; store integration tests |
| Entitlement | Legacy routes with org-Admin grants and toggle off at runtime still refuse org admins | Handler tests with the startup flag set |
| Collectors | Instance-scoped or untagged collector never runs for an org bundle, from page, API or recipe | Service tests with a fake registry |
| Redaction | SC-006 across basic, bearer, API-key header, secret custom header, SigV4, URL user info, secret query and body fields, cookies; on every hop | Golden tests per authentication method against `httptest` servers; a canary secret must not appear anywhere in the archive |
| Capture isolation | FR-015 | Concurrent requests on the same client with and without a buffer in the context |
| Destination rules | SC-009: loopback, link-local, metadata address, own interfaces, IPv4-mapped forms, redirect to denied, rebinding resolver, allow and deny settings, private ranges on/off | Unit tests with an injected resolver and dialer; the denied server asserts it received no connection |
| Share links | Shown once; hash only; expiry fixed; revoke and delete immediate; identical 404s; rate limit; headers; retention hold; switch-off | Handler and store tests with `synctest`; a test that scans captured log output for the token |
| Viewer | Inert delivery headers; name must be in manifest; encrypted has no viewer | Handler tests; RTL tests that markup in a body renders as text |
| Recipes | SC-012: tampered, expired, unknown publisher, unknown step or field, each limit, logging from org publisher, logging by org admin without the setting, instance collector in an org, duplicate active; `apply` re-verifies | Table-driven verification tests with generated keys |
| Logging overrides | SC-011: applied, most-verbose wins, ends on time, Stop now, startup reset, toggle off; no dependence on the applying replica | `synctest` with two poller instances over one store |
| Delayed steps | FR-047: cancelled when the toggle, org bundles or the applier's permission is gone | Scheduler tests with `synctest` |
| Publishers | Same key in two orgs; invisible across orgs; imitation and instance-key refusals | Store integration and validation tests |
| Compatibility | SC-013: existing create, list, download, delete as server admin unchanged; toggle off unchanged | Existing tests kept green; a toggle-off suite |
| Frontend | Scoped picker, list columns, share-once dialog, review text, countdown, publisher types shown | RTL per the `frontend-testing-strategy` skill; one Playwright journey for the share page |

## Risks and open inputs

| Item | Impact | Handling |
|------|--------|----------|
| Built-in Grafana Labs Support key not available to planning (R12) | Built-in publisher list empty until supplied | Needed before public preview; tests use generated keys |
| Exchange records only for in-process data sources (R6) | Summary without wire detail for externally-run plugins | Stated in the summary and docs; SDK follow-up |
| Custom-role holders lose instance-wide access unless entitled (R3) | Behaviour change for a small group when the feature is on | Upgrade notes; operators can use `server_admin_only` |
| `server_admin_only = false` gives org Admins all bundles (R3) | Cross-org visibility where the operator already chose it | Follows FR-004; documented on the setting |
| Outbound proxy resolves names itself (R8) | Address pinning not possible through a proxy | Pre-resolution check per hop; documented |
| Restart of any replica ends active logging steps (R14) | Debug sessions can end early in rolling restarts | Shown on the status card; re-apply |
| Role grants and the log ring follow the toggle value at startup (R4, R9) | Changing the toggle needs a restart to take full effect | Documented; request-time checks still hide the feature at once |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two design choices add more structure than the simplest option and are
recorded here so reviewers can weigh them against gate 3 (keep changes focused):

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|--------------------------------------|
| Six new SQL tables with chunked archive storage | Org ownership, link limits and counters, one-active-run and HA step claiming need indexes and atomic updates; bundles above 25 MB must be storable on all three databases | Keeping everything as JSON in `kv_store` has no indexes or atomic counters, reads every archive to list, and cannot reliably hold large bundles |
| Two store implementations during the toggle period (`kv_store` and SQL) | Toggle off must leave current behaviour and data untouched, and earlier bundles must stay reachable as instance-wide | A startup data migration would change storage with the toggle off and lose bundles on downgrade; the `kv_store` path is deleted at GA |
