# Data Model: Plugin Catalog

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

XStream-persisted classes are ordinary classes with explicit fields. Times are epoch milliseconds. User fields hold user ids and are compared with `User.idStrategy()`.

## Storage

| Path under `$JENKINS_HOME` | Content |
|---|---|
| `jenkins.plugins.catalog.PluginCatalogConfiguration.xml` | Settings, entries, private sites, order, deleted site ids |
| `plugin-catalog/requests/<n>.xml` | One request |
| `plugin-catalog/actions/<uuid>.xml` | One queue entry, later history |
| `plugin-catalog/windows/<uuid>.xml` | One window run |
| `plugin-catalog/sites/<uid>.json` | Verified, token-scrubbed site metadata with its stamp |
| `plugin-catalog/audit/<yyyy-MM>.jsonl` | Audit records |

All state changes take one `CatalogLock`. Network and file downloads happen outside it; state is checked again after re-acquiring it.

## PluginCatalogConfiguration

| Field | Type | Rules |
|---|---|---|
| `enabled` | boolean | Default `false`. Turning off cancels queued actions |
| `seeded` | boolean | Set once; prevents a second first activation |
| `windowSchedule` | String | Cron syntax; empty means none |
| `windowTimeZone` | String | Optional valid zone id; a `TZ=` line in the schedule is refused |
| `allowedSourceHosts` | List\<String> | `host` or `host:port`, no wildcards |
| `entries` | List\<CatalogEntry> | Unique plugin id, ignoring case |
| `privateSites` | List\<PrivateSite> | Unique `uid` |
| `siteOrder` | List\<String> | Source keys; private sites precede `default`; unknown keys ignored |
| `deletedSiteIds` | Set\<String> | Never reused |

## PluginSource (value)

| Kind | Key | Identity |
|---|---|---|
| `DEFAULT` | `default` | `UpdateCenter.ID_DEFAULT` |
| `EXISTING` | `existing:<id>` | id and URL |
| `PRIVATE` | `private:<uid>` | uid |
| `SOURCE_URL` | `url` | full URL (`Secret`), display URL, SHA-256, request number |
| `UNASSIGNED` | `unassigned` | none; blocks install and upgrade |

A source that no longer resolves is shown as *Source missing*. There is no fallback.

## CatalogEntry

| Field | Type | Rules |
|---|---|---|
| `pluginId` | String | `[A-Za-z0-9][A-Za-z0-9._-]*` |
| `source` | PluginSource | Changed only by an administrator or an approved request |
| `policy` | `PINNED`, `LATEST_PATCH`, `LATEST` | Edited only by administrators; source-URL entries are always `PINNED` |
| `approvedVersion` | String | The pin, or the base for *Latest patch* |
| `pinOrigin` | `FIRST_ACTIVATION`, `ADMINISTRATOR`, `REQUEST` | Present only for `PINNED` |
| `notes` | String | Plain text, at most 4,000 characters |
| `addedBy`, `addedAt` | String, long | Set once |
| `requestNumber` | Integer | Optional; latest approved request |
| `rolledBackVersions` | Set\<String> | Skipped by automatic upgrades |

### Effect of an approved request on an entry

| Existing entry | Policy after | Approved version after |
|---|---|---|
| None, site source | *Latest patch*, or *Pinned* (`REQUEST`) if asked | requested |
| None, source URL | *Pinned* (`REQUEST`) | requested |
| *Latest* or *Latest patch* | unchanged | requested |
| *Pinned*, `FIRST_ACTIVATION` or `REQUEST` | unchanged; origin `REQUEST` | requested |
| *Pinned*, `ADMINISTRATOR` | unchanged | **unchanged**; requester and reviewers are warned |
| Any, source URL requested | *Pinned* (`REQUEST`); refused when filed if an administrator pinned another version | requested |

The source is updated in every row if the request names a different one, and the plugin is always queued.

## PrivateSite

| Field | Type | Rules |
|---|---|---|
| `uid` | UUID string | Immutable, never reused |
| `displayName` | String | 1–100 characters |
| `url` | String | HTTP(S), no user information; no query if a token is set |
| `certificate` | PEM string | Exactly one X.509 certificate with an RSA key |
| `token` | Secret | Optional; HTTPS only; at least 8 characters; write-only |
| `tokenParameter` | String | Default `token`; `[A-Za-z0-9._~-]+`; not `id` or `version` |
| `owner`, `createdAt` | String, long | Creator; the converting administrator for converted sites |
| `state` | `ACTIVE`, `AWAITING_CONFIRMATION` | See below |
| `changedBy` | Set\<String> | Stewards who changed URL or certificate since last confirmed |
| `lastFetch` | object | Time, result code, HTTP status, plugin count; no response content |

```text
register ──► ACTIVE ──Steward changes URL or certificate──► AWAITING_CONFIRMATION
               ▲                                                    │
               └── administrator, or Steward not in changedBy ──────┘
```

