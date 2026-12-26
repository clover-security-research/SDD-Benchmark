# Data Model: Shared Build Links

**Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All types are in package `jenkins.sharing` unless stated. "Persisted" means written with `XmlFile`/XStream under `$JENKINS_HOME`.

## SharedLink

One grant of access to one build. Persisted as `shared-build-links/<reference>.xml`. All mutation happens under the link's own lock and is saved before the effect becomes visible to a holder.

| Field | Type | Rules |
|---|---|---|
| `idHash` | String (64 hex) | SHA-256 of the id. The id itself is never stored (exception: `DeliveryRecord.pendingAddress`). Unique. |
| `reference` | String (12 hex) | Random, independent of the id. Unique. Used in lists, logs, events, management URLs, file name. |
| `jobFullName` | String | Updated on rename/move. |
| `buildNumber` | int | |
| `buildTimestamp` | long | Start time of the build at creation; a mismatch at resolution means the build was replaced → link purged. |
| `label` | String | Required, 1–100 characters after trimming, no control characters. Always rendered as text. |
| `sections` | `EnumSet<Section>` | Subset allowed by FR-003 for the sharer at creation/extension. Summary is implicit. |
| `sharerId` | String | User id at creation. Informational only; never used for access decisions (FR-046). |
| `sharerDisplayName` | String | Snapshot for the cause text and lists. |
| `createdAt` | Instant | |
| `expiresAt` | Instant | Always present. `≤ (createdAt or last extension) + maxLifetimeDays`. Clamped when the maximum is lowered. |
| `downloadLimit` | Integer or null | One of 1, 3, 5, 10; null = unlimited. Only meaningful with `ARTIFACTS`. |
| `downloadsUsed` | int | `≤ downloadLimit` when limited. |
| `countedDownloads` | `List<CountedDownload>` | Only for limited links. |
| `changeableParameters` | `List<String>` | Parameter names; each must be a text or choice parameter of the job at creation. Only with `RERUN`. |
| `parameterSignature` | `List<String>` | `name:definitionClass` of the job's parameters at creation. Only with `RERUN`. |
| `runsUsed` | int | `≤ maxRunsPerLink`. |
| `startedRuns` | `List<StartedRun>` | Builds queued through this link. |
| `relatedScope` | `Set<String>` | Job full names; follows renames. Only with `RELATED`. |
| `relatedScopeState` | `PENDING` / `READY` | Scope is treated as empty while `PENDING`. |
| `views` | long | Flushed from memory at most once a minute. |
| `revokedBy`, `revokedAt` | String, Instant | Both null or both set. Never cleared. |
| `deliveries` | `List<DeliveryRecord>` | |

**State** (derived, never stored):

```text
            create
              │
              ▼
   ┌───────► LIVE ◄────────┐  extend (sharer; expiresAt moves, never past the maximum)
   │          │  │         │
   │ sharing  │  └─────────┘
   │ back on  │
   │          ├── sharing off (job/folder) or feature off ──► SUSPENDED ──┐
   └──────────┼───────────────────────────────────────────────────────────┘
              ├── now ≥ expiresAt ──► EXPIRED   (terminal)
              ├── revoke ───────────► REVOKED   (terminal)
              └── build/job deleted ► record deleted
```

LIVE is the only state in which holder content is served. SUSPENDED, EXPIRED and REVOKED give the "no longer available" response; a missing record gives not-found. EXPIRED and REVOKED records are removed 30 days after `expiresAt`.

## Section (enum)

`CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`. Each has: the permission the sharer needs (research R6), an "applies to this build" test, and whether it is available on related pages (`CONSOLE`, `TESTS` only).

## CountedDownload

A download charged against the limit when it started (research R12).

| Field | Type | Rules |
|---|---|---|
| `path` | String | Artifact relative path, or `*zip*` for the archive. |
| `length`, `lastModified` | long | A request is attached only if both still match the file. |
| `startedAt` | Instant | Attachable for 24 hours. |
| `delivered` | list of byte ranges | Coalesced; at most 64 ranges, otherwise the download is closed to further requests. |
| `reserved` | list of byte ranges | In-flight responses; transient. |
| `resendable` | list of byte ranges | Tails of interrupted responses; each usable once. |

Invariant: within one counted download a byte position is in `delivered ∪ reserved` at most once, except through a single use of `resendable`.

## StartedRun

`queueId` (long), `buildNumber` (Integer, set when the build starts), `finished` (boolean). At most one entry per link may be unfinished.

## DeliveryRecord

| Field | Type | Rules |
|---|---|---|
| `type` | `EMAIL` / `CHAT` | |
| `destination` | `Secret` | Email address or webhook address. Shown in full only to the user who entered it; job owners and administrators see the email address and, for chat, the host only. |
| `whenFinished` | boolean | Only valid if the build was running at creation. |
| `status` | `PENDING` / `SENT` / `RETRYING` / `FAILED` / `SKIPPED` | `SKIPPED` when the link was no longer valid at send time. |
| `pendingAddress` | `Secret` or null | The link address, present only while `whenFinished` delivery is `PENDING`; erased afterwards. |
| `failureSummary` | String | Status code or exception class only; never a response body or address. |

At most 10 `EMAIL` records per link.

## SharedBuildLinksConfiguration (controller-wide)

Persisted by `GlobalConfiguration` as `jenkins.sharing.SharedBuildLinksConfiguration.xml`.

| Field | Default | Rules |
|---|---|---|
| `enabled` | on for new installations, off for upgrades | |
| `maxLifetimeDays` | 30 | 1–180. Lowering clamps live links. |
| `availableSections` | all | |
| `maxRunsPerLink` | 10 | 1–100. |
| `restrictToSharePermission` | off | Research R6. |
| `additionalChatHosts` | empty | Host names, optional `:port`; no wildcards, no IP literals. |
| `emailDeliveryEnabled`, `chatDeliveryEnabled` | on | |

## SharingPolicy (per job / folder)

Persisted as `jenkins.sharing.SharingPolicy.xml`: `disabledItems`, a set of item full names. Kept current on rename, move and delete. Sharing is allowed for a job when neither it nor any enclosing item is in the set.

## RecentChatDestinationsProperty (per user)

A `UserProperty`: up to five `Secret` webhook addresses, most recent first, no duplicates. Not exported, no configuration UI, readable only by the owning user through the share dialog.

## SharedLinkCause

`hudson.model.Cause` subclass with `reference`, `label`, `sharerId`, `sharerDisplayName`. Short description: "Started through shared link '<label>' (created by <sharer>)". Carries no id.

## Derived, never persisted

- **LinkAccess**: result of the per-request check — link snapshot, resolved build, route. The only object holder handlers receive.
- **SummaryModel / TestSummary / ArtifactEntry / RelatedEntry / RunStatus**: plain data rendered by holder views and the JSON contract ([contracts/holder-http.md](./contracts/holder-http.md)).
- **SharedLinkEvent**: reference, job, build, sharer, sections, event type. No id, no destination.
- **FragmentCache entries**: link-independent data of finished builds, ≤ 10 minutes (research R11).

## Relationships

```text
SharedBuildLinksConfiguration 1 ── governs ── * SharedLink
SharingPolicy                  1 ── gates ──── * SharedLink (via job and enclosing items)
Run (job full name, number)    1 ── has ────── * SharedLink
SharedLink 1 ── * CountedDownload
SharedLink 1 ── * StartedRun ── 1 Run (carrying SharedLinkCause)
SharedLink 1 ── * DeliveryRecord
User       1 ── 1 RecentChatDestinationsProperty
```
