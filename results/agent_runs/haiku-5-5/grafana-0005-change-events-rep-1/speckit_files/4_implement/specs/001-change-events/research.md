# Research: Change Events

**Feature**: `001-change-events` | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

This file resolves every open technical question in the plan's Technical Context. Each entry gives the decision, the rationale, and the alternatives considered. Repository paths were checked in this checkout; items marked **Open** are verified as unknown and carry a concrete action for the tasks step.

## Repository facts relied on

| Fact | Where it was verified |
| --- | --- |
| Annotations have a `Repository` interface (Save, SaveMany, Find, Delete, FindTags) and an xorm store | `pkg/services/annotations/annotations.go`, `pkg/services/annotations/annotationsimpl/xorm_store.go` |
| Annotation `Item` carries `OrgID`, `DashboardUID`, `Epoch`, `EpochEnd`, `Tags`, `Data` (JSON) | `pkg/services/annotations/models.go` |
| Annotation reads are gated by `annotations:read` | `pkg/services/accesscontrol/models.go` (`ActionAnnotationsRead`) |
| An annotation API migration phase exists (`off`, `proxy-writes`, `proxy-all`) that changes where annotation writes go | `pkg/setting/setting_annotations.go` |
| Alertmanager silences are managed by `SilenceService` (takes an `identity.Requester`) and reached through `MultiOrgAlertmanager.AlertmanagerFor(orgID)` | `pkg/services/ngalert/notifier/silence_svc.go`, `pkg/services/ngalert/notifier/multiorg_alertmanager.go` |
| Webhook-style unauthenticated routes use `reqNoAuth` in the API router | `pkg/api/api.go` (line ~66) |
| Fixed roles are defined in the accesscontrol package | `pkg/services/accesscontrol/roles.go`, `pkg/services/accesscontrol/fixedrolesloader.go` |
| Feature flags need a dot-prefixed name (for example `grafana.newPreferencesPage`) and are generated with `make gen-feature-toggles` | `contribute/feature-toggles.md`, `pkg/services/featuremgmt/registry.go` |
| Outbound HTTP goes through `httpclientprovider`, which applies data-proxy timeouts and related settings | `pkg/infra/httpclient/httpclientprovider/http_client_provider.go` |
| A small IP-address helper exists in `pkg/infra/network` | `pkg/infra/network/address.go` |
| Secrets are encrypted through the encryption service | `pkg/services/encryption/service/service.go`, `pkg/services/secrets/` |
| Provisioning lives under `pkg/services/provisioning/` (alerting, dashboards, datasources, plugins) | directory listing |
| Built-in annotation queries are serialized in the dashboard-scene code | `public/app/features/dashboard-scene/serialization/annotations.ts` |
| Dependencies available: `golang.org/x/time` (rate limiting), `prometheus/alertmanager`, `grafana-app-sdk` | `go.mod` |
| No existing change-event, change-source or deploy-marker code | repository-wide search |
| `.specify/memory/constitution.md` is still the unfilled template; no principles are ratified | file read |

## Decisions

### R1. Feature toggle name and stage

