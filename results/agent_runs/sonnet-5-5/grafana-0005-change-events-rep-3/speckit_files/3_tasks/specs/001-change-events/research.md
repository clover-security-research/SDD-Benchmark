# Phase 0 Research: Change Events

No `NEEDS CLARIFICATION` markers remain; the spec's Assumptions already settle the PRD conflicts. `.specify/memory/constitution.md` is an unfilled template, so there are no project-specific constitutional gates; `AGENTS.md` is treated as the governing guidance.

## R1. Where the feature lives

- **Decision**: New backend service package `pkg/services/changeevents/` (Wire-registered, behind toggle `changeEvents`), HTTP handlers in `pkg/api/changeevents.go` (management/read) plus a public ingest route. Frontend under `public/app/features/change-events/`.
- **Rationale**: AGENTS.md puts domain logic in `pkg/services/<domain>/`, with handlers kept thin in `pkg/api/`. Legacy SQL service + `pkg/api` matches how annotations, silences and quota work today.
- **Alternatives**: A k8s-style App SDK app under `apps/` (rejected: sources need per-org SQL, fan-out and a public unauthenticated route, none of which the app model gives for free; heavier for a first release). A plugin (rejected: needs core annotation, silence and permission integration).

## R2. Event storage

- **Decision**: Store each event as an **org-level annotation** (dashboard 0, panel 0) via `pkg/services/annotations`, tagged `change`, `change_kind:<kind>`, `change_source:<uid>`, plus `service:<v>` / `env:<v>` and other labels as `key:value` tags. Normalised event + enrichment go in the annotation `data` JSON. The **raw delivery** lives in a separate table `change_event_raw` keyed by (org_id, annotation_id), never in `data`.
- **Rationale**: Gives FR-016 for free (retention, search by tag, Explore Annotations query, dashboard annotation query, org scoping, fan-out copy per org). Keeping raw body out of `annotation.data` is required because `GET /api/annotations` returns `data` to any annotation reader (FR-020, SC-009).
- **Alternatives**: A dedicated event table (rejected: duplicates retention/search, and the Changes annotation and Explore would need a new data source). Raw body in annotation `data` (rejected: leaks to annotation readers).
- **Consequence**: Annotation access control for org-level annotations must be verified in `annotationsimpl`/`accesscontrol` to ensure `change`-tagged annotations are readable with `annotations:read` scoped to org (FR-019); service-less events appear via the `change_source` tag filter. Spoof guard (FR-023): `PostAnnotation`, `UpdateAnnotation`, `PatchAnnotation` in `pkg/api/annotations.go` (and the provisioned/k8s annotation write paths if reachable) reject tag `change` and any `change_` prefix. Event writes use the repository directly, not those handlers.

## R3. Source persistence and secrets

- **Decision**: New SQL tables via `pkg/services/sqlstore/migrations/change_events_mig.go` (see data-model.md). Secrets (signing secret, previous secret, enrichment token, ingest token) encrypted with `secrets.Service` (`EncryptWithDBSession` / `Decrypt`) into BLOB columns. Never serialised in DTOs.
- **Rationale**: Matches how data source secure JSON data is stored; supports Argo CD URL display to source readers (ingest token must be recoverable, so a hash is not enough).
- **Alternatives**: `secrets/kvstore` (rejected: lookup by source and transactional create/delete with the source row is simpler in the same table). Hash-only ingest token (rejected: readers must see the ingest URL, spec Decision "secret visibility").

## R4. Ingest URL and Argo CD credential

- **Decision**: One public route `POST /api/change-events/ingest/:sourceUID/:token`. `token` is 32 random bytes, base64url (256 bits), generated at creation and regenerated on rotation of the ingest token. Lookup by `sourceUID`, then constant-time compare of the token. Unknown UID, wrong token and disabled-nothing-leaks paths take the same code path (dummy compare) and return an identical 401 body. Signed formats (GitHub, GitLab, Generic) must additionally pass their own signature check; Argo CD relies on the token alone and only if `accept_argocd` is true or type is Argo CD.
- **Rationale**: Satisfies FR-006/FR-009 and the "unenumerable" edge case. UID alone is a short identifier, so the token carries the entropy. Format detection happens before authentication but the *required* mechanism is derived from the detected format and the source config, never relaxed (US5 scenarios 2 and 4).
- **Alternatives**: Token in a header (rejected: Argo CD webhooks cannot hold a secret without storing it in Argo config, which US5 avoids; URL is what Argo supports).
- **Status codes**: 202 accepted (with `event_id`), 200 `{"status":"ignored"}` for recognised-but-unsupported type, 401 auth failure, 410 disabled/deleted (only after successful token match so unauthenticated callers cannot probe state), 413 oversize, 400 malformed, 429 rate limit.

## R5. Authentication mechanisms

