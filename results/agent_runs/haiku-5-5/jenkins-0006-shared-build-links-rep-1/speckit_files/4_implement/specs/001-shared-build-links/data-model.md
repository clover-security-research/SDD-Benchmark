# Data Model: Shared Build Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities follow the spec's Key Entities section. Storage is described in research R-4. Field names are the Java field names of the planned classes, and the XML element names follow the same names.

## SharedLink

One record per link. Stored in `<build root>/shared-links.xml` as a child of the build's link list.

| Field | Type | Rules |
|---|---|---|
| `id` | string | 43-character base64url of 32 random bytes (R-3). Unique across the controller. Immutable. |
| `jobName` | string | Job full name at creation, for display only. The build reference is authoritative (R-16). |
| `buildNumber` | int | Number of the shared build. Immutable. |
| `label` | string | Required, 1–120 characters after trim. Shown in the cause and deliveries. |
| `sections` | set of `Section` | Any subset of `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`. Summary is always on and not stored. Each must be allowed by the controller configuration and applicable to the build (FR-005). |
| `sharerId` | string | The user id of the sharer at creation. Used for display and for sharer-only actions. Holder access never reads it (FR-044). |
| `createdAt` | instant | Set once. |
| `expiresAt` | instant, nullable | Null only while the build is kept (FR-050). Must not exceed `lastExtendedOrCreated + maxLifetime` unless kept (FR-049). |
| `keptSince` | instant, nullable | Set when a kept-build link is made, cleared on unmark. Used for the unmark-day rule (FR-051). |
| `downloadLimit` | int, nullable | One of 1, 3, 5, 10, or null for unlimited (FR-004). |
| `downloadsUsed` | int | Starts at 0. Increments once per fully delivered file (R-9). Never exceeds `downloadLimit`. |
| `transfers` | list of `Transfer` | Open transfers for the reservation model (R-9). Removed on completion or lease expiry. |
| `revokedAt` | instant, nullable | Set when revoked. |
| `revokedBy` | string, nullable | The user who revoked (FR-058). Null when the revoker is the system (kept build deleted, job deleted). |
| `deliveries` | list of `Delivery` | One per email or chat destination (below). |

**Derived state** (computed, never stored):
- `REVOKED`: `revokedAt != null`.
- `EXPIRED`: `expiresAt != null && now >= expiresAt`.
- `SHARING_OFF`: the job or an ancestor folder has sharing disabled.
- `DISABLED`: the controller switch is off.
- `LIVE`: none of the above. Only `LIVE` links appear in the live-links lists (spec Assumptions).
- A link is served only in state `LIVE`; every other state returns the "no longer available" response (FR-045), except unknown ids, which return "not found" (FR-046).

**State transitions**:
```
created ──(extend, sharer or job owner rules)──▶ created (new expiresAt)
created ──(revoke)──▶ revoked                    (terminal)
created ──(now ≥ expiresAt)──▶ expired           (terminal; kept on disk until build delete)
created ──(sharing off)──▶ sharing-off ──(sharing on, not expired/revoked)──▶ created
created ──(build marked kept)──▶ kept (expiresAt = null)
kept    ──(build unmarked)──▶ created (expiresAt = unmarkDay + maxLifetime)
any     ──(build or job deleted)──▶ removed from disk and index
```

**Validation rules**:
- `label` required (US8 scenario 2).
- Lifetime: 1, 7, 14, 30 days or a custom date; custom date must not exceed `now + maxLifetime` (FR-003, US2 scenario 1).
- `sections` may include `TESTS` only when the build has test results, `ARTIFACTS` only when it archived artifacts, `RERUN` only when the job is enabled and buildable, `RELATED` only when the build has upstream or downstream builds (FR-005).
- Creating a second link to the same build is allowed (FR-008); the two records are independent.

## Transfer

Open download reservation inside `SharedLink.transfers`.

