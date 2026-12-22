# Research: Change Events — Deploy and Change Markers from CI/CD Tools

**Feature**: `001-change-events` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every open point in the plan's Technical Context. Nobody was available to answer
questions, so each item records the decision taken, why, and what else was considered. Paths are relative
to the repository root.

---

## R1. API style: legacy REST + SQL vs. App SDK / unified storage resource

- **Decision**: Implement change sources and change events as a backend service in `pkg/services/changeevents/`
  with SQL tables (xorm migrations in `pkg/services/sqlstore/migrations/`) and legacy REST routes under
  `/api/change-sources` and `/api/change-events`, registered from the service through `routing.RouteRegister`
  (the same pattern `pkg/services/correlations/` uses for its legacy API).
- **Rationale**:
  - The ingest endpoint must be unauthenticated (FR-007) and look up a source by an unguessable ingest ID
    across all orgs. That is a legacy HTTP route (`middleware.NoAuth()`), not a Kubernetes-style namespaced resource.
  - The feature needs transactional state that is not a natural resource: deploy windows with
    optimistic updates (FR-038), dedupe keys with expiry (FR-015), an enrichment cache shared between HA replicas
    (FR-034) and a job table. These fit SQL tables next to the annotations store.
  - Events are annotations (FR-020). They are written through `annotations.Repository`, which already
    routes to the new annotation app (`apps/annotation`, `pkg/services/annotations/annotationsapi`) when that is
    enabled. Change events gain that migration for free.
  - The Terraform provider can manage sources through a plain REST API (FR-002), as it does for many other
    Grafana resources.
- **Alternatives considered**:
  - *App SDK app in `apps/changeevents` with unified storage*: matches the long-term direction (correlations and
    annotations are moving there) and would give "recently deleted" behaviour from unified storage. Rejected for the
    preview: unauthenticated ingest, secure values and cross-org fan-out need a lot of new plumbing, and
    `pkg/storage/unified/` has its own two-way compatibility rules (see `pkg/storage/unified/AGENTS.md`). The REST
    contract is shaped like a resource (`uid`, `spec`-like body, `/restore`) so it can move later.
  - *Store sources in `kvstore`*: no indexes, no unique constraint on `(org_id, name)`, no per-row versioning. Rejected.

## R2. Where events live and how one delivery maps to several orgs

- **Decision**: One delivery produces one **change event** (`change_event` row, `uid` returned to the tool) and
  one **org-wide annotation per target org** (the owner org plus every accepted Also-post-to org). The
  `change_event_target` table maps `(change_event_uid, org_id) → annotation_id`. The normalised event
  (kind, message, labels, links, commits, enrichment, source name, format) is stored in the annotation's `data`
  JSON so existing annotation APIs, retention and permission checks apply (FR-020). The raw body is stored only
  in `change_delivery` in the owner org (FR-027).
- **Rationale**: Annotations are per org; one annotation per org keeps read permissions unchanged
  (`annotations:read` with `annotations:type:organization`) and needs no cross-org reads. Keeping a canonical
  `change_event` row lets enrichment and deploy windows be processed once and then written to every target.
- **Annotation shape**: `dashboard_uid = ""`, `panel_id = 0` (org annotation), `epoch = epoch_end = event time`,
  `text = message`, `tags = ["change", "change_kind:<kind>", "change_source:<source uid>", "<k>:<v>" for every label]`.
  Tags use the existing `key:value` tag convention so Explore's Annotations query and `/api/annotations?tags=`
  work (FR-025). Total tag length is checked against `[annotations] tags_length` (default 500). When the label
  tags would exceed it, `service` and `env` are kept first and the rest are left out of tags but kept in `data`.
- **Retention**: These annotations have no dashboard and no alert, so the existing `[annotations.api]` cleanup
  settings apply to them. Deleting a source never deletes them (FR-049).
