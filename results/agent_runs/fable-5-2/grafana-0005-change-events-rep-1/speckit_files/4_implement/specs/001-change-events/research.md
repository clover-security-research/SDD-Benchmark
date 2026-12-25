# Phase 0 Research: Change Events

**Feature**: `001-change-events` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided here, from the spec and from what the repository already does. Each entry gives the decision, why, and what else was considered. Entries marked **(tightens spec)** or **(adds to spec)** go slightly beyond the spec's wording and should be looked at in review.

Repository facts the decisions rest on (checked in this checkout):

- Go 1.27.4 (`go.mod`), Node 26.13 (`.nvmrc`), React 19, TypeScript 6, Redux Toolkit 2 / RTK Query, `@grafana/scenes` 9, Jest 29, Playwright.
- `annotations.Repository` (`pkg/services/annotations/annotations.go`) has `Save`, `Update`, `Find`, `Delete`. Organization annotations are items with no dashboard; reading them needs `annotations:read` on scope `annotations:type:organization`. `PUT /api/annotations/:id` lets annotation writers replace `text`, `tags` and `data`.
- Total tag length per annotation is capped by `[annotations] tags_length` (default 500).
- `notifier.MultiOrgAlertmanager` has `CreateSilence(ctx, orgID, models.Silence)`, `UpdateSilence`, `GetSilence` and `DeleteSilence` that take an org ID and no user.
- `secrets.Service` (`pkg/services/secrets`) provides envelope encryption (`Encrypt`, `Decrypt`, `EncryptJsonData`) and must not be called inside a DB transaction.
- `serverlock.ServerLockService.LockExecuteAndRelease` gives one-instance-at-a-time execution in HA.
- `pkg/registry/apis/provisioning/webhooks/ratelimit.go` is an existing per-caller token-bucket limiter for an unauthenticated webhook endpoint, with a bounded bucket map and an optional trusted IP header.
- The request logger (`pkg/middleware/loggermw/logger.go`) logs `r.URL.Path`, and request tracing (`pkg/middleware/request_tracing.go`) records `req.RequestURI`, for every request.
- `web.RemoteAddr` takes the caller address from `X-Real-IP` / `X-Forwarded-For` when present, so the caller can set it.
- `pkg/services/correlations` is a recent, similarly sized legacy-style service (models, database, api, access control, provisioning) wired in `pkg/server/wire_core.go`.
- OSS has no audit log service. `.specify/memory/constitution.md` is still the unfilled template.

---

## 1. Where the backend lives

**Decision**: A new legacy-style service, `pkg/services/changeevents/`, wired with Wire, storing its own tables through `db.DB` with migrations in `pkg/services/sqlstore/migrations/`, and registering HTTP routes through `routing.RouteRegister`.

**Rationale**: The spec fixes the URLs (`/api/change-sources`, `/api/change-events`, `/api/change-events/ingest/<uid>`), requires annotation storage through the existing annotations service, silences through Grafana-managed alerting, file provisioning and fixed RBAC roles. All of those are in-process services in `pkg/services`. `correlations` shows the pattern.

