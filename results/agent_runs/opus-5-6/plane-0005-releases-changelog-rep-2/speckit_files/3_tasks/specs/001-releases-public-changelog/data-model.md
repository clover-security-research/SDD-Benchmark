# Data Model: Releases & Public Changelog

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are in `apps/api/plane/db/models/` and extend `BaseModel` (UUID key, audit fields, soft delete) unless noted. New tables come from one generated migration, `0126_releases`. Uniqueness on soft-deleted models uses the repo's `UniqueConstraint(..., condition=Q(deleted_at__isnull=True))` pattern.

"HTML (editor)" means stored after `validate_html_content`. "HTML (public)" means output of the strict profile in research R16.

## Overview

```text
Workspace ─1:1─ ChangelogSettings ─< ChangelogApprover, Audience, ChangelogSettingsActivity
Workspace ─< Release ─< ReleaseSection ─< ReleaseItem >─ Issue ─1:1─ IssueReleaseNote
             Release ─< ReleaseEditor, ReleaseContributor, ReleaseApproval, ReleaseActivity,
                        ReleaseChangeRequest, ReleaseSlugHistory, ReleaseAudienceTarget
             Release ─1:1─ ReleasePublication ─< PublicationSection ─< PublicationEntry
                                               ─< PublicationImage, ReleaseDelivery
PublicationEntry ─< EntryReaction >─ ChangelogReader
Workspace ─< ReleaseImage, ChangelogSubscriber, WidgetPreviewSession, ReleaseMetricDaily
Project ─1:1─ ProjectReleaseSetting
```

## Release assembly (`release.py`)

