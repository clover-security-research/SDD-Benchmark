# Research: Change Events

**Feature**: `001-change-events` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Each entry resolves an unknown from the plan's Technical Context or settles a design choice the spec leaves open. Nobody was available to answer questions, so each decision was made from the code base and the repository rules (`AGENTS.md`, `contribute/`).

---

## R1. Where change sources live: App Platform resource or a legacy `/api` service with SQL tables

**Decision**: Add a new App Platform app, `apps/changeevents`, with API group `changeevents.grafana.app` and version `v0alpha1`. It has one namespaced kind, `ChangeSource`; the namespace is the org namespace (`default` for org 1, `org-<id>` for the others). The app is registered in `pkg/registry/apps/changeevents` the same way `shorturl`, `correlations` and `quotas` are (`pkg/registry/apps/wireset.go`, `pkg/registry/apps/apps.go`).

**Rationale**:
- `contribute/backend/database.md` calls a new legacy SQL migration a "last resort": "Resources are moving to the app platform, so schema you add to the legacy SQL store is a dead end". Adding one also means a human has to regenerate `migration_ids.txt`.
- App Platform resources get several things the spec needs without extra work:
  - Generated Go/TS types from CUE, with a generated RTK Query client (`@grafana/api-clients/rtkq/changeevents/v0alpha1`).
  - Kubernetes-style CRUD that the Terraform provider can drive. The provider already manages App Platform resources generically.
  - Request auditing through the apiserver audit backend (`pkg/apiserver/auditing`, enterprise backend), which covers the "audit with the acting identity" part of FR-042 for every API path.
  - Secure values (`secure.*`) stored in the secrets service (FR-003, FR-032).
- Git Sync is a working example of an unauthenticated webhook built as an App Platform subresource; see R3.

**Alternatives considered**:
- *Legacy `/api/changesources` with new `change_source` SQL tables, following `pkg/services/correlations`.* Rejected: it needs a migration and a human-regenerated golden file, has no generated Terraform-friendly API, and audit would need hand-written hooks. OSS has no service-level audit interface.
- *Storing each change event as its own App Platform resource.* Rejected: FR-019 and FR-021 require events to be annotations so that retention, Explore and panel rendering keep working.

## R2. Feature flag name

**Decision**: Register the flag as `grafana.changeEvents` with `Stage: FeatureStagePublicPreview`, `Expression: "false"` and `Generate{Go: true, React: true}`, then run `make gen-feature-toggles`. Where the spec and PRD say "`changeEvents`", they mean this flag.

**Rationale**: `contribute/feature-toggles.md` says new flags must have a dot-separated prefix and that single-tenant Grafana flags use `grafana.`. Only `LegacyGo` and `LegacyFrontend` flags may skip that rule, and those targets are discouraged for new flags.
- **Backend**: evaluate with the OpenFeature client at request time (ingest handler, custom routes, provisioning).
- **Frontend**: use the generated `useFlagGrafanaChangeEvents` hook, or `getFeatureFlagClient()` outside React.
- **App installer**: registered only when the flag is enabled globally at startup, as other apps are in `pkg/registry/apps/apps.go`. The API group therefore does not exist when the flag is off (spec edge case "Feature toggle off").

**Alternatives considered**: a bare `changeEvents` flag with legacy generation targets. Rejected because it breaks the naming check and the documented convention.

## R3. Unauthenticated ingest endpoint

**Decision**: Ingest is a POST-only connector subresource:

`POST /apis/changeevents.grafana.app/v0alpha1/namespaces/{ns}/changesources/{name}/ingest/{ingestKey}`

It copies the Git Sync webhook design:
- **Authn**: a new client in `pkg/services/authn/clients/changeevents.go`.
  - `Test()` matches only the regexp above.
  - `Authenticate()` returns an anonymous identity with `AuthenticatedBy: authn.ClientChangeEvents`.
  - It is registered in `pkg/services/authn/authnimpl/registration.go`.
