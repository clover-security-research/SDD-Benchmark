# Phase 0 Research: Change Events

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available to answer questions, so every item below is a decision taken from the specification and from what the repository already does. Each one lists the alternatives that were weighed. Items marked **Review** change or touch code owned by another squad and should be confirmed with that squad during implementation.

No `NEEDS CLARIFICATION` items remain in the Technical Context.

---

## R1. Where the backend lives

- **Decision**: A new legacy-style domain service, `pkg/services/changeevents/`, provided through Wire, registering its HTTP routes on `routing.RouteRegister`, with SQL tables created through `pkg/services/sqlstore/migrations/`. It follows `pkg/services/correlations/` (service + `api.go` + `database.go` + `models.go` + `accesscontrol.go`), split into sub-packages because it is larger.
- **Rationale**: The feature needs an unauthenticated ingest route, envelope-encrypted secrets, a cross-organization background writer, the in-process alerting silence service and the annotation repository. All of those live in `pkg/services/` and are reachable through Wire. `AGENTS.md` asks for business logic in `pkg/services/<domain>/` and for following surrounding patterns.
- **Alternatives considered**:
  - *App SDK app under `apps/` with a Kubernetes-style resource*: namespaced resources map badly onto "Also post to" (one source writing into several organizations), the ingest address needs no Grafana identity, and secrets would need the new secret app. More moving parts for a public preview. Rejected for now; the HTTP API is shaped so a later resource API can wrap the same service.
  - *Handlers in `pkg/api/`*: against the repository's "not in API handlers" rule.

## R2. Where events are stored

- **Decision**: Two records per event and organization:
  1. a row in a new `change_event` table, which is the authoritative record (kind, labels, links, commits, enrichment, source, format, test flag) and what every Change Events surface reads;
  2. an organization-level annotation (no dashboard) written through `annotations.Repository`, tagged `change`, `change_kind:<kind>`, `change_source:<source uid>`, `change_event:<event uid>` and one `key:value` tag per label. This is the "change marker" of FR-024 and what the generic annotations query finds (FR-030).

  The raw delivery body is stored once, on the `change_delivery` row, never in the annotation.
- **Rationale**: FR-026 and FR-040 forbid returning the raw body or the provider's error text through the annotation listing, so they cannot live in `annotation.data`. FR-025 says an ordinary annotation must never be presented as a change event, so Change Events surfaces cannot trust tags alone; they need a table that only the ingest path writes. The annotation satisfies "existing annotation storage", annotation retention and the `change` tag search.
- **Alternatives considered**:
  - *Annotation only, details in `annotation.data`*: leaks restricted fields to every annotation reader and makes forging possible for anyone with `annotations:create`.
  - *Own table only, no annotation*: breaks FR-024 and FR-030 and the spec's storage assumption.

## R3. Writing markers while the annotation API migration is in progress

- **Decision**: Write and delete markers through the same migration-aware repository the HTTP API uses (`annotationsapi.NewMigrationRepository`). That value is currently built inline in `pkg/api/http_server.go`; the plan moves its construction into a Wire provider so `HTTPServer` and `changeevents` share one instance.
- **Rationale**: With `[annotations.app_platform] api_migration_phase = proxy-all`, user annotations are read from the new store only. A marker written straight to the legacy store would be invisible to tag searches on such instances.
- **Alternatives considered**: Injecting the plain legacy `annotations.Repository` (what ngalert and public dashboards do) — simpler, but wrong in `proxy-all`. **Review** with the dashboards squad.

## R4. Preventing forged or edited change events (FR-025)

- **Decision**:
  - Change Events surfaces (built-in Changes annotation, Changes drawer, alert rule panel, timeline API) read `change_event`, never tags.
  - With the toggle on, ordinary annotation writes reject reserved tags: the tag `change` and any tag whose key starts with `change_`. A shared helper in `pkg/services/annotations` is called from `PostAnnotation`, `UpdateAnnotation`, `PatchAnnotation`, `PostGraphiteAnnotation` in `pkg/api/annotations.go` and from the validation in `pkg/registry/apps/annotation/k8s_adapter.go`.
  - Update, patch and delete of an annotation that is a change marker through the ordinary annotation API is refused; event deletion goes through the Change Events API (source management permission).
  - With the toggle off nothing changes (FR-066).
