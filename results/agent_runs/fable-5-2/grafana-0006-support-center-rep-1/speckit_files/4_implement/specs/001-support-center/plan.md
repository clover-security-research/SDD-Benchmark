# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Support Center extends the existing support bundle service (`pkg/services/supportbundles`) so that org admins can build org-scoped bundles, every bundle carries a server log excerpt and a connectivity check, a bundle can be shared through a revocable unauthenticated link, and a signed diagnostic recipe can raise log levels for a bounded time and schedule a bundle. Everything is behind the `supportCenter` feature toggle.

Technical approach, in one paragraph: bundle metadata and the new entities move from the key-value store into SQL tables so that org filtering, token lookup, counters and high-availability coordination are done by the database; every bundle-addressed operation goes through one authorisation function that combines the action permission with the bundle's scope and org; collectors declare a scope and org-scope collectors receive the org as a typed argument; recorded exchanges are redacted when they are captured, before they are held anywhere; additional endpoints are fetched by a dedicated client whose dialer checks the address it is about to connect to; share tokens are stored as hashes and travel in the URL fragment and a request header, never in a path; recipes are Ed25519-signed envelopes verified in full on every submit; log-level overrides are rows with an expiry that each replica reconciles and also guards with a local timer.

The decisions behind this are in [research.md](./research.md). Entities are in [data-model.md](./data-model.md). Interfaces are in [contracts/](./contracts/). Validation scenarios are in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Go 1.27.4 (backend, `go.mod`); TypeScript with React (frontend), Node 26.13.0 (`.nvmrc`)

**Primary Dependencies**: Backend: existing Grafana services only (Wire DI, `accesscontrol`, `sqlstore`/`migrator`, `featuremgmt`, `pluginsintegration` client and plugin context, `datasources`, `pkg/infra/log`, `pkg/infra/httpclient/harcapture`, `serverlock`, `usagestats`), `filippo.io/age` (already used for bundle encryption), `golang.org/x/time/rate` (already in `go.mod`), Go standard library `crypto/ed25519`, `net/http/httptrace`. Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, RTK Query, Emotion via `useStyles2`. No new third-party dependency in either half.

**Storage**: Grafana SQL database (SQLite, MySQL, PostgreSQL) through `sqlstore`; six new tables added by migrations in `pkg/services/sqlstore/migrations/`. Bundles created before the upgrade stay in `kv_store` and are read through a legacy reader until they expire.

**Testing**: Go `testing` with testify; `testing/synctest` for anything timed (link expiry, override expiry, recipe delay, rate limiter); `TestIntegration*` for the SQL stores so they run on the database matrix; API tests under `pkg/tests/api/`. Frontend: Jest with React Testing Library following the `frontend-testing-strategy` skill; Playwright for the share page and the org/instance pages.

**Target Platform**: Grafana server on Linux, macOS and Windows; single node with embedded SQLite and high-availability installations sharing one database. Browser UI.

**Project Type**: Web application inside the Grafana monorepo: Go backend under `pkg/`, React frontend under `public/app/`.

**Performance Goals**: SC-001: default org bundle for 20 data sources finished in under 1 minute (health checks run 5 at a time, 30 s cap each). SC-004: share page shows the file list and a connectivity record within 30 s. SC-005: a logger is back at its configured level within 1 minute of the stated end (local timer fires at the expiry; other replicas pick up a stop within 10 s).

**Constraints**: No new external dependency (FR-046). With the toggle off, behaviour is as before and no new route exists (FR-043). Existing `POST/GET/DELETE /api/support-bundles` keep working for server admins (FR-006, SC-011). Frontend and backend ship in separate pull requests (AGENTS.md). In-memory log buffer bounded to 2,000 lines of at most 8 KB each by default. Response bodies capped at 64 KB per exchange.