- **Authz**: the connector's `Authorize()` returns `DecisionAllow` only for resource `changesources` with subresource `ingest`.
- **Identity for processing**: the connector switches to the Change Events service identity, `identity.WithServiceIdentityContext(ctx, orgID, identity.WithServiceIdentityName("change-events"))`.
- **Request checks**:
  - The body is read through `http.MaxBytesReader` with a 1 MB limit (FR-014).
  - `ingestKey` is compared in constant time.
  - Then the format's own signature check runs (R5).
  - Nothing is written before authentication passes.

**Rationale**: This is the pattern already used for Git Sync (`pkg/services/authn/clients/provisioning.go`, `pkg/registry/apis/provisioning/webhooks/webhook.go`). Delivery URLs need no Grafana credentials (FR-008).

**Ingest key**: `ingestKey` is 22 characters of base64url from 128 bits of `crypto/rand` (FR-005).
- It is a separate value from `metadata.name`, because Terraform and other clients choose the name and it is not random.
- It is also separate from `metadata.uid`, which is what goes in annotation tags (R8).
- A mutating admission hook generates it on create and stores it in `spec.ingestKey`. Validation makes it immutable and rejects client-supplied values.
- `changesources:read` holders can see it, because they are allowed to see the ingest URL (FR-040). Annotation readers never see it.

**Alternatives considered**:
- *A top-level legacy route `/api/change-events/ingest/:key`.* Rejected: it skips App Platform request tracing and authorization, and the Git Sync pattern already exists.
- *Using the resource name as the credential.* Rejected because names are client-chosen.

## R4. Signing secret generation, show-once and rotation

**Decision**: Signing secrets are App Platform secure values:
- `secure.signingSecret`
- `secure.previousSigningSecret`
- `secure.enrichmentToken` (supplied by the user)

They are stored and encrypted by the secrets service (`apps/secret`) and decrypted server-side through `decrypt.DecryptService` (same wrapper as `apps/provisioning/pkg/repository/secure.go`).

Grafana generates every signing secret: 32 bytes from `crypto/rand`, hex-encoded (FR-003). Generation happens only in a connector subresource:

`POST .../changesources/{name}/secret` → `{"secret": "<hex>", "previousValidUntil": "<RFC3339|null>"}`

- **First call** (no secret yet): creates the secret.
- **Later calls**: rotate. The current value moves to `previousSigningSecret`, and `status.previousSecretExpiresAt` is set to now + 24h (FR-004).
- The response is the only place the plaintext ever appears. Secure values are never returned by GET.
- RBAC: the `create` verb on subresource `secret` maps to `changesources:write`.
- The UI's "Create source" calls `create` and then `secret` and shows the result once.
- Validation rejects `secure.signingSecret.create` or `secure.previousSigningSecret.create` sent through the main resource by anyone other than the service identity. Users therefore cannot pick weak secrets through the API.
- **File provisioning is the one exception** (R12).

A background sweep clears `previousSigningSecret` once `previousSecretExpiresAt` has passed. Ingest also ignores the previous secret after that time even if the sweep has not run.

**Alternatives considered**:
- *Generating the secret in admission and returning it in the create response.* Rejected: secure values are write-only in responses, and Terraform's generic resource cannot capture a one-off field.
- *Accepting client-chosen secrets.* Rejected because it violates FR-003.

The Terraform provider resource calls `/secret` after create and exposes the result as a sensitive attribute. That change is in the provider repository and outside this plan.

## R5. Format detection and authentication

**Decision**: Implement this in a pure Go package, `apps/changeevents/pkg/ingest/formats`, with one file per format: `github.go`, `gitlab.go`, `argocd.go`, `generic.go`. Detection follows the order in FR-009:
1. `X-GitHub-Event` header → GitHub.
2. `X-Gitlab-Event` header → GitLab.
3. `User-Agent` starting with `argocd-notifications`, or a JSON body with an object at top-level `app` → Argo CD.
4. Otherwise Generic.

Authentication runs against each candidate secret: the current one, plus the previous one while it is still valid.

