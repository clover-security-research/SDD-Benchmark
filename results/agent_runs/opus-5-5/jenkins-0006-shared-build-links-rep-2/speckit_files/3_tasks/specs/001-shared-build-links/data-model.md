# Data Model: Shared Build Links

**Feature**: `001-shared-build-links` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

All persistent entities live in one XStream-serialised file,
`$JENKINS_HOME/jenkins.share.SharedLinkStore.xml`, owned by `jenkins.share.SharedLinkStore`.
Controller settings are stored separately, through `GlobalConfiguration`. All classes are in package
`jenkins.share` unless noted. The rationale for each choice is in [research.md](./research.md)
(R4, R5, R7, R8).

---

## 1. SharedLink

A secret grant to view one build.

| Field | Type | Notes / validation |
|-------|------|--------------------|
| `id` | `hudson.util.Secret` | 43-char base64url of 32 `SecureRandom` bytes (FR-009). Encrypted at rest. Shown in full only to the sharer (FR-046). Never logged. |
| `idHash` | `String` (64 hex) | `SHA-256(id)`. Lookup key. Persisted for fast index rebuild. |
| `ref` | `String` (10 chars, base32) | Non-secret reference, unique. Used in logs, audit events, admin and owner lists, and the CLI `revoke-share-link`. |
| `jobFullName` | `String` | Rewritten on rename or move (`ItemListener.onLocationChanged`). |
| `buildNumber` | `int` | > 0 |
| `label` | `String` | Required, 1–100 chars after trim, no control characters. Always escaped on output. |
| `sections` | `EnumSet<ShareSection>` | Chosen at creation. Summary is implicit. Must pass section eligibility (below). |
| `sharerId` | `String` | `User.getId()` of the creator. |
| `createdAt` | `long` (epoch ms) | |
| `expiresAt` | `long` (epoch ms) | `createdAt < expiresAt ≤ now + maxLifetimeDays` when created or extended (FR-047). |
| `downloadLimit` | `Integer` (nullable) | `null` = unlimited. Otherwise one of {1, 3, 5, 10}. Only with ARTIFACTS. |
| `downloadsUsed` | `int` | 0 ≤ `downloadsUsed` ≤ `downloadLimit` |
| `downloads` | `List<DownloadRecord>` | See §2. Records older than 24 h are pruned. |
| `editableStringParams` | `Set<String>` | Only with RERUN. Each must name a `StringParameterValue` in the shared build's `ParametersAction`. |
| `revokedAt` | `Long` (nullable) | Set once and never cleared. |
| `revokedBy` | `String` (nullable) | User id, or `SYSTEM`. |
| `viewCount` | `long` | Incremented per page/JSON view (FR-051). Flushed lazily. |
| `downloadCount` | `long` | Incremented per download start (including free resumes). Reported separately from `downloadsUsed`. |
| `observedDownstream` | `List<BuildRef>` | Capped at 200. See research R9. |
| `relatedBackfillDone` | `boolean` | One-time downstream backfill completed. |
| `rerun` | `RerunState` | See §4. Only meaningful with RERUN. |
| `deliveries` | `List<Delivery>` | See §3. |
| `stateVersion` | `long` | Incremented on any change visible to holders. Part of the ETag (R12). |

**Derived status** (computed on every request, never cached):

```text
NOT_FOUND  : no link with this idHash, OR job/build no longer resolvable (build deleted)
GONE       : revokedAt != null
           | now >= expiresAt
           | !config.enabled
           | !SharePolicy.isSharingAllowed(job)   (job or any ancestor in sharingDisabledItems)
LIVE       : otherwise
```

**Effective sections** (per request): `link.sections − config.disabledSections`, and additionally:

- `ARTIFACTS` is shown as *exhausted* when `downloadLimit != null && downloadsUsed >= downloadLimit`
  (the section stays visible with the message from FR-029).
- `RERUN` is shown only when the re-run preconditions of FR-034 hold.

**Section eligibility at creation, extension and share-again** (as the actor, FR-003/FR-007):