- **Rationale**: Covers both the legacy API and the new annotation API with one rule, and keeps the generic `change` tag search trustworthy for annotations created after the toggle is turned on.
- **Known limitation**: annotations a user tagged `change` before the toggle was enabled stay in generic tag search results. They never appear on a Change Events surface. To be stated in the docs.
- **Alternatives considered**: A reserved annotation `type` column value — the column is slated for removal and is not carried by the new annotation API.

## R5. Accepting deliveries: queue, acknowledgement and replay protection

- **Decision**: The ingest handler does the minimum synchronously (limit, read, recognise, authenticate, state check, map, validate) and then inserts one `change_delivery` row with status `pending`. Background workers in the same service claim pending rows (lease columns `claimed_by`, `claimed_until`), write the events and mark the row `processed`. The ingesting instance wakes its workers through an in-process signal; a 1 s poll is the fallback and lets other instances in an HA setup pick up work.
- **Rationale**: FR-015 needs a quick acknowledgement with an event identifier and later processing; SC-002 needs p99 under 150 ms and visibility within 5 s. One insert is cheap, survives restarts, works in HA without a new dependency, and the same row gives:
  - replay protection (FR-017) through a unique index on `(source_id, dedupe_key)`;
  - the raw body for **View raw delivery**;
  - a way to discard accepted-but-unwritten deliveries when a source is disabled or deleted (FR-018): delete its pending rows.
- **Alternatives considered**:
  - *In-memory channel*: loses accepted deliveries on restart and cannot be drained by another instance.
  - *Synchronous write in the request*: annotation write, fan-out and silence creation would sit inside the 150 ms budget.
  - *NATS / Redis stream*: not available on every installation.

## R6. Making "disable" dependable (FR-015, FR-018, SC-004)

- **Decision**:
  - Ingest reads the source row from the database on every request (one indexed lookup, no cache), so the first delivery after a disable is refused.
  - The worker re-checks state inside a database transaction that locks the source row, verifies `state = active` and that each target organization is still listed, inserts the `change_event` rows and marks the delivery processed. Disable, delete and "remove organization" take the same lock, then delete the source's pending deliveries and end its deploy windows.
  - Marker annotations and silences are only ever created for a committed `change_event` row, and the step that creates them re-reads the source state first.
- **Rationale**: The authoritative record is gated transactionally. The annotation and the silence cannot be part of that transaction (they may be written through another API server and the Alertmanager), so they follow the committed row and re-check.
- **Alternatives considered**: An in-process per-source mutex — does not hold across HA instances.

## R7. Format recognition and authentication (FR-010 to FR-013)

- **Decision**:
  - Two routes: the ordinary ingest address `POST /api/change-events/ingest/:sourceUID` and the Argo CD address `POST /api/change-events/ingest/:sourceUID/argocd/:addressSecret`.
  - Recognition, limited to formats enabled on the source, in this order: `X-GitHub-Event` header → GitHub; `X-Gitlab-Event` header → GitLab; request on the Argo CD route → Argo CD; otherwise Generic. Body shape and `User-Agent` are never looked at. A request on the ordinary address can never be Argo CD.
  - Authentication per format: GitHub `X-Hub-Signature-256` (HMAC-SHA256 of the body); GitLab `X-Gitlab-Token`; Generic `X-Grafana-Timestamp` + `X-Grafana-Signature: v1=<hex HMAC-SHA256(secret, timestamp + "." + body)>` with a ±5 minute window; Argo CD the address secret in the path. All comparisons use `crypto/hmac.Equal` or `crypto/subtle` over fixed-length digests. Current and still-valid previous secrets are both tried.
  - Unknown source, wrong credential, format not enabled: the same `401` body, with a dummy HMAC computed for unknown sources so timing does not distinguish them. Disabled or deleted source: `410`, but only after authentication succeeded, so an unauthenticated caller cannot learn a source's state.
