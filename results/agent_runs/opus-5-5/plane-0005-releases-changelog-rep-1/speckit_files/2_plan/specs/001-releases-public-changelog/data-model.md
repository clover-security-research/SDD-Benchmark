# Data Model: Releases & Public Changelog

**Feature**: `001-releases-public-changelog` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are Django models in `apps/api/plane/db/models/release.py` and `apps/api/plane/db/models/changelog.py`, exported from `plane/db/models/__init__.py`. They are created in one migration `db/0126_releases_changelog` (generated with `makemigrations db -n releases_changelog`, which also rewrites `migrations_lockfile.txt`). Every model extends `BaseModel` (UUID `id`, `created_at/updated_at`, `created_by/updated_by`, soft-delete `deleted_at`) or `WorkspaceBaseModel` (adds `workspace`, `project` nullable). Every unique constraint is partial on `deleted_at IS NULL`, the same as the existing models. No backfill is needed: new columns on existing tables are nullable or defaulted.

---

## Changes to existing models

### `Issue` (table `issues`)

| Field | Type | Rules |
|---|---|---|
| `release_note_html` | TextField, default `""` | Validated by `validate_html_content`. `strip_tags(...)` length ≤ 2,000 (FR-012) |
| `release_note_stripped` | TextField, null | Plain text for search. Set in `save()` from `release_note_html` |

Activity: new field `release_note` in `issue_activities_task.py` (`track_release_note`), with the real actor (FR-012, FR-014).

### `Webhook` (table `webhooks`)

| Field | Type | Rules |
|---|---|---|
| `release` | BooleanField, default False | Subscribes the webhook to `release.published` (FR-035) |

### `FileAsset.EntityTypeContext`

New values: `RELEASE_DESCRIPTION` (private draft images in release or section intros, `entity_identifier = release_id`, FR-018) and `CHANGELOG_IMAGE` (public publish-time copies, served only via `/api/public/changelog-assets/<id>/`, FR-036).

### `InstanceConfiguration` keys (rows, no schema change)

`IS_RELEASES_ENABLED` (default `"1"`), `CHANGELOG_ALLOW_INTERNAL_IMAGE_HOSTS` (default `"0"`, forced `"0"` when `IS_MULTI_TENANT`), `CHANGELOG_INTERNAL_IMAGE_CIDRS` (comma-separated, default empty), `CHANGELOG_IMAGE_MAX_BYTES` (default `10485760`), `CHANGELOG_CDN_PURGE_URL` (optional).

---

## New entities

### Release (`releases`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `name` | CharField(255) | Required, trimmed |
| `version` | CharField(40) | Required, ≤ 40 characters (FR-001) |
| `version_major/minor/patch` | PositiveIntegerField, null | Set from `version` by `parse_version` (FR-003, R-04). All three are null if it doesn't parse |
| `slug` | SlugField(100) | Unique per workspace (R-05) |
| `status` | CharField(20) choices | `draft` (default) · `in_review` · `approved` · `scheduled` · `published` · `archived` (FR-002) |
| `revision_status` | CharField(20), null | `null` · `in_review` · `approved`. Used only while `status = published` (FR-031, R-06) |
| `owner` | FK User (PROTECT) | Must be an active workspace Member or Admin (role ≥ 15) (FR-004) |
| `target_date` | DateField, null | |
| `intro_html` | TextField, default "" | Release-level intro (FR-017) |
| `submitted_by` / `submitted_at` | FK User null / DateTime null | Set on submit, cleared on send-back (FR-027) |
| `approved_by` / `approved_at` | FK User null / DateTime null | Cleared when approval is withdrawn |
| `approval_path` | CharField(20), null | `approved` · `patch_exempt` · `not_required`. Set at publish or schedule (R-06) |
| `publish_at` | DateTimeField (UTC), null | Set while `scheduled` |
| `publish_timezone` | CharField(64), null | IANA name, validated with `zoneinfo.ZoneInfo` (FR-032) |
| `schedule_token` | UUIDField, null | Regenerated on every schedule and unschedule. ETA tasks with an old token do nothing (R-07) |
| `published_at` | DateTimeField, null | Set once, at the first publish |
| `current_snapshot` | FK ReleaseSnapshot, null, SET_NULL | The live snapshot |
| `archived_at` | DateTimeField, null | |

**Derived**: `is_patch = version_patch is not None and version_patch > 0`.

**Indexes**: `(workspace, status)`, `(workspace, version_major DESC, version_minor DESC, version_patch DESC, target_date DESC)`, `(status, publish_at)` for the scheduler sweep, unique `(workspace, slug)` where `deleted_at IS NULL`.

**State transitions**: see research R-06 (table). The invariants, enforced in `utils/releases/state.py` and by DB check constraints where possible:
- `status = scheduled` ⇒ `publish_at IS NOT NULL AND schedule_token IS NOT NULL`.
- `status = published` ⇒ `current_snapshot IS NOT NULL AND published_at IS NOT NULL`.
- `revision_status IS NOT NULL` ⇒ `status = published`.
- `status ∈ {approved, scheduled}` with `approval_path = approved` ⇒ `approved_by IS NOT NULL`.

