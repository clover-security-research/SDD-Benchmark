# Data Model: Plugin Catalog

Persisted as XML under `$JENKINS_HOME` (see [research.md](research.md) #3).

## PluginCatalog (singleton)
`enabled` (bool, default false), `enabledBy`/`enabledAt`, `windowCron` (nullable String, validated by `CronTab`), `allowedFetchHosts` (list), `entries` (list of CatalogEntry), `siteOrder` (ordered list of site ids).

## CatalogEntry
`pluginId` (unique), `policy` (PINNED | LATEST_PATCH | LATEST), `pinnedVersion` (required if PINNED), `notes`, `addedBy`, `addedAt`, `requestId?`, `heldAtVersion?` (rollback hold), `policyFlag?` (non-parseable version fallback).
Rules: only administrators mutate. Removal never uninstalls. First enable seeds PINNED entries from installed plugins.

## PluginRequest
`id` (sequential long), `requester`, `pluginId`, `version?`, `pinned` (bool), `sourceUrl?`, `justification`, `status` (PENDING | APPROVED | REJECTED), `revision`, `approvals` (list of Approval{userId, time, revision}), `preview` (PreviewResult), `history` (RequestHistoryEvent list), `comments`, `rejectionComment?`.
State transitions: `PENDING → APPROVED` (two distinct approver ids), `PENDING → REJECTED` (approver, mandatory comment). Terminal states are read-only. An edit keeps approvals, bumps `revision` and appends history.

## PreviewResult
`kind` (SITE_METADATA | ARCHIVE | UNRECOGNISED | ERROR), `pluginId`, `version`, `requiredCore`, `dependencies`, `sizeBytes`, `signed` (bool), `httpStatus`, `contentType`, `bodyExcerpt` (≤2 KB), `message` (timeout, size limit, blocked address).

## PrivateUpdateSite (extends UpdateSite)
`id`, `displayName`, `url`, `certificatePem`, `token` (Secret, nullable), `tokenParam` (default `token`), `owner`, `createdAt`, `position`, `adminManaged` (set when the owner loses Plugins/Install).

## SiteShadowApproval
`siteId`, `pluginId`, `approvedBy`, `approvedAt`.

## QueueEntry
`id`, `type` (INSTALL | UPGRADE | ROLLBACK), `pluginId`, `resolvedVersion`, `siteId`, `downloadUrl` (redacted), `sha256`, `queuedBy`, `requestId?`, `status`, `reason?`, `advisoryUrl?`, `queuedAt`, `startedAt`, `finishedAt`.
Status: QUEUED → RUNNING → INSTALLED | FAILED | SKIPPED_SECURITY_WARNING | NO_OP | WAITING_ADMIN_APPROVAL | INTERRUPTED. Completed entries are pruned after 400 days.

## AuditRecord
`time`, `user`, `action` (enum covering the actions in FR-033), `subject`, `details` (no secrets).
