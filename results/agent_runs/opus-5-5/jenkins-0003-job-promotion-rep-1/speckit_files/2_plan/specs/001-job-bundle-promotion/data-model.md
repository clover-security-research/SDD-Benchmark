# Data Model: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All persistent entities are files under `$JENKINS_HOME`, written with `hudson.XmlFile` and `Items.XSTREAM2` or `Jenkins.XSTREAM2`, or as ZIP or JSON for bundles. This follows core convention. Jenkins has no database. Java classes live in package `jenkins.promotion` (sub-packages listed in [plan.md](./plan.md)). Field types are Java types.

## Storage layout

```text
$JENKINS_HOME/
├── jenkins.promotion.PromotionConfiguration.xml   # GlobalConfiguration (admin settings)
├── jenkins.promotion.trust.TrustedTargets.xml     # source side: accepted targets
├── promotion/
│   ├── root.xml                     # PromotionFolderSettings for the root (Jenkins) item group
│   ├── staging/<stagingId>/         # StagedImport (bundle.zip, stage.xml, preview.xml, secrets.bin)
│   ├── requests/<requestId>/        # PromotionRequest (request.xml, bundle.zip, preview.xml, secrets.bin)
│   ├── handoff-tickets/<ticketId>/  # source side: HandoffTicket (ticket.xml, bundle.zip)
│   └── journal/<importId>/          # ApplyJournal (journal.xml, backup/<n>.config.xml)
└── jobs/<folder>/
    ├── config.xml                   # untouched format (folder plugin)
    ├── promotion.xml                # PromotionFolderSettings (never inside config.xml)
    └── promotion-history/           # PromotionHistory (index.xml, entry-<n>.xml, entry-<n>.diff.xml)
```

Every item, folder or job alike, may own `promotion-history/`. Only item groups own `promotion.xml`.

---

## 1. Bundle *(portable file; not persisted by the controller except in staging and requests)*

| Field | Type | Rules |
|---|---|---|
| entries | ZIP entries | Only the names allowed by [contracts/bundle-format.md](./contracts/bundle-format.md) §2. At most `10_000` entries. Compressed size ≤ `maxBundleBytes` (default 200 MB). Total inflated size ≤ 10 × `maxBundleBytes`. |
| manifest | `BundleManifest` | Required, exactly one `manifest.json`. |
| itemConfigs | `items/**/config.xml` | One per manifest item, matched one-to-one. Secrets are replaced by placeholders. |
| secrets | `SecretsEnvelope` | Required (scheme `none` when empty). |
| signature | `BundleSignature` | Optional for passphrase bundles (absent when there is no instance identity). Required for `pull` and `handoff` bundles. |

## 2. BundleManifest (`manifest.json`)

| Field | Type | Rules |
|---|---|---|
| formatVersion | int | `1`. Unknown major versions are rejected with "unsupported bundle version". |
| bundleId | UUID string | Random per export. |
| kind | enum `EXPORT` \| `PULL` \| `HANDOFF` | Set by the producer. |
| source.rootUrl | string | The source's `JenkinsLocationConfiguration` URL (may be empty). |
| source.fingerprint | string \| null | `KeyUtils.fingerprint` of the source's RSA identity. |
| exportedBy | string | User ID of the exporter (`SYSTEM` for pulls, shown as "pull for <target name>"). |
| exportedAt | ISO-8601 instant | |
| items[] | `ManifestItem` | Non-empty. Paths are unique. Parents come before children. |
| plugins[] | `{name, version}` | The union of `plugin="name@version"` attributes in the item configs. |
| secretsIncluded | enum `ALL` \| `PARTIAL` \| `NONE` | A summary of the per-item flags. |
| recipient | string \| null | The target fingerprint for `PULL` and `HANDOFF`. |

### ManifestItem

