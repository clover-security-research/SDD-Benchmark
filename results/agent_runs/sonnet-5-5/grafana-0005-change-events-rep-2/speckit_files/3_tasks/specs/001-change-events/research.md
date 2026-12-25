# Phase 0 Research: Change Events

All items below resolve what the plan's Technical Context left open. Decisions were made without stakeholder input.

## R1. Where to implement (legacy service vs app platform)
- **Decision**: Legacy Go service `pkg/services/changeevents`, routes in `pkg/api`, SQL via the sqlstore migrator.
- **Rationale**: Needs an unauthenticated per-source public route, synchronous 4xx/410/429 semantics, a DB-backed queue, cross-org silence writes and the existing `annotations.Repository`; all are first-class in the legacy stack. The spec asks for an HTTP API and file provisioning.
- **Alternatives**: App SDK app in `apps/` (K8s-style resources) — better long-term but adds codegen, unified-storage compatibility constraints (`pkg/storage/unified/AGENTS.md`) and no simple unauthenticated ingest path; rejected for this release.

## R2. Storing events
- **Decision**: Write via `annotations.Repository.Save/SaveMany` with `OrgID` set, `DashboardID/UID = 0` (org-wide), `Tags` = `change`, `change_kind:<kind>`, `service:<v>`, `env:<v>`, `change_source:<uid>`, and structured payload (links, commits, enrichment, source uid, delivery id) in `Data` JSON. Raw delivery is stored in the delivery table, not in annotation data, so readers of annotations never see it (FR-020).
- **Rationale**: FR-016, FR-019, retention inherits annotation cleanup, Explore/dashboards already read annotations. Tag values are sanitised (charset/length) before tagging; free-form values stay in `Data`.
- **Alternatives**: New events table + custom annotation datasource — breaks "any dashboard in the org" and retention reuse.
- **Note**: Because the annotation search permission model is dashboard-scoped (`annotationPermissionUpdate`), org-wide annotations are readable with `annotations:read` on the organisation scope; the timeline API filters by `change` tag and applies the same access filter. Verify in tasks with an integration test.

## R3. Ingest path and queue
- **Decision**: Route `POST /api/change-events/ingest/:sourceUID[/:addressToken]` (public, no session). Handler: size limit → source lookup (cached, state-aware) → format detection (FR-008) → reject if format not enabled → authenticate → per-source rate limit → compute dedup key → insert into `change_delivery` (status `pending`) → respond `202` with event id. A worker pool claims rows (`SELECT … FOR UPDATE SKIP LOCKED` where supported, otherwise optimistic `UPDATE … WHERE status='pending'` claim with a lease) and processes them.
- **Rationale**: Durable ack satisfies p99 < 150 ms (one insert), survives restarts, works across HA instances, and makes disable/delete semantics explicit: the worker re-reads source state per delivery (FR-035), discards `pending` rows on disable, and leaves rows `held` on delete (FR-036).
- **Alternatives**: In-memory channel — loses deliveries on restart and cannot be shared across instances; external broker — new dependency.
- **Dedup (FR-017)**: unique index on (`source_id`, `dedup_key`) where key = tool delivery ID (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, Generic `delivery_id`) else SHA-256 of body; duplicate insert returns the original event id with `200`.

## R4. Unknown-source vs bad-credential indistinguishability
- **Decision**: One generic `401` body and identical timing path: unknown UID runs a dummy HMAC against a fixed key before returning. A disabled source returns `410`, but only to requests carrying a credential valid for that source (including the Argo token); others get the same `401` (FR-013, Story 7).
- **Rationale**: Satisfies FR-013 and the edge case without leaking existence. Failed-auth attempts rate-limited per (client IP, source UID) and globally.
- **Alternatives**: Return 410 unconditionally — leaks that a UID once existed.

## R5. Held deliveries for deleted sources
- **Decision**: Authenticated deliveries to a deleted source are inserted with status `held`, capped per source (default 10 000 rows or 64 MiB, whichever first; beyond cap the delivery is refused `503` with Retry-After). Restore flips `held` → `pending` ordered by receive time; purge deletes them with the source. Cap values are settings.
- **Rationale**: Bounded hold required by FR-036/SC-008.

## R6. Authentication details
- GitHub: `X-Hub-Signature-256` HMAC-SHA256 over raw body; GitLab: `X-Gitlab-Token` equals secret; Generic: `X-Grafana-Signature: t=…,v1=…`, HMAC over `<t>.<body>`, |now−t| ≤ 5 min. All via `crypto/subtle`/`hmac.Equal`.
- Secret rotation: source holds `secret_current` and `secret_previous` + `previous_expires_at` (24 h default); verification tries both while valid; "revoke now" clears previous.
- Argo CD: per-source random address token (≥128 bits) in the path; stored hashed + encrypted (encrypted so admins with source-read can see address; hash for lookup). Opt-in flag `accept_argocd`. Path with token is redacted from request logs/metrics by a dedicated route name and a log-sanitising middleware path.
- Detection never downgrades: detect → check enabled-format set → authenticate with *that* format's mechanism only.

