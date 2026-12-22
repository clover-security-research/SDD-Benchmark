# Research: Change Events

**Feature**: `001-change-events` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

Every decision below was made without stakeholder input (nobody was available). Each item states the
decision, why it was chosen and what else was considered. The codebase facts cited were checked in this
checkout.

---

## R1. Where the backend lives and which API style to use

- **Decision**: A new legacy-style domain service `pkg/services/changeevents/` (Wire-provided,
  registered as a background service), with HTTP routes registered through `routing.RouteRegister` under
  `/api/change-events/...`, persisted in new SQL tables via `pkg/services/sqlstore/migrations/`. It follows
  the shape of `pkg/services/correlations/` (`api.go`, `accesscontrol.go`, `database.go`, `models.go`,
  provisioning provider).
- **Rationale**: The feature needs (a) an unauthenticated ingest endpoint whose authentication is the
  sender's signature, (b) cross-org permission checks when editing a source's target orgs, (c) secrets
  encrypted with `secrets.Service`, (d) writes into the annotations repository and the multi-org
  Alertmanager. All of these are straightforward in a legacy service and awkward in an App SDK resource
  served through the aggregated k8s API (no anonymous sub-resource, cross-namespace authz, write-only
  secret fields need `secure` values). Correlations, short URLs and annotations all started this way.
- **Alternatives considered**:
  - *App SDK app under `apps/changeevents` with a `ChangeSource` kind*: better long-term (Terraform and
    GitOps get k8s semantics for free) but blocks on an anonymous ingest sub-resource and secure values;
    deferred to a follow-up once the legacy API is stable. The REST model below is deliberately resource-
    shaped (uid, name, spec-like fields) so a later kind can mirror it.
  - *Extending `/api/annotations`*: rejected; FR-058 requires the annotations API stay unchanged.

## R2. Feature toggle name

- **Decision**: Register `changeEvents` in `pkg/services/featuremgmt/registry.go`, `Stage:
  FeatureStagePublicPreview`, `Expression: "false"`, `Generate: Generate{LegacyGo: true, LegacyFrontend:
  true, React: true}`; run `make gen-feature-toggles`.
- **Rationale**: The spec and PRD fix the public name `changeEvents` (it is the `custom.ini` key users will
  type). `contribute/feature-toggles.md` says legacy-named flags keep a legacy target to satisfy the naming
  check, and that renaming a flag drops user overrides — so we keep the documented name rather than
  `changeEvents.enabled`.
- **Alternatives considered**: `grafana.changeEvents` per the new `component.featureName` convention —
  rejected because it contradicts the spec's user-facing name.

## R3. How change events are stored

- **Decision**: Each change event is written **once per target org** as an org-level annotation through
  `annotations.Repository.Save` (`dashboard_id=0`, `dashboard_uid=""`, `panel_id=0`), with tags `change`,
  `change_kind:<kind>`, `change_source:<sourceUID>`, `service:<v>`, `env:<v>` plus every other merged label as
  `<key>:<value>`. Normalised, non-sensitive fields (kind, deployment id, links, commits, enrichment,
  verification status, source name) go into annotation `data`. The **raw delivery body and request headers
  are stored only in a new `change_event` table**, never in annotation `data`.
- **Rationale**: Reusing annotations gives retention (`annotations.CleanupSettings.API`), the existing
  annotation read permission (FR-024), Explore's Annotations query and panel rendering for free (FR-022).
  `GET /api/annotations` returns `data` to anyone with `annotations:read`, so storing the raw body there would
  violate FR-030 / US3-AC3 ("raw body is not returned to them by any read path"). Splitting the raw body into
  a side table guarded by `changesources:read` satisfies both.
- **Tag length**: `tag.key` is `VARCHAR(100)`, `tag.value` `VARCHAR(512)` (`tag_mig.go`). Labels whose key
  exceeds 100 or value exceeds 512 bytes, or labels beyond the 30th, are dropped and listed in
  `data.droppedLabels`.
- **Alternatives considered**: a separate change-event store with its own query path — rejected, it
  duplicates retention/permissions and fails FR-022.

## R4. Ingest endpoint, authentication and format detection

- **Decision**: `POST /api/change-events/ingest/:sourceUID` registered **without** `middleware.ReqSignedIn`
  (the request carries no Grafana credential). Handler order is fixed and cheap-first:
  1. toggle off → 404; 2. `http.MaxBytesReader(5 MiB)` → 413; 3. look up source by UID (unknown → 404,
  disabled/deleted → 410, identical body "not found"/"gone" only); 4. per-source rate limit → 429 with
  `Retry-After`; 5. detect format from headers/body (FR-010 order); 6. authenticate with that format's
  mechanism against current **and** (if within 24 h of rotation) previous secret using
  `hmac.Equal`/`subtle.ConstantTimeCompare` → 401; 7. parse/map → 400 (malformed/unknown Generic kind) or
  202 ignored; 8. dedup; 9. enqueue job rows in one transaction → 202 accepted.