| Field | Type | Rules |
|---|---|---|
| path | string | Relative item path with `/` separators, for example `arcade/pinball`. Each segment passes `Jenkins.checkGoodName`. No `.`, `..`, `\`, `:`, leading `/` or NUL. |
| entry | string | `items/arcade/jobs/pinball/config.xml`. Must match `path` exactly (see the format contract). |
| type | string | Fully qualified item class name, for example `hudson.model.FreeStyleProject` or `com.cloudbees.hudson.plugins.folder.Folder`. |
| isFolder | boolean | True when the item is a `ModifiableTopLevelItemGroup`. |
| secrets | enum `INCLUDED` \| `OMITTED` \| `NONE` | `OMITTED` when the exporter lacks Item/Configure on it (FR-003). |
| sha256 | hex | Digest of the entry bytes. Checked on read. |

## 3. SecretsEnvelope (`secrets.json`)

| Field | Type | Rules |
|---|---|---|
| scheme | enum `none` \| `passphrase-pbkdf2-sha256-aes256gcm` \| `rsa-oaep256-aes256gcm` | |
| kdf.salt / kdf.iterations | base64 / int | Passphrase scheme only. Iterations ≥ 600,000. |
| recipient | string | RSA scheme only. Must equal this controller's fingerprint, otherwise "bundle is for another controller". |
| wrappedKey | base64 | RSA scheme only (RSA-OAEP-SHA256). |
| iv | base64 (12 bytes) | |
| ciphertext | base64 | AES-GCM over the UTF-8 JSON `{ "s0001": "plain", … }`. AAD = SHA-256(`manifest.json` bytes). |
| omitted[] | string[] | IDs of the `{bundle-secret-omitted:…}` placeholders, for the preview. |

**Validation**: a GCM tag failure under the passphrase scheme gives `WRONG_PASSPHRASE` (Story 1 scenario 7). Under the RSA scheme it gives `BUNDLE_TAMPERED`. Every placeholder in every config must have a key in the decrypted map or appear in `omitted[]`; otherwise the result is `BUNDLE_INVALID`.

## 4. BundleSignature (`signature.json`)

| Field | Type | Rules |
|---|---|---|
| signer | string | Fingerprint. |
| alg | `SHA256withRSA` | |
| digests | map entry→sha256 | Covers every other entry. |
| value | base64 | Signature over the UTF-8 canonical JSON of `digests`, with keys sorted. |

On `PULL` and `HANDOFF`, the signer must equal the pinned `SourceLink.fingerprint`, otherwise the result is `SOURCE_IDENTITY_CHANGED`.

---

## 5. PromotionFolderSettings (`<folder>/promotion.xml`, `promotion/root.xml`)

| Field | Type | Rules |
|---|---|---|
| protectedFolder | boolean | Default false. Changing it needs Item/Configure on the folder (FR-026). |
| sources | `List<SourceLink>` | Unique `name` per folder. |
| protectedChangedBy / At | string / instant | Audit for the last change. A `SETTINGS_CHANGED` history entry is also written. |

**Invariant**: no import code path writes this file (FR-013). It is written only by `PromotionFolderAction#doConfigure`, `#doAddSource`, `#doRemoveSource` and `#doConfirmSource`, all of which use `@RequirePOST` and need Item/Configure.

### SourceLink (target side)

| Field | Type | Rules |
|---|---|---|
| name | string | 1–64 characters, `[A-Za-z0-9._-]`. Shown as **Promote from… → name**. |
| rootUrl | string | `http`/`https` only, no userinfo, no query or fragment, normalised with a trailing `/`. |
| fingerprint | string | Set when the owner confirms. |
| publicKey | base64 X.509 | Pinned with the fingerprint. |
| state | enum `UNCONFIRMED` \| `ACTIVE` \| `IDENTITY_CHANGED` | `ACTIVE` only after the owner confirms the fetched fingerprint. |
| addedBy / addedAt | string / instant | |

**State transitions**: `UNCONFIRMED → ACTIVE` (owner confirms the fingerprint). `ACTIVE → IDENTITY_CHANGED` (a later fetch or pull sees a different key; pulls are refused). `IDENTITY_CHANGED → ACTIVE` (owner re-confirms the new fingerprint). Removing the link deletes it.

## 6. TrustedTarget (source side, `jenkins.promotion.trust.TrustedTargets.xml`)

| Field | Type | Rules |
|---|---|---|
| name | string | Unique. Used for **Promote to… → name** (Story 4). |
| fingerprint | string | Unique. The admin types or pastes it; it must equal the key presented by the target. |
| publicKey | base64 X.509 | Captured from the target's identity endpoint and checked against `fingerprint`, or pasted as PEM. |
| rootUrl | string \| null | Required for **Promote to…** handoffs. Optional for pull-only targets. |
| sharedFolders | `List<String>` | Full names of source item groups. The value `""` (root) means the whole controller and requires an explicit "share entire controller" checkbox. It is not the default. |
| acceptedBy / acceptedAt | string / instant | |
| revoked / revokedBy / revokedAt | boolean / string / instant | A revoked target fails every check at once. |