| Field | Type | Rules |
|---|---|---|
| `path` | string | Artifact relative path, as archived. |
| `length` | long | Full file length at admission. |
| `etag` | string, nullable | From the artifact store; used to match resumes. |
| `nextOffset` | long | Bytes delivered so far across all requests for this transfer. |
| `lastActivityAt` | instant | Updated on every request for the transfer. A transfer idle for 10 minutes is released (R-9). |

A transfer holds one reservation against the cap. It becomes a charge (`downloadsUsed + 1`) when `nextOffset == length` and the response completed without error.

## Delivery

One per email address or chat webhook destination on a link.

| Field | Type | Rules |
|---|---|---|
| `channel` | enum | `EMAIL`, `SLACK`, `TEAMS`, `MATTERMOST`, `GOOGLE_CHAT`. |
| `destination` | string | Email address, or webhook URL. The webhook URL is a secret for its service: it is stored, never logged in full (R-17). |
| `status` | enum | `WAITING_FOR_FINISH`, `PENDING`, `DELIVERED`, `FAILED`. `FAILED` means the retry budget is spent (FR-037). |
| `attempts` | int | 0–4 (first attempt plus three retries). |
| `nextAttemptAt` | instant, nullable | Scheduled time of the next attempt. Null when delivered or failed. |
| `lastStatusCode` | int, nullable | HTTP status returned by the service, or null for an I/O failure. |
| `lastResponseBody` | string, nullable | Body returned, trimmed to 2 KB for storage. Test sends show the untrimmed body in the dialog (FR-033). |
| `lastError` | string, nullable | Local error text for failures that did not produce a response (timeout, DNS). |
| `sendWhenFinished` | boolean | True when the sharer chose delivery on completion (FR-036). |

**Rules**:
- A delivery with `sendWhenFinished = true` is `WAITING_FOR_FINISH` until the build completes or is aborted, then becomes `PENDING` with `nextAttemptAt = now`.
- Retry times are fixed relative to the first attempt: +1, +5, +15 minutes (FR-037).
- Delivery for a revoked or expired link does not run, and the record shows that reason.

## RecentDestinations (per sharer)

Stored in the sharer's `SharedLinkUserProperty`.

| Field | Type | Rules |
|---|---|---|
| `webhookUrls` | list of string | At most 5, most recent first. Updated on each successful or attempted webhook send from the Share dialog. Visible only on that user's own page (FR-035). |

## SharedLinkConfiguration (controller)

| Field | Type | Rules |
|---|---|---|
| `enabled` | boolean | Default: on for new installs, off for upgraded controllers (FR-056). Turning it off stops all links on the next request (FR-057). |
| `maxLifetimeDays` | int | 1–180, default 30 (FR-055). |
| `sectionsAllowed` | set of `Section` | Console, Tests, Artifacts, Related builds, Re-run, each on by default (FR-055). |

## SharedLinkJobProperty / SharedLinkFolderProperty

| Field | Type | Rules |
|---|---|---|
| `sharingDisabled` | boolean | Default false. The folder value applies to every job under it (FR-054). |

## Index (in memory, not persisted)

`Map<String linkId, BuildRef>` where `BuildRef` is the stable reference used by the build store (R-4). Rebuilt at startup and updated on every mutation. Used only to find a link's build; it never grants access by itself.

## Relationships

- Build (1) — (0..n) SharedLink. A link belongs to one build; a build can have many links.
- SharedLink (1) — (0..n) Delivery.
- SharedLink (1) — (0..n) Transfer while downloads are in progress.
- Job (1) — (0..1) SharedLinkJobProperty. Folder (1) — (0..1) SharedLinkFolderProperty.
- User (1) — (0..1) SharedLinkUserProperty (recent webhook URLs).
- Related builds are not stored on the link (spec Key Entities; R-11).

## Reserved identifiers in the spec

- "Share again" creates a second `SharedLink` with the same `buildNumber`; the two links never share state (FR-008).
- Related-build addresses use the job full name at view time plus build number; they are derived, not stored (FR-020).