**Scale/Scope**: Multi-org instances with hundreds of orgs. Defaults: 1 concurrent build per org, 3 per instance, 3 active links per bundle, 10 additional endpoints per bundle, 20 org publishers per org, recipes of at most 64 KB and 20 steps. Roughly 6 new tables, 25 API routes, 3 frontend pages plus the public share page.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so it imposes no gates. The gates below are taken from the repository's binding guidance in `AGENTS.md` and the documents it points to, which is the nearest thing to a constitution this repository has. Ratifying a constitution is a separate step (`/speckit-constitution`) and was not done here.

| Gate | Source | Pre-design | Post-design |
|------|--------|-----------|-------------|
| Follow existing patterns in surrounding code | AGENTS.md, Principles | PASS: extends `supportbundles`, Wire, `routing.RouteRegister`, `ac.Middleware`, migrator tables | PASS |
| Tests for new functionality; `testing/synctest` over sleeps; frontend testing skill | AGENTS.md, Principles | PASS: test approach in Technical Context | PASS: every contract has a named test suite in quickstart.md |
| Keep changes focused, avoid over-engineering | AGENTS.md, Principles | PASS with two justified items, see Complexity Tracking | PASS |
| Separate PRs for frontend and backend | AGENTS.md, Principles | PASS: delivery sequence below | PASS |
| Security: prevent XSS, SQL injection, command injection | AGENTS.md, Principles | PASS: bundle content only as text nodes; parameterised queries through `sqlstore`; no shell-out | PASS: see "Security design" below |
| Business logic in `pkg/services/<domain>/`, not in API handlers | AGENTS.md, Architecture | PASS | PASS: handlers bind, authorise, call service |
| Wire, feature toggle and i18n code generation | AGENTS.md, Key Notes | PASS: `make gen-go`, `make gen-feature-toggles`, `make i18n-extract` are plan steps | PASS |
| Metrics follow `contribute/backend/instrumentation.md` | AGENTS.md, Key Notes | PASS: injected `prometheus.Registerer`, `promauto.With(reg)`, bounded labels | PASS: two metrics, labels `scope` only |
| Integration tests named `TestIntegration*` | AGENTS.md, Key Notes | PASS | PASS |
| Comments explain why, no links | AGENTS.md, Comments | PASS | PASS |
| No `git push` without human approval | AGENTS.md, Human Review Gates | PASS: this step writes files only | PASS |

No gate fails. No unresolved NEEDS CLARIFICATION remains; items that need a human answer before or during implementation are listed under "Open items" and none blocks the design.

## Security design

The spec makes four properties requirements. This is how the design holds each one, so that a reviewer can check the code against it.

**1. An org never sees another org's data (FR-003, FR-004, FR-011, FR-012, FR-037)**

- One function, `authorizeBundle(requester, bundle)`, decides access to an existing bundle and is called by every handler that takes a bundle UID, by the share-link handlers and by the recipe runner. It returns "not found" for any refusal. Route middleware checks only the action permission; it is never the whole check.
- Scope and org are never read from a request. The org surface always uses the session's current org; the instance surface requires `canAccessInstance(requester)`. Create requests are decoded with unknown fields rejected, so a `scope` or `orgId` field is an error, not a silently ignored hint.
- Store methods for the org surface take the org as an argument and put it in the `WHERE` clause. There is no store method that fetches an org-scoped bundle by UID alone for an org caller.
- Org-scope collectors implement a function that receives the org ID as a parameter and run with an identity that has permissions in that org only. A collector registered as org-scope without that function is treated as instance-scope. Scope is checked when the bundle is created and again when it is built.
- Publisher lookup takes the surface (instance, or org N) as an argument and reads only built-in keys, configured keys and, on an org surface, that org's rows.

**2. Credentials never leave the server inside a bundle (FR-017, FR-021, FR-022, FR-033)**