**Rule**: an item `p` is shared with target `t` iff `!t.revoked` and some `f ∈ t.sharedFolders` satisfies `p == f` or `p` starts with `f + "/"`, or `f == ""`. This is evaluated on the item's **current** full name, so moving an item out of a shared folder stops sharing it.

## 7. StagedImport (`promotion/staging/<stagingId>/`)

| Field | Type | Rules |
|---|---|---|
| id | string | 128-bit random, URL-safe base64. |
| ownerId | string | User ID. Only the owner or Overall/Administer may see it (FR-015). |
| destination | string | Full name of the import folder (`""` = root). |
| origin | `PromotionOrigin` | `UPLOAD(fileSha256, fileName)` \| `PULL(linkName, sourceFingerprint)` \| `HANDOFF(linkName, sourceFingerprint, sourceUser)`. |
| itemPaths | `List<String>` | Source-relative paths (for re-pull). |
| contentFingerprint | hex | See §10. |
| preview | `ImportPreview` | |
| secretsBlob | bytes | Decrypted secrets map re-encrypted with `CryptoConfidentialKey("jenkins.promotion.staging")`. |
| createdAt | instant | Deleted at `createdAt + stagingRetention` (default 24 h), or on apply or cancel. |

## 8. ImportPreview / PreviewRow

| Field | Type | Notes |
|---|---|---|
| rows[] | `PreviewRow` | One per manifest item, in manifest order. |
| requiresRequest | boolean | True if any destination is at or under a protected folder (FR-027). |
| protectedFolders[] | string | The protected folders involved. |
| applicable | boolean | `rows.all(r -> r.blocking.isEmpty())`. Apply is disabled otherwise. |

**PreviewRow**

