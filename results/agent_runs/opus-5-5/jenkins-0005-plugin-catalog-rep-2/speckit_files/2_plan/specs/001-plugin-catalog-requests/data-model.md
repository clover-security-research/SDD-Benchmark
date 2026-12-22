# Data Model: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog-requests` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All types live in the Java package `jenkins.plugins.catalog` (sub-packages noted) in the `core` module. They are persisted with XStream through `hudson.XmlFile` (see [contracts/persistence.md](./contracts/persistence.md)). Users are referenced by their Jenkins user **id** (`String`) and resolved for display with `User.getById(id, false)`. A user that has since been deleted is shown by id (spec edge case). Timestamps are `java.time.Instant`, stored in ISO-8601 UTC form.

---

## 1. CatalogSettings: `PluginCatalogConfiguration` (`GlobalConfiguration`, Security category)

| Field | Type | Default | Rules |
|---|---|---|---|
| `enabled` | boolean | `false` | FR-001. Toggling it writes the audit events `CATALOG_ENABLED`/`CATALOG_DISABLED`. |
| `seeded` | boolean | `false` | Set to true after the first seeding (research R18). Not shown in the UI. |
| `maintenanceWindow` | String (nullable) | `null` | Must parse with `CronTabList.create` (optional first line `TZ=<zone>`). `null` or blank means no schedule: actions wait for **Apply now** (FR-022). |
| `hideLatestPolicy` | boolean | `false` | FR-005. |
| `sourceUrlAllowList` | `List<String>` | empty | Each item is a host name (exact, case-insensitive), `*.domain` wildcard, IPv4/IPv6 literal or CIDR. Validated on save. |
| `nextRequestId` | int | `1` | Sequential request id (spec: "Sequential id"). Incremented under a lock. |

Permission: the form requires `Jenkins.ADMINISTER` to submit. `Jenkins.SYSTEM_READ` gets a read-only view (standard `GlobalConfiguration` behaviour).

---

## 2. CatalogEntry (`jenkins.plugins.catalog.CatalogEntry`)

One entry per plugin id (unique, case-sensitive like `PluginWrapper.getShortName()`).

| Field | Type | Rules |
|---|---|---|
| `pluginId` | String | Required and unique. Must match `[A-Za-z0-9_.-]+`. |
| `policy` | `VersionPolicy` enum: `PINNED`, `LATEST_PATCH`, `LATEST` | Required. `LATEST` cannot be **chosen** while `hideLatestPolicy` is set. Existing `LATEST` entries are then evaluated as `LATEST_PATCH` and flagged (FR-005). |
| `pinnedVersion` | String (nullable) | Required if `policy == PINNED`; otherwise `null`. |
| `previousPolicy` | `VersionPolicy` (nullable) | Set when a rollback forces `PINNED` (US7-AS2). An administrator can restore it. |
| `boundSiteId` | String (nullable) | Id of an `UpdateSite` in `UpdateCenter.getSites()`, or the special value `source-url` for direct-archive entries. `null` means unbound: no site listed the plugin at seeding time. A **missing site** (id no longer registered) blocks actions until rebound (US4-AS8). |
| `sourceUrl` | String (nullable) | Only for entries created from a source-URL request; such entries must be `PINNED` (FR-021). |
| `notes` | String | Free text, rendered escaped. |
| `addedBy` | String | A user id, or the literal `dependency of <pluginId>` (spec edge case). |
| `addedAt` | Instant | |
| `originRequestId` | Integer (nullable) | Request that created the entry, if any. |

**Derived (not persisted)**: `installedVersion` (from `PluginWrapper`), `siteMissing`, `latestFlagged`, `actionable`. An entry is actionable when it is bound, its site exists, and the catalog is enabled.

**Validation**:
- Install, Upgrade and Rollback are refused for plugin ids without an entry (US2-AS5, FR-003).
- Changes to policy, binding and notes, and add/remove, require `ADMINISTER` (FR-034). Removing an entry cancels its *Queued* actions (FR-003) and never uninstalls the plugin.

**Events**: `ENTRY_ADDED`, `ENTRY_EDITED`, `ENTRY_REMOVED`, `ENTRY_REBOUND`, `POLICY_CHANGED`.

---

## 3. PrivateUpdateSite (`jenkins.plugins.catalog.sites.PrivateUpdateSite extends hudson.model.UpdateSite`)

Stored in `UpdateCenter.xml` inside the existing site list (research R4/R5).

| Field | Type | Rules |
|---|---|---|
| `id` (inherited) | String | Generated slug from the display name, unique among all sites. Immutable. |
| `url` (inherited) | String | Metadata URL. **Must be `https`** (spec assumption). |
| `displayName` | String | Required, 1–100 characters. |
| `certificatePem` | String | Required. One X.509 certificate in PEM form, parsed and checked on save (not expired, RSA ≥ 2048). |
| `token` | `hudson.util.Secret` (nullable) | Encrypted at rest. Never `@Exported`, never rendered (FR-011). |
| `tokenParameter` | String | Default `token`. Must match `[A-Za-z0-9_.-]{1,64}`. |
| `owner` | String | User id of the registering Steward (FR-010). |
| `createdAt` | Instant | |
| `convertedFromLegacy` | boolean | True when created with **Manage as private site** (FR-012). |

