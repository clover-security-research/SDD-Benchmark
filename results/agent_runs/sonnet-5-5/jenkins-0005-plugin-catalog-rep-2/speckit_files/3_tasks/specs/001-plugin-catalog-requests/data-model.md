# Data Model

Persistence: XML under `$JENKINS_HOME/plugin-catalog/` (see research D9). Package `jenkins.plugincatalog`.

## CatalogConfiguration (singleton)
- `enabled` boolean (default false), `enabledBy`, `enabledAt`
- `entries` list of CatalogEntry (unique by pluginId)
- `windowSchedule` String? (cron; null means only Apply now)
- `siteOrder` ordered list of site ids

## CatalogEntry
`pluginId`, `policy` (PINNED | LATEST_PATCH | LATEST), `pinnedVersion` (required when PINNED), `notes`, `addedBy`, `addedAt`, `requestId?`, `upgradeCeiling?` (set by rollback), `installedFromSiteId?`.
Rules: only ADMINISTER can set LATEST or edit; removal cancels queued actions (reason recorded).

## CatalogRequest
`id` (sequential), `requester`, `pluginId`, `version?`, `sourceUrl?` (redacted at display), `preview` (RequestPreview), `justification` (required), `approvals` list of (user, time), `status` (PENDING | APPROVED | REJECTED), `history` list of events (user, time, type, details incl. before/after), `comments`, `recordedSha256?`.
Rules: approval by the same user counts once; two distinct approvals → APPROVED, and an entry is created or the existing policy is used, then queued; rejection requires a comment; only the requester (or ADMINISTER) edits while PENDING; edit keeps approvals and flags "edited after approval"; retraction is allowed until approved; anonymous cannot file.

State: PENDING → APPROVED | REJECTED (terminal).

## RequestPreview
`kind` (PLUGIN_FILE | METADATA | UNRECOGNISED | REFUSED | TIMEOUT | TOO_LARGE), `pluginId`, `version`, `requiredCore`, `dependencies`, `size`, `signatureResult`, `verified` boolean, `httpStatus`, `contentType`, `snippet` (first 2 KB; absent when REFUSED), `sha256`, `fetchedAt`.

## PrivateUpdateSite
`id`, `name`, `url`, `certificatePem` (valid, not expired), `token` (`Secret`), `tokenParam` (default `token`), `owner`, `createdAt`, `position`. Pre-existing sites carry a `managedAsPrivate` flag only after conversion by an administrator.

## QueueEntry
`id`, `pluginId`, `action` (INSTALL | UPGRADE | ROLLBACK), `resolvedVersion`, `siteId`, `downloadUrl` (stored redacted), `sha256`, `queuedBy`, `requestId?`, `status`, `queuedAt`, `startedAt?`, `finishedAt?`, `reason?`, `advisoryUrl?`, `expectedSha256?` (for source URLs).
Status: QUEUED → RUNNING → INSTALLED | FAILED; QUEUED → SKIPPED_SECURITY_WARNING | AWAITING_SOURCE_CONFIRMATION (→ QUEUED on confirm) | CANCELLED. Completed entries are pruned after 400 days. Queued actions stay attributed to the user even if they lose the permission.

## AuditEvent
`time`, `user`, `type` (CATALOG_TOGGLED, ENTRY_*, REQUEST_*, SITE_*, ACTION_QUEUED, WINDOW_STARTED/FINISHED, INSTALL/UPGRADE/ROLLBACK_RESULT), `subject`, `details` (redacted).

## MaintenanceWindow
`schedule`, `running` flag (one run at a time), `lastRunAt`, `lastResult`.
