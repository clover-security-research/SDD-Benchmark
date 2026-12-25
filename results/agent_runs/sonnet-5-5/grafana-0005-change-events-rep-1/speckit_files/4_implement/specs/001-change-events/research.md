# Research: Change Events

No `NEEDS CLARIFICATION` markers remained in the spec; the items below record design decisions made from repository inspection.

## R1 — Where events are stored
- **Decision**: Write events as org-level annotations via `annotations.Repository.SaveMany` with tags `change`, `kind:<kind>`, `service:<v>`, `env:<v>`, `source:<uid>`; structured payload (labels, links, commits, enrichment, deployment ID, source UID, received time) in `Item.Data`. The raw delivery is stored under a distinct restricted key in `Data`.
- **Rationale**: Spec says no new event storage; reuses retention (FR-016), Explore tag search, annotation RBAC read (FR-020). Annotation table lacks custom columns, so `Data` JSON carries the rest.
- **Alternatives**: New `change_event` table (rejected: duplicates retention/permissions, violates assumption); unified-storage resource (rejected: extra compatibility burden).
- **Consequence**: the existing annotations API would return `Data` including the raw delivery to any reader. The change-event write path therefore stores the raw delivery in a separate `change_event_raw` table (keyed by org + annotation ID) rather than in `Data`, and the timeline endpoint joins it only for source-readers (FR-025). Event deletion via the annotations API leaves orphan rows that the cleanup job removes.

## R2 — Sources and deploy windows persistence
- **Decision**: New SQL tables `change_source`, `change_deploy_window`, `change_event_raw` via `pkg/services/sqlstore/migrations`; store behind an interface in `changeevents/store`.
- **Rationale**: Soft delete, per-org uniqueness, and cross-instance deploy-window state need transactional storage. Migration IDs golden test must be updated.
- **Alternatives**: KV store/secrets kvstore (no unique constraints/indices); app-platform resource (not required, more machinery).

## R3 — Secret storage
- **Decision**: Encrypt signing secret (current/previous), Argo CD URL token and enrichment token with `secrets.Service.Encrypt` (`EncryptWithCache`-free) into `*_enc` blob columns. Signing secret and Argo token are returned only by the source-read endpoint; enrichment token never returned (FR-024). Never include in logs/audit payloads.
- **Rationale**: Existing envelope encryption with key rotation. Authenticating needs the plaintext, so hashing is impossible for HMAC/GitHub verification; Argo token and GitLab token are compared in constant time after decrypt. A small in-memory cache of decrypted secrets keyed by (source UID, row version) avoids a decrypt per delivery.

## R4 — Intake route and routing
- **Decision**: `POST /api/change-events/ingest/:sourceUID` registered as an unauthenticated route (no session, like other webhook-style endpoints) with its own handler; Argo CD token supplied as `?token=` or path segment `…/:sourceUID/:argoToken`. Path form chosen so tokens are not logged in query strings by proxies configured to strip queries; access-log scrubbing for this route is added.
- **Rationale**: FR-008 requires a token separate from the source UID. Format is detected per FR-005 but the source's enabled-format set gates it, and credentials are verified for the *detected* format against the source's secrets (so claiming "argocd" on a GitHub-only source fails with the same response as bad credentials).
- **Response codes**: 202 accepted (also for authenticated-but-unsupported events), 401 for bad/missing credentials or unknown source (identical body/timing), 410 for a disabled source after the delivery authenticates (see R5), 413 oversize, 415/400 non-JSON, 429 rate limited.

## R5 — Order of checks, disabled sources, unknown sources
- **Decision**: Unknown source → 401 (indistinguishable from bad credential). Disabled sources must return "gone" (FR-021) yet not reveal existence; to reconcile, 410 is returned only after the delivery **authenticates** (the secret checks still run against stored secrets for disabled sources). Deleted sources are rejected with the same 401 as unknown (FR-023) and write nothing.
- **Rationale**: Avoids enumeration while satisfying spec. Disabled/deleted both write nothing (SC-003).

## R6 — Rate limiting without letting unauthenticated traffic starve senders
- **Decision**: Two-stage limiting. (1) A small global/IP-keyed limiter and body-size cap before authentication, bounded map with LRU eviction; (2) per-source `rate.Limiter` (default 600/min, `[change_events] max_deliveries_per_minute`) charged only **after** successful authentication. Queue admission happens only after authentication, bounded by queue capacity, returning 429/503 when full.
- **Rationale**: FR-011/FR-032. Per-instance limiter in v1 (documented); sources are not shared across instances for limiter state.
- **Alternatives**: DB/remote-cache distributed limiter (deferred).

