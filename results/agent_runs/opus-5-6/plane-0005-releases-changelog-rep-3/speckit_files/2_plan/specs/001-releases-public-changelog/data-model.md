# Data Model: Releases & Public Changelog

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables are in the `db` Django app, extend `BaseModel` (UUID key, audit fields, soft delete) and carry a `workspace` foreign key. Unique constraints apply where `deleted_at IS NULL`, as elsewhere in the repository. Model files: `apps/api/plane/db/models/release.py` and `changelog.py`. One schema migration, generated as `0126_releases_and_changelog`.

```text
Workspace ─┬─ ChangelogSettings ── ChangelogApprover
           ├─ ChangelogAudience
           ├─ ChangelogSubscriber
           ├─ ChangelogReader ── ReleaseReaction ──┐
           └─ Release ─┬─ ReleaseEditor            │
                       ├─ ReleaseContributor       │
                       ├─ ReleaseSection ── ReleaseItem ── Issue
                       ├─ ReleaseReview
                       ├─ ReleasePublication
                       ├─ ReleaseSlug
                       ├─ ReleaseActivity
                       ├─ ReleaseImage ── FileAsset
                       ├─ ReleaseDelivery
                       ├─ ReleasePreviewCode
                       └─ ReleaseMetricDaily
```

## Changes to existing models

| Model | Change | Notes |
|---|---|---|
| `Issue` | `release_note_html` text, default `""`; `release_note_stripped` text, nullable | 2,000 visible characters. Returned by detail serializers only. Excluded from both `"__all__"` serializers in `space/serializer/issue.py`. |
| `Project` | `allow_in_releases` boolean, default `False` | Only project admins may change it. Has effect only on secret projects. |
| `Webhook` | `release` boolean, default `False` | Never switched on by the form's "all events" choice. |
| `FileAsset.EntityTypeContext` | `RELEASE_IMAGE`, `CHANGELOG_LOGO` | `RELEASE_IMAGE` is never served by the generic asset endpoints. |
| `SourceType` (intake) | `CHANGELOG` | Shown as "Changelog feedback". |

## Release