- **Alternatives considered**: A separate `change_event` store with its own read API. Rejected: it would duplicate
  retention, Explore search and RBAC, and the spec requires annotation behaviour.

## R3. Ingest route, ingest ID and HTTP answers

- **Decision**: `POST /api/change-events/ingest/{ingestId}` registered with `middleware.NoAuth()` (like other
  unauthenticated routes in `pkg/api/api.go`), CSRF-exempt because it is not cookie-authenticated. The `ingestId`
  is 24 random bytes from `crypto/rand`, base32 lower-case without padding (≈ 192 bits), separate from the
  source's `uid` (which appears in management URLs and may be shared).
- **Response codes** (see [contracts/ingest-api.md](./contracts/ingest-api.md)):
  `202 Accepted` with `{"eventId": ...}` or `{"ignored": true, "reason": ...}`; `401` bad or missing credential;
  `403` format not accepted by the source; `404` unknown ingest ID; `410 Gone` disabled or deleted source;
  `413` body over 1 MB; `429` with `Retry-After` over the rate limit; `400` unparseable body after authentication.
- **Order of checks** (security-relevant, fixed): read at most 1 MB + 1 byte → look up source by ingest ID →
  state check (410) → rate limit (429) → detect format (FR-008) → format allowed? (403) → authenticate with
  current, then previous secret (401) → dedupe → parse/map → record. Authentication always runs before parsing,
  so unsupported event types are acknowledged only after authentication (FR-012).
- **Unknown vs. gone**: Disabled and deleted sources answer 410 so CI tools stop retrying. Unknown IDs answer 404
  and the same generic body, so the answer does not reveal more than the URL itself.
- **Alternatives considered**: Putting the ingest ID in a header. Rejected: GitHub/GitLab webhooks can only set a URL
  and a secret.

## R4. Format detection and authentication per format

- **Decision** (FR-008, FR-009):

  | Format  | Detected by | Credential | Dedupe key |
  |---------|-------------|------------|------------|
  | GitHub  | `X-GitHub-Event` header present | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256(secret, body)>` | `X-GitHub-Delivery` (72 h) |
  | GitLab  | `X-Gitlab-Event` header present | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event-UUID`, else `Idempotency-Key` (72 h) |
  | Argo CD | `User-Agent` starts with `argocd-notifications` **or** top-level JSON `app` object | `X-Grafana-Change-Token: <secret>` | none (sync waves are deduped by the deploy window) |
  | Generic | anything else | `X-Grafana-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256(secret, "<t>.<body>")>`, `|now − t| ≤ 300 s` | SHA-256 of the `v1` value (5 min) |

- Comparisons use `crypto/hmac.Equal` / `crypto/subtle.ConstantTimeCompare`. Each credential is tried against the
  current secret and, if the previous secret has not expired or been revoked, the previous one (FR-010).
- Detection only chooses the parser and which credential is required. Every format requires a credential;
  there is no format that trusts the URL alone (spec Assumptions, Argo CD change).
- **Argo CD setup**: the setup instructions use a `service.webhook.grafana-changes` with
  `headers: [{name: X-Grafana-Change-Token, value: $grafana-change-token}]` where `$grafana-change-token` is a key
  in the `argocd-notifications-secret` Kubernetes Secret, so no secret is committed to Git (US6-4).
- **Dedupe storage**: `change_delivery_dedupe(source_id, dedupe_key, expires_at)` with a unique index; insert
  inside the recording transaction; a unique-violation means "already recorded" → `202` with the earlier event ID.
  Expired rows are removed by the cleanup job. 72 h for GitHub/GitLab covers their manual redelivery window.
- **Alternatives considered**: Generic Bearer token. Rejected: the PRD asked for a signed format with replay protection.

## R5. Event mapping per format (FR-017)

