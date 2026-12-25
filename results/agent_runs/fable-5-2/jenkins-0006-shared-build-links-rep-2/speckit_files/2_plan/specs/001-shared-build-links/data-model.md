# Data Model: Shared Build Links

**Feature**: `001-shared-build-links` | **Date**: 2026-12-25 | Background: [research.md](./research.md)

All entities are Java objects in `jenkins.share`, persisted with XStream (`XmlFile`) under `$JENKINS_HOME`. There is no database.

## Storage layout

```text
$JENKINS_HOME/
├── jenkins.share.SharedBuildLinksConfiguration.xml     # controller settings
├── shared-build-links/
│   ├── links/<reference>.xml                           # one SharedLink each
│   └── downstream-index.xml                            # DownstreamIndex
├── jobs/<job>/config.xml                               # DisableSharingJobProperty (jobs)
├── jobs/<folder>/shared-build-links.xml                # sharing switch for item groups
└── users/<id>/config.xml                               # RecentWebhooksProperty
```

## SharedLink

One grant of access to one build.

| Field | Type | Rules |
|-------|------|-------|
| `reference` | String, 16 chars base32 | Random, unique, immutable. Public handle used in lists, logs, events and management URLs. Cannot open the link. |
| `tokenMac` | String (hex) | `HMAC-SHA-256` of the secret identifier. Unique. The identifier itself is not stored here. |
| `jobFullName` | String | Updated on rename/move (`ItemListener.onLocationChanged`). |
| `buildNumber` | int | Immutable. |
| `label` | String | Required after trimming; plain text; 1–100 characters; no control characters. Always escaped on output. |
| `sections` | Set\<Section> | Subset of `CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN`. Summary is implicit. Immutable after creation. |
| `sharerId` | String | User id at creation. Kept even if the user is later deleted. |
| `createdAt` | Instant | Immutable. |
| `lifetimeSetAt` | Instant | `createdAt`, replaced on each Extend. Basis for FR-029. |
| `expiresAt` | Instant | Required. `lifetimeSetAt < expiresAt ≤ lifetimeSetAt + maxLifetimeDays` at the time it is set. |
| `downloadLimit` | Integer or null | One of 1, 3, 5, 10, or null (unlimited). Only meaningful with `ARTIFACTS`. Immutable. |
| `tickets` | List\<DownloadTicket> | Only when `downloadLimit` is set. `size() ≤ downloadLimit`. |
| `downloadCount` | long | Display counter. With a limit it equals `tickets.size()`; without, it counts completed file retrievals. |
| `viewCount` | long | Page and JSON requests of the link root. Flushed in batches. |
| `firstOpenedAt` | Instant or null | For the usage statistic "opened at least once". |
| `revocation` | Revocation or null | `byUserId`, `at`. Set once; never cleared. |
| `confirmedJobs` | Set\<String> | Full names of jobs confirmed as readable by the sharer (FR-043, FR-016). Only grows; names updated on rename; entries removed when the job is deleted. |
| `deliveries` | List\<DeliveryRecord> | 0–2 (email, chat). |
| `reruns` | List\<RerunRecord> | Trimmed to the last 24 hours plus the most recent one. |

**Uniqueness and indexes (in memory)**: `tokenMac → link`, `reference → link`, `jobFullName → buildNumber → links`.

**Derived state** (never stored):

```text
                 create
                   │
                   ▼
   ┌──────────── ACTIVE ◄───────────────┐
   │   │    │                           │ restriction lifted /
   │   │    └─► SUSPENDED ──────────────┘ feature back on /
   │   │        (feature off, job or ancestor      maximum raised
   │   │         sharing off, older than maximum)
   │   │ now ≥ expiresAt
   │   ├─► EXPIRED  (terminal)
   │   │ revoke
   │   └─► REVOKED  (terminal)
   │ build or job deleted
   └─► record deleted (terminal)
```

- Extend is accepted only while the link is ACTIVE or SUSPENDED and not yet expired. An expired link is not brought back; the sharer uses Share again, which gives a new address. (Decision taken here: the spec says a link is unavailable "from its expiry instant onwards" and does not ask for revival.)
- ACTIVE is the only state in which holder requests are served. SUSPENDED, EXPIRED and REVOKED answer "no longer available" (410). A deleted record answers "not found" (404).
- "Live" in link lists (FR-061 – FR-063) means not REVOKED and not EXPIRED; SUSPENDED links are listed with their reason.
- EXPIRED and REVOKED records are removed by a daily `PeriodicWork` 30 days after they ended, so that a final delivery failure and audit context remain visible for a while.

**Validity** (FR-027, FR-029), evaluated on every holder request:

```text
available switch on  ∧  settings.enabled
∧ revocation == null
∧ now < expiresAt
∧ now < lifetimeSetAt + settings.maxLifetimeDays
∧ job resolves ∧ build exists
∧ no SharingRestriction on job or any ancestor item
```

**Section availability at request time** (FR-023, FR-065): `section ∈ link.sections ∧ section ∈ settings.allowedSections`, and for related pages additionally never `ARTIFACTS` or `RERUN`.

## Section (enum)

`CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`. Each has a display name, a one-line explanation (FR-005, FR-045, FR-049) and a rule for when it applies to a build (FR-006) and what the sharer must hold to grant it (FR-007):

| Section | Applies when | Sharer must hold |
|---------|--------------|------------------|
| CONSOLE | always | (share) |
| TESTS | a `SharedTestResultsProvider` reports results for the build | (share) |
| ARTIFACTS | the build has at least one archived artifact | `Run.ARTIFACTS` on the build |
| RELATED | the build has an upstream cause or a downstream index entry | (share) |
| RERUN | the job is a buildable `ParameterizedJob` | `Item.BUILD` on the job |

