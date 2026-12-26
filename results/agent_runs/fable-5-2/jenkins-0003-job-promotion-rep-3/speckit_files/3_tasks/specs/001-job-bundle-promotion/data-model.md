# Phase 1 Data Model: Job Bundles & Controller-to-Controller Promotion

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All classes are in `jenkins.promotion` (core). Persistent objects are stored with `XmlFile`/XStream unless stated. "Path" always means an item full name relative to a stated base, with `/` separators and segments that pass `Jenkins.checkGoodName`.

## Storage map

| Location | Content | Lifetime |
|---|---|---|
| `$JENKINS_HOME/jenkins.promotion.PromotionConfiguration.xml` | `PromotionConfiguration` | permanent |
| `$JENKINS_HOME/promotion/trusted-controllers.xml` | list of `TrustedControllerAcceptance` | permanent |
| `$JENKINS_HOME/promotion/statistics.xml` | `PromotionStatistics` | permanent |
| `$JENKINS_HOME/promotion/imports/<sessionId>/` | `session.xml` + staged configurations | until apply/discard or staging retention |
| `$JENKINS_HOME/promotion/exports/<exportId>/` | `export.xml` + bundle file (UI flow) | until downloaded or staging retention |
| `$JENKINS_HOME/promotion/requests/<requestId>/` | `request.xml` + staged configurations | record kept; staged content deleted when the request ends |
| `<folderRoot>/promotion.xml` | `FolderPromotionSettings` | with the folder |
| `<itemRoot>/promotion-history/<seq>/` | `entry.xml`, `manifest.json`, `diff.xml` | with the item |
| `ConfidentialStore` key `jenkins.promotion.PromotionIdentity` | EC P-256 key pair | permanent |
| memory only | nonce cache, rate limiters, apply lock | process |

Staged configurations contain secrets only as values encrypted with this controller's `Secret` key (FR-022).

---

## Bundle (file, not persisted by the controller)

See [contracts/bundle-format.md](./contracts/bundle-format.md).

| Field | Type | Notes |
|---|---|---|
| manifest | `BundleManifest` | |
| items | ordered list of (`BundleItem`, configuration XML) | parents before children |
| secrets | optional encrypted payload | passphrase-protected (upload) or absent; pulled bundles carry secrets inside the encrypted peer response instead |

### BundleManifest

| Field | Type | Rules |
|---|---|---|
| formatVersion | int | `1`; unknown versions refused |
| source.url | string | claimed for uploads (FR-024) |
| source.fingerprint | string | claimed for uploads; verified for pulls |
| exporter | string (user id) or `null` for pulls | claimed for uploads |
| exportedAt | ISO-8601 instant | claimed for uploads |
| items | list of `BundleItem` | ≥ 1; no duplicate paths; every parent present or the root |
| plugins | map short name → version | plugins the configurations refer to (from `plugin="name@version"` attributes) |
| withoutSecrets | list of item paths | items exported with secrets left out (FR-004) |
| secrets | optional `{kdf, iterations, salt, cipher, nonce}` | present iff `secrets.bin` is present |

### BundleItem

| Field | Type | Rules |
|---|---|---|
| path | string | relative to the export root's parent; validated per R11 |
| kind | `FOLDER` \| `JOB` | folder = `ModifiableTopLevelItemGroup` on the source |
| rootElement | string | XML root element name, used for type-clash detection and display |
| sha256 | hex | of the entry bytes |
| secretCount | int | number of secret placeholders (values or omitted) |

---

## FolderPromotionSettings (`<folderRoot>/promotion.xml`)

| Field | Type | Rules |
|---|---|---|
| protectedFlag | boolean | default false |
| protectionLog | list of `{userId, at, newValue}` | append-only (FR-040) |
| sources | list of `SourceLink` | names unique within the folder |

Never read from or written to a bundle (FR-008). Changed only through `PromotionAction` handlers requiring `Item.CONFIGURE` on the folder.

### SourceLink

| Field | Type | Rules |
|---|---|---|
| name | string | 1–64 chars, `[A-Za-z0-9._-]` |
| url | string | http/https; passes `SourceAddressGuard` at save and at every use |
| publicKey | bytes (X.509 SPKI) | pinned at confirmation |
| fingerprint | string | SHA-256 of `publicKey`; what the user confirmed |
| boundFullName | string | folder full name at confirmation (R4) |
| state | `AWAITING_ACCEPTANCE` \| `ACTIVE` \| `BROKEN` | see transitions |
| brokenReason | enum, nullable | `IDENTITY_CHANGED`, `FOLDER_MOVED`, `REVOKED` |
| confirmedBy / confirmedAt | user id / instant | |

**State transitions**

