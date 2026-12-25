# Implementation Plan: Change Events

**Branch**: `001-change-events` (spec directory name; no git branch was created and the checkout is on `HEAD`) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

**Note**: Filled in by the `/speckit-plan` command. Phase 0 output is in [research.md](./research.md); Phase 1 output is in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Change Events lets CI/CD and rollout tools (GitHub, GitLab, Argo CD, any generic sender) push deploy and change markers into Grafana. Each **change source** owns one ingest URL and one signing secret. A delivery is authenticated with the tool's native mechanism, stored as an annotation with `change` and label tags, shown on dashboards through a built-in Changes query, and optionally enriched with commit and pull request data from the provider API. Deploy windows can create Alertmanager silences in each target org.

Technical approach, in short:

- **Backend (Go, main module)**: a new domain package `pkg/services/changeevents/` holds source management, format detection, signature verification, event mapping, the async worker pool, deploy windows, enrichment and the retention job. HTTP routes live in `pkg/api/`, and the route handlers stay thin, as AGENTS.md requires.
- **Storage**: three new SQL tables via `pkg/services/sqlstore/migrations/`. Event markers are ordinary annotations (`pkg/services/annotations`), so the existing `annotations:read` permission and dashboard annotation plumbing apply unchanged (FR-043).
- **Secrets**: signing secrets, previous secrets and the Argo CD credential are encrypted with the existing secrets service (`pkg/services/secrets`). They are kept out of the annotation layer and out of the source read model that annotation readers can see.
- **Silences**: deploy windows call the existing `MultiOrgAlertmanager` silence store (`pkg/services/ngalert/notifier`) directly, one org at a time.
- **Frontend (TypeScript/React, `public/app/`)**: source management UI, the Changes drawer, event detail with **View raw delivery** and **Copy as curl**, and a built-in Changes annotation query on dashboards. It is gated by the `changeEvents` feature toggle.
- **Delivery**: one feature toggle (`changeEvents`, public preview in 13.6, default on in 14.0 GA). Backend and frontend ship as separate PRs, as AGENTS.md requires.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`) for the backend; TypeScript with React 18 function components for the frontend; Node v26.13.0 (per `.nvmrc`).

**Primary Dependencies**: Existing only. `pkg/web` routing and the HTTP middleware stack; Wire DI (`pkg/server/wire.go`); `pkg/services/annotations` repository; `pkg/services/ngalert/notifier` (`MultiOrgAlertmanager.CreateSilence`, `UpdateSilence`); `pkg/services/secrets` (`Encrypt`/`Decrypt`); `pkg/services/accesscontrol` (new actions and fixed roles); `pkg/services/featuremgmt` (toggle `changeEvents`); `pkg/infra/metrics` and `pkg/infra/log`. No new third-party Go or npm dependencies are expected. HMAC and constant-time comparison come from the Go standard library (`crypto/hmac`, `crypto/sha256`, `crypto/subtle`). Frontend work uses `@grafana/ui`, `@grafana/runtime`, `@grafana/data` and Emotion via `useStyles2`.

**Storage**: Three new tables through `pkg/services/sqlstore/migrations/`: `change_source`, `change_source_secret`, `change_deploy_window`, plus `change_event_detail` (see [data-model.md](./data-model.md)). Marker rows go into the existing `annotation` table. SQLite is the default. MySQL and PostgreSQL must also migrate and pass the integration matrix.

**Testing**: Go `testing` with `testing/synctest` for every time-dependent behavior (deploy window expiry and extension, 24-hour secret rotation, 5-minute replay window, 24-hour enrichment cache, 30-day purge, rate limiter). `TestIntegration*` for anything that needs the SQL matrix (`make test-go-integration`, and the postgres/mysql targets for migrations). Jest via `pnpm exec jest --no-watch` for frontend units. Playwright E2E via `pnpm e2e:playwright` for the source setup flow and the dashboard Changes flow, following `frontend-testing-strategy`.

**Target Platform**: Grafana server (Linux, multi-instance). Frontend in modern browsers, as the rest of Grafana.

**Project Type**: Web service feature inside the existing Grafana monolith. Backend is a domain package plus HTTP routes. Frontend is a feature area under `public/app/features/`.

**Performance Goals**: Ingest acknowledgement within 150 ms at p99 (FR-036, SC-003). 50 deliveries/s sustained per instance with worker lag under 5 s (FR-037). 95% of valid deliveries visible within 5 s (SC-002). Enrichment request timeout 10 s, at most 20 commits per event (FR-033).

**Constraints**:
- The ingest handler must not wait for the event to be written, enriched or applied to windows (FR-036). It validates, authenticates, enqueues, and returns `202`.
- Secrets and the Argo CD credential must never be logged, placed in metric labels, stored in annotation tags, or returned to users without source read access (FR-015, FR-040, SC-007).
- Enrichment tokens and any outbound enrichment request go only to allowlisted hosts (FR-031). Redirects from the provider are not followed to other hosts.
- Deliveries are accepted without a Grafana identity (FR-017), so ingest routes sit outside the authenticated middleware group. Feature toggle off means `404` (spec Assumptions).
- Body size limit on ingest: 5 MiB. Annotation tag limit: at most 20 labels per event so the tag limit in `pkg/services/annotations` is never reached.
- Ingest-driven writes run under a background service identity, not a user (spec Assumptions).

**Scale/Scope**: Target of 100 sources per org by default (FR-046), 600 deliveries/min per source by default, 50 deliveries/s per instance. Expected event volume is far below annotation volume that Grafana already handles, but the marker query path must stay bounded by the requested time range.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, with placeholder principles such as `[PRINCIPLE_1_NAME]`. It has not been ratified, so it provides no enforceable principles. In its place, the gates below are taken from the repository's `AGENTS.md` and the directory-scoped rules that apply to this work. This is recorded as an open item for the constitution owner, not a silent skip.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Follow existing patterns (AGENTS.md, Principles) | PASS | Domain logic in `pkg/services/changeevents/`, thin handlers in `pkg/api/`, Wire DI, sqlstore migrations, feature toggle codegen, existing annotation and secrets services. No new framework. |
| Tests for new functionality; `testing/synctest` over sleeps (AGENTS.md, Principles) | PASS (planned) | Time-dependent behavior is listed in Technical Context and will use `testing/synctest` in tasks. |
| Frontend test strategy (`frontend-testing-strategy`) | PASS (planned) | Jest for logic and components, Playwright for source setup and dashboard Changes flows. |
| Separate PRs for frontend and backend (AGENTS.md, Principles) | PASS (planned) | Backend PR (domain, routes, migrations, toggle, metrics), frontend PR(s), and a `docs/` PR under the docs style guide. No PR is pushed without human approval (AGENTS.md, Human Review Gates). |
| Security: no XSS, SQL injection, command injection (AGENTS.md, Principles) | PASS (planned, high attention) | Parameterized SQL only through sqlstore. Raw bodies are rendered as text, pretty-printed, never as HTML. "Copy as curl" escapes shell arguments. Constant-time signature comparison. See the Security section below. |
| Metrics review against `contribute/backend/instrumentation.md` (AGENTS.md, Code Review Rules) | PASS (planned) | Bounded labels (format, result, provider, status). No source identifier in labels (FR-040). Registration done once, no duplicates. |
| Comments only for "why" (AGENTS.md, Comments) | PASS (planned) | Applies to the review of implementation code. |
| Logs must not carry secrets (FR-039, FR-015) | PASS (planned) | Log the source UID, format and result. Never log the URL path for Argo CD, the signature header, or the body. |
| Backwards compatibility with unified storage (AGENTS.md, Key Notes) | NOT APPLICABLE | No change to `pkg/storage/unified/`. The feature uses SQL-backed annotation and sqlstore tables only. |
| CUE / Wire / toggles codegen (AGENTS.md, Key Notes) | PASS (planned) | `make gen-feature-toggles`, `make gen-go` after wiring changes, `make gen-cue` only if dashboard schema types change, `make swagger-gen` for new HTTP routes. |
| Spec Kit constitution (`.specify/memory/constitution.md`) | OPEN | Unratified template. The owner should ratify principles before `/speckit-tasks`. |

**Gate result**: PASS for all repository gates. No ERROR. The constitution is recorded as OPEN, not failed.

## Design Decisions (summary)

Full rationale and rejected alternatives are in [research.md](./research.md). The decisions that most affect the rest of the plan:

1. **Storage in SQL tables, not a new App SDK app.** Source lifecycle (disable, soft delete, restore, 30-day purge), per-org name uniqueness across deleted rows, and secret separation are simpler to guarantee in sqlstore transactions than in an App SDK kind. Trade-off: the source API is a Grafana HTTP API, and the Terraform provider consumes it from outside the repo. Flagged for review.
2. **Events are annotations, plus one detail row.** Markers, the Changes drawer and the Explore `change` tag search all reuse annotation read authorization. Raw body and enrichment live in `change_event_detail`, keyed by annotation ID, and are returned only by the event detail endpoint.
3. **Two ingest URLs.** `POST /api/change-events/v1/ingest/{sourceUID}` authenticates GitHub, GitLab and Generic deliveries with the signing secret. `POST /api/change-events/v1/argocd/{credential}` is the Argo CD path, where the URL carries a per-source 256-bit credential, stored as a SHA-256 lookup hash plus an encrypted copy. The source UID is never the Argo CD credential (spec Assumptions, security).
4. **Async worker pool with ordering per deployment.** Accepted deliveries go into a bounded in-memory queue. Work is sharded by `(sourceUID, deploymentID)` so `deploy.started` and `deploy.finished` for the same deployment are applied in arrival order.
5. **Enrichment is an allowlisted, cached, best-effort step after storage.** The event is stored first and enriched second. Enrichment requests go only to `github.com`, `gitlab.com` and hosts listed in instance configuration.
6. **Feature toggle `changeEvents`**, public preview in 13.6 and default on in 14.0. When off, ingest returns `404`, management routes are not registered, and no silences are created.

## Security

Several points in the spec are marked "Decision needed (review, security)". This plan takes a position on each one. The security owners should confirm them before the public preview.

- **Argo CD credential (spec Assumptions; FR-015).** The credential is a 256-bit random value, generated server-side and only ever in the URL path of Argo CD's delivery. It is stored as a SHA-256 hash for lookup and as an encrypted copy so source readers can display it again. Annotation tags carry only the source UID, which is not a credential. Viewers cannot see the credential, and "Copy as curl" for Argo CD is hidden for them.
- **Enrichment host allowlist (spec Assumptions; FR-031).** Hosts are derived from the repository URL in the event, but the request is made only when the host (with port) is on the allowlist. Redirects are not followed to other hosts. The token is attached only to allowlisted hosts. Non-allowlisted hosts get the explanatory error from the spec's edge case.
- **Deletion versus disabling (spec Assumptions).** This plan follows FR-028 for deletion: deliveries to deleted sources are accepted and processed, so restore leaves no gap. Disabling (`410 Gone`) is the emergency response to a leaked secret. Review item for the product owner.
- **Name uniqueness conflict in the spec.** Assumptions say names are unique among non-deleted sources. The Edge Cases section says creation is refused while a name is held by a deleted source. This plan follows the stricter edge-case rule: the unique index covers all rows in the org, including deleted ones. Spec wording should be aligned.
- **Signature comparison** uses `crypto/subtle.ConstantTimeCompare` for HMAC and for the GitLab token. Generic deliveries carry a timestamp that is covered by the signature, and are rejected outside a ±5 minute window.
- **Rate limits.** The 600/min per-source limit is enforced by an in-process token bucket per instance. In an HA deployment the effective limit is N × 600/min. This is recorded as a known approximation.
- **Known accepted risk.** An accepted delivery is held in memory until the worker stores it. A crash in that window loses the delivery. The spec requires `202` before write (FR-036), so a durable outbox would have to live in the request path. Review item; the trade-off is explained in research.md.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── spec.md                  # Feature specification (Spec Kit)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── ingest.md            # Delivery endpoints (GitHub, GitLab, Argo CD, Generic)
│   ├── sources-api.md       # Source management and event read endpoints
│   └── provisioning.md      # File provisioning format for sources
├── checklists/
│   └── requirements.md
└── tasks.md                 # Created later by /speckit-tasks (NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/changeevents/                 # Domain logic (new)
├── service.go                             # Public service, wired via Wire
├── sources/                               # Source CRUD, lifecycle, name rules, "Also post to" validation
├── ingest/                                # Format detection, auth per format, parsing, replay check, rate limit
│   ├── github.go
│   ├── gitlab.go
│   ├── argocd.go
│   └── generic.go
├── mapping/                               # Delivery -> event kind, labels, tags, commit refs
├── worker/                                # Bounded queue, sharded workers, ordering per deployment
├── windows/                               # Deploy windows and silence create/extend/expire
├── enrichment/                            # Provider clients, allowlist, cache, 2 KB error capture
├── secrets/                               # Encrypted secret storage and rotation (24 h previous secret)
├── purge/                                 # Background job for deleted sources older than retention
├── store/                                 # sqlstore implementation of the repositories
└── metrics.go                             # Prometheus metrics (instrumentation.md)

pkg/services/sqlstore/migrations/changeevents/   # Migrations for the four tables (new)

pkg/api/changeevents_ingest.go             # Ingest routes, outside the authenticated group (new)
pkg/api/changeevents_sources.go            # Source management routes (new)
pkg/api/changeevents_events.go             # Event read and detail routes (new)
pkg/services/accesscontrol/                # Actions changesources:read/write, fixed roles (edit)
pkg/services/featuremgmt/registry.go       # Toggle changeEvents (edit, then make gen-feature-toggles)
pkg/services/ngalert/notifier/             # Reuse only; no change expected beyond a small helper if needed
pkg/setting/                               # Instance options: rate limit, max sources, retention, enrichment on/off, enrichment allowlist (edit)
pkg/services/provisioning/                 # File provisioning for changeSources (edit, server admin only)

pkg/services/changeevents/*_test.go        # Unit tests, synctest for time
pkg/services/sqlstore/migrations/changeevents/*_test.go  # Migration tests, integration matrix

public/app/features/changeEvents/          # Frontend feature area (new)
├── sources/                               # List, create/edit, setup instructions per type, recently deleted
├── drawer/                                # Changes drawer, filters, event detail, View raw delivery, Copy as curl
├── annotations/                           # Built-in Changes annotation query for dashboards
└── api/                                   # RTK Query endpoints

public/app/features/alerting/unified/      # "Changes in the last 6h" panel on alert rule detail (edit; read its AGENTS.md first)
public/app/plugins/datasource/grafana/     # Built-in changes annotation query type (edit)
packages/grafana-schema/                   # Only if the dashboard annotation schema changes (make gen-cue)
e2e/ or public/e2e/                        # Playwright flows for source setup and dashboard Changes (new)
docs/sources/                              # Setup docs and migration guide (separate docs PR)
```

