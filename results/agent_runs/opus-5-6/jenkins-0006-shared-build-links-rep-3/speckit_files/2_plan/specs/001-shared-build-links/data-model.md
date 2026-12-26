# Data Model: Shared Build Links

Classes are in `jenkins.share`. Reasons for these choices are in [research.md](research.md).

## SharedLink

File: `$JENKINS_HOME/shared-build-links/links/<reference>.xml`

| Field | Type | Rules |
|---|---|---|
| `reference` | String | `SL-` + 16 hex digits. Random, not secret, not derived from the id |
| `idHash` | String | SHA-256 of the id. The id itself is never a field here |
| `jobFullName` | String | Updated when the job is moved or renamed |
| `buildNumber` | int | |
| `buildStartTime` | long | Must match the build, otherwise the link is dead |
| `label` | String | Required, trimmed, 1–100 characters, no control characters |
| `sections` | Set of `ShareSection` | `SUMMARY` always present |
| `sharerId` | String | User id |
| `sharerName` | String | Name at creation, used in the re-run cause |
| `createdAt`, `lastExtendedAt` | Instant | `lastExtendedAt` is null until extended |
| `expiresAt` | Instant | Never null |
| `downloadLimit` | Integer | Null for unlimited, otherwise 1, 3, 5 or 10. Only with `ARTIFACTS` |
| `viewCount` | long | |
| `revokedAt`, `revokedBy` | Instant, String | Both null or both set. Never cleared |
| `downloads` | `DownloadLedger` | |
| `relatedDecisions` | Map of job full name to boolean | Keys follow renames; removed when the job is deleted |
| `reruns` | List of `RerunSlot` | |
| `deliveries` | List of `Delivery` | At most one email and one chat delivery per link |

**Effective expiry** = earlier of `expiresAt` and `(lastExtendedAt or createdAt) + current maximum lifetime`.

**States**

```text
            extend (sharer, while live)
             ┌────┐
             ▼    │
 create ──► LIVE ─┴─► EXPIRED ──┐
             │                  ├─► removed after 90 days
             └──────► REVOKED ──┘
 build or job deleted: removed at once, from any state
```

`LIVE` is necessary but not sufficient for access. Sharing can also be **suspended** by the controller, folder or job setting. Suspension is calculated on each request and never saved.

**Locking**: One lock per link covers its record. It is not held while calling the queue, sending data or making network requests.

## ShareSection

`SUMMARY`, `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`

| Section | Applies when | Sharer also needs | On related builds |
|---|---|---|---|
| Summary | always | | yes |
| Console | build has a log | | if on the link |
| Tests | a `SharedTestResultSource` returns results | | if on the link |
| Artifacts | build has artifacts | Run/Artifacts, where enforced | never |
| Related builds | always | | yes |
| Re-run | job is parameterizable, buildable, and has no file parameter value | Item/Build | never |

A running build may gain tests or artifacts later, so for a running build those sections can be chosen before any exist.

## DownloadLedger and Download

| Ledger field | Rules |
|---|---|
| `completed` | Number of completed downloads |
| `open` | List of unfinished `Download`s |

Used = `completed + open.size()`, never more than `downloadLimit`.

| Download field | Rules |
|---|---|
| `path`, `size`, `lastModified` | Identify the exact file |
| `sent` | Bytes sent, or allowed by the current lease |
| `reserved` | Bytes held by active connections |
| `ranges` | Merged ranges sent, at most 256 |

- `sent + reserved <= size + floor(size / 10)` at all times.
- Complete when `ranges` covers `[0, size)`. An empty file is complete at once.
- At startup, `reserved` becomes 0; `sent` already includes the last lease.

## RerunSlot

| Field | Rules |
|---|---|
| `id` | Random; also in the build's `SharedLinkRerunAction` |
| `requestedAt` | Counts towards 10 in any 24 hours |
| `queueId`, `buildNumber`, `result` | Filled in as known |
| `state` | `RESERVED → QUEUED → RUNNING → FINISHED`, or `CANCELLED` |

At most one slot per link in `RESERVED`, `QUEUED` or `RUNNING`. If scheduling is refused, the slot is removed and does not count. A deleted build counts as finished. Slots older than 24 hours are dropped once finished, except the latest.

## Delivery

| Field | Rules |
|---|---|
| `id` | Random |
| `type` | `EMAIL`, `SLACK`, `TEAMS`, `MATTERMOST`, `GOOGLE_CHAT` |
| `recipients` | Email only, 1–20 valid addresses |
| `webhookUrl` | `Secret`, chat only |
| `linkId` | `Secret`, removed in every final state |
| `timing` | `NOW`, `WHEN_FINISHED` |
| `attempts`, `nextAttemptAt` | First attempt plus retries after 1, 5 and 15 minutes |
| `lastError` | Kind of failure and HTTP status. No address, no response body |

```text
WAITING_FOR_BUILD ─► PENDING ─► SENDING ─► SENT
                        ▲          │
                        └─ retry ──┤
                                   └─► FAILED (after 4 attempts)
any unfinished state ─► ABANDONED (link no longer live)
```

A delivery found `SENDING` at startup returns to `PENDING`. A message may therefore be sent twice after a crash, but is not lost.

A link suspended by a setting at the time of an attempt is not live, so the delivery is abandoned.

## Settings

**ShareConfiguration** (controller, `@Symbol("sharedBuildLinks")`)

| Field | Default | Rules |
|---|---|---|
| `enabled` | on for new installations, off for upgrades | |
| `maxLifetimeDays` | 30 | 1–180. Lowering it rewrites existing expiries |
| `enabledSections` | all | Summary cannot be turned off |
| `sharers` | `ANYONE_WHO_CAN_READ` | or `EXPLICIT_PERMISSION` |
| `approvedWebhookHosts` | empty | Exact host with optional port, in addition to the built-in services |

**NoSharingJobProperty** (job): presence means sharing is off.
**FolderSharingSetting** (folder): `shared-build-links.xml` in the folder's directory.

Sharing is allowed for a job only if the controller, every containing folder and the job allow it.

## RecentWebhooks

`UserProperty` holding up to five entries, newest first: random `id`, `type`, `url` (`Secret`). Read only for the current user. Not shown on user pages or in the user API.

## DownstreamIndex

File `shared-build-links-downstream.txt` in the upstream build's directory. One line per downstream build: start time, number, job full name. Written only while the feature is on. A line is a hint; the downstream build's own cause is the proof.

## SharedLinkCause and SharedLinkRerunAction

On builds started by a holder.

- `SharedLinkCause`: `label`, `sharerName`. Shown in full to Jenkins users; printed to the log in general terms.
- `SharedLinkRerunAction`: `reference`, `slotId`. Not visible, not exported.