- **Rationale**: Matches spec deviations 2 and 3. Using the route rather than the body to mark Argo CD removes any way to "claim" a weaker format.
- **Alternatives considered**: A query-string secret for Argo CD — still in the address, more likely to be copied into logs by intermediaries, and no simpler. A custom header for Argo CD — rejected by the spec (design partners cannot set one).

## R8. Keeping the Argo CD address secret out of logs and traces (FR-004, FR-064)

- **Decision**: The request logger (`pkg/middleware/loggermw/logger.go`) logs `r.URL.Path`. The plan adds redaction for the Argo CD ingest route so the last path segment is logged as `:addressSecret`; the same is applied to the URL attribute set by the tracing middleware. The feature's own per-delivery log line logs the source UID, format and result only.
- **Rationale**: Without this the secret would be written to the server log on every Argo CD delivery.
- **Residual risk**: Reverse proxies in front of Grafana log full request paths. The setup instructions tell the user to store the address like a password (spec, story 6); the docs will add the proxy-log note. **Review** with the backend platform squad for the middleware change.

## R9. Limits before authentication (FR-016)

- **Decision**: An in-memory token bucket per source (`[change_events] ingest_rate_limit_per_minute`, default 600) and a per-client-IP bucket for requests naming an unknown source (`unknown_source_rate_limit_per_minute`, default 60), both built on `golang.org/x/time/rate` with a bounded bucket map, as `pkg/registry/apis/provisioning/webhooks/ratelimit.go` does. The body is read through `http.MaxBytesReader` (`max_body_bytes`, default 1 MiB). Order: rate limit → body read → recognition → authentication.
- **Rationale**: No new dependency, existing pattern, bounded memory. In HA the limit is per instance; this is documented with the setting.
- **Alternatives considered**: A shared limiter in the remote cache — a cache round trip per delivery, and Grafana has no such limiter today.

## R10. Secrets (FR-004, FR-005)

- **Decision**: Signing secret, Argo CD address secret and enrichment token are encrypted with `secrets.Service` (envelope encryption, as data sources and SSO settings do) and stored in dedicated columns; each of the first two has a `current` value, a `previous` value and `previous_expires_at`. Encryption happens outside database transactions, as the service's interface requires. Secrets are generated with `crypto/rand` (32 bytes, base62). DTOs returned by list/read/export have no secret fields at all; the plaintext appears only in the create and rotate responses. A second rotation overwrites `previous`, so at most two are valid.
- **Rationale**: The signing secret must be recoverable to compute HMACs. The spec asks for the Argo CD secret to be "stored encrypted", so it uses the same columns and rotation code rather than a one-way hash.
- **Alternatives considered**: The new secret app (`apps/secret`) — not enabled on all installations yet. Hash-only storage for the Argo CD secret — stronger at rest, but a second code path and a literal departure from FR-004.

## R11. Enrichment and outgoing requests (FR-035 to FR-042)

- **Decision**:
  - Each source has a list of allowed repository hosts (`host`, optional `port`, `provider`, `allow_insecure_http`). The host (and port) in a commit reference is only used to *select* an entry by exact match; the request URL is built from the entry (`api.github.com` for `github.com`, `<host>/api/v3` for GitHub Enterprise Server, `<host>/api/v4` for GitLab). Repository path and commit SHA are validated against strict patterns and path-escaped. No match → category `host_not_allowed`, no request.
  - A dedicated `http.Client`: `net.Dialer.Control` rejects loopback, private, link-local (including cloud metadata), unspecified, CGNAT and IPv6 unique-local addresses at connect time unless the host is listed in `[change_events] enrichment_private_hosts`; no environment proxy; `CheckRedirect` refuses any redirect that changes scheme, host or port; 10 s timeout per request; response read through a 1 MiB `io.LimitReader`; provider error text truncated to 2 KB.
  - The token is attached only to requests built for a listed host.
  - Results are cached for 24 hours in `remotecache` under a key that contains the source ID and the token revision, with in-process `singleflight`, so ten deployments of one commit through one source cause one fetch (SC-009) and nothing is shared across sources (FR-041).
  - Enrichment runs after the marker is written, so it never delays visibility.
