# Data Model: Releases & Public Changelog

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new models live in the Django `db` app (`apps/api/plane/db/models/release.py` and `changelog.py`), extend the existing `BaseModel` (UUID primary key, `created_at`, `updated_at`, `created_by`, `updated_by`, soft-delete `deleted_at`) and carry a `workspace` foreign key. Unique constraints follow the repository's pattern of a partial unique constraint `WHERE deleted_at IS NULL`. Migrations are generated with `makemigrations`; this document describes fields and rules, not migration code.

## Overview

```text
Workspace 1─1 ChangelogSettings 1─* ChangelogApprover
          │                      1─* ChangelogAudience
          │                      1─* ChangelogSettingsActivity
          │                      1─* ChangelogSubscriber 1─* ChangelogEmailDelivery *─1 Release
          │
          1─* Release 1─* ReleaseOwnerHistory
                      1─* ReleaseEditor
                      1─* ReleaseSection 1─* ReleaseItem *─1 Issue (+ release_note_* columns)
                      1─1 ReleaseSnapshot
                      1─* ReleaseImage ─? FileAsset
                      1─* ReleaseActivity
                      1─* ChangelogReaction
          1─* ChangelogReaderState
          1─* ChangelogMetricDaily
```

## Changes to existing models

### Issue (`issues`)

| Field | Type | Notes |
|---|---|---|
| `release_note_html` | text, default `""` | Sanitised with `validate_html_content` on write |
| `release_note_stripped` | text, default `""` | Plain text; **≤ 2,000 characters** (FR-013) |
| `release_note_updated_at` | datetime, null | Set whenever the note changes |

Written by the issue serializers (people who can edit the work item) and by the release-editor note endpoint (owners/editors of a release containing the item — these three columns only). Every change creates an `IssueActivity` row with `field = "release_note"`.

### Webhook (`webhooks`)

| Field | Type | Notes |
|---|---|---|
| `release` | boolean, default `false` | Subscribes the webhook to `release.published` |

### FileAsset (`file_assets`)

No schema change. New `EntityTypeContext` values:

| Value | Meaning | `entity_identifier` / FK | Who can fetch |
|---|---|---|---|
| `ISSUE_RELEASE_NOTE` | Image uploaded into a work item's Release note | `issue` | People with access to the work item; release viewers through the release-scoped asset endpoint while the item is in the release |
| `RELEASE_NOTE_IMAGE` | Image uploaded in the release editor (notes edited there, intros) | release id | Release viewers |
| `RELEASE_PUBLISHED_IMAGE` | Plane-hosted copy made for a published snapshot | release id | Public endpoint, only while the release is published and the image is in the current snapshot |
| `CHANGELOG_LOGO` | Changelog branding logo | workspace | Public endpoint while the changelog is on |

None of these is added to the `StaticFileAssetEndpoint` allow-list.

### Instance configuration (`InstanceConfiguration` rows, no schema change)

| Key | Category | Default | Notes |
|---|---|---|---|
| `ENABLE_RELEASES` | `RELEASES` | `"1"` | Installation switch (FR-067) |
| `RELEASE_IMAGE_INTERNAL_HOSTS` | `RELEASES` | `""` | Comma-separated hostnames/CIDRs (FR-061); honoured only when `IS_SELF_MANAGED` |

## New models

### Release (`releases`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `name` | char(255) | Plain text, required |
| `version` | char(40) | Free text (FR-001) |
| `version_major`, `version_minor`, `version_patch` | integer, null | Set on save when `version` matches `^v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$` with each part ≤ 9 digits; otherwise all null (FR-002) |
| `target_date` | date, null | |
| `status` | char(20) | `draft` · `in_review` · `approved` · `scheduled` · `published` · `archived`; default `draft`; changed only by `utils/release/workflow.py` |
| `owner` | FK User | |
| `intro_html` | text, default `""` | Working copy of the release intro |
| `audiences` | M2M ChangelogAudience | Release-level targeting; empty = public |
| `submitted_by`, `submitted_at` | FK User null, datetime null | Current review round |
| `approved_by`, `approved_at` | FK User null, datetime null | Cleared when approval is lost |
| `approved_content_digest` | char(64), null | What the approver saw |
| `review_comment` | text, default `""` | Last send-back comment |
| `publish_at` | datetime (UTC), null | Scheduled or actual publish instant |
| `publish_timezone` | char(64), null | IANA zone chosen when scheduling |
| `scheduled_by` | FK User null | |
| `scheduled_under_patch_exemption` | boolean, default `false` | |
| `published_at` | datetime, null | First publication; never changes |
| `published_by` | FK User null | The scheduler, for automatic publication |
| `published_under_patch_exemption` | boolean, default `false` | FR-026 |
| `public_slug` | char(120), null | Allocated at first publication; immutable |
| `update_review` | char(20), default `none` | For published releases: `none` · `required` · `in_review` · `approved` (FR-028) |
| `update_requested_by` | FK User null | Excluded from approving the update |
| `assembled_by_paste` | boolean, default `false` | Measure (FR-070) |
| `archived_at`, `archived_by` | datetime null, FK User null | |