- **Authentication per format** (FR-011): GitHub `X-Hub-Signature-256: sha256=<hex HMAC(body)>`; GitLab
  `X-Gitlab-Token == secret`; Generic `X-Grafana-Change-Timestamp` (unix seconds, |now−ts| ≤ 300 s) and
  `X-Grafana-Change-Signature: v1=<hex HMAC(secret, ts + "." + body)>`; Argo CD
  `X-Grafana-Change-Secret == secret`. URL-only Argo CD only when the source's `allowUnverifiedArgoCD` is on,
  and then **only** for the Argo CD format — the detected format never lowers the bar for other formats
  (US5-AC5): a request that carries an `X-GitHub-Event` header is always GitHub-authenticated.
- **Argo CD detection on the body** (`app` object) needs the body to be read; detection happens after the
  size limit, so this is bounded. Headers are checked first.
- **CSRF / context handler**: the route has no session cookie dependency; the existing CSRF middleware only
  applies to cookie-authenticated requests. The handler ignores `c.SignedInUser` entirely and acts as a
  service identity (R9).
- **Unknown vs disabled**: The spec requires 404 for unknown and 410 for disabled/deleted. Source UIDs are
  22-char random (≥128 bits) so 410 vs 404 doesn't help enumeration.
- **Alternatives considered**: putting the secret in the URL — rejected (URL is shown to readers and in
  Copy as curl). Reusing `go-github`'s `ValidatePayload` — acceptable for GitHub; we implement HMAC directly
  so all four formats share one constant-time helper and one test table.

## R5. Durable asynchronous processing ("exactly once per target org")

- **Decision**: A DB-backed job queue. The ingest handler, inside one SQL transaction, inserts the
  `change_delivery` row (accepted) and one `change_event_job` row per target org (owning org + current
  target list, FR-048 — the list is re-read per delivery). A background worker in the same service polls
  (`SELECT … WHERE state='pending' AND next_attempt_at<=now ORDER BY id LIMIT n`), claims each row with a
  conditional `UPDATE … SET state='running', claimed_by, claimed_at WHERE id=? AND state='pending'`
  (rows-affected = 1 wins), and processes it. Exactly-once is enforced by a unique index on
  `change_event(delivery_id, org_id)`; the annotation insert and the `change_event` insert happen in one
  transaction, so a crash before commit is retried and a crash after commit is detected by the unique
  index and the job is just marked done. Stale `running` rows older than 2 min are reset to `pending`.
  Retries use exponential backoff up to the window length for silence operations (spec edge case) and up to
  10 attempts for annotation writes.
- **Rationale**: Works for SQLite/MySQL/Postgres and HA (multiple Grafana replicas) without new
  infrastructure; survives restarts (FR-017). Polling interval 500 ms keeps SC-002's 5 s visibility.
- **Alternatives considered**: in-memory channel (loses work on restart), `serverlock` per job (too coarse,
  serialises all work), Redis/NATS (new dependency, not available in OSS defaults).

## R6. Deduplication and replay

- **Decision**: A `change_delivery_dedup` table with unique `(source_id, dedup_key)` and `expires_at`.
  Keys: GitHub `gh:<X-GitHub-Delivery>`, GitLab `gl:<X-Gitlab-Event-UUID>` (24 h); Generic
  `gen:<signature hex>` (5 min). Insert is done in the ingest transaction; a unique-violation returns 202
  "duplicate" without enqueuing. Expired rows are pruned by the cleanup loop.
- **Rationale**: The existing provisioning `replayCache` (`pkg/registry/apis/provisioning/webhooks/
  webhook_replay.go`) is in-memory and per-replica; in HA a redelivery can hit another replica. A DB
  constraint is HA-safe and atomic.
- **Alternatives considered**: kvstore (`pkg/infra/kvstore`) — no atomic insert-if-absent with TTL.

## R7. Rate limiting

- **Decision**: Per-source token bucket (`golang.org/x/time/rate`, already a dependency), `max_deliveries_
  per_minute` (default 600) with burst = limit/6, held in a bounded LRU keyed by source UID (pattern from
  `pkg/registry/apis/provisioning/webhooks/ratelimit.go`). The limit is **per Grafana replica**; documented.
- **Alternatives considered**: DB-backed counters — too expensive on the hot path (SC-002 p99 < 150 ms).

## R8. Secrets