- **Decision**: Register the toggle as `grafana.changeEvents` (dot-prefixed), stage `FeatureStagePublicPreview` for 13.6, `Generate: {Go: true, React: true}`. The owner is `grafanaAlertingSquad` (`@grafana/alerting-squad`), confirmed against `.github/CODEOWNERS` (T003). Registered in `pkg/services/featuremgmt/registry.go` with `Expression: "false"`.
- **Rationale**: `contribute/feature-toggles.md` requires a dot-prefixed name for new flags. The spec's `changeEvents` is therefore recorded as a deviation. The spec's statement that the toggle is off by default in 13.6 and on in 14.0 maps to the stage and `Expression`.
- **Alternatives considered**: Bare `changeEvents` (rejected: violates the documented naming rule and would fail the generator's name requirement for new flags); `Legacy*` generation targets (rejected: documented as legacy).

### R2. Code placement and layering

- **Decision**:
  - Domain logic in a new package `pkg/services/changeevents/` with sub-packages `formats/` (GitHub, GitLab, Argo CD, Generic parsers), `ingest/`, `fanout/`, `enrich/`, `quiet/`, `store/`, `jobs/`, `provisioning/`.
  - HTTP handlers in `pkg/api/` (new `changeevents_*.go` files) that only parse requests, call the service, and map errors.
  - Wiring through `pkg/server/wire.go` and regenerated with `make gen-go`.
- **Rationale**: `AGENTS.md` and `contribute/backend` require business logic in `pkg/services/<domain>/`, not in API handlers. Sub-packages keep each format parser testable without a database.
- **Alternatives considered**: Putting everything in `pkg/api` (rejected: violates the layering rule and makes the worker untestable); a new top-level `apps/changeevents` SDK app (rejected for the first release, see R22).

### R3. Storage model

- **Decision**:
  - New tables (xorm migration in `pkg/services/sqlstore/migrations/`):
    - `change_source`: uid, org_id, name, type, default_labels (JSON), linked dashboards and folders (JSON), signing secret (encrypted), previous secret (encrypted) and its expiry, enrichment token (encrypted), trusted enrichment hosts (JSON), quiet-mode settings, window seconds, state (active, disabled, deleted), deleted_at, created_by, timestamps.
    - `change_source_target_org`: source uid, target org ID (many-to-many with the source's own org).
    - `change_event_detail`: annotation ID (primary key), source uid, raw delivery body, commit references, enrichment results, enrichment error, format.
    - `change_job`: id, kind (fanout, enrich, quiet_start, quiet_finish), payload (JSON), org ID, status, attempts, next_run_at, lease_until, last_error.
    - `change_deploy_window`: source uid, org ID, deployment ID, silence ID, service, ends_at, timestamps, with a unique key on (source uid, org ID, deployment ID).
  - A change event is an organization-level annotation written through the existing `annotations.Repository` (`dashboard_id = 0`, tags `change`, `kind:<kind>`, `service:<name>`, `env:<name>`, `source:<uid>`), with `Epoch` = event time.
- **Rationale**: Reusing annotations gives the Changes annotation, Explore's `change`-tag query, retention, and cleanup without a second read path, which matches FR-031, FR-028 and the spec's "visible as an organization-level annotation" statement. The raw body and enrichment results go to `change_event_detail` because annotation `Data` is returned to every annotation reader, and FR-034 restricts raw deliveries to users who can read change sources. Putting raw bodies in `Data` would break FR-034.
- **Alternatives considered**: Storing the raw body in annotation `Data` (rejected: leaks to Viewers, see above); a single denormalized table for everything (rejected: duplicates annotation reads and retention); a separate events table with its own UI query (rejected: duplicates the annotation API and the spec's stated annotation behavior).

### R4. Annotation write path under the API migration phase — **Resolved (T001)**

- **Resolution**: Change annotations are written through the migration-aware `annotations.Repository`, that is `annotationsapi.NewMigrationRepository(legacyRepo, migrationProxy, cfg, userSvc)`. This is the same wrapper that `pkg/api/http_server.go` (`annotationsRepo`) uses for HTTP annotation writes. The Wire-bound `annotations.Repository` is the raw legacy `annotationsimpl.RepositoryImpl` and must not be used for change writes, because it bypasses the phase.
- **Why**: With `[annotations.app_platform] api_migration_phase = proxy-writes` or `proxy-all`, `migrationRepository.Save` sends the write to the annotation API server (`apps/annotation`) through `MigrationProxy.Create` and returns the legacy ID from `annotationpkg.GetLegacyID`. The change-event writer therefore never calls `apps/annotation` directly. The legacy ID it receives is the key for `change_event_detail.annotation_id`, so the detail row stays valid in every phase. With phase `off`, the wrapper returns the legacy repository unchanged.
- **Wiring note for T023**: `NewMigrationRepository` returns an `annotations.Repository`, which clashes with the existing Wire binding. The change-events provider should take the legacy `annotations.Repository` and `*annotationsapi.MigrationProxy` (nil when phase is off) and call `NewMigrationRepository` itself.
- **Source**: `pkg/setting/setting_annotations.go` (phases, `ProxyEnabled`, `ProxyAll`), `pkg/services/annotations/annotationsapi/handler.go` (`ProvideMigrationProxy`), `pkg/services/annotations/annotationsapi/migration_repository.go` (`NewMigrationRepository`, `Save`), `pkg/api/http_server.go` (~line 380), `pkg/server/wire_core.go` (~line 213).

- **Decision**: Write change annotations through the same service entry point the rest of the codebase uses for annotation writes, chosen according to the current `APIMigrationPhase`. Tasks must confirm whether `proxy-writes` routes writes to `apps/annotation`, and if so, the change-event writer must use the same adapter.
- **Rationale**: `pkg/setting/setting_annotations.go` shows writes can be redirected. Writing around the adapter would create annotations that the migrated read path cannot see.
- **Alternatives considered**: Writing directly to the xorm store (rejected: bypasses the migration phase).

### R5. Secret storage and rotation

- **Decision**:
  - Signing secrets and enrichment tokens are stored encrypted with the existing encryption service. They are not hashed, because HMAC verification needs the secret.
  - Rotation moves the current secret to `previous_secret` with `previous_expires_at = now + 24h` and returns the new secret once in the rotation response. Reads return a masked value only.
  - Verification accepts either secret while `previous_expires_at` is in the future.
- **Rationale**: Satisfies FR-004, FR-005, FR-006 and US8. Encryption at rest follows the repository's secrets pattern.
- **Alternatives considered**: Hashing (rejected: cannot verify HMAC); storing plaintext (rejected: violates FR-006 and basic secret handling).

### R6. Argo CD authentication

- **Decision**: The source's ingest identifier (`uid`) is generated from a cryptographically secure random source with at least 128 bits of entropy and is the only credential for Argo CD deliveries. The ingest path does not use the signing secret for this format.
- **Rationale**: FR-014 and the spec's documented risk. The identifier is the only thing Argo CD can send.
- **Alternatives considered**: Adding a query-string token (rejected for the first release: it changes the URL contract the PRD specifies); requiring signatures (rejected: Argo CD cannot compute them).

### R7. Synchronous ingest versus background work

- **Decision**: The request path does exactly this, in order: resolve source, check state and rate limit, authenticate, parse, write the primary-org annotation and its detail row in one transaction, enqueue jobs, then return `202` with the change identifier. Fan-out, enrichment and quiet windows run after the response.
- **Rationale**: FR-021 requires the change identifier in the response, which needs the primary write to complete first. SC-003 (99% under 150 ms) is met because the only synchronous work is one indexed insert pair.
- **Alternatives considered**: Acknowledging before any write (rejected: the response cannot carry a real identifier and a crash would lose accepted deliveries).

### R8. Durable background jobs

- **Decision**: A `change_job` table is polled by a background service that starts with Grafana. Workers claim rows by setting `lease_until`, retry with exponential backoff up to a max attempt count, and report failures to the job's detail row. Each target organization is its own job (FR-044).
- **Rationale**: Jobs survive restarts and are safe with several Grafana instances because claims use database leases. The spec requires per-org isolation (FR-044, SC-009). Visibility within 5 s (SC-002) is met by a poll interval below one second for fan-out jobs. Silences need an expiry job that survives restarts (FR-048).
- **Alternatives considered**: In-memory channels (rejected: jobs are lost on restart, which breaks FR-044 and SC-009); an external message queue (rejected: new infrastructure dependency).

### R9. Per-source rate limiting

- **Decision**: `golang.org/x/time/rate` limiters held in a bounded map keyed by source uid, with idle-entry eviction. The limit is 600 per minute per source by default and is set in instance configuration (FR-054).
- **Rationale**: In-process limiting costs nothing on the hot path (SC-003). The limit is per instance, so the effective cluster limit is up to 600 per minute multiplied by the instance count. This is recorded as a known limitation.
- **Alternatives considered**: A database counter (rejected: adds a write per delivery and would break SC-003 at 50 per second); a shared limiter in Redis (rejected: new dependency).

### R10. Enrichment security and transport

- **Decision**:
  - Requests use the client from `httpclientprovider`, so the instance's proxy and timeout settings apply (FR-041).
  - A dialer guard resolves the target and refuses private, loopback and link-local addresses unless the administrator allows them (FR-038). The check runs on the resolved IP, not only the hostname, and is repeated on redirects.
  - The enrichment token is sent only to hosts in the source's trusted-host list (FR-037). Redirects are not followed to hosts outside that list.
  - Each request has a 10-second timeout, at most 20 commits are enriched per event, and a non-success response body is stored truncated to 2 KB (FR-039).
  - The API address for a self-managed host is derived from the repository URL's scheme, host and port, and only when that host is in the trusted list (FR-036).
- **Rationale**: PRD §9.3 combined with the spec's conflict notes; this is the only reading that keeps tokens from reaching hosts chosen by a delivery sender. The IP check must happen at dial time to prevent DNS rebinding.
- **Alternatives considered**: Hostname-only allowlisting (rejected: vulnerable to DNS rebinding); deriving the host freely from the delivery (rejected: token exfiltration and SSRF).

### R11. Enrichment cache

- **Decision**: In-memory, bounded, TTL cache keyed by provider host, repository and commit, with a 24-hour TTL (FR-040).
- **Rationale**: Enrichment is best-effort and reproducible, so losing the cache on restart is acceptable. An in-memory cache avoids a write per enrichment call.
- **Alternatives considered**: A database cache table (rejected for now: write amplification and cleanup burden for a best-effort value; can be revisited if restarts cause excessive provider calls).

### R12. Quiet windows and Alertmanager silences

- **Decision**:
  - On a deploy-started event with quiet mode on and a service label present (FR-047), a `quiet_start` job calls `MultiOrgAlertmanager.AlertmanagerFor(orgID)` and creates a silence matching the event's labels with the internal change labels removed. The silence comment is `Created by change source <name> for deployment <id>` (FR-051).
  - The window is stored in `change_deploy_window`. A repeated start for an open window extends `ends_at` and updates the silence (FR-049). Windows are capped at 2 hours (FR-050).
  - Finish or failed events expire the silence immediately (FR-048). A `quiet_expire` job also runs on a timer so expiry happens even if the finish event never arrives.
  - An organization without an Alertmanager is skipped and the reason is logged (FR-052).
- **Rationale**: Reuses the notifier's silence path so silences appear in the Silences page and are subject to the same validation. Job-driven expiry survives restarts.
- **Alternatives considered**: Calling Alertmanager synchronously in the request (rejected: violates the 202 timing rule); creating silences through the HTTP API from the server (rejected: needless round trip).

### R13. Identity for background writes — **Resolved (T002)**

- **Resolution**: Use `identity.WithServiceIdentity(ctx, orgID, identity.WithServiceIdentityName("change-events"))` from `pkg/apimachinery/identity/context.go`. This is the pattern ngalert uses for background writes (`pkg/services/ngalert/store/rules/alert_rule.go`, `pkg/services/ngalert/folder_consumer.go`, `pkg/services/ngalert/rulesync/syncer.go`). It returns the context and a `Requester` that `SilenceService` methods accept.
- **Narrowing**: The default service identity carries a long wildcard permission list (`serviceIdentityPermissions`), which is broader than FR-043 allows. T021 must replace the requester's `Permissions` for the target org with only `alert.silences:create`, `alert.silences:read`, `alert.silences:write` and `annotations:write` (`pkg/services/accesscontrol/models.go`). An `IdentityOpts` closure (`func(*identity.StaticRequester)`) can do this because `IdentityOpts` is exported.
- **Scope**: Each fan-out job calls `WithServiceIdentity` with the job's org ID (FR-044), so the identity is never cross-org.
- **Source**: `pkg/apimachinery/identity/context.go` (`WithServiceIdentity`, `WithServiceIdentityName`, `IdentityOpts`, `serviceIdentityPermissions`), `pkg/services/ngalert/notifier/silence_svc.go` (`CreateSilence` authorizes the requester).

- **Decision**: Background silence and annotation writes run under a service identity scoped to the change-events feature, not a user. The identity holds only the permissions needed to write silences and annotations in the target organization.
- **Rationale**: FR-043 and the spec's "written by the Change Events service identity, which is not a user" require it. `SilenceService` methods take an `identity.Requester`, so a requester is needed. The existing constructor is `identity.WithServiceIdentity` (see the resolution above).
- **Alternatives considered**: Using the source creator's identity (rejected: FR-007 says sources keep working after that user leaves); bypassing `SilenceService` and writing silences directly (rejected: loses validation and access control).

### R14. Permissions

- **Decision**:
  - New actions for change sources (`change-sources:read`, `change-sources:write`, with rotate and restore folded into write) and fixed roles for change-source reader and writer, defined beside the existing fixed roles.
  - Org Admin holds write by default (FR-056). Reading settings, ingest URL and secret requires read (FR-057).
  - Dashboard-level Changes annotation needs only the existing dashboard-edit permission (FR-058). Change markers need only `annotations:read` (FR-034, SC-008).
- **Rationale**: Matches the spec's permission table and reuses the existing fixed-role mechanism.
- **Alternatives considered**: Reusing `annotations:*` for source management (rejected: would let annotation editors manage sources).

### R15. Management API shape

- **Decision**: A classic HTTP API under `/api/change-sources` in `pkg/api/`, with the routes in `contracts/management-api.md`. The ingest route is `/api/change-sources/ingest/{uid}` and is served without session auth, following the `reqNoAuth` pattern.
- **Rationale**: The alerting and annotations domains expose classic routes, and the spec does not need the Kubernetes-style API for the first release. The Terraform provider (FR-003) consumes the same endpoints.
- **Alternatives considered**: A new `apps/changeevents` App SDK app (rejected for the first release: adds codegen, manifests and a second API surface; can be revisited for GA).

### R16. Format recognition and parsing

- **Decision**: One parser per format in `pkg/services/changeevents/formats/`, selected in the order given by FR-009: GitHub event header, GitLab event header, Argo CD (user agent prefix or top-level `application` object), otherwise Generic. Each parser maps to the canonical kind list and returns "acknowledged, nothing written" for unmapped events (FR-010). Fixture payloads live under `testdata/`.
- **Rationale**: Keeps the mapping table testable per format. Fixed detection order matches the spec exactly.
- **Alternatives considered**: A single parser with a switch statement (rejected: harder to test per format and to add Bitbucket later).

### R17. Authentication primitives

- **Decision**: GitHub uses HMAC-SHA256 over the raw body with `crypto/hmac` and `hmac.Equal` (constant time). GitLab compares the token header with `hmac.Equal`. Generic signs `timestamp + "." + body` with HMAC-SHA256 and rejects timestamps more than 5 minutes from server time (FR-013). Authentication failures return `401` and write nothing (FR-015).
- **Rationale**: Standard, constant-time comparisons. Signing over the raw body avoids re-serialization ambiguity.
- **Alternatives considered**: Comparing hex strings with `==` (rejected: timing leak).

### R18. Metrics and logging

- **Decision**: Metrics follow `contribute/backend/instrumentation.md`. Names are namespaced under `grafana_changeevents_`. Labels are bounded to format, result, provider and status (FR-061). No source identifier appears in any label. Registration happens once in the service constructor. Each delivery logs source uid, format and result. Logs never include secrets, tokens or authentication headers (FR-060).
- **Rationale**: Prevents label cardinality blow-up and secret leakage; `AGENTS.md` requires reviewing metric changes against the instrumentation guide.
- **Alternatives considered**: Source-level labels (rejected: unbounded cardinality).

### R19. Retention, purge and deleted sources

- **Decision**: Change annotations use the instance's annotation cleanup. The `change_event_detail` rows whose annotation is gone are removed in the same cleanup pass. A purge job permanently removes sources with `deleted_at` older than the configured retention (default 30 days), including their secrets and target-org rows (FR-019). Enrichment cache entries follow R11.
- **Rationale**: Prevents orphaned raw deliveries. Satisfies the spec's retention statement.
- **Alternatives considered**: Foreign keys with cascade (rejected: annotations are not owned by the new tables and the annotation store may be a remote adapter).

### R20. Multi-organization fan-out and permissions

- **Decision**: On create or update, the API lists only the organizations the editing user belongs to and refuses any where the user cannot manage change sources (FR-043). Each fan-out job re-checks that the target org still exists and that the source is still active before writing (FR-044).
- **Rationale**: Prevents cross-org writes by users who cannot administer the target, and avoids writes after deletion or disablement.
- **Alternatives considered**: Checking only at save time (rejected: an org could be removed later).

### R21. Provisioning

- **Decision**: A new provisioner under `pkg/services/provisioning/` reads change-source files at startup. Only server administrators can place files there, and each file names its target organization (FR-059). Provisioned sources are stored like API-created sources and carry a provenance flag so the UI can show them read-only.
- **Rationale**: Follows the existing provisioning layout used for dashboards and alerting.
- **Alternatives considered**: Provisioning through the API at boot (rejected: needs a privileged token).

### R22. Frontend integration

- **Decision**:
  - A new feature folder `public/app/features/changes/` containing the source-management pages, the Changes drawer, the event detail view, and the filter components.
  - The built-in "Changes" annotation is added to the built-in set in `public/app/features/dashboard-scene/serialization/annotations.ts`. New dashboards that contain a service variable get it switched on, and existing dashboards are left as they are.
  - The Changes drawer is a toolbar action next to the time picker in dashboard scenes, and an equivalent entry in Explore.
  - The alert rule detail "Changes in the last 6h" panel lives in the alerting unified feature (`public/app/features/alerting/unified/`).
- **Rationale**: Uses the existing dashboard-scene annotation model and keeps change code in its own feature folder.
- **Alternatives considered**: Embedding the drawer in the time picker component (rejected: couples unrelated components).

### R23. Testing approach

- **Decision**:
  - Go unit tests for each parser, the signature and rotation logic, the enrichment guard, and the window state machine.
  - Time-dependent behavior (rate limiting, window expiry, 24-hour secret rotation, 24-hour cache TTL, the 5-minute Generic timestamp skew) is tested with `testing/synctest`, not with sleeps (`AGENTS.md`).
  - SQL-backed behavior (tables, fan-out, purge, detail cleanup) uses `TestIntegration*` names to run against the SQLite, Postgres and MySQL matrix.
  - The API handler tests cover status codes for each rejection in FR-016, FR-017, FR-020 and FR-015.
  - Frontend tests follow `frontend-testing-strategy` and `panel-testing-strategy` where visualization is involved.
- **Rationale**: Matches the repository's test classification and the timing guidance.
- **Alternatives considered**: Sleep-based timing tests (rejected by `AGENTS.md`).

### R24. Delivery sizes and bounds

- **Decision**: Reject bodies above a configured maximum (default 256 KB) with `413` before parsing. Store at most 20 commit references per event (FR-039). Store at most 2 KB of provider error text.
- **Rationale**: Bounds storage and parser cost. The size is not in the spec, so it is an instance setting with a documented default.
- **Alternatives considered**: No size limit (rejected: unbounded memory per request).

### R25. Scope limits carried from the spec

- **Decision**: Per the spec's Assumptions, the following are out of scope for this plan: GitHub `workflow_run`, Bitbucket-specific format, IRM incident attachment, and Explore graph overlay by default.
- **Rationale**: Recorded so the tasks step does not add them.

## Open items handed to the tasks step

Resolved by the tasks step (T001 to T004). Outcomes are recorded under R4, R13 and R1 above and here.

1. **R4 (T001), resolved**: Write through the migration-aware `annotations.Repository` built by `annotationsapi.NewMigrationRepository`, the same wrapper the HTTP handlers use. Never call `apps/annotation` directly. See R4.
2. **R13 (T002), resolved**: `identity.WithServiceIdentity(ctx, orgID, identity.WithServiceIdentityName("change-events"))`, narrowed to silence and annotation write actions in T021. See R13.
3. **R1 (T003), resolved**: `.github/CODEOWNERS` has no entry for `pkg/services/changeevents/` or `public/app/features/changes/`, and no global default owner, so both paths are unowned until a rule is added. The squad for the alerting backend is `@grafana/alerting-squad`, which owns `/pkg/services/ngalert/`, `/public/app/features/alerting/` and the toggle in `registry.go` (`grafanaAlertingSquad`). The toggle uses that owner. Two adjacent rules also apply: `*_mig.go` and `/pkg/services/sqlstore/migrations/` are owned by `@grafana/grafana-search-and-storage` (so `change_events_mig.go` needs that squad's review), and `/pkg/api/` and `/pkg/server/` are owned by `@grafana/grafana-backend-services-squad`. Add `CODEOWNERS` entries for the new paths in a follow-up. Do not guess the owner for them.
4. **Outgoing proxy (T004), resolved**: `pkg/infra/httpclient/httpclientprovider` does not read any Grafana setting for generic outbound proxies. The transport comes from `grafana-plugin-sdk-go` (`backend/httpclient/http_client.go`), which sets `Proxy: http.ProxyFromEnvironment`, so outbound enrichment uses the process environment (`HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY`). The only proxy setting in Grafana is `[secure_socks_datasource_proxy]` (`SecureSocksDSProxy`), which applies only when the client sets `ProxyOptions` for a datasource. Enrichment should not set `ProxyOptions`. No per-request proxy override is needed for the first release. The enrichment client uses `httpclientprovider` for its timeout, user agent and tracing middleware, and the dial guard (T083) runs on resolved addresses, which is unaffected by the proxy.
