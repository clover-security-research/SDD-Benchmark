# Phase 1 Data Model: Releases & Public Changelog

**Feature**: `specs/001-releases-changelog/spec.md` | **Research**: [research.md](./research.md) | **Date**: 2026-12-24

Models follow the repository's base classes: `WorkspaceBaseModel` for workspace-scoped rows and `BaseModel` where no workspace applies. They live in `apps/api/plane/db/models/release.py` (new) and `apps/api/plane/db/models/issue.py` (one addition). Every model is exported from `plane/db/models/__init__.py`. Migrations are generated with `makemigrations db -n releases_changelog` and the lockfile is committed.

## Existing model change

### `Issue` (apps/api/plane/db/models/issue.py)

| Field | Type | Notes |
|-------|------|-------|
| `release_note_html` | TextField, blank, default `""` | Sanitized HTML (nh3 allow-list). FR-013 |
| `release_note_stripped` | TextField, blank, null | Plain text used for the 2,000-character check and drafts. FR-013 |
| `release_note_updated_at` | DateTimeField, null | Set on each save, used in activity display |

Validation: `len(release_note_stripped) <= 2000`, enforced in the service layer and in the serializer (US2 AS4).

Work-item activity: note edits create an `IssueActivity` with `field="release_note"`, using the existing `issue_activities_task` path (FR-016).

---

## New models

### `ChangelogSettings`

One per workspace.

| Field | Type | Constraints / Notes |
|-------|------|---------------------|
| `workspace` | FK `Workspace`, OneToOne | `related_name="changelog_settings"` |
| `releases_enabled` | Boolean, default `False` | Workspace rollout flag, R-09, FR-067 |
| `is_enabled` | Boolean, default `False` | "Changelog on" switch, FR-037 |
| `title` | CharField(120), blank | Public page title |
| `logo_url` | URLField(800), blank | Branding |
| `accent_color` | CharField(7), blank | Hex color, validated `#RRGGBB` |
| `back_link_url` | URLField(800), blank | Optional "Back to product" link |
| `section_map` | JSONField | Ordered list of `{label_name, section_key, display_name}`. Default in R-17 |
| `require_approval` | Boolean, default `True` | FR-020 |
| `approvers` | M2M `User` | Admins are approvers implicitly, FR-020 |
| `feedback_project` | FK `Project`, null, on_delete SET_NULL | FR-058 |
| `internal_image_hosts` | JSONField, default list | Hostnames or CIDR ranges, FR-034 |
| `widget_key` | CharField(36), unique, indexed | Format `pcw_` + 32 lowercase hex, FR-050 |
| `identity_secret` | CharField(128) | Plain text, admin-only, R-11, FR-054 |
| `paste_excludes_private_projects` | Boolean, default `False` | Follow-up flag only, R-03. Reserved, not used in this plan's behaviour |

Constraints: `UniqueConstraint(fields=["widget_key"])`. Application rule: `widget_key` and `identity_secret` are generated the first time `is_enabled` becomes `True` (US7 AS1). `widget_key` regeneration invalidates the old key at once (FR-050).

### `Audience`

| Field | Type | Constraints |
|-------|------|-------------|
| `workspace` | FK `Workspace` | Base model |
| `key` | SlugField(64) | Unique per workspace, active rows only. FR-059 |
| `name` | CharField(120) | Display name, FR-059 |

Constraint: `UniqueConstraint(fields=["workspace", "key"], condition=Q(deleted_at__isnull=True))`.

### `Release`

| Field | Type | Constraints / Notes |
|-------|------|---------------------|
| `workspace` | FK `Workspace` | Base model |
| `name` | CharField(255) | FR-001 |
| `version` | CharField(40) | Free text, FR-001 |
| `version_major` | PositiveIntegerField, null | Set when version matches `v?MAJOR.MINOR.PATCH`, FR-002 |
| `version_minor` | PositiveIntegerField, null | As above |
| `version_patch` | PositiveIntegerField, null | Used for patch detection, FR-023 |
| `version_slug` | SlugField(80) | Unique per workspace, FR-038 |
| `target_date` | DateField, null | FR-001 |
| `status` | CharField(16), choices | `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`. Default `draft` |
| `owner` | FK `User` | FR-003 |
| `editors` | M2M `User` | FR-004 |
| `publish_at` | DateTimeField, null | UTC instant. Set only while `scheduled` |
| `publish_timezone` | CharField(64), null | IANA zone the user picked, for display, e.g. `Europe/Oslo` |
| `submitted_by` / `submitted_at` | FK `User` null / DateTime null | Activity and review |
| `approved_by` / `approved_at` | FK `User` null / DateTime null | FR-021, FR-022 |
| `published_at` | DateTimeField, null | Set on publish, FR-028 |
| `archived_at` | DateTimeField, null | FR-012 |
| `audiences` | M2M `Audience` | Release-level targeting, FR-060 |
| `sections` | Reverse of `ReleaseSection` | |