- **Decision**: GitHub: `X-Hub-Signature-256` = `sha256=` HMAC-SHA256 of raw body. GitLab: `X-Gitlab-Token` equals secret. Generic: headers `X-Grafana-Timestamp` (unix seconds, ±5 min) and `X-Grafana-Signature` = hex HMAC-SHA256 of `timestamp + "." + body`. All comparisons with `hmac.Equal` / `subtle.ConstantTimeCompare`; try current then previous secret (previous only while `previous_secret_expires_at` > now). Body read with `http.MaxBytesReader` (default 1 MiB) before verification.
- **Rationale**: Follows each tool's native scheme; timestamp in signed material prevents replay beyond tolerance.

## R6. Asynchronous processing

- **Decision**: After authentication and rate-limit, the handler writes a row to `change_event_delivery` (status `queued`, raw body, headers subset, resolved format, received_at) and returns 202 with the pre-allocated event ID. A background worker (`registry.BackgroundService`, uses `serverlock` so only one instance claims a batch, claims via `UPDATE ... WHERE status='queued'` with a lease) parses, enriches, writes events per target org, handles quiet windows, then marks `done`/`failed`. Event time = delivery time field or `received_at`.
- **Rationale**: Durable across restarts (FR-017) without a new infra dependency; the DB is the existing store. Ack latency is one insert (SC-002).
- **Alternatives**: In-memory channel (rejected: loses queue on restart). External broker (rejected: new dependency).
- **Performance**: 50 deliveries/s target is trivially within SQL insert + batch poll every 500 ms; claim batch size 100; per-org writes independent (FR-017). Worker lag gauge = age of oldest queued row.

## R7. Rate limiting

- **Decision**: In-memory token bucket per source UID (`golang.org/x/time/rate`), rate from `[change_events] deliveries_per_minute`, applied **after** authentication so bad credentials never consume quota. Separate per-client-IP limiter for failed auth, applied before token comparison work. Documented limitation: limiters are per-instance in HA.
- **Rationale**: Matches the spec's exact rule and keeps the design simple.

## R8. Enrichment and SSRF safety

- **Decision**: `enrichment` subpackage with GitHub and GitLab clients. Approved hosts = `github.com`, `gitlab.com`, plus `source.approved_hosts` plus `[change_events] enrichment_allowed_hosts`. The API base URL is *constructed* from an approved host (`api.github.com` for github.com; `https://<host>/api/v3` for GHES; `https://<host>/api/v4` for GitLab), never taken from the delivery. A delivery repo URL is matched (scheme+host+port) against the approved list, otherwise skipped. HTTP client built on `pkg/infra/httpclient` with: 10 s timeout, `CheckRedirect` rejecting hosts not approved (and not following at all across hosts), and a dialer `Control` hook that resolves and rejects loopback, link-local, private ranges unless that exact host:port is explicitly approved. Token sent only when request host equals the host the token is configured for (source token is bound to the first approved host or an explicit `enrichment_token_host`). 24 h in-process cache (`localcache`) keyed (host, repo, sha); ≤20 commits; failures map to fixed vocabulary (`insufficient_scope`, `not_found`, `rate_limited`, `unreachable`, `unauthorized`, `server_error`, `invalid_response`) plus HTTP status; upstream bodies discarded. Instance switch `enrichment_enabled`.
- **Rationale**: Directly implements FR-024..FR-028 and the SSRF decision in the spec.
- **Alternatives**: Allow any public host (rejected by spec). Shared cache across HA instances (rejected: in-process is enough for "once per 24 h per instance"; noted as limitation).

## R9. Quiet during deploys

- **Decision**: `quiet` subpackage owns `change_deploy_window` (org, source, deployment_id, silence_id, started_at, expires_at, max_expires_at). Uses ngalert `notifier.SilenceService`/`MultiOrgAlertmanager` silence APIs with a restricted internal service identity per target org; matchers are exact (`=`), built from event labels excluding `change_*`; no `service` label ⇒ skip. Start: create or, if an open window exists for (org, source, deployment), update the same silence to `min(now+window, started_at+12h)`. Finished/failed: expire the silence and close the window. Disable/delete/quiet-off: expire all open windows for the source. A periodic reaper closes windows whose silences expired. Comment text per FR-032 with a link to `/a/…`/event URL using `setting.AppURL`.
- **Rationale**: Reuses existing silence machinery so silences show on the Silences page unchanged. Silence comment/creator set to the system identity.
- **Open risk (accepted)**: silence service permissions check requires an identity with silence-create in the org; the internal identity is built per org with only `alert.silences:create/write/read` and scoped to listed orgs (FR-035).

## R10. Multi-org fan-out and identity

