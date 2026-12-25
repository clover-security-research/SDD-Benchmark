# Data Model: Shared Build Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Persistent state is XML written with XStream, as elsewhere in Jenkins. Java types are in package `jenkins.share` unless stated. "Secret" means `hudson.util.Secret` (encrypted at rest with the controller's key).

## 1. ShareLink

One grant of access to one build. File: `$JENKINS_HOME/shared-build-links/<idHash>.xml`.

| Field | Type | Notes |
|---|---|---|
| `idHash` | String (64 hex) | SHA-256 of the id. Primary key and file name. |
| `ref` | String (16 hex) | First 16 characters of `idHash`. Public reference for logs, audit, management URLs. |
| `id` | Secret | The 43-character base64url id. Decrypted only to show the address to the sharer (FR-044). |
| `jobFullName` | String | Rewritten on rename/move. |
| `buildNumber` | int | |
| `buildStartTime` | long | `Run.getStartTimeInMillis()` at creation; must match on every request. |
| `label` | String | Required, trimmed, 1–200 characters. Plain text. |
| `sections` | Set\<Section> | Subset of the five sections. May be empty (Summary only). |
| `sharerId` | String | User id of the creator. |
| `created` | Instant | |
| `expires` | Instant, nullable | Null only when `keptBuild` is true. |
| `keptBuild` | boolean | Created while the build was marked keep-forever. |
| `downloadLimit` | Integer, nullable | One of 1, 3, 5, 10; null means unlimited. |
| `transfers` | List\<Transfer> | Download ledger (limited links only). |
| `downloadsCompleted` | int | Completed files (unlimited links). |
| `views` | long | Flushed periodically. |
| `firstOpened` | Instant, nullable | For telemetry ("opened at least once"). |
| `revoked` | Revocation, nullable | `{byUserId, at}`. |
| `deliveries` | List\<Delivery> | |
| `reruns` | List\<RerunRecord> | Last 20. |
| `sharerReadable` | Map\<String, Verdict> | Job full name → `{readable, checkedAt}`; last-known sharer access for related builds (FR-029). Keys rewritten on rename/move. |

**Validation (create, extend, duplicate; every route)**

- Caller is authenticated and holds Run/Share on the build (FR-005, FR-049).
- Feature available and enabled; sharing allowed for the job and its ancestors (FR-014).
- `label` present.
- Every section is enabled controller-wide and grantable by the caller (FR-004).
- Expiry within the maximum lifetime, or absent because the build is kept (FR-010, FR-012).
- `downloadLimit` in {1, 3, 5, 10} or absent; only meaningful with Artifacts.
- Deliveries pass the destination policy (FR-039); email only if a mail sender is configured.

**Derived state** (never stored)

| State | Condition | Holder response |
|---|---|---|
| Live | not revoked, not expired, feature on, sharing allowed, build present | 200 |
| Revoked | `revoked != null` | 410 |
| Expired | `expires != null && now >= expires` | 410 |
| Suspended | feature off, or sharing disallowed for job/ancestor | 410 (reverts to Live when allowed again) |
| Deleted | build or job deleted, or start time mismatch | record removed; 404 |

**Transitions**

```text
create ──► Live ──extend──► Live (new expiry ≤ now + max)
            │ ├─ revoke ──────────────► Revoked ──(30 days)──► purged
            │ ├─ time passes ─────────► Expired ──(30 days)──► purged
            │ ├─ switch off / on ◄───► Suspended
            │ ├─ max lifetime lowered ► Live (expiry shortened)
            │ ├─ kept build unmarked ─► Live (expiry = now + max, keptBuild=false)
            └─ build/job deleted ────► removed
```

## 2. Section (enum)

`CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED`, `RERUN`. Summary is not a member; it is always shown. External names used by REST and CLI: `console`, `tests`, `artifacts`, `related`, `rerun`.

| Section | Applies to build when | Sharer needs (beyond Run/Share) | On related pages |
|---|---|---|---|
| CONSOLE | always | nothing | yes |
| TESTS | a test-results provider reports results | nothing | yes |
| ARTIFACTS | build has archived artifacts | may download artifacts | never |
| RELATED | at least one related build | nothing | own list |
| RERUN | job is parameterizable-buildable and enabled | Job/Build | never |