- **GitHub**:
  - `deployment` → `deploy.started`; deployment ID `github:<deployment.id>`; `env` label from `deployment.environment`; commit `deployment.sha`.
  - `deployment_status` → `success` ⇒ `deploy.finished`, `failure`/`error` ⇒ `deploy.failed`, `in_progress`/`queued` ⇒ `deploy.started`, other states ignored; same deployment ID.
  - `push` where `ref == "refs/heads/" + repository.default_branch` → `custom` with message from the head commit; commits from `commits[]` (first 20). Pushes to other branches are ignored (202).
  - `release` with `action == "published"` → `custom` with `release` label = tag name, message = release name.
  - Repository URL = `repository.html_url`; author = `sender.login`; link to deployment/release/compare URL.
- **GitLab**: `Deployment Hook` (`status` running ⇒ started, success ⇒ finished, failed/canceled ⇒ failed; ID `gitlab:<deployment_id>`; env from `environment`); `Push Hook` to `project.default_branch` → `custom`; `Release Hook` with `action == "create"` → `custom`. Repository URL = `project.web_url`.
- **Argo CD**: payload is the user's notification template. The shipped template (in setup instructions) sends
  a JSON object with `trigger` (set per trigger in the template, because Argo CD templates do not expose the
  trigger name), `app` (the Application object), `revision` and `repoURL` (see
  [contracts/ingest-api.md](./contracts/ingest-api.md)). Mapping by the `trigger` field: `on-sync-running` ⇒ `deploy.started`, `on-sync-succeeded`/`on-deployed` ⇒ `deploy.finished`,
  `on-sync-failed` ⇒ `deploy.failed`. Deployment ID `argocd:<app.metadata.name>:<sync revision>`. `service`
  defaults to the application name only if the delivery or source does not set it.
- **Generic**: body as in [contracts/ingest-api.md](./contracts/ingest-api.md); unknown kind ⇒ `custom`; empty
  message ⇒ generated as `"<kind> <service> <env>"` from available labels.
- **Decision on `push`**: map to `custom` (not `config.change`), because a push is not necessarily a config change;
  the `change_trigger=push` internal label distinguishes it. Kind list stays as in FR-016.
- Common limits: at most 20 commit references and 20 links are kept (extra dropped, `truncated` flags set);
  links whose scheme is not `http`/`https` are dropped (FR-021); labels whose key starts with `change_` in the
  delivery are dropped and noted (FR-018). Label keys must match `^[a-zA-Z_][a-zA-Z0-9_]*$` (Alertmanager label
  syntax, so silence matchers are valid), values ≤ 256 chars, ≤ 32 labels.

## R6. Fast acknowledgement and background processing (FR-011, SC-002)

- **Decision**: The request handler synchronously, in one SQL transaction, inserts the `change_event`, the raw
  `change_delivery`, the dedupe row, one annotation per target org and a `change_event_job` row
  (`kind = process`). Then it answers 202 and signals an in-process worker pool through a channel. The worker
  claims jobs with `UPDATE ... SET claimed_by, claimed_until WHERE id = ? AND (claimed_until IS NULL OR claimed_until < now)`
  so any HA replica can pick up jobs a crashed replica left behind. Jobs run deploy-window processing first
  (fast, affects paging) then enrichment, and update every target annotation's `data` when done.
- **Rationale**: The event ID must be in the answer, so the record has to exist before replying. A handful of
  inserts fits 150 ms p99. Enrichment (up to 20 × 2 provider calls, 10 s timeout each) cannot.
- **Annotation writes in one transaction**: the xorm annotation store supports `InTransaction` via `db.DB`. When
  annotations are served by the new annotation app (composite store), writes go through `annotations.Repository.SaveMany`
  after the SQL transaction commits; a job (`kind = fanout`) retries failed target writes. Both paths are covered by tests.
- **Concurrency**: worker pool size 8 per instance (constant, not a setting for preview). Worker lag is
  measured as `now − job.created` when a job is claimed (FR-051).
- **Alternatives considered**: In-memory queue only (lost on restart, no HA); Grafana Live/ngalert scheduler
  (wrong ownership). Rejected.

