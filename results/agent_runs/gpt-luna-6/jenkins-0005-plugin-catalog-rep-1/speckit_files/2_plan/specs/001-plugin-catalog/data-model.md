# Data Model: Plugin Catalog and Self-Service Requests

All records are controller-scoped and persisted under `$JENKINS_HOME`. IDs are immutable opaque identifiers. Timestamps are stored in UTC; the configured controller timezone is used only to evaluate and display maintenance schedule times. Fields marked `secret` must never be exposed by page models, JSON exports, validation messages, or audit details.

## Catalog configuration

| Field | Type | Rules |
|---|---|---|
| enabled | boolean | Defaults to `false`. First transition to enabled creates pinned entries for every currently installed plugin, once. |
| maintenanceCron | string or null | Jenkins cron syntax; null means there is no automatic window. Validate before saving. |
| updatedAt / updatedBy | instant / user ID | Set on every administrator configuration change. |

## Catalog entry

| Field | Type | Rules |
|---|---|---|
| id | ID | Stable record ID. |
| pluginId | string | Required Jenkins plugin short name; unique among active entries. |
| versionPolicy | `PINNED`, `LATEST_PATCH`, `LATEST` | Required. Latest patch selects newest compatible release in the same major/minor line. |
| pinnedVersion | string or null | Required when policy is `PINNED`; otherwise unused. |
| versionLineBaseline | major/minor version or null | Internal baseline for `LATEST_PATCH`. On entry creation use requested version if supplied, otherwise installed version, otherwise first compatible site candidate; keep the same major/minor line until an administrator explicitly changes the policy. |
| notes | string | Optional administrator note. |
| state | `ACTIVE`, `REMOVED` | Removal prevents new catalog actions and does not uninstall installed software. |
| createdAt / createdBy | instant / user ID | Required attribution. |
| updatedAt / updatedBy | instant / user ID | Updated on each edit. |
| originatingRequestId | ID or null | Set when an approved request creates the entry. |

Relationship: zero or one active entry per plugin ID. A request approval creates an entry using `LATEST_PATCH`, or `PINNED` when a pinned version was requested. If an entry already exists, the requested version becomes an action request under that entry's existing policy; approval does not silently replace the policy.

When the catalog is disabled, retain queued actions but suspend scheduled execution and delegated catalog mutations. Re-enabling resumes eligible work. Before execution, recheck that the action's catalog entry is still active; if it was removed while queued, finish that action as canceled with an explanation. Existing administrator Plugin Manager operations are not gated by catalog state.

## Catalog request

| Field | Type | Rules |
|---|---|---|
| id | ID | Stable record ID. |
| requesterId | user ID | Required. |
| pluginId | string or null | Required when known; source-only submissions may be unresolved until preview. |
| requestedVersion | string or null | Optional; validate against recognized metadata when available. |
| sourceKind | `SITE_PLUGIN`, `UPDATE_SITE_URL`, `PLUGIN_ARCHIVE_URL` | Required. |
| sourceSiteId | string or null | Site identity when the request resolves to a registered site. |
| sourceUrl | URL or null | Required for submitted URL sources; canonicalized and stored without credentials. |
| justification | string | Required and length-bounded. |
| preview | object | Bounded result: recognized flag, HTTP status, content type, plugin/version/controller requirement/dependencies/size when recognized, or at most 2 KB excerpt otherwise. Never persist over 5 MB of fetched data. |
| state | `PENDING`, `APPROVED`, `REJECTED`, `CANCELED` | Initial state is `PENDING`; terminal states do not reopen implicitly. |
| createdAt / createdBy | instant / user ID | Required requester attribution. |
| updatedAt / updatedBy | instant / user ID | Updated on edits and review actions. |
| approvals | list of Approval | At most one approval per eligible user ID. |
| rejection | Rejection or null | Required for rejected state; includes reviewer, time, and non-empty comment. |
| history | list of RequestEvent | Append-only edits, approvals, rejection, and state changes with before/after summaries. |

### Approval

Fields: `reviewerId`, `createdAt`, and optional reviewer comment. An approval counts only when the reviewer has `Plugins/Install` or `Overall/Administer` at the time of approval. The transition to `APPROVED` requires two distinct eligible reviewer IDs. The requester's approval is allowed if that user is eligible, matching the feature assumption. Existing approvals remain attached after edits, and the history preserves exactly what each reviewer approved against; reviewer views always show current values and intervening edits. A requester may edit an approved request while its originating action remains `QUEUED`; reconcile its request-created entry and action atomically using FR-005 semantics. Lock operative fields once resolution or deployment begins.