### Release

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK | |
| `name` | char(255) | Required, trimmed, no control characters |
| `version` | char(40) | Required, free text |
| `version_major`, `version_minor`, `version_patch` | integer, null | Set only when the whole version matches `v?N.N.N` (ASCII digits, up to 9 each). Otherwise all null |
| `target_date` | date, null | |
| `status` | choice | See [state machine](#release-state-machine) |
| `owner` | FK User, SET_NULL | Must be an active Member or Admin when assigned |
| `is_targeted` | bool, default false | See [audience rules](#audience-rules) |
| `slug_suffix` | char(8), random | Fixed at creation |
| `public_slug` | char(120) | Name, version and suffix. Unique per workspace |
| `content_revision` | integer, default 1 | Increases on each reader-visible change |
| `submitted_by`, `submitted_at` | FK, datetime, null | |
| `scheduled_at` | datetime (UTC), null | Set only in `scheduled` |
| `schedule_timezone` | char(64), null | IANA name, for display |
| `scheduled_without_review` | bool | Decides where unscheduling returns |
| `hold_reason` | char(40), null | Why the last publish attempt was held |
| `published_at`, `archived_at` | datetime, null | |
| `approval_notice_due_at` | datetime, null | Groups post-approval edit notices |

Indexes: `(workspace, status)`; partial `(scheduled_at) WHERE status = 'scheduled'`; `(workspace, version_major, version_minor, version_patch)`.
Default order: parsed version descending with nulls last, then `target_date` descending, then `created_at` descending.

### ReleaseEditor, ReleaseContributor

- **ReleaseEditor**: `release`, `user`. Unique pair. Current editors only.
- **ReleaseContributor**: `release`, `user`, `reason` (`owner`, `editor`, `submitted`, `changed`), `created_at`. Unique triple. Append-only, never deleted when roles change. Used only for FR-039.

### ReleaseSection

`release`, `name` (char 80), `intro_html` (HTML (editor), up to 2,000 visible characters), `image_ids` (uuid[]), `sort_order` (float), `is_targeted` (bool).

### ReleaseItem

| Field | Type | Rules |
|---|---|---|
| `release` | FK | |
| `issue` | FK, **SET_NULL**, null | Unique `(release, issue)` when not deleted. Null after deletion, so published history survives |
| `section` | FK | Must belong to the same release |
| `sort_order` | float | |
| `note_source` | choice | `live`, `copied`, `confirmed_draft`, `release_only` |
| `note_html` | HTML (editor), null | Null only when `live` |
| `synced_note_revision` | integer, null | Source revision last copied or dismissed |
| `draft_confirmed_by` | FK User, null | Must have access to the item (FR-022) |
| `image_ids` | uuid[] | Images referenced by `note_html` |
| `is_targeted` | bool | |
| `publication_entry` | FK PublicationEntry, SET_NULL, null | Keeps the public entry stable across corrections |

### IssueReleaseNote

`issue` (one-to-one, CASCADE), `note_html` (HTML (editor)), `note_text` (plain), `revision` (integer), `image_ids` (uuid[]), `last_edited_by` (FK User).
Up to 2,000 visible characters, 64 KB of HTML and 20 images. Not part of any `Issue` serializer.

### ProjectReleaseSetting

`project` (one-to-one), `items_available` (bool, default false), `changed_by`, `changed_at`. Changes are recorded in `ChangelogSettingsActivity`.

### ReleaseApproval

`release`, `approver`, `content_revision`, `content` (JSON: frozen name, version, sections, notes, audience rules), `approved_at`, `withdrawn_at`, `withdrawn_by`, `withdraw_reason`. At most one row per release with `withdrawn_at` null.

### ReleaseChangeRequest

Corrections to a published release that add content or widen an audience (FR-050).

`release`, `base_content_revision`, `candidate` (JSON, same shape as `ReleaseApproval.content`), `status` (`pending`, `applied`, `rejected`, `superseded`), `requested_by`, `reviewed_by`, `reviewed_at`, `comment`. One `pending` row per release. A newer request supersedes it.

### ReleaseActivity

`release`, `actor` (FK, SET_NULL), `verb`, `issue` (FK, SET_NULL, null), `project` (FK, SET_NULL, null), `data` (JSON), `created_at`. No update or delete endpoint.

Work-item titles and identifiers are **never stored** in `data`. They are resolved per viewer on read. Entries about automatic drafts say that a draft was used and contain no draft text. Before and after text is stored for hand-written notes only.

Verbs: `created`, `item_added`, `item_removed`, `item_moved`, `note_edited`, `intro_edited`, `draft_confirmed`, `suggestion_accepted`, `suggestion_dismissed`, `submitted`, `approved`, `sent_back`, `approval_withdrawn`, `scheduled`, `unscheduled`, `published`, `published_without_review`, `publish_held`, `corrected`, `change_requested`, `change_applied`, `change_rejected`, `name_changed`, `version_changed`, `target_date_changed`, `audience_changed`, `editor_added`, `editor_removed`, `owner_changed`, `archived`.

### ReleaseImage

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK | |
| `source_kind` | choice | `link`, `upload`, `asset` |
| `source_url` | text, null | Shown to people who can edit. Never in public output |
| `status` | choice | `pending` → `ready` or `failed`. Retry sets `pending` |
| `failure_reason` | choice, null | Categories in research R14 |
| `http_status` | small integer, null | |
| `attempted_at` | datetime, null | |
| `staging_key`, `object_key` | char(800), null | `object_key` is written only by the server after checks |
| `content_type` | choice, null | Detected: PNG, JPEG, GIF or WebP |
| `width`, `height`, `size` | integers, null | |

A `ready` image never changes. Replacing an image creates a new row. The **publish log** is these rows, for images referenced by the release, plus the images omitted at publishing. It is visible to the owner, editors and workspace admins only.

## Audiences

### Audience

`workspace`, `key` (char 64, `^[a-z0-9][a-z0-9_-]*$`, unique per workspace), `name` (char 80).
The key cannot change, and the audience cannot be deleted, while a `ReleaseAudienceTarget`, a pending change request or a publication of a non-archived release refers to it. The check runs with the audience row locked. Adding a target takes the same lock.

### ReleaseAudienceTarget

`audience`, `release`, `section` (null), `item` (null). Both null means the whole release. At most one of `section` and `item` is set (check constraint).

### Audience rules

A reader may see an entry only if **every** targeted level contains one of the reader's audiences:

```text
visible(entry, A) =
  for each level in (release, section, item):
      not level.is_targeted  OR  level.audience_ids ∩ A ≠ ∅
```

- `is_targeted = true` with no audiences is visible to **nobody**, never to everyone.
- A section heading appears only if it has a visible entry, or an intro and the release and section levels are satisfied.
- A release is visible only if it has a visible entry or a visible intro.
- Unknown audience keys in an identity are ignored.

## Publication (`changelog.py`)

### ReleasePublication

`release` (**one-to-one**, which enforces one publication per release), `workspace`, `name`, `version`, `published_at`, `scheduled_at`, `is_targeted`, `audience_ids` (uuid[]), `has_public_content` (bool), `public_updated_at` (changes only with the public projection), `is_archived` (bool), `without_review` (bool), `fanout_status` (`pending`, `running`, `done`, `cancelled`), `fanout_claimed_at`.
Index: `(workspace, is_archived, published_at DESC)`.

### PublicationSection, PublicationEntry

- **PublicationSection**: `publication`, `name`, `intro_html` (HTML (public)), `sort_order`, `is_targeted`, `audience_ids`.
- **PublicationEntry**: `id` (the public entry id), `publication`, `section`, `note_html` (HTML (public)), `note_text`, `sort_order`, `is_targeted`, `audience_ids`.

Neither contains a work-item, project, label or user reference.

### PublicationImage

`public_id` (UUID, unique), `publication`, `entry` or `section` (exactly one), `image` (FK ReleaseImage), `sort_order`. Visibility follows the entry or section.

### ReleaseSlugHistory

`release`, `workspace`, `slug` (unique per workspace, also checked against `Release.public_slug`). Written only for renames after publishing.

### ReleaseDelivery

| Field | Rules |
|---|---|
| `publication` | FK |
| `channel` | `email` or `webhook` |
| `subscriber` | FK, CASCADE, null |
| `webhook` | FK, CASCADE, null |
| `delivery_id` | UUID, sent as `X-Plane-Delivery` |
| `status` | `pending` → `sending` → `sent`, `failed` or `unknown`; `pending` → `cancelled` |
| `claimed_at`, `finished_at` | datetime, null |

Unique `(publication, subscriber)` and `(publication, webhook)`. Email recipients are subscribers confirmed at or before `published_at`. For email, a stale `sending` row becomes `unknown` and is not retried. Webhooks keep the retry policy of `webhook_send_task`.

## Changelog settings and readers

### ChangelogSettings

One row per workspace, created on first use. This row is also the workspace-level lock for publishing and archiving.

| Field | Rules |
|---|---|
| `workspace` | One-to-one |
| `releases_enabled` | bool, null. Null follows the instance setting. Not editable by workspace admins |
| `is_changelog_enabled` | bool, default false |
| `title` (char 120), `logo` (FK ReleaseImage, null), `accent_color` (`#RRGGBB`), `back_link` (`http`/`https`, null) | Branding |
| `require_approval` | bool, default true |
| `patch_skips_review` | bool, default true |
| `section_map` | JSON, ordered list of `{label, section}`. Labels are compared ignoring case. Default: `feature`→New, `improvement`→Improved, `bug`→Fixed |
| `fallback_section` | char 80, default "Other" |
| `feedback_project` | FK Project, SET_NULL, null. Same workspace, Intake on |
| `widget_key` | `pcw_` + 32 hex, unique, null until the changelog is first turned on |
| `identity_secret_encrypted`, `identity_secret_last4`, `identity_secret_version` | See research R13 |
| `image_hosts` | JSON list, subset of the instance list |
| `public_revision` | integer. Increases on publish, archive, correction, branding change and on/off. Never sent to readers |

### ChangelogApprover

`workspace`, `user`. Unique pair. Workspace admins are always approvers and need no row. The user's current role is checked on use.

### ChangelogSettingsActivity

`workspace`, `actor`, `project` (null), `field`, `old_value`, `new_value`, `created_at`. For the widget key and identity secret only "created" or "regenerated" is recorded.

### ChangelogSubscriber

`workspace`, `email` (lower case, unique per workspace), `status` (`pending`, `confirmed`, `unsubscribed`), `confirm_token_hash` (null), `confirm_expires_at`, `confirmed_at`, `unsubscribe_token` (32 random bytes, unique), `unsubscribed_at`.
Always hard-deleted. A daily task removes `pending` rows after 7 days. A confirmation token is cleared when used.

### ChangelogReader

`workspace`, `kind` (`identified`, `anonymous`), `key_hash` (SHA-256 of workspace id, kind and user id or browser id), `last_seen_at`. Unique `(workspace, key_hash)`. No name, email or plain user id.

### EntryReaction

`entry`, `reader`, `emoji` (one of 👍 ❤️ 🎉 🚀 😕 👎). Unique `(entry, reader)`. A new reaction replaces the old one.

### WidgetPreviewSession

`workspace`, `user`, `token_hash` (unique), `expires_at` (at most 1 hour after creation), `revoked_at`.

### ReleaseMetricDaily

`workspace`, `day`, `metric`, `value`. Unique `(workspace, day, metric)`.

## Changes to existing models

| Model | Change |
|---|---|
| `Webhook` | `release` boolean, default false |
| `IntakeIssue` / `SourceType` | New source value `CHANGELOG` |
| Instance configuration | `ENABLE_RELEASES`, `RELEASE_IMAGE_ALLOWED_HOSTS` (category `RELEASES`), added in `instance_config_variables` |

`Issue`, `Project`, `FileAsset` and `DeployBoard` are unchanged.

## Release state machine

| From | Action | To | Who | Conditions |
|---|---|---|---|---|
| – | create | `draft` | Member, Admin | |
| `draft` | submit | `in_review` | Owner, editor, admin | Notes and drafts confirmed; at least one eligible approver exists |
| `in_review` | approve | `approved` | Eligible approver | Matching `content_revision`; no pending images |
| `in_review` | send back | `draft` | Approver | Comment required |
| `approved`, `scheduled` | withdraw approval | `draft` | Approver | An approval exists; schedule cancelled |
| `approved`, `scheduled` | add item, change version, widen audience | `draft` | Owner, editor, admin | `confirm_reset=true`, otherwise `409`; schedule cancelled |
| `approved` | schedule | `scheduled` | Owner, editor, admin | Future time; changelog on |
| `draft` | schedule | `scheduled` | Owner, editor, admin | Approval not required, or patch rule; notes confirmed |
| `scheduled` | unschedule | `approved`, or `draft` if scheduled without review | Owner, editor, admin | |
| `scheduled` (without review) | change that ends eligibility | `draft` | Owner, editor, admin | US4 scenario 3 |
| `approved` | publish | `published` | Owner, editor, admin | Changelog on |
| `draft` | publish | `published` | Owner, editor, admin | As for scheduling from draft |
| `scheduled` | time reached | `published` | System | All conditions re-checked |
| `scheduled` | re-check fails | `approved` or `draft` | System | `hold_reason` set; owner notified |
| any except `archived` | archive | `archived` | Owner, admin | Final |

Any other transition returns `409 invalid_transition`. "Admin" means workspace admin. "Approver" always excludes contributors when approving; sending back and withdrawing follow the same rule, as in the spec's permission table.

**With approval not required**, the reset rule still applies: adding an item, changing the version or widening an audience returns an `approved` or `scheduled` release to `draft` and cancels the schedule (FR-043). It can then be scheduled again directly.

**Patch rule (FR-041)**: parsed version with patch above 0, `patch_skips_review` on, and another release in the workspace with the same name (ignoring case), major and minor whose `published_at` is set. Archived releases count, because they were published.

## Locking order

`ChangelogSettings` → `Release` → `Audience` → everything else. Every service function that changes a release locks its `Release` row first and re-reads status after locking.

## Deletion and lifecycle

- **Work item deleted**: `soft_delete_related_objects` sets `ReleaseItem.issue` to null. Bulk deletes do not trigger it, so queries also filter on `issue__deleted_at`. The tick removes such items from unpublished releases, records it and notifies the owner. Publishing filters again. Archived and deleted projects are treated the same way.
- **Member leaves or becomes a Guest**: the workspace role is checked on every request. No rows need to change.
- **Archive**: sets the statuses, increases `public_revision` and cancels `pending` deliveries in one transaction.
