# Data Model: Shared Build Links

**Feature**: `001-shared-build-links` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All classes are in package `jenkins.share` (Jenkins core) unless noted. Persisted classes are serialized with XStream (`Jenkins.XSTREAM2`) and must be listed in `XStream` allow-lists only if they fall outside the core package; core classes are allowed by default. Timestamps are `java.time.Instant` stored as epoch milliseconds (`long`) for XStream stability.

---

## 1. ShareLink (persisted, one file per link)

File: `$JENKINS_HOME/share-links/<ref>.xml`. In memory: `ShareLinkStore` indexes by `idHash`, `jobFullName`, `sharerId`.

| Field | Type | Notes / validation |
|---|---|---|
| `id` | `hudson.util.Secret` | 43-char base64url of 32 random bytes (FR-007). Encrypted at rest. Never logged (FR-050). |
| `idHash` | `String` (64 hex) | `SHA-256(id)`. Lookup key. Transient: recomputed on load. |
| `ref` | `String` | `sl-` + 12 lowercase hex chars, random, unique. Used in logs, events, file name, admin lists. |
| `jobFullName` | `String` | Updated on rename/move (FR-048). |
| `buildNumber` | `int` | |
| `label` | `String` | Required, trimmed, 1–200 chars, no control characters. HTML-escaped on output. |
| `sections` | `EnumSet<Section>` | Subset of {CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN}. Summary is implicit. |
| `editableParameters` | `List<String>` | Names of String/Choice parameters editable on Run again. Empty unless RERUN. Max 20. |
| `sharerId` | `String` | `User.getId()` of creator. Never anonymous (FR-002). |
| `createdAt` | `long` | |
| `expiresAt` | `long` | `<= base + maxLifetime` where base = creation or last extension (FR-046), or kept-build max (FR-047). |
| `keptBuildAtLastCheck` | `boolean` | Snapshot of `run.isKeepLog()` used by `ShareKeepLogListener`. |
| `downloadLimit` | `Integer` (nullable) | null = unlimited. Allowed: 1, 3, 5, 10. |
| `downloadsUsed` | `int` | `0 <= downloadsUsed <= downloadLimit`. |
| `downloads` | `Map<String, CountedDownload>` | Key = artifact `relativePath`. Entries older than 24 h are pruned on access. |
| `views` | `long` | Flushed periodically (R4). |
| `bytesServed` | `long` | Statistics only. |
| `revoked` | `RevocationInfo` (nullable) | |
| `rerun` | `RerunState` | |
| `deliveries` | `List<Delivery>` | Max 2 (one email, one chat). |
| `observedDescendantJobs` | `Set<String>` | Job full names recorded by `ShareLinkDescendantRecorder` (R14). Max 100. Updated on rename. |
| `lastExtendedAt` | `long` | |

Derived (not stored): `isExpired(now)`, `isLive(now)` = `revoked == null && now < expiresAt`, `downloadsExhausted()` = `downloadLimit != null && downloadsUsed >= downloadLimit`, `maskedUrl()`.

### State transitions

```text
            create (ShareLinkService.create)
                    │
                    ▼
               ┌────────┐  extend (sharer, still canShare)  ┌────────┐
               │  LIVE  │ ─────────────────────────────────▶│  LIVE  │ (new expiresAt)
               └────────┘                                   └────────┘
          │        │        │                 │
 revoke   │  now ≥ │        │ job/folder      │ feature disabled
 (sharer/ │ expires│        │ sharing off     │ (global)
 owner/   ▼   At   ▼        ▼                 ▼
 admin) REVOKED  EXPIRED  SUSPENDED ◀──────▶ SUSPENDED
          (final)  (final;  (410; returns to LIVE when re-allowed
                   extend    and still within expiry, US2 AS3)
                   not
                   allowed)
 build or job deleted ──▶ DELETED (file removed; id → 404)
```

- REVOKED and EXPIRED are terminal for serving. Expired and revoked links stay in the store for 30 days for audit and lists, then a `PeriodicWork` (`ShareLinkJanitor`, hourly) deletes their files.
- SUSPENDED is not stored. It is computed from settings on each request.
- Max-lifetime lowering and keep-forever unmarking change only `expiresAt` (FR-046, FR-047).

## 2. Section (enum)

`CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`. Each has: `displayName()`, `holderExplanation()` (the one-line text from FR-004), `isAvailableFor(Run)` (greying rules: TESTS ↔ `AbstractTestResultAction` present; ARTIFACTS ↔ `run.getHasArtifacts()`; RERUN ↔ job is `ParameterizedJob` && `isBuildable()` && not disabled; RELATED ↔ has an `UpstreamCause` or `RelatedBuildsResolver.hasDescendants(run)`), and `requiredSharerPermission()` (FR-005, R18). When a build is still running, TESTS and ARTIFACTS may be chosen even though they aren't available yet (Edge Cases).

## 3. CountedDownload (embedded)

| Field | Type | Notes |
|---|---|---|
| `countedAt` | `long` | Start of the 24 h free-resume window (FR-026). |
| `fileSize` | `long` | Size when counted. |
| `bytesServed` | `long` | Capped at `2 × fileSize`. |

Rule (under `synchronized (link)`): served-as-counted iff `now − countedAt < 24h && bytesServed < 2 × fileSize`. Otherwise this is a new download that needs a reservation (R9).

## 4. RevocationInfo (embedded)

`revokedBy` (user id, or `SYSTEM` for job-deleted/janitor), `revokedAt` (`long`), `reason` (`SHARER`, `JOB_OWNER`, `ADMINISTRATOR`, `BULK`).