| Format | Mechanism | Implementation note |
|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` = HMAC-SHA256(body) | `hmac.Equal`; same approach as `github.ValidatePayload` used by Git Sync |
| GitLab | `X-Gitlab-Token` == secret | `subtle.ConstantTimeCompare` |
| Generic | `X-Grafana-Signature: t=<unix>,v1=<hex>`, HMAC-SHA256 of `"<t>.<body>"` | reject if `abs(now - t) > 5m`; `hmac.Equal` |
| Argo CD | if `spec.allowUnsignedArgoCD` is true: no signature, the URL is the credential; otherwise header `X-Grafana-Token` == secret | constant-time |

Detecting a format never weakens authentication. If a source with `allowUnsignedArgoCD=false` receives a delivery that claims to be Argo CD, the delivery still needs `X-Grafana-Token` (spec edge case "Format spoofing").

**Response codes**:

| Situation | Response |
|---|---|
| Accepted | 202 `{"eventId": "...", "status": "accepted"}` |
| Unsupported event type, or a push to a non-default branch | 202 `{"status": "ignored"}` |
| Malformed JSON in a recognised format | 400 |
| Authentication failure | 401 |
| Unknown source or wrong `ingestKey` | 404 (so callers cannot tell which one was wrong) |
| Disabled or purged source | 410 |
| Body too large | 413 |
| Rate limit exceeded | 429 |
| Queue full | 503 with `Retry-After` |

Header names for Generic and Argo CD are listed in [contracts/ingest-api.md](./contracts/ingest-api.md).

## R6. Asynchronous processing, latency, and multi-instance behaviour

**Decision**: The ingest handler does only the cheap steps synchronously:
1. Look up the source (informer/list cache, see below).
2. Authenticate.
3. Parse and map the delivery into a `ChangeEvent`.
4. Generate the event ID (ULID).
5. Push to an in-process bounded queue (capacity 10,000).
6. Return 202.

A worker pool (default 8 workers) then:
1. Writes the annotation into each target org.
2. Stores the raw body (R9).
3. Opens or closes deploy windows (R10).
4. Runs enrichment (R11) and updates the stored annotations.

Annotations are written before enrichment, so markers show up within 5 seconds even when providers are slow (SC-002, edge case "provider slow").

**Source lookup**: a per-instance cache of `ChangeSource` objects keyed by `(namespace, name)`. It is refreshed on watch or invalidated on write, with a short TTL (10s) as a safety net. Per-delivery calls to unified storage would make the 150 ms p99 target hard to meet.

**Durability trade-off**: the queue is in memory, so deliveries already acknowledged can be lost if the process crashes before processing them. When the queue is full the handler returns 503 with `Retry-After` instead of dropping deliveries, so senders retry.

- GitHub and GitLab do not retry automatically. Argo CD and most Generic CI scripts do.
- This is acceptable for public preview. A durable queue is listed under Deferred in the plan.
- Lag is measured by `grafana_change_events_worker_lag_seconds` (FR-042).

**Rate limiting**: a per-source token bucket (`golang.org/x/time/rate`), keyed by the source UID and kept per instance.
- It uses an LRU-bounded map, the same approach as `pkg/registry/apis/provisioning/webhooks/ratelimit.go`.
- The bucket size comes from `[change_events] max_deliveries_per_minute_per_source` (default 600, burst 60).
- With N instances behind a load balancer the effective limit is up to N × the setting. This is documented and acceptable for preview.

**Alternatives considered**:
- *Synchronous writes.* Rejected: SC-002 requires a 150 ms acknowledgement while silence and annotation writes run.
- *A durable kvstore-backed queue.* Deferred: polling the database at 50 rps adds load, and multiple instances would need leader election.

## R7. Writing annotations as the service identity, and tag limits

**Decision**: Workers call `annotations.Repository.Save` from `pkg/services/annotations` under `identity.WithServiceIdentityContext(ctx, targetOrgID, ...)`, once per target org, with `DashboardUID == ""` so the annotation is org-wide.

`Save` has no access check at that layer. Authorization is enforced at the source level (R13).

**Tags**:
- `change`
- `change_kind:<kind>`
- `service:<service>` if present
- `env:<env>` if present
- `change_source:<metadata.uid>`

**Normalisation**: each tag value is trimmed, `:` and control characters become `_`, and the value is cut to 100 runes (spec edge case "Tag value with characters unsuitable for tags").

**Limit**: the store rejects tag arrays whose JSON exceeds `[annotations] tags_length` (default and maximum 500). The worst case for the five tags is about 2 × (100 + 9) + 36 + 22 + 6 + JSON overhead ≈ 300 characters, which fits.

**Data**: full labels go in annotation `data` without truncation (`data.labels`), together with the other fields in [contracts/annotation-event.md](./contracts/annotation-event.md).

**Alternatives considered**: `SaveMany` across orgs. Rejected because per-org errors need to be isolated (spec Story 5, scenario 6).

## R8. Source tag must not be a credential

**Decision**: Annotation tags and data refer to the source only by `metadata.uid`, a server-assigned UUID, and its title.
- `ingestKey`, the secret, the namespace-qualified ingest URL and request headers are never written into annotation data.
- "Copy as curl" builds the URL on the client after fetching the `ChangeSource`. That fetch needs `changesources:read` in the owning org, so FR-028 is enforced by the API rather than by the UI hiding a button.

## R9. Where raw delivery bodies are stored

**Finding**: `annotation.data` is `DB_Text` (`pkg/services/sqlstore/migrations/annotation_mig.go`). On MySQL that is TEXT, limited to 64 KB, so 1 MB bodies cannot go into the annotation.

**Decision**: Store raw bodies in the existing `kv_store` table through `pkg/infra/kvstore`. Its `value` column is MEDIUMTEXT/LONGTEXT and no migration is needed.
- **Namespace**: `changeevents.raw`. **Key**: `<eventId>`. **Org**: the owning org.
- Annotation data holds `rawRef: {orgId, eventId}`; the owning org appears only as a numeric ID.
- **Reading**: `GET .../namespaces/{ns}/changes/{eventId}/raw` requires `annotations:read` in the namespace being read. It resolves the event's annotation in that org first, so readers cannot reach other orgs' bodies (FR-027).
- **Headers**: never stored (FR-029).
- **Retention**: a cleanup job runs hourly. It deletes raw entries older than `[annotations.api] max_age`; if that is unlimited it uses 90 days. It also deletes entries whose annotation is gone in every target org.

The annotation itself stays under 64 KB because these are capped:
- message: 4 KB
- labels: 32 keys; key ≤ 63, value ≤ 256
- links: 10
- commits: 20 entries
- each enrichment error: 2 KB (FR-033)

**Alternatives considered**:
- *A new SQL table.* Rejected (R1).
- *Truncating the body into annotation data.* Rejected: View raw delivery and Copy as curl need the exact body (SC-008).

## R10. Deploy windows and silences

**Decision**: Inject the Grafana Alertmanager through a small interface defined in the change events package:

```go
type SilenceStore interface {
    CreateSilence(ctx context.Context, orgID int64, s models.Silence) (string, error)
    UpdateSilence(ctx context.Context, orgID int64, s models.Silence) (string, error)
    DeleteSilence(ctx context.Context, orgID int64, silenceID string) error
    GetSilence(ctx context.Context, orgID int64, silenceID string) (models.Silence, error)
}
```

`*notifier.MultiOrgAlertmanager` satisfies it, provided through `AlertNG.MultiOrgAlertmanager`.
- The RBAC-checked `SilenceService` is deliberately bypassed: the actor is the Change Events service identity, and the source owner's permission was checked when the source was saved.
- If wiring ngalert into `pkg/registry/apps` creates an import cycle, a provider function in `pkg/services/ngalert` (`ProvideSilenceStore(ng *AlertNG) SilenceStore`) returns it instead.

Deploy window state goes in kvstore:
- **Namespace**: `changeevents.windows`. **Org**: the target org. **Key**: `<sourceUID>/<sha256(deploymentID)>`.
- **Value**: `{silenceId, endsAt, eventId}`.
- One record per (org, source, deployment ID) (spec edge case "Deployment ID reused").

**Event rules**:
- **`deploy.started`**:
  - Skip, and add a note to the event, if `spec.quietDuringDeploys.enabled` is false, there is no `service` label, or there is no deployment ID (FR-034, Story 4 scenario 6).
  - If a window exists and its silence is still active, `UpdateSilence` with `endsAt = min(now + window, now + 2h)`.
  - Otherwise create a new silence. This covers a silence a user expired by hand.
- **`deploy.finished` / `deploy.failed`**: if a window exists, `DeleteSilence` (expire it) and delete the record. Otherwise do nothing.
- **Silence content**:
  - Matchers: equality on every event label, excluding `change_*`.
  - `createdBy`: "Change Events".
  - Comment: `Created by change source <title> for deployment <id> — <grafana_url>/…/changes/<eventId>`.
  - The 2-hour cap is enforced in code, not only by validation (SC-004).
- **Disabling or deleting a source**: a reconciler on the `ChangeSource` informer expires every window under that `sourceUID` prefix, in the owning org and every `alsoPostTo` org (Story 6, scenario 6).
- **Natural expiry**: Alertmanager expires the silence itself. The cleanup job deletes stale window records where `endsAt < now`.

External Alertmanagers and Mimir are out of scope (spec Dependencies).

## R11. Commit and PR enrichment

**Decision**: Package `apps/changeevents/pkg/enrichment`, with providers for GitHub and GitLab.

**HTTP client**: built from the wired `httpclient.Provider`, with a 10 s per-request timeout. `CheckRedirect` allows only same-host redirects and otherwise returns `http.ErrUseLastResponse`, following the precedent in `pkg/services/pluginsintegration/baasbridge/client.go`.

**Host allow-list**: built per source from:
- `github.com` → `https://api.github.com`
- `gitlab.com` → `https://gitlab.com/api/v4`
- `spec.enrichment.hosts` (`host[:port]` entries)

