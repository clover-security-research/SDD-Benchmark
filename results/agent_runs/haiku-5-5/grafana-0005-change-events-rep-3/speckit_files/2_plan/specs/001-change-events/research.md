# Research: Change Events (deploy and change markers)

**Feature**: `001-change-events` | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Each unknown from the plan's Technical Context is resolved below. Decisions were made without a clarification round (nobody was available to answer); each one is revisitable and is listed again in the plan's Summary of choices.

Research was done by reading the repository directly (existing annotation app, annotation service, ngalert silence service, provisioning webhook controller, secret service, feature registry, dashboard built-in annotation, alerting UI). No external searches were needed: the work is internal to this repository plus the public webhook formats named in the spec (FR-013 to FR-016).

---

## R1. Where the feature's backend lives

**Decision**: Three backend parts.

1. A new App SDK app `apps/changeevents` (its own Go module, like `apps/annotation`, `apps/secret`, `apps/quotas`) that owns one managed kind, `ChangeSource`. Its schema is written in CUE under `kinds/` and generated with `make gen-apps`.
2. A domain package `pkg/services/changeevents/` with ingest, format parsing, authentication, the async worker, enrichment, quiet windows, storage and metrics.
3. A thin public HTTP handler in `pkg/api/` for the ingest route, plus the app registration and authorization in `pkg/registry/apps/changeevents/`.

**Rationale**:
- FR-005 requires file provisioning and infrastructure-as-code to take the same fields as the UI. An App SDK kind gives one typed schema that all three paths share. `apps/annotation` already shows the pattern.
- FR-007 (sources belong to the organization) and FR-051 to FR-053 (source-read and source-write permissions) fit the app-level authorization pattern used by `pkg/registry/apps/annotation/authz.go`.
- The domain logic stays out of the API handlers, as `AGENTS.md` requires ("business logic in `pkg/services/<domain>/`").

**Alternatives considered**:
- *Put everything in `pkg/services/changeevents` with only legacy `sqlstore` tables and a hand-written REST API.* Rejected: it gives no IaC or provisioning schema for free, and it would add a second, hand-maintained source schema.
- *Add the source as a new kind inside `apps/annotation`.* Rejected: the annotation app is about annotation records. Sources have their own lifecycle, secrets and permissions, and a separate app keeps the change to the annotation app small.

---

## R2. Storage for each entity

**Decision**:

| Entity | Storage | Why |
|---|---|---|
| Change source (config, lifecycle state, secret references) | App SDK `ChangeSource` kind, stored through the standard app storage path | Matches the shared schema requirement (FR-005). Lifecycle is recorded in `status` (`active`, `disabled`, `deleted`) with `deletedAt`. |
| Signing secrets and enrichment token | Secure values from `apps/secret` / `pkg/registry/apis/secret`, referenced by name from the source | The spec assumes "existing secrets protection". `pkg/services/secrets` is marked **Deprecated** for multi-tenant APIs in its package doc, so the newer secure-value path is the one to use. |
| Change event (the marker) | An organization-wide annotation row, written through the existing annotations repository, tagged `change` | FR-022 and FR-023 require that events behave like annotations for reading, permissions and dashboards. FR-061 keeps existing annotations unchanged. |
| Change event detail (deployment id, source, delivery reference, enrichment, commit refs, links, kind, received time) | Sidecar SQL table `change_event`, keyed by the annotation id | Annotation tags cannot carry the structured fields needed for filtering (FR-029) and for the detail view (FR-026). |
| Delivery (raw body, format, auth result, result, reason) | SQL table `change_delivery` | High write volume and a per-source delivery log (FR-012). It must be cheap to write on the ingest path (SC-003). |
| Deployment window | SQL table `change_deployment_window`, unique on (org, source, deployment id) while open | FR-043 requires lookup by org, source and deployment id so a "finished" event finds the right silence. |
| Enrichment result cache | SQL table `change_enrichment_cache`, keyed by (host, repository, commit), 24 h TTL | FR-035. A database cache survives restarts and is shared by all workers of the instance. |

SQL tables are added through `pkg/services/sqlstore/migrations/` (see `contribute/backend/database.md`). Their integration tests use `TestIntegration*` names (see `AGENTS.md`).

**Rationale**: Only the source is configuration-shaped and benefits from a typed kind. Events and deliveries are high-volume, append-mostly records that need to be cheap to write, so they belong in SQL.