## R7. Quiet during deploys: silences (FR-036 … FR-041)

- **Decision**: Use `MultiOrgAlertmanager` from `pkg/services/ngalert/notifier` through a narrow interface
  defined in the change events package:
  `CreateSilence(ctx, orgID, models.Silence) (string, error)`, `UpdateSilence(...)`, `GetSilence(ctx, orgID, id)`,
  `DeleteSilence(ctx, orgID, id)` (which expires it). Wire injects `*notifier.MultiOrgAlertmanager` via
  `ngalert.AlertNG` (`ng.MultiOrgAlertmanager`).
- **Window state**: `change_deploy_window(org_id, source_id, deployment_id, silence_id, opened_at, ends_at, state, version)`,
  unique on `(org_id, source_id, deployment_id)`. Started: if no open window ⇒ create silence (`startsAt = now`,
  `endsAt = min(now + window, now + 6h)`) and insert; if open ⇒ `GetSilence`; if the silence is gone or expired
  (manual expiry, edge case) ⇒ create a new one; else `UpdateSilence` with `endsAt = min(now + window, opened_at + 6h)`.
  Finished/failed ⇒ `DeleteSilence` and mark the window closed. Updates use the `version` column for optimistic
  concurrency; on conflict the job retries.
- **Matchers**: one `=` matcher per event label, except labels starting with `change_` (FR-037). No silence when
  `service` is absent or the deployment ID is empty; the reason is written to the event (`quiet.skipped`).
- **Comment and link** (FR-040): `comment = "Created by change source <name> for deployment <id>"` followed by a
  space and the absolute event URL (`<root_url>/change-events/<eventUid>`), because Alertmanager silences have
  no separate link field and the Silences page shows the comment as text. `createdBy = "Change events"`.
- **Identity** (FR-046): calls are made with `identity.WithServiceIdentityContext(ctx, orgID, identity.WithServiceIdentityName("change-events"))`
  for the target org only. The worker only ever builds such contexts for the owner org and orgs with an
  `accepted` link that allows silences; this is the enforcement point and is unit-tested.
- **Org opt-in**: owner org always allows (the source owner turned the option on). Linked orgs only when the link
  has `allow_silences = true` (FR-043).
- **Expire on disable/delete/revoke** (FR-041): state change enqueues a `close_windows` job for the source (and org,
  for revocation).

## R8. Enrichment (FR-029 … FR-035)

- **HTTP client**: built from `httpclient.Provider` (`pkg/infra/httpclient`) so proxy settings, tracing and the
  standard user agent apply, with: `Timeout: 10s`; `CheckRedirect` returning `http.ErrUseLastResponse` for any
  redirect whose host/port/scheme differs from the request (FR-031); a custom `net.Dialer.Control` that rejects
  the resolved IP if it is loopback, link-local (incl. `169.254.169.254`), unspecified, multicast, or the IPv6
  metadata `fd00:ec2::254`, and also private (RFC 1918, ULA, CGNAT) unless `enrichment_allow_internal_hosts = true`.
  Checking at dial time (after DNS) defeats DNS-rebinding tricks. When an HTTP proxy is configured the proxy does
  the dial; the host-allow-list check still applies, and the docs note that internal-address blocking then depends
  on the proxy.
- **Allowed hosts** (FR-030): stored as origins `scheme://host[:port]` (bare host in input ⇒ `https://host`);
  defaults `https://github.com` (GitHub type) or `https://gitlab.com` (GitLab type); Generic/Argo CD default to both.
  The repository URL in the event is parsed; its origin must equal an allowed origin exactly or enrichment is
  skipped with `status = host_not_allowed` and **no request is made**. The token is attached only after this check.
