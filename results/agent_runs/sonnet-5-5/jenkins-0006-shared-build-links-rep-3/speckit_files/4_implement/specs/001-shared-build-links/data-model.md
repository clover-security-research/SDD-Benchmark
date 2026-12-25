# Data Model: Shared Build Links

## ShareLink (one XML file per link, `$JENKINS_HOME/share-links/<sha256(id)>.xml`)

| Field | Type | Notes |
|-------|------|-------|
| `idHash` | string | SHA-256 hex of the id; the id itself is never stored |
| `ref` | string | first 8 hex chars of `idHash`; only identifier used in logs/audit |
| `jobFullName`, `buildNumber`, `buildId` | string/int/string | follows rename/move (listener updates) |
| `label` | string | required, trimmed, max 200 chars |
| `sections` | set of `ShareSection` | subset of CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN (Summary implicit) |
| `creator` | string | user id kept as text only; no lookup at request time (FR-013/024) |
| `createdAt`, `expiresAt` | instant | `expiresAt` required; effective expiry = min(`expiresAt`, `createdAt` + current maximum) |
| `downloadLimit` | int? | null = unlimited; else one of 1,3,5,10 |
| `downloadsUsed` | int | incremented under the link lock |
| `viewCount` | long | best-effort, flushed lazily |
| `revoked` | (by, at)? | persisted before revoke returns |
| `readableJobs` | set of string | full names the sharer could read at creation; bounds related builds |
| `rerun` | counters | outstanding run references, timestamps of reruns in last 24 h |
| `ledger` | map artifactPath → `CoverageEntry` | see below |
| `deliveries` | list of `DeliveryRecord` | |

State transitions: `ACTIVE → EXPIRED` (time), `ACTIVE → REVOKED` (terminal), `ACTIVE ↔ SUSPENDED` (controller/folder/job off; derived, not stored). Extend moves `expiresAt` forward (≤ max from today).

Validation: label non-empty; sections ⊆ controller-enabled sections and applicable to the build; lifetime 1..max; custom date = end of day in controller zone, future, ≤ max; download limit only valid with ARTIFACTS; creator must hold SHARE and see the build.

## CoverageEntry
`length`, `fingerprint` (size+lastModified), sorted disjoint `[start,end)` intervals delivered, `inFlightClaims`. Whole coverage ⇒ `downloadsUsed++`, then coverage cleared.

## DeliveryRecord
`type` (EMAIL | CHAT), `destination` (emails, or webhook URL as `Secret`), `whenFinished` flag, `delivered` flag, `status` (PENDING, SENT, RETRYING, FAILED), `attempts` (0–3), `nextAttemptAt`, `lastFailure` (sanitised text, no URL).

## ShareLinks settings (`jenkins.share.ShareLinks.xml`)
`enabled`, `maxLifetimeDays` (1–180, default 30), `enabledSections`, `destinationAllowlist` (host patterns), `rerunMaxOutstanding` (1), `rerunPerDay` (10), `sharingOff` set of item full names (job/folder off switch, R-9), `settingsVersion` (bumped on any change; part of cache key).

## RecentDestinations (UserProperty)
Ordered list (max 5) of webhook URLs as `Secret`; exposed only to the owning user.

## ShareLinkCause
`Cause` subclass: `label`, `sharer` (text). Short description: `Started through shared link '<label>' (created by <sharer>)`.

## Relationships
Link → one build (by job full name + number); Link → 0..n delivery records; Job/folder → off-switch entry; User → ≤5 recent destinations; Build → 0..n links (deleted with it).