For a listed self-managed host, the API base takes the scheme, host and port from the repository URL plus `/api/v3` (GitHub) or `/api/v4` (GitLab) (FR-031).
- Repository hosts not on the list produce `enrichment.error = "host <h> is not allowed for enrichment"` and no request is made (FR-031, FR-032).
- Private and loopback IPs are not blocked separately, because hosts are listed explicitly by a source manager. The resolver check from `apps/provisioning/pkg/repository/url_validator.go` was considered and is not required.

**Provider choice**: GitHub sources use GitHub; GitLab sources use GitLab; Generic and Argo CD sources try GitLab and then GitHub.

**Token**: `secure.enrichmentToken` is sent only to the public provider for the source type, or to a host on the source's list.

**Calls per commit (max 20)**:
- GitHub: `GET /repos/{o}/{r}/commits/{sha}` and `GET /repos/{o}/{r}/commits/{sha}/pulls`.
- GitLab: `GET /projects/{id}/repository/commits/{sha}` and `.../merge_requests`.

**Errors**: on a non-2xx response, keep the first 2 KB of the body and replace every occurrence of the token value with `[REDACTED]` (FR-033).

**Cache**:
- An in-memory LRU of 10,000 entries in front of kvstore. kvstore uses org 0, namespace `changeevents.enrichment`, key `sha256(host|repo|sha)`, TTL 24 h.
- A per-key `singleflight` so concurrent events for the same commit share one request (SC-005).
- Because kvstore is shared, separate instances also share results.
- **Errors are cached** for 5 minutes so a failing provider is not hammered.

