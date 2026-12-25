# Data Model: Shared Build Links

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's Key Entities section. Each is persisted as described in research.md R-2, and the Java types are listed in plan.md (Source Code). Field names are the intended XML element names.

## 1. ShareLink

A grant of access to one build. Stored in `<build dir>/shared-links.xml`, one list per build.

| Field | Type | Rules |
|-------|------|-------|
| `id` | string, 43 characters | Random, 256 bits from `SecureRandom`, base64url without padding. Unique across the controller. It is the address and a secret (spec Assumptions). |
| `jobFullName` | string | Full name of the job at creation. Updated on rename or move (R-12). |
| `buildNumber` | int | Number of the shared build. |
| `label` | string, 1 to 200 characters | Required, trimmed. Shown on the page and in the cause text (FR-020). |
| `sections` | set of `ShareSection` | Always contains `SUMMARY` implicitly; others only if enabled controller-wide and applicable (FR-046). |
| `sharerId` | string | Stable user id of the sharer (for display and audit). Still valid if the user is disabled or removed (FR-038). |
| `sharerName` | string | Display name at creation, shown on the page and in causes. |
| `createdAt` | instant | Set once. |
| `expiresAt` | instant, nullable | Null only while the build is kept forever (FR-033). Never later than `createdAt` plus the current maximum (R-9, R-13). |
| `downloadLimit` | int, nullable | Null (unlimited, default), or 1, 3, 5 or 10 (FR-015). |
| `downloadsUsed` | int | Files counted as one download once fully delivered (FR-016). Never above `downloadLimit` for new downloads. |
| `viewCount` | long | Page views counted per link (FR-042). |
| `revokedAt` | instant, nullable | Set when revoked. |
| `revokedBy` | string, nullable | User id of the revoker. |
| `extendedAt` | instant, nullable | Set by Extend (audit only). |
| `deliveries` | list of `ShareDelivery` | See section 3. |

**Derived state** (computed on each request, not stored):

```text
LIVE       = not revoked AND (expiresAt is null OR now < expiresAt) AND controller switch ON AND sharing allowed for job and folders
GONE       = revoked, or expired, or controller switch OFF, or sharing not allowed, or build missing
NOT_FOUND  = identifier not in the index (reveals nothing; FR-037)
```

Transitions:

```text
(created) --revoke-->  REVOKED        (GONE for holders; still listed to sharer/owner/admin as revoked)
LIVE      --time passes--> EXPIRED    (GONE)
LIVE      --sharing off (job/folder/controller)--> GONE, back to LIVE when sharing on again if not expired or revoked
LIVE      --extend (sharer, live only, new expiry <= max from today)--> LIVE
LIVE/EXPIRED --share again--> new ShareLink (original unchanged)
kept build unmarked --> expiresAt = now + max  (first request after change; R-13)
```

Validation at creation (service method, shared by dialog, HTTP and CLI):
- `label` required, 1 to 200 characters.
- Lifetime: 1, 7, 14 or 30 days, or a custom instant after now and no later than now plus the maximum (FR-002).
- `sections`: only enabled controller-wide and applicable to the build (FR-045, FR-046).
- `downloadLimit`: null, or one of 1, 3, 5, 10 (FR-015). Only meaningful when ARTIFACTS is in `sections`.
- The build must exist. Re-run is greyed out only when the job is disabled or not buildable (FR-046), not because the shared build is still running.

## 2. ShareSection (enum)

| Value | Shown to holder | Applicability (FR-046) | Controller switch (FR-045) |
|-------|------------------|-----------------------|----------------------------|
| `SUMMARY` | always | always | not switchable |
| `CONSOLE` | console output (refreshed if running) | always | yes |
| `TESTS` | test results | build has test results | yes |
| `ARTIFACTS` | archived files, with download limit | build archived at least one file | yes |
| `RELATED_BUILDS` | upstream chain and downstream builds (Summary, Console, Tests only on each related page) | at least one upstream or downstream build | yes |
| `RERUN` | Run again, with editable string and choice parameters | job not disabled and buildable | yes |

## 3. ShareDelivery

A record of sending a link by email or chat. Stored in the link's `deliveries` list.

| Field | Type | Rules |
|-------|------|-------|
| `id` | string | Unique within the link. |
| `channel` | enum: `EMAIL`, `SLACK`, `TEAMS`, `MATTERMOST`, `GOOGLE_CHAT` | Email only when an email sender is installed (R-8). |
| `destination` | email addresses, or a `Secret` webhook URL | Email addresses are removed with the link; webhook URLs are never shown to holders or logged in full (spec Assumptions). |
| `trigger` | enum: `NOW`, `WHEN_FINISHED` | `WHEN_FINISHED` only for builds still running at creation (FR-025). |
| `status` | enum: `PENDING`, `DELIVERED`, `FAILED`, `GAVE_UP` | `FAILED` means retries remain; `GAVE_UP` after the third retry. |
| `attempts` | list of `{at, httpStatus, error}` | Retry times at 1, 5 and 15 minutes after the failure (FR-026). Response bodies are not stored. |