- An administrator's change to an `ACTIVE` site keeps it `ACTIVE`. It does not confirm earlier Steward changes.
- Confirming submits a digest of the URL and certificate shown; a stale digest is refused.
- Changing URL or certificate discards stored metadata and voids approvals on pending requests from the site.
- While awaiting confirmation: no install or upgrade, no new requests or approvals. **Test connection** works.

## PluginRequest

| Field | Type | Rules |
|---|---|---|
| `number` | int | Sequential |
| `requester`, `createdAt` | String, long | Signed-in user |
| `pluginId`, `version` | String | Version made concrete when filed; for a source URL both come from the file |
| `pin` | boolean | Forced on for source URLs |
| `source` | PluginSource | Existing, default, private or source URL |
| `justification` | String | Required, at most 4,000 characters |
| `preview` | SourcePreview | Source URLs only |
| `status` | `PENDING`, `APPROVED`, `REJECTED` | |
| `approvals` | List\<Approval> | `user`, `at`, `materialDigest`, `voidedAt`, `voidReason` |
| `rejection` | object | `user`, `at`, required `comment` |
| `history` | List\<HistoryItem> | `at`, `user` or `system`, type, old and new values |
| `approvedSnapshot` | object | Content, dependencies, warnings and pin increases shown at approval |

```text
PENDING ──two valid approvals──► APPROVED
   │ └── edit or changed content: stays PENDING, approvals voided
   └── reject with comment ────► REJECTED
```

A valid approval is not voided, matches the current `materialDigest`, is not by the requester, and is by a user who has a reviewing permission now. Only one per user counts. Digests are defined in [research R12](./research.md#r12-what-an-approval-covers).

## SourcePreview

| Field | Rules |
|---|---|
| `state` | `FETCHING`, `CHOOSE_PLUGIN`, `HASHING`, `READY`, `NOT_RECOGNISED`, `REFUSED`, `TIMED_OUT`, `FAILED` |
| `pluginId`, `version`, `requiredCore`, `dependencies`, `size` | From the manifest |
| `choices` | Plugins listed by an update site |
| `sha256` | Complete file; approval needs `READY` |
| `httpStatus`, `contentType`, `excerpt` | `NOT_RECOGNISED` only; excerpt at most 2 KB |

`REFUSED` stores no status, content, address or timing. A preview in progress at a restart becomes `FAILED` and can be retried.

## QueueAction

| Field | Rules |
|---|---|
| `id` | UUID |
| `kind` | `INSTALL`, `UPGRADE`, `ROLLBACK` |
| `pluginId` | |
| `resolvedVersion`, `source`, `downloadAddress`, `sha256` | Known after resolution; address has no user information or query |
| `rollbackTarget`, `confirmedDependents` | Rollback only |
| `origin` | User, or policy with window id |
| `requestNumber` | Optional |
| `dependencies` | Files installed with it: id, version, source, address, SHA-256 |
| `status`, `reason`, `advisoryUrl` | |
| `windowId`, `queuedAt`, `startedAt`, `finishedAt` | |

```text
QUEUED ─► RUNNING ─► RESTART_PENDING ─(after restart, version loaded)─► INSTALLED
   │         │               └─(after restart, not loaded)─► FAILED
   │         ├─► FAILED | BLOCKED | SKIPPED_SECURITY_WARNING | CANCELLED
   │         └─(controller stopped)─► INTERRUPTED
   └─► CANCELLED
```

- `INSTALLED` is displayed as *Installed*, *Upgraded* or *Rolled back* by kind.
- Reason codes: `VERSION_NOT_AVAILABLE`, `SOURCE_MISSING`, `SOURCE_UNASSIGNED`, `SITE_UNAVAILABLE`, `SITE_SIGNATURE`, `SITE_AWAITING_CONFIRMATION`, `NO_WARNING_DATA`, `CHECKSUM_MISSING`, `CHECKSUM_MISMATCH`, `FILE_DIFFERS_FROM_APPROVED`, `UNEXPECTED_PLUGIN`, `PIN_CONFLICT`, `DEPENDENCY_FAILED`, `DEPENDENCY_DISABLED`, `CORE_TOO_OLD`, `DEPENDENTS_CHANGED`, `ROLLED_BACK_VERSION`, `ENTRY_REMOVED`, `CATALOG_OFF`, `NOT_LOADED`, `IO_ERROR`.
- Two waiting actions are identical if kind, plugin and rollback target are equal. Queueing again returns the first. An approved request attaches its number to it.
- If nothing needs to change, the action ends as `INSTALLED` with "already at this version" and causes no restart.

## WindowRun

`id`, `trigger` (`SCHEDULE`, `APPLY_NOW`, `ROLLBACK_NOW`), `startedBy`, `startedAt`, `finishedAt`, refresh result per site, `warningDataAge`, `warningDataStale`, action ids, `restartRequested`.

## AuditRecord

`time`, `user` or `policy` with `window`, `event`, `subject`, `details`. Events are listed in [contracts/audit-log.md](./contracts/audit-log.md).

## Retention (daily)

- Completed actions, window runs: removed 400 days after completion.
- Closed requests: removed 400 days after closing, unless an entry or a kept action refers to them.
- Audit files: removed when their newest possible record is over 400 days old.