Indexes: `(workspace, status)`, `(workspace, target_date)`, `(workspace, status, publish_at)` for the publish worker.
Constraint: `UniqueConstraint(fields=["workspace", "version_slug"], condition=Q(deleted_at__isnull=True))`.
Derived property: `is_patch_release = version_patch is not None and version_patch > 0` (FR-023).

Sorting for FR-010: `(version_major, version_minor, version_patch)` with nulls last, then `target_date`. Unparsed versions sort after parsed ones by target date (Edge Cases).

### `ReleaseSection`

| Field | Type | Constraints |
|-------|------|-------------|
| `release` | FK `Release`, related `sections` | |
| `key` | SlugField(40) | `new`, `improved`, `fixed`, `other`, or custom |
| `display_name` | CharField(120) | |
| `intro` | TextField, blank | Free-text intro, FR-018 |
| `sort_order` | PositiveIntegerField | FR-018 |
| `audiences` | M2M `Audience` | Section-level targeting, FR-060 |

Constraint: `UniqueConstraint(fields=["release", "key"])`.

### `ReleaseItem`

| Field | Type | Constraints / Notes |
|-------|------|---------------------|
| `workspace` | FK `Workspace` | Base model |
| `release` | FK `Release`, related `items` | |
| `issue` | FK `Issue` | One work item can be in many releases, FR-008 |
| `section` | FK `ReleaseSection`, null, SET_NULL | Null means "unassigned"; render as the `Other` section |
| `sort_order` | PositiveIntegerField | FR-018 |
| `added_by` | FK `User` | Activity, FR-065 |
| `audiences` | M2M `Audience` | Item-level targeting, FR-060 |
| `is_unavailable` | Boolean, default `False` | Set when the work item is deleted or its project archived (Edge Cases). Excluded from public notes |

Constraint: `UniqueConstraint(fields=["release", "issue"], condition=Q(deleted_at__isnull=True))` for duplicate paste (Edge Cases).

### `ReleaseActivity`

Per-release history, FR-065.

| Field | Type | Notes |
|-------|------|-------|
| `release` | FK `Release`, related `activities` | |
| `actor` | FK `User`, null | Null only for system actions (scheduler publish) |
| `verb` | CharField(40) | `created`, `item_added`, `item_removed`, `note_edited`, `submitted`, `approved`, `sent_back`, `scheduled`, `unscheduled`, `published`, `renamed`, `version_changed`, `audiences_changed`, `archived`, `section_changed`, `ownership_transferred`, `editors_changed` |
| `payload` | JSONField, default dict | Comment, identifier, old/new values |
| `via_api_key` | Boolean, default `False` | CI calls (US10) |
| `created_at` | DateTimeField, auto | |

Index: `(release, created_at)`.

### `ReleasePublication`

One row per published version. This row is the idempotency key for fan-out (R-07).

| Field | Type | Constraints / Notes |
|-------|------|---------------------|
| `release` | FK `Release`, related `publications` | |
| `version_number` | PositiveIntegerField | Starts at 1 and increases on each publish |
| `snapshot` | JSONField | Frozen public content: sections, items with copied image URLs, notes (FR-029). Targeted content kept inside, filtered per surface at read time |
| `published_at` | DateTimeField | FR-028 |
| `published_by` | FK `User`, null | Null for the scheduler |
| `page_cache_bumped_at` | DateTimeField, null | Set once after cache version bump |
| `emails_started_at` | DateTimeField, null | Set atomically before batches are queued. Prevents double fan-out |
| `webhook_sent_at` | DateTimeField, null | Set atomically before `release.published` is queued |

Constraint: `UniqueConstraint(fields=["release", "version_number"])`.

### `ReleasePublishLog`

| Field | Type | Notes |
|-------|------|-------|
| `publication` | FK `ReleasePublication`, related `logs` | |
| `step` | CharField(40) | `image_copy`, `snapshot`, `email_batch`, `webhook`, `cache` |
| `level` | CharField(10) | `info`, `warning`, `error` |
| `message` | TextField | |
| `source_url` | URLField(2048), blank | For image copies, FR-035 |
| `http_status` | PositiveSmallIntegerField, null | |
| `response_preview` | CharField(200), blank | First 200 bytes of the response body, decoded with `errors="replace"`, FR-035 |
| `created_at` | DateTimeField, auto | |

Visibility: owner, editors and workspace admins only (FR-036).

### `Subscriber`

| Field | Type | Constraints / Notes |
|-------|------|---------------------|
| `workspace` | FK `Workspace` | |
| `email` | EmailField, lowercased on save | |
| `confirmed_at` | DateTimeField, null | Active when set and not unsubscribed, FR-046 |
| `confirm_token_hash` | CharField(64), null | SHA-256 of the confirmation token, R-14 |
| `confirm_expires_at` | DateTimeField, null | `created + 48h`, FR-046 |
| `unsubscribe_token_hash` | CharField(64) | SHA-256 of the per-subscriber unsubscribe token, FR-048 |
| `unsubscribed_at` | DateTimeField, null | |