### ReleaseSlugAlias (`release_slug_aliases`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release CASCADE | |
| `slug` | SlugField(100) | Unique per workspace, and never equal to a live `Release.slug` in the same workspace (checked on write) |

Resolved with a 301 only when the target release is publicly visible (R-05).

### ReleaseEditor (`release_editors`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release CASCADE | |
| `member` | FK User CASCADE | Active workspace Member or Admin. Guests are refused (FR-004) |

Unique `(release, member)`.

### ReleaseSection (`release_sections`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release CASCADE | |
| `name` | CharField(120) | Unique per release, case-insensitive |
| `intro_html` | TextField, default "" | |
| `sort_order` | FloatField | |
| `is_fallback` | BooleanField | True for "Other" |

### ReleaseItem (`release_items`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release CASCADE | |
| `issue` | FK Issue CASCADE | Must be in `release.workspace`. Items with a soft-deleted issue are excluded from every queryset (R-25) |
| `section` | FK ReleaseSection PROTECT | Picked from the section map when the item is added (FR-016, R-20) |
| `sort_order` | FloatField | |
| `added_by` | FK User SET_NULL | |

Unique `(release, issue)` where `deleted_at IS NULL` (FR-007). Items can't be added or removed while `status ∈ {published, archived}` unless that starts a revision (FR-031 → `revision_status = in_review`).

### Audience (`changelog_audiences`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `key` | CharField(64) | `^[a-z0-9][a-z0-9_-]{0,63}$`, unique per workspace (FR-020) |
| `name` | CharField(120) | Display name |

Deleting an audience that is in use needs `?confirm=true` (FR-023). After deletion, targets keep the key text (see below), so targeted content stays hidden.

### ReleaseAudienceTarget (`release_audience_targets`) — WorkspaceBaseModel

One row per (scope, audience). The scope is the release, a section or an item.

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release CASCADE | Always set |
| `section` | FK ReleaseSection CASCADE, null | Set for section-level targets |
| `item` | FK ReleaseItem CASCADE, null | Set for item-level targets |
| `audience` | FK Audience SET_NULL, null | |
| `audience_key` | CharField(64) | Copy of the key. Kept after the audience is deleted (R-09) |

Check constraint: at most one of `section` and `item` is set. Unique `(release, section, item, audience_key)`. Any insert or delete counts as approval-affecting (FR-031).

### ReleaseSnapshot (`release_snapshots`) — WorkspaceBaseModel, can't be changed once written

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release CASCADE | |
| `version` | PositiveIntegerField | 1, 2, … unique per release |
| `content` | JSONField | `{"intro_html", "release_audiences":[...], "sections":[{"key","name","intro_html","audiences":[...],"entries":[{"key","title","html","audiences":[...]}]}]}`. All HTML is sanitized by `sanitize_public_html`, and the audiences lists are the effective set for each level (R-08, R-09) |
| `published_by` | FK User SET_NULL | |
| `approval_path` | CharField(20) | Copied from the release |

Entry `key` = `ReleaseItem.id` (stable across snapshots, used by reactions and feedback). `save()` refuses updates to an existing row.

### ReleasePublishLogEntry (`release_publish_logs`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `release` / `snapshot` | FK CASCADE / FK null | |
| `source_url` | TextField | Truncated to 2,048 characters |
| `outcome` | CharField | `imported` · `copied` · `failed` |
| `http_status` | SmallInteger, null | |
| `size_bytes` | Integer, null | |
| `failure_category` | CharField, null | `timeout` · `too_large` · `not_an_image` · `blocked_address` · `too_many_redirects` · `http_error` · `invalid_url` · `storage_error` (FR-040) |
| `asset` | FK FileAsset, null | The `CHANGELOG_IMAGE` copy |

The response body is never stored.

### ReleaseActivity (`release_activities`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release CASCADE | |
| `actor` | FK User SET_NULL, null | Null means system (scheduler, member-removal hook) |
| `verb` | CharField(40) | `created` · `item_added` · `item_removed` · `note_edited` · `section_changed` · `audience_changed` · `submitted` · `approved` · `sent_back` · `scheduled` · `unscheduled` · `published` · `snapshot_updated` · `approval_withdrawn` · `name_changed` · `version_changed` · `owner_transferred` · `editor_added` · `editor_removed` · `archived` (FR-058) |
| `field` / `old_value` / `new_value` | CharField / TextField / TextField, null | |
| `comment` | TextField, null | Required for `sent_back`. Holds the reason for `approval_withdrawn` |
| `metadata` | JSONField | e.g. `{"identifiers": [...]}`, `{"reason": "work_item_deleted"}` |

