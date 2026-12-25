# Proposed Change Events HTTP contract

All routes are feature-gated. Management and timeline routes use Grafana's authenticated org context. Return JSON errors without echoing submitted credentials. The webhook uses source credentials only. IDs are opaque strings, times in JSON are RFC 3339 UTC.

## Source management

Base path `/api/change-events`. The canonical source representation follows [the model](../data-model.md). It includes UID, owner, revision, lifecycle state, configured-secret indicators and the public ingest route. Use no-store responses for connection and replay details.

| Method and relative path | Permission and effect |
| --- | --- |
| POST /sources | Writer in owner org. Accept settings, optional UID for declarative clients. Return 201 with source, initial signing secret and Argo connection details. Reject duplicate name/UID or quota conflict. |
| GET /sources and GET /sources/{uid} | Source reader or writer in owner org. List active collection or request deleted collection with deleted=true. Detail includes non-secret connection settings. |
| PATCH /sources/{uid} | Writer. Require current revision via If-Match, return 412 on stale edit. Omitted secrets remain intact. enabled=false stops ingest. |
| DELETE /sources/{uid} and POST /sources/{uid}/restore | Writer. Soft delete is idempotent. Restore a retained source, 410 once expired. Delete confirmation identifies continued ingest and offers disable first. |
| POST /sources/{uid}/rotate | Writer. Select signing or argo credential. Return replacement once, no-store. Only signing secrets have the grace period. |
| GET /sources/{uid}/connection | Source manager can copy the current Argo URL. Source readers see public URL, tool instructions and credential status. Ordinary event readers have no source inspection privilege. |
| POST /sources/{uid}/test | Writer. Generate a signed example and route its bytes through the same admission path, quotas and worker as real deliveries. Return the normal receipt. |
| GET /destinations | List memberships visible to the configuring user. Server-admin file provisioning can address any org. Membership alone cannot activate a grant. |
| PUT or DELETE /grants/{sourceUid} | Target-org administrator in the target org creates/revokes rights for this source. Check target publication and applicable silence privileges. Source writer selects only granted orgs. Reject an unauthorized destination list as a whole. |

## Delivery

`POST /api/change-events/ingest/{uid}` accepts JSON. Argo uses the same base URL with a confidential `?token=...` supplied by the form. Strip query strings from access logs/traces and instruct proxy operators to redact them. Match in the following order and authenticate the selected format without falling back after failure.

| Detector | Credential verification on original bytes | Supported mapping |
| --- | --- | --- |
| X-GitHub-Event | X-Hub-Signature-256, provider HMAC-SHA256 | deployment → started, deployment_status in progress/success/failure or error → started/finished/failed, default-branch push → config.change, release → custom |
| X-Gitlab-Event | Constant-time comparison of X-Gitlab-Token | Deployment Hook running/success/failed → started/finished/failed, default-branch Push Hook → config.change, Release Hook → custom |
| Argo CD notification User-Agent prefix or top-level app | Current Argo URL token | on-sync-running/succeeded/failed → started/finished/failed, on-deployed → finished. Configure the template with trigger, application name and sync revision. |
| Otherwise Generic | X-Change-Timestamp (Unix seconds), X-Change-Signature (`sha256=` plus lowercase hex HMAC-SHA256 over ASCII timestamp, dot and exact body). Allow absolute clock skew ≤300 seconds. | Required kind in the model enum and nonempty message. Optional time, deploymentId, labels (string map), commit (repository/revision), links (title/URL). |

The normalized kind vocabulary is deploy.started, deploy.finished, deploy.failed, rollback, config.change, flag.change and custom. Use provider deployment IDs, and a collision-free pair of application name and sync revision for Argo. Use payload event time when present, receipt time otherwise. Compare full branch refs with the repository default branch. Validate JSON, size, label and link types before committing supported input. Use safe HTTP(S) display links. Labels from delivery override matching defaults.

Accepted work returns 202 with `{"eventId":"…"}`. Authenticated unsupported triggers/branches return 202 with no event ID and no work. Invalid credentials return 401, malformed supported input 400, disabled source 410, unknown/purged UID 404, exhausted per-source rate budget 429 with Retry-After. Re-evaluate enabled/deadline at durable admission. No enrichment, marker or silence on rejection.

## Timeline and details

- GET /events accepts repeated service, env and kind, UTC from/to, text, limit and opaque cursor. OR values within a filter, AND across filters. Match event time inclusively, newest first, breaking ties by event ID. Text matches message, source, commit and available enrichment titles. Return items and nextCursor. GET /events/facets returns visible services and environments within the same org/range. Include covered services for service-less events. Check candidate visibility before paginating and emitting facet values.
- GET /events/{eventId} in the current org returns message, labels, source UID/name, detected format, event and receipt time, commit/author, PR/MR number and title, additions/deletions, safe links and bounded enrichment status where available. Missing enrichment fields are optional. Require read permission on the live local org annotation, including for raw JSON at GET /events/{eventId}/raw. Return 404 for absent/inaccessible projections. Present raw content as pretty-printed text.
- POST /events/{eventId}/replay-command additionally requires writer on the owning source. Return a no-store command using safely encoded original bytes and current format-specific credentials, including a fresh timestamp/signature for Generic. Preserve detector headers. Never embed credentials in annotation data, URLs returned to ordinary readers, browser telemetry or cached event responses.