| Field | Type | Notes |
|---|---|---|
| sourcePath / destinationPath | string | |
| action | enum `CREATE` \| `UPDATE` \| `UNCHANGED` | |
| blocking[] | `BlockingReason` | `MISSING_PLUGIN(name)`, `TYPE_CONFLICT(existing, incoming)`, `NO_PERMISSION(permission)`, `UNLOADABLE(message)`, `GUARD(message)`. |
| warnings[] | `Warning` | `PLUGIN_OLDER(name, have, want)`, `MISSING_CREDENTIAL(id)`, `CREDENTIALS_UNCHECKED`, `LABEL_MATCHES_NOTHING(expr)`, `SECRET_OMITTED_KEPT(xpath)`, `SECRET_OMITTED_EMPTY(xpath)`. |
| diff | `LineDiff` | Masked (`••••`). Shown only to users with Item/ExtendedRead on the existing item (always shown for creates, since the content is the user's own upload). |

## 9. ApplyJournal (`promotion/journal/<importId>/journal.xml`)

| Field | Type | Notes |
|---|---|---|
| importId | UUID | |
| state | enum `APPLYING` \| `COMMITTED` \| `ROLLED_BACK` | |
| actingUserId | string | |
| created[] | string | Full names created, in creation order. Deleted in reverse on rollback. |
| updated[] | `{fullName, backupFile}` | `backup/<n>.config.xml` is the pre-import `config.xml`. |

**Transitions**: `APPLYING → COMMITTED` (all items written, history recorded, then the journal is deleted). `APPLYING → ROLLED_BACK` (failure in process). On startup, any journal still in `APPLYING` is restored from disk before `JOB_LOADED` and then marked `ROLLED_BACK`, and a `FAILED` history entry is written.

## 10. PromotionRequest (`promotion/requests/<requestId>/request.xml`)

| Field | Type | Rules |
|---|---|---|
| id | string | Sequence per controller, `PR-<n>`. Stable across refresh (FR-030). |
| protectedFolder | string | The highest protected folder touched. The request is listed there. |
| destination | string | The import folder. |
| origin | `PromotionOrigin` | As in §7. |
| itemPaths | `List<String>` | Source-relative, for re-pull. |
| contentFingerprint | hex | SHA-256 over the sorted `(path, sha256(configWithPlaceholders))` pairs, then the sorted `(secretId, HMAC-SHA256(HMACConfidentialKey("jenkins.promotion.request"), plaintext))` pairs. Stable under re-encryption. |
| approvedFingerprint | hex \| null | Set on approval. Cleared on refresh or when the source changes. |
| preview | `ImportPreview` | |
| requesterId | string | |
| approverId | string \| null | Must not satisfy `User.idStrategy().equals(requesterId, approverId)`. |
| state | `RequestState` | See below. |
| notice | enum \| null | `SOURCE_CHANGED`, `SOURCE_LINK_REVOKED`, `SOURCE_ITEMS_MISSING`, `SOURCE_IDENTITY_CHANGED`. |
| failureReason | string \| null | |
| createdAt / updatedAt / approvedAt / expiresAt | instant | `expiresAt = createdAt + requestExpiry` (default 7 days). It is not extended by refresh. |

**RequestState transitions** (FR-031):

```text
            withdraw (requester)
   ┌──────────────────────────────► WITHDRAWN
   │
 OPEN ──approve (≠ requester, perms)──► APPROVED ──► APPLYING ──► APPLIED
   ▲  │                                   │              │
   │  └──refresh (requester): new content, approval cleared ┐
   │                                      │              └──► FAILED (load error, items gone, link revoked)
   └──source changed since approval ◄─────┘
 OPEN ──now > expiresAt──► EXPIRED
```

- `approve` validates that the approver is not the requester, holds Item/Configure on `protectedFolder`, and that every row passes FR-010 for the approver. It then sets `approvedFingerprint` and goes straight to `APPLYING` (FR-028: "approval applies immediately").
- In `APPLYING`, for a `PULL` or `HANDOFF` origin, the controller re-fetches and recomputes the fingerprint. If it differs, the state returns to `OPEN` with the new content, `approverId` and `approvedFingerprint` are cleared, and `notice = SOURCE_CHANGED`.
- `EXPIRED`, `APPLIED`, `FAILED` and `WITHDRAWN` are terminal. Requests in a terminal state are kept for history listing and pruned after 90 days.

## 11. PromotionHistoryEntry (`<item>/promotion-history/entry-<n>.xml`)

| Field | Type | Visibility |
|---|---|---|
| n | int | Item/Read |
| kind | enum `CREATED` \| `UPDATED` \| `FAILED` \| `SETTINGS_CHANGED` | Item/Read |
| actingUserId | string | Item/Read |
| requesterId / approverId | string \| null | Item/Read |
| origin | `PromotionOrigin` (link name or uploaded-file SHA-256) | Item/Read |
| requestId | string \| null | Item/Read |
| at | instant | Item/Read |
| outcome / message | string | Item/Read |
| manifest | `BundleManifest` copy | Item/ExtendedRead |
| diffFile | `entry-<n>.diff.xml` (masked) | Item/ExtendedRead |

Retention: the newest `historyMaxEntries` (default 100) per item.

## 12. HandoffTicket (source side, `promotion/handoff-tickets/<ticketId>/`)

| Field | Type | Rules |
|---|---|---|
| id | string | 128-bit random. |
| targetFingerprint | string | Must match the signer of the `handoff` fetch. |
| sourceUserId | string | Shown on the target landing page. |
| destinationFolder | string | Proposed target folder (the user may change it on the target before apply). |
| bundle | `bundle.zip` | Encrypted to the target (RSA scheme). Built with the source user's permissions (FR-003, FR-023). |
| createdAt | instant | Single use. Expires after 10 minutes. |

## 13. PromotionConfiguration (`GlobalConfiguration`, Security category)

| Field | Default | Rules |
|---|---|---|
| maxBundleBytes | 200 MB | 1 MB – 10 GB. |
| stagingRetention | 24 h | 1 h – 30 days. |
| requestExpiry | 7 days | 1 h – 90 days. |
| historyMaxEntries | 100 | 1 – 10,000. |
| allowedPrivateDestinations | empty | Hosts or CIDRs exempt from the FR-017 address refusal. Only Overall/Administer can set it. |

## 14. Runtime-only

- **PromotionStatistics**: counters (`bundlesExported`, `importsCreated`, `importsUpdated`, `pulls`, `requestsOpened`, `requestsApproved`, `requestsExpired`, preview-to-apply ms count/sum/max).
- **ReplayCache**: `requestId → expiry`, kept for 10 minutes. Requests timestamped before boot − 5 minutes are refused.
- **PromotionApplyLock**: per-full-name `ReentrantLock`s.

## Relationships

```text
Folder (ItemGroup) 1 ── 0..1 PromotionFolderSettings 1 ── * SourceLink
SourceLink * ── 1 (remote) TrustedTarget            (matched by fingerprints)
StagedImport * ── 1 destination Folder; 1 ── 1 Bundle; 1 ── 1 ImportPreview
PromotionRequest * ── 1 protected Folder; 1 ── 1 Bundle; 1 ── 1 ImportPreview
Item 1 ── * PromotionHistoryEntry ── 0..1 PromotionRequest
ApplyJournal 1 ── 1 apply of (StagedImport | PromotionRequest)
```