**Derived**: `is_patch = version_patch is not None and version_patch > 0`.

**Constraints / indexes**: unique `(workspace, public_slug)` where `public_slug` is not null; index `(workspace, status, publish_at)` for the publisher and public queries; index `(workspace, version_major, version_minor, version_patch, target_date)` for the list order (parsed versions first, descending; then target date).

**Validation**: `name` non-empty; `version` ≤ 40 characters; no hard delete (archive only).

### ReleaseOwnerHistory (`release_owner_history`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `user` | FK User | |
| `since` | datetime | |

Appended at creation and on every transfer or admin reassignment; rows are never removed. Anyone listed here can never approve the release (FR-023).

### ReleaseEditor (`release_editors`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `user` | FK User | Must be an active workspace Member/Admin when invited |
| `added_by` | FK User | |

Unique `(release, user)`. The row grants nothing while the user is not an active Member/Admin (roles are resolved live).

### ReleaseSection (`release_sections`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `key` | char(60) | Stable key, e.g. `new`, `improved`, `fixed`, `other`, or generated for custom sections |
| `title` | char(120) | Plain text |
| `intro_html` | text, default `""` | |
| `sort_order` | float | |
| `audiences` | M2M ChangelogAudience | Empty = not targeted at this level |

Unique `(release, key)`. Sections are created from the workspace section map when the first item mapped to them is added; `other` always exists.

### ReleaseItem (`release_items`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `issue` | FK Issue | A work item may appear in many releases (FR-009) |
| `entry_id` | UUID, unique | Opaque public id of the note; not derived from the work item |
| `section` | FK ReleaseSection | Initial value from the section map applied to the item's labels |
| `section_assigned_manually` | boolean, default `false` | Stops later label changes from moving it |
| `sort_order` | float | |
| `added_by` | FK User | Kept even if this person later loses project access |
| `added_via` | char(20) | `picker` · `paste` · `api` |
| `audiences` | M2M ChangelogAudience | Item-level targeting |
| `accepted_draft_html` | text, null | Frozen draft text once accepted (FR-016) |
| `draft_accepted_by`, `draft_accepted_at` | FK User null, datetime null | |
| `pinned_note_html` | text, null | The note as frozen for an approved/scheduled/published release (FR-029) |
| `pinned_at` | datetime, null | |
| `ignored_note_digest` | char(64), null | Digest of a work-item note change the team chose to ignore |

Unique `(release, issue)`.

**Derived (never stored)**:

- `effective_note` = `pinned_note_html` → non-empty `issue.release_note_html` → `accepted_draft_html` → generated draft.
- `note_source` = `written` · `accepted_draft` · `draft_from_work_item`.
- `pending_update` = pinned **and** digest(`issue.release_note_html`) ≠ digest(`pinned_note_html`) **and** ≠ `ignored_note_digest`.

**Rules**: items can be added only from `viewable_issues(actor)`; added or removed only while the release is not `published`/`archived`; adding to an approved/scheduled release is a scope change.

### ReleaseSnapshot (`release_snapshots`)

| Field | Type | Notes |
|---|---|---|
| `release` | one-to-one Release | |
| `revision` | integer | Incremented on each refresh |
| `content` | JSON | See below |
| `content_digest` | char(64) | |
| `stats` | JSON | `items_total`, `items_written`, `items_accepted_draft`, `draft_to_publish_seconds`, `assembled_by_paste` |
| `built_at`, `built_by` | datetime, FK User null | |

`content` shape (customer-safe values only — FR-020):

```text
{
  "name", "version", "published_at",
  "audiences": [audience_id…],            # release level; [] = public
  "intro_html",
  "sections": [
    { "key", "title", "intro_html", "audiences": [...],
      "entries": [ { "entry_id", "html", "title", "audiences": [...], "image_ids": [...] } ] }
  ]
}
```

Audience **ids** are stored, not keys, so renaming an audience keeps targeting and deleting one leaves an id that matches nobody (content stays hidden — FR-056). Projections:

- *anonymous*: nothing if the release is targeted; otherwise sections and entries with no audiences at any level; empty sections dropped.
- *reader with audience set A*: a unit is included when, at every level that is targeted, the level's set intersects A.