- **Rationale**: Spec deviations 5, 6 and 9. Checking in the dialer's `Control` hook is the only place that sees the address actually connected to (FR-038), which defeats DNS rebinding. `apps/provisioning/pkg/repository/url_validator.go` has the same block list but validates before connecting; its IP predicate is reused as the reference.
- **Decision on proxies**: The environment HTTP proxy is not used, because with a proxy the dialer sees the proxy's address and the connect-time check would be meaningless. Installations that can only reach their Git host through a proxy cannot use enrichment in the preview. **Review** before general availability.
- **Alternatives considered**: `pkg/infra/httpclient` provider — built for data source proxies, follows redirects and honours proxies by default; more to switch off than to build.

## R12. Quiet during deploys (FR-043 to FR-048, FR-052, FR-055)

- **Decision**:
  - A small interface in `changeevents/deploywindow` is implemented by an adapter over ngalert's `notifier.SilenceService`, which `AlertNG` will expose. Silences are created, extended (update `endsAt`) and expired through it.
  - The caller is a `identity.StaticRequester` built for one organization with only the silence read/create/write actions — not `identity.WithServiceIdentity`, which is a Grafana admin with every permission.
  - A `change_deploy_window` row links (source, organization, deployment identifier) to the silence ID and holds `first_opened_at`, `ends_at` and state. Ending a window looks the silence up through this row only, so one source can never end another's silence or a hand-made one.
  - The 8-hour cumulative limit is counted from `first_opened_at` for that (source, organization, deployment identifier), including re-opening after a finish.
  - The silence's matchers are equality matchers for every event label except `change_*`; creation is refused unless a `service` matcher is present and the deployment identifier is non-empty. Comment: `Created by change source <name> for deployment <id>`; created-by: `change-events`.
  - Turning the setting on requires the acting user to hold `alert.silences:create` in the owning organization and, per target organization, in that organization; the result is stored per target (`deploy_windows` flag and who enabled it). Later edits by users without rights there can only clear the flag.
  - A reconciler ends windows whose source was disabled, deleted, had the setting turned off or lost the target organization, and marks windows whose silence was ended by hand.
- **Rationale**: Uses the authorised silence service rather than reaching into the Alertmanager, keeps FR-055's "only that source's own windows" enforceable by construction. Requiring silence permission in the owning organization too is the safer reading of FR-052.
- **Link to the event (FR-047)**: the silence model has no link field, so the Silences UI asks `GET /api/change-events/deploy-windows/by-silence/:silenceId` and renders a link to the event when one is returned. **Review** with the alerting squad (new exported accessor on `AlertNG`, small UI addition).
- **Alternatives considered**: Mute timings — time-of-day based, not label/instant based. Calling `MultiOrgAlertmanager` directly — skips silence authorisation and limits.

## R13. Cross-organization authorisation (FR-049 to FR-054)

- **Decision**: For every organization added to Also post to, the service resolves the caller's identity in that organization with `authn.Service.ResolveIdentity` and evaluates `changeevents.sources:write` there with `accesscontrol.AccessControl` (the mechanism behind `AuthorizeInOrgMiddleware`). Any unknown or unauthorised organization rejects the whole request before anything is written. Organizations already on the list may be kept or removed by any manager of the source. The grant is stored on the target row (`added_by`, `added_at`); the writer never consults the user again, so fan-out survives staff changes. The picker endpoint returns only organizations that pass the same check. Target organization admins get `incoming-sources` list and remove endpoints that expose name, owning organization and the deploy-window flag only.
- **Rationale**: Spec deviation 4; server-side on every route (UI, API, tokens). Service account tokens belong to one organization and therefore cannot add others.
- **Alternatives considered**: Membership check (the PRD) — lets a Viewer write into an organization.

## R14. Permissions and roles (FR-058, FR-059)