## R7. Enrichment client and cache
- **Decision**: Dedicated `http.Client` with a custom `DialContext` that resolves the host, rejects loopback/link-local/private/unspecified/metadata addresses unless the host entry is explicitly in the source's allow list, pins the dialled IP (anti-DNS-rebinding), disables redirects to other hosts (re-validates each hop), 10 s timeout, response size cap. Allowed hosts = github.com, gitlab.com, plus per-source entries (`scheme://host[:port]`). Token attached only after the host check. Error record = status code + fixed-vocabulary reason (mapped from status class), never remote body.
- **Cache**: existing `pkg/infra/remotecache` keyed by (host, repo, commit), TTL 24 h; in-flight de-duplication with `singleflight`.
- **Limits**: first 20 commits, concurrency 4 per event.
- **Provider choice**: by source type; Generic/Argo try GitLab then GitHub based on host.
- **Alternatives**: reuse `httpclientprovider` as-is — lacks IP validation; extend by adding a middleware-free custom transport instead.

## R8. Quiet during deploys
- **Decision**: `quiet` manager keeps `change_deploy_window` rows (source, org, deployment_id, silence_id, ends_at, started_at). `deploy.started`: no `service` label → skip and note on event; else create silence via `SilenceService.CreateSilence` using an internal service identity with only `alert.silences:create/write` in the target org; matchers = exact equality over labels excluding `change_*`; comment `Created by change source <name> for deployment <id>` plus event link (rendered as plain text in UI). Repeated started → update silence end to min(now+window, window_start+12 h). finished/failed → expire silence now, delete window. Disable/delete → expire all open windows.
- **Rationale**: Reuses alert-silence limits/validation and HA propagation. Missed expiry (restart) is covered by silence end time itself; a periodic reaper removes stale window rows.
- **Alternatives**: Mute timings — not per-deploy and need config edits.

## R9. Multi-org fan-out
- **Decision**: `target_org_ids` stored on the source; permission validated at save time via `accesscontrol` evaluation for the actor in each added org (`change.sources:write` or org-admin); picker endpoint lists only qualifying orgs. Worker writes per target independently; failures isolated and counted. Deleted org → skipped, counted. Writes use an internal service identity (`identity.WithServiceIdentity`) scoped to create annotation + silence only.
- **Idempotency**: per-target annotation carries `change_event_id`; a retried delivery checks existence first.

## R10. RBAC
- **Decision**: Actions `change.sources:read`, `change.sources:write`; scope `change.sources:uid:*`. Basic role Admin gets both; new fixed roles `fixed:change.sources:reader`, `fixed:change.sources:writer`. Reading events uses `annotations:read` only. Raw delivery, full enrichment error and curl are returned only when the caller also holds `change.sources:read` (server-side field filtering, not UI-only).
- **Pattern**: register like receivers in `pkg/services/accesscontrol/ossaccesscontrol` / ngalert accesscontrol.

## R11. Secrets
- **Decision**: Encrypt signing secrets, previous secret and enrichment token with `secrets.Service.Encrypt` (envelope encryption); store ciphertext columns. Never return plaintext after create/rotate; API DTOs have `hasEnrichmentToken` booleans. Purge nulls ciphertext columns before row deletion.

## R12. Lifecycle
- **Decision**: `state` ∈ active/disabled/deleted with `deleted_at`; a periodic job (`registry.BackgroundService`) purges expired deleted sources (retention setting, default 30 d), their held deliveries and windows. Restore requires unique name in org (409 with rename hint). Audit records through the existing audit logger/`log` structured entry with acting user (and enterprise auditing hook if present).

## R13. Provisioning
- **Decision**: YAML under `conf/provisioning/change-sources/`, reconciled by a new provisioner like other `pkg/services/provisioning/*` readers; secrets given as `$__file{}`/env-expanded values; provisioned sources are marked `provisioned` and read-only in UI/API; applies to any org.

## R14. Metrics and logging
- **Decision**: `grafana_change_events_deliveries_total{format,result}`, `…_worker_lag_seconds` (histogram), `…_enrichment_requests_total{provider,status_class}`, `…_open_deploy_windows` (gauge), `…_fanout_failures_total{reason}`, registered via the standard registry pattern; no source/org labels. One structured log line per delivery with source UID, format, result.

## R15. Frontend
- **Decision**: RTK Query endpoints in `public/app/features/change-events/api`; admin pages under `/admin/change-sources` (permission-gated nav); built-in annotation implemented as a scenes `AnnotationLayer` wrapper querying `/api/change-events/timeline` filtered by the dashboard `service` variable; drawer as a scenes `SceneDrawer`; Explore uses the `change` tag query against the existing annotations API; rule panel uses the timeline API with the rule's `service` label, last 6 h. All remote strings rendered as React text (no `dangerouslySetInnerHTML`); i18n via `t()`/`<Trans>`.
- **Default-on for new dashboards with `service` variable**: set in the new-dashboard creation path behind the toggle.
- **Explore graph markers**: off by default behind a user toggle (spec assumption).

## R16. Settings
- `[change_events]`: `deliveries_per_minute` (600), `max_sources_per_org` (100, 0 = unlimited), `deleted_retention_days` (30), `enrichment_enabled` (true), `max_body_bytes` (1 MiB), `held_max_deliveries`, `held_max_bytes`, `worker_count`.
