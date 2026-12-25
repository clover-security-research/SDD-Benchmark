# Data Model: Shared Build Links

Java types are in `jenkins.share`. Reasons for these choices are in [research.md](research.md).

## Files

| File | Content |
|------|---------|
| `$JENKINS_HOME/share-links/links/<reference>.xml` | One `ShareLink`, including its claims, approvals, re-runs and deliveries |
| `$JENKINS_HOME/share-links/restrictions.xml` | Full names of jobs and folders with sharing off |
| `$JENKINS_HOME/share-links/renames.xml` | `JobRenameHistory`: old name, new name, time |
| `$JENKINS_HOME/jenkins.share.ShareLinksConfiguration.xml` | Controller settings |
| `$JENKINS_HOME/users/<user>/config.xml` | `RecentDestinationsProperty` (encrypted) |
| `<build dir>/downstream-builds.txt` | One line per downstream build: job, number, start time |

Changes to security or counting (create, extend, revoke, claim, re-run, delivery) are saved before the response starts. View
counts and download progress are saved at most once a minute, at the end of a download and at shutdown. If a revocation cannot
be saved, the link is still blocked in memory and the user gets an error. If a claim cannot be saved, the download is refused.
A link file that cannot be read is logged and skipped, so its link returns 404.

## ShareLink

| Field | Type | Rules |
|-------|------|-------|
| `reference` | UUID | Public name of the link; cannot open it |
| `idHash` | hex SHA-256 | Unique. The identifier itself is never stored, except encrypted in a pending delivery |
| `jobFullName`, `buildNumber`, `buildStartTime` | text, number, time | All must match the build. The name follows renames |
| `label` | text | Required, 1–100 characters after trimming; control characters rejected |
| `sections` | set of `Section` | Always contains `SUMMARY` |
| `sharerId`, `sharerName` | text | Name saved at creation, so it survives account removal |
| `createdAt`, `lastExtendedAt`, `expiresAt` | time | `expiresAt` is always present |
| `revokedAt`, `revokedBy` | time, text | Set once, never cleared |
| `views`, `firstViewedAt` | number, time | Counts openings of the front page (HTML), not JSON polling or refreshes |
| `downloadLimit` | 1, 3, 5, 10 or none | Only with `ARTIFACTS` |
| `claims` | list of `DownloadClaim` | Also kept for unlimited links, for the count shown in lists |
| `approvedJobs` | set of full names | Follow renames; removed when the job is deleted |
| `reruns` | list of `Rerun` | Entries older than 24 hours are dropped once finished |
| `deliveries` | list of `Delivery` | |

**Section**: `SUMMARY`, `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`.

### State

State is calculated, never stored. The first matching row applies.

| Condition | State | Holder gets |
|-----------|-------|-------------|
| No link has this hash, or its build is gone | Unknown | 404 |
| `revokedAt` is set | Revoked | 410 |
| Now is at or after `min(expiresAt, lastExtendedAt + maximum)` | Expired | 410 |
| Feature off, or the job or a parent folder is restricted | Suspended | 410 |
| Otherwise | Live | Content, if the section is both chosen and enabled |

Live can become any other state. Suspended returns to Live when sharing is turned on again. Revoked and Expired are final:
extending needs a Live link. Dead links keep only the fields needed for this table, until the build is deleted.

### Creating, extending, sharing again

1. Check the feature, restrictions, sign-in, Run/Share and section permissions as the current user.
2. Check values: known and enabled sections; expiry in the future and within the maximum; Tests and Artifacts present if the
   build has finished; Re-run only for a buildable job without file parameters.
3. **Extend** is for the original sharer and a Live link. It repeats steps 1–2 for the link's sections and sets `lastExtendedAt`.
4. **Share again** repeats steps 1–2 and makes a new link with its own identifier, claims, re-runs and view count.
5. Any failure refuses the request and names the field.

## Download claim

| Field | Rules |
|-------|-------|
| `path`, `size`, `lastModified` | Identify the file; a changed file needs a new claim |
| `sentRanges` | Merged byte ranges that were sent |
| `bytesCharged` | Bytes reserved or sent. Unsent bytes are returned when a request ends |
| `claimedAt`, `completedAt` | Complete once `sentRanges` covers the whole file |
| `activeFull` (memory only) | A request from byte 0 is running |

A **full** request starts at byte 0, with or without a `Range` header. A **resume** starts later. Decided under the link's lock:

| Request | Uses an existing claim when | Otherwise |
|---------|-----------------------------|-----------|
| Full | The claim is incomplete, not `activeFull`, and `bytesCharged` ≤ 2 × size | New claim |
| Resume | `bytesCharged` ≤ 2 × size, complete or not | New claim |
| `HEAD`, 304, 416, empty file | No claim needed | – |

With several candidates, prefer an incomplete claim, then the newest. A new claim needs `claims < downloadLimit`; if there is
none left, nothing is sent and the holder sees the message in the spec. After a restart, reserved bytes count as sent.

## Rerun

`rerunRef` (random), `queueId`, `buildNumber` (once started), `requestedAt`, `finished`. A new one is refused while another is
queued or running, or when 20 were requested in the last 24 hours. A failed scheduling attempt removes the entry. The new build
carries `SharedLinkRerunAction(reference, rerunRef)`, which must match before its status is shown.

## Delivery

| Field | Rules |
|-------|-------|
| `type` | `EMAIL`, `SLACK`, `TEAMS`, `MATTERMOST`, `GOOGLE_CHAT` |
| `recipient` | One email address, or an encrypted webhook URL. At most 20 addresses per link |
| `sendWhen` | `NOW` or `FINISHED` (running builds only) |
| `encryptedLinkUrl` | Removed on `SENT`, `FAILED` or `CANCELLED` |
| `attempts`, `nextAttemptAt`, `lastError` | `lastError` holds the status or error type, not the URL |

```text
WAITING_FOR_BUILD → PENDING → SENT
                       │  └→ PENDING (after 1, 5, 15 minutes) → FAILED
                       └→ CANCELLED (link not live)
```

Before each attempt, check again that the link is Live and the destination permitted. A suspended link also cancels delivery.
A destination that is no longer permitted is `FAILED` at once. Each address is its own delivery and counts toward the sharer's 60 messages an hour.

## Other records

- **ShareLinksConfiguration**: `enabled`; `maximumLifetimeDays` (1–180, default 30); `availableSections` (all);
  `jobReadGrantsShare` (`true`); `permittedDestinations` (`hostPattern`, `port`, `allowHttp`). Lowering the maximum also
  shortens stored expiries.
- **Restriction**: The full name of a job or folder. Follows renames; removed on deletion.
- **RecentDestinationsProperty**: Up to five type and encrypted URL pairs, newest first, no duplicates. Not exported through
  the API or shown on the user's configuration page.

## Related builds

Builds are nodes; an edge runs from upstream to downstream. A build is **visible** if its job is not restricted (nor any parent) and
is approved for the link, or passes the sharer check now. The shared build is always visible.

- **Chain** = the shared build, its ancestors and its descendants, reached only through visible builds.
- The list on the shared build and on descendants = their ancestors in the chain + their direct downstream builds in the chain.
- The list on an ancestor also leaves out downstream builds that do not lead to the shared build.
- An edge counts only if the downstream build still has the matching `UpstreamCause` and start times agree.
