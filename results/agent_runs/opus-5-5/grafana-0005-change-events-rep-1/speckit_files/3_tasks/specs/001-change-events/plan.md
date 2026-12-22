# Implementation Plan: Change Events (deploy and change markers from CI/CD tools)

**Branch**: `001-change-events` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Org Admins connect GitHub, GitLab, Argo CD or any CI to Grafana once by creating a **change source**. Each delivery to the source's unguessable ingest URL is:
1. authenticated with its format's own mechanism,
2. normalised into a change event,
3. written as an org-wide annotation in the owning org and every "Also post to" org,
4. enriched with commit and PR details from allowed hosts,
5. optionally used to open or close a deploy-time Alertmanager silence.

Changes appear on dashboards through a built-in "Changes" annotation query, in a Changes drawer next to the time picker (dashboards and Explore), on the alert rule detail page, and through the existing annotations API.

**Technical approach** (see [research.md](./research.md)):

- **New App Platform app** `apps/changeevents` (`changeevents.grafana.app/v0alpha1`, kind `ChangeSource`) for source management. This gives the UI, the HTTP API, the Terraform provider and auditing one surface. Signing secrets and tokens are stored as secure values.
- **Unauthenticated `ingest` connector subresource**, built like Git Sync's webhook. It authenticates the delivery, maps it and enqueues it to an in-process worker pool. The workers write annotations through the existing `annotations.Repository` and manage silences through `MultiOrgAlertmanager`.
- **Operational state in the existing `kv_store` table**: raw bodies, held deliveries, deploy windows, enrichment cache, inbound index. **No new SQL migrations.**
- **Frontend**: a new `public/app/features/change-events` feature, a `changes` annotation query type in the built-in Grafana datasource, a dashboard-scene overlay drawer, an Explore toolbar button, and an alert rule sidebar panel. Data comes from the generated RTK Query client.
- Everything is behind the `grafana.changeEvents` feature flag (the spec's `changeEvents`, renamed to follow the flag naming convention; R2) and the `[change_events]` settings.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`) for the backend and the `apps/changeevents` module. TypeScript/React with Node pinned in `.nvmrc` for the frontend.

**Primary Dependencies**:
- **Backend**:
  - Grafana App SDK (`simple.NewAppProvider`, `appsdkapiserver`), CUE kinds
  - `pkg/services/annotations`, `pkg/services/ngalert/notifier` (`MultiOrgAlertmanager`)
  - `apps/secret` (secure values + `decrypt.DecryptService`), `pkg/infra/kvstore`
  - `pkg/infra/httpclient`, `pkg/services/authn` (new client), `pkg/services/authz/rbac` (mapper), `pkg/services/accesscontrol` (fixed roles, `SearchUserPermissions`)
  - `pkg/services/provisioning`, `golang.org/x/time/rate`, `golang.org/x/sync/singleflight`
  - OpenFeature (`openfeature.NewDefaultClient()`), Prometheus `promauto.With(reg)`
- **Frontend**:
  - `@grafana/scenes` (dashboard-scene overlays), `@grafana/ui` (`Drawer`, `Stack`, `Box`)
  - `@grafana/api-clients` (generated RTKQ), `@grafana/runtime/internal` OpenFeature hooks
  - `@grafana/i18n`, react-hook-form

**Storage**:

| Data | Store |
|---|---|
| `ChangeSource` | Unified storage (App Platform) |
| Secrets and tokens | Secrets service, as secure values |
| Change events | Existing `annotation` table, via `annotations.Repository` |
| Raw bodies, held deliveries, deploy windows, enrichment cache, inbound index | Existing `kv_store` table |
| Silences | Grafana Alertmanager state (via `MultiOrgAlertmanager`) |

No new SQL tables or migrations.

**Testing**:
- **Go**: `testing` + testify. `testing/synctest` for every time-based rule (5 min skew, 24 h rotation, window extension and 2 h cap, cache TTL). `httptest` for providers. A fake `SilenceStore`. `TestIntegrationChangeEvents*` in `pkg/tests/apis/changeevents` using `apis.NewK8sTestHelper`.
- **Frontend**: Jest + React Testing Library + MSW, following the `frontend-testing-strategy` skill.
- **E2E**: one Playwright spec.

**Target Platform**: The Grafana server (Linux, macOS and Windows builds; SQLite, MySQL and Postgres) and supported browsers. OSS build tag; enterprise provides the real audit backend.

**Project Type**: Web application inside an existing monorepo, with a Go backend (`pkg/`, `apps/`) and a React frontend (`public/app/`, `packages/`).

**Performance Goals**:
- p99 delivery acknowledgement < 150 ms at a sustained 50 deliveries/s per instance (SC-002).
- Event visible within 5 s (SC-002).
- Silence lifted within 5 s of finish/fail (SC-004).
- One provider lookup per commit per 24 h (SC-005).

**Constraints**:

| Constraint | Source |
|---|---|
| Body ≤ 1 MB | FR-014 |
| Default 600 deliveries/min/source, enforced per instance | FR-014, R6 |
| Annotation `data` must stay < 64 KB, because MySQL `TEXT` holds raw bodies only outside the annotation | R9 |
| Tags JSON ≤ `[annotations] tags_length` (≤ 500) | R7 |
| Enrichment timeout 10 s/request, max 20 commits | FR-030 |
| Constant-time comparisons | FR-011 |
| No secrets, headers or bodies in logs or metrics; bounded metric labels | FR-042 |
| No cross-org reads | FR-027 |
| Background writes only into the owning org and the current Also post to orgs | FR-038 |

**Scale/Scope**:
- Up to 100 sources per org by default (FR-007).
- Fan-out up to about 14+ orgs per source (Story 5; capped at 100).
- About 50 deliveries/s per instance.
- Held deliveries capped at 1,000 per deleted source.
- About 25 new Go files across `apps/changeevents` and `pkg/`, and about 30 new or changed frontend files.

All Technical Context unknowns are resolved in [research.md](./research.md). No `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; no project constitution has been ratified. The binding rules for this repository are in `AGENTS.md` and the `contribute/` guides, so they serve as the gates. Constitution ratification is left to `/speckit-constitution`.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns (`AGENTS.md` Principles) | PASS | PASS | App registration copies `pkg/registry/apps/shorturl`. Ingest copies Git Sync webhooks (authn client + connector `Authorize`). The RBAC mapper entry copies playlists. Fixed roles use `DeclareFixedRoles`. Provisioning sits next to the existing provisioners. The drawer copies `ShareDrawer`/`dashboardViewRegistry`. |
| G2 | Tests for new functionality; Go uses `testing/synctest` instead of sleeps; frontend follows the `frontend-testing-strategy` skill | PASS | PASS | R19 and [quickstart.md](./quickstart.md). Every time-based rule has a synctest unit test. |
| G3 | Keep changes focused, avoid over-engineering | PASS | PASS | No new storage engine or queue service. kvstore and the in-memory queue are reused. Out-of-scope items from the spec are excluded (see Deferred). |
| G4 | Separate PRs for frontend and backend | PASS | PASS | Delivery is split into backend PRs (B1–B4) and frontend PRs (F1–F3); see Delivery slicing. |
| G5 | Security: prevent XSS, SQL and command injection (`AGENTS.md`) | PASS | PASS | No raw SQL; only the repository and kvstore APIs. Links are restricted to `http`/`https`. Text is escaped in the UI. Raw bodies render as pretty-printed text, never HTML. The curl command is built client-side with single-quoted heredoc. SSRF is limited by the enrichment host allow-list and same-host redirects. |
| G6 | Database migrations are a last resort; agents must not regenerate `migration_ids.txt` (`contribute/backend/database.md`) | PASS | PASS | No migrations (R1, R9). |
| G7 | Metrics: naming, registration, cardinality (`contribute/backend/instrumentation.md`) | PASS | PASS | R17: full `grafana_` names, `_total`/`_seconds` suffixes, `promauto.With(reg)`, enum labels only, no source IDs. |
| G8 | Feature flags (`contribute/feature-toggles.md`): prefixed name, OpenFeature, runtime evaluation | PASS | PASS | `grafana.changeEvents` with `Generate{Go, React}`. Evaluated at request time; installer gating at startup follows the existing `apps.go` precedent. |
| G9 | Wire / codegen regenerated (`make gen-go`, `make gen-apps`, `make gen-feature-toggles`, `make i18n-extract`, `pnpm generate-apis`) | PASS | PASS | Listed as explicit tasks for `/speckit-tasks`. |
| G10 | Unified storage compatibility (`pkg/storage/unified/AGENTS.md`) | PASS | PASS | No changes in `pkg/storage/unified/`; only ordinary resource CRUD through the apiserver. |
| G11 | Comments explain only *why*, with no links (`AGENTS.md` Comments) | PASS | PASS | Coding rule carried into tasks. |
| G12 | Backend test classification: `TestIntegration*` only for DB-matrix tests | PASS | PASS | API tests in `pkg/tests/apis/changeevents` are `TestIntegration*`; parsers and logic are plain unit tests. |
| G13 | Human review gate before `git push` | N/A | N/A | This step produces documents only. Implementation must stop for approval before pushing. |
| G14 | Alerting squad patterns (`public/app/features/alerting/unified/AGENTS.md`) for the rule-detail panel | PASS | PASS | Generated RTKQ client, `Stack`/`Box`, MSW `mockApi`, RBAC-enabled tests, factories. |

**Result**: no gate violations, so Complexity Tracking lists only justified design trade-offs.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── changesource-api.md
│   ├── ingest-api.md
│   ├── changes-api.md
│   ├── annotation-event.md
│   └── provisioning-and-config.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/changeevents/                              # New App SDK app (own go.mod; add to go.work via make update-workspace)
├── Makefile
├── go.mod
├── kinds/
│   ├── manifest.cue                            # group changeevents.grafana.app, v0alpha1, custom routes
│   ├── changesource.cue                        # ChangeSource spec/secure/status
│   └── config.cue
└── pkg/
    ├── apis/changeevents/v0alpha1/             # Generated types (make gen-apps)
    ├── app/                                    # App, admission (mutate/validate), reconciler (windows, inbound index)
    ├── ingest/
    │   ├── formats/                            # detect.go, github.go, gitlab.go, argocd.go, generic.go, testdata/
    │   ├── auth.go                             # Per-format verification, candidate secrets, constant-time
    │   ├── labels.go, tags.go                  # Merge, reserved change_* handling, tag normalisation
    │   ├── queue.go, worker.go                 # Bounded queue + worker pool
    │   └── ratelimit.go                        # Per-source token buckets (LRU-bounded)
    ├── events/                                 # ChangeEvent model, annotation encoding, text rendering
    ├── windows/                                # Deploy window logic over SilenceStore + kvstore
    ├── enrichment/                             # github.go, gitlab.go, cache.go, redact.go, hosts.go
    └── metrics.go

pkg/registry/apps/changeevents/                 # Installer + wiring into Grafana
├── register.go                                 # RegisterAppInstaller, fixed roles, flag gating
├── ingest_connector.go                         # `ingest` subresource (Authorize allow, MaxBytesReader, service identity)
├── secret_connector.go, test_connector.go, replay_connector.go, postabletargets.go
├── routes_changes.go                           # changes, changes/{id}, changes/{id}/raw, changes/coverage
├── routes_inbound.go                           # inboundsources list/delete
└── jobs.go                                     # Hourly cleanup/purge/secret-sweep background service
pkg/registry/apps/apps.go, wireset.go           # Register installer (flag-gated)
pkg/services/authn/clients/changeevents.go      # Anonymous ingest client (path regexp)
pkg/services/authn/authnimpl/registration.go    # Register client
pkg/services/authz/rbac/mapper.go               # changeevents.grafana.app → changesources verbs
pkg/services/featuremgmt/registry.go            # grafana.changeEvents (+ make gen-feature-toggles outputs)
pkg/services/navtree/navtreeimpl/admin.go       # "Change events" admin nav item
pkg/services/provisioning/changesources/        # File provisioner (yaml reader, applier) + provisioning.go hook
pkg/services/ngalert/                           # (only if needed to avoid import cycles) ProvideSilenceStore
pkg/setting/setting_change_events.go            # [change_events] parsing
conf/defaults.ini, conf/sample.ini              # [change_events] section
conf/provisioning/changesources/sample.yaml
pkg/tests/apis/changeevents/                    # TestIntegrationChangeEvents* (CRUD, RBAC, ingest, windows, lifecycle)
pkg/server/wire_gen.go                          # Regenerated (make gen-go)

packages/grafana-api-clients/src/scripts/generate-rtk-apis.ts    # createAPIConfig('changeevents','v0alpha1')
packages/grafana-openapi/src/apis/changeevents.grafana.app-v0alpha1.json  # Generated spec
packages/grafana-runtime/src/internal/openFeature/openfeature.gen.ts      # Generated flag hook

public/app/api/clients/changeevents/v0alpha1/index.ts   # enhanceEndpoints wrapper
public/app/features/change-events/
├── pages/            # SourcesListPage, SourceEditPage (new/edit), RecentlyDeletedPage, InboundSourcesTab
├── components/       # SourceForm, SetupInstructions (per type), SecretOnceModal, SendTestEvent,
│                     # ChangesTimeline, ChangeEventDetail, RawDeliveryView, CopyAsCurl, RestoreDialog
├── hooks/            # useChangesTimeline, useCanManageSource
└── utils/            # curl builder, label helpers
public/app/routes/routes.tsx                              # /admin/change-events routes (flag + RBAC)
public/app/plugins/datasource/grafana/                    # types.ts (Changes type), datasource.ts, editor for changes query
public/app/features/dashboard/state/DashboardModel.ts     # Built-in Changes definition (v1)
public/app/features/dashboard-scene/serialization/        # v2 built-in Changes definition
public/app/features/dashboard-scene/scene/changes/        # ChangesDrawer scene object + toolbar button
public/app/features/dashboard-scene/scene/dashboardViewRegistry.ts, DashboardControls.tsx
public/app/features/explore/ExploreToolbar.tsx            # Changes button → drawer
public/app/features/alerting/unified/components/rule-viewer/RuleChanges.tsx (+ RuleViewer.tsx sidebar)
public/locales/en-US/grafana.json                         # make i18n-extract
e2e-playwright/various-suite/change-events.spec.ts
docs/sources/...change-events/                            # User docs (follow docs/AGENTS.md)
```

**Structure Decision**: This feature uses Grafana's monorepo layout.
- **Domain logic**: an App SDK module, `apps/changeevents`. It has no Grafana-internal imports beyond the App SDK and `apimachinery`, so it can be unit-tested in isolation.
- **Grafana integration**: `pkg/registry/apps/changeevents`, where annotations, ngalert, kvstore, secrets, accesscontrol and httpclient are injected through small interfaces defined in `apps/changeevents`.
- **Cross-cutting hooks**: small edits to authn, the RBAC mapper, feature flags, navtree, provisioning and settings.
- **Frontend**: lives in `public/app/features/change-events`, with targeted edits to dashboard-scene, Explore, the Grafana datasource and the alert rule viewer.

### Delivery slicing (backend and frontend separate, per `AGENTS.md`)

| PR | Scope | Stories |
|---|---|---|
| B1 | Flag, settings, app + kind, RBAC mapper + fixed roles, admission, `secret` subresource, authn client, ingest (all formats, auth, rate limit, queue, annotation writes, raw bodies), `test` subresource, changes routes, metrics/logging | US1, US2 (backend) |
| B2 | Enrichment | US3 |
| B3 | Deploy windows + reconciler, lifecycle (disable/delete/held/replay/purge jobs), Also post to + inbound | US4, US6, US5 |
| B4 | File provisioning | US7 |
| F1 | Admin pages (list/new/edit, setup instructions, secret-once, send test), generated client | US1 |
| F2 | Changes annotation type + built-in definition, drawer (dashboards and Explore), event detail, rule-detail panel | US2, US3 display |
| F3 | Quiet during deploys form, Recently deleted/restore/replay, Also post to picker, Inbound tab | US4–US6 |

MVP = B1 + F1 + F2.

## Phase 0: Research — complete

See [research.md](./research.md), decisions R1–R19. Main points:
- App Platform rather than a legacy SQL store.
- Ingest uses the Git Sync anonymous-subresource pattern.
- Secrets are generated server-side through the `secret` subresource.
- Explicit `state` lifecycle instead of unified-storage trash.
- kvstore for operational state, because annotation `data` is too small for raw bodies.
- Enrichment uses a host allow-list.
- Silences go through `MultiOrgAlertmanager` as the service identity.
- A `changes` annotation query type implements the "no service label" covering rule.

## Phase 1: Design & Contracts — complete

- [data-model.md](./data-model.md): `ChangeSource` (spec/secure/status, validation, state machine), Delivery/held delivery, ChangeEvent and annotation mapping, DeployWindow, enrichment cache, inbound index, raw body.
- [contracts/changesource-api.md](./contracts/changesource-api.md): resource, RBAC table, subresources (`secret`, `test`, `held`, `replay`, `postabletargets`), inbound sources, Terraform mapping.
- [contracts/ingest-api.md](./contracts/ingest-api.md): endpoint, processing order, detection, authentication, responses, Generic schema, per-format mapping.
- [contracts/changes-api.md](./contracts/changes-api.md): timeline, detail, raw, coverage, Copy as curl, `changes` annotation query type.
- [contracts/annotation-event.md](./contracts/annotation-event.md): annotation tags and `data` schema (versioned).
- [contracts/provisioning-and-config.md](./contracts/provisioning-and-config.md): flag, `[change_events]`, provisioning YAML, logs.
- [quickstart.md](./quickstart.md): automated and manual validation scenarios mapped to every user story and the main edge cases.
- **Agent context**: this Spec Kit version ships no `update-agent-context` script, and `AGENTS.md` already holds the repository guidance, so no agent context file was changed.

**Post-design Constitution Check**: re-evaluated above (Post-design column). All gates still pass.

### Decisions recorded where the skill required a choice (no stakeholder available)

1. **Flag name**: `grafana.changeEvents` instead of `changeEvents`, to follow repository flag naming (R2).
2. **Storage**: App Platform + kvstore with no migrations, instead of new SQL tables (R1, R9).
3. **"Delete" via the API/Terraform**: delete is `state=deleted`; a hard `DELETE` is a purge allowed only from `deleted` (R14).
4. **Signing secrets**: generated only by the `secret` subresource; file provisioning is the only path that may supply a secret (R4, R12).
5. **Queue**: in-memory with 503 backpressure; durable queue deferred (R6).
6. **Rate limit**: enforced per instance (R6).
7. **"Covering source" rule for unlabelled events**: unlinked sources cover the whole org; linked sources cover their dashboards and folders (R15).
8. **Format mappings**: follow public payload documentation, because the PRD §9.1 table was not in the repository. The implementation should check against the PRD when it becomes available ([contracts/ingest-api.md](./contracts/ingest-api.md#mapping)).
9. **Test events**: injected in-process into the same ingest handler rather than looped back over the network.

### Deferred (out of scope for this plan)

- Durable or distributed ingest queue.
- Instance-wide (cross-replica) rate limiting.
- GitHub `workflow_run` and Bitbucket formats.
- Explore graph overlay toggle default.
- IRM auto-attach.
- Mimir/external Alertmanager windows.
- Terraform provider changes, which live in the separate provider repository. The contract is defined in [contracts/changesource-api.md](./contracts/changesource-api.md#terraform).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate violations. These trade-offs are recorded for reviewers:

| Design choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Operational state in `kv_store` (5 namespaces) | No migrations allowed without a human golden-file update. Raw bodies exceed the annotation `data` TEXT limit on MySQL. | A new SQL table needs a migration (last resort). Truncating raw bodies breaks View raw delivery and Copy as curl. |
| Explicit `spec.state` lifecycle instead of unified-storage trash | Deleted sources must still authenticate deliveries to hold them, and restore must bring back secure values. | Trash deletes owned secure values and has no server restore verb. |
| Separate `ingestKey` field | FR-005 needs ≥ 128-bit randomness distinct from tagged identifiers, and Terraform chooses resource names. | Using `metadata.name` would make the credential client-chosen and guessable. |
| New `changes` annotation query type | FR-018 needs "service OR (no service AND covering source)", which AND-matched tags cannot express. | A tags query would hide unlabelled events, and changing `matchAny` semantics would break FR-021. |
