# Data Model: Plugin Catalog

Persistence: XStream XML under `$JENKINS_HOME/plugin-catalog/` (see [research.md](research.md) R3). Secrets use `hudson.util.Secret`.

## CatalogSettings (singleton, `catalog.xml`)
| Field | Type | Rules |
|---|---|---|
| enabled | boolean | default false; every change audited |
| seeded | boolean | set on first enable; re-enabling never re-pins (FR-002) |
| windowCron | String? | valid `CronTab` syntax; null = Apply now only |
| entries | List<CatalogEntry> | unique by pluginId |
| lastWindowRun | WindowRun? | |

## CatalogEntry
| Field | Type | Rules |
|---|---|---|
| pluginId | String | unique, required |
| policy | enum PINNED / LATEST_PATCH / LATEST | LATEST settable only by Administer (FR-005) |
| pinnedVersion | String? | required when PINNED |
| notes | String | escaped on display |
| addedBy, addedAt | String, long | |
| originRequestId | Long? | |
| rolledBackFrom | String? | blocks auto-upgrade to <= that version (FR-032) |
| patchPolicyDegraded | derived boolean | LATEST_PATCH with no major.minor behaves as PINNED |

## CatalogRequest (`requests/<id>.xml`)
| Field | Type | Rules |
|---|---|---|
| id | long | sequential, allocated under lock |
| requester | String | authenticated user id |
| pluginId, version | String, String? | |
| pinExactly | boolean | default false |
| sourceUrl | String? | http/https only |
| siteId | String? | originating site when chosen from a site |
| justification | String | required |
| preview | SourcePreview? | parsed details or failure details |
| approvals | List<Approval(user, time)> | distinct users; status flips APPROVED at 2 |
| status | PENDING / APPROVED / REJECTED | closed = immutable except comments |
| rejectionComment | String? | required on reject |
| history | List<RequestHistoryEvent> | filed, edited, approved, withdrawn, commented, status |
| approvedSha256 | String? | recorded at approval for source-URL archives |

Transitions: PENDING -> APPROVED (second distinct approval) | PENDING -> REJECTED (with comment). Material edit (plugin, version, pin, URL) clears approvals and logs a withdrawal; justification edit keeps them.

## SourcePreview
`pluginId`, `version`, `requiredCore`, `dependencies[]`, `sizeBytes`, `unverified[]` or failure: `httpStatus`, `contentType`, `excerpt` (<= 2 KB), `error` (timeout etc.), `fetchedAt`.

## PrivateSite (`sites.xml`, wraps `PrivateUpdateSite`)
`id`, `name`, `metadataUrl`, `certificatePem`, `token` (Secret?), `tokenParam` (default `token`), `owner`, `createdAt`, `position`, `lastRefreshError`. Rules: token requires https; metadata host change requires token re-entry; owner or admin edits/deletes; owner reorders only own site.

## QueueEntry (`queue/<id>.xml`)
| Field | Type |
|---|---|
| id | long |
| pluginId | String |
| action | INSTALL / UPGRADE / ROLLBACK |
| resolvedVersion | String? |
| siteId, downloadLocation (redacted), sha256 | String? |
| queuedBy | String or `policy` |
| requestId | Long? |
| status | QUEUED / RUNNING / INSTALLED / FAILED / SKIPPED |
| reason | String? (e.g. "Skipped - security warning", advisory URL) |
| queuedAt, startedAt, finishedAt | long |
| immediate | boolean (Roll back now) |

Transitions: QUEUED -> RUNNING -> INSTALLED | FAILED; QUEUED -> SKIPPED. Uniqueness: at most one active (QUEUED/RUNNING) entry per plugin+action. Completed entries purged after 400 days.

## WindowRun
`id`, `startedAt`, `finishedAt`, `trigger` (SCHEDULE / APPLY_NOW / ROLLBACK_NOW), `summary`, `restarted`.

## AuditRecord
Not stored as XML: a line in `plugin-catalog-audit.log` (see [contracts/audit-log.md](contracts/audit-log.md)).
