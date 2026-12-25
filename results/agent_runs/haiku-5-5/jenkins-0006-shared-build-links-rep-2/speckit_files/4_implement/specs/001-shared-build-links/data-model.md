# Data Model: Shared Build Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from spec.md "Key Entities" and the requirements. Each entity lists its fields, validation, and the states it can move through. Storage is described in research.md Decision 2.

## Storage summary

| Entity | Stored in | Key |
|--------|-----------|-----|
| ShareLink | `$JENKINS_HOME/share-links.xml` (global store) | `id` |
| DeliveryRecord | Inside its ShareLink in the same file | `id` within the link |
| DownloadReservation | Active reservations in memory; completed counts in the ShareLink | (link id, artifact path, session) |
| RecentDestinations | User property of each sharer | user id |
| Controller settings | Global configuration (`ShareLinkGlobalConfiguration`) | singleton |
| Job and folder sharing switch | Job property and folder property | job or folder |

The related-build relation is not stored (FR-018).

---

## ShareLink

One record per link. Several links can point to the same build (FR-007).

| Field | Type | Rules |
|-------|------|-------|
| `id` | string | At least 256 bits of randomness, URL-safe encoding (FR-008). Unique across the store. Never reused. |
| `label` | string | Required, non-blank, trimmed, maximum 200 characters. Shown to holders and in the build cause. |
| `jobFullName` | string | Full name of the job the build belongs to. Updated on rename or move (FR-052). |
| `buildNumber` | int | Number of the shared build. Must exist when the link is created. |
| `sections` | set of Section | Subset of {CONSOLE, TESTS, ARTIFACTS, RELATED_BUILDS, RERUN}. Summary is always included. Each section must apply to the build at creation (FR-004, FR-005). |
| `creatorId` | string | Id of the user who created or last extended the link. Kept after the account is disabled or removed (FR-043). |
| `creatorName` | string | Display name at creation, shown as the creator. Kept for the same reason. |
| `createdAt` | instant | Creation time. Set once. |
| `expiresAt` | instant, nullable | Expiry time. Null only when the build is marked "Keep this build forever" (FR-050). |
| `lastExtendedAt` | instant, nullable | Last extension time. Used for the maximum-lifetime check (FR-049). |
| `downloadLimit` | int, nullable | One of 1, 3, 5, 10, or null for unlimited (FR-020). Only meaningful when ARTIFACTS is in `sections`. |
| `downloadsCompleted` | int | Completed artifact downloads. Never exceeds `downloadLimit` (FR-021, SC-005). Starts at 0. |
| `viewCount` | long | Number of holder page views, shown on the build's link list (FR-056). |
| `revokedAt` | instant, nullable | Set when revoked. Once set, the link is refused for every request (FR-039). |
| `revokedById` | string, nullable | Who revoked the link (FR-039). |
| `deliveries` | list of DeliveryRecord | Email and chat attempts for this link (see below). |

**Validation rules**
- `expiresAt - createdAt <= maxLifetime` at creation, and `expiresAt - lastExtendedAt <= maxLifetime` at extension, unless the build is kept forever (FR-049, FR-050).
- `maxLifetime` is the controller setting, 1 to 180 days, default 30 (FR-047).
- `expiresAt` must be after `createdAt` (and after `lastExtendedAt` at extension). An extension must move the expiry later, not earlier (FR-006).
- `downloadLimit`, when set, must be one of 1, 3, 5, 10 (FR-020).
- Sections requested for a link must be allowed controller-wide (FR-047) and must apply to the build (FR-004). A section that does not apply is refused with an error naming it (FR-005).
- A link can be shared again with a new `label` (FR-007). The original is not changed.

**Lifecycle (state transitions)**

```text
            create                             revoke (sharer, job owner, admin)
  (none) ─────────────▶ LIVE ───────────────────────────────────────────▶ REVOKED
                         │  ▲                                              (final)
   extend (FR-006)       │  │ extend
                         ▼  │
                        LIVE
                         │
          expiresAt passes (not kept forever)
                         ▼
                      EXPIRED ────── (final; extension is refused after expiry)

  LIVE ──▶ SUSPENDED ──▶ LIVE     job or folder sharing turned off / on (FR-046)
  LIVE ──▶ SUSPENDED ──▶ LIVE     controller feature turned off / on (FR-047)
     (SUSPENDED is derived per request; the stored record is not changed,
      so links return when the switch is turned back on, if still valid)

  build or job deleted ──▶ removed from the store (URL then returns NOT FOUND, FR-051)
```

Derived access decision (`ShareLinkAccess`, one per request):
1. Unknown id → NOT_FOUND.
2. Revoked, expired, or switched off (feature, job, or folder) → GONE.
3. Otherwise → OK.

