# Data Model: Releases & Public Changelog

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md) | **Date**: 2026-12-25

New models live in `apps/api/plane/db/models/release.py` and `apps/api/plane/db/models/changelog.py`. Unless noted, they extend `BaseModel` (UUID key, created/updated by and at, soft delete), and every unique rule applies only where `deleted_at IS NULL`, as elsewhere in the codebase. `plane.license` already has an unrelated `ChangeLog` model with table `changelogs`; the names here avoid it.

## Overview

```text
Workspace 1─1 ChangelogSettings
          1─* ChangelogAudience, ChangelogSubscriber, ChangelogReader, ChangelogImage
          1─* Release 1─* ReleaseSection 1─* ReleaseItem *─1 Issue 1─1 IssueReleaseNote
                      1─* ReleaseEditor, ReleaseApprovalExclusion, ReleaseActivity,
                          ReleaseSlug, ReleasePendingChange, ReleasePreviewPass
                      1─1 ReleasePublication 1─* PublicationSection 1─* PublicationEntry 1─* ChangelogReaction
```

`Release*` rows are the working copy. `Publication*` rows are the fixed published version, the only rows public surfaces read (FR-033).

## Changes to existing models

| Model | Change | Rule |
|---|---|---|
| `Project` | `open_to_releases` boolean, null | Null means "follow visibility": open when `network = 2`, closed when secret. Changing a project to secret resets it to null. Read-only in every existing project serializer; changed only by a project admin through its own endpoint (FR-008). |
| `FileAsset.EntityTypeContext` | `ISSUE_RELEASE_NOTE` | See research R2. |
| `Webhook` | `release` boolean, default false | Subscribes to `release.published`. |
| `SourceType` (Intake) | `CHANGELOG` | See research R19. |

## Working copy

### IssueReleaseNote

| Field | Type | Notes |
|---|---|---|
| `issue` | one-to-one `Issue`, cascade | |
| `workspace`, `project` | FK | |
| `note_html` | text | Sanitized on save. At most 2,000 visible characters. |
| `revision` | integer | +1 on every change. |

An empty note is the same as no row. No backfill.

### Release

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK | |
| `name` | char(255) | Required |
| `version` | char(40) | Free text, required |
| `version_major`, `version_minor`, `version_patch` | integer, null | Parsed from `^v?(\d+)\.(\d+)\.(\d+)$`; all null otherwise. Numbers too large for the column count as not parsed. |
| `target_date` | date, null | |
| `status` | char | `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived` |
| `owner` | FK `User`, set null | |
| `audience_ids` | UUID array | Empty means not targeted |
| `notes_held_at` | datetime, null | Set on first submit, schedule or publish. From then on items use their held copy (FR-021). |
| `submitted_by`, `submitted_at` | | Latest submission |
| `approved_by`, `approved_at` | null | Cleared when approval is lost |
| `publish_at` | datetime (UTC), null | |
| `schedule_timezone`, `schedule_local` | char, null | What the user chose, for display |
| `schedule_lapsed_at` | datetime, null | Set if the time passed while Releases was off |
| `published_at`, `published_by` | null | |
| `announce_email`, `announce_webhook` | char | `none`, `pending`, `done`, `cancelled` |
| `archived_at` | datetime, null | |

Indexes: (`workspace`, `status`); partial (`publish_at`) where `status = 'scheduled'`; (`workspace`, `version_major`, `version_minor`, `version_patch`).

**Patch release**: a parsed version with `version_patch > 0`.
**Needs approval**: approval is required in settings, the release is not a patch release, and `approved_at` is null.

### ReleaseEditor
`release`, `member`. Unique together. The member must be an active workspace Member or Admin; this is re-checked on each request, so a demoted or removed person loses access.

### ReleaseApprovalExclusion
`release`, `user`, `reason` (`owner`, `submitter`). Unique on release and user. A row is added on creation, ownership transfer and every submission, and is never removed. Anyone listed cannot approve (FR-025).

### ReleaseSection
`release`, `name` (char 80), `intro_html`, `sort_order`, `audience_ids`, `is_fallback`. The first use of a section-map entry creates its section. The fallback section (*Other*) cannot be deleted while it has items.

### ReleaseItem