Test sends (the dialog's Send test) are not stored: the result is returned to the dialog only (FR-023).

## 4. SharedBuild (derived)

Not stored separately. The build a link points to, identified by `jobFullName` and `buildNumber`. One build can have many links. The controller index (section 6) maps each link to its build.

## 5. RelatedBuild (derived)

Determined when the page is opened, never stored on the link (FR-013).

| Field | Source |
|-------|--------|
| `relation` | `UPSTREAM` (walk of `UpstreamCause` from the shared build, recursively) or `DOWNSTREAM` (relations index) |
| `jobFullName`, `buildNumber`, `result` | Build. Listed only if its job allows sharing (job flag and folders). |

Related pages: `/share/<id>/related/<job full name>/<number>/`. Shown: Summary, Console, Tests. Not shown: artifacts, download limit, Run again (FR-011).

## 6. ShareIndex (controller)

`$JENKINS_HOME/shared-links/index.xml`.

| Key | Value |
|-----|-------|
| link `id` | `jobFullName`, `buildNumber` |

Rebuilt from build directories if missing. Updated on create, delete, rename and move.

## 7. RelationEdge (controller)

`$JENKINS_HOME/shared-links/relations.xml`.

| Field | Rules |
|-------|-------|
| `upstreamJobFullName`, `upstreamBuildNumber` | Build that caused the downstream build. |
| `downstreamJobFullName`, `downstreamBuildNumber` | Build started by the upstream cause. |
| `startedAt` | Start time of the downstream build. |

Written by `RunListener.onStarted` for builds with an `UpstreamCause` (R-6). Deleted with either build. Backfilled once after upgrade.

## 8. SharingSettings (controller)

`$JENKINS_HOME/shared-links/settings.xml`, written by `ShareLinksConfiguration`.

| Field | Type | Default | Rules |
|-------|------|---------|-------|
| `enabled` | boolean | off on upgrade; on for new installations of 2.545 or later (FR-047) | System property `jenkins.share.ShareLinks.enabled`, when set, overrides (R-9). |
| `maxLifetimeDays` | int | 30 | 1 to 180 (FR-032). Lowering it shortens existing links (R-9). |
| `sectionEnabled` | map of `ShareSection` to boolean | all on | FR-045. |
| `folderSharingDisabled` | set of folder full names | empty | "Don't allow sharing" for folders and everything in them (FR-036). |

Job-level flag: `ShareJobProperty.sharingDisabled` (boolean, default false), stored in the job's `config.xml` (FR-036).

## 9. WebhookHistory (user)

A `UserProperty` on the sharer's user.

| Field | Rules |
|-------|-------|
| `recentWebhooks` | List of `Secret` webhook URLs, most recent first, at most five, no duplicates (FR-024). Shown to the sharer only. |

## 10. ShareAuditEvent

Not stored; emitted and logged. See [contracts/audit-events.md](contracts/audit-events.md).

## 11. PartialDownload (in memory)

Not persisted (R-5). Used only to recognise a resumed request.

| Field | Rules |
|-------|-------|
| `linkId`, `filePath` | Key. |
| `nextOffset` | Byte offset the next continuing request must start at. |
| `lastSeen` | Idle expiry of one hour. |
| `counted` | True once the file's last byte has been delivered; a later full download counts again (FR-016). |

Lost on restart (accepted limitation, R-5).

## Relationships

```text
Build 1 --- * ShareLink           (build dir file; index maps link id -> build)
ShareLink 1 --- * ShareDelivery   (inside the link)
ShareLink * --- 1 SharedBuild     (derived from jobFullName + buildNumber)
Build (upstream) 1 --- * RelationEdge --- 1 Build (downstream)
ShareLink -> RelatedBuild         (derived per page open: upstream walk + relation edges)
User 1 --- 1 WebhookHistory
Job 1 --- 1 ShareJobProperty
Folder ... SharingSettings.folderSharingDisabled (by full name)
```

## Invariants

1. A holder-facing response for a link must always be derivable from `LIVE` state, checked on the request (FR-034, SC-003).
2. `expiresAt` is never later than `createdAt` plus the current maximum, after clamping (SC-004).
3. `downloadsUsed` increases only when a file's last byte is delivered (FR-016), and no new download starts once it has reached `downloadLimit` (FR-017).
4. Sections on a link never grow after creation. Turning a section off controller-wide does not change the link's sections, but the holder sees no content for it (spec Assumptions).
5. Deleting a build or job removes its links, index entries and relation edges (FR-043). A missing build returns GONE, so a missed cleanup fails closed.
6. Email addresses and webhook URLs are removed with their link (spec Assumptions).