- **Decision**: Signing secret (32 random bytes, base64url, prefixed `gce_`), previous secret and
  enrichment token are encrypted with `secrets.Service.Encrypt(ctx, payload, secrets.WithoutScope())` and
  stored as BLOBs on `change_source`. Encryption happens **before** opening the DB transaction (the
  interface comment forbids encrypting inside a transaction). Decrypted secrets are cached in-process for
  60 s keyed by source id + `updated` to keep ingest fast; cache is invalidated on update/rotate/delete on
  the local replica and naturally expires on others (≤60 s; rotation's 24 h overlap absorbs this, and
  "Rotate now and revoke previous" documents the ≤60 s propagation).
- **Alternatives considered**: the new secrets-manager app (`apps/secret`, secure values) — not yet the
  pattern used by legacy services; revisit with the App SDK migration (R1).

## R9. Background identity and writing into orgs

- **Decision**: The worker writes annotations by calling `annotations.Repository.Save` directly (as the
  alerting state-history annotation writer does), with `UserID=0`, so no user is involved (FR-046). Silences
  are created through `notifier.MultiOrgAlertmanager.CreateSilence/UpdateSilence/DeleteSilence(ctx, orgID,
  …)`. The worker only accepts `orgID`s that come from the job row, which was built from the source's owning
  org and stored target list (FR-048). No service account or token is created.
- **Rationale**: Minimal privileges by construction: the code path has no way to address an org that isn't
  on the source.

## R10. Quiet during deploys (silences)

- **Decision**: On a verified `deploy.started` with a `service` label and Quiet on, per target org: look up
  `change_deploy_window` by `(org_id, source_id, deployment_id)`. If an open row exists and its silence is
  still active (`GetSilence`), `UpdateSilence` with `endsAt = now + window`; otherwise create a new silence
  (`startsAt=now`, `endsAt=now+window`, `createdBy="Grafana Change Events"`, comment "Created by change
  source *<name>* for deployment *<id>* — <event link>", matchers = one `=` matcher per merged label except
  `change_*`). On `deploy.finished/failed` from the same source/deployment, `DeleteSilence` (expires it) and
  close the row. Without `deployment_id` a one-shot silence is created and no window row is kept open.
  Out-of-order: a `started` whose event time + window ≤ now opens nothing; a `finished` with no open window
  is a no-op.
- **Safety invariants** (SC-005): matcher set must contain `service`; `endsAt − startsAt ≤ window ≤ 2 h`;
  unverified events never reach this code. These are asserted in a single `buildSilence` function covered by
  table tests.
- **Identification**: `createdBy` + comment prefix; the window table stores the silence id.
- **Alternatives considered**: mute timings / managed routes — they are config changes (slow, versioned),
  not ephemeral; silences are the right primitive.

## R11. Enrichment and SSRF protection

- **Decision**: Enrichment runs as a separate job type after the event is written. Allowed hosts =
  `{github.com, gitlab.com}` ∪ source.`enrichmentHosts` (each `scheme://host[:port]`). API base:
  github.com → `https://api.github.com`, gitlab.com → `https://gitlab.com/api/v4`; listed hosts →
  `<scheme>://<host:port>/api/v3` (GitHub type) or `/api/v4` (GitLab type), Generic/Argo CD try GitLab then
  GitHub. HTTP client: `httpclient.Provider` (instance proxy/TLS, FR-035) with a custom
  `net.Dialer.Control` that rejects private/loopback/link-local/unspecified IPs **at connect time**
  (defeats DNS rebinding) unless the host is explicitly listed, and a `CheckRedirect` that rejects any
  redirect whose `scheme://host:port` is not in the allowed set. 10 s timeout. Responses are read with a
  1 MiB cap; error reasons are truncated to 2 KB, non-printable stripped, and token-like strings
  (`gh[pousr]_…`, `glpat-…`, `Bearer …`, the source token itself) redacted.
- **Provider clients**: hand-written minimal REST calls (commit, PRs-for-commit / MRs-for-commit). The repo
  already vendors `go-github/v82` and `gitlab.com/gitlab-org/api/client-go`; we use them only for response
  types if convenient, so the transport stays ours.
- **Cache**: `change_enrichment_cache` table keyed by `(api_base, repo, sha, token_fingerprint)` where
  `token_fingerprint = HMAC-SHA256(instance secret_key, token)` or empty for unauthenticated; TTL 24 h
  (FR-037, SC-007). At most 20 commits/event (FR-032).
- **Instance switch**: `[change_events] enrichment_enabled=false` → no enrichment jobs enqueued.

## R12. Permissions (RBAC)

- **Decision**: Actions `changesources:read`, `changesources:write`; scopes `changesources:*`,
  `changesources:uid:<uid>`. Fixed roles `fixed:changesources:reader` (read) and
  `fixed:changesources:writer` (read+write), granted to basic role `Admin`; declared via
  `accesscontrol.Service.DeclareFixedRoles`. Reading events uses existing `annotations:read` with
  `annotations:type:organization` scope. Cross-org target validation uses
  `accesscontrol.Service.SearchUserPermissions(ctx, targetOrgID, SearchOptions{UserID, Action:
  "changesources:write"})` for each newly added org at save time (FR-045). Provisioning bypasses (server
  admin).
