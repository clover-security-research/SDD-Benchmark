# Data Model: Shared Build Links

**Feature**: `001-shared-build-links` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All persisted types are XStream-serialised by `XmlFile`, as elsewhere in Jenkins core. Package is
`jenkins.share` unless noted. "Secret" means `hudson.util.Secret` (encrypted at rest with the
controller's `ConfidentialStore`).

---

## 1. ShareLink (persisted: `$JENKINS_HOME/share-links/<ref>.xml`)

One link to one build.

| Field | Type | Notes / validation |
|---|---|---|
| `id` | Secret | 43-char Base64url of 32 `SecureRandom` bytes (FR-009). Never logged. Decrypted only to build the URL for authorised managers. |
| `idHash` | `String` (64 hex) | `SHA-256(id)`; in-memory index key. Not used directly in URLs. |
| `ref` | `String` (12 hex) | First 12 hex chars of `idHash`. Non-secret reference for logs, audit, management URLs (FR-058). Unique; on collision regenerate the id. |
| `jobFullName` | `String` | Job's `getFullName()`. Updated on rename/move (FR-053). |
| `buildNumber` | `int` | ≥ 1. |
| `label` | `String` | Required, trimmed, 1–200 chars, shown as escaped text (holder page title). |
| `sections` | `EnumSet<Section>` | Subset of {CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN}; may be empty (Summary only). |
| `sharerId` | `String` | `User.getId()` of creator. Never resolved for access decisions except FR-027 related-build filtering. |
| `createdAt` | `Instant` | |
| `expiresAt` | `Instant` | Required. `createdAt < expiresAt ≤ (createdAt or lastExtendedAt) + maxLifetimeDays` (FR-021). Clamped when admin lowers max (FR-022). |
| `lastExtendedAt` | `Instant?` | Set by Extend. |
| `downloadLimit` | `Integer?` | null = unlimited; otherwise one of {1, 3, 5, 10} via UI; REST/CLI accept 1–1000. Only allowed when ARTIFACTS ∈ sections. |
| `downloadsUsed` | `int` | ≥ 0; incremented at reservation (FR-031/032), also counted when unlimited. |
| `reservations` | `List<DownloadReservation>` | See §2. |
| `viewCount` | `long` | Incremented on each holder page (index) view, not on asset/console polls. |
| `lastViewedAt` | `Instant?` | For telemetry "opened at least once". |
| `reruns` | `List<RerunRecord>` | See §3. |
| `revoked` | `boolean` | |
| `revokedBy` | `String?` | User id; required when `revoked`. |
| `revokedAt` | `Instant?` | Required when `revoked`. |
| `sharedAgainFrom` | `String?` | `ref` of the source link (informational). |
| `deliveries` | `List<DeliveryRecord>` | See §4. |

**Derived state** (computed by `ShareLinkGuard`, never stored):

```text
            create
              │
              ▼
          ┌────────┐  now ≥ expiresAt           ┌─────────┐
          │  LIVE  │ ─────────────────────────▶ │ EXPIRED │──┐
          └────────┘                            └─────────┘  │
           │  ▲  │ revoke (sharer/owner/admin)                │ purge after 30 d
           │  │  └──────────────────────────▶ ┌─────────┐    ▼
           │  │                               │ REVOKED │──▶ (file deleted)
           │  │ sharing re-enabled            └─────────┘
           ▼  │ (job/folder/global)
        ┌──────────┐
        │ SUSPENDED│  (sharing disabled for job, an ancestor, or feature off)
        └──────────┘
   build or job deleted ─▶ link deleted immediately (404 afterwards)
   extend (LIVE only, sharer with Run/Share) ─▶ new expiresAt
```

- HTTP mapping: unknown/deleted → 404; EXPIRED, REVOKED, SUSPENDED → 410 (FR-017).
- REVOKED and EXPIRED are terminal. Extend is allowed only on LIVE links.
- SUSPENDED is not stored. It is evaluated per request from `ShareLinksConfiguration.enabled`
  and `SharingPolicy`.

**Invariants**

- I1: `expiresAt` is never null (SC-005).
- I2: `downloadsUsed ≤ downloadLimit` when a limit is set. This is enforced under the link's monitor.
- I3: `RERUN ∈ sections ⇒` the sharer had `Item.BUILD` at creation. `ARTIFACTS ∈ sections ⇒` the sharer
  had `Run.ARTIFACTS` at creation (FR-005). Both are checked by `ShareLinkService` and not re-checked
  per request (G4).
- I4: Effective sections at request time = `sections − ShareLinksConfiguration.disabledSections −
  {not applicable to the build now}` (FR-012, US3-5).

## 2. DownloadReservation (embedded in ShareLink)

| Field | Type | Notes |
|---|---|---|
| `path` | `String` | Artifact relative path, exactly as in `Run.getArtifacts()`. |
| `reservedAt` | `Instant` | Reuse window is 24 h (FR-032). Pruned when older. |

Rules: see research R11. There is one live reservation per `(link, path)`. A request for the same
path within the window does not increment `downloadsUsed`.

## 3. RerunRecord (embedded in ShareLink)

| Field | Type | Notes |
|---|---|---|
| `queueId` | `long` | From `Queue.Item.getId()`. |
| `buildNumber` | `Integer?` | Filled when the queue item starts (`RunListener.onStarted` matches `ShareLinkCause.ref`). |
| `requestedAt` | `Instant` | Used for the daily limit (rolling 24 h window) (FR-038). |

Rules: refuse if any record's build is queued or building. Refuse if the count of records within the
last 24 h is ≥ `rerunDailyLimit`. `rerunStatus` only exposes builds listed here (FR-040).

## 4. DeliveryRecord (embedded in ShareLink)

| Field | Type | Notes |
|---|---|---|
| `channel` | `String` | Channel id, e.g. `webhook`, `email` (Mailer plugin). |
| `destination` | Secret | Webhook URL or comma-separated addresses. Webhook URLs are never shown to anyone but their owner, and only in the dialog (FR-046). |
| `destinationHint` | `String` | Non-secret display: `hooks.slack.com/…`, `2 recipients`. |
| `webhookFormat` | enum? | SLACK, TEAMS, MATTERMOST, GOOGLE_CHAT. |
| `whenFinished` | `boolean` | Deliver on `RunListener.onFinalized` (FR-047). Only allowed if the build was running at creation. |
| `status` | enum | PENDING → SENT; PENDING → RETRYING (attempts 1–3) → SENT or FAILED. |
| `attempts` | `int` | 0–4 (1 initial + 3 retries). |
| `nextAttemptAt` | `Instant?` | +1 min, +5 min, +15 min (FR-047). Rescheduled on restart. |
| `lastError` | `String?` | Status code + truncated plain-text body (≤ 2 KB), no URL. |
| `sentAt` | `Instant?` | |

## 5. Section (enum)

`CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`. Summary is implicit and always included.

Applicability at dialog time (FR-003):

| Section | Applicable when | Extra permission (FR-005) |
|---|---|---|
| CONSOLE | always | — |
| TESTS | some `ShareableSection` for TESTS reports `isApplicable(run)` (JUnit plugin) | — |
| ARTIFACTS | `run.getHasArtifacts()` | `Run.ARTIFACTS` |
| RELATED | `RelatedBuildResolver` finds ≥ 1 upstream or downstream build | — |
| RERUN | job is `ParameterizedJob`, `isBuildable()`, not disabled | `Item.BUILD` |

## 6. ShareLinksConfiguration (persisted: `$JENKINS_HOME/jenkins.share.ShareLinksConfiguration.xml`)

| Field | Type | Default | Validation |
|---|---|---|---|
| `enabled` | `boolean` | new install: true; upgrade: false (research R3) | Overridden by system property `jenkins.share.ShareLinks.enabled` when set. |
| `maxLifetimeDays` | `int` | 30 | 1–180 (FR-055). Lowering clamps existing links (FR-022). |
| `disabledSections` | `EnumSet<Section>` | empty | — |
| `webhookHostAllowList` | `List<String>` | empty | Lower-cased hostnames, no scheme/port/wildcards. |
| `rerunDailyLimit` | `int` | 10 | 1–1000. |
| `rerunStringMaxLength` | `int` | 1000 | 1–100 000. |

Changes fire `ShareLinkListener.onSettingsChanged` and invalidate `SharePageCache`.

## 7. ShareLinksJobProperty (persisted in job `config.xml`)

`OptionalJobProperty<Job<?, ?>>`. Its presence means **Don't allow sharing builds of this job**. It has
no fields. It requires `Item.CONFIGURE` (normal job configuration). The folder equivalent
lives in `cloudbees-folder` as an `AbstractFolderProperty` implementing `SharingPolicy` (research R5).

## 8. ShareLinkRecentDestinations (persisted in the user's `config.xml`)

`UserProperty` with `List<Secret> urls` (max 5, most recent first, de-duplicated). It is only readable by
the owning user through `ShareAction.doRecentDestinations` (FR-046).

## 9. ShareLinkCause (persisted in the new build's `build.xml`)

`extends hudson.model.Cause`.

| Field | Type | Notes |
|---|---|---|
| `label` | `String` | Copied at queue time. |
| `sharerId` | `String` | Display uses `User.getById(id, false)` full name, falling back to the id. |
| `linkRef` | `String` | Non-secret ref; used to match `RerunRecord`. |

`getShortDescription()` → "Started through shared link '{label}' (created by {sharer})" (FR-037,
localised). `equals`/`hashCode` include `linkRef` so `CauseAction` counting works.

## 10. Run/Share permission

`Run.SHARE`: group `Run.PERMISSIONS`, id `Share`, implied by `Item.READ`, scope `RUN` (FR-054).

## 11. Transient view models (not persisted)

| Type | Purpose |
|---|---|
| `ShareLinkView` | Stapler object returned for `/share/<id>/`; holds the validated `ShareLink`, effective sections, and a lazily resolved `Run` reference that is never exposed to Stapler. |
| `SharedBuildSummary` | Job display name, build display name, number, result, start time, duration, formatted description (via `MarkupFormatter`), cause descriptions. |
| `SharedArtifact` | Relative path, file name, size. |
| `RelatedBuildRef` | Job full name, job display name, number, result, direction (UP/DOWN), depth. |
| `SharedRerunForm` | Editable string/choice parameters (name, description, current value, choices). Other parameters are listed by name only, sensitive ones omitted. |
| `SharePageCache.Key` | `(jobFullName, buildNumber, effectiveSectionsMask, view, locale, relatedPath)` (research R12). |

## 12. Relationships

```text
Job 1 ──── * Run 1 ──── * ShareLink 1 ──── * DownloadReservation
                              │ 1 ──── * RerunRecord ──▶ Run (new build, ShareLinkCause)
                              │ 1 ──── * DeliveryRecord
                              └── sharerId ──▶ User (may no longer exist)
User 1 ──── 0..1 ShareLinkRecentDestinations
Job/ancestor ItemGroup ──── 0..1 "don't allow sharing" (ShareLinksJobProperty / folder property)
Jenkins 1 ──── 1 ShareLinksConfiguration
```