| Field | Type | Rules |
|---|---|---|
| `name` | char(255) | Required |
| `version` | char(40) | Required, free text |
| `version_major`, `version_minor`, `version_patch` | integer, nullable | Parsed from `^v?\d+\.\d+\.\d+$`; null if not recognised. Values too large for the column count as not recognised. |
| `target_date` | date, nullable | |
| `status` | char | `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived` |
| `owner` | FK User, `SET_NULL` | |
| `intro_html` | text | |
| `audiences` | array of audience ids | Empty means public |
| `provisional_slug` | char(120) | Not unique; previews only |
| `review_round` | integer, default 1 | See [review rounds](#review-rounds) |
| `review_requested` | boolean | Set on submit, cleared on publish. While set, the patch path is closed (FR-033). |
| `entitlement` | char, nullable | `approved`, `patch` or `not_required`: how it became publishable |
| `approved_content`, `approved_hash` | JSON / char(64), nullable | For comparison with later edits (FR-031) |
| `scheduled_at`, `scheduled_timezone` | datetime / char(64), nullable | UTC plus IANA zone |
| `held_reason`, `held_at` | char / datetime, nullable | `changelog_disabled`, `releases_disabled`, `not_entitled` |
| `first_published_at`, `published_at` | datetime, nullable | The first is never cleared and suppresses repeated emails and webhook events |
| `current_publication` | FK ReleasePublication, nullable | Null unless published |

Indexes: `(workspace, status)`, `(workspace, -published_at)`, and a partial index on `scheduled_at` where `status = 'scheduled'`.

### Status transitions

| From | To | Who | Conditions and effects |
|---|---|---|---|
| — | `draft` | Member, Admin | Creator becomes owner |
| `draft` | `in_review` | Owner, editor | At least one entry, no unaccepted drafts, no pending images. Sets `review_requested`. |
| `in_review` | `approved` | Eligible approver | Hash matches. Entries hold their text. `entitlement=approved`. |
| `in_review` | `draft` | Eligible approver | Comment required. Same round. |
| `approved`, `scheduled` | `draft` | Approver (withdraw) | Comment required. New round. |
| `approved`, `scheduled` | `draft` | System | Item added, visibility widened, or version leaves its path (FR-032), when review is needed. Caller must confirm. New round. |
| `draft` | `scheduled`, `published` | Owner, editor | Approval not required, or patch path open. Entries hold their text. |
| `approved` | `scheduled`, `published` | Owner, editor | Changelog on |
| `scheduled` | `published` | System; owner, editor | Entitlement checked again |
| `scheduled` | `approved` or `draft` | Owner, editor; system when held | `approved` if `entitlement=approved` |
| any except `archived` | `archived` | Owner, workspace admin | Clears schedule and current publication |
| `archived` | `draft` | Owner, workspace admin | New round. `first_published_at` stays. |

Submitting, scheduling and publishing all need at least one entry, no unaccepted draft and no pending image. If an image failed, scheduling and publishing need explicit confirmation.

If approval is not needed and an item with an unaccepted draft is added to a `scheduled` release, it also returns to `draft` after confirmation, because it could no longer be published.

### Review rounds

`ReleaseContributor(release, round, user, reason)`, unique on all four. Reasons: `owner`, `editor`, `submitter`, `content`. When a round starts, the current owner and editors are recorded. Later owners, editors, submitters and content changers are added as they act. Rows are never removed. Anyone with a row for the current round cannot approve.

A round starts at creation, on restore, and whenever an `approved` or `scheduled` release returns to `draft` for review. Unscheduling and send-back do not start one.

## Release parts

**ReleaseEditor**: `release`, `user`; unique together. Must be an active Member or Admin. Rights are checked against the current workspace role on every action, so a demotion takes effect at once.

**ReleaseSection**: `release`, `name` char(100), `intro_html`, `audiences`, `sort_order`.

**ReleaseItem**

| Field | Type | Rules |
|---|---|---|
| `release` | FK, cascade | |
| `section` | FK ReleaseSection | A section with items cannot be removed until they are moved |
| `issue` | FK Issue, `SET_NULL`, nullable | Unique with `release`. Null means the work item was deleted. |
| `issue_project` | FK Project, `SET_NULL`, nullable | For visibility checks |
| `issue_label` | char(300) | Identifier and title at time of adding, for flagged rows |
| `audiences` | array of audience ids | |
| `sort_order` | float | |
| `held_note_html` | text, nullable | Null while following the work item (FR-021) |
| `source_note_html` | text, nullable | Work-item text last accepted or ignored. Differs from the work item → "new text available". |
| `keep_without_source` | boolean | Set when the team keeps an entry whose work item was deleted or archived |
| `is_hidden` | boolean | Only after publishing; cannot be undone while published |

The effective note is `held_note_html` if set, else the work item's Release note, else a generated draft (title and first description paragraph, plain text). A generated draft is never stored until accepted.

Text is held on approval, or on scheduling or publishing from `draft`. When a release returns to `draft`, holding ends and entries follow the work items again.

**ReleaseReview**: `release`, `round`, `action` (`submitted`, `approved`, `sent_back`, `withdrawn`), `actor`, `comment`, `content_hash`. Append-only; source for SC-008.

**ReleaseActivity**: `release`, `actor`, `verb`, `issue` and `project` (nullable, used for FR-015 filtering), `data` JSON. Append-only: `save()` refuses updates and no endpoint changes it. Keys, codes and secrets are never put in `data`.

## Published content

**ReleasePublication** (immutable): `release`, `revision` (unique with release), `reason` (`published`, `metadata`, `restriction`, `notes_updated`), `actor`, `name`, `version`, `content`, `public_content` (nullable), `public_image_ids` (UUID array), `content_hash`.

```json
{
  "intro_html": "<p>…</p>",
  "audiences": [],
  "sections": [
    {
      "id": "uuid", "name": "New", "intro_html": "", "audiences": [],
      "entries": [
        { "id": "release item uuid", "title": "First line of the note",
          "html": "<p>…</p>", "audiences": ["enterprise"], "image_ids": ["uuid"] }
      ]
    }
  ]
}
```

- Audiences are stored as keys, which cannot change.
- Entry ids are `ReleaseItem` ids, so reactions survive revisions.
- `public_content` drops everything targeted, has no audience fields, and is null when no public entry remains.
- Work-item identifiers, projects and people never appear.

**ReleaseSlug**: `workspace`, `slug` (unique together), `release`, `is_current`. Created at first publication. Older rows redirect to the current one while the release is published.

## Images

**ReleaseImage**: `release` (nullable, for intros), `issue` (nullable, for notes), `source` (`upload`, `link`), `source_url`, `alt_text`, `status` (`pending`, `ready`, `failed`), `asset` FK FileAsset, `content_type`, `size`, `response_status`, `failure_reason`, `checked_at`. Exactly one of `release` and `issue` is set at creation. Links are unique per owner and `source_url`.

`failure_reason`: `unreachable`, `http_error`, `not_an_image`, `unsupported_type`, `too_large`, `too_many_redirects`. This table is the publish log. It never stores response bodies or redirect targets.

`pending` → `ready` or `failed`; `failed` → `pending` on retry. A `pending` row older than 2 minutes is marked `failed`, so a lost task cannot block publishing.

## Changelog configuration

**ChangelogSettings** (one per workspace)

| Field | Type | Rules |
|---|---|---|
| `is_enabled` | boolean, default `False` | |
| `title`, `logo_asset`, `accent_color`, `back_url` | | Colour is `#rrggbb`; URL is `http(s)` |
| `require_approval` | boolean, default `True` | |
| `patch_skips_approval` | boolean, default `True` | |
| `section_map` | JSON list of `{label, section}` | Ordered; labels compared without case |
| `default_section` | char, default `Other` | |
| `widget_key` | char, unique | Created on first enable |
| `identity_secret_encrypted` | text, blank | Never serialized |
| `feedback_project` | FK Project, `SET_NULL` | Intake must be on; the admin must have access |
| `internal_image_hosts` | JSON list | Self-managed only; each must be within the instance list |
| `public_revision` | bigint | See research R5 |

**ChangelogApprover**: `workspace`, `user`; unique. Workspace admins are approvers without a row.

**ChangelogAudience**: `workspace`, `key` (unique, `^[a-z0-9][a-z0-9_-]{0,49}$`, unchangeable), `name`. Deletion is refused while any release, section, item or current publication uses it. An audience id or key that cannot be resolved counts as "nobody", never as public.

**ChangelogSettingsActivity**: `workspace`, `actor`, `field`, `old_value`, `new_value`. Append-only. Secret values are recorded as "regenerated".

## Readers

**ChangelogSubscriber**: `workspace`, `email` (lower-cased, unique together), `status` (`pending`, `confirmed`, `unsubscribed`), `confirm_token_hash`, `confirm_expires_at`, `confirmed_at`, `unsubscribe_token`. Pending rows are hard-deleted after 7 days. Rows an admin removes are hard-deleted.

**ChangelogReader**: `workspace`, `kind` (`anonymous`, `identified`), `external_id`; unique together. `last_read_at`. Anonymous ids are stored hashed. Emails and names are not stored.

**ReleaseReaction**: `item`, `reader`; unique together. `emoji` from a fixed set of six: 👍 🎉 ❤️ 🚀 👀 😕.

Feedback has no table. It is an `Issue` and `IntakeIssue` with `source=CHANGELOG`, `source_email`, and `extra = {release_id, item_id, reader_id, reader_name}`.

## Operations

**ReleaseDelivery**: `release`, `kind` (`webhook`, `email`), `target_id` (webhook or subscriber); unique on all three. `status` (`pending`, `sending`, `sent`, `failed`, `cancelled`), `attempts`, `claimed_at`. Created only at first publication. Before sending, the task checks that the release is still published and public; otherwise it sets `cancelled`.

**ReleasePreviewCode**: `release`, `creator`, `code_hash` (unique), `expires_at` (at most 1 h), `revoked_at`. Valid only while the creator is still on the release team.

**ReleaseMetricDaily**: `workspace`, `release` (nullable), `date`, `metric`, `count`; unique on the first four with nulls treated as equal.

## Validation summary

| Rule | Limit |
|---|---|
| Items per bulk add | 500 lines |
| Release note | 2,000 visible characters |
| Images per release | 100 |
| Image copy | 5 redirects, 10 MB, 30 s |
| Feedback | 5,000 characters, plain text |
| Preview code | 1 h |
| Identity token | 24 h from issue |

Text that is not rich text (names, versions, section names, titles) has control characters removed and is escaped on output.