- **Decision**: Actions `changeevents.sources:read` and `changeevents.sources:write`, scope `changeevents.sources:uid:<uid>`. Fixed roles `fixed:changeevents.sources:reader` and `fixed:changeevents.sources:writer`, both granted to `Admin`, declared with `DeclareFixedRoles` from the service's provider. Reading events uses the existing `annotations:read` with the organization annotation scope.
- **Rationale**: Naming follows existing action/scope conventions in `pkg/services/accesscontrol/models.go`.

## R15. Limits and configuration (FR-006, FR-062)

- **Decision**: A new `[change_events]` section read in `pkg/setting/setting_change_events.go`, defaults in `conf/defaults.ini` and commented in `conf/sample.ini`. The per-organization source limit is a plain setting (`max_sources_per_org`, default 100, 0 = unlimited) checked at create and restore.
- **Alternatives considered**: The quota service (as correlations does) — the spec defines a single instance setting, and quota adds per-org/per-user overrides nobody asked for.

## R16. Feature toggles (FR-019, FR-061)

- **Decision**: `changeEvents` (public preview, expression `false`, generated for Go and frontend) gates route registration, background workers, the nav entry and all UI. `changeEventsExploreGraph` (frontend, off) gates markers on the Explore graph, per the spec's assumption. Both are added in `pkg/services/featuremgmt/registry.go` and generated with `make gen-feature-toggles`. Migrations run regardless of the toggle, as elsewhere in Grafana.

## R17. Retention and lifecycle (FR-024, FR-056, FR-057)

- **Decision**:
  - Markers are ordinary API annotations, so `[annotations.api]` retention removes them. A cleanup job in the service applies the same `max_age` and `max_annotations_to_keep` to `change_event` and removes `change_delivery` rows (raw bodies) that no longer have an event.
  - Delete is a soft delete (`state = deleted`, `deleted_at`); the row keeps its secrets, settings, hosts and targets. Name uniqueness uses a `name_key` column that equals the name while the source is live and a tombstone value once deleted, so the name can be reused; restore asks for a new name if it is taken (`409`).
  - A purge job removes sources deleted more than `deleted_retention_days` ago together with secrets, hosts, targets, links and windows. Events keep a denormalised source UID and name and stay until annotation retention removes them.
  - Jobs run under `serverlock` so only one instance does the work.

## R18. Provisioning (FR-002, FR-060)

- **Decision**: `pkg/services/provisioning/changesources/` reads YAML from `<provisioning>/change-sources/`, modelled on the data source provisioner (config reader, `values` types for environment interpolation, `deleteSources`). It is called from `ProvisioningServiceImpl` next to `ProvisionDatasources`. The signing secret (and the Argo CD address secret, if that format is enabled) must be supplied in the file, normally as `$ENV_VAR`. Provisioned sources carry `provisioned = true` and every mutating API call on them returns `403` with "managed by provisioning". Also post to in a file is the server admin's authority (SC-006).
- **Alternatives considered**: Generating secrets for provisioned sources — nobody would ever see them.

## R19. Frontend structure and surfaces

- **Decision**: A new feature folder `public/app/features/change-events/` with an RTK Query API slice (pattern of `publicDashboardApi.ts`), admin pages, the Changes drawer and shared event components. Integration points:
  - Admin pages and routes: `public/app/routes/routes.tsx` (toggle-gated) and a nav entry from `pkg/services/navtree/navtreeimpl/admin.go` under Administration.
  - Built-in Changes annotation: a new `GrafanaAnnotationType.Changes` in the built-in Grafana data source (`public/app/plugins/datasource/grafana/`), which calls the timeline API with the interpolated `service` variable. Added by default when a new dashboard that has a `service` variable is first saved, and applied at load time (not persisted) when the dashboard or a parent folder is linked from a source, unless the dashboard has its own saved Changes annotation.
  - Changes drawer button: `DashboardControls.tsx` (next to the time picker) and `ExploreToolbar.tsx`.
  - Alert rule panel: `public/app/features/alerting/unified/components/rule-viewer/`, following that directory's `AGENTS.md`.
  - Silences: event link in the silence detail components.