**Structure Decision**: This is a single feature spanning the Go monolith and the React frontend, so it follows the repository's web-application layout: domain logic in `pkg/services/`, HTTP in `pkg/api/`, frontend in `public/app/features/`. There is no separate service, no new App SDK app and no new workspace module. The "Option 2" layout in the template is the closest match. Deviation: domain logic is one package with sub-packages, not separate `backend/` and `frontend/` roots, because that is how Grafana is organized.

## Complexity Tracking

> Filled because the plan adds three SQL tables and a new public HTTP surface. The constitution is unratified, so these entries justify choices against the repository's own simplicity guidance in AGENTS.md ("keep changes focused, avoid over-engineering").

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Three new tables plus one detail table | Secrets must be separate from annotation rows (FR-015). Source lifecycle and per-org name uniqueness must be transactional (FR-027, Edge Cases). Deploy windows need a unique key per `(org, source, deployment)` and a stored silence ID (Edge Cases). | Storing sources and secrets in annotation `data` would expose secrets to annotation readers (FR-015, SC-007). Storing windows in memory loses them on restart and breaks FR-020 and FR-021. |
| Two ingest URLs | Argo CD requires the URL itself to be the credential (FR-015), and that URL must not be visible to annotation readers. Using the source UID for Argo CD would expose the credential. | A single URL with an extra header cannot be configured in Argo CD notifications without a secret in its configuration, which FR-015 forbids. |
| In-memory queue and rate limiter (not durable) | FR-036 requires a response before the write, and FR-038 requires per-source limits. A durable outbox would add a write to the 150 ms path. | A durable queue in the database would make ingest latency depend on database writes, which breaks SC-003. Accepted risk recorded above. |
| Direct use of `MultiOrgAlertmanager` silence store from the domain package | Creating silences needs the same store the Silences page uses, so the behavior matches (FR-022). | A second silence path would duplicate Alertmanager validation and risk drift. |
