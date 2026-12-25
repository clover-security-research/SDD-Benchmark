# Data Model: Releases & Public Changelog

All new models extend the repo's `BaseModel`/`WorkspaceBaseModel` (UUID pk, audit fields, soft delete via `deleted_at`). Table names are `snake_case` plurals. Constraints that depend on soft delete use `condition=Q(deleted_at__isnull=True)` like existing models. Migrations are generated with `makemigrations`; no backfill.

## Existing table change

**Issue** (`issues`): `release_note_html` TextField default `""`; `release_note_stripped` TextField default `""` (for search; maintained on save). Validation: ≤ 2,000 characters of text; sanitised HTML.

## Release (`releases`)
| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| name | Char(255) | |
| version | Char(40) | free text |
| version_slug | Char(60) | slugified version, unique per workspace (conditional) |
| version_major/minor/patch | PositiveInteger null | null when version unparsed (`v` prefix accepted) |
| target_date | Date null | |
| status | Char | `draft, in_review, approved, scheduled, published, archived` |
| owner | FK User | falls back to admins if deactivated (derived at check time) |
| requires_review | Bool | frozen at submit (research R3) |
| submitted_at, approved_at, approved_by, send_back_comment | | review data |
| scheduled_at (UTC), schedule_timezone | | |
| published_at, announced_at, archived_at | DateTime null | `announced_at` guards single email/webhook |
| audience_keys | ArrayField(Char) | release-level targeting |
| snapshot_version | Integer | bumps on re-render |

Indexes: `(workspace, status)`, `(workspace, version_major, version_minor, version_patch, target_date)`, partial on `(status, scheduled_at)` where `status='scheduled'`.
Unique: `(workspace, version_slug)` where not deleted.

**State transitions**
```
draft ──submit──▶ in_review ──approve──▶ approved ──schedule──▶ scheduled ──(time)──▶ published
  ▲                 │ send back              │ publish now ─────────────────────────────▲
  └─────────────────┘                        └──────────────────────────────────────────┘
draft ──publish/schedule (patch, requires_review=false or approval off)──▶ published/scheduled
scheduled ──unschedule──▶ approved (draft if patch)
any ──archive──▶ archived (owner/admin); published ──archive──▶ archived removes snapshot from public reads
```

## ReleaseEditor (`release_editors`)
`release` FK, `user` FK; unique `(release, user)`. Editing rights are re-checked live against workspace role.

## ReleaseSection (`release_sections`)
`release` FK, `key` (e.g. `new`, custom), `title`, `intro_html`, `sort_order` (float, like repo ordering), `audience_keys` ArrayField.

## ReleaseItem (`release_items`)
`release` FK, `issue` FK, `section` FK null (null → derived from label map at read), `sort_order`, `audience_keys`, `added_by`. Unique `(release, issue)`; the same issue may be in many releases. On issue/project delete or archive the row is soft-deleted and a `ReleaseActivity` entry written.
Derived (not stored): "Draft from work item" text = title + first paragraph of description when `issue.release_note_html` is empty; `unreviewed` flag for FR-017.

## ReleaseActivity (`release_activities`)
`release`, `actor` FK null, `verb` (created, item_added, item_removed, note_edited, submitted, approved, sent_back, scheduled, unscheduled, published, renamed, re_versioned, archived), `field`, `old_value`, `new_value`, `identifiers` JSON list (for item add/remove), `created_at`. Append-only.

## ReleaseSnapshot (`release_snapshots`)
One current row per release (`release` OneToOne): `content` JSON (see below), `rendered_at`, `version` integer, `is_public` bool derived (`status=published`). Public reads join on `release.status='published'` and `is_public`.
```json
{ "name": "...", "version": "3.8.0", "version_slug": "3-8-0", "published_at": "...",
  "audience_keys": [], "sections": [{ "title": "New", "intro_html": "...", "audience_keys": [],
    "entries": [{ "id": "uuid", "html": "<sanitised>", "audience_keys": [] }] }] }
```

## ReleaseImage (`release_images`)
`workspace`, `source_url_hash` (sha256), `source_url` (Text), `file_asset` FK FileAsset, `content_type`, `size`. Unique `(workspace, source_url_hash)`. New `FileAsset.EntityTypeContext.RELEASE_IMAGE` value.

## ReleasePublishLog (`release_publish_logs`)
`release`, `kind` (`image_copy`, `email`, `webhook`, `render`), `target` (Text, URL), `status_code` null, `reason` (enum string, never remote content), `created_at`.

## ChangelogSettings (`changelog_settings`) — one per workspace
`workspace` OneToOne, `is_enabled`, `title`, `logo_asset` FK null, `accent_color` (validated hex), `back_to_product_url` (http/https), `widget_key` (unique, indexed), `widget_signing_secret`, `require_approval` default true, `approvers` M2M User (through table), `section_map` JSON default `{"feature":"New","improvement":"Improved","bug":"Fixed"}` (label name → section title), `feedback_project` FK null, `internal_image_hosts` JSON list, `content_version` Integer (cache version, also in Redis).

## ChangelogAudience (`changelog_audiences`)
`workspace`, `key` (slug, ≤ 64), `name`. Unique `(workspace, key)` where not deleted. Deleting does **not** strip keys from content; unknown keys are treated as targeted-and-hidden on public surfaces (FR-050).

## ChangelogSubscriber (`changelog_subscribers`)
`workspace`, `email` (lower-cased), `status` (`pending, confirmed, unsubscribed`), `confirm_token_hash`, `confirm_expires_at`, `confirmed_at`, `unsubscribed_at`, `unsubscribe_token` (random). Unique `(workspace, email)`; one outstanding confirmation per row.

## ReleaseEmailDelivery (`release_email_deliveries`)
`release`, `subscriber`, `sent_at`. Unique `(release, subscriber)` → exactly-once.

## ReleaseReaction (`release_reactions`)
`release`, `entry_id` (UUID of snapshot entry), `emoji` (short validated), `reader_kind` (`user_id` | `browser`), `reader_id` (Char(255)). Unique `(release, entry_id, reader_kind, reader_id)`; change replaces.

## ReleaseMetricDaily (`release_metrics_daily`)
`workspace`, `date`, `metric`, `value`; unique `(workspace, date, metric)`.

## Validation summary
- Version ≤ 40 chars; slug unique; parsed per `^v?(\d+)\.(\d+)\.(\d+)$`.
- Paste ≤ 500 entries, atomic.
- Release note ≤ 2,000 text chars.
- Schedule must be in the future; empty release cannot publish.
- Items removable only when status ≠ published/archived.
- Audience keys: lowercase slug; unknown keys ignored in tokens.