- **API paths**: GitHub: `github.com` ⇒ `https://api.github.com`; any other host ⇒ `<origin>/api/v3` (GHES).
  `GET /repos/{owner}/{repo}/commits/{sha}` (title = first line of message, author, `stats.additions/deletions`),
  `GET /repos/{owner}/{repo}/commits/{sha}/pulls` (first PR number/title). GitLab: `<origin>/api/v4/projects/{url-encoded path}/repository/commits/{sha}?stats=true`
  and `.../repository/commits/{sha}/merge_requests`. Auth headers: GitHub `Authorization: Bearer <token>`, GitLab `PRIVATE-TOKEN: <token>`.
- **Provider choice** (FR-032): GitHub/GitLab sources use their provider; Generic/Argo CD try GitLab then GitHub
  conventions against the allowed origin, stopping at the first non-404 answer.
- **Errors** (FR-033): non-2xx ⇒ `status`, first 2 KB of body (sanitised to valid UTF-8, shown as text). Network errors ⇒ `status = 0` and a fixed message.
- **Cache** (FR-034): `change_enrichment_cache(source_id, origin, repo, sha, result_json, expires_at)`, unique on
  `(source_id, origin, repo, sha)`, 24 h TTL, both success and error results cached (errors for 10 min so a fixed
  token takes effect soon). `golang.org/x/sync/singleflight` within an instance avoids duplicate in-flight calls.
  Keyed per source, so one source's token never answers for another (US3-6).
- **Instance switch** (FR-035): `[change_events] enrichment_enabled = false` ⇒ result `status = disabled`.

## R9. Secrets and credentials

- **Decision**: Use `secrets.Service` (`pkg/services/secrets`, envelope encryption) to encrypt the signing
  secret, previous secret and enrichment token into `BLOB`/`TEXT` columns, with `EncryptionOptions` default scope.
  Generated secrets are 32 bytes from `crypto/rand`, base64url, prefixed `gcs_` so leaked values are recognisable
  by secret scanners.
- **Visibility** (FR-004, FR-005): the plaintext secret is returned only in the create and rotate responses;
  reads return `secretMasked` (`gcs_…` + last 4 chars) and `hasEnrichmentToken: bool`.
- **Rotation**: `previous_secret_enc` + `previous_secret_expires_at = now + 24h`, or cleared when `revokePrevious=true`.
- **Alternatives considered**: `apps/secret` secure values (needs the k8s API path; see R1); storing hashes only
  (impossible: HMAC verification needs the plaintext secret). Rejected.

## R10. Access control (FR-047, FR-048, FR-042)

- **Decision**: New actions `changesources:read`, `changesources:write`; scope `changesources:uid:<uid>` with
  `changesources:*` wildcard. Fixed roles `fixed:changesources:reader` (read) and `fixed:changesources:writer`
  (read + write) declared from the service (`DeclareFixedRoles`, as correlations does) and granted to the `Admin`
  basic role. Change event reads use existing `annotations:read` on `annotations:type:organization`, which
  Viewers already have (SC-004).
- **Cross-org check for Also post to**: for each target org the handler evaluates
  `changesources:write` for the requesting user **in that org**, using the same mechanism as
  `accesscontrol.AuthorizeInOrgMiddleware` (resolve the user's identity in the target org through `authn.Service`
  and evaluate). The org picker uses `/api/user/orgs` filtered by a batch check endpoint
  (`GET /api/change-sources/postable-orgs`).