Index `(release, created_at)`. Activity since `approved_at` is the "changes since approval" view (FR-030).

### ChangelogSetting (`changelog_settings`) — one per workspace, created lazily

| Field | Type | Rules |
|---|---|---|
| `workspace` | OneToOne Workspace CASCADE | |
| `is_releases_enabled` | BooleanField | Default from env `RELEASES_WORKSPACE_DEFAULT_ENABLED`. Can be changed only by an instance admin (FR-059, R-03) |
| `is_enabled` | BooleanField, default False | Public changelog on or off (FR-041) |
| `title` | CharField(120) | |
| `logo_asset` | FK FileAsset, null | `WORKSPACE_LOGO`-style static asset |
| `accent_color` | CharField(7) | `^#[0-9a-fA-F]{6}$` |
| `back_link_url` | URLField, null | `http` or `https` only (US8-2) |
| `widget_key` | CharField(36), unique, null | `pcw_` + 32 hex. Created the first time the changelog is enabled (FR-050) |
| `identify_secret_encrypted` | TextField, null | Encrypted with `encrypt_data`. Created the first time the changelog is enabled (FR-051) |
| `require_approval` | BooleanField, default True | FR-024 |
| `patch_skips_approval` | BooleanField, default True | FR-029 |
| `section_map` | JSONField | Ordered list. Default per R-20 |
| `feedback_project` | FK Project SET_NULL, null | Must be in the workspace |
| `internal_image_hosts` | JSONField list | Hostnames or CIDRs. Writable only if the instance allows it, and each CIDR must sit inside an instance range (FR-039) |
| `cache_generation` | BigIntegerField, default 0 | Increased after every public-affecting change (R-13) |

### ChangelogApprover (`changelog_approvers`) — WorkspaceBaseModel

`member` FK User. Unique `(workspace, member)`. A user is an effective approver only while their live role is Admin, or Member and listed here (R-24).

### ChangelogSubscriber (`changelog_subscribers`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `email` | EmailField | Normalised lowercase. Unique per workspace |
| `confirm_token_hash` | CharField(64), null | sha256. Cleared after use |
| `confirm_expires_at` | DateTimeField, null | Sent time + 48 h |
| `confirmed_at` | DateTimeField, null | |
| `unsubscribe_token_hash` | CharField(64), unique | Random per subscriber |
| `unsubscribed_at` | DateTimeField, null | |

States: `pending` → (confirm within 48 h) → `confirmed` → (unsubscribe) → `unsubscribed`. Re-subscribing an unsubscribed address goes back to `pending`, with a new confirmation email and a new unsubscribe token.

### ReleaseEmailDelivery (`release_email_deliveries`)

`release` FK, `subscriber` FK, `sent_at` null, `status` (`queued`/`sent`/`failed`). Unique `(release, subscriber)`, which gives exactly one email (FR-048).

### ChangelogReaction (`changelog_reactions`) — WorkspaceBaseModel

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release CASCADE | |
| `entry_key` | CharField(64) | Snapshot entry key |
| `reader_sub` | CharField(255), null | From the identify token. Null means anonymous |
| `emoji` | CharField(16) | From a fixed allowlist of reaction emoji |

Partial unique `(release, entry_key, reader_sub)` where `reader_sub IS NOT NULL` (FR-054).

### ChangelogReaderState (`changelog_reader_states`) — WorkspaceBaseModel

`reader_sub` CharField(255), `last_seen_at` DateTime. Unique `(workspace, reader_sub)`.

---

## Relationships (summary)

```text
Workspace 1─1 ChangelogSetting
Workspace 1─* Audience, ChangelogApprover, ChangelogSubscriber, Release
Release 1─* ReleaseEditor, ReleaseSection, ReleaseItem, ReleaseAudienceTarget,
            ReleaseSnapshot, ReleasePublishLogEntry, ReleaseActivity,
            ReleaseSlugAlias, ReleaseEmailDelivery, ChangelogReaction
ReleaseSection 1─* ReleaseItem
ReleaseItem *─1 Issue        (Issue *─* Release through ReleaseItem)
Release ─current_snapshot→ ReleaseSnapshot
ReleasePublishLogEntry ─asset→ FileAsset(CHANGELOG_IMAGE)
```

## Visibility rules (read side)

- **Public** (page, release page, feed, email, anonymous widget): `status = published AND published_at <= now() AND changelog.is_enabled AND releases enabled`. Content comes from `current_snapshot` and keeps only entries, sections and releases whose every audience level is empty (R-09). A release with non-empty `release_audiences` is left out completely.
- **Identified widget**: the same, plus entries whose every non-empty level intersects the token's audiences (after unknown keys are dropped).
- **Preview**: a session user with role ≥ 15 sees `status ∈ {draft, in_review, approved, scheduled}`. Nobody else learns that these releases exist.
- **Not found**: unpublished, scheduled, archived, missing, disabled changelog and disabled feature all return one identical 404 body.
