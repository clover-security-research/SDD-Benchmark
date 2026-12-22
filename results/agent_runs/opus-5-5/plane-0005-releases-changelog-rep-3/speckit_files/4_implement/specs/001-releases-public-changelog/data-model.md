# Data Model: Releases & Public Changelog

**Feature**: `001-releases-public-changelog` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

## Conventions

All models live in `apps/api/plane/db/models/release.py` (release-side) and `apps/api/plane/db/models/changelog.py` (workspace changelog side). They are exported from `plane/db/models/__init__.py` and shipped in one `db` migration.

- Unless noted, models extend `BaseModel`, which provides a UUID `id`, `created_at`/`updated_at`, `created_by`/`updated_by`, and soft delete through `deleted_at`.
- Uniqueness follows the repository pattern:
  - `unique_together` includes `deleted_at`.
  - A partial `UniqueConstraint(..., condition=Q(deleted_at__isnull=True))` is named `<table>_unique_<fields>_when_deleted_at_null`.
- "WS" means a FK to `db.Workspace` with `on_delete=CASCADE`.

---

## Release (`releases`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | WS |
| name | CharField(255) | required, trimmed |
| version | CharField(40) | free text, required, max 40 (FR-001) |
| version_major / version_minor / version_patch | PositiveIntegerField null | set by `parse_version`; all null when unparsed (FR-002) |
| slug | CharField(64) | from version, unique per workspace (R4) |
| status | CharField(16) choices | `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`; default `draft` |
| owner | FK User, PROTECT→SET by reassignment | creator by default (FR-001) |
| target_date | DateField null | planning only |
| approved_by / approved_at | FK User null / DateTime null | cleared when the release returns to draft |
| skipped_review | Boolean default False | patch published/scheduled from draft (FR-019) |
| publish_at | DateTime null (UTC, seconds=0) | when scheduled |
| publish_timezone | CharField(64) null | IANA name, for display |
| schedule_token | UUID null | rotated on schedule/unschedule; publish task must match it (R8) |
| publish_requested_at | DateTime null | "publish now" pending marker |
| published_at | DateTime null | first publish instant; never changes afterwards |
| archived_at | DateTime null | |
| snapshot_version | PositiveIntegerField default 0 | |
| current_snapshot | FK ReleaseSnapshot null, SET_NULL | live public content |

- **Derived**: `is_patch = version_patch is not None and version_patch > 0`.
- **Indexes**:
  - `(workspace, status)`
  - `(workspace, -version_major, -version_minor, -version_patch, -target_date)`
  - `(status, publish_at)` for the due sweep
- **Constraints**:
  - Unique `(workspace, slug)` when `deleted_at` is null.
  - `CheckConstraint`: `status='scheduled' ⇒ publish_at IS NOT NULL`.
  - `CheckConstraint`: `status='published' ⇒ published_at IS NOT NULL`.

### State transitions (enforced only in `plane/utils/releases/transitions.py`)

```text
           submit (owner/editor)            approve (eligible approver ≠ owner/editor)
 draft ───────────────────────▶ in_review ─────────────────────────────▶ approved
   ▲   ◀─────────────────────────   │                                      │  │
   │     send_back (approver,       │                                      │  │ publish_now (owner/editor)
   │     comment required)          │                                      │  ▼
   │                                                    schedule ──────▶ scheduled ──(worker at publish_at)──▶ published ──archive──▶ archived
   │◀──── auto: item_added / visibility_widened / became_patch (from approved|scheduled) ──┘      ▲
   │◀──── unschedule (if skipped_review) ────────── scheduled ── unschedule ──▶ approved          │
   └── publish_now / schedule directly from draft ONLY IF (not require_approval) OR (is_patch AND patch_skip_review) ──┘
```