**Kill switch**: `[change_events] enrichment_enabled` (default true) turns enrichment off.

## R12. File provisioning

**Decision**: New provisioner at `pkg/services/provisioning/changesources`, reading `conf/provisioning/changesources/*.yaml`.
- It is called from `ProvisioningServiceImpl` alongside the datasources, plugins and alerting provisioners, only when the flag is enabled.
- It applies sources through the App Platform client, running as the service identity, in the org given by `orgId`.
- Provisioned objects get the manager annotations `grafana.app/managedBy: classic-file-provisioning` and `grafana.app/managerId: changesources` via `utils.ManagerProperties`. The UI then treats them as read-only (Story 7, scenario 1).

**Exception to FR-003**: file provisioning may set `signingSecret`, at least 32 characters, usually from `$__env{...}`. Nobody could otherwise ever learn a generated secret for a provisioned source.

**Also post to**: targets in provisioning files are accepted without per-user checks (FR-036, Story 7, scenario 3).

**Alternatives considered**:
- *Provisioning only through the Git Sync/`provisioning.grafana.app` repository feature.* Possible later, but Git Sync does not handle secret material or the existing `conf/provisioning` layout that server admins use.

## R13. RBAC and fan-out authorisation

**Decision**:
- **Actions**: `changesources:read` and `changesources:write`. They are declared as fixed roles `fixed:changesources:reader` and `fixed:changesources:writer`, both granted to `Admin`, through `DeclareFixedRoles` from the app's registration (FR-040). They are unscoped, like playlists.
- **Verb mapping**: add a `changeevents.grafana.app` → `changesources` verb mapping to `pkg/services/authz/rbac/mapper.go`, copying the `playlist.grafana.app` entry. get/list/watch map to `read`; create/update/patch/delete map to `write`.
- **Subresources**:
  - `secret` → `write`
  - `ingest` → anonymous, see R3
  - `postabletargets` → `read`
  - `replay` → `write`
