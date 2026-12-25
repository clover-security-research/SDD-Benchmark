# Data Model: Releases & Public Changelog

**Feature**: `001-releases-changelog` | **Research**: [research.md](research.md) | **Plan**: [plan.md](plan.md)

All new models live in `apps/api/plane/db/models/release.py` and are created by the single migration `apps/api/plane/db/migrations/0126_releases_changelog.py` (FR-067). Base classes follow the repo: `WorkspaceBaseModel` for workspace-scoped rows, `ProjectBaseModel` where a project applies, `BaseModel` for UUID primary keys and audit fields, and soft delete (`deleted_at`) where the repo uses it. Unique constraints over user-visible keys are partial (`condition=deleted_at IS NULL`) so a soft-deleted row does not block a new one.

## Entities

### Release

Workspace-scoped (`WorkspaceBaseModel`).

| Field | Type | Notes |
|---|---|---|
| `name` | varchar(255) | Editable at any time (FR-012). |
| `version` | varchar(40) | Free text, at most 40 characters (FR-001). |
| `version_major`, `version_minor`, `version_patch` | int, nullable | Set when the version matches `[v]MAJOR.MINOR.PATCH` (FR-002). Null otherwise. |
| `version_slug` | varchar(64) | Derived from the version. Unique per workspace among non-deleted rows; a clash is refused on save (FR-032). |
| `target_date` | date | |
| `status` | enum | `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived` (FR-001). |
| `owner` | FK user | Set to the creator (FR-003). Transferable (FR-004). |
| `publish_at` | timestamptz, nullable | UTC instant computed from `publish_wall_time` and `publish_timezone`. |
| `publish_wall_time` | timestamp, nullable | Wall-clock time chosen by the owner, minute precision. |
| `publish_timezone` | varchar(64), nullable | IANA zone name, for example `Europe/Oslo`. Resolved with `zoneinfo` so DST follows that zone (Edge Cases). |
| `section_order` | JSON | Ordered list of section ids. |
| `approved_by`, `approved_at` | FK user, timestamptz, nullable | Approval covers the whole release and is not revoked by note edits (FR-024). |
| `publish_claimed_at` | timestamptz, nullable | Set while a publication is in `copying_images`. Used for stuck-publication detection, not for locking. |
| `patch_release` | bool | Derived from `version_patch > 0` (FR-023). Recomputed on version change. |

Constraints and indexes:

- Unique `(workspace, version_slug)` where not deleted (FR-032).
- Index `(workspace, status, target_date)` for the list and the scheduler (`status='scheduled' AND publish_at <= now()`).
- Index `(workspace, publish_at)` where `status='scheduled'`.
- Check: `publish_at` and `publish_wall_time` and `publish_timezone` are all set or all null.

### ReleaseEditor

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `member` | FK user | Any workspace member or admin (FR-004). |

Unique `(release, member)`.

### ReleaseSection

Workspace-scoped and tied to a release.

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `key` | varchar(32) | `new`, `improved`, `fixed`, `other`, or a custom key. |
| `title` | varchar(64) | Display name, for example `New`. |
| `intro_html` | text | Sanitised HTML, at most 2,000 characters of text (FR-017, FR-019). |
| `sort_order` | int | |

Unique `(release, key)`.

### ReleaseItem

The link between a release and a work item (Key Entities).

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `issue` | FK Issue | A release item may point at any work item in the workspace (D6). |
| `section` | FK ReleaseSection | Placement in this release only (FR-008). |
| `sort_order` | int | |
| `added_by` | FK user | |
| `added_at` | timestamptz | |

Unique `(release, issue)`: duplicate additions are rejected and reported (FR-010). Items are not editable after the release is published (FR-009, Assumptions), and removal of an item is blocked from that point.

Read rule: an item whose `issue` is soft-deleted is hidden and removed by cleanup (Edge Cases).

### ReleaseItemAudience and ReleaseSectionAudience and ReleaseAudience

Three through tables linking `Audience` to a release, a section, or an item (FR-051). Each is a unique pair. If an audience is deleted, its through rows are removed; an item left with no audiences becomes public and the owner gets a notice (Edge Cases, US9).