**Position in order**: the item's index in `UpdateCenter.getSites()`. Private sites are kept before the default site (FR-008). An owner may move only their own site, and only relative to other private sites. Administrators can reorder any site. Order only affects the **default source proposed for new requests**. It never changes `CatalogEntry.boundSiteId`.

**Derived**: `signatureStatus` (`VALID`, `INVALID`, `UNTRUSTED_SIGNER`, `NOT_SIGNED`, `CHECK_DISABLED`), `pluginCount` and `lastRefresh`, all from the last **Test connection** or refresh.

**Events**: `SITE_ADDED`, `SITE_EDITED`, `SITE_DELETED`, `SITE_REORDERED`, `SITE_CONVERTED`.

Deleting a site removes it from `UpdateCenter`. Installed plugins and entries remain, and the entries show "site missing" (US4-AS8).

---

## 4. PluginRequest (`jenkins.plugins.catalog.requests.PluginRequest`)

| Field | Type | Rules |
|---|---|---|
| `id` | int | Sequential, immutable. |
| `requester` | String | User id. Required. |
| `kind` | enum `SITE_PLUGIN`, `SOURCE_URL` | |
| `pluginId` | String (nullable) | Required for `SITE_PLUGIN`. Filled in from the preview for `SOURCE_URL`. |
| `requestedVersion` | String (nullable) | `null` means "resolve per policy". A non-null value means a pinned version was requested, so the entry is created `PINNED` (FR-004). |
| `siteId` | String (nullable) | Required for `SITE_PLUGIN` when several sites list the plugin (FR-013). Otherwise the default is the first site in order that lists it. |
| `sourceUrl` | String (nullable) | Required for `SOURCE_URL`. Must be `http`/`https`. Userinfo is refused at input. |
| `preview` | `RequestPreview` (nullable) | See §5. Refreshed on file and on edit of a `SOURCE_URL` request. |
| `resolution` | `ResolutionSnapshot` | Computed when filed or edited for display on the request page (FR-016): exact version, dependencies with *new*/*upgrade* markers, active warnings, required core. Recomputed on view. |
| `justification` | String | Required, 1–4000 characters. |
| `status` | enum `PENDING`, `APPROVED`, `REJECTED` | See the state machine below. |
| `revision` | int | Starts at 1. Incremented on every material edit (research R14). |
| `approvals` | `List<Approval>` | `Approval{userId, at, revision}`. |
| `rejection` | `Rejection{userId, at, comment}` (nullable) | The comment is required and non-blank (US1-AS5). |
| `relatedRequestIds` | `List<Integer>` | Other open requests for the same plugin, shown as links (spec edge case). |
| `queueActionIds` | `List<Long>` | Actions created by approval. |
| `events` | `List<RequestEvent>` | Append-only history (§7). |

### State machine

```text
           file
   ∅ ───────────────▶ PENDING ──reject(comment)──▶ REJECTED (terminal)
                        │  ▲
     edit(justification)│  │ edit(material) → revision++, approvals cleared
                        ▼  │
                     PENDING
                        │
                        │ approve(user, revision) with
                        │   user ≠ requester, user ∉ approvers,
                        │   revision == current revision,
                        │   user holds INSTALL or ADMINISTER now
                        ▼
          countValid(approvals) == 2  ──▶ APPROVED (terminal)
                                            └─▶ applyApprovedRequest():
                                                  create/rebind CatalogEntry (FR-004)
                                                  enqueue QueueAction(INSTALL)
```

- `countValid` re-checks each existing approver's permission at the time the second approval arrives (spec edge case "permission revoked").
- Edits are allowed only to the requester and only while `PENDING` (US6-AS3). Edits by anyone else, or to a non-pending request, are refused.
- A **material** edit is a change to `pluginId`, `requestedVersion`, `siteId` or `sourceUrl`, or a new preview whose `(pluginId, version, sha256)` differs. It clears approvals and records `APPROVALS_CLEARED` with the affected reviewers, who are then shown as "needs re-review". A **justification-only** edit keeps approvals.

**Events**: `REQUEST_FILED`, `REQUEST_EDITED`, `REQUEST_APPROVED` (each approval), `APPROVALS_CLEARED`, `REQUEST_REJECTED`, `REQUEST_COMPLETED` (moved to *Approved*), `ACTION_LINKED`.

---

## 5. RequestPreview (`jenkins.plugins.catalog.fetch.RequestPreview`)

| Field | Type | Notes |
|---|---|---|
| `fetchedAt` | Instant | |
| `outcome` | enum `RECOGNISED`, `UNRECOGNISED`, `REFUSED_DESTINATION`, `TIMEOUT`, `TOO_LARGE`, `ERROR` | |
| `pluginId`, `version`, `requiredCore` | String | `RECOGNISED` only. |
| `dependencies` | `List<DependencySpec{pluginId, version, optional}>` | `RECOGNISED` only. |
| `sizeBytes` | long | `RECOGNISED` only. |
| `sha256` | String (hex) | `RECOGNISED` only. The value bound by FR-021. |
| `artifactUrl` | String | The final archive URL, without credentials. For a metadata URL it is the listed archive. |
| `httpStatus`, `contentType` | int, String | `UNRECOGNISED`, and `ERROR` when available. |
| `bodyHead` | String | First 2048 bytes as text. `UNRECOGNISED` only. Rendered escaped in `<pre>`. **Never** stored for `REFUSED_DESTINATION` (FR-015). |
| `message` | String | Explanatory, localised message for the non-recognised outcomes. |

---

## 6. QueueAction (`jenkins.plugins.catalog.install.QueueAction`, `@ExportedBean`)

| Field | Type | Exported | Rules |
|---|---|---|---|
| `id` | long | yes | Monotonic. |
| `pluginId` | String | yes | Must have a catalog entry when queued, except for dependency actions created by the planner. |
| `type` | enum `INSTALL`, `UPGRADE`, `ROLLBACK` | yes | |
| `requestedVersion` | String (nullable) | yes | Rollback target, or the pinned version from a request. |
| `resolvedVersion` | String (nullable) | yes | Set during the window. |
| `siteId` | String (nullable) | yes | The site the version was resolved from, or `source-url`. |
| `downloadLocation` | String (nullable) | yes | **Always credential-free** (userinfo and token parameter removed by `redactForDisplay`). |
| `sha256` | String (nullable) | yes | From the site metadata or version index, or the preview for `source-url`. |
| `queuedBy` | String | yes | A user id, `policy` (automatic *Latest patch*/*Latest* updates) or `dependency of <id>`. |
| `originRequestId` | Integer (nullable) | yes | |
| `parentActionId` | Long (nullable) | yes | Set for dependency actions. |
| `immediate` | boolean | yes | `true` for **Roll back now**. |
| `status` | enum (below) | yes | |
| `statusDetail` | String (nullable) | yes | For example "requires Jenkins 2.600", the conflict description or the check result. Never contains secrets. |
| `advisoryUrl` | String (nullable) | yes | Set when the action is skipped because of a security warning. |
| `queuedAt`, `startedAt`, `finishedAt` | Instant | yes | |
| `windowId` | String (nullable) | yes | Identifies the window run. |

