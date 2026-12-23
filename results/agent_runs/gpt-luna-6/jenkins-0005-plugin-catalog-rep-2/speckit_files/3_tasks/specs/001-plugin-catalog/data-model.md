# Data Model: Plugin Catalog and Self-Service Requests

All records are controller-wide. Persist durable state in Jenkins home using core serialization/persistence conventions. Store actor IDs and event timestamps as immutable history; use display names only as presentation data. Resolve user-facing permissions at request time rather than persisting permission grants in these records.

## Catalog Configuration

Jenkins `GlobalConfiguration` with stable JCasC symbol `pluginCatalog`.

| Field | Type | Validation / behavior |
|---|---|---|
| `enabled` | boolean | Defaults to `false`. First transition to enabled seeds one entry for every currently installed plugin, pinned to its installed version. Re-enabling does not reseed or overwrite edits. |
| `entries` | ordered list of Catalog Entry | Plugin short name unique, case-insensitive; remove does not uninstall. |
| `privateSites` | ordered list of Private Update Site | Order determines private source precedence; adding/removing does not mutate legacy Update Center site configuration. |
| `maintenanceSchedule` | optional Jenkins cron expression | Empty means no scheduled processing; schedule uses controller time zone. Invalid cron values are rejected at save. |
| `updatedBy`, `updatedAt` | user ID, instant | Updated for administrative settings changes and recorded in audit history. |

JCasC config covers catalog enablement, entries, site definitions (including secret input), and the schedule. Runtime request/approval/queue history is never overwritten by a JCasC reload.

## Catalog Entry

| Field | Type | Validation / behavior |
|---|---|---|
| `pluginId` | string | Required Jenkins plugin short name; unique among entries. |
| `versionPolicy` | `PINNED`, `LATEST_PATCH`, or `LATEST` | Required. `LATEST_PATCH` resolves the newest version in the same major/minor line as the installed or configured baseline. |
| `pinnedVersion` | string or null | Required for `PINNED`; must be absent or ignored for other policies. |
| `notes` | string | Optional administrator-maintained text. |
| `createdBy`, `createdAt` | user ID, instant | Immutable original creator and creation time. |
| `updatedBy`, `updatedAt` | user ID, instant | Last curator and time. |
| `originatingRequestId` | UUID or null | Set when a request creates the entry. |
| `removedAt`, `removedBy` | instant/user ID or null | Optional tombstone for audit; a removed entry is unavailable for future catalog operations while installed plugin remains intact. |

Changing an entry appends an audit event. A request matching an existing entry reuses its policy and does not create a duplicate.

## Private Update Site

| Field | Type | Validation / behavior |
|---|---|---|
| `siteId` | UUID | Stable internal identifier. |
| `displayName` | string | Required, non-blank. |
| `metadataUrl` | URI | Required HTTP/HTTPS URL to supported update-site metadata. |
| `signingCertificate` | PEM/X.509 certificate | Required; parsed and validated before save and used only for this site's metadata signature checks. |
| `accessToken` | `Secret` or null | Encrypted using Jenkins secret storage; never serialized to page/JSON output in plaintext. |
| `tokenParameterName` | string | Defaults to `token`; validated as a safe query parameter name. |
| `ownerId` | user ID | Owner may edit/delete/reorder this site with Plugins/Install; administrators can manage any site. |
| `order` | non-negative integer | Unique within private sites; only administrators can reorder all sites. |
| `createdAt`, `updatedAt` | instants | Audit context. |
| `lastCheckAt` | instant or null | Most recent connection check. |
| `lastCheckResult` | plugin count, signature result, error code/text | Must not include token value. |

The first private site in order that lists a plugin is used; private sites precede the existing Update Center site list. Existing site list ordering is preserved. Removing a site does not remove installed plugins or historical source references.

## Catalog Request

One request covers one plugin. A request has a stable UUID and append-only revisions and decision history.

| Field | Type | Validation / behavior |
|---|---|---|
| `requestId` | UUID | Stable primary identifier. |
| `requesterId` | user ID | Required; immutable. |
| `state` | `PENDING`, `APPROVED`, or `REJECTED` | Starts `PENDING`; decisions close the request. |
| `currentRevision` | positive integer | Starts at 1 and increments on requester edits. |
| `revisions` | ordered list of Request Revision | Every edit is immutable and includes actor and timestamp. |
| `approvals` | ordered list of Approval | Immutable; revision-specific. Distinct authorized actors must approve the current revision to reach threshold. |
| `decision` | Decision record or null | Approval/rejection actor, time, and optional comment; rejection requires a non-empty comment. |
| `createdAt`, `updatedAt`, `closedAt` | instants | State/history timestamps. |

### Request Revision

| Field | Type | Validation / behavior |
|---|---|---|
| `revision` | positive integer | Monotonically increasing. |
| `pluginId` | string | Required. |
| `requestedVersion` | string or null | Optional version requested by the user. |
| `registeredSiteId` | UUID or legacy update-site ID, or null | Exactly one of this field or `sourceUrl` is supplied. |
| `sourceUrl` | URI or null | HTTP/HTTPS update-site document or direct plugin archive; validated and previewed before reviewer decision. |
| `justification` | string | Required, non-blank. |
| `preview` | Source Preview or null | Preview snapshot for source-URL requests. |
| `editedBy`, `editedAt` | user ID, instant | First revision uses requester and creation time; subsequent revisions use editing requester and time. |