## R7 — Async processing
- **Decision**: In-process bounded channel plus worker pool as a `registry.BackgroundService`. Handler validates, authenticates, builds normalized events, enqueues one job per target org and returns 202 with event ID immediately. Workers enrich, write the annotation, then run deploy-window logic. Event ID is a UUID assigned at intake and stored in `Data`, so the ack ID matches the stored event.
- **Rationale**: SC-002 latency; matches how other Grafana background work runs. Jobs lost on crash are acceptable for v1 (CI tools retry; documented); metrics expose queue lag.
- **Ordering**: To make events visible quickly, the annotation is written first without enrichment and updated with enrichment when it completes (`Repository.Update`), so enrichment latency never delays visibility (FR-017, SC-002).

## R8 — Enrichment and SSRF safety
- **Decision**: Providers: GitHub REST (`/repos/{o}/{r}/commits/{sha}`, `/commits/{sha}/pulls`), GitLab REST (`/projects/:id/repository/commits/:sha`, `/merge_requests`). Host policy: public `github.com`/`gitlab.com` implicitly; any other host must appear in the source's `allowedHosts` (host[:port], optional `http` opt-in per entry). The request host is chosen from the allow-list by matching the delivery's repo URL host; no match → record `skipped: blocked host` and make no request. Custom `net.Dialer.Control` rejects loopback/link-local/metadata/private IPs resolved at connect time (defeats DNS rebinding) unless that exact host is allow-listed; redirects are not followed across hosts. Errors map to a fixed enum (`unauthorized|not_found|timeout|blocked_host|rate_limited|server_error|other`) plus status class.
- **Cache**: 24 h, key `(host, repo, sha)`, with singleflight to guarantee one outbound call for concurrent deliveries (SC-007). Uses the existing `remotecache`/in-memory cache abstraction available to services.
- **Alternatives**: Using the existing datasource HTTP proxy settings — rejected, unrelated trust model.

## R9 — Quiet during deploys
- **Decision**: `deploywindow` package uses `notifier.SilenceService`-level store (`SilenceStore`) through an internal service identity (`identity.WithServiceIdentity`) in each target org. `deploy.started` creates a silence with exact-match (non-regex, equal) matchers from labels excluding `change_*`, requires `service` (FR-031); window row `(org, source, deployment_id)` stores silence ID, `ends_at`, `hard_cap_at` (first start + 24 h). Repeat start updates the silence end to `min(now+window, hard_cap_at)`. `finished`/`failed` expires it. A sweeper (server-lock protected) reconciles windows whose silences were removed, and expires windows for sources disabled/deleted (FR-034). Comment text per FR-034 with the event link.
- **Rationale**: Reuses alerting silences. Window state in DB keeps HA instances consistent; operations on a given window are serialised using a unique key + optimistic update.
- **Open concern**: silence creation APIs require a requester; implementation will add a narrow internal method rather than faking a user.

## R10 — Authorization model
- **Decision**: New RBAC actions `changesources:read` and `changesources:write` (scope `changesources:uid:*`); fixed roles `fixed:changesources:reader`/`writer`; basic role Admin gets writer. Timeline/event reads use existing `annotations:read`. Also-post-to validation (FR-027) checks, for each target org, the acting user's `annotations:create` (and `alert.instances.external:write`/silence-create when quiet mode is on) via per-org evaluation (`accesscontrol.Service` with the user's permissions in that org), on create, update, restore; provisioning skips the per-user check.
- **Alternatives**: Reusing alerting/dashboards permissions only — rejected, spec requires dedicated roles.

## R11 — Provisioning
- **Decision**: YAML under `conf/provisioning/change_sources/` read by a provisioner modelled on `provisioning/alerting` (`apiVersion`, `sources:` with `orgId`, name-keyed upsert, `deleteSources`). Secrets in provisioning files support env interpolation.

## R12 — Metrics, logging, audit
- **Decision**: Counters/gauges registered through `prometheus.Registerer` in `ProvideService`: `grafana_change_events_deliveries_total{format,result}`, `…_queue_lag_seconds`, `…_enrichment_requests_total{provider,status}`, `…_open_deploy_windows`. No source UID label. One structured info log per delivery. Audit events through the existing audit/auditing hook mechanism for create/update/delete/restore/rotate with acting user, never secret values.

## R13 — Frontend
- **Decision**: RTK Query endpoints over the contracts; management pages under `/connections/change-sources` (feature-toggle guarded nav); the built-in "Changes" annotation implemented as a default annotation query using tag `change` plus `service:$service` matching (and service-less events) — implemented by a dedicated timeline-backed annotation provider so service-less events are included; Changes drawer as a scene drawer toolbar action next to the time picker and an Explore toolbar button; rule viewer panel calling the timeline endpoint with `from=now-6h&service=<label>`.
- **Alternatives**: Plain tag annotation query (cannot express "matching OR service-less" in one query).

## R14 — Settings
- **Decision**: `[change_events]` section: `max_deliveries_per_minute=600`, `max_sources_per_org=0`, `deleted_source_retention_days=30`, `enrichment_enabled=true`, plus implementation-only `max_delivery_bytes=1048576`, `worker_queue_size`, `worker_count`.