### Audience

Workspace-scoped.

| Field | Type | Notes |
|---|---|---|
| `key` | slug, max 64 | Unique per workspace among non-deleted rows (FR-050). Used in identity tokens. |
| `name` | varchar(128) | Display name. |

### ReleaseActivity

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `actor` | FK user | |
| `verb` | enum | `created`, `item_added`, `item_removed`, `note_edited`, `submitted`, `approved`, `sent_back`, `scheduled`, `unscheduled`, `published`, `renamed`, `version_changed`, `archived`, `audience_removed` (FR-030). |
| `issue` | FK Issue, nullable | Set for item and note actions. |
| `comment` | text, nullable | Approval comment or send-back comment. |
| `data` | JSON | Old and new values for name or version. Identifiers for item actions. |
| `created_at` | timestamptz | |

Work-item note edits also write an `IssueActivity` row through `track_release_note` (D4), so they appear in the work item's own activity (FR-016).

### IssueReleaseNote

| Field | Type | Notes |
|---|---|---|
| `issue` | OneToOne Issue | Created on first write (no backfill). |
| `html` | text | Sanitised rich text (FR-014, FR-019). |
| `text` | text | Plain text, used for the 2,000-character limit and for drafts. |

The limit is enforced on `text` on the server (FR-014, US2-4). The release editor and the work-item view both write through this table.

### ReleasePublication

One row per publish attempt that reached the copy phase.

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `sequence` | int | Unique `(release, sequence)` (D8). |
| `state` | enum | `copying_images` or `ready`. Only `ready` is public. |
| `snapshot` | JSON | Frozen sections, items, sanitised notes, intros, audience tags, and image references after rewrite (FR-028). |
| `started_at`, `ready_at` | timestamptz | `ready_at` is set by the single conditional update that also fires the webhook and queues emails (D8). |
| `triggered_by` | FK user, nullable | Null for scheduled publishes. |

Index `(release, state)`. Public reads select the latest `ready` row per release.

### ReleasePublishLog

| Field | Type | Notes |
|---|---|---|
| `publication` | FK ReleasePublication | |
| `image_url` | text | The original address. |
| `status` | varchar | `copied`, `failed`, or `refused`. |
| `http_status` | int, nullable | |
| `reason` | varchar(255), nullable | Timeout, too large, private address refused, redirect refused, unrecognised format. |
| `response_excerpt` | text, nullable | First 200 bytes of the response on failure (FR-057). |
| `created_at` | timestamptz | |

Visible to owner, editors and admins (FR-058).

### ChangelogSettings

One row per workspace (`OneToOne` Workspace).

| Field | Type | Notes |
|---|---|---|
| `enabled` | bool | Turning it on generates the widget key (FR-031). |
| `title`, `logo_asset`, `accent_color`, `back_to_product_url` | fields | Branding (FR-031). |
| `widget_key` | varchar(64), unique | Public. Identifies the changelog only. Regenerable by admins; the old key stops working immediately (FR-041). |
| `identity_secret_encrypted` | text | Fernet-encrypted with the repo's encryption helper. Shown once to admins, rotatable, never in the embed or page source (FR-043). |
| `require_approval` | bool, default true | FR-020. |
| `section_map` | JSON | Default `{feature: New, improvement: Improved, bug: Fixed}`; unmapped items go to `other` (FR-017). |
| `feedback_project` | FK Project, nullable | If null, the feedback action is hidden (FR-048). |
| `internal_image_hosts` | JSON | List of hostnames and CIDR ranges allowed for image copy (FR-056). |
| `approvers` | M2M user | Plus admins, who are always approvers (FR-021). |

### Subscriber

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK | |
| `email` | email | Unique per workspace among non-deleted rows. |
| `confirmed_at` | timestamptz, nullable | Set on confirm. |
| `confirm_token_hash` | varchar | Only the hash is stored. |
| `confirm_expires_at` | timestamptz | 48 hours from subscription (FR-038). |
| `unsubscribed_at` | timestamptz, nullable | Takes effect immediately (FR-039). |
| `unsubscribe_token_hash` | varchar | |