### ReleaseImage (`release_images`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `source_kind` | char(20) | `external` · `release_asset` · `issue_note_asset` |
| `source_ref` | text | URL or asset id as it appears in the note |
| `source_digest` | char(64) | Lookup key; unique with `release` |
| `status` | char(20) | `pending` · `copied` · `failed` |
| `failure_reason` | char(30), null | `not_allowed` · `not_found_or_refused` · `not_an_image` · `too_large` · `timed_out` |
| `asset` | FK FileAsset, null | The Plane-hosted copy (`RELEASE_PUBLISHED_IMAGE`) |
| `content_type` | char(40), null | Verified type |
| `size` | integer, null | |
| `in_snapshot` | boolean, default `false` | Referenced by the current snapshot |
| `targeted_only` | boolean, default `false` | Referenced only by targeted content → needs a signed address |
| `attempted_at` | datetime, null | |

This table **is** the publish log (FR-062). It never holds response bytes, headers or redirect targets.

### ReleaseActivity (`release_activities`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `actor` | FK User, null | Null for the scheduler |
| `verb` | char(40) | See [contracts/events.md](./contracts/events.md#release-activity-verbs) |
| `field` | char(60), null | |
| `old_value`, `new_value` | text, null | |
| `issue_identifier` | char(40), null | e.g. `BILL-97`; text so it survives deletion |
| `comment` | text, default `""` | Send-back comment, reasons |
| `epoch` | float | Ordering |

Append-only. Visible to release viewers (FR-069).

### ChangelogSettings (`changelog_settings`)

One per workspace, created lazily with defaults.

| Field | Type | Default / notes |
|---|---|---|
| `workspace` | one-to-one Workspace | |
| `is_enabled` | boolean | `false` — the public changelog switch (FR-036) |
| `is_feature_enabled` | boolean | Per-workspace `releases` switch; only consulted when not self-managed (FR-067) |
| `title` | char(120) | Workspace name |
| `logo_asset` | FK FileAsset, null | `CHANGELOG_LOGO` |
| `accent_color` | char(7) | `#RRGGBB` validated |
| `back_link_url` | char(1024), null | `http`/`https` only |
| `section_map` | JSON | `[{"label": "feature", "key": "new", "title": "New"}, {"label": "improvement", …"Improved"}, {"label": "bug", …"Fixed"}]`; label match is case-insensitive |
| `require_approval` | boolean | `true` (FR-021) |
| `patch_skips_approval` | boolean | `true` (FR-025) |
| `feedback_project` | FK Project, null | Same workspace, Intake enabled |
| `widget_key` | char(64), null, unique | `plane_cl_pub_…`; generated on first enable |
| `identity_secret_encrypted` | text, null | Encrypted with `plane.license.utils.encryption` |
| `credentials_rotated_at` | datetime, null | |
| `cache_generation` | bigint | `0`; incremented on every change that affects public output |

### ChangelogApprover (`changelog_approvers`)

`workspace`, `user`, `added_by`; unique `(workspace, user)`. Counts only while the user is an active Member/Admin. Workspace admins are approvers without a row.

### ChangelogAudience (`changelog_audiences`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `key` | char(60) | Lower-case `[a-z0-9_-]`; unique in the workspace; what identity tokens carry |
| `name` | char(120) | Display name |

Soft-deleted on removal. Content targeted only to deleted audiences stays hidden because matching is by id.

### ChangelogSettingsActivity (`changelog_settings_activities`)

`workspace`, `actor`, `field`, `old_value`, `new_value`, `created_at`. Credential rotations store the field name only (FR-066).

### ChangelogSubscriber (`changelog_subscribers`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `email` | char(255) | Lower-cased; unique `(workspace, email)` |
| `status` | char(20) | `pending` · `confirmed` · `unsubscribed` |
| `confirm_token_hash` | char(64), null | SHA-256; cleared on use |
| `confirm_expires_at` | datetime, null | 48 h after issue |
| `confirm_sent_at` | datetime, null | Resend limit |
| `confirmed_at`, `unsubscribed_at` | datetime, null | |
| `unsubscribe_token_hash` | char(64) | |

Transitions: *(none)* → `pending` → `confirmed` → `unsubscribed` → `pending` (re-subscribe confirms again). Visible to workspace admins only.

### ChangelogEmailDelivery (`changelog_email_deliveries`)

`release`, `subscriber`, `status` (`pending` · `sending` · `sent` · `failed`), `open_token_hash`, `opened_at`, `sent_at`. Unique `(release, subscriber)` — the exactly-one-email guarantee (FR-045). Rows are created inside the publish transaction.

### ChangelogReaction (`changelog_reactions`)

`workspace`, `release`, `entry_id`, `reader_key` (char 64), `is_identified` (boolean), `emoji` (char 16, allow-listed). Unique `(release, entry_id, reader_key)`; a new reaction replaces the old one (FR-051). No name, email or address is stored.

### ChangelogReaderState (`changelog_reader_states`)

`workspace`, `reader_key`, `last_seen_at`. Unique `(workspace, reader_key)`. Identified readers only; the unread count is the number of visible entries published after `last_seen_at`.

### ChangelogMetricDaily (`changelog_metric_daily`)

`workspace`, `release` (null for workspace-level), `metric` (`page_view` · `release_view` · `feed_fetch` · `widget_load` · `widget_open` · `email_open` · `reaction` · `feedback`), `day`, `count`. Unique `(workspace, release, metric, day)`.

## State transitions

Performed only by `utils/release/workflow.py`, with the release row locked, and each writes a `ReleaseActivity` row. "Eligible" = the changelog is on, the feature is on, the release has at least one item or non-empty intro (FR-035), and either approval is not required, or it is approved, or it is a patch release and `patch_skips_approval` is on.

| From | Action | Who | To | Effects |
|---|---|---|---|---|
| — | create | Member, Admin | `draft` | Creator becomes owner; owner-history row |
| `draft` | submit | owner, editor | `in_review` | Unaccepted drafts need confirmation; sets `submitted_by` |
| `in_review` | approve | eligible approver (not owner, never owner, not submitter); digest must match | `approved` | Pins notes; stores digest; starts image staging |
| `in_review` | send back (comment required) | approver | `draft` | Stores comment |
| `in_review` | withdraw | owner, editor | `draft` | |
| `approved` | publish now | owner, editor | `published` | Snapshot, slug, email rows, event |
| `approved` | schedule (future instant) | owner, editor | `scheduled` | |
| `draft` | publish now / schedule, when eligible without approval | owner, editor | `published` / `scheduled` | Pins notes; records patch exemption when that is the reason; unaccepted drafts need confirmation |
| `scheduled` | unschedule | owner, editor | `approved` if `approved_at` is set, else `draft` | Clears `publish_at` |
| `scheduled` | time reached | scheduler task | `published` | Re-checks eligibility; if no longer eligible → `draft` + notification; if changelog is off → stays `scheduled` + one notification |
| `approved`, `scheduled` (approval was needed) | scope change (add item, widen targeting) | owner, editor, admin | `draft` | Clears approval, schedule and pins |
| `draft`, `scheduled` (unapproved, exempt) | version becomes non-patch | owner, editor, admin | `draft` | Clears schedule and exemption flag |
| `approved`, `scheduled` | wording edit | owner, editor, admin | unchanged | Recorded with old/new value |
| `published` | edit name/version | owner, editor, admin (version → non-patch after exemption: eligible approver only) | `published` | Snapshot header refreshed; no email/event |
| `published` | edit content | owner, editor, admin | `published` | Working copy only; widening sets `update_review = required` |
| `published` | request update review / approve update | owner, editor / eligible approver (not `update_requested_by`) | `published` | `update_review`: `required` → `in_review` → `approved` |
| `published` | update (refresh) | owner, editor; refused while `update_review` is `required`/`in_review` | `published` | New snapshot revision; image step; `update_review = none`; no email/event |
| any except `archived` | archive | owner, workspace admin | `archived` | Leaves every public surface; terminal |
| any | transfer / reassign owner | owner / workspace admin | unchanged | Owner-history row |

## Validation rules by requirement

| Requirement | Rule | Enforced in |
|---|---|---|
| FR-001 | version ≤ 40 chars; status enum | model + serializer |
| FR-006 | ≤ 500 pasted entries | `items.py`, before any lookup |
| FR-007 | items only from `viewable_issues(actor)`; one `unresolved` list | `items.py` |
| FR-013 | stripped note ≤ 2,000 chars | issue serializers + note endpoint |
| FR-016 | unaccepted drafts need confirmation | `workflow.py` |
| FR-023 | approver exclusions | `roles.py` + `workflow.py` |
| FR-030 | schedule instant in the future and equal to the confirmed instant | `schedule.py` |
| FR-035 | changelog on; not empty | `workflow.py` |
| FR-036 | `accent_color` `#RRGGBB`; `back_link_url` http(s) | settings serializer |
| FR-049/050 | token signature, `exp`, `iat`, lifetime ≤ 24 h | `identity.py` |
| FR-053 | feedback text plain, ≤ 2,000 chars; identity from token | `feedback.py` |
| FR-055 | audience key unique, `[a-z0-9_-]` | model + serializer |
| FR-058–060 | redirects ≤ 5, size ≤ limit, 30 s, verified image type | `images.py` |
| FR-061 | internal hosts: no loopback / link-local / metadata / unspecified / multicast, at save and at resolve | instance-admin serializer + `ip_address.py` |