### Source Preview

| Field | Type | Validation / behavior |
|---|---|---|
| `result` | `RECOGNIZED`, `UNRECOGNIZED`, `TIMEOUT`, `SIZE_LIMIT`, or `ERROR` | Required. |
| `pluginId`, `version`, `requiredCoreVersion` | strings or null | Populated when recognized. |
| `dependencies` | ordered list of plugin ID/version pairs | Populated when recognized. |
| `artifactSize` | non-negative integer or null | Populated when known. |
| `httpStatus`, `contentType` | integer/string or null | Included for unrecognized HTTP response. |
| `bodyExcerpt` | string, at most 2 KiB encoded bytes | Only for unrecognized responses; bounded before persistence and output. |
| `resolvedUrl`, `createdAt` | URI, instant | Redirect target and preview time; no credentials or token query value is exposed. |
| `errorCode`, `errorMessage` | string or null | Actionable explanation for unsupported response, timeout, size cap, or transport failure. |

## Approval

| Field | Type | Validation / behavior |
|---|---|---|
| `actorId` | user ID | Authorized Plugins/Install or Overall/Administer reviewer. |
| `revision` | integer | Revision reviewed; only approvals for `currentRevision` count. |
| `approvedAt` | instant | Immutable. |
| `comment` | string or null | Optional approval note. |

Each actor may approve a given revision once. Approval threshold is two distinct authorized actors. The spec allows a requester who is also authorized to approve their request; this remains permitted.

## Queue Action

| Field | Type | Validation / behavior |
|---|---|---|
| `actionId` | UUID | Stable primary identifier. |
| `operation` | `INSTALL`, `UPGRADE`, or `ROLLBACK` | Required. |
| `pluginId` | string | Must refer to an active catalog entry when queued and again when executed. |
| `requestedVersion` | string or null | For pinned request, explicit rollback target, or explicit version. |
| `resolvedVersion` | string or null | Filled when policy is resolved for this action; never silently changes after resolution. |
| `sourceSiteId`, `sourceUrl` | identifiers/URI | Resolved source and exact artifact URL selected for action. |
| `sha256` | 64-hex string or null | Captured/verified artifact digest; required for downloaded artifacts before successful completion. |
| `dependencies` | ordered list of plugin/version/source/artifact records | Included in the same action batch, deduplicated by plugin ID, and resolved by the same source precedence. |
| `queuedBy`, `queuedAt` | user ID, instant | Immutable actor and time. |
| `originatingRequestId` | UUID or null | Populated for approved self-service requests. |
| `status` | `QUEUED`, `RUNNING`, or `COMPLETED` | Durable lifecycle state. |
| `result` | `SUCCESS`, `SKIPPED_SECURITY`, `FAILED`, or `CANCELLED`, or null | Terminal outcome; a security skip includes advisory URI and reason. |
| `startedAt`, `completedAt` | instants or null | Status transition times. |
| `message` | string or null | User-readable outcome; excludes secrets. |

State transitions: `QUEUED → RUNNING → COMPLETED`. A controller restart must reconcile a persisted `RUNNING` action against its Update Center job/artifact state and either resume safely or complete it as failed with an audit explanation. Retain completed actions and their related audit data for at least 400 days.

## Maintenance Window

| Field | Type | Validation / behavior |
|---|---|---|
| `cronExpression` | Jenkins cron string | Optional; blank disables automation. Uses controller time zone. |
| `lastStartedAt`, `lastCompletedAt` | instants or null | Updated for scheduled and administrator-triggered runs. |
| `runId` | UUID or null | Prevents overlapping runs and correlates actions. |
| `triggeredBy` | scheduler marker or user ID | System marker for scheduled work, authenticated user for immediate apply. |
| `status` | `IDLE`, `RUNNING`, `COMPLETED`, or `FAILED` | Persisted and reconciled on startup. |

At a run, refresh metadata, resolve eligible policy updates, validate security warnings and source identity, submit install/downgrade jobs asynchronously, record outcomes, then request safe restart if required. With no schedule, queued work stays pending until administrator apply.

## Audit Record

| Field | Type | Validation / behavior |
|---|---|---|
| `eventId` | UUID | Stable identifier. |
| `eventType` | enum/string | Catalog enable/disable, entry change, request create/edit/approve/reject, site create/edit/delete/reorder/check, queue, maintenance run, install/upgrade/rollback outcome. |
| `actorId` | user ID or system marker | Required. |
| `occurredAt` | instant | Required. |
| `targetType`, `targetId` | strings | Identifies affected record. |
| `requestId`, `actionId`, `runId` | UUIDs or null | Correlation fields where applicable. |
| `summary`, `outcome` | safe strings | No token, credential, or full response body. |

Audit records are append-only from user workflows. Policy/configuration changes that are loaded from JCasC are also attributable as system/configuration events when applied.