- **Incoming postings** (FR-047): a target-org admin (holding `changesources:write` in that org) may call
  `DELETE /api/change-events/incoming/:sourceUID` which removes only their org from the source's targets.

## R13. Frontend placement

- **Decision**: New feature folder `public/app/features/change-events/` with: admin pages (list, new/edit,
  source detail with recent deliveries, recently deleted, incoming), `ChangesDrawer` component, event
  detail, raw-delivery viewer and Copy-as-curl builder, RTK Query API slice. Hooks into existing surfaces:
  - Admin nav: `pkg/services/navtree/navtreeimpl/admin.go` ("Change events" under Administration → General),
    route in `public/app/routes/routes.tsx`.
  - Built-in **Changes** annotation: new `GrafanaAnnotationType.Changes = 'changes'` in
    `public/app/plugins/datasource/grafana/types.ts`, executed against the timeline API, editor option in the
    Grafana datasource annotation editor; default enablement in dashboard-scene serialization
    (`public/app/features/dashboard-scene/serialization/annotations.ts`) for new dashboards with a `service`
    variable or linked to a source.
  - Drawer button: dashboard toolbar (`public/app/features/dashboard-scene/scene/new-toolbar/` and
    `NavToolbarActions.tsx`) and `public/app/features/explore/ExploreToolbar.tsx`.
  - Alert rule detail: new panel in `public/app/features/alerting/unified/components/rule-viewer/` (follow
    `public/app/features/alerting/unified/AGENTS.md`).
  - All delivery-supplied text rendered as React text nodes (no `dangerouslySetInnerHTML`, no markdown
    rendering); links rendered only if `http:`/`https:` (re-checked client side).
- **Rationale**: Matches the repository layout; AGENTS.md requires separate frontend and backend PRs.

## R14. Configuration, metrics, logging, audit

- **Settings** (`conf/defaults.ini`, `conf/sample.ini`, `pkg/setting/setting_change_events.go`):
  `[change_events] max_deliveries_per_minute = 600`, `max_sources_per_org = 100`,
  `deleted_retention_days = 30`, `enrichment_enabled = true`, `max_body_bytes = 5242880` (not user-facing in
  docs; fixed default).
- **Metrics** (per `contribute/backend/instrumentation.md`, registered once via `prometheus.Registerer`
  injected by Wire, namespace `grafana`, subsystem `change_events`): `deliveries_total{format,result}`,
  `processing_lag_seconds` (histogram, received→annotation written), `enrichment_requests_total{provider,
  status_class}`, `deploy_windows_open` (gauge). Label values are closed enums; no source/org labels
  (FR-055).
- **Logging**: one `Info` line per delivery `sourceUID, format, result, reason` (FR-056); bodies, headers,
  signatures and tokens are never passed to the logger.
- **Audit** (FR-057): management endpoints are ordinary authenticated HTTP API routes, which enterprise
  request auditing already captures with the acting user; additionally the service records
  `created_by/updated_by` on the source. No OSS audit infrastructure is added.

## R15. Provisioning and Terraform

- **Decision**: New provisioner `pkg/services/provisioning/changesources/` reading
  `conf/provisioning/change_sources/*.yaml` (env/file interpolation via `pkg/services/provisioning/values`).
  Provisioned sources must supply `secureSettings.secret` (otherwise a server admin could never learn it);
  `provisioned=true` blocks UI/API edits (FR-009). The Terraform provider is a separate repository; this
  plan only guarantees a stable REST contract (contracts/management-api.md) it can target.

## R16. Database migration golden file

- **Decision**: New tables are added in `pkg/services/sqlstore/migrations/change_events_mig.go`. The OSS
  migration-ID golden test (`TestOSSMigrationIDsGolden`) will fail until a **human** regenerates
  `testdata/migration_ids.txt` — the test file explicitly forbids agents from doing so. The implementation
  tasks must stop and ask a human at that step.

## R17. Rollout / toggle-off behaviour

- **Decision**: With `changeEvents` off: ingest route returns 404 (checked at request time so a toggle flip
  needs no restart where runtime toggles apply), management routes 404, frontend hides nav/drawer/annotation
  type, worker loop idles (no new silences; existing silences expire on their own since all have an end).
  Existing annotations stay readable through the normal annotations API.

## Resolved unknowns

No `NEEDS CLARIFICATION` items remain in the Technical Context; all were resolved above (API style R1,
storage R3, queueing R5, HA dedup R6, rate limiting R7, secrets R8, SSRF R11, permissions R12).
