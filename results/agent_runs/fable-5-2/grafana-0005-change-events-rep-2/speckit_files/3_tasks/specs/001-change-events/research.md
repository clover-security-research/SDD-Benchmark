# Phase 0 Research: Change Events

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions, so every open point was decided here from the spec and
from what the repository already does. Each entry gives the decision, why, and what was rejected.
The PRD referred to by the spec was not available in the repository; where the spec says "names
and paths in the PRD are the starting point", the names below are planning choices and are listed
again under [Open points for confirmation](#open-points-for-confirmation).

## R1. Where the code lives and which API style

- **Decision**: A new legacy-style domain service `pkg/services/changeevents/` (Wire-provided,
  routes registered through `routing.RouteRegister`, persistence through `db.DB` and SQL
  migrations in `pkg/services/sqlstore/migrations/`), modelled on `pkg/services/correlations/`.
  Frontend in `public/app/features/change-events/`.
- **Rationale**: This is the pattern AGENTS.md prescribes ("business logic in
  `pkg/services/<domain>/`, database via `sqlstore`"). The feature has to call three in-process
  services directly (annotations repository, alerting silences, secrets), which a legacy service
  does with plain Go interfaces.
- **Alternatives considered**: An App SDK app under `apps/` with a Kubernetes-style resource.
  Rejected for the preview: the unauthenticated ingest endpoint, the one-time reveal of
  credentials and cross-org target checks do not map onto generic resource CRUD, and unified
  storage adds a two-way compatibility burden (`pkg/storage/unified/AGENTS.md`) for no user-visible
  gain. The REST contract is kept resource-shaped so it can be fronted by an app later.

## R2. Storing events: annotations plus a restricted side table

Findings: `GET /api/annotations` returns each annotation's `data` JSON to everyone holding
`annotations:read`; the SQL store limits the serialised tag list to `[annotations] tags_length`
(default 500 characters); the annotation tooltip
(`public/app/plugins/panel/timeseries/plugins/annotations/AnnotationTooltipBody.tsx`) renders
`text` as HTML.

- **Decision**:
  - Each event is written once per target organization through `annotations.Repository.Save` as an
    organization annotation (no dashboard), using a service identity (R9).
  - Annotation `data` carries only what every reader may see: event UID, kind, deployment
    identifier, labels, links, commit references with their public enrichment fields, source UID
    and name, format, received time, test flag, and an enrichment/deploy-window *status word*.
  - The raw delivery, the stored (allow-listed) request headers and provider error text live only
    in a new table `change_event`, keyed by event UID and owning org, and are served only by a
    dedicated endpoint that checks `changesources:read` in the owning org. Nothing in that table is
    copied into annotations, so fan-out never copies a raw delivery into another org (FR-030).
  - Tags: `change`, `change_kind:<kind>`, `change_source:<source uid>`, `change_event:<event uid>`,
    plus `service:<value>` and `env:<value>` when present. `service:`/`env:` tags are left out if
    the tag list would exceed the configured tag length; labels in `data` stay authoritative.
  - Annotation `text` is composed on the server from HTML-escaped parts, because that field is
    HTML by contract in existing renderers. Structured fields in `data` are stored unescaped and
    rendered by the new UI as React text nodes only.
- **Rationale**: Satisfies FR-029 (existing retention, querying, rendering; Explore query by the
  `change` tag) while keeping FR-030/FR-037 out of a store that all viewers can read.
- **Alternatives considered**: (a) Raw delivery inside annotation `data` (as the PRD implied):
  exposes it to every annotation reader and every target org. (b) A separate event store with no
  annotations: loses existing retention and rendering, contradicts FR-029.

## R3. Timeline query and "no service label means every service"

- **Decision**: One read endpoint, `GET /api/change-events`, backed by `annotations.Repository.Find`
  with tag `change` (plus `change_kind:` / `change_source:` tags when filtered) and the time range,
  then filtered in Go on `data.labels` for service, env and free text. It pages through the
  repository until the requested limit is filled (bounded number of pages). The built-in
  **Changes** dashboard annotation, the drawer and the alert rule panel all use this endpoint.
  It requires `annotations:read` on scope `annotations:type:organization`.
- **Rationale**: Annotation tag queries are either all-of or any-of, which cannot express
  "`change` AND (`service:x` OR no service tag)" (FR-028). Filtering on labels after an indexed
  tag+time query keeps one system of record, so an event deleted or aged out through normal
  annotation retention disappears everywhere at once.
- **Alternatives considered**: A second indexed table for timeline queries — two sources of truth
  that drift when annotations are cleaned up or deleted through the annotations API. A marker tag
  such as `service:*` with any-of matching — would also match hand-built annotations tagged
  `service:x`, violating "existing hand-built annotations remain unaffected".

## R4. Ingest endpoint, format recognition and authentication

Findings: `middleware.NoAuth()` exists for routes without sign-in; the CSRF middleware only acts
when the login cookie is present; the router logger (`pkg/middleware/loggermw/logger.go`) logs
`r.URL.Path` and request tracing (`pkg/middleware/request_tracing.go`) records the request URI and
`url.path`.

- **Decision**:
  - Routes: `POST /api/change-events/ingest/:sourceUID` (standard) and
    `POST /api/change-events/ingest/:sourceUID/argocd/:token` (Argo CD only). Registered with
    `NoAuth`; the handler never reads the request's Grafana identity and resolves the organization
    only from the stored source (FR-024, FR-044).
  - Fixed order of checks, each failing closed: feature toggle → body capped with
    `http.MaxBytesReader` (1 MB) → source lookup by UID (404) → state (410 for disabled or deleted)
    → failed-authentication throttle (429) → format recognition → **authentication on the raw
    bytes** → per-source rate limit (429) → JSON parse and mapping → duplicate check → durable
    enqueue → 202 with event UID.
  - Recognition on the standard URL: `X-GitHub-Event` → GitHub; else `X-Gitlab-Event` → GitLab;
    else Generic. All three require the signing secret, so recognition can only choose *which*
    secret-based check runs. The Argo CD format exists only on the Argo CD route; nothing in a
    request to the standard URL can select it.
  - "Format not accepted by this source" and "authentication failed" return the same 401 body, so
    the response does not reveal a source's configuration to unauthenticated callers.
  - GitHub: `X-Hub-Signature-256` = `sha256=` HMAC-SHA256(secret, body). GitLab: `X-Gitlab-Token`
    equals the secret. Generic: `X-Grafana-Timestamp` (Unix seconds, within ±5 minutes) and
    `X-Grafana-Signature` = `sha256=` HMAC-SHA256(secret, timestamp + "." + body). Argo CD: the
    `:token` path segment equals the source's Argo CD token; checked before the body is read.
  - All comparisons use `hmac.Equal` / `subtle.ConstantTimeCompare` on fixed-length digests. During
    a rotation grace period both current and previous credentials are always evaluated.
  - The Argo CD token never reaches logs or traces: the two ingest routes get a path sanitiser in
    the router logger and the tracing middleware that replaces the segment with `:token`, and the
    feature's own log line (FR-056) logs source UID, format and result only. Operators are told in
    the docs to apply the same redaction to reverse-proxy access logs.
- **Rationale**: Implements D1 and FR-014–FR-020 literally; the log finding would otherwise break
  FR-004/FR-056/SC-007 the first time Argo CD is used.
- **Alternatives considered**: A header-borne Argo CD secret (Argo CD notifications can send custom
  headers) — better hygiene, but the spec (D1, FR-019) keeps the PRD promise of "only a URL" and is
  explicit; recorded as an option for the PM. Looking the source up by token instead of UID —
  makes the lookup itself timing-sensitive.

## R5. Credentials: generation, storage, reveal, rotation

- **Decision**:
  - Source UID from `util.GenerateShortUID()`. Signing secret and Argo CD token are 32 random bytes
    from `crypto/rand`, base64url-encoded, generated on the server only; clients cannot supply them
    (file provisioning excepted, R13).
  - Signing secret, previous signing secret, Argo CD token, previous Argo CD token and enrichment
    token are stored encrypted with `secrets.Service` (envelope encryption) and decrypted per use.
    Encryption happens outside database transactions, as that service requires.
  - Secrets appear in exactly two responses: create and rotate. DTOs for list/get have no secret
    fields at all (separate Go types, so a serialisation slip cannot leak them). The enrichment
    token is write-only; reads return only `hasEnrichmentToken`.
  - Rotation takes `revokePrevious` (default false): false keeps the previous credential valid
    until now + 24 h, true clears it in the same statement. Signing secret and Argo CD token rotate
    independently.
  - **Send test event** builds a sample delivery on the server, authenticates it with the real
    credential and passes it through the same ingest function as network deliveries; the "test"
    marker is a server-side flag, not something a delivery can set.
- **Rationale**: FR-003, FR-004, FR-006, FR-007, D6, D8. The server must be able to compute HMACs,
  so secrets are encrypted rather than hashed.
- **Alternatives considered**: Storing only a hash of the Argo CD token (stronger at rest) —
  prevents the in-process test delivery from using the real path; revisit if test events for Argo
  CD sources are allowed to skip the URL.

## R6. Durable queue, background worker and delivery guarantees

- **Decision**: Accepted deliveries are inserted into `change_delivery` (one indexed insert, then
  202). A background service (registered in `pkg/registry/backgroundsvcs`) claims rows in batches
  (`claimed_until` lease, ordered by id), processes them and deletes or marks them done. The
  accepting instance wakes its worker through an in-process channel; other instances poll every
  second. Processing is idempotent: the event row has a unique UID, each (event, org) target row is
  unique, and before re-writing an annotation after a lease expiry the worker looks for an existing
  annotation with the `change_event:<uid>` tag.
- **Rationale**: FR-022 (quick acknowledgement, survive restart), SC-002 (150 ms, visible within
  5 s) and HA setups, with no new infrastructure. The worker re-reads the source inside processing,
  so a source disabled or deleted after acceptance writes nothing (SC-004) and targets are taken
  from the stored source at processing time (FR-044).
- **Alternatives considered**: In-memory channel only (lost on restart). `serverlock`-guarded
  single worker (a lock write per second per instance and no parallelism). NATS / Grafana Live
  (not guaranteed to be enabled).

## R7. Rate limiting, throttling and replay protection

- **Decision**:
  - Per-source token bucket (`golang.org/x/time/rate`, already a dependency) sized from
    `[change_events] max_deliveries_per_minute`, created only after a source lookup succeeds and
    held in a bounded LRU (`hashicorp/golang-lru/v2`, already a dependency), so unknown UIDs cannot
    grow memory.
  - Failed authentications are counted per source and per client address in a second bounded LRU
    (default 30 failures per minute); above that the endpoint answers 429 with `Retry-After`
    before doing any cryptographic work.
  - Limits are per Grafana instance in HA deployments; documented.
  - Duplicate key per delivery: `X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, Generic `id` field, or
    otherwise the SHA-256 of (timestamp, body). A unique index on (source, duplicate key) in
    `change_delivery` makes a repeat a no-op answered 202 with the original event UID. Processed
    rows are kept 24 h for this purpose, then purged.
- **Rationale**: FR-023 and the "replayed delivery" edge case.
- **Alternatives considered**: Shared counters in `remotecache` (a cache round trip on every
  delivery, against the 150 ms budget).

## R8. Normalisation and labels

- **Decision**: One mapper per format in `pkg/services/changeevents/formats/`, each a pure function
  `(headers, body) → (event | drop | error)` covering exactly the event types in FR-026; anything
  else authenticated is acknowledged and dropped (FR-021). Labels = source defaults overlaid by
  delivery labels; keys starting with `change_` are dropped; more than 64 labels or a key/value
  over 256 characters rejects the delivery with 422 and a reason. Links are kept only if they parse
  as absolute `http`/`https` URLs. Message and other free text are length-capped and stripped of
  control characters. Stored request headers are an allow-list (`Content-Type`, `User-Agent`,
  `X-GitHub-Event`, `X-GitHub-Delivery`, `X-Gitlab-Event`, `X-Gitlab-Event-UUID`); credential and
  signature headers are never stored.
- **Rationale**: FR-025–FR-027, FR-030, FR-033 and the hostile-content edge case.

## R9. Acting identity for background writes

- **Decision**: The worker writes annotations and silences with
  `identity.WithServiceIdentity(ctx, orgID)`, one org at a time, for exactly the owning org plus the
  target org IDs stored on the source row. No user ID is stored for use at processing time;
  `created_by` / `updated_by` are informational only.
- **Rationale**: FR-012 and user story 7 scenario 5. The safety of acting without a user rests on
  R10 (who may put an org on the list) and R4/R6 (a delivery cannot name orgs).

## R10. "Also post to": checking permission in other organizations

Findings: a request context carries permissions for one org; `user.Service.GetSignedInUser` with an
explicit `OrgID` plus `accesscontrol.Service` can evaluate a user's permissions in another org
(pattern in `pkg/services/accesscontrol/resourcepermissions/service.go`). Service accounts and
their tokens belong to a single org.

- **Decision**:
  - On every create and update the service computes `added = requested − stored`. For each added
    org it loads the acting user's identity in that org and evaluates `changesources:write`; any
    failure refuses the whole request with 403 and saves nothing. Unknown org IDs get the same 403,
    so the endpoint cannot be used to discover which organizations exist.
  - Targets already stored are kept without a check; removals need only write permission on the
    source. The owning org is never accepted as a target; duplicates are collapsed; the list is
    capped at 100 orgs.
  - No shortcut for Grafana server admins or for callers that are not users: a service account can
    only manage sources in its own org and cannot add other orgs. Cross-org fan-out as code is done
    through file provisioning (FR-042), which is server-admin controlled.
  - `GET /api/change-sources/target-orgs` returns the orgs in which the caller holds write
    permission (the picker). `GET /api/change-sources/inbound` and
    `DELETE /api/change-sources/inbound/:sourceUID` let a target org see and stop inbound sources,
    exposing only owner org name, source name and UID.
- **Rationale**: D3, FR-041, FR-043, SC-005.
- **Alternatives considered**: Checking org membership (the PRD) — a Viewer could mute another
  org's alerts. Letting server admins add any org through the API — unnecessary given provisioning.
- **Consequence to confirm**: Terraform with a service-account token cannot set Also post to.

## R11. Quiet during deploys

Findings: `notifier.MultiOrgAlertmanager` implements create/update/delete of silences per org and
persists them; `notifier.SilenceService` wraps it with per-user authorisation and limits; silences
have `comment` and `createdBy`.

- **Decision**:
  - A small interface in `changeevents` (`CreateSilence`, `UpdateSilence`, `DeleteSilence` by org
    ID) is satisfied by an adapter over ngalert's silence service called with the service identity,
    so existing silence limits still apply.
  - Table `change_deploy_window`, unique on (org, source, deployment identifier), stores silence
    ID, first-opened time, end time, closed time and last event time. All transitions run in a
    transaction on that row:
    - `deploy.started`, no row or row closed before this event's time → create silence, insert or
      reset the row;
    - `deploy.started`, open row → update the same silence to
      `min(now + window, opened_at + 24 h)`; at the ceiling nothing changes and the event is
      annotated "window ceiling reached";
    - `deploy.finished` / `deploy.failed` → expire the silence and close the row; with no row, a
      closed tombstone is written so a late `started` (by event time) does not open a window.
  - Preconditions checked in the worker, never in the UI: option on, not a test event, deployment
    identifier present, `service` label present and non-empty. Matchers are equality matchers on
    every label not starting with `change_`; the function that builds them returns an error if the
    result is empty or lacks `service`, and the caller then creates nothing.
  - Comment: `Created by change source <name> for deployment <id>`; `createdBy`:
    `change-source:<source uid>`. The Silences page builds the link to the event itself, as an
    in-app route, from an event UID that matches a strict pattern; it never renders a URL taken from
    a silence's text, since any user who can create silences can write any comment.
  - Disabling, deleting, turning the option off or removing a target expires the affected open
    windows synchronously in the same request, best effort per org, and a sweep in the background
    service retries any that failed (SC-004: within 5 s).
  - Alerting unavailable for an org: the event is still written, the silence is retried three times
    with backoff, and the failure is noted on the event.
  - Toggle switched off: no worker runs; existing silences simply reach their end time.
- **Rationale**: FR-045–FR-051, D7, SC-008 and the out-of-order edge cases.
- **Residual risk (accepted in the spec, D7)**: whoever holds a source's credentials can silence
  any `service` value in every org the source feeds, repeatedly, by using fresh deployment
  identifiers. Mitigations in this plan: the option is off by default, each window is capped, every
  silence is visible and removable on the Silences page, and a metric counts open windows.

## R12. Enrichment without server-side request forgery

Findings: outgoing HTTP is normally built with `httpclient.Provider` (proxy, TLS, tracing,
metrics); there is no general egress allow/deny helper — the closest is the SMTP
`host_deny_list` check in `pkg/services/notifications/smtp.go`, which validates resolved addresses.

- **Decision**:
  - A source's approved hosts are rows of (scheme, host, port, provider, allowInsecure).
    `https://api.github.com` and `https://gitlab.com` are implied by the accepted formats. Entries
    are validated on save: scheme `https` (or `http` only with `allowInsecure`), a host name or IP
    with no user-info, path, query or wildcard, at most 20 per source.
  - The repository URL in a delivery is used for one thing: its host and port are compared, exactly
    and case-insensitively after IDNA normalisation, with the approved entries. The outgoing URL is
    then built from the **approved entry** plus path-escaped owner, repository and commit SHA (SHA
    must match `^[0-9a-fA-F]{7,64}$`). No string from the delivery is ever used as a URL.
  - The HTTP client comes from `httpclient.Provider` with a 10 s timeout. Redirects are followed
    only to the same scheme, host and port (max 3); anything else ends the request as a failure.
    The token header is set per request and never sent to a different origin.
  - Address check at connection time (dialer `Control` hook, so it also covers DNS rebinding):
    loopback, link-local (including cloud metadata addresses), unspecified and multicast addresses
    are always refused; private ranges are refused unless the server admin sets
    `[change_events] enrichment_allow_private_networks = true`. See open point O3.
  - Successful responses are read up to 1 MB and parsed as JSON into a fixed struct. For errors the
    status and at most 2 KB of body are stored in `change_event` (never in the annotation), with
    control characters removed and the token value redacted if the provider echoed it.
  - Cache: `remotecache` with a 24 h TTL, key `(scope, host, repository, sha)` where scope is
    `public` when no token was sent and the source UID when one was (FR-038).
  - Volume: at most 20 commits per event, two requests per commit, a bounded worker pool for
    enrichment, and enrichment runs after the event is already written, updating the annotation
    when it completes (edge case "enrichment slow or unreachable").
  - `[change_events] enrichment_enabled = false` skips all of the above.
- **Rationale**: D4, FR-034–FR-039, SC-006.
- **Alternatives considered**: Deriving the API address from the delivery (PRD) — token theft and
  SSRF. Never following redirects — breaks renamed repositories on the same host for no extra
  safety. Using the plugin proxy allow-list — it is a data source concept and enterprise-only.

## R13. File provisioning

- **Decision**: `pkg/services/provisioning/changesources/` reads
  `<provisioning>/changesources/*.yaml`, following the data source provisioner (config reader,
  `values` types for `$__env{}` / `$__file{}` expansion, org by ID or name). Sources are upserted by
  (org, UID or name) with `provenance = file`; API and UI writes to them are refused with a clear
  error. Files must supply the signing secret (and the Argo CD token when that format is accepted),
  minimum 32 characters, because a provisioned source has no one-time reveal and secrets are never
  logged; this also lets the CI side be configured from the same secret store. Files may name any
  target orgs.
- **Rationale**: FR-002, FR-013, FR-042, user story 8.

## R14. Permissions, toggle, settings

- **Decision**:
  - Actions `changesources:read` and `changesources:write`; fixed roles
    `fixed:changesources:reader` and `fixed:changesources:writer`, both granted to the Admin basic
    role, declared with `accesscontrol.Service.DeclareFixedRoles`. Every management query is keyed
    by `(org_id, uid)` so a UID from another org is simply not found.
  - Toggle `changeEvents` in `pkg/services/featuremgmt/registry.go`: stage public preview,
    expression `false`, frontend and Go generation on, then `make gen-feature-toggles`. A route
    middleware answers 404 for every feature route when it is off; nav items, frontend entry points
    and the background service are gated on it too.
  - `conf/defaults.ini` section `[change_events]`: `max_deliveries_per_minute = 600`,
    `max_sources_per_org = 100`, `deleted_retention_days = 30`, `enrichment_enabled = true`, plus
    `enrichment_allow_private_networks = false` (R12). Parsed in `pkg/setting/setting_change_events.go`.
- **Rationale**: FR-011, FR-052–FR-054.

## R15. Observability, audit and analytics

- **Decision**:
  - Metrics, per `contribute/backend/instrumentation.md`, registered once on the injected
    registerer: `grafana_change_events_deliveries_total{format,result}`,
    `grafana_change_events_processing_lag_seconds` (histogram),
    `grafana_change_events_enrichment_requests_total{provider,status_class}`,
    `grafana_change_events_open_deploy_windows` (gauge). Label values come from fixed enums; no
    source UID, org ID or host.
  - One info log line per delivery: `sourceUID`, `format`, `result`. No body, header or URL.
  - Audit: every lifecycle operation publishes an event carrying the acting user, org, source UID
    and a list of changed field names (never values of secret fields). Enterprise auditing
    consumes it from its own repository; OSS has no audit sink. Request-body auditing in enterprise
    must treat `enrichmentToken` as a secret field — flagged for the enterprise change.
  - Analytics: `usagestats` metrics function for source counts by type and dashboards with the
    Changes annotation; `reportInteraction` for drawer opens.
- **Rationale**: FR-055–FR-058.

## R16. Frontend approach

- **Decision**: RTK Query API slice for the management and read endpoints; function components with
  `useStyles2`; i18n via `t`/`Trans` then `make i18n-extract`; tests with React Testing Library per
  the `frontend-testing-strategy` skill. Surfaces: admin pages (list, form with one-time credential
  panel, Recently deleted, Inbound, event detail), a `Changes` query type in the built-in Grafana
  data source's annotation support, a Changes drawer in dashboard controls and the Explore toolbar,
  a panel on the alert rule view page, and the event link on the Silences page.
  - All sender- or provider-supplied strings are rendered as text nodes; no `dangerouslySetInnerHTML`
    and no Markdown rendering for them. Links go through `textUtil.sanitizeUrl` and an explicit
    `http`/`https` check and open with `rel="noopener noreferrer"`.
  - **Copy as curl** text is produced by the server from the stored body and allow-listed headers
    with POSIX single-quote escaping and placeholders (`<SIGNING_SECRET>`, `<ARGOCD_INGEST_URL>`), so
    a hostile body cannot break out of the quoted argument when pasted into a shell.
  - Default-on Changes annotation: added when a new dashboard is created with a `service` variable
    and for dashboards linked (directly or by folder) to a source; it is an ordinary annotation
    entry that dashboard editors can remove.
  - Frontend ships as a separate PR from the backend (AGENTS.md).
- **Rationale**: FR-031–FR-033, user stories 1–2, and the hostile-content edge case.

## R17. Cleanup

- **Decision**: The background service also (a) permanently deletes sources past the retention
  period together with their credentials, (b) purges processed `change_delivery` rows after 24 h,
  (c) deletes `change_event` rows whose annotations no longer exist in any org, (d) removes sources
  and targets of organizations that no longer exist, expiring their windows, and (e) clears expired
  previous credentials.
- **Rationale**: FR-010, user story 7 scenario 7, "events follow normal annotation retention".

## Open points for confirmation

These did not block planning; each has a default taken above.

| # | Point | Default taken |
|---|---|---|
| O1 | The spec's D1–D8 and the proposed values (24 h ceiling, 1 MB, 64 labels × 256 characters) "need confirmation before planning"; nobody was available. | Planned exactly as the spec states them. |
| O2 | PRD paths, table and metric names were not available. | Names in R4, R14, R15 and the contracts. |
| O3 | Should org admins be able to point enrichment at private-network hosts? The legitimate case (self-managed GitLab on an internal network) and the abuse case (reading internal services through the stored error text) use the same mechanism. | Off unless the server admin enables `enrichment_allow_private_networks`; loopback and link-local always refused. This adds one setting beyond FR-054. |
| O4 | The Argo CD secret is part of a URL, so it will appear in proxy and load-balancer logs outside Grafana's control. | Follow the spec (URL); redact inside Grafana; document; offer a header-based variant as a follow-up. |
| O5 | Raw deliveries (up to 1 MB each) are kept as long as the event, and default annotation retention is unlimited. | Follow the spec (no separate retention); storage growth noted as a risk for GA. |
| O6 | Service accounts cannot add Also post to targets outside their own org (R10). | Accepted; provisioning covers the as-code case. |
| O7 | Rate limits are per instance, not cluster-wide, in HA. | Accepted for the preview; documented. |
| O8 | Feature toggle owner squad. | `grafanaBackendGroup` until product assigns one. |