### ReleaseEmailDelivery

| Field | Type | Notes |
|---|---|---|
| `publication` | FK ReleasePublication | |
| `subscriber` | FK Subscriber | |
| `sent_at` | timestamptz | |

Unique `(publication, subscriber)`: each subscriber receives at most one email per publication (FR-039, SC-010).

### Reaction

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `entry_key` | varchar | The release (or section) being reacted to. |
| `reader_key` | varchar(64) | Identified: `user:{user_id}` HMAC. Anonymous: HMAC of the browser token. |
| `emoji` | varchar(16) | One per reader per entry; changing it updates the row (FR-046). |
| `identified` | bool | |

Unique `(release, entry_key, reader_key)`.

### ReaderFeedback

Feedback is not stored locally; it creates an intake item (FR-047). The record linking the two is kept for audit:

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `reader_email`, `reader_name` | varchar | As presented in the token. |
| `intake_issue` | FK Issue | The intake item created, titled `Feedback on <release> — <entry>`. |
| `created_at` | timestamptz | |

### Webhook (existing model, changed)

Adds `release` boolean (default false) for the `release.published` event (D15). Part of the same migration.

### FileAsset (existing model, changed)

Adds `EntityTypeContext.RELEASE_IMAGE` (choice change only, no column) for copied images (D9). Part of the same migration.

## Relationships

- Workspace 1 — n Release, Audience, ChangelogSettings (1), Subscriber.
- Release 1 — n ReleaseSection, ReleaseItem, ReleaseEditor, ReleaseActivity, ReleasePublication, Reaction.
- ReleaseSection 1 — n ReleaseItem.
- ReleaseItem n — 1 Issue. One work item can appear in many releases (FR-008).
- Issue 1 — 0..1 IssueReleaseNote.
- ReleasePublication 1 — n ReleasePublishLog, ReleaseEmailDelivery.

## State transitions

Release status (FR-022 to FR-026, US3, US4):

```text
draft ──submit──▶ in_review ──approve──▶ approved ──schedule──▶ scheduled
  │                  │                      │  ▲                   │
  │                  └──send back──▶ draft  │  └──unschedule───────┤
  │                                         │                      │
  ├──publish (minor/major, approval off)────┼──────────────────────┤
  ├──publish (patch, any approval setting)──┘                      │
  │                                                                ▼
  └───────────────────────────────────────────────────────▶ published ──archive──▶ archived
                                       (publish = publication reaches 'ready', D7)
```

- `draft` → `in_review`: owner or editor; only when `require_approval` is on and the release is not a patch (FR-022, FR-023).
- `in_review` → `approved`: an approver who is not the owner (FR-022). An approver cannot approve a release they own.
- `in_review` → `draft`: approver sends back with a comment (FR-022).
- `approved` or `draft` (patch) → `scheduled`: owner or editor (FR-025, FR-063).
- `scheduled` → `approved` (or `draft` for a patch release): unschedule (FR-026).
- `approved`, `scheduled` or (patch) `draft` → `published`: the publication reaches `ready`. Idempotent (FR-027).
- `published` → `archived`: owner or admin. Public pages return not found (FR-013).
- Editing notes, sections, intros, audiences or name while `approved` or `scheduled` does not change status (FR-024).

## Validation rules (from requirements)

- Version: at most 40 characters (FR-001). Parsed only when it matches `^v?\d+\.\d+\.\d+$` (FR-002).
- Release note: at most 2,000 characters of plain text (FR-014, US2-4). Saved HTML is sanitised (FR-019).
- Paste: at most 500 identifiers per action (FR-005, US1-3).
- Publish time: minute precision, not in the past at scheduling (Edge Cases).
- Identity token: lifetime at most 24 hours (FR-043); unknown audience keys are dropped (Edge Cases).
- Subscription: confirmation link valid 48 hours (FR-038).
- Image copy: 10 MB, 30 s, 5 redirects; formats PNG, JPEG, GIF, WebP (FR-054).