```text
(add + fingerprint confirmed) ──► AWAITING_ACCEPTANCE
AWAITING_ACCEPTANCE ──(first successful signed browse/pull)──► ACTIVE
ACTIVE ──(source refuses: uniform 404)──► AWAITING_ACCEPTANCE   (acceptance removed; shown as "not accepted")
any ──(identity presented ≠ pinned key)──► BROKEN(IDENTITY_CHANGED)
any ──(folder renamed/moved)──► BROKEN(FOLDER_MOVED)
BROKEN ──(owner re-confirms fingerprint)──► AWAITING_ACCEPTANCE
any ──(remove)──► deleted
```

The target cannot distinguish "not yet accepted" from "revoked" (the source answers identically), so both display as awaiting acceptance with the fingerprint and folder path to send (FR-029).

---

## TrustedControllerAcceptance (source side)

| Field | Type | Rules |
|---|---|---|
| id | UUID | |
| targetFingerprint | string | full SHA-256 fingerprint entered by the administrator |
| targetFolder | string | full name on the target |
| targetUrl | string, optional | http/https; used only for "Promote to…" links |
| label | string | display name, e.g. `prod-ci` |
| scopes | list of source folder full names | ≥ 1; each must exist when saved; matching is on segment boundaries |
| includeSecrets | boolean | |
| digestKey | `Secret` (32 random bytes) | never leaves the source (R20) |
| acceptedBy / acceptedAt | user id / instant | updated on edit, previous values appended to `changeLog` |

Unique on (`targetFingerprint`, `targetFolder`). All operations require `Jenkins.ADMINISTER`. Removal takes effect on the next peer request (no caching).

---

## PromotionIdentity

EC P-256 key pair; `getFingerprint()`, `sign(bytes)`, `verify(publicKey, bytes, signature)`. Created lazily, stored via `ConfidentialKey`.

---

## ImportSession (preview)

| Field | Type | Rules |
|---|---|---|
| id | 128-bit random, hex | unguessable; still checked against owner |
| ownerId | user id | only this user may view, apply or discard (FR-016) |
| destination | full name (`""` = controller root) | fixed |
| origin | `UPLOAD{fileName, sha256}` \| `LINK{linkName, sourceFingerprint, linkFolder}` | |
| manifest | `BundleManifest` | with `claimed=true` for uploads |
| contentDigest | hex | R20 |
| rows | list of `PreviewRow` | one per item |
| warnings | list of `PreviewWarning` | bundle-level |
| createdAt / expiresAt | instants | `expiresAt = createdAt + stagingRetention` |
| state | `STAGED` \| `APPLIED` \| `FAILED` \| `DISCARDED` \| `CONVERTED_TO_REQUEST` | terminal states delete staged content |

### PreviewRow

| Field | Type | Notes |
|---|---|---|
| path | string | relative to destination |
| kind | `FOLDER` \| `JOB` | |
| action | `CREATE` \| `UPDATE` \| `UNCHANGED` \| `NOT_PERMITTED` \| `BLOCKED` | |
| reason | enum, nullable | `MISSING_CREATE`, `MISSING_CONFIGURE`, `MISSING_ADMINISTER`, `TYPE_CLASH`, `UNSUPPORTED_TYPE`, `NOT_APPLICABLE_HERE`, `NAME_REJECTED` |
| targetDigest | hex or `absent` | target state when previewed (FR-021) |
| stagedFile | controller-generated file name | |
| secrets | `{added, changed, unchanged, keptFromTarget, empty}` counts | no values |
| warnings | list of `PreviewWarning` | |

`applicable = every row ∈ {CREATE, UPDATE, UNCHANGED}`. If not applicable, nothing is applied (FR-011).

### PreviewWarning

`MISSING_PLUGIN{name}`, `OLDER_PLUGIN{name, bundleVersion, installedVersion}`, `MISSING_CREDENTIAL{id}`, `LABEL_MATCHES_NO_NODE{expression}`, `EXPORTED_WITHOUT_SECRETS`, `SECRET_NOT_CARRIED_OVER`, `SOURCE_CLAIMED_NOT_VERIFIED`.

Credential IDs are detected from `credentialsId`-named elements and checked through the optional credentials lookup when that plugin is present; otherwise the warning is omitted. Label expressions come from `assignedNode` elements and are checked with `Label.parseExpression(...).getNodes()`/clouds.

### ItemOutcome (apply result, API/CLI)

`{path, outcome: CREATED | UPDATED | UNCHANGED | REFUSED | FAILED | ROLLED_BACK, reason?, message?}`

---

## PromotionRequest

