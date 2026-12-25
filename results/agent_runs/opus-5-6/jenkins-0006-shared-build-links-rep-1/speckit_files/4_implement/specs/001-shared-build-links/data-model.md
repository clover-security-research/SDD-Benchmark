# Data Model: Shared Build Links

All types are in `jenkins.share`. Decisions are explained in [research.md](research.md).

## SharedLink

File: `$JENKINS_HOME/share-links/<reference>.xml`. Changes are made under a per-link lock and written atomically.

| Field | Type | Rules |
|---|---|---|
| `reference` | UUID | Not secret; used in lists, logs, events and management addresses |
| `idHash` | SHA-256, hex | Unique; the id itself is never stored here |
| `build` | `BuildRef` | See below |
| `label` | text | Required, trimmed, 1–100 characters, no control characters |
| `sections` | set of `Section` | `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`; Summary is implicit; never changes |
| `sharerId`, `sharerName` | text | From the creating user; the name is kept for display after deletion |
| `createdAt`, `extendedAt` | instant | `extendedAt` is null until extended |
| `expiresAt` | instant | Required; at most (`extendedAt` or `createdAt`) + current maximum |
| `revokedAt`, `revokedBy` | instant, user id | Set once |
| `downloadLimit` | 1, 3, 5, 10 or null | Only with `ARTIFACTS`; null means unlimited |
| `uses` | list of `DownloadUse` | Limited links only |
| `views`, `downloads` | counters | Approximate after a crash |
| `confirmedJobs` | set of job full names | Only with `RELATED`; updated on rename, removed on job deletion |
| `rerun` | `RerunState` | Only with `RERUN` |
| `deliveries` | list of `Delivery` | |

**BuildRef**: job full name, build number, build start time (ms). It resolves only if all three match.

### Link state

State is computed on each request, in this order:

| Order | Condition | Response |
|---|---|---|
| 1 | Id unknown | 404 |
| 2 | Feature disabled | 410 |
| 3 | Build doesn't resolve | 404, and the record is deleted if the build is gone |
| 4 | Revoked, or now is at or after the effective expiry | 410 |
| 5 | Sharing off for the job or an ancestor | 410 |
| 6 | Route belongs to a section not on the link, or turned off controller-wide | 404 |
| 7 | Otherwise | Served |

- Effective expiry = the earlier of `expiresAt` and (`extendedAt` or `createdAt`) + current maximum.
- Live → expired or revoked is final. Suspended by a switch → live again when the switch is turned on, if not expired or revoked.
- Build or job deletion removes the record from any state.

## DownloadUse

| Field | Rules |
|---|---|
| `path`, `size`, `modified` | Identify the file version; a different version needs its own use |
| `delivered` | Merged byte ranges |
| `repeatedBytes` | At most `size` |
| `state` | `OPEN` → `COMPLETE` when `delivered` covers the file; removed if nothing was delivered |
| active transfers | In memory only: range, position, last progress time, cancel flag |

Remaining uses = `downloadLimit` − number of uses. This can't be negative.

## RerunState

| Field | Rules |
|---|---|
| `acceptedAt` | Times of accepted reruns in the last 24 hours, at most 20 |
| `activeQueueId`, `activeBuild` | At most one active rerun |
| `latestBuild` | `BuildRef` shown to the holder |

`idle` → `queued` → `running` → `idle`. Queue refusal or cancellation returns to `idle`. A refusal by the queue doesn't count towards the 20.

## Delivery

| Field | Rules |
|---|---|
| `type` | `EMAIL`, `SLACK`, `TEAMS`, `MATTERMOST`, `GOOGLE_CHAT` |
| `recipients` | Email only: 1–10 addresses |
| `webhook` | `Secret`, webhook types only |
| `address` | `Secret` with the link's address; cleared in a final state |
| `when` | `NOW` or `WHEN_FINISHED` (only if the build is running) |
| `attempts`, `nextAttemptAt` | Up to four attempts: first, then after 1, 5 and 15 minutes |
| `status` | See below |
| `lastError` | Host, status code or error type; never an address or response body |

`WAITING_FOR_BUILD` → `DUE` → `SENDING` → `SENT`, or `DUE` again, or `FAILED` after the fourth attempt. Any non-final state → `CANCELLED` if the link is no longer valid. `SENDING` found at startup becomes `DUE`. A link that is suspended when a delivery is due also cancels it.

## RecentWebhooks

`UserProperty`, hidden from the user's configuration page and not exported. At most five entries, newest first: random entry id, type, `Secret` address, last-used time. The browser receives only the entry id and a shortened form (host and last four characters). Only the owner can use an entry.

## ShareLinksConfiguration

| Setting | Default | Rules |
|---|---|---|
| `enabled` | On for new installations, off for upgrades | See R10 |
| `maximumDays` | 30 | 1–180; lowering persists shorter expiries first |
| `availableSections` | All | Applies to existing links |
| `requireExplicitGrant` | Off | See R7 |
| `approvedWebhookHosts` | Empty | Exact `host` or `host:port`; no wildcards, schemes or paths |

## Switches

| Level | Storage | Who |
|---|---|---|
| Job | `SharingDisabledJobProperty` in the job's `config.xml` | Job/Configure on the job |
| Folder | `share-settings.xml` in the folder's directory | Job/Configure on the folder |

## Lineage

- **`share-downstream.xml`** in the upstream build's directory: child job full name, number, start time, time recorded. Deleted with the build.
- **`share-links/renames.xml`** (`JobRenameJournal`): old full name, new full name, time. Used only to resolve names recorded earlier.
- **`share-links/lineage-progress.xml`**: position of the background indexing.

## Holder view records

`SummaryView`, `ConsoleView`, `TestsView`, `TestCaseView`, `ArtifactsView`, `RelatedView` and `RerunView` are immutable and contain only text, numbers, times, enumerations and filtered markup. They never reference Jenkins model objects. Both HTML and JSON are produced from the same records.