| Field | Type | Notes |
|---|---|---|
| `release`, `section` | FK | Item and section belong to the same release |
| `issue` | FK, set null | Unique with `release` |
| `identifier` | char | For example `WEB-123`; kept for the activity feed |
| `sort_order` | float | |
| `audience_ids` | UUID array | |
| `added_by` | FK | |
| `held_note_html` | text, null | Used once `notes_held_at` is set |
| `held_from_draft` | boolean | True while the held text is an unconfirmed automatic draft |
| `source_revision` | integer | `IssueReleaseNote.revision` the held copy was taken from |
| `dismissed_revision` | integer | Last offered revision the editors declined |

New text is offered when the work item's `revision` is greater than both `source_revision` and `dismissed_revision` and the text differs.

**Deleted work items**: before publishing, items whose issue is null or deleted are removed, with an activity row, whenever the release is opened, submitted, scheduled or published. After publishing, nothing changes.

### ReleaseActivity
`release`, `actor` (null for the system), `verb`, `identifiers` (list), `data` (JSON), `created_at`. Append-only. Verbs: `created`, `items_added`, `items_removed`, `note_edited`, `submitted`, `approved`, `sent_back`, `scheduled`, `unscheduled`, `schedule_lapsed`, `published`, `review_skipped_patch`, `name_changed`, `version_changed`, `owner_changed`, `editor_added`, `editor_removed`, `audience_changed`, `change_requested`, `change_confirmed`, `change_rejected`, `archived`. `data` never holds titles or notes of items, so the feed reveals no more than FR-017 allows.

### ReleasePendingChange
`release`, `kind` (`audience`, `version`), `payload` (JSON), `requested_by`, `status` (`pending`, `confirmed`, `rejected`, `superseded`), `resolved_by`, `resolved_at`. Used only on published releases (FR-029). At most one pending row per release and kind. The requester cannot confirm it.

### ReleasePreviewPass
`release`, `token_hash` (unique), `expires_at` (24 hours at most), `revoked_at`. The creator is `created_by`.

## Published version

### ReleasePublication
One-to-one with `release`. `name`, `version` and its parsed parts, `published_at` (first publication, never changes), `revision`, `audience_ids`. Its `id` is the feed entry id and the webhook `event_id`.

### PublicationSection
`publication`, `name`, `intro_html`, `sort_order`, `audience_ids`, `image_ids`.

### PublicationEntry
`publication`, `section`, `release_item`, `html`, `label` (first 80 characters of plain text, used in feedback titles), `sort_order`, `audience_ids`, `image_ids`. The `id` is stable across edits, so reactions survive corrections.

`html` refers to images as `<img data-image="<uuid>">`. The address is filled in when the entry is read; images that are not `ready` are left out.

### ReleaseSlug
`workspace`, `release`, `slug` (char 120), `is_current`. Unique on workspace and slug, and never reused, even after archiving. One current row per release.

## Changelog

### ChangelogSettings

| Field | Type | Notes |
|---|---|---|
| `workspace` | one-to-one | Created on first use |
| `is_enabled` | boolean, default false | |
| `is_rollout_enabled` | boolean, default false | Cloud only (research R20) |
| `title`, `accent_color`, `website_url` | | Color is `#rrggbb`; URL is `http` or `https` |
| `logo` | FK `ChangelogImage`, null | |
| `require_approval` | boolean, default true | |
| `approver_ids` | UUID array | Active Members; admins are always approvers |
| `section_map` | JSON list of `{label, section}` | Order matters; labels match without regard to case |
| `fallback_section` | char, default `Other` | |
| `feedback_project` | FK `Project`, null | Must have Intake on |
| `enabled_image_hosts` | JSON list | Subset of the instance list |
| `widget_key` | char, unique, null | `pcw_` + 32 hex |
| `identity_secret` | text, null | Encrypted |
| `content_revision` | bigint | +1 on any change visible to readers |

Turning the changelog on for the first time creates both keys. Turning it off keeps them.

### ChangelogSettingsActivity
`workspace`, `actor`, `field`, `data`, `created_at`. Records changes to approvers, the approval requirement, both keys and image hosts. Never contains key values.

### ChangelogAudience
`workspace`, `key` (slug, 64, cannot be changed), `name`. Unique on workspace and key. Cannot be deleted while its id is in any `audience_ids` of a release, section, item or published row, or in a pending change. The settings row is locked while audiences are deleted or assigned.

### ChangelogImage

| Field | Type | Notes |
|---|---|---|
| `workspace`, `release` | FK, release null for the logo | |
| `source` | char | `link`, `asset`, `upload` |
| `source_url` | text, null | Unique with release for links |
| `source_asset` | FK `FileAsset`, null | Must be an `ISSUE_RELEASE_NOTE` or `ISSUE_DESCRIPTION` asset of a work item in the release |
| `status` | char | `pending`, `copying`, `ready`, `failed` |
| `failure_reason` | char, null | `address_not_available`, `fetch_failed`, `too_many_redirects`, `timed_out`, `too_large`, `not_an_image`, `not_permitted` |
| `http_status` | integer, null | Public hosts only |
| `object_key`, `content_type`, `size` | null | Set when `ready`; type is the detected one |
| `attempts` | integer | |