### Status state machine

```text
QUEUED ──window picks up──▶ RUNNING ──┬─▶ INSTALLED
  │                                    ├─▶ FAILED            (download/IO error, CHECKSUM_MISMATCH)
  │                                    └─▶ SKIPPED(reason)   SECURITY_WARNING | REQUIRES_CORE |
  │                                                          SITE_UNAVAILABLE | NO_CHECKSUM |
  │                                                          DOWNGRADE_CONFLICT | DEPENDENCY_BLOCKED |
  │                                                          SITE_MISSING | ALREADY_INSTALLED
  └──entry removed / admin cancel──▶ CANCELLED
```

`INSTALLED`, `FAILED`, `SKIPPED` and `CANCELLED` are terminal ("completed"). Completed actions are purged 400 days after `finishedAt` (FR-030).

**Events**: `ACTION_QUEUED`, `ACTION_CANCELLED`, `INSTALL_RESULT` (also covers upgrade and rollback; the result carries the type and status).

---

## 7. RequestEvent (history item)

| Field | Type |
|---|---|
| `at` | Instant |
| `actor` | String (user id or `system`) |
| `type` | One of the request event names in §4 |
| `revision` | int (the request revision after the event) |
| `details` | `Map<String,String>`. Allow-listed keys only (`field`, `from`, `to`, `comment`, `clearedApprovers`, `actionId`, `status`). |

---

## 8. AuditRecord (`jenkins.plugins.catalog.audit.AuditRecord`), log line only, not persisted as an object

| Field | Type |
|---|---|
| `ts` | Instant |
| `event` | Enum `AuditEvent` (complete list in [contracts/audit-log.md](./contracts/audit-log.md), covering every FR-031 event) |
| `actor` | user id, `SYSTEM` or `schedule` |
| `subjectType` | `catalog`, `entry`, `request`, `site`, `action` or `window` |
| `subjectId` | String |
| `details` | Allow-listed, non-secret key/value pairs |

---

## 9. WindowRun (runtime only, not persisted beyond audit and queue fields)

`id` (timestamp-based), `trigger` (`schedule` / user id for Apply now / user id for Roll back now), `startedAt`, `finishedAt`, `installedCount`, `restartScheduled`.

---

## Relationships

```text
PluginCatalogConfiguration 1 ── * CatalogEntry   (entries.xml)
CatalogEntry * ── 0..1 UpdateSite (boundSiteId; PrivateUpdateSite or default/legacy)
CatalogEntry * ── 0..1 PluginRequest (originRequestId)
PluginRequest 1 ── * Approval, 1 ── * RequestEvent, 1 ── 0..1 RequestPreview
PluginRequest 1 ── * QueueAction (queueActionIds / originRequestId)
QueueAction * ── 0..1 QueueAction (parentActionId: dependency chain)
PrivateUpdateSite * ── 1 User (owner)
```