- **Link acceptance**: `POST /api/change-sources/inbound/{linkId}/accept|revoke` authorised by `changesources:write`
  in the *target* org (the request's org).
- **Raw delivery**: `changesources:read` on the source scope in the source's owner org; the endpoint returns 404
  when called from any other org (FR-027).
- **Server admin provisioning**: file-based, no RBAC check (file access implies server admin).

## R11. Feature toggle, settings and limits

- **Toggle**: `changeEvents` in `pkg/services/featuremgmt/registry.go`, `Stage: FeatureStagePublicPreview`,
  `Owner: grafanaAlertingSquad` (closest owner of silences and annotations; to be re-assigned if a dedicated
  squad owns it), `FrontendOnly: false`, `Expression: "false"`. Run `make gen-feature-toggles`. Backend checks
  `features.IsEnabledGlobally(featuremgmt.FlagChangeEvents)` at route registration; when off, no routes or
  background workers are registered, and the frontend hides navigation and the drawer (`config.featureToggles.changeEvents`).
- **Settings** (`conf/defaults.ini`, `conf/sample.ini`, parsed in `pkg/setting/setting_change_events.go`):
  ```ini
  [change_events]
  max_deliveries_per_minute = 600
  max_sources_per_org = 100
  deleted_retention = 30d
  enrichment_enabled = true
  enrichment_allow_internal_hosts = false
  ```
- **Rate limit** (FR-014): per-source token bucket (`golang.org/x/time/rate`, burst = limit/6) held in an LRU
  map keyed by source ID. In HA each replica enforces the limit locally, so the effective limit is
  `limit × replicas`; this is documented and accepted for preview (a shared limiter would add a DB write per delivery).
- **Source limit** (FR-006): count of non-purged sources (including recently deleted, so delete+create cannot
  bypass it) checked in the create transaction.

## R12. Lifecycle: delete, restore, purge

- **Decision**: soft delete via `state = deleted`, `deleted_at`. `GET /api/change-sources?state=deleted` lists
  Recently deleted. Restore sets `state` back to the state before deletion (`active` or `disabled`, stored in
  `state_before_delete`). A background purge (in the change events service `Run` loop, hourly, under
  `serverlock` so one replica runs it) hard-deletes sources whose `deleted_at` is older than `deleted_retention`,
  together with their links, deploy windows, dedupe rows, cache rows and raw deliveries; it never deletes
  annotations or `change_event` rows (FR-049, FR-050). Raw deliveries otherwise follow annotation retention: the
  same job removes `change_delivery` rows whose annotation has been cleaned up.
- **Name uniqueness**: `(org_id, name)` unique among non-purged sources; restoring when another source took the
  name fails with 409 and the UI asks to rename.

## R13. Provisioning (US9)

- **Decision**: New provisioner `pkg/services/provisioning/changesources/` reading
  `<provisioning>/changesources/*.yaml` (same loader style as `provisioning/datasources`), invoked from
  `ProvisioningServiceImpl` when the toggle is on. File format in [contracts/provisioning.md](./contracts/provisioning.md).
  The secret is required in the file (env interpolation, `$__env{…}`/`${VAR}` supported by the existing values
  package), because the tool needs to know it and the file is the source of truth. Provisioned sources have
  `provisioned = true`; the API returns 403 for edits/rotation/deletion of provisioned sources. `alsoPostTo`
  links from files are created as `accepted` with `allow_silences` as declared, `requested_by = 0` (system).
  Sources removed from files are deleted (soft) when `deleteSources` lists them, as in datasource provisioning.

## R14. Auditing, logging, metrics

- **Audit** (FR-053): every mutating route is a named route handler; Grafana Enterprise's auditing middleware records
  them with the acting user. In OSS the service writes one structured info line on logger `change-events.audit`
  with `action`, `sourceUID`, `orgID`, `actorUID` (no secrets). Link accept/revoke are routes too.
- **Delivery log** (FR-052): logger `change-events.ingest`, one info line per delivery:
  `ingestId` truncated to 8 chars + source UID, `format`, `result`, `status`, `duration`. Never headers, bodies,
  secrets or signatures.
- **Metrics** (FR-051), registered with `promauto.With(reg)` on the injected `prometheus.Registerer`, full names written out:
  - `grafana_change_events_deliveries_total{format, result}` (counter; `result` ∈ accepted, ignored, duplicate,
    unauthorized, forbidden_format, gone, not_found, too_large, rate_limited, bad_request, error)
  - `grafana_change_events_worker_lag_seconds` (histogram)
  - `grafana_change_events_enrichment_requests_total{provider, status_class}` (`provider` ∈ github, gitlab; `status_class` ∈ 2xx, 4xx, 5xx, network, blocked, cached)
  - `grafana_change_events_open_deploy_windows` (gauge, refreshed from SQL by the worker every minute)
  No per-source or per-org labels.

## R15. Frontend

- **Location**: `public/app/features/change-events/` with RTK Query API slice (`api/changeEventsApi.ts`, using
  `createApi` + `createBaseQuery` like other features), pages registered in `public/app/routes/routes.tsx`
  under `/admin/change-events` and nav entry under Administration → General (backend nav in
  `pkg/services/navtree/navtreeimpl/admin.go`, gated by toggle and `changesources:read`).
- **Changes annotation** (FR-022): a new Grafana datasource annotation query type `changes`
  (alongside `Dashboard`/`Tags` in `public/app/plugins/datasource/grafana/`), which calls `GET /api/change-events`
  with `service=$service&env=$env&includeUnlabelled=true` and maps events to annotation events. Tags-based
  queries cannot express "service matches OR no service label", so a dedicated type is needed. Default enablement:
  when a new dashboard is first saved with a `service` variable, the dashboard-scene serializer adds the
  annotation (`builtIn: 0`, `enable: true`, name "Changes"); for dashboards in linked folders/dashboards the
  scene adds a non-persisted layer at load time after `GET /api/change-events/dashboard-coverage?dashboardUid=`
  returns `covered: true`, so the dashboard JSON is not changed.
- **Changes drawer** (FR-023): a toolbar button next to the time picker in dashboard-scene
  (`public/app/features/dashboard-scene/scene/NavToolbarActions.tsx`) and Explore toolbar; opens a `Drawer`
  listing `GET /api/change-events` results with free-text filter; event detail in the drawer.
- **Alert rule detail** (FR-024): new "Changes in the last 6h" section in
  `public/app/features/alerting/unified/components/rule-viewer/` (Details tab), shown when the rule has a
  `service` label and the toggle is on; follows `public/app/features/alerting/unified/AGENTS.md`.
- **Text safety** (FR-021): all event text rendered as React text nodes; raw delivery via `<CodeEditor readOnly>`
  / `<pre>` with `JSON.stringify(JSON.parse(body), null, 2)` (falls back to raw text); links rendered with
  `textUtil.sanitizeUrl` and only if `http(s):`.
- **i18n**: all strings via `t()`/`<Trans>`; run `make i18n-extract`.
- **E2E selectors**: added via `@grafana/e2e-selectors` for the source form, drawer and detail.

## R16. Testing approach

- **Go unit tests** per package (format detection, signatures incl. constant-time paths and previous-secret
  window, mapping fixtures from recorded deliveries in `testdata/`, label merge/lock rules, URL/link filtering,
  SSRF dialer, cache keying, window math) using `testing/synctest` for time-based logic (5-minute skew,
  24 h rotation, 6 h cap) instead of sleeps.
- **Go integration tests** `TestIntegration*` for the SQL store (all DB backends) and the HTTP ingest path with
  a real Alertmanager (`pkg/tests/api/changeevents/`), following the backend style guide.
- **Security tests** (SC-003): table-driven test that for every format × {no credential, wrong credential,
  other source's secret, spoofed format on single-format source, disabled, deleted, expired previous secret,
  revoked previous secret} asserts no rows are written.
- **Frontend**: Jest + React Testing Library per `frontend-testing-strategy` skill; Playwright e2e for the
  source creation → test event → drawer flow.

## R17. Backend/frontend PR split

- Per `AGENTS.md`, backend and frontend ship in separate PRs. Backend first (toggle, store, API, ingest,
  workers, provisioning), then frontend (admin pages, annotation type, drawer, rule panel). The API contract in
  `contracts/` is the boundary.