### Request event

Fields: `eventId`, `actorId`, `occurredAt`, `type`, and relevant before/after values. Event types include `CREATED`, `EDITED`, `APPROVED`, `REJECTED`, `APPROVED_STATE_REACHED`, and `ACTION_QUEUED`. Secret material and fetched response bodies are excluded.

## Private update site

| Field | Type | Rules |
|---|---|---|
| id | ID | Stable ID used as the source-site key. |
| displayName | string | Required and controller-unique. |
| metadataUrl | URL | Required HTTP(S) URL; redirect target must pass the same source safety checks. |
| signingCertificate | X.509 certificate | Required; its public certificate is the trust anchor for this site only. |
| accessToken | Jenkins `Secret` or null | Optional; encrypted at rest, write-only in views. Empty edit means retain existing value; explicit clear removes it. |
| tokenParameterName | string or null | Required only when a token is set; validate as a parameter name. Never include the token value in source IDs or logs. |
| ownerId | user ID | Required at creation; owner can edit/delete own site. |
| order | integer | Unique position in the resolver's combined ordered list. Private sites precede the public Jenkins site by default. |
| createdAt / createdBy | instant / user ID | Required. |
| updatedAt / updatedBy | instant / user ID | Required. |

Site state is derived per metadata refresh: `UNTESTED`, `AVAILABLE`, `INVALID_SIGNATURE`, `UNAVAILABLE`, or `EMPTY`. A successful connection result records time, plugin count, and signature validity. Site deletion removes future resolution but leaves installed plugins and historical source references intact.

## Queue action

| Field | Type | Rules |
|---|---|---|
| id | ID | Stable and durable across restarts. |
| pluginId | string | Must have an active catalog entry when queued. |
| kind | `INSTALL`, `UPGRADE`, `ROLLBACK` | Required. |
| requestedVersion | string or null | Optional exact version hint; rollback may use a saved prior version or an explicitly selected available version. |
| resolvedVersion | string or null | Set when a maintenance run resolves a candidate. |
| versionPolicySnapshot | policy + pinned version | Captured when queued so later catalog edits do not rewrite the action's authorization context; automatic-update work uses the current entry policy at run start. |
| sourceSiteId / sourceUrl | string or URL | Selected site and exact credential-free download location. Preserve historical text even if the site is later deleted. |
| checksum | algorithm + digest or null | Set from verified metadata/archive before deployment. |
| requestedBy / requestedAt | user ID / instant | Required. |
| relatedRequestId | ID or null | Set for request-created actions. |
| state | `QUEUED`, `RESOLVING`, `DOWNLOADING`, `INSTALLING`, `WAITING_FOR_RESTART`, `SUCCEEDED`, `SKIPPED`, `FAILED`, `CANCELED` | Persist every transition and result. |
| resultMessage / warningId | string or null | Explain result; warning link identifies the active advisory for a skipped version. |
| startedAt / completedAt | instant or null | Set on corresponding transitions. |
| maintenanceRunId | ID or null | Associates work with the maintenance window that processed it. |

Relationships: a maintenance run has many actions; an action may have one originating request. Dependencies are resolved into child actions within the same run and do not require separate requests. Prevent duplicate active work for the same plugin/version intent and serialize runs per controller.

## Maintenance run

Fields: `id`, `startedAt`, `completedAt`, `trigger` (`SCHEDULED` or `ADMIN_APPLY_NOW`), `actorId` (system identity for scheduled work or administrator for immediate apply), `siteRefreshStatus`, action IDs, `restartRequested`, and summary. A run refreshes registered metadata, resolves queued work and automatic-update entries, then records each action result. Runs do not overlap.

## Security warning

Warning data is derived from trusted update-site metadata and Jenkins' existing warning APIs. Store/reference `warningId`, `pluginId`, affected version/range, title, URL, and observation time with a skipped action. Do not allow an active warning to be bypassed through a different queue action or direct-archive path. Review UI links to the underlying warning source.

## Audit and retention

Audit records are append-only until retention cleanup and include `id`, `entityType`, `entityId`, `eventType`, `actorId`, `occurredAt`, and a secret-free change summary. Include create/edit/review, catalog and site changes, order changes, queue actions, maintenance runs, and results. Keep completed action history and related audit events for 400 days; never delete an entity still referenced by a pending request, active action, or retained event.