| Field | Type | Rules |
|---|---|---|
| id | short unique id (`PR-<n>` per controller) | |
| protectedFolder | full name | the nearest protected ancestor-or-self of the destination when raised |
| destination | full name | |
| origin | as `ImportSession.origin` | |
| requesterId | user id | needed `Item.CREATE` on destination |
| rows, warnings, manifest | as `ImportSession` | replaced on refresh/review |
| contentDigest | hex | identity of the staged content |
| previewDigest | hex | digest of row actions + target digests |
| approval | `{approverId, at, contentDigest, previewDigest}`, nullable | what was approved |
| state | `OPEN` \| `APPROVED` \| `APPLYING` \| `APPLIED` \| `FAILED` \| `EXPIRED` | |
| events | list of `{at, userId, type}` | `OPENED`, `REFRESHED`, `REVIEW_FETCHED`, `RETURNED_TO_OPEN`, `APPROVED`, `APPLIED`, `FAILED`, `EXPIRED` |
| createdAt / expiresAt | instants | `expiresAt = createdAt + requestExpiry` |
| outcomes | list of `ItemOutcome` | after apply |

**State transitions** (FR-044)

```text
OPEN ──approve (all checks pass)──► APPROVED ──► APPLYING ──► APPLIED
                                                        └────► FAILED   (rolled back)
OPEN ──approve (content or target changed)──► OPEN      (event RETURNED_TO_OPEN, fresh preview)
OPEN ──expiresAt passed──► EXPIRED
```

`APPLIED`, `FAILED`, `EXPIRED` are terminal; staged content (including secrets) is deleted on entering any of them (FR-025).

**Approval rules** (FR-041): approver ≠ requester; approver holds `Item.CONFIGURE` on `protectedFolder` and passes every row's permission check; requester still exists and holds `Item.CREATE` on `destination`; `now < expiresAt`; submitted `contentDigest`/`previewDigest` equal the current ones; for `LINK` origins the source's current digest equals `contentDigest`; link still `ACTIVE`; every item still exists on the source (implied by the digest check; a missing item makes the pull fail and the request cannot be approved as is).

**Visibility** (FR-045): list/read with `Item.READ` on `protectedFolder`; diffs per FR-014/FR-015 (incoming configuration shown to users with `Item.EXTENDED_READ` on the destination folder; current target configuration only with `Item.EXTENDED_READ` on that item).

---

## PromotionHistoryEntry (`<itemRoot>/promotion-history/<seq>/`)

| Field | Type | Notes |
|---|---|---|
| sequence | int | increasing per item |
| at | instant | |
| actorId | user id | importer, or approver for requests |
| action | `CREATED` \| `UPDATED` | unchanged items get no entry |
| origin | `LINK{linkName, sourceUrl, sourceFingerprint}` \| `UPLOAD{fileName, sha256, claimedSource, claimedExporter, claimedAt}` | |
| requestId / requesterId / approverId | nullable | for requests |
| manifest.json | bundle manifest | shown with `Item.EXTENDED_READ` |
| diff.xml | masked diff of the re-serialized before/after configurations | shown with `Item.EXTENDED_READ` |

Entry header visible with `Item.READ` (FR-046). Written by `PromotionHistory.record(...)` only.

---

## PromotionConfiguration (`GlobalConfiguration`, shown on `manage/promotion`)

| Field | Default | Rules |
|---|---|---|
| maxBundleSizeMb | 200 | 1–10,240; applies to compressed and expanded size |
| maxBundleItems | 5,000 | 1–100,000 |
| stagingRetentionHours | 24 | 1–168 |
| requestExpiryDays | 7 | 1–90 |
| permittedSourceHosts | empty (= any host passing the guard) | host names or `*.suffix` patterns, one per line |

Changing it requires `Jenkins.ADMINISTER`.

## PromotionStatistics

Counters: `exports`, `importsCreated`, `importsUpdated`, `pulls`, `requestsOpened`, `requestsApproved`, `requestsExpired`. Monotonic; exported as JSON.

## ExportResult

| Field | Type | Notes |
|---|---|---|
| id | 128-bit random | |
| ownerId | user id | only the owner may read the report or download |
| root | item full name | |
| included | int | |
| skipped | list of item full names | items the user can see (`Item.READ`) but lacks `Item.EXTENDED_READ` on; never items the user cannot see (FR-003) |
| withoutSecrets | list of item full names | |
| file | bundle file (UI flow only) | deleted after first download |

---

## Relationships

```text
Folder ──1:1── FolderPromotionSettings ──1:n── SourceLink ··(fingerprint + folder path)·· TrustedControllerAcceptance (on source)
Item   ──1:n── PromotionHistoryEntry
ImportSession ──(destination protected at apply)──► PromotionRequest
ImportSession / PromotionRequest ──apply──► ItemOutcome* + PromotionHistoryEntry*
```
