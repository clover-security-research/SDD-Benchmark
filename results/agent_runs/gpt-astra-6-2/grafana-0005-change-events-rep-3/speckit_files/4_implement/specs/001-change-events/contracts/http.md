# Change Events HTTP contract

These proposed JSON endpoints follow the org context, action middleware and response conventions in `pkg/api/api.go`. The server registers the feature routes only when `changeEvents` is enabled. Only the ingest route accepts delivery credentials in lieu of an authenticated Grafana identity.

## Source management

| Method and path | Permission in active org | Result |
| --- | --- | --- |
| GET /api/change-sources | changesources:read | Summaries of active and disabled sources. Use `?state=deleted` for recoverable sources. Lists omit credentials. |
| POST /api/change-sources | changesources:write | 201, new source including generated UID, ingest URL and signing secret. |
| GET /api/change-sources/:uid | changesources:read | Settings, current ingest URL and current signing secret. Return only presence for an enrichment credential. |
| PUT /api/change-sources/:uid | changesources:write | 200, updated settings. Toggling `enabled` takes effect on the next request. Omitted enrichment credential preserves its value, explicit null clears it. |
| DELETE /api/change-sources/:uid | changesources:write | 204, soft-delete and preserve prior enabled state. |
| POST /api/change-sources/:uid/restore | changesources:write | 200, recover the same source and schedule ordered publication. |
| POST /api/change-sources/:uid/rotate | changesources:write | 200, return the newly generated signing secret and URL. Only the immediately previous generation remains eligible, for 24 hours. Never return previous material. |
| POST /api/change-sources/:uid/test | changesources:write | Send a representative authenticated delivery via the source's real ingest handler. Return its acknowledgment or rejection. |
| GET /api/change-sources/destinations | changesources:read | Member organizations eligible for the picker, with event and silence approval status. |
| PUT or DELETE /api/change-sources/incoming/:sourceUid/grant | destination org administrator | In the destination org, approve incoming events and optionally silence management, or revoke the grant. Source owner still selects the target. |

Create/update accept `name`, `type` (github, gitlab, argocd, generic), `enabled`, `defaultLabels` (string map), `dashboardUids`, `folderUids`, `destinationOrgIds`, `enrichment` (authorized provider origins and optional origin-bound read credential) and `deployWindow` (enabled, durationMinutes). On create, use empty collections, enabled=true and a disabled 15-minute window by default. Validate links and grants in the respective orgs. Reject nonpositive windows or durations above 120 minutes. A duplicate org-local name yields 409, an org quota failure 429. Reserve recoverable names for restoration. Use 400 for invalid settings, 403 for missing actions and 404 for inaccessible or purged objects. Credential-bearing responses are private, non-cacheable and excluded from request/response logging.

## Delivery

`POST /api/change-events/ingest/:uid/:urlToken` accepts JSON. Issue an opaque, independently generated URL token for every source, redact it from access logs and validate it for this URL. It authenticates Argo CD by possession. Other formats additionally require their detected format's credentials. Bind validation to active or overlapping credential generations. Capture receipt time and exact request bytes before normalization.

| Detection priority | Authentication | Supported inputs and resulting kind |
| --- | --- | --- |
| 1. X-GitHub-Event present | X-Hub-Signature-256, sha256= plus hex HMAC-SHA256 of exact body | deployment → deploy.started. deployment_status running/in_progress → deploy.started, success → deploy.finished, failure/error → deploy.failed. Default-branch push → config.change. Published release → custom. |
| 2. X-Gitlab-Event present | X-Gitlab-Token equals an accepted shared secret | Deployment Hook running/success/failed → corresponding start/finish/failure. Default-branch Push Hook → config.change. Release Hook for publication → custom. |
| 3. Argo CD Notifications user agent or top-level app object | Confidential URL | on-sync-running → deploy.started, on-sync-succeeded or on-deployed → deploy.finished, on-sync-failed → deploy.failed. Instructions supply trigger name, application and sync revision. |
| 4. Otherwise Generic | X-Grafana-Signature as below | Explicit kind and message required. |

For Generic, send `X-Grafana-Signature: t=<unix-seconds>,v1=<hex-hmac>`. Use standard HMAC-SHA256 with the source signing secret over the timestamp's ASCII digits, a literal dot and the exact transmitted bytes. Reject malformed or ambiguous signature headers and timestamps more than 300 seconds either side of receipt. Compare signatures and shared tokens in constant time. Never fall through to weaker authentication after selecting a format.

Generic example:

```json
{"kind":"deploy.started","message":"Payments release 42","deploymentId":"42","labels":{"env":"prod"},"eventTime":"2026-12-25T12:00:00Z","commit":{"repositoryUrl":"https://github.com/example/payments","revision":"abc123"},"links":[{"title":"Release","url":"https://github.com/example/payments/releases/tag/v42"}]}
```

Accept the seven kinds in FR-006. A missing optional field stays absent. Prefer provider event time when present. Merge delivery labels over defaults. Preserve the detected format independently of configured type. Require a branch ref equal to the payload's default branch for push handling. Persist supported input before acknowledging it.

| Condition | Response and effects |
| --- | --- |
| Supported active delivery, or eligible delivery during recoverable deletion | 202 `{"eventId":"<opaque ID>"}`. Deleted deliveries have no published side effects until restoration. |
| Authenticated unsupported type/status or other-branch push | 202, empty body, no event or side effects |
| Bad authentication or stale signed timestamp | 401, no side effects. Unknown UID, invalid confidential path or purged source → 404. |
| Malformed supported payload | 400, no event |
| Disabled source, including one deleted while disabled | 410 on its valid URL, no event |
| Source delivery limit exceeded | 429 with Retry-After, no acceptance |
| Durable acceptance unavailable | 503, no acknowledgment of acceptance |

## Investigation and replay

`GET /api/change-events` uses the caller's org and existing organization annotation read access. Accept `service`, `env`, `kind`, inclusive `from` and `to` (Unix milliseconds), `q` (case-insensitive literal text across message and available commit/review metadata), `limit` and opaque `cursor`. Combine filters with AND. Service selections include service-wide events, while env, time and other filters still apply. Return `{items, nextCursor}`, ordered newest event time first, then stable ID. Use a bounded page size and null nextCursor at the end. Ignore inaccessible, deleted or expired annotations throughout list, detail and raw reads.

`GET /api/change-events/:eventId` returns the org-local annotation ID, source UID and name, detected format, kind, message, event and receipt times, optional deployment ID, labels, links, commits and enrichment diagnostics. Each enriched commit can include author, title, revision, associated PR/MR number and title, additions and deletions. `GET /api/change-events/:eventId/raw` returns original delivery JSON under identical org and annotation permissions. Render raw and provider content as text. Only allow safe navigation URLs in rendered links.

`POST /api/change-events/:eventId/replay-command` additionally requires read access to the owning source. Return an explicitly requested, non-cacheable curl command using the current confidential URL, correct provider dispatch headers and byte-preserving body transfer. Generate fresh authentication for the stored body, including a fresh timestamp for Generic. Quote untrusted values as data. Copying the command performs no ingest. Never expose authentication headers in timeline, annotation, or raw responses.