## 5. RerunState (embedded)

| Field | Type | Notes |
|---|---|---|
| `lastQueueId` | `long` (0 = none) | Used to detect an in-flight item (FR-031). |
| `lastRunExternalizableId` | `String` (nullable) | Set when the queue item starts (`RunListener.onStarted` matching `ShareLinkCause.ref`). |
| `starts` | `List<Long>` | Timestamps within the last 24 h. Size ≤ 10 (FR-031). |

## 6. Delivery (embedded)

| Field | Type | Notes |
|---|---|---|
| `method` | `String` | Extension id: `email`, `chat`. |
| `chatService` | `ChatService` (nullable) | `SLACK`, `TEAMS`, `MATTERMOST`, `GOOGLE_CHAT`. Derived from host. |
| `webhookUrl` | `Secret` (nullable) | Shown masked (FR-037). |
| `emailAddresses` | `List<String>` | 1–20 (FR-034). |
| `sendWhenFinished` | `boolean` | Only valid when the build is running at creation (FR-038). |
| `status` | `DeliveryStatus` | `PENDING`, `SENT`, `RETRYING`, `FAILED`. |
| `attempts` | `int` | 0–4 (1 initial + 3 retries at 1/5/15 min). |
| `nextAttemptAt` | `long` | |
| `lastError` | `String` | Status code / exception class + short message. Never the response body or the URL. |

## 7. ShareLinksConfiguration (GlobalConfiguration, persisted)

File: `$JENKINS_HOME/jenkins.share.ShareLinksConfiguration.xml`.

| Field | Type | Default | Validation |
|---|---|---|---|
| `enabled` | `Boolean` | `true` on new install, `false` on upgrade (R17) | |
| `maxLifetimeDays` | `int` | 30 | 1–180 |
| `keptBuildMaxLifetimeDays` | `int` | = `maxLifetimeDays` | `maxLifetimeDays`–400 |
| `disabledSections` | `EnumSet<Section>` | empty | |
| `additionalWebhookHosts` | `List<String>` | empty | Lowercase DNS names. No wildcards except a leading `*.`. No IP literals. |

Side effects on save: see R17 (lifetime shortening) and log `settings-changed`.

## 8. ShareLinksSecurityConfiguration (GlobalConfiguration, Security category)

| Field | Type | Default |
|---|---|---|
| `jobReadImpliesShare` | `boolean` | `true` (FR-002) |

## 9. ShareLinkItemSettings (persisted)

File: `$JENKINS_HOME/share-links/item-settings.xml`. Field `disallowed: Set<String>` of item full names (jobs or folders). Maintained by `ItemListener.onLocationChanged/onDeleted`. Query: `isSharingAllowed(Item)` walks up the parents (R11).

## 10. ShareLinkRecentDestinations (UserProperty, persisted in user config)

`List<Secret> webhookUrls`, max 5, most recent first, de-duplicated. The descriptor has no configuration page (`isEnabled()`/config hidden). Accessors check that `User.current()` is the owning user (FR-037).

## 11. ShareLinkCause (Cause, persisted with the build)

Fields: `ref`, `label`, `sharerId`. `getShortDescription()` → `Messages.ShareLinkCause_ShortDescription(label, sharerDisplayName)` = "Started through shared link '{0}' (created by {1})". The display name is resolved with `User.getById(sharerId, false)` and falls back to the id (FR-032). No link id.

## 12. View models (not persisted, holder side)

- `SharedBuildModel`: `label`, `jobDisplayName`, `buildDisplayName`, `number`, `result` (`BallColor`/`Result` name), `building`, `startTime`, `durationString`, `description` (rendered with the controller's markup formatter, links to internal pages stripped as in R10), `causes` (short descriptions only).
- `ShareArtifactModel`: `relativePath`, `fileName`, `size`, `countedAlready`.
- `RelatedBuildModel`: `jobFullName`, `jobDisplayName`, `number`, `result`, `relation` (`UPSTREAM`/`DOWNSTREAM`), `depth`, `holderPath` (`related/<encoded full name segments>/<n>/`).
- `ShareTestsModel`: totals plus failed cases (`name`, `className`, `duration`, `errorDetails`, `stackTrace`).
- `RunAgainModel`: editable parameters (`name`, `type`, `description`, `defaultValue`, `choices`). Sensitive parameters are never included (FR-016).

## 13. Events and extension points (public API, `@since TODO`)

- `ShareLinkListener` (ExtensionPoint) receives `ShareLinkEvent { ref, jobFullName, buildNumber, sharerId, sections, actorId, kind, timestamp }`. It has no id or URL (FR-050).
- `ShareLinkDeliveryMethod` (ExtensionPoint): `id()`, `getDisplayName()`, `isApplicable()`, `validate(...)`, `deliver(ShareLinkMessage)`.
- `RelatedBuildsProvider` (ExtensionPoint): `Collection<Job<?,?>> candidateDownstreamJobs(Run<?,?> run)`.
- `SharingPolicy` (ExtensionPoint): `boolean isSharingAllowed(Item item)` (veto only).

## Relationships

```text
Job 1 ──── * Run 1 ──── * ShareLink * ──── 1 User (sharer, by id; may disappear)
ShareLink 1 ──── * Delivery
ShareLink 1 ──── * CountedDownload (keyed by artifact relativePath)
Run (started by link) ──── ShareLinkCause ──▶ ShareLink (by ref)
Item (job/folder) ──── ShareLinkItemSettings (disallowed flag, by full name)
User 1 ──── 1 ShareLinkRecentDestinations
```