## DownloadTicket

| Field | Type | Rules |
|-------|------|-------|
| `artifactPath` | String | Relative path inside the build's artifact root; normalised; no `..`. |
| `length` | long | File length when opened. |
| `lastModified` | long | With `length`, identifies the file version; a changed file needs a new ticket. |
| `openedAt` | Instant | |
| `sent` | sorted list of `[from, to)` | Byte ranges sent or reserved. Merged when adjacent. |
| `repeatBytes` | long | Bytes sent that were already in `sent`. `≤ floor((length − 1) / (downloadLimit + 1))`. |

A ticket is *complete* when `sent` covers `[0, length)`. Admission rules are in [research.md](./research.md) §R9.

## DeliveryRecord

| Field | Type | Rules |
|-------|------|-------|
| `kind` | `EMAIL` or `CHAT` | |
| `recipients` | List\<String> | EMAIL only. 1–20 syntactically valid addresses. Shown to sharer, job owners, administrators. |
| `webhook` | Secret | CHAT only. `https`, permitted host at the time of every send. Shown in full only to the user who entered it. |
| `webhookHost` | String | CHAT only. The masked form shown everywhere else. |
| `format` | `SLACK`, `TEAMS`, `MATTERMOST`, `GOOGLE_CHAT` | From the matching permitted-destination entry. |
| `whenFinished` | boolean | Only allowed if the build was running at creation. |
| `status` | `PENDING`, `SENT`, `RETRYING`, `FAILED` | |
| `attempts` | int | 1 initial + up to 3 retries (after 1, 5, 15 minutes). |
| `nextAttemptAt` | Instant or null | |
| `lastError` | String or null | Short, plain text, no secrets; shown on the build's link list when `FAILED`. |
| `pendingIdentifier` | Secret or null | The link identifier, kept only while `status ∈ {PENDING, RETRYING}`; set to null on `SENT` or `FAILED` (FR-010). |

```text
PENDING ──send ok──► SENT
   │ send fails
   ▼
RETRYING ──ok──► SENT
   │ third retry fails, or link no longer valid
   ▼
FAILED
```

## RerunRecord

| Field | Type | Rules |
|-------|------|-------|
| `submittedAt` | Instant | Used for the 24-hour count. |
| `queueId` | long | From the queue item. |
| `buildNumber` | Integer or null | Filled when the build starts. |

Result and "still running" are read from the build when the holder asks; they are not stored. A link may hold at most one record whose build is queued or running.

## SharedLinkCause (extends `hudson.model.Cause`)

Persisted in the new build's `build.xml`: `label`, `sharerId`, `reference`. No identifier. Short description: "Started through shared link '<label>' (created by <sharer>)".

## SharedBuildLinksConfiguration (controller settings)

| Field | Type | Default | Rules |
|-------|------|---------|-------|
| `enabled` | boolean | new installation: true; upgrade: false | |
| `maxLifetimeDays` | int | 30 | 1–180 |
| `allowedSections` | Set\<Section> | all five | |
| `explicitGrantRequired` | boolean | false | When true, `Run.SHARE` is enabled and required. |
| `permittedDestinations` | List\<PermittedDestination> | Slack, Teams, Google Chat hosts | |
| `rerunsPerLinkPerDay` | int | 10 | 0–1000 (0 disables re-runs in effect) |

**PermittedDestination**: `hostPattern` (exact host or `*.suffix`, lower-cased, optional `:port`), `format`.

## Sharing switch per job / item group

- **Job**: `DisableSharingJobProperty` present ⇒ sharing off for the job.
- **Item group** (folder etc.): `shared-build-links.xml` in the item directory with `sharingDisabled = true` ⇒ off for everything beneath.

Both are surfaced through the `SharingRestriction` extension point.

## RecentWebhooksProperty (`UserProperty`)

`webhooks`: up to 5 `Secret`s, most recent first, de-duplicated. Read and written only for the current user; not exported through the user's API or configuration page of other users.

## DownstreamIndex

Map `upstream job full name → upstream build number → set of (downstream job full name, build number)`. Written on build initialisation for each `UpstreamCause`; pruned on build deletion, job deletion; renamed on location change. Not specific to any link; contains no secrets.

## View models (not persisted)

Built per request for holders; these, and only these, are what pages and `api/json` render. Field lists are in [contracts/holder-http.md](./contracts/holder-http.md).

- `SummaryModel`, `CauseLine`
- `ConsoleModel` (finished: rendered text handle; running: poll address)
- `TestSummaryModel`, `TestCaseModel` (from `SharedTestResultsProvider`)
- `ArtifactEntry` list, `DownloadState`
- `RelatedList` (upstream, downstream, truncated flags)
- `RerunForm` (editable parameters), `RerunStatus`

## Requirement cross-reference

| Entity / rule | Requirements |
|---------------|--------------|
| `reference` vs `tokenMac`, `pendingIdentifier` | FR-008 – FR-010 |
| `expiresAt`, `lifetimeSetAt`, validity | FR-013, FR-027 – FR-029, SC-005 |
| `revocation` | FR-031, G3 |
| `sharerId` retained, `confirmedJobs` | FR-032, FR-043, FR-016, G4 |
| `DownloadTicket` | FR-035 – FR-039, SC-006 |
| `DeliveryRecord`, `RecentWebhooksProperty`, `PermittedDestination` | FR-055 – FR-060 |
| `RerunRecord`, `SharedLinkCause` | FR-051 – FR-053 |
| Settings and switches | FR-002, FR-064 – FR-066 |
| `DownstreamIndex` | FR-040, FR-042 |