**Alternatives considered**:
- *Store deliveries as App SDK resources too.* Rejected: each delivery would become a unified-storage write on the ingest path, which conflicts with the 150 ms acknowledgement goal (SC-003) and adds rate-limit and retention work to the storage layer.
- *Store change events only as annotations, with labels as tags and no sidecar.* Rejected: deployment id, enrichment and the raw-delivery link cannot be filtered or fetched from tags alone.
- *Use `pkg/services/secrets` for the signing secret.* Rejected: deprecated for multi-tenant APIs, as noted in its package documentation.

---

## R3. How the ingest route is exposed and authenticated

**Decision**: One public route, `POST /api/change-events/ingest/:sourceUID`, registered in `pkg/api/api.go` without the signed-in middleware (the same way `/login` and `/api/user/signup` are registered with `routing.Wrap`). Each request is authenticated by the format's own mechanism (FR-013 to FR-016), not by a Grafana identity.

- The route is registered only when the `changeEvents` toggle is on. When it is off, the route returns `404`, which is the "stops ingest and hides the feature" behaviour in the spec's Assumptions.
- For Argo CD sources the route also carries the source's route token: `/api/change-events/ingest/:sourceUID/:routeToken`. The spec requires that the address is the credential and that rotation changes it (FR-016, FR-004). The route token is generated with the source and regenerated on rotation. The previous token is accepted for 24 hours, the same overlap as the secret.
- Request body size is capped (1 MiB, decision in R7) and the read is bounded before parsing.

**Rationale**: `pkg/api/api.go` already exposes unauthenticated routes that do their own authentication (`/login`, signup), so this follows an existing pattern. Keeping the path under `/api/` keeps it inside the server's normal routing, rate-limit and access-log middleware.

**Alternatives considered**:
- *Register the ingest through an App SDK custom route.* Rejected for this version: App SDK custom routes assume the app's authorization middleware, and ingest must work with no Grafana identity (FR-008). Revisit if the App SDK adds an unauthenticated route option.
- *A separate listener port.* Rejected: it adds deployment surface and is not needed for the stated load.

**Note on the provisioning webhook**: `pkg/registry/apis/provisioning/controller/webhook.go` manages webhooks that Grafana *creates* on a repository host. It does not receive or verify inbound webhooks, so it is not reused for ingest. Its name is noted here so the two are not confused during implementation.

---

## R4. Signature verification and secret rotation

**Decision**:
- **GitHub**: HMAC-SHA256 of the raw body with the signing secret, compared to the `X-Hub-Signature-256` header in constant time (`hmac.Equal`).
- **GitLab**: compare the `X-Gitlab-Token` header to the signing secret in constant time (`subtle.ConstantTimeCompare`).
- **Generic**: the request carries a timestamp and a signature over `timestamp + "." + body` using HMAC-SHA256. A timestamp more than 5 minutes from the current time is rejected (FR-015). The clock comparison takes the time source as an injected dependency so the 5-minute window can be tested without sleeping.
- **Argo CD**: no signature; the route token in the address is the credential (R3).
- **Rotation**: a rotation writes a new current secret and keeps the previous one as a secure value with `previousExpiresAt = now + 24 h`. A second rotation inside the window replaces the previous secret immediately (spec edge case). The new secret is returned once by the rotate operation and is never returned by a read.

**Rationale**: These are the native signature schemes of each tool (FR-013 to FR-016), so no tool-side changes are needed. Constant-time comparison avoids leaking the secret through timing.

**Alternatives considered**:
- *Accept the Generic timestamp window from the request header only with no signature.* Rejected: it would allow replay of any captured Generic delivery within the window and would make FR-015 meaningless.

---

## R5. Asynchronous processing and the acknowledgement budget

**Decision**: The ingest handler does only the work that must happen before the `202`: read and bound the body, recognise the format, authenticate, check the rate limit, insert one `change_delivery` row with result `pending`, push the delivery id onto an in-process queue, and return `202 Accepted`. A background worker (registered with Wire as a background service, the same way other background services are, see `contribute/backend/services.md`) takes delivery ids from the queue, parses them, writes annotations and windows, and runs enrichment.

- The queue is bounded. If it is full, the delivery row is still written with result `pending` and the worker picks up `pending` rows on a timer (a fallback that also covers restarts). Ingest never blocks on the worker.
- Worker lag is exported as a metric (FR-060).

**Rationale**: SC-003 requires a 150 ms acknowledgement for 99% of valid deliveries. One indexed insert plus an in-memory push fits that budget. Enrichment (up to 10 s per request, FR-034) must never be on the ingest path.