- **Also post to checks (FR-036)**: a validating admission hook on create and update finds the orgs newly added to `spec.alsoPostTo`. For each one it checks that the requesting user holds `changesources:write` in that org, using `accesscontrol.Service.SearchUserPermissions(ctx, targetOrgID, {UserID, ActionPrefix: "changesources:"})`. Org Admin is covered because the fixed role is granted to Admin.
  - Org IDs that are already present are not re-checked, so a user can edit other settings on a source a colleague fanned out.
  - The service identity is exempt (file provisioning and the inbound-removal route).
  - This hook runs on every API save path: UI, HTTP API and Terraform.
- **Picker (FR-036)**: `GET .../changesources/{name}/postabletargets` (or a collection-level custom route) returns the user's orgs, from `org.Service.GetUserOrgList`, filtered by the same check.
- **Inbound sources (FR-037)**: kvstore namespace `changeevents.inbound` in the target org, key `<ownerOrgID>/<sourceUID>`, value `{ownerOrgId, ownerOrgName, sourceName, title, labels}`.
  - The `ChangeSource` reconciler maintains it.
  - `GET /apis/changeevents.grafana.app/v0alpha1/namespaces/{ns}/inboundsources` lists the entries and requires `changesources:read` in `{ns}`.
  - `DELETE .../inboundsources/{ownerOrgID}/{sourceUID}` requires `changesources:write` in `{ns}`. As the service identity, it removes this org from the owner's `alsoPostTo` and expires this org's windows.
- **Reading changes (FR-027)**: the timeline and raw routes require `annotations:read` with scope `annotations:type:organization` in the namespace being read. There are no cross-org reads.

## R14. Soft delete, restore, purge and held deliveries

**Finding**: Unified storage keeps deleted objects in a trash (`grafana.app/get-trash`), but there is no server-side restore verb, and the inline secure values a resource owns are removed with it. That does not meet "restore brings back secret" (FR-039). Ingest also needs the deleted source to keep authenticating deliveries so it can hold them (FR-016).

**Decision**: Model the lifecycle explicitly: `spec.state ∈ {active, disabled, deleted}`.
- **Delete** in the UI or API is an update to `state: deleted`. Admission sets `status.deletedAt`.
- **Restore** sets `state: active`.
- A Kubernetes `DELETE` on the object is the permanent purge. Admission allows it only when `state == deleted`, so a leaked-secret response in the UI cannot destroy history by accident.
- The purge job (service identity) runs hourly. It issues `DELETE` for sources with `deletedAt < now − deleted_retention_days`, removing the secure values and the kvstore records (held deliveries, windows, inbound index).
- The Terraform provider's destroy applies `state: deleted` and then optionally `DELETE`, configured in the provider repository.

