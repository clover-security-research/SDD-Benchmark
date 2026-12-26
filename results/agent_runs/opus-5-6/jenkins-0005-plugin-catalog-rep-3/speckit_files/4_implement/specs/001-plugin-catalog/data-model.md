# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Plan**: [plan.md](./plan.md) | **Decisions**: [research.md](./research.md)

All user references are user ids. Times are UTC instants. "Admin site" means an `UpdateSite` in `UpdateCenter`.

## Storage

| Data | Location under `$JENKINS_HOME` |
|---|---|
| Settings, entries, dependencies, private sites, order | `jenkins.plugincatalog.PluginCatalogConfiguration.xml` |
| Requests | `plugin-catalog/requests/<id>.xml` |
| Queue records | `plugin-catalog/queue/<id>.xml` |
| Window runs | `plugin-catalog/windows/<id>.xml` |
| Verified private site metadata | `plugin-catalog/sites/<siteId>.json` |
| Files being checked | `plugin-catalog/staging/` (emptied at startup) |
| Audit | `logs/plugin-catalog-audit.log` |

## SourceRef (value)

| Field | Notes |
|---|---|
| `kind` | `ADMIN_SITE`, `PRIVATE_SITE`, `SOURCE_LINK`, `UNKNOWN` |
| `id` | Site id, or request id for a link; absent for `UNKNOWN` |

`UNKNOWN` is used for seeded plugins that no admin site lists. Such an entry shows *Source unavailable* until an
administrator or an approved request sets a source. A reference is never resolved by site name.

## CatalogSettings

| Field | Rules |
|---|---|
| `enabled` | Default `false` |
| `seeded` | Set on first enablement; entries are never seeded again |
| `schedule` | Cron syntax, optional first line `TZ=…`; default empty; validated with `CronTabList` |
| `allowedInternalHosts` | Exact host names or IP literals; default empty |
| `siteOrder` | Ids of all sites; every private site precedes the default site |

## CatalogEntry

| Field | Rules |
|---|---|
| `pluginId` | Unique ignoring case; `[A-Za-z0-9][A-Za-z0-9._-]*` |
| `policy` | `PINNED`, `LATEST_PATCH`, `LATEST` (administrator only) |
| `approvedVersion` | Required; exact version for `PINNED`, baseline for `LATEST_PATCH` |
| `source` | SourceRef; a `SOURCE_LINK` requires `PINNED` |
| `linkArtifact` | For links: address (`Secret`), SHA-256, size |
| `heldBackVersions` | Versions rolled back; never chosen by policy |
| `notes` | Plain text |
| `addedBy`, `addedAt`, `requestId?` | Origin |
| `lastInstall?` | Version, source, redacted address, SHA-256, time, request, queue id. Kept after the queue record is purged |
| `lastEvaluation?` | Offered version and reason not installed, for display |

Removal cancels waiting actions and leaves the plugin installed.

**CatalogDependency** (`pluginId`, `requiredBy[]`, `source`, `installedAt`) records plugins installed only as dependencies.
It gives no permission to install or roll back the plugin on its own, and is dropped when an entry for the plugin is created.

## PrivateSite

| Field | Rules |
|---|---|
| `id` | `ps-<uuid>`, immutable, never reused; configuration as code may state `[a-z0-9-]{1,64}` not used by another site |
| `name` | Plain text, 1–100 characters |
| `address` | HTTP/HTTPS; no user information, query or fragment |
| `certificate` | One RSA X.509 certificate, PEM |
| `token?` | `Secret`; only with an HTTPS address; never returned to a page |
| `tokenParameter` | Default `token`; `[A-Za-z0-9_.-]{1,64}`, not `id` or `version` |
| `owner`, `createdAt` | Owner's rights apply only while they hold Plugins/Install |
| `trustRevision` | Digest of address and certificate |
| `pendingChange?` | `editor`, `trustRevision`, `confirmations[]` |
| `lastRefresh?` | Time, result, number of plugins |

Confirmation state: `CONFIRMED` → (Steward changes address or certificate) → `AWAITING_CONFIRMATION` → (administrator, or two
Stewards other than the editor, confirm the current `trustRevision`) → `CONFIRMED`.

- A further trust change by the Steward discards earlier confirmations. An administrator's trust change confirms itself; an
  administrator's change to another field does not confirm a Steward's waiting change.
- A trust change deletes cached metadata. Nothing is installed from the site while awaiting confirmation, and requests using
  it cannot be approved. **Test connection** still works.
- A new site starts `CONFIRMED`, since no entry uses it.