**Alternatives considered**: An App SDK app under `apps/` (Kubernetes-style API paths do not match the spec's URLs, and the feature needs direct access to annotations, the multi-org Alertmanager and legacy secrets). Putting handlers in `pkg/api` (AGENTS.md says business logic belongs in `pkg/services/<domain>`).

## 2. Storage shape

**Decision**: Seven new tables (see [data-model.md](./data-model.md)): `change_source`, `change_source_target_org`, `change_source_link`, `change_source_enrichment_host`, `change_event` (which is also the durable inbox), `change_event_target` (one row per event per organization, pointing at the annotation) and `change_deploy_window`. Each event is also written as one organization annotation per target organization (FR-024).

**Rationale**: Annotations give dashboards, Explore, the annotations API and retention for free, as the spec requires. They cannot carry the rest: annotation `data` and `tags` are readable by every annotation reader and writable by every annotation writer, the annotations query has no free-text filter and cannot express "no `service` tag", and raw bodies must not reach annotation readers (FR-034). The side tables hold the raw body, provenance and filter columns.

**Alternatives considered**: Annotations only, with everything in `data` (leaks raw bodies and error text, and lets an annotation writer forge provenance). Own tables only (breaks FR-024 and FR-030).

## 3. What is trusted as "a change event"

**Decision**: Provenance always comes from `change_event` / `change_event_target`, never from an annotation's tags or `data`. The timeline API, the drawer, the alert-rule panel, the built-in Changes annotation and deploy windows read the side tables. The annotation is a copy for generic annotation consumers.

**Rationale**: Any user with annotation write permission can create or edit an annotation tagged `change` with arbitrary `data`. The spec says such annotations show as ordinary markers, never open a deploy window and are not presented as coming from a source (Edge Cases, FR-049). Keeping provenance server-side makes that true without any check that depends on annotation content.

**Alternatives considered**: A marker field inside annotation `data` (forgeable through `PUT /api/annotations/:id`).

## 4. Ingest pipeline and acknowledgement

**Decision**: The ingest handler does, in order: feature-toggle check, body cap, source lookup, state check, authentication, per-source rate limit, format recognition, JSON parse and normalisation (pure, in memory), then one insert into `change_event` with status `pending` (or `held`), and answers `202 {"status":"accepted","eventId":...}`. A background worker writes annotations, opens or closes deploy windows and schedules enrichment.

**Rationale**: FR-009 requires authentication before anything is stored or queued. FR-017 requires the acknowledgement before the event is written to the timeline. One indexed read and one insert fit SC-003 (150 ms p99). Normalising at ingest lets over-limit deliveries be refused with a client error, as the edge cases require. The `change_event` row is the queue, so nothing is lost when the worker restarts (Edge Cases) and there is no second store to keep consistent.

**Alternatives considered**: An in-memory channel (loses deliveries on restart). A message broker or `remotecache` queue (new operational dependency; no ordering guarantee). Writing annotations in the request (breaks FR-017 and SC-003 when a source fans out to many organizations).

## 5. Source lookup is not cached

**Decision**: Every delivery reads its source row by indexed UID. No in-process cache of sources or secrets.

**Rationale**: SC-005 demands zero deliveries acted on after a source is disabled, and rotation with "revoke now" must take effect at once (FR-005). In HA an in-process cache on another instance cannot be invalidated instantly. At 50 deliveries per second a primary-key read is cheap. The worker also re-reads the source immediately before writing (FR-056).

**Alternatives considered**: Short-TTL cache (a TTL is a window in which a leaked secret still works).

## 6. Authentication per format

**Decision**:

- The standard URL `POST /api/change-events/ingest/:sourceUid` always requires one of the three signed mechanisms, chosen by headers only: `X-GitHub-Event` present → `X-Hub-Signature-256`; `X-Gitlab-Event` present → `X-Gitlab-Token`; otherwise → `X-Grafana-Signature`. Format recognition (FR-010) runs after authentication and only picks the parser. A request that looks like Argo CD on this URL therefore needs a valid `X-Grafana-Signature` (FR-012).
- The Argo CD URL is a separate route, `POST /api/change-events/ingest/:sourceUid/argocd/:token`. It is accepted only when the source has Argo CD deliveries switched on and `:token` equals the source's current (or still-valid previous) Argo CD URL secret. Bodies on this route are parsed only as Argo CD; anything else is a `400` after authentication. **(tightens spec)**
- Secrets are 32 random bytes from `crypto/rand`. Comparisons use `hmac.Equal` over SHA-256 digests of both sides, so neither content nor length leaks. Both the current and the previous secret are always evaluated (a fixed dummy key stands in when there is no previous secret), so timing does not reveal whether a grace period is active.
- Every authentication failure, including a missing header, malformed header, wrong value, stale Generic timestamp, Argo CD switched off and wrong Argo CD token, returns the same `401` body (FR-015).

**Rationale**: Deciding the mechanism from the route and headers, before looking at the body, means nothing the caller puts in the body or user agent can lower the bar (FR-012). Restricting the Argo CD URL to the Argo CD parser means a leaked Argo CD URL cannot be used to post free-form Generic events with arbitrary kinds and labels.

**Alternatives considered**: Detect the format first and then pick the mechanism (this is the PRD flaw the spec removed). Accept a custom header from Argo CD instead of a URL secret (Argo CD notifications can send headers, but the spec chose "nothing but a URL" and this plan follows the spec).

## 7. The Argo CD URL secret must not reach logs or traces

**Decision**: Add one shared helper that masks the token segment of the Argo CD ingest path, and use it in the request logger and in request tracing. Add a test that sends a request to the Argo CD route and asserts the token is absent from captured log lines and span attributes. The feature's own log lines and metrics never include the path. Documentation tells operators that reverse proxies in front of Grafana log URLs under their own configuration.

**Rationale**: FR-004 forbids secrets in logs. Today `loggermw` logs `r.URL.Path` and `request_tracing` records `req.RequestURI` for every request, so without this change the secret would be written on each Argo CD delivery. A query-string parameter would have the same problem in tracing.

**Alternatives considered**: Rewriting `r.URL.Path` inside the handler (tracing reads the URI before the handler runs). Excluding the route from logging altogether (loses the delivery record operators need).

## 8. Order of responses on the ingest URL

**Decision**: Toggle off → `404` (same as any unknown route). Unknown or permanently removed source → `404`. Disabled source → `410`, before authentication, as the acceptance scenario states ("any delivery"). Body over the limit → `413` (`http.MaxBytesReader`, default 1 MB). Authentication failure → `401`. Over the per-source rate → `429`. Invalid JSON, unrecognisable shape or over-limit labels → `400`. Authenticated, unsupported event type → `202` without `eventId`, nothing stored. Authenticated, source in Recently deleted → `202`, stored as `held`.

**Rationale**: Matches the spec's scenarios and edge cases. `404` versus `401` already tells a caller whether a UID exists, and UIDs are visible to event readers by design, so answering `410` before authentication discloses nothing new.

## 9. Rate limiting

**Decision**:

- Per source: token bucket in process (`golang.org/x/time/rate`), `max_deliveries_per_minute` (default 600), counted only for authenticated deliveries.
- Per caller: a bounded token-bucket map modelled on `pkg/registry/apis/provisioning/webhooks/ratelimit.go`, charged only by failed and unknown-source attempts. When a caller's bucket is empty the request is still evaluated; if it would fail it gets `429` instead of `401`/`404`, and if it authenticates it proceeds.
- The caller key is the TCP peer address. A trusted header is used only when the server admin sets `[change_events] trusted_ip_header`. **(adds to spec)**

**Rationale**: Counting unauthenticated requests against the per-source limit would let anyone who knows a source UID (every event reader) exhaust it and block real deliveries. Evaluating before answering `429` means callers behind one shared egress address are not locked out by someone else's failures, while a brute-force caller gets no oracle. `web.RemoteAddr` trusts caller-supplied forwarding headers, so it cannot be the limiter key by default.

**Known limit**: Buckets are per Grafana instance. In an HA deployment the effective per-source limit is the configured value times the number of instances. This is documented; an exact shared limit would need a shared counter on the hot path.

**Alternatives considered**: Counting rows in `change_event` per minute (exact in HA, but adds a query per delivery and does not count dropped deliveries). `remotecache` counters (non-atomic on the database backend).

## 10. Repeated deliveries

**Decision**: `change_event` has a unique index on `(source_id, dedupe_key)`. The key is SHA-256 of the format, the provider delivery identifier and the body hash: `X-GitHub-Delivery` for GitHub; `X-Gitlab-Event-UUID` (falling back to `Idempotency-Key`) for GitLab; the signed `t` for Generic. Formats or deliveries with no identifier (Argo CD) get a random key, so each is recorded (User Story 4, scenario 5). A unique-index conflict is answered `202` with the original event ID and nothing new is stored. The replay window is the lifetime of the stored event, never less than 24 hours.

Additionally, an event whose provider timestamp is more than one hour older than its receive time is recorded but cannot open or extend a deploy window. **(adds to spec)**

**Rationale**: FR-019. GitHub and GitLab do not sign the delivery identifier, so a captured signed request could be replayed under a new identifier; the staleness rule stops such a replay from silencing alerts later, which is the only consequential effect. Keeping the identifier in the key (instead of the body hash alone) lets a source manager re-send a body with Copy as curl and a new identifier (User Story 7).

**Alternatives considered**: Body hash only (breaks intentional re-sends). A separate dedupe table with its own retention (more moving parts for no gain once `change_event` is the inbox).

## 11. Worker

**Decision**: One background service (`registry.BackgroundService`, disabled when the toggle is off). Each tick (1 s, plus an in-process wake-up when the local instance accepts a delivery) it takes the server lock `change-events-worker` and processes `pending` events in `id` order in batches. For each event it re-reads the source and its Also post to list, then, per target organization: saves the annotation, inserts `change_event_target`, and applies the deploy-window rule. Enrichment runs afterwards in a small bounded pool and updates the event and its annotations when it finishes. A sweeper in the same service closes windows that reached their end, expires windows that are no longer allowed (source not active, Quiet during deploys off, organization no longer listed) and purges sources past retention.

**Rationale**: A single lock holder gives arrival order per source (Edge Cases) with no claim protocol. Re-reading the source at write time satisfies FR-056 and the "already accepted but not yet written" case in User Story 6. Writing first and enriching later satisfies FR-040. The sweeper makes FR-050 hold even if the instance that handled the management request dies mid-way.

**Sizing**: 50 events per second with one annotation insert each is well within one worker. Fan-out multiplies inserts; the plan measures this in a benchmark test and, if needed, batches inserts with `SaveMany`.

**Alternatives considered**: Row claiming by several instances (faster, but loses per-source order). Processing in the request goroutine after responding (lost on restart).

## 12. State changes between acceptance and writing

**Decision**: The worker decides from the source's state at write time. Active → write. Disabled → mark the event `discarded`, write nothing (SC-005). Deleted → `held`. An organization no longer listed, or deleted, is skipped; a deleted organization is also removed from the list.

**Rationale**: FR-056, FR-057, FR-059, User Story 6 scenario 5.

## 13. Annotation content

**Decision**: One annotation per target organization, with no dashboard, `Epoch` = event time, and:

- `Text`: the one-line summary (service, version or message, PR number, diff size, author), HTML-escaped before saving.
- `Tags`: `change`, `change_kind:<kind>`, `service:<value>` and `env:<value>` when those labels exist, `change_source:<sourceUid>`.
- `Data`: event UID, kind, deployment ID, labels, validated links, commit references and successful enrichment results. Never the raw body, headers, enrichment error text, secrets or ingest URLs.

Label limits are set so the tags always fit in 500 characters: at most 32 labels, names up to 64 characters matching `^[a-zA-Z_][a-zA-Z0-9_]*$`, values up to 128 characters. Other limits: message 2,000 characters (truncated), deployment ID 256, links 10 of up to 2,048 characters each, 100 commit references (only the first 20 enriched).

**Rationale**: FR-024 names the tags. The existing annotation tooltip renders `text` as sanitised HTML, which would still interpret markup; escaping at write time makes FR-026 hold on every surface that already exists, including dashboards that query the `change` tag with the ordinary annotation query. Label names must be valid Alertmanager label names because they become silence matchers.

**Alternatives considered**: Leaving the text raw and relying on the frontend (does not cover existing tooltips or third-party consumers that render annotation text).

## 14. Timeline API and filters

**Decision**: `GET /api/change-events` queries `change_event_target` (indexed on `org_id, event_time`) joined to `change_event`, for the caller's current organization only, with parameterised filters. `service=x` matches rows whose service is `x` or empty (FR-025). Free text is a `LIKE` on the message with wildcard characters escaped. It requires `annotations:read` on `annotations:type:organization`. The response never contains the raw body, headers or enrichment error text.

If a user deletes a change annotation, the cleanup job removes the matching `change_event_target` row within its interval (10 minutes); `change_event` rows with no remaining targets are removed once they are older than 24 hours, which is also how annotation retention carries over to this feature's tables.

**Rationale**: FR-031, FR-032, FR-034. Going through the annotations repository is not possible for the reasons in section 2.

**Alternatives considered**: A SQL join against the `annotation` table for immediate consistency (couples this service to the annotation store's table, which is being moved behind another storage layer).

## 15. Who may see the raw delivery

**Decision**: `GET /api/change-events/:uid/delivery` returns the raw body, the format headers and the generated curl command. It requires `changesources:read` and the caller's current organization must be the source's owning organization; otherwise `404`. The event detail endpoint returns enrichment failure details under the same rule and otherwise only `enrichmentStatus: "unavailable"`.

**Rationale**: FR-033, FR-034, FR-041. A single endpoint is the only place raw bodies leave the server, which keeps the rule checkable.

## 16. Copy as curl

**Decision**: The command is built on the server by one function with table tests. The body is wrapped in single quotes with each `'` written as `'\''`; nothing else is special inside POSIX single quotes, so quotes, backticks, `$`, backslashes and newlines pass through unchanged. Headers come from a fixed allowlist (`Content-Type` and the format header) with values restricted to a safe character set. The signature or token header carries the placeholder `<SIGNATURE>`; GitHub commands also carry `X-GitHub-Delivery: <NEW-UUID>`. The URL is always the standard ingest URL built from `cfg.AppURL`, including for events that arrived on the Argo CD URL.

**Rationale**: FR-035 and User Story 7 scenario 3. Stored signatures are never kept at all: the ingest handler discards credential headers after verifying them.

**Alternatives considered**: Building the command in the browser (two implementations of a security-relevant quoting rule).

## 17. Enrichment and outgoing requests

**Decision**:

- A source's allowed hosts are public GitHub (`github.com` → `https://api.github.com`), public GitLab (`gitlab.com` → `https://gitlab.com/api/v4`) and the entries the source manager listed (`change_source_enrichment_host`: base address with scheme, host and port; provider; optional token).
- The repository address in a delivery is only parsed to a host, owner path and repository name. The host is compared exactly (lower case, with port) with the allowed entries. The request URL is built from the configured base address plus a path assembled from validated, path-escaped segments. A commit reference must match `^[0-9a-fA-F]{7,64}$`. No part of the delivery's URL string is used as a request URL.
- A token is stored per host entry and sent only on requests to that entry's base address.
- Redirects: only to the same scheme, host and port, at most three; anything else stops and counts as a failure.
- The HTTP client uses a `net.Dialer` with a `Control` function that checks the address actually being connected to. It refuses loopback, link-local (including `169.254.169.254`), unspecified and multicast addresses, IPv4-mapped forms of those, and the known cloud metadata addresses outside link-local (`fd00:ec2::254`), unless the host is in `[change_events] enrichment_allow_internal_hosts`. Private ranges (10/8, 172.16/12, 192.168/16, ULA) are allowed, because self-managed Git hosts normally live there. The client does not use proxy environment variables, because a proxy would make the dial check meaningless.
- `[change_events] enrichment_allowed_hosts`, when not empty, is the complete list of self-managed hosts sources may list; it is checked when a source is saved and again before each request.
- Each request has a 10-second timeout; response reads are capped at 1 MB; on a provider error the status and the first 2 KB of the body are stored as the enrichment error.
- Up to 20 commits per event, two requests per commit (commit, associated pull or merge requests), through a pool of 8 workers per instance.

**Rationale**: FR-036 to FR-041 and SC-008. Checking at dial time covers DNS answers that change between validation and use.

**Known limit**: Installations whose only route to the internet is an HTTP proxy get no enrichment in this release. Documented.

**Alternatives considered**: Validating the resolved address before the request (open to DNS rebinding). Blocking all private ranges (breaks the stated self-managed use case). The shared `httpclient.Provider` (built for data source proxies; adds proxy and header-forwarding behaviour this client must not have).

## 18. Enrichment cache scope

**Decision**: Successful results are cached for 24 hours in `remotecache` under a hash of (owning organization ID, host base address, repository, commit). A cached result is used only when the requesting source currently lists that host. **(tightens spec)**

**Rationale**: FR-042 scopes reuse to "a source allowed to contact that host". Two organizations can both list the same GitLab host with tokens of different reach; a cache shared across organizations would let one organization read commit and pull-request titles of a repository only the other's token can see. Within one organization the common case (one commit deployed to many environments through several sources) still makes one fetch.

**Alternatives considered**: Key per source (defeats the stated purpose when staging and production are separate sources). Global key as the spec literally reads (cross-organization disclosure).

## 19. Quiet during deploys

**Decision**: The worker calls `MultiOrgAlertmanager.CreateSilence` / `UpdateSilence` / `DeleteSilence` for each target organization. Matchers are equality matchers on every event label that does not start with `change_`. Comment: `Created by change source <name> for deployment <id>`; created by `change-events`. `change_deploy_window` records the silence ID, first-opened time and end time, unique per (source, organization, deployment). Extending sets the end to `min(now + window, first_opened + 24h)` and stores the silence ID Alertmanager returns. The 50-window cap is checked when a window is opened. Only events with `window_eligible = true` reach this code: authenticated ingest, not a test, not held, not stale (section 10).

If a person has already expired the silence by hand, a later `deploy.started` for the same deployment does not create a new one. **(adds to spec)**

The Silences page shows the event link by asking `GET /api/change-events/deploy-windows` for the organization's open windows and matching on silence ID, not by parsing the comment.

**Rationale**: FR-043 to FR-050. The Alertmanager methods taking an org ID are the existing internal entry point and need no acting user, which fits FR-054. Matching on silence ID means a hand-written silence with a look-alike comment is not presented as a deploy window.

**Alternatives considered**: `SilenceService` (needs a user identity and applies rule-level access checks meant for people). Encoding the event UID in the comment (forgeable).

## 20. Also post to: authorisation in other organizations

**Decision**: On every create or update that adds an organization to the list, the service loads the acting identity's permissions in that organization and requires `changesources:write` there, plus `alert.silences:create` there when the source has (or the same request turns on) Quiet during deploys. Turning Quiet during deploys on for an existing list requires `alert.silences:create` in every listed organization. Entries already on the list are kept without re-checking the editor. The checks live in the service layer that every route calls (create, update, the Terraform-facing API); the provisioning loader calls the store directly and is exempt. `GET /api/change-sources/target-orgs` returns the organizations where the caller passes the same checks, for the picker.

Receiving side: `GET /api/change-sources/inbound` (needs `changesources:read`) lists name, owning organization and whether deploy windows open; `DELETE /api/change-sources/inbound/:uid` (needs `changesources:write`) removes the caller's organization from that source and expires its windows there.

**Rationale**: FR-052 to FR-055, SC-009. Service accounts and API keys are bound to one organization and hold no permissions elsewhere, so they can only fan out where they are granted. Checking only additions gives FR-054.

**Alternatives considered**: `AuthorizeInOrgMiddleware` on the route (the target organizations are in the request body and vary per entry; the check belongs next to the diff of the list).

## 21. Secrets

**Decision**: The signing secret, previous signing secret, Argo CD URL secret, previous Argo CD URL secret and each enrichment token are encrypted with `secrets.Service` and stored in secure columns. Encryption happens before the DB transaction. API responses contain the signing secret only in the create and rotate responses, the Argo CD URL only in the create and rotate responses and in `POST /api/change-sources/:uid/argocd-url` (needs `changesources:write`), and never an enrichment token (only `tokenConfigured: true`). Rotation sets `prev_secret_expires_at = now + 24h`, or clears the previous secrets when `revokePrevious` is true. Types holding secrets implement redacted `String`/`MarshalJSON` so they cannot be logged by accident.

**Rationale**: FR-004, FR-005, FR-013, FR-014. Signing secrets must be recoverable to compute HMACs, so hashing is not an option.

## 22. Permissions and roles

**Decision**: Actions `changesources:read` and `changesources:write`, unscoped. Fixed roles `fixed:changesources:reader` and `fixed:changesources:writer` declared through `accesscontrol.Service.DeclareFixedRoles`, both granted to the Org Admin basic role. Read endpoints for events use the existing `annotations:read` with scope `annotations:type:organization`.

**Rationale**: FR-061, FR-032. Per-source scopes were not asked for and would complicate the cross-organization checks.

## 23. Soft delete and name uniqueness

**Decision**: `change_source` has a unique index on `(org_id, name, deleted_key)`. `deleted_key` is empty for live sources and the source UID for deleted ones. Restore sets it back to empty and returns `409` with a "choose a new name" error if the name is taken; the restore request accepts an optional new name. A source past `purge_after` is deleted with its secrets, hosts, links, target list, held events and windows.

**Rationale**: FR-058, FR-060 and the edge case about a reused name. Partial unique indexes are not portable across SQLite, MySQL and PostgreSQL; this column trick is.

## 24. Linked dashboards and the built-in Changes annotation

**Decision**:

- A new query type `changes` in the built-in Grafana data source's annotation support calls the timeline API with the interpolated `$service` (only when the dashboard has that variable) and returns annotation events whose text is escaped.
- "On by default for new dashboards with a `service` variable": applied on the first save of a new dashboard that has a `service` variable and no Changes entry. Existing dashboards are not changed.
- "On by default for linked dashboards": the dashboard asks `GET /api/change-events/links?dashboardUid=...` (returns only `{linked: boolean}`, folder ancestry resolved on the server). If linked and the dashboard JSON has no Changes entry, an enabled layer is added in memory. Removing it saves a disabled, hidden entry, which is the opt-out.
- Linking requires `dashboards:write` on the dashboard or `folders:write` on the folder, evaluated on the server for each added link. The cleanup job drops links whose dashboard or folder no longer exists or whose linking user no longer has that access; provisioned links are only checked for existence.

**Rationale**: FR-006, FR-027 and the edge case on dropped links. Links never touch storage or read access, so the lookup can safely return a boolean to any annotation reader.

**Alternatives considered**: Rewriting linked dashboards' JSON from the backend (changes dashboards the manager only "links", creates versions, and conflicts with provisioned dashboards).

## 25. Frontend structure

**Decision**: New feature folder `public/app/features/change-events/` with an RTK Query API slice, admin pages (source list, create/edit form, Recently deleted, inbound sources), the Changes drawer, the event detail and shared timeline components. Integration points: `public/app/routes/routes.tsx`, `pkg/services/navtree/navtreeimpl/admin.go`, `public/app/plugins/datasource/grafana/` (query type), the dashboard-scene controls beside the time picker, `public/app/features/explore/ExploreToolbar.tsx`, the alert rule viewer and the silences table. All delivery-derived strings are rendered as React text; links are rendered only when the URL parses with scheme `http` or `https`; the raw delivery is shown in a read-only text view. Strings go through `@grafana/i18n`.

**Rationale**: Repository conventions (function components, `useStyles2`, RTK Query, React Testing Library). The alerting pieces follow `public/app/features/alerting/unified/AGENTS.md`; tests follow the `frontend-testing-strategy` skill.

## 26. Feature toggle

**Decision**: `changeEvents` in `pkg/services/featuremgmt/registry.go`, stage public preview, expression `false`, owner `grafanaDashboardsSquad` (the closest existing owner of annotations; change in review if another squad owns it), then `make gen-feature-toggles`. Backend routes, the worker and provisioning check it; with it off the routes are not registered, so they answer like any unknown path (FR-062, User Story 1 scenario 8).

## 27. Configuration

**Decision**: `[change_events]` in `conf/defaults.ini` and `conf/sample.ini`, parsed in `pkg/setting/setting_change_events.go`: `max_deliveries_per_minute = 600`, `max_sources_per_org = 100` (0 = unlimited), `deleted_source_retention_days = 30`, `enrichment_enabled = true`, `enrichment_allowed_hosts =` (empty = no restriction on which hosts sources may list), `enrichment_allow_internal_hosts =`, `max_body_bytes = 1048576`, `trusted_ip_header =`.

**Rationale**: FR-063 lists the first five. The last three are the knobs sections 9 and 17 need.

## 28. Metrics, logs and audit

**Decision**:

- Metrics, following `contribute/backend/instrumentation.md`: `grafana_change_events_deliveries_total{format,result}`, `grafana_change_events_worker_lag_seconds`, `grafana_change_events_enrichment_requests_total{provider,status_class}`, `grafana_change_events_open_deploy_windows`. `format` is one of four constants plus `unknown`; `result` and `status_class` are fixed enums. No source identifier or request value is a label.
- One info log line per delivery: source UID (only when it is a syntactically valid UID, otherwise `invalid`), format, result.
- Audit: one structured log line per management action from logger `changeevents.audit` with action, source UID, organization, acting user and, for list changes, the organization IDs added and removed. No secret values. Enterprise audit logging picks up the authenticated management requests as it does for other APIs.

**Rationale**: FR-064 to FR-066. OSS has no audit store to write to; the spec's scope note says this feature emits what Enterprise needs.

## 29. Test event

**Decision**: `POST /api/change-sources/:uid/test` (needs `changesources:write`) builds a sample Generic body, signs it with the source's secret in process and calls the same ingest function as the HTTP handler with an internal `test` flag. The flag cannot be set from a delivery; the event gets the reserved label `change_test=true` and `window_eligible = false`.

**Rationale**: FR-020.

## 30. Provisioning

**Decision**: A loader under `pkg/services/provisioning/changesources/` reads `conf/provisioning/changesources/*.yaml` with the existing `values` types (environment expansion for secrets), run from `ProvisioningServiceImpl`. The signing secret must be supplied in the file (at least 32 characters) because nobody is present to be shown a generated one. Provisioned sources have `provenance = file`; the service rejects UI and API changes to them with `403`. Sources removed from the files are soft-deleted via `deleteChangeSources`, as data source provisioning does.

**Rationale**: FR-002, FR-007, User Story 8. See [contracts/provisioning.md](./contracts/provisioning.md).

## 31. Tests

**Decision**: Go unit tests with `testing/synctest` for anything time-based (signature tolerance, grace period, window extension and ceiling, rate limits, sweeper). Store tests named `TestIntegration*` so they run on the SQL matrix. API tests through the route register with fake access control. Security tests listed in [quickstart.md](./quickstart.md) are required, not optional. Frontend: Jest and React Testing Library per the `frontend-testing-strategy` skill; one Playwright journey (create source → send signed delivery → marker and drawer).

**Rationale**: AGENTS.md testing rules.

## 32. Storage growth

**Decision**: No separate retention for raw bodies in this release. Growth is bounded by the body size limit, the per-source rate limit, the sources-per-organization limit and annotation retention (which removes events, section 14). The documentation recommends setting `[annotations.api] max_age` on instances with heavy delivery volume.

**Rationale**: The spec says no separate retention is introduced. Flagged as an operational risk for the preview.

## 33. Constitution

**Decision**: `.specify/memory/constitution.md` is the unfilled template, so it defines no gates. The plan uses the repository's `AGENTS.md` rules as its gates and says so in the Constitution Check.

---

All Technical Context items are resolved; no `NEEDS CLARIFICATION` remains.