- **Rationale**: Reuses the annotation layer machinery for markers and tooltips, so dashboards need no new rendering code.
- **Alternatives considered**: A new data source plugin for changes — more surface for the same result. Persisting the annotation into linked dashboards on the server — rewrites dashboards the user did not open and bumps versions.

## R20. Plain-text display (FR-034)

- **Decision**: Delivery and enrichment text is rendered as React text nodes only; no Markdown, no `dangerouslySetInnerHTML`. Links are rendered only if their scheme is `http` or `https`, checked on the server at ingest (others are rejected) and again in the UI. Because existing annotation tooltips render annotation text as sanitised HTML, the marker annotation's `text` and the text produced by the Changes annotation layer are HTML-escaped before they leave the service; the unescaped message is kept in `change_event`.

## R21. Public dashboards and snapshots (FR-032)

- **Decision**: `FindAnnotations` in `pkg/services/publicdashboards/internal/service/query.go` skips annotation queries of type `changes` and drops any result carrying the `change` tag. The frontend does not add the Changes layer or the drawer button on public dashboards, and the Changes layer is left out when a snapshot is built.
- **Rationale**: A tag-type annotation with the tag `change` would otherwise expose markers through the public dashboard's service identity.

## R22. Observability and audit (FR-063 to FR-065)

- **Decision**:
  - Metrics, registered on the injected `prometheus.Registerer` and named per `contribute/backend/instrumentation.md`: `grafana_changeevents_deliveries_total{format,result}`, `grafana_changeevents_processing_lag_seconds` (histogram), `grafana_changeevents_enrichment_requests_total{provider,outcome}`, `grafana_changeevents_deploy_windows_open` (gauge). All label values come from fixed enumerations.
  - One info-level log line per delivery from logger `changeevents.ingest` with `sourceUID`, `format`, `result`.
  - Every management action goes through an authenticated `/api/change-events/...` route, which is what the audit logging of editions that have it records, with the acting user. In addition, logger `changeevents.audit` writes one line per action with the user, the source UID and the names of the changed fields (never values).
  - Usage statistics through `usagestats.Service.RegisterMetricsFunc`: number of sources by type only.

## R23. Testing approach

- **Decision**: Go unit tests beside the code; `testing/synctest` for everything time-based (timestamp window, rotation overlap, rate limiting, window expiry, cache TTL, job schedules); `TestIntegration*` tests for the SQL store so they run on the database matrix; `httptest` servers for enrichment providers, including redirect and private-address cases. Frontend tests with Jest and React Testing Library following the `frontend-testing-strategy` skill; Playwright only for the create-source-and-see-event journey. Security requirements (SC-003 to SC-007) each get a named negative test.

## R24. Delivery in pull requests

- **Decision**: Backend and frontend ship in separate pull requests (`AGENTS.md`). Suggested order: toggle + settings + migrations + sources API; ingest + processor + markers; timeline API + annotation guards + public dashboard filter; enrichment; deploy windows; fan-out; provisioning; then the frontend slices (admin, annotation + drawer, alerting, silences). Nothing is pushed without human approval.

## R25. Labels derived from tool payloads (FR-021, FR-022)

- **Decision**: GitHub, GitLab and Argo CD payloads have no `labels` object, so two labels are derived from them: `env` from the tool's environment name (GitHub and GitLab deployments) and `service` from the repository short name (GitHub, GitLab) or the application name (Argo CD). Precedence, lowest to highest: derived labels, the source's default labels, labels sent explicitly in a Generic delivery. Nothing else is derived.
- **Rationale**: A deploy window's matchers are all of the event's labels (FR-044), so every extra automatic label would make silences match fewer alerts. Letting the source's defaults override derived values lets a manager pin `service` or `env` for a repository whose name differs from the service name. FR-022's rule (delivery wins over defaults) is kept for labels the sender states explicitly.
- **Alternatives considered**: Treating derived labels as delivery labels — a default `service` could then never apply to a GitHub source. Deriving more (`repo`, `branch`, `actor`) — breaks silence matching; that information goes into the message and commit references instead.