- Redaction happens in the capture middleware before an exchange is appended to the buffer. The existing `harcapture.Buffer` records verbatim and says so in its package comment; the Support Center path does not use `AddEntry` without a redactor.
- Redaction is by name (header and query parameter deny list and pattern), by value (every decrypted secret of the data source, its basic-auth password, and their base64 and URL-encoded forms, replaced wherever they occur including bodies), and by shape (authorisation values, bearer tokens, key and secret assignments, credentials in addresses).
- The capture header that asks out-of-process plugins to record their own traffic is not sent for health checks, because that recording would be outside this redaction.
- A file whose redaction fails is left out and listed in the manifest as omitted.
- Share tokens are never in a URL path or query, so the request logger, tracing and access logs cannot record them.

**3. Server-initiated requests cannot be turned against the server's network identity (FR-019, FR-019a)**

- Additional endpoints use their own `http.Client` with no proxy, no cookie jar and no credentials. The policy check is in `net.Dialer.Control`, so it sees the address being connected to, after name resolution, on the first request and on every redirect hop. A name that resolves differently between validation and connection is judged on the connection.
- Always denied: loopback, link-local, unspecified, multicast, the known metadata addresses outside link-local, and IPv4-mapped or NAT64 forms of any of those. Operators add deny entries or an allow list; `[security] data_source_proxy_whitelist` is honoured when set.
- A blocked target produces one fixed summary row with no status, address, latency or body.

**4. A share link is a bounded, revocable capability (FR-026 to FR-033)**

- 32 random bytes from `crypto/rand`; only the SHA-256 is stored. Expiry is fixed at creation and never updated. Every request reads the link and its bundle from the database, so revocation and deletion are immediate on every replica.
- The public handlers accept a token and nothing else: no session is created, no identity is attached, and they can reach only the file list, a listed file and the archive of the link's bundle.
- Invalid, expired, revoked and deleted all return the same 404 body. Requests are rate limited per client address before the token is looked up.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md          # Authenticated and public HTTP routes
│   ├── bundle-format.md     # Archive layout, manifest, connectivity record, redaction markers
│   ├── recipe-format.md     # Signed recipe envelope, payload and verification order
│   ├── collector-api.md     # Go interface for collectors (scope, org function)
│   ├── rbac.md              # Actions, fixed roles, grants, access predicate
│   └── configuration.md     # Settings, feature toggle, metrics, logs, usage stats
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/
├── services/
│   ├── supportbundles/
│   │   ├── interface.go                    # CHANGE: Collector.Scope, OrgFn, Bundle scope/org fields
│   │   ├── bundleregistry/service.go       # CHANGE: scope defaulting, lookup by scope
│   │   ├── supportbundlesimpl/
│   │   │   ├── service.go                  # CHANGE: settings, wiring, cleanup loop, build limits
│   │   │   ├── service_bundle.go           # CHANGE: scope check at build, redaction pass, manifest
│   │   │   ├── api.go                      # CHANGE: legacy routes go through authorizeBundle
│   │   │   ├── api_center.go               # NEW: /api/support-center routes (org, instance, bundle sub-resources)
│   │   │   ├── api_share.go                # NEW: public share routes, headers, rate limit
│   │   │   ├── authz.go                    # NEW: canAccessInstance, authorizeBundle
│   │   │   ├── models.go                   # CHANGE: new actions, roles, grant rules
│   │   │   ├── store.go                    # KEEP: kv store, used when the toggle is off and as legacy reader
│   │   │   ├── sqlstore.go                 # NEW: support_bundle / support_bundle_data access
│   │   │   ├── archive.go                  # NEW: list and read files of a stored archive by manifest name
│   │   │   ├── collectors.go               # CHANGE: basic collector scope; register new collectors
│   │   │   ├── metrics.go                  # NEW: build duration, share downloads
│   │   │   └── *_test.go
│   │   ├── connectivity/                   # NEW
│   │   │   ├── collector.go                # data source health checks + additional endpoints, summary
│   │   │   ├── recorder.go                 # redacting capture middleware, httptrace timings, cert chain
│   │   │   ├── egress.go                   # destination policy, dialer control, redirect policy
│   │   │   └── *_test.go
│   │   ├── redact/                         # NEW
│   │   │   ├── exchange.go                 # header, cookie, query, URL, body redaction for exchanges
│   │   │   ├── scan.go                     # credential-shaped value scan for logs and bodies
│   │   │   └── *_test.go
│   │   ├── serverlog/                      # NEW
│   │   │   ├── collector.go                # excerpt from the log buffer, org filter
│   │   │   └── *_test.go
│   │   ├── sharelinks/                     # NEW
│   │   │   ├── service.go                  # create, list, revoke, resolve token, count download
│   │   │   ├── store.go
│   │   │   ├── ratelimit.go                # per-address token bucket, bounded map
│   │   │   └── *_test.go
│   │   └── recipes/                        # NEW
│   │       ├── document.go                 # envelope and payload types, strict decode, limits
│   │       ├── verify.go                   # signature, expiry, trust scope, step validation, describe
│   │       ├── publishers.go               # built-in, configured, org-added; name imitation check
│   │       ├── runner.go                   # apply, stop, due bundle steps, override reconciliation
│   │       ├── store.go
│   │       └── *_test.go
│   ├── sqlstore/migrations/
│   │   ├── support_center_mig.go           # NEW: six tables
│   │   └── migrations.go                   # CHANGE: register
│   ├── featuremgmt/registry.go             # CHANGE: supportCenter toggle (+ generated files)
│   ├── navtree/navtreeimpl/
│   │   ├── admin.go                        # CHANGE: Administration → Support, Server admin → Support
│   │   └── navtree.go                      # CHANGE: hide the Help → Support bundles entry when the toggle is on
│   └── pluginsintegration/clientmiddleware/
│       └── http_capture_middleware.go      # CHANGE: CheckHealth capture when a redacting recorder is in context
├── infra/
│   ├── log/
│   │   ├── ringbuffer.go                   # NEW: bounded in-memory handler with org attribution
│   │   ├── overrides.go                    # NEW: temporary per-logger level, restore from configuration
│   │   └── log.go                          # CHANGE: install buffer, re-apply overrides on initialize
│   └── httpclient/harcapture/harcapture.go # CHANGE: entry transform hook and body cap (verbatim path unchanged)
├── api/
│   ├── api.go                              # CHANGE: unauthenticated share page route, when the toggle is on
│   ├── dtos/frontend_settings.go           # CHANGE: supportCenter settings block
│   └── frontendsettings/frontendsettings.go
├── setting/                                # CHANGE: none required; settings read in the service as today
├── server/                                 # CHANGE: wire_gen.go regenerated by make gen-go
└── tests/api/supportbundles/               # NEW: API-level isolation, share and recipe tests