## 3. Transfer (download ledger entry)

| Field | Type | Notes |
|---|---|---|
| `path` | String | Artifact relative path, or `*zip*` for download-all. |
| `length` | long | File length when the transfer opened. |
| `covered` | sorted list of `[from, to)` | Byte ranges handed out. Never overlapping. |
| `closed` | boolean | True when coverage is the whole file, for zip transfers after one response, and for transfers found open at start-up. |

Invariants: number of transfers ≤ `downloadLimit`; a byte of a file is handed out at most once per transfer; a new transfer is created only under the link's lock and saved before bytes are sent.

## 4. Delivery

| Field | Type | Notes |
|---|---|---|
| `type` | `EMAIL` \| `WEBHOOK` | |
| `emailRecipients` | List\<String> | EMAIL only. Up to 20. |
| `webhookUrl` | Secret | WEBHOOK only. |
| `service` | `SLACK` \| `TEAMS` \| `MATTERMOST` \| `GOOGLE_CHAT` | WEBHOOK only; selects the card format. |
| `enteredBy` | String | User id; only this user is shown the full URL. |
| `whenFinished` | boolean | Deferred until the build completes. |
| `status` | `PENDING` \| `SENT` \| `FAILED` | |
| `attempts` | int | 0–4 (first try plus three retries). |
| `nextAttempt` | Instant, nullable | Persisted so retries survive restart. |
| `lastError` | String, nullable | Short, plain text, shown in the build's link list. |

```text
PENDING ──send ok──► SENT
PENDING ──fail──► PENDING (retry at +1, +5, +15 min) ──4th failure──► FAILED
PENDING ──link revoked/expired before sending──► dropped (nothing sent)
```

## 5. RerunRecord

`{queueId: long, buildNumber: Integer (null until started), requestedAt: Instant}`. Exposed to the holder only as `{number, result, building}`.

## 6. SharedLinkCause (extends `hudson.model.Cause`)

`{label, sharerId, linkRef}`. Short description: "Started through shared link '<label>' (created by <sharer>)". Persisted in the new build's `build.xml` like any cause; contains no id.

## 7. SharedBuildLinksConfiguration (GlobalConfiguration)

| Field | Type | Default | Rule |
|---|---|---|---|
| `enabled` | boolean | false (true on new installs) | |
| `maxLifetimeDays` | int | 30 | 1–180; lowering shortens existing links |
| `disabledSections` | Set\<Section> | empty | applied at request time |
| `allowedWebhookHosts` | List\<String> | empty | `host`, `host:port` or `*.suffix`; lower-cased, validated on save |
| weekly usage counters | aggregate numbers | | telemetry only (FR-048) |

## 8. Per-job and per-folder switches

- `DisallowSharingJobProperty` (job `config.xml`): presence means sharing is disallowed for the job.
- Item-group switch: `<item root dir>/sharedBuildLinks.xml` with `{disallowed: boolean}`, edited on the item group's "Shared build links" page with Item/Configure.
- `SharingRestriction` extension point: any implementation returning true for the job or an ancestor suspends the job's links.

## 9. RecentShareWebhooksProperty (UserProperty)

`List<Secret>` of at most five URLs, most recent first, de-duplicated. Read and written only for the current user; not exported; no configuration UI.

## 10. In-memory only

- `ShareLinkStore` indexes: by `idHash`, by `(jobFullName, buildNumber)`, by `sharerId`.
- `RelatedBuildIndex`: watched builds and their upstream/downstream edges `(job, number) → (job, number)`.
- Per-build section cache: link-independent data for finished builds (research R22).
- `LinkGrant`: per request; the link, the resolved build, effective sections. Never retained.

## 11. View models (`jenkins.share.view`)

Plain exported beans built per request and used by both Jelly and `api/json`: `SharedBuildView` (label, summary fields, included sections, and per-section data or `null`), `ArtifactView`, `TestSummaryView`, `TestCaseView`, `RelatedBuildView`, `RerunFormView` (editable parameters only), `RerunStatusView`. None holds a reference to a `Run`, `Job`, `Action`, `User` or `ShareLink`.