**Ingest by state**:

| State | Result |
|---|---|
| `disabled` | 410, nothing stored |
| `deleted` | authenticate, then store `{receivedAt, format, formatHeaders (allow-listed, see data-model §2), body}` in kvstore namespace `changeevents.held`, key `<sourceUID>/<ulid>`, and return 202 `{"status": "held"}` |
| purged | 404 |

Held deliveries are capped at 1,000 per source; above that the oldest are dropped and the drop is counted in metrics.

Held deliveries are re-processed without re-authenticating, because they were already authenticated. The format is re-detected from a small set of stored, non-secret headers: event-type headers and User-Agent only, never signature or token headers.

**Restore**: `GET .../changesources/{name}/held` returns the count and time range. `POST .../changesources/{name}/replay` with `{"action": "replay" | "discard"}` acts on them. Replayed events use the held `receivedAt` as their time (Story 6, scenario 4).

**Silences**: a source moving to `disabled` or `deleted` expires its windows (R10).

## R15. Dashboards: built-in Changes annotation and the Changes drawer

**Decision (annotation query)**: add a new annotation query type, `GrafanaAnnotationType.Changes = 'changes'`, to the built-in Grafana datasource (`public/app/plugins/datasource/grafana`).
- It calls the timeline route (R13) with `service`, `env` and `kind` after template interpolation; the default is `service: '$service'`.
- A plain tags query cannot express "this service OR no service label from a source that covers this dashboard" (FR-018), so the server applies that rule:
  - Unlabelled events match a service filter when their source has no linked dashboards or folders (it covers the whole org).
  - They also match when the requested `dashboardUID` is linked to the source or sits in a linked folder.
- Multi-value `$service` expands into repeated `service` parameters.

**Decision (default on)**:
- `DashboardModel` and the v2 transform (`transformSaveModelSchemaV2ToScene.getGrafanaBuiltInAnnotation` and its neighbours) add a "Changes" annotation definition when the flag is on and the dashboard has a variable named `service`.
  - **Enabled** if the dashboard is new (no `id`/`uid` yet, at its first save) or appears in a source's `linkedDashboards`/`linkedFolders`.
  - **Disabled** otherwise, so the user can toggle it on.
  - It is persisted like any other annotation at the next save.
- Linked dashboards are resolved with one call: `GET .../namespaces/{ns}/changes/coverage?dashboardUID=...` returns whether the dashboard is linked.

**Decision (drawer)**:
- **Dashboards**: register a `changes` overlay in `dashboard-scene/scene/dashboardViewRegistry.ts` (same pattern as the share drawer). Its `ChangesDrawer` scene object renders `<Drawer>`. The toolbar button sits next to the time picker in `DashboardControls.tsx` and `new-toolbar` actions.
- **Explore**: a `ToolbarButton` in `ExploreToolbar.tsx` opens the same presentational component, `public/app/features/change-events/components/ChangesTimeline.tsx`, without dashboard variables.
- **Alert rule detail**: a `RuleChanges` panel in the `RuleViewer` sidebar (`components/rule-viewer/RuleViewer.tsx`, next to `<Details>`) appears when the rule has a `service` label. It queries `from=now-6h`.

**Alternatives considered**:
- *A tags query `change` + `service:$service`.* Rejected: tags are AND-matched, so unlabelled events would never show.
- *Changing `matchAny` semantics.* Rejected because it breaks FR-021.

## R16. Frontend data fetching and UI structure