## CatalogRequest

| Field | Rules |
|---|---|
| `id` | Sequential, never reused |
| `requester` | Signed-in user |
| `status` | `PENDING`, `APPROVED`, `REJECTED` |
| `pluginId`, `requestedVersion?`, `pin` | From the form |
| `source` | SourceRef |
| `link?`, `chosenPlugin?` | Link as `Secret`; plugin chosen from a linked update site |
| `preview?` | Plugin, version, required core, dependencies, size; or status, content type, excerpt (≤ 2 KB) |
| `artifact?` | SHA-256, size, retrieved by, at |
| `resolved` | Exact version, plan summary, pinned dependency moves, flags (downgrade, replaces source, no compatible successor) |
| `contentDigest` | See [R13](./research.md#r13-what-an-approval-covers) |
| `revision` | Incremented on every change |
| `justification` | Required, plain text, ≤ 4,000 characters |
| `approvals[]` | `user`, `at`, `contentDigest`, `contentSummary`, `supersededAt?` |
| `history[]` | Append-only: `at`, `actor`, `type`, old and new values (links redacted), comment |

```text
PENDING --edit/refresh with new contentDigest--> PENDING (approvals superseded)
PENDING --justification edit--> PENDING (approvals kept)
PENDING --second counting approval--> APPROVED (entry created or moved, action queued)
PENDING --reject with comment--> REJECTED
```

An approval counts if its digest is current, its author is not the requester, differs from other counted authors, and holds
Plugins/Install or Overall/Administer when the count is taken. A link request accepts approvals only once `artifact` exists;
retrieving a file with another SHA-256 changes the digest. Limit: 20 `PENDING` requests per user.

Approval creates an entry with `LATEST_PATCH`, or `PINNED` if `pin` or a link. For an existing entry it changes
`approvedVersion` and `source` but not `policy`, except that a link source forces `PINNED`; reviewers are told so. It also
moves the pins listed in the approved plan.

## QueueRecord

| Field | Rules |
|---|---|
| `id` | Sequential |
| `action` | `INSTALL`, `UPGRADE`, `ROLLBACK` |
| `pluginId`, `fromVersion?`, `targetVersion?`, `resolvedVersion?` | `targetVersion` is set for rollbacks and approved exact versions |
| `requiredBy?` | Set when installed as a dependency |
| `source`, `sourceName` | Name at the time of the action |
| `downloadAddress?` | Redacted; absent for a retained copy |
| `sha256?` | Of the file installed |
| `queuedBy` | User, or system with `entry` and `requestId` or administrator |
| `approvedMoves[]` | Pinned dependency moves approved with the request |
| `windowId?`, `status`, `reason?`, `advisoryUrl?` | |
| `queuedAt`, `startedAt?`, `finishedAt?` | |

```text
QUEUED -> RUNNING -> INSTALLED_RESTART_REQUIRED -> INSTALLED
QUEUED -> CANCELLED
RUNNING -> SKIPPED | FAILED
RUNNING -> QUEUED        (deferred: warnings unavailable, or interrupted before the swap)
```

`reason` is a code with a localised message: `SECURITY_WARNING`, `WARNINGS_UNAVAILABLE`, `BLOCKED_BY_PINNED_DEPENDENCY`,
`DEPENDENCY_UNAVAILABLE`, `DEPENDENCY_DISABLED`, `DEPENDENCY_FAILED`, `BREAKS_DEPENDENT`, `SOURCE_UNAVAILABLE`,
`SOURCE_UNCONFIRMED`, `NOT_OFFERED`, `OUTSIDE_POLICY`, `REQUIRES_NEWER_CORE`, `CHECKSUM_MISSING`, `CHECKSUM_MISMATCH`,
`CONTENT_CHANGED`, `UNEXPECTED_PLUGIN`, `DOWNLOAD_FAILED`, `ENTRY_REMOVED`, `CATALOG_OFF`, `NOT_LOADED`.

At most one `QUEUED` or `RUNNING` record exists per plugin. Finished records are removed after 400 days.

## MaintenanceWindow

`id`, `trigger` (`SCHEDULE`, `APPLY_NOW`, `ROLLBACK_NOW`), `startedBy`, `startedAt`, `finishedAt?`, `refreshResults[]`,
`changedPlugins`, `restart` (`NOT_NEEDED`, `REQUESTED`, `NOT_SUPPORTED`). At most one unfinished run exists.

## AuditRecord

See [contracts/audit-log.md](./contracts/audit-log.md).