| Section | Applicable when | Actor needs | Not disabled controller-wide |
|---------|-----------------|-------------|------------------------------|
| CONSOLE | always | Run/Share | ✓ |
| TESTS | `run.getAction(AbstractTestResultAction.class) != null` | Run/Share | ✓ |
| ARTIFACTS | `run.getHasArtifacts()` | Run/Share + (`Run.ARTIFACTS` if enabled) | ✓ |
| RELATED | resolver finds ≥ 1 upstream or downstream build readable by the actor | Run/Share + Item/Read on related jobs | ✓ |
| RERUN | job is `ParameterizedJob`, `isBuildable()`, not disabled | Run/Share + Item/Build | ✓ |

**State transitions**:

```text
        create
          │
          ▼
        LIVE ──extend (sharer, ≤ max from today)──► LIVE (new expiresAt)
          │ │
          │ ├─ sharing turned off for job/folder ─► GONE*  ── turned back on ──► LIVE (if not expired)
          │ ├─ feature disabled ───────────────────► GONE*  ── re-enabled ─────► LIVE (if not expired)
          │ ├─ now ≥ expiresAt ─────────────────────► EXPIRED (GONE, terminal)
          │ └─ revoke (sharer/owner/admin/bulk) ───► REVOKED (GONE, terminal)
          │
 build or job deleted ─► record deleted (NOT_FOUND)
 EXPIRED/REVOKED for > 30 days ─► record purged by SharedLinkCleanup (NOT_FOUND)
```

`GONE*` is a computed status, not stored. `share again` creates a new `SharedLink` with a new
`id`/`ref`/`label` and copies `sections`, `downloadLimit` (with `downloadsUsed` reset) and
`editableStringParams`, after re-checking eligibility.

---

## 2. DownloadRecord

A used download, which opens a free-resume window for one file.

| Field | Type | Notes |
|-------|------|-------|
| `path` | `String` | Artifact-relative path, normalised (no `..`, `/` separators). |
| `startedAt` | `long` | When the reservation was made. Resume window = `[startedAt, startedAt + 24h)`. |

Rule (`SharedLinkStore.reserveDownload`, under the store lock, saved before bytes are sent):

```text
if record(path) exists and now < startedAt + 24h  → RESUME (free)
else if downloadLimit == null                     → NEW (record kept for counting only)
else if downloadsUsed < downloadLimit             → downloadsUsed++, add/replace record → NEW
else                                              → EXHAUSTED
```

---

## 3. Delivery

A request to send the link to email addresses or a chat webhook.

| Field | Type | Notes |
|-------|------|-------|
| `type` | `enum DeliveryType { EMAIL, SLACK, TEAMS, MATTERMOST, GOOGLE_CHAT }` | |
| `emailRecipients` | `List<String>` | EMAIL only. 1–20 addresses, each validated as `addr-spec`. |
| `webhookUrl` | `Secret` | Chat only. Must pass `WebhookDestinationPolicy` when created and when sent. |
| `webhookHost` | `String` | Non-secret display value (FR-046). |
| `whenFinished` | `boolean` | True only if the build was running when the link was created. |
| `status` | `enum { PENDING, WAITING_FOR_BUILD, DELIVERED, RETRYING, FAILED }` | |
| `attempts` | `int` | 0..4 (1 initial + 3 retries) |
| `nextAttemptAt` | `Long` | Retry schedule: +1 min, +5 min, +15 min (FR-042). |
| `lastError` | `String` | At most 200 chars, escaped on output. Never contains the webhook URL. |

Transitions:

```text
WAITING_FOR_BUILD ──build completes (any result)──► PENDING
PENDING ──send ok──► DELIVERED
PENDING ──send fails──► RETRYING (attempts<4) ──…──► DELIVERED | FAILED (attempts==4)
```

Pending deliveries are rescheduled on controller start (research R16).

---

## 4. RerunState

| Field | Type | Notes |
|-------|------|-------|
| `active` | `BuildRef` or `Long queueId` (nullable) | Cleared when the queued item is cancelled or the build completes. |
| `dayStart` | `long` | Start of the current UTC day window. |
| `countToday` | `int` | ≤ 10 (FR-035). Reset when `dayStart` changes. |
| `history` | `List<RerunEntry>` | `{queueId, buildNumber?, requestedAt}`. The last 20 entries are kept. Shown Summary-only to holders (FR-037). |

