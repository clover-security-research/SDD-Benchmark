# Change Events Interface Contracts

These are proposed interfaces for the implementation. All routes are gated by `changeEvents`.

## Delivery

`POST /api/change-events/deliver/{sourceUID}` accepts GitHub, GitLab and Generic. Argo CD uses `POST /api/change-events/deliver/argo/{capability}`. Detect the format in GitHub header, GitLab header, Argo CD user agent or application object, Generic order regardless of source type. Apply the detected format's authentication even when another provider's fields are present. Enforce bounded JSON request size (proposed 1 MiB) and reject ambiguous or invalid credential headers.

| Format | Verification and mapping |
|---|---|
| GitHub | Verify `X-Hub-Signature-256` against original body bytes. Use `X-GitHub-Event` for deployment, deployment_status, default-branch push and release. Map deployment to start, status to supported start/success/failure, push to config change and published release to finish. Use the deployment ID when available. |
| GitLab | Compare `X-Gitlab-Token` in constant time. Use `X-Gitlab-Event` for deployment, default-branch push and release. Map deployment states to start/success/failure, push to config change and release creation to finish. |
| Argo CD | Verify the scoped URL capability. The supplied notification template emits application, revision, notification type, and optional labels, links and commit context. Map running to start, succeeded/deployed to finish, and failed to failure. Derive deployment ID from the application name and sync revision as a collision-free pair. |
| Generic | Verify `X-Grafana-Change-Signature: sha256=<hex>` over ASCII Unix seconds from `X-Grafana-Change-Timestamp`, a literal period, then exact body bytes using HMAC-SHA256. Accept an absolute time difference of at most five minutes. |

Generic body fields are required `kind` and `message`, plus optional RFC 3339 `eventTime`, `labels` (string map), `links` (title and URL), `commits` (repository and revision), and `deploymentId`. Use the kinds and label precedence in the [data model](../data-model.md) and [specification](../spec.md). Materialize provider URLs only as validated links. An authenticated, well-formed notification outside supported types or states is ignored.

Return `202 {"eventId":"..."}` following SQL commit, or `204` for ignored deliveries. Use `400` for malformed input, `401` for failed authentication, `404` for unknown source/capability, `410` for known disabled source, `413` for oversized body, `429` with Retry-After for rate rejection and `503` for transient acceptance failures. Disabled capabilities remain resolvable until revoked or purged. Return credential-free error messages. Each accepted delivery has its own ID and a worker retry preserves that ID and its projection.

## Management and reads

All management requests use the active owning org and Grafana auth, with existing server-admin cross-org provisioning authority. Fixed source writer includes reader. Only owning-org writers can reveal current setup credentials, rotate them, or access raw deliveries.

| Method and path under /api/change-events | Behavior |
|---|---|
| GET /sources, GET /sources/{uid} | Credential-free source DTO, with list lifecycle filter including Recently deleted |
| POST /sources, PATCH /sources/{uid} | Create or update settings and optional secrets, check unique name, source quota, links, expected version on mutation, and cross-org permissions |
| POST /sources/{uid}/enable or /disable | Explicit lifecycle actions. Disable is also available during recovery. |
| DELETE /sources/{uid}, POST /sources/{uid}/restore | Soft delete or restore before expiry. Delete preserves enablement. |
| POST /sources/{uid}/setup, POST /sources/{uid}/rotate | No-store sensitive response with delivery URLs and current secret. Rotation also returns prior signing expiration. |
| POST /sources/{uid}/test | Generate a valid format-specific delivery and call the shared verification and acceptance service, including rate and lifecycle checks. |
| GET /sources/destinations | List orgs the actor belongs to, with permission eligibility. Recheck permissions when saving. |
| GET /events | Annotation-authorized time-range query with optional multi-value service/environment, kind, text, and dashboard UID context. Cursor ordered by event time and event UID descending. |
| GET /events/{id} | Context for the current target org including labels, timestamps, source, links and scoped enrichment. |
| GET /sources/{uid}/events/{id}/delivery | Owner writer only. Return exact body losslessly with sanitized replay metadata. Render formatted JSON in the UI and generate replay from exact bytes using environment variable placeholders for credentials and fresh Generic signatures. Return no-store. |
| GET /dashboards/{uid}/availability | Dashboard read authorization, returns coverage-derived enablement with no source settings or credentials. |

Use existing annotation authorization before pagination, closed start and open end time bounds, OR within a dimension and AND between dimensions. Text matches message, source, and recorded commit/review context. Missing service matches within source coverage. Explicit annotation and event reads are org-wide within existing access permissions. Coverage controls default display and scopes service-less results when a dashboard context is supplied. Unknown or unauthorized events follow existing annotation disclosure policy.

## Provisioning and UI

File sources use a versioned document under `provisioning/change-events/`, keyed by owner org and UID. Reconcile explicit enabled, disabled, deleted, and restored intent idempotently. Absence from file leaves lifecycle to explicit configuration. Restore can reapply enabled/disabled state when explicitly requested. Terraform create/read/update/delete use source routes with an explicit lifecycle argument and import by org/UID. Restore a known recoverable resource by explicit state transition or by importing its UID before applying restored state. Secrets are securely supplied at write time and omitted from refresh.

Dashboard Changes are configurable as Auto, On or Off by editors. Dashboard and Explore drawers preserve their invoking time range and support appropriate filters. Markers open permission-filtered details. Explore also supports the existing Grafana Annotations query with tag `change`. Alert rule details use the rule service label and the preceding six hours, omitting the panel when no service is present. Silence details link to the change through validated local routes.