Constraint: `UniqueConstraint(fields=["workspace", "email"], condition=Q(deleted_at__isnull=True))`.
Deletion on request (Assumptions) is a hard delete via an admin action.

### `ReleaseReaction`

| Field | Type | Constraints / Notes |
|-------|------|---------------------|
| `workspace` | FK `Workspace` | |
| `release` | FK `Release` | The changelog "entry" is a release |
| `reader_external_id` | CharField(255) | `sub` from identity token, R-12 |
| `emoji` | CharField(32) | One emoji code, validated against an allow-list |
| `created_at` / `updated_at` | DateTimeField | |

Constraint: `UniqueConstraint(fields=["release", "reader_external_id"])`. A new reaction updates the row (FR-056).

### `ReleaseFeedback`

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK `Workspace` | |
| `release` | FK `Release` | FR-057 |
| `entry_id` | CharField(64) | Stable id of the section or item the reader commented on |
| `intake_issue` | FK `IntakeIssue`, OneToOne | Created with the feedback |
| `reader_external_id` | CharField(255) | |
| `reader_email` | EmailField | Requester email, FR-057 |
| `reader_name` | CharField(255) | Requester name, FR-057 |
| `created_at` | DateTimeField, auto | |

### `ReleaseImageAsset` (link table)

Maps a copied image to the publication that referenced it, so storage can be audited and cleaned up.

| Field | Type | Notes |
|-------|------|-------|
| `publication` | FK `ReleasePublication` | |
| `source_url` | URLField(2048) | Original link |
| `file_asset` | FK `FileAsset`, null | Set on success |
| `content_type` | CharField(32) | Detected from content, FR-033 |
| `size_bytes` | PositiveIntegerField | |

---

## Relationships (summary)

```
Workspace 1—1 ChangelogSettings
Workspace 1—* Audience
Workspace 1—* Release 1—* ReleaseSection *—* Audience
Release 1—* ReleaseItem *—1 Issue ; ReleaseItem *—* Audience ; ReleaseItem ?—1 ReleaseSection
Release *—* User (editors) ; Release *—1 User (owner)
Release 1—* ReleaseActivity
Release 1—* ReleasePublication 1—* ReleasePublishLog ; ReleasePublication 1—* ReleaseImageAsset
Workspace 1—* Subscriber
Release 1—* ReleaseReaction
Release 1—* ReleaseFeedback 1—1 IntakeIssue
```

## State transitions for `Release.status`

```
draft ──submit──▶ in_review ──approve──▶ approved ──schedule──▶ scheduled
  │                  │  ▲                  │  ▲                   │
  │                  └──send back (draft)  │  └──unschedule───────┤ (approved, or draft for patch)
  │                                        │                      │
  ├──publish (patch, or no approval)──▶ published ◀──due time / publish now
  │                                        │
  └────────────── archive (any state) ──────▶ archived
```

Rules (research R-06):
- `submit` only from `draft`, only for major or minor releases when `require_approval` is on.
- `approve` only from `in_review`, only by an approver who is not the owner (FR-022).
- `send back` from `in_review` to `draft`, requires a comment, visible to editors (US3 AS3).
- `schedule` from `draft` (patch, or approval off) or `approved`, requires `publish_at` and tz.
- `unschedule` from `scheduled` to `approved`, or to `draft` for a patch release (FR-027).
- `publish` from `draft` (patch or approval off), `approved` or `scheduled`.
- `archive` from any state, owner or admin only, cancels the schedule (Edge Cases).
- Edits to name, version, notes, sections, items and audiences are allowed in `approved` and `scheduled` without changing status (FR-025), each recorded in `ReleaseActivity`.

## Validation rules (from the spec)

| Rule | Where enforced |
|------|----------------|
| Name required, version ≤40 characters (FR-001) | Serializer |
| Version parse to `MAJOR.MINOR.PATCH` with optional `v` (FR-002) | `plane/utils/release/version.py` |
| Note ≤2,000 characters of plain text (FR-013) | Service layer and serializer |
| Paste ≤500 values, checked before lookup (Edge Cases) | Resolver |
| Paste duplicates added once (Edge Cases) | Resolver |
| `widget_key` format `pcw_` + 32 hex (FR-050) | Model `clean()` and generator |
| Identity token `exp` ≤24 h from `iat` (Edge Cases) | Token verifier |
| Confirmation link ≤48 h (FR-046) | Subscriber service |
| Image ≤10 MB, ≤30 s, ≤5 redirects, recognised raster type (FR-033) | Image copy task |
| Batches ≤500 subscribers per job (FR-049) | Fan-out |
| Scheduled time is UTC instant, tz stored (Edge Cases) | Schedule service |
| Accent color `#RRGGBB` | ChangelogSettings serializer |