| Action | From | To | Who | Extra rules |
|---|---|---|---|---|
| submit | draft | in_review | owner, editor | release has ≥1 item |
| approve | in_review | approved | Admin or listed approver; not owner/editor | approve dialog lists remaining draft notes |
| send_back | in_review | draft | approver | `comment` required (1..2000) |
| schedule | approved (or draft if allowed) | scheduled | owner, editor | `publish_at > now`; rotates `schedule_token`; sets `skipped_review` when from draft |
| unschedule | scheduled | approved, or draft if `skipped_review` | owner, editor | rotates `schedule_token` |
| publish_now | approved (or draft if allowed) | published (async) | owner, editor | ≥1 item and ≥1 non-empty note (written or draft); sets `publish_requested_at` |
| mark_published | scheduled / publish requested | published | worker | exactly-once (R8) |
| archive | published (also draft/approved, to discard) | archived | owner, workspace Admin | bumps cache generation |
| auto_return_to_draft | approved, scheduled | draft | system | reason recorded |

- "Allowed from draft" means `not settings.require_approval`, or (`is_patch` and `settings.patch_skip_review`).
- Item removal is refused when the status is `published`.
- When `require_approval` is off, `submit` and `approve` remain available but are optional.

## ReleaseEditor (`release_editors`)

| Field | Type | Notes |
|---|---|---|
| release | FK Release CASCADE | |
| member | FK User CASCADE | must be an active workspace Member/Admin |
| invited_by | FK User null | |

- **Uniqueness**: unique `(release, member)` when not deleted.
- **Rows removed**: when the user leaves the workspace or is demoted to Guest.

## ReleaseSection (`release_sections`)

| Field | Type | Notes |
|---|---|---|
| release | FK Release CASCADE | |
| name | CharField(100) | e.g. New / Improved / Fixed / Other |
| intro_html | TextField default "" | sanitized (nh3); limit 2,000 visible characters |
| sort_order | FloatField | default 65535 spacing, like other Plane ordering |

- **Uniqueness**: unique `(release, name)` when not deleted (case-insensitive, via `Lower("name")`).

## ReleaseItem (`release_items`)

| Field | Type | Notes |
|---|---|---|
| release | FK Release CASCADE | |
| issue | FK Issue CASCADE | a work item may be in many releases (FR-006) |
| section | FK ReleaseSection SET_NULL null | null is treated as "Other" |
| sort_order | FloatField | |
| added_by | FK User null | |

- **Uniqueness**: unique `(release, issue)` when not deleted.
- **Deletion**: deleting the issue after publish does not affect the snapshot. A re-render skips missing items.

## Audience targeting (through tables)

| Model / table | Fields | Unique |
|---|---|---|
| ReleaseAudienceTarget / `release_audience_targets` | release FK, audience FK(ChangelogAudience, CASCADE on hard delete only) | (release, audience) |
| ReleaseSectionAudienceTarget / `release_section_audience_targets` | section FK, audience FK | (section, audience) |
| ReleaseItemAudienceTarget / `release_item_audience_targets` | item FK, audience FK | (item, audience) |

- **Visibility rule** (R7): a node is visible to audience set A iff it has no target rows, or one of its target rows references a non-deleted audience whose key ∈ A. All ancestors must also be visible.
- **Re-approval trigger**: removing a target row while the release is `approved` or `scheduled` is "visibility_widened" (FR-020). Adding a target row narrows visibility and does not trigger re-approval.

## IssueReleaseNote (`issue_release_notes`)

| Field | Type | Notes |
|---|---|---|
| issue | OneToOne Issue CASCADE, related_name `release_note` | |
| workspace / project | FK | denormalized for scoping (ProjectBaseModel) |
| note_html | TextField default "" | sanitized |
| note_json | JSONField default dict | editor document |
| note_stripped | TextField default "" | plain text for search and length |

- **Validation**: `len(note_stripped) ≤ 2000` (FR-011). Edits are written to `IssueActivity(field="release_note")`.

## ReleaseSnapshot (`release_snapshots`)

| Field | Type | Notes |
|---|---|---|
| release | FK Release CASCADE | |
| version | PositiveIntegerField | 1..n |
| kind | CharField | `initial` or `rerender` |
| content | JSONField | see the shape below |

- **Uniqueness**: unique `(release, version)`.
- **Immutable**: rows are never updated after insert.

```text
content = {
  "release": {"name", "version", "version_badge" | null, "slug", "published_at", "audience_ids": [...]},
  "sections": [
    {"id", "name", "intro_html", "audience_ids": [...],
     "items": [{"id" (ReleaseItem id), "note_html", "audience_ids": [...]}]}
  ]
}
```