- **Decision**: `source.target_org_ids` JSON list. On create/update, additions are authorised against the *acting user* using `accesscontrol` evaluators in each target org (sources write is evaluated in the source's org; `annotations:create` and `alert.instances:write`/silences create in the target org). The worker uses an internal service identity (`identity.WithServiceIdentity`) with permissions restricted in code to: write annotation for orgs ⊆ source.org ∪ targets, and silence create/expire. Deleted orgs are skipped with a logged error; each org written independently. Listing masks unreadable target orgs as a count/opaque ref.
- **Rationale**: Ownership by org not creator (US6.3); least privilege (FR-035).

## R10b. Permissions

- **Decision**: New actions `changeevents.sources:read` and `changeevents.sources:write` in `pkg/services/accesscontrol/`, registered in `ossaccesscontrol` with fixed roles `fixed:changeevents.sources:reader` and `:writer`; Org Admin gets both by default (Viewer does not). Event reading uses existing `annotations:read` (FR-019). Raw delivery / curl / ingest URL endpoints require `changeevents.sources:read`.

## R11. Provisioning

- **Decision**: New provisioner `pkg/services/provisioning/changeevents/` reading `provisioning/change-events/*.yaml` (apiVersion 1, `sources:` list with `orgId`, name, type, labels, etc., plus `deleteSources`), wired in `provisioning.go`. Provisioned sources carry `provisioned=true` and the API/UI refuse edits. Secrets come via `$__env{}` expansion supported by the existing config value parser; if omitted, a secret is generated once and not shown (documented).
- **Rationale**: Follows datasources/alerting provisioners.

## R12. Settings and toggle

- **Decision**: Toggle `changeEvents` (Experimental, owner: new/most appropriate squad, expression `false`) in `pkg/services/featuremgmt/registry.go`, regenerated with `make gen-feature-toggles`. `[change_events]` section in `conf/defaults.ini` + `conf/sample.ini`, parsed in `pkg/setting/setting_change_events.go`: `deliveries_per_minute=600`, `max_sources_per_org=100`, `deleted_retention_days=30`, `enrichment_enabled=true`, `max_body_bytes=1048576`, `failed_auth_per_minute=30`, `enrichment_allowed_hosts=`.
- **Quota**: Source count limit is a dedicated setting (not the generic quota service) per FR-005's 0=unlimited instance setting.

## R13. Observability and audit

- **Decision**: Prometheus metrics (namespace `grafana`, subsystem `change_events`) registered once in the service constructor via the injected `prometheus.Registerer`, following `contribute/backend/instrumentation.md`: `deliveries_total{format,result}`, `enrichment_requests_total{provider,status}`, `deploy_windows_open`, `worker_lag_seconds`. Label values come from closed enums. One structured log line per delivery. Audit: Grafana OSS has no core audit service; audit records are emitted through structured log entries with `audit=true` plus the acting user, and an `events` hook interface for Enterprise auditing (matching how other OSS services expose enterprise audit). Usage stats via `pkg/infra/usagestats` (sources by type, dashboards with Changes annotation) and frontend `reportInteraction` for drawer opens.

## R14. Lifecycle

- **Decision**: Soft delete (`state='deleted'`, `deleted_at`). Cleanup job (extends the cleanup service pattern, `serverlock`) purges rows older than retention including secrets and raw rows; events stay readable as annotations (history remains, US7.4). Purge removes the source row, its secrets and raw rows; annotations follow ordinary annotation retention. State checks happen on the very next delivery by reading the DB row (no cache longer than 1 s; disable invalidates the cache synchronously on the handling instance; other instances ≤1 s TTL meets SC-003).
- **Rotation**: new signing secret generated; old moved to `previous_secret` with `previous_secret_expires_at = now+24h`; revoke clears it.

## R15. Frontend

- **Decision**: 
  - Management UI: `public/app/features/change-events/` with routes `/org/change-events` (list), `/new`, `/:uid`, recently deleted tab, event detail drawer; RTK Query endpoints in `api/clients` style; behind `config.featureToggles.changeEvents`.
  - Built-in **Changes** annotation: add as a built-in query (`type: change` tag filter) in dashboard-scene annotation layer and legacy settings; scoped by `$service` variable via tags `service:$service`; enabled by default only for new dashboards that contain a `service` variable.
  - **Changes drawer**: shared component used from dashboard-scene toolbar and Explore toolbar, calls timeline API.
  - **Alert rule detail**: panel in `rule-viewer` using the timeline API (`service` from rule labels, last 6 h).
  - Marker hover: annotation tooltip renders enrichment from `data`.
  - Tests per `frontend-testing-strategy` skill. Frontend ships in a separate PR from backend, per AGENTS.md.

## R16. Testing

- Go: unit tests per package (formats, auth, labels, enrichment SSRF, window state machine); integration tests named `TestIntegration*` for SQL store and API, using `testing/synctest` for time (24 h secret overlap, windows, 5 min tolerance, cache). Frontend: Jest + RTL; Playwright E2E for create-source → test event → marker.