**Decision**:
- Add `...createAPIConfig('changeevents', 'v0alpha1')` to `packages/grafana-api-clients/src/scripts/generate-rtk-apis.ts`, then run `pnpm generate-apis`.
- Wrap the result in `public/app/api/clients/changeevents/v0alpha1/index.ts` using `enhanceEndpoints`, for tags and invalidation.
- New feature folder: `public/app/features/change-events/`, holding pages, form, setup instructions, event detail, timeline and drawer.
- Admin nav item "Change events" goes under the Administration "Plugins and data" section in `pkg/services/navtree/navtreeimpl/admin.go`. It is gated by the flag and `changesources:read`.
- Routes `/admin/change-events`, `/admin/change-events/new`, `/admin/change-events/edit/:name` and `/admin/change-events/deleted` go in `public/app/routes/routes.tsx`.
- Forms use react-hook-form. Layout uses `Stack`/`Box`. Text uses `@grafana/i18n` with `make i18n-extract`.
- Tests use MSW-backed handlers and RBAC fixtures, following the `frontend-testing-strategy` skill and `public/app/features/alerting/unified/AGENTS.md` for the rule-view panel.

## R17. Observability

**Decision** (follows `contribute/backend/instrumentation.md`): collectors are registered with `promauto.With(reg)` on the injected registerer, never at package level. Names are written in full with the `grafana_` prefix. Labels are bounded and never include source IDs.

| Metric | Type | Labels |
|---|---|---|
| `grafana_change_events_deliveries_total` | counter | `format` (github, gitlab, argocd, generic), `result` (accepted, ignored, held, unauthorized, bad_request, gone, not_found, too_large, rate_limited, queue_full) |
| `grafana_change_events_delivery_duration_seconds` | histogram | `format` |
| `grafana_change_events_worker_lag_seconds` | histogram | — |
| `grafana_change_events_queue_depth` | gauge | — |
| `grafana_change_events_enrichment_requests_total` | counter | `provider` (github, gitlab), `result` (success, cache_hit, error, not_allowed, timeout) |
| `grafana_change_events_deploy_windows_open` | gauge | — (recomputed by the cleanup job) |
| `grafana_change_events_held_deliveries_dropped_total` | counter | — |

**Logging**: one `Info` line per delivery from logger `change-events.ingest` with `sourceUID`, `namespace`, `format`, `result` and `eventId`, never bodies or headers (FR-042).

**Audit**: source create, update, delete, restore, disable and rotation all go through apiserver requests, so they are audited with the acting identity by the apiserver audit backend. Rotation is the `secret` subresource and the others are main-resource verbs. The OSS build uses the no-op backend and enterprise supplies the real one (spec Dependencies).

## R18. Instance configuration

**Decision**: New `[change_events]` section in `conf/defaults.ini` and `conf/sample.ini`, parsed in `pkg/setting/setting_change_events.go` into `cfg.ChangeEvents`.

```ini
[change_events]
max_deliveries_per_minute_per_source = 600
max_sources_per_org = 100        ; 0 = unlimited
deleted_retention_days = 30
enrichment_enabled = true
```

The per-org source limit is enforced in the validating admission hook on create, by counting sources in the namespace. Deleted sources count until they are purged.

## R19. Testing approach

**Decision**:
- **Go unit tests**: format parsers and mappers, using fixture deliveries for each format under `apps/changeevents/pkg/ingest/formats/testdata/`; signature verification; label merging; tag normalisation; window logic against a fake `SilenceStore`; enrichment against `httptest.Server`.
  - Time-dependent logic (5-minute skew, 24 h rotation grace, window extension, cache TTL) uses `testing/synctest`, as `AGENTS.md` requires.
- **Go integration tests**: `pkg/tests/apis/changeevents/` (`TestIntegrationChangeEvents*`) with `apis.NewK8sTestHelper`. They cover CRUD, RBAC, the Also post to check, ingest end to end (annotation written, silence created and expired), soft delete with held deliveries and replay, and purge.
- **Frontend unit tests**: Jest + React Testing Library, with MSW for the source form, timeline, drawer, event detail and rule panel.
- **E2E**: one Playwright spec under `e2e-playwright/` that creates a source, sends a test event and sees it in the drawer.