- All HTML is sanitized to the public subset (FR-016).
- `img src` values point to `/api/public/changelog/{slug}/assets/{image_id}/`. Images that failed to copy are removed.
- Notes that were drafts at publish time are rendered from the draft text.

## ReleasePublication (`release_publications`)

| Field | Type | Notes |
|---|---|---|
| release | FK Release CASCADE | |
| snapshot | FK ReleaseSnapshot | |
| kind | CharField | `initial` (only one per release) |
| emails_started_at | DateTime null | conditional-update claim |
| emails_completed_at | DateTime null | |
| webhook_dispatched_at | DateTime null | conditional-update claim |

- **Uniqueness**: unique `(release)` where `kind='initial'` (FR-023).

## ReleaseImage (`release_images`) — the publish log and image copies

| Field | Type | Notes |
|---|---|---|
| release | FK Release CASCADE | |
| workspace | FK | |
| source_url | TextField | as written in the note (or `asset:{id}` for Plane uploads) |
| source_hash | CharField(64) | sha256(source_url); unique `(release, source_hash)` |
| status | CharField | `pending`, `copied`, `failed`, `blocked` |
| http_status | PositiveSmallIntegerField null | |
| failure_reason | CharField(120) | fixed codes: `too_large`, `timeout`, `unsupported_type`, `too_many_redirects`, `blocked_destination`, `http_error`, `network_error`; never response content (FR-047) |
| object_key | CharField null | `changelog/{workspace_id}/{release_id}/{uuid}` (private prefix) |
| content_type | CharField null | detected from magic bytes |
| size | PositiveIntegerField null | |
| attempted_at | DateTime null | |

## ReleaseSlugRedirect (`release_slug_redirects`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK | |
| slug | CharField(64) | unique `(workspace, slug)` |
| release | FK Release CASCADE | target |

## ReleaseActivity (`release_activities`)

| Field | Type | Notes |
|---|---|---|
| release | FK Release CASCADE | |
| workspace | FK | |
| actor | FK User null | null means system/worker |
| verb | CharField(48) | `created`, `item_added`, `item_removed`, `note_edited`, `editor_added`, `editor_removed`, `owner_changed`, `submitted`, `approved`, `sent_back`, `scheduled`, `unscheduled`, `published`, `published_without_review`, `renamed`, `version_changed`, `audience_changed`, `section_changed`, `archived`, `auto_returned_to_draft` |
| field / old_value / new_value | Char/Text null | |
| comment | TextField null | send-back comment, auto-return reason |
| metadata | JSONField default dict | e.g. `{"identifiers": ["WEB-1412", ...]}`, `{"reason": "item_added"}` |

- **Ordering**: `created_at`. Rows are append-only (FR-025).

---

## ChangelogSettings (`changelog_settings`) — one per workspace

| Field | Type | Notes |
|---|---|---|
| workspace | OneToOne Workspace | |
| is_enabled | Boolean default False | |
| title | CharField(120) | |
| logo_asset | FK FileAsset null | existing `WORKSPACE_LOGO`-style static asset |
| accent_color | CharField(7) | `#RRGGBB` validated |
| back_link_url | URLField null | http/https only (FR-026) |
| require_approval | Boolean default True | FR-017 |
| patch_skip_review | Boolean default True | FR-019 |
| section_map | JSONField | ordered `[{label_name, section}]`; defaults per R7 |
| feedback_project | FK Project null SET_NULL | must have intake enabled |
| widget_key | CharField(36) unique null | `pcw_` + 32 hex; generated on first enable |
| identify_secret | TextField null | encrypted (`encrypt_data`) |
| internal_image_hosts | JSONField default list | host names, `*.suffix` or CIDRs; editable only when the instance flag is on and within the instance ranges |
| cache_generation | BigIntegerField default 0 | mirrored in Redis (R10) |

## ChangelogApprover (`changelog_approvers`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK | |
| member | FK User | unique `(workspace, member)` when not deleted |