**Alternatives considered**:
- *Process synchronously in the request.* Rejected: enrichment timeouts would push the acknowledgement past the tools' own timeouts and make the tool retry.
- *Use an external queue.* Rejected: this adds infrastructure for a volume of 50 deliveries per second per instance (SC-002), which one process handles. The in-process queue plus the `pending` fallback covers restarts.

---

## R6. Quiet during deploys and the silence API

**Decision**: Silences are created and expired through the existing multi-organization Alertmanager, `MultiOrgAlertmanager.CreateSilence(ctx, orgID, models.Silence)` in `pkg/services/ngalert/notifier/multiorg_alertmanager.go`, and `DeleteSilence`. The silence matches the event's labels, excluding Grafana-internal labels (FR-038), and has the source's window as its duration. Its comment reads `Created by change source <name> for deployment <id>` and links to the event (FR-042). The silence id is stored on the `change_deployment_window` row so a "finished" event can expire it (FR-040).

- Windows are opened per target organization (FR-044) and recorded per (org, source, deployment id) (FR-043).
- Events without a `service` label open no window (spec Assumption).
- "Finished" with no open window is recorded as an event and changes no silence (spec edge case).

**Rationale**: The silence capability and its per-org routing already exist. Reusing them keeps the alerting pipeline unchanged, which matters because quiet windows affect paging.

**Alternatives considered**:
- *Write a silence directly into the alertmanager storage.* Rejected: it bypasses the validation and per-org routing that `CreateSilence` already does.
- *Use an alert rule mute timing.* Rejected: mute timings are schedule-based and per policy, not per deployment identifier, so they cannot be ended by a "finished" event.

---

## R7. Limits and defaults

**Decision** (instance-level settings under a new `[change_events]` section in `conf/defaults.ini`):

| Setting | Default | Source of the value |
|---|---|---|
| Deliveries per source per minute | 600 | Spec, FR-018 and Assumptions |
| Maximum sources per organization | 100 (0 = unlimited) | Spec, FR-057 |
| Days a deleted source is kept | 30 | Spec, FR-048 |
| Enrichment enabled | true | Spec, FR-036 |
| Enrichment timeout | 10 s | Spec, FR-034 |
| Enrichment cache TTL | 24 h | Spec, FR-035 |
| Commits enriched per event | 20 | Spec, FR-030 |
| Quiet window default / maximum | 15 min / 2 h | Spec, FR-039 |
| Secret rotation overlap | 24 h | Spec, FR-004 |
| Maximum request body | 1 MiB | Not in spec; chosen as a bound on the raw delivery stored per row. GitHub's largest common payloads are well under this. |
| Delivery retention | 30 days | Not in spec; chosen to match the deleted-source retention so the delivery log outlives a restore window. Flagged for review. |
| Enrichment allowed hosts | empty list (no token is sent to any host) | Spec, FR-032 and Assumptions |
| Allow private enrichment hosts | false | Spec, FR-033 |

**Rationale**: Each value comes from the spec, except the two marked "Not in spec", which are called out so they can be reviewed.

**Open detail for implementation**: the rate limit is per Grafana instance (in-process token bucket per source), which matches "instance-wide default". On a multi-instance deployment the effective limit is per instance. The spec does not say otherwise, so this is recorded here rather than changed.

---

## R8. Enrichment and host safety

**Decision**: Enrichment runs in the worker through the existing outgoing HTTP client, with the instance's proxy settings (spec Assumptions). Two guards are added on top of it:
1. A host allow-list from configuration (`enrichment_allowed_hosts`). The source's token is sent only to a host on this list (FR-032). Public hosts `github.com` and `gitlab.com` need no token and are always reachable for unauthenticated calls, as FR-031 and the spec's Assumptions say.
2. A dialer guard that refuses loopback, private and link-local addresses unless `allow_private_enrichment_hosts` is set (FR-033). The check runs on the resolved address, not only on the hostname, so DNS rebinding does not bypass it.

An error (including "host not allowed" or "private address refused") is stored on the event and the delivery still succeeds (FR-034). The error text stored is limited to its first 2 KB.

**Rationale**: The derived host comes from delivery content. The spec flags this for security review, and these guards are the conservative default.

**Alternatives considered**:
- *Trust the host from the delivery as the PRD describes.* Rejected: a leaked secret would let an attacker send the enrichment token to any host. The spec's Assumptions already reject this.

---

## R9. Permissions and roles