These rows are the publish log.

### ChangelogSubscriber
`workspace`, `email` (lower case), `status` (`pending`, `confirmed`, `unsubscribed`), `confirm_token_hash`, `confirm_expires_at` (48 hours), `confirmed_at`, `unsubscribe_nonce`. Unique on workspace and email. A daily task permanently deletes `pending` rows older than 7 days. Unsubscribe tokens are signed from the id and nonce, so they are not stored.

### ChangelogEmailDelivery
`release`, `subscriber`, `status` (`queued`, `sending`, `sent`, `failed`, `cancelled`), `sent_at`. Unique on release and subscriber.

### ChangelogReader
`workspace`, `external_id` (char 255), `last_read_at`. Unique together. Email and name are not stored.

### ChangelogReaction
`entry`, `reader_key` (hash of the identified reader or the browser's random id), `emoji`. Unique on entry and reader. Emoji set: 👍 ❤️ 🎉 🚀 👀. Replaced in place and hard-deleted on removal.

### ChangelogMetricDaily
`workspace`, `date`, `metric`, `count`. Unique together. Metrics: `page_view`, `feed_read`, `widget_load`, `widget_identified_load`, `release_published`, `release_published_patch`, `note_draft_published`, `note_written_published`, `image_copied`, `image_failed`, `subscribed`, `unsubscribed`, `email_sent`, `reaction`, `feedback`, `publish_late_over_60s`.

## Release status transitions

```text
            submit             approve            schedule
   draft ───────────► in_review ───────► approved ─────────► scheduled
     ▲ ▲                  │                 ▲ │                 │ │
     │ └── send back ─────┘                 │ └── publish ──┐   │ │ due
     │                                      └─ unschedule ──┼───┘ │
     ├── unschedule (never approved) ◄──────────────────────┼─────┤
     └── publish or schedule directly, if approval ─────────┤     │
         is not needed                                      ▼     ▼
                                                          published
   any status except archived ── archive ──► archived (final)
```

| From | Action | Who | Conditions | To |
|---|---|---|---|---|
| `draft` | submit | owner, editor | Has content; drafts confirmed; no identifiers in text | `in_review` |
| `in_review` | approve | approver not excluded | - | `approved` |
| `in_review` | send back | eligible approver | Comment required | `draft` |
| `draft`, `approved` | schedule | owner, editor | Approval not needed; future time that exists in the zone | `scheduled` |
| `scheduled` | unschedule | owner, editor | - | `approved` if approved, else `draft` |
| `draft`, `approved`, `scheduled` | publish | owner, editor, or system when due | Approval not needed | `published` |
| `scheduled` | due, but approval is now needed | system | Setting or version changed | `draft` |
| `scheduled` | version change that now needs approval | whoever edits | - | `draft` |
| `approved`, `scheduled` | add item or broaden | whoever edits, after warning | Approval required and not a patch release | `in_review`, approval cleared |
| any but `archived` | archive | owner, workspace admin | - | `archived` |

- Workspace admins may edit content, but submitting, scheduling and publishing belong to the owner and editors (FR-025, FR-030). An admin who needs to act can reassign ownership or be added as an editor.
- The activity feed records `review_skipped_patch` whenever a patch release is published without approval while approval is required.
- All transitions lock the release row, so a double click or a publish at the scheduled moment has one winner.

## Validation summary

| Rule | Source |
|---|---|
| Paste: 1 to 500 entries, more are refused with nothing added | FR-007 |
| Pasted item: same workspace, not deleted, archived, draft or in triage; project open to releases or item visible to the user | FR-009 |
| Restricted project guests can see only work items they created | Existing `issue_hidden_from_guest` rule |
| Note: 2,000 visible characters | FR-015 |
| Preview pass: 24 hours; confirmation: 48 hours; identity token: 24 hours | FR-047, FR-051, FR-059 |
| Image: 10 MB (`RELEASE_IMAGE_SIZE_LIMIT`), 30 seconds, 5 redirects | FR-036, FR-039 |
| Feedback: 2,000 characters, plain text | FR-065 |
| Content is hidden if targeting cannot be evaluated | FR-061 |