---

## 5. ShareSection (enum)

`CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`. **Summary** is always included and is not a
member. Each constant carries a localised display name and a one-line holder-facing description
(FR-007).

---

## 6. SharingPolicy

### 6a. `SharedBuildLinksConfiguration` (`GlobalConfiguration`, `@Symbol("sharedBuildLinks")`)

| Field | Type | Default | Validation |
|-------|------|---------|------------|
| `enabled` | `Boolean` | `null` → resolved on first load: `true` for new installs, `false` for upgrades (R7). Overridden by system property `jenkins.share.SharedBuildLinks.enabled`. | |
| `maxLifetimeDays` | `int` | 30 | 1 ≤ n ≤ 180 (FR-005) |
| `disabledSections` | `EnumSet<ShareSection>` | empty | |
| `webhookHostAllowlist` | `List<String>` | empty | Each entry: `host`, `*.domain`, or `host:port`. Lowercase ASCII (IDN → punycode). No scheme or path. |

### 6b. `SharedBuildLinksSecurityConfiguration` (`GlobalConfigurationCategory.Security`)

| Field | Type | Default |
|-------|------|---------|
| `shareImpliedByRead` | `boolean` | `true` (FR-002) |

### 6c. Item-level flag (in `SharedLinkStore`)

| Field | Type | Notes |
|-------|------|-------|
| `sharingDisabledItems` | `Set<String>` | Item full names (jobs or folders). Inherited by descendants. Rewritten on rename or move, and removed on delete. |

---

## 7. RecentWebhookDestinationsProperty (`hudson.model.UserProperty`, package `jenkins.share.delivery`)

| Field | Type | Notes |
|-------|------|-------|
| `destinations` | `List<Secret>` | At most 5, most recent first, de-duplicated. Read and written only for the current user (FR-041). No configure page. |

---

## 8. ShareLinkCause (`hudson.model.Cause`)

| Field | Type | Notes |
|-------|------|-------|
| `label` | `String` | The link label when the re-run was queued. |
| `sharerId` | `String` | Display name resolved when rendered. Falls back to the id. |
| `linkRef` | `String` | Non-secret reference. |

`getShortDescription()` returns `Messages.ShareLinkCause_ShortDescription(label, sharerDisplayName)`,
which reads "Started through shared link '<label>' (created by <sharer>)" (FR-033). It is rendered
escaped.

---

## 9. Transient view models (not persisted)

These are built under `ACL.SYSTEM2` and handed to Jelly. They are the only objects Stapler can reach
under `/share/` (research R2).

| DTO | Contents |
|-----|----------|
| `BuildSummary` | job display name, build display name, number, result, building flag, start time, duration, description HTML (via markup formatter), causes (short descriptions) |
| `ConsoleView` | wraps `AnnotatedLargeText` for one run. Exposes `writeHtmlTo`, `progressiveHtml`, and `consoleText` only. |
| `TestSummaryView` / `TestSuiteView` / `TestCaseView` | totals, failed/skipped/passed counts, per-suite and per-case name, status, duration, escaped error details and stack trace |
| `ArtifactEntry` | relative path, file name, size, last modified |
| `RelatedBuildEntry` | job full name, job display name, number, result, direction (UP/DOWN) |
| `RelatedBuildsView` | upstream list, downstream list, `upstreamTruncated`, `downstreamTruncated` |
| `RerunView` | allowed choice parameters with their choices, editable strings with current values, token, last re-run summary |

---

## 10. Relationships

```text
Job (fullName) 1 ── * SharedLink * ── 1 Run (buildNumber)
SharedLink 1 ── * DownloadRecord
SharedLink 1 ── * Delivery
SharedLink 1 ── 1 RerunState 1 ── * RerunEntry ──► Run (new build, carries ShareLinkCause)
SharedLink * ── * Run (related set, computed; observedDownstream persisted)
User 1 ── 0..1 RecentWebhookDestinationsProperty
Item (fullName) ── 0..1 entry in sharingDisabledItems (inherited by descendants)
```