**Decision**: Source-read and source-write are two accesscontrol actions registered for the app's resource. Org Admin receives both by default. Two fixed roles, a source reader and a source writer, are added so an organization can grant source management to non-admins (FR-053). Change events use the existing annotation read permission (FR-022), so no new role is needed to read them. Adding the Changes annotation to a dashboard needs only dashboard edit (FR-054).

**Rationale**: It reuses the accesscontrol and app authorization patterns already in `pkg/registry/apps/annotation/authz.go` and the existing accesscontrol role registration.

---

## R10. Testing approach

**Decision**:
- **Go unit tests** for format recognition, signature checks, the Generic timestamp window, enrichment host rules, the rate limiter, the window state machine and the rotation overlap. Time-based behaviour (5-minute window, 15-minute silence, 24-hour overlap, 24-hour cache) uses `testing/synctest` instead of sleeps or real time (required by `AGENTS.md`).
- **Go integration tests** for the SQL tables and the end-to-end ingest-to-annotation path. These use `TestIntegration*` names so they run across the SQLite, MySQL and Postgres matrix (`make test-go-integration`).
- **Go tests for the app** (authorization, kind validation, rotate and restore operations) in `apps/changeevents`, following `apps/quotas/pkg/app/app_test.go`.
- **Frontend**: Jest and React Testing Library for the sources page, the source form, the Changes drawer and the event detail, following `frontend-testing-strategy`. Panel code for the alert rule "Changes in the last 6 hours" panel also follows `panel-testing-strategy`.
- **Playwright** for the create-source-and-send-test-event journey (User Story 1), which is the one path that crosses the UI and the public route.

**Rationale**: Covers the spec's acceptance scenarios and the timing-sensitive rules without slow or flaky tests.

---

## R11. Frontend placement

**Decision**: New code under `public/app/features/changeevents/` (sources list, source form, event detail, raw-delivery view, copy-as-curl, Changes drawer). The built-in Changes annotation is added next to the existing "Annotations & Alerts" built-in in the dashboard model and scene serialization (`public/app/features/dashboard/state/DashboardModel.ts`, `public/app/features/dashboard-scene/serialization/transformSaveModelSchemaV2ToScene.ts`), enabled by default for new dashboards with a service variable (FR-023). The alert rule detail "Changes in the last 6 hours" panel goes in the unified alerting rule viewer (`public/app/features/alerting/unified/RuleViewer.tsx`). The Silences page already shows silence comments, so the link to the event is a small addition there.

**Rationale**: Each surface already exists, so the change is additive. `public/app/features/alerting/unified/AGENTS.md` and `docs/AGENTS.md` are read before implementing in those directories.

---

## R12. Release and PR split

**Decision**: Backend and frontend ship as separate PRs (`AGENTS.md`: "Separate PRs for frontend and backend changes"). The backend PRs are ordered so the server side lands before anything that depends on it. The feature toggle `changeEvents` is added to `pkg/services/featuremgmt/registry.go` at stage `FeatureStagePublicPreview`, default off, and its generated files are refreshed with `make gen-feature-toggles`.

**Rationale**: Matches the repository's rule and the spec's preview-then-GA plan (Grafana 13.6 public preview, 14.0 GA).

---

## Unknowns resolved

| Unknown | Resolution |
|---|---|
| Language and runtime | Go (version from `go.mod`) for the backend; TypeScript and React for the frontend (Node per `.nvmrc`). |
| Primary backend dependencies | App SDK (`grafana-app-sdk`), existing annotations repository, ngalert multi-org Alertmanager, secure-value service, accesscontrol, Wire. |
| Storage | App SDK kind for sources; SQL tables for deliveries, windows, enrichment cache and change event detail; annotations for the marker itself (R2). |
| Testing | Go `testing` with `testing/synctest` for time; `TestIntegration*` for SQL; Jest and RTL for UI; Playwright for one journey (R10). |
| Target platform | Grafana server on Linux, in-process by default. Works with the SQLite default and the MySQL and Postgres matrix. |
| Performance goals | 50 deliveries/s per instance (SC-002); 99% of acknowledgements within 150 ms (SC-003); enrichment capped at 10 s per request (FR-034). |
| Scale | 100 sources per organization by default; 600 deliveries/min per source (R7). |
| Constitution gates | `.specify/memory/constitution.md` is still the unfilled template, so it has no ratified principles to gate against. The repository's `AGENTS.md` and its linked guides are used as the gates instead (see plan Constitution Check). |