**Kept builds**: When the build is marked "Keep this build forever", `expiresAt` is null and the link has no expiry of its own (FR-050). When the build is unmarked, `expiresAt` is set to `now + maxLifetime` at that moment (FR-050, spec). This transition is recorded as a `lastExtendedAt` change.

---

## DeliveryRecord

One email or chat delivery for a link. A single record can cover several email recipients.

| Field | Type | Rules |
|-------|------|-------|
| `id` | string | Unique within the link. |
| `type` | enum | EMAIL or CHAT. |
| `destination` | string | For EMAIL: the recipient addresses. For CHAT: the webhook service and host, and never the full secret URL in logs. |
| `service` | enum, nullable | For CHAT: SLACK, TEAMS, MATTERMOST, GOOGLE_CHAT. |
| `status` | enum | WAITING (send when finished), PENDING (due now or scheduled for a retry), SENT, FAILED (after the third retry). |
| `attempts` | int | Number of attempts made, 0 to 4 (first attempt plus three retries, FR-033). |
| `nextAttemptAt` | instant, nullable | Set on PENDING. Retry times are first failure + 1, + 5 and + 15 minutes (FR-033). |
| `lastResponseStatus` | int, nullable | Chat service status returned to the sharer (FR-030, SC-008). |
| `lastResponseBody` | string, nullable | Chat service body returned unchanged (FR-030, SC-008). Stored only for the sharer's view. |
| `lastError` | string, nullable | Mail or network error text, shown on the link list. |
| `sendWhenFinished` | boolean | True when created for a running build (FR-032). |

**State transitions**

```text
  WAITING ──(build completes or is aborted)──▶ PENDING
  PENDING ──(attempt ok)──▶ SENT
  PENDING ──(attempt fails, attempts < 4)──▶ PENDING (nextAttemptAt advanced)
  PENDING ──(attempt fails, attempts == 4)──▶ FAILED
```

Validation: at most one WAITING record per link per destination. A SENT record is never sent again (spec "delivered once").

---

## DownloadReservation (in memory)

Represents one download in progress. Not stored, so a restart releases it (the holder can start again, and the count is not affected because it only changes on commit).

| Field | Type | Rules |
|-------|------|-------|
| `linkId` | string | The link. |
| `artifactPath` | string | Path of the artifact within the build. |
| `bytesDelivered` | long | Offset of the last byte sent. A resumed request must start at this offset to continue the session. |
| `contentLength` | long | Size of the file, so the final byte is known. |
| `lastActivityAt` | instant | Updated on every chunk. Reservation released when idle for 10 minutes (research.md Decision 6). |

**Invariants**
- `downloadsCompleted + count(active reservations for the link) <= downloadLimit` at every reservation (FR-021, SC-005).
- A reservation is committed exactly once, when `bytesDelivered == contentLength` (FR-021).
- A reservation that ends before its final byte is released and does not change `downloadsCompleted` (spec User Story 9 scenario 3).

---

## RecentDestinations (per user)

| Field | Type | Rules |
|-------|------|-------|
| `userId` | string | Owner. Only that user can read it (FR-054). |
| `webhookUrls` | list of string | Up to 5 distinct URLs, most recent first (FR-031). Each URL is `https`. |

---

## Controller settings (global configuration)

| Field | Type | Default | Rules |
|-------|------|---------|-------|
| `enabled` | boolean | Off for upgraded controllers; on for new installs (FR-048) | The system property `jenkins.share.ShareLinks.enabled` can force it on during preview (spec Assumptions). |
| `maxLifetimeDays` | int | 30 | 1 to 180 (FR-047). |
| `sectionAvailable` | map section → boolean | All on | Controller-wide availability of CONSOLE, TESTS, ARTIFACTS, RELATED_BUILDS, RERUN (FR-047). |
| `runShareImpliedByRead` | boolean | On | Administrators can turn off the Job/Read implication of Run/Share (FR-045). |

---

## Job and folder sharing switch

| Field | Type | Default | Rules |
|-------|------|---------|-------|
| `sharingEnabled` (job property) | boolean | On | Set under the job configuration by a user with Job/Configure (FR-046). |
| `sharingEnabled` (folder property) | boolean | On | Applies to every job under the folder (FR-046). Off at any level in the ancestor chain stops sharing for that job. |

A job's effective sharing is on only when no property in its ancestor chain turns it off.

---

## Relationships

- ShareLink → one build (by `jobFullName` and `buildNumber`). Many ShareLinks can point to one build.
- ShareLink → many DeliveryRecord (owned).
- ShareLink → many active DownloadReservation (in memory).
- RecentDestinations → one user.
- Build → related builds (derived on each page view; never stored). Upstream from `UpstreamCause`; downstream by reversing the same relation (FR-014, FR-018).