## ChangelogSettingsActivity (`changelog_settings_activities`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK | |
| actor | FK User | |
| field | CharField(64) | e.g. `is_enabled`, `widget_key` (value redacted), `identify_secret` (value redacted), `approvers`, `audience:created` |
| old_value / new_value | TextField null | secrets are never stored; only "regenerated" is recorded |

## ChangelogAudience (`changelog_audiences`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK | |
| key | CharField(50) | regex `^[a-z0-9-]{1,50}$` (FR-041) |
| display_name | CharField(100) | |

- **Uniqueness**: unique `(workspace, key)` when not deleted.
- **Deletion**: deleting an audience is a soft delete. Its target rows stay, so content targeted to it stays hidden.

## ChangelogSubscriber (`changelog_subscribers`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK | |
| email | CharField(255) | lowercased, validated |
| status | CharField | `pending`, `confirmed`, `unsubscribed`, `bounced` |
| confirm_token_hash | CharField(64) null | SHA-256 |
| confirm_sent_at | DateTime null | 48-hour validity |
| confirmed_at / unsubscribed_at / bounced_at | DateTime null | |
| unsubscribe_token_hash | CharField(64) | generated on confirm |

- **Uniqueness**: unique `(workspace, email)` when not deleted.
- **Status transitions**: `pending→confirmed` (valid token within 48 hours), `confirmed→unsubscribed` (one-click), `confirmed→bounced` (permanent SMTP failure). From `unsubscribed` or `bounced`, a new subscribe goes back to `pending` (new double opt-in).

## ReleaseEmailDelivery (`release_email_deliveries`)

| Field | Type | Notes |
|---|---|---|
| publication | FK ReleasePublication | |
| subscriber | FK ChangelogSubscriber | |
| status | CharField | `pending`, `sending`, `sent`, `failed` |
| sent_at | DateTime null | |

- **Uniqueness**: unique `(publication, subscriber)`, so each subscriber gets exactly one email (US3-10).

## ChangelogReaction (`changelog_reactions`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK | |
| release | FK Release CASCADE | |
| entry_key | CharField(64) | `release` or `item:{release_item_id}` |
| reader_kind | CharField(12) | `identified` or `anonymous` |
| reader_id | CharField(200) | token `sub`, or browser UUID |
| emoji | CharField(16) | from an allowlist |

- **Uniqueness**: unique `(release, entry_key, reader_kind, reader_id)`. A new emoji replaces the old one (FR-038).

## ChangelogReadState (`changelog_read_states`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK | |
| reader_kind / reader_id | as above | |
| last_seen_published_at | DateTime | unread = count of visible entries published after this |

- **Uniqueness**: unique `(workspace, reader_kind, reader_id)`.

---

## Changes to existing models

| Model | Change |
|---|---|
| `Webhook` | `release = BooleanField(default=False)` (R18) |
| `FileAsset.EntityTypeContext` | add `ISSUE_RELEASE_NOTE` (work-item note uploads) and `RELEASE_NOTE` (uploads made inside the release editor, with `entity_identifier=release_id`) |
| `IntakeIssue.SourceType` | add `CHANGELOG_WIDGET` |
| `IssueActivity` (task only) | new tracked field `release_note` (`track_release_note`) |
| Instance configuration (seeded keys) | `IS_RELEASES_ENABLED` ("1"), `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS` ("0"), `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES` (""), `CHANGELOG_IMAGE_MAX_BYTES` ("10485760") |

## Validation summary (from requirements)

| Rule | Where |
|---|---|
| version ≤ 40 characters; name required | serializer |
| paste ≤ 500 entries | `access.parse_paste` (400 before lookup) |
| note ≤ 2,000 visible characters | `save_release_note` |
| feedback ≤ 5,000 characters, plain text | widget feedback serializer |
| audience key `^[a-z0-9-]{1,50}$` | serializer |
| back link http/https only | serializer (`urlparse.scheme`) |
| accent colour `#RRGGBB` | serializer |
| schedule time in the future; valid IANA tz | `scheduling.resolve_local` |
| identify token exp − iat ≤ 24 h, HS256 only | `identify.verify` |
| internal image hosts within instance ranges and only when enabled | settings serializer |