conf/
├── defaults.ini                            # CHANGE: [support_bundles] additions
└── sample.ini                              # CHANGE: same, commented

public/app/
├── features/
│   ├── support-bundles/                    # KEEP: legacy pages, used when the toggle is off
│   └── support-center/                     # NEW
│       ├── api/supportCenterApi.ts         # RTK Query endpoints
│       ├── OrgSupportPage.tsx              # tabs: Bundles, Recipes, Trusted publishers
│       ├── InstanceSupportPage.tsx         # tabs: Bundles, Recipes
│       ├── SharePage.tsx                   # public, token from the fragment
│       ├── bundles/                        # BundleList, NewBundleForm, ShareLinks, ShareLinkCreated
│       ├── viewer/                         # BundleViewer, FileList, TextFile, ExchangeList, ExchangeDetail,
│       │                                   # ConnectivitySummaryTable, copyAsCurl.ts
│       ├── recipes/                        # RecipeInput, RecipePreview, RecipeRunCard
│       ├── publishers/                     # PublisherList, AddPublisherForm
│       └── **/*.test.tsx
├── routes/routes.tsx                       # CHANGE: support center routes; legacy paths redirect when the toggle is on
├── core/utils/navBarItem-translations.ts   # CHANGE: nav titles
├── types/supportBundles.ts                 # CHANGE: scope, org, size, share status, collector scope
└── locales/en-US/grafana.json              # CHANGE: via make i18n-extract

docs/sources/
├── troubleshooting/                        # CHANGE: support center page (bundles, sharing, recipes)
├── setup-grafana/configure-grafana/        # CHANGE: [support_bundles] settings, feature toggle list
└── administration/roles-and-permissions/access-control/  # CHANGE: new actions and role

e2e-playwright/                             # NEW: support-center suite
```

**Structure Decision**: The feature stays inside the existing support bundle domain. Backend code lives in `pkg/services/supportbundles/` with five new sub-packages (`connectivity`, `redact`, `serverlog`, `sharelinks`, `recipes`), each of which can be tested on its own, plus two small additions to `pkg/infra/log` because only that package can install a handler and change a logger's level. The frontend gets a new feature folder, `public/app/features/support-center/`, using RTK Query as the repository asks for new code; the existing `support-bundles` folder stays untouched so that the toggle-off behaviour cannot regress. Code ownership follows `.github/CODEOWNERS` (`@grafana/identity-access-team` owns both existing paths); the new frontend folder needs an entry there.

## Delivery sequence

Backend and frontend go in separate pull requests. Each backend step is safe to merge with the toggle off.

1. **Backend foundation**: feature toggle, settings, migrations, SQL store, collector scope, `authz.go`, legacy routes through `authorizeBundle`, org and instance routes, build limits, manifest, logs, metrics and usage stats. Covers Story 1 server-side.
2. **Backend content**: log buffer and excerpt collector, `redact`, `connectivity` with the egress policy, file list and file content routes. Covers Story 2 server-side.
3. **Backend sharing**: `sharelinks`, public routes, rate limit, retention rule. Covers Story 3 server-side.
4. **Backend recipes**: log-level overrides, `recipes` (verify, apply, stop, runner), configured publishers, then org publishers. Covers Stories 4 and 5 server-side.
5. **Frontend**, in the same story order, each after its backend step: org and instance pages and navigation; new-bundle form with endpoints and the viewer; share dialog and public share page; recipes tab and run card; trusted publishers tab.
6. **Documentation and RBAC reference pages**, then promotion of the toggle to public preview.

## Open items

None of these blocks the design; each has a default taken here and recorded in research.md.

- **PRD not in the repository.** The spec refers to PRD §7.3 for collector classification. The PRD text is not available, so classification follows FR-010's default: `basic`, `server-log` and `connectivity` are usable in org bundles and every existing collector is instance-scope (research R4). The PRD owners should confirm or name further collectors to convert.
- **Built-in publisher key.** The Grafana Labs Support public key has to be supplied by its owner. The plan embeds a list that is empty until then; no key whose private half is in any repository may be embedded (research R13).
- **Seven spec decisions that differ from the PRD** are still marked in the spec as needing confirmation. The plan implements the spec as written.
- **Share link on the recipe status card.** FR-026 (secret shown once, not recoverable) and FR-039 (link shown on the status card) cannot both hold if the link is minted when the bundle is built. The plan mints it when a user with the share permission presses **Reveal link** on the card (research R15).
- **`org_bundles_enabled = false` together with `server_admin_only = false`.** FR-008 and FR-002 pull in different directions for this combination; the plan keeps today's instance access for org admins there (research R16).
- **Enterprise collectors** are registered outside this repository and become instance-scope by default; the Enterprise repository needs no change for correctness.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two choices add more structure than the smallest possible change, and are recorded here so that the reason is on file.

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| SQL tables for bundles instead of extending the `kv_store` JSON | Org-filtered lists without loading every archive, token-hash lookup, atomic download counters, conditional state changes that work across replicas | `kv_store` has no query by org or by hash and `GetAll` reads every archive on each list; with every org admin creating bundles that becomes both slow and a place where an org filter applied in memory is the only isolation |
| Two API surfaces (org and instance) instead of one endpoint with a scope field | The server decides scope from the route and the session, so no request value can widen it (FR-003) | A `scope` parameter makes isolation depend on validating a caller-supplied value on every code path |
