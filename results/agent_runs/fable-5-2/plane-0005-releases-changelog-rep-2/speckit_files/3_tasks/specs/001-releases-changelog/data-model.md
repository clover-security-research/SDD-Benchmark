# Data Model: Releases & Public Changelog

**Feature**: `001-releases-changelog` | **Date**: 2026-12-25 | **Research**: [research.md](./research.md)

All new models live in the `db` app (`apps/api/plane/db/models/release.py`, `changelog.py`) and extend the existing `BaseModel` (UUID id, audit fields, soft delete) with a `workspace` foreign key. One migration is generated with `makemigrations db -n releases_changelog`, which also updates `migrations_lockfile.txt`.

Uniqueness rules follow the repository's pattern: a `UniqueConstraint` with `condition=Q(deleted_at__isnull=True)`.

## Overview

```text
Workspace ─┬─ ChangelogSettings (1) ── ChangelogApprover (*) ── User
           ├─ ChangelogAudience (*)
           ├─ ChangelogSubscriber (*) ── ReleaseEmailDelivery (*) ── Release
           ├─ Release (*) ─┬─ ReleaseEditor (*) ── User
           │               ├─ ReleaseSection (*)
           │               ├─ ReleaseItem (*) ── Issue ── WorkItemReleaseNote (0..1)
           │               ├─ ReleaseSnapshot (*)   (current one referenced by Release)
           │               ├─ ReleaseSlugHistory (*)
           │               ├─ ReleaseReaction (*)
           │               └─ ReleaseActivity (*)   (release is null for settings changes)
           ├─ ChangelogReaderState (*)
           └─ ChangelogDailyStat (*)
FileAsset (existing) gains entity type RELEASE_NOTE_IMAGE
Webhook (existing) gains boolean `release`
```

## Release

Table `releases`.

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `name` | char(255) | Required. Plain text. |
| `version` | char(40) | Required. Free text (FR-001). |
| `version_major`, `version_minor`, `version_patch` | int, null | Set together when the version parses (FR-002), else all null. |
| `slug` | char(60) | Public address part. Derived from `version` (research R-3). |
| `target_date` | date, null | |
| `status` | char(20) | `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`. Default `draft`. |
| `owner` | FK User | |
| `intro_html` | text | Sanitised. |
| `audience_keys` | JSON list of strings | Empty = public. |
| `pending_audience_change` | JSON, null | Targeting change on a published release awaiting approval (FR-029). |
| `publish_at` | datetime (UTC), null | Set while `scheduled`. |
| `publish_timezone` | char(64), null | IANA zone chosen by the user. |
| `published_at` | datetime, null | First publication. Never changed afterwards. |
| `published_by` | FK User, null | Who published or scheduled it. |
| `review_route` | char(20), null | `approved`, `patch_exempt`, `not_required`. How it became publishable. |
| `submitted_by`, `submitted_at` | FK User, datetime, null | Current review cycle. |
| `owner_at_submission` | FK User, null | FR-024. |
| `editor_ids_at_submission` | JSON list of UUIDs | Research R-16. |
| `approved_by`, `approved_at` | FK User, datetime, null | |
| `edited_since_approval` | bool | FR-028. |
| `review_comment` | text | Last send-back comment. |
| `current_snapshot` | FK ReleaseSnapshot, null | Set at publication. |
| `publish_log` | JSON list | `{url, reason, http_status?, at}` entries (FR-068). No response content. |
| `published_event_sent_at` | datetime, null | Guards the webhook (FR-035). |
| `archived_at`, `archived_by` | datetime, FK User, null | |

**Constraints and indexes**

- Unique (`workspace`, `slug`) where `deleted_at IS NULL AND status <> 'archived'` (FR-013).
- Check: the three version parts are all null or all non-null.
- Index (`workspace`, `status`, `published_at`) for public lists; index (`status`, `publish_at`) for the publish sweep; index (`workspace`, `version_major`, `version_minor`, `version_patch`, `target_date`) for sorting.

**Derived**

- *Patch release*: version parts not null and `version_patch > 0`.
- *Has public content*: the current snapshot's public subset is not empty.

**State transitions** (all in `plane/utils/releases/workflow.py`, each under a row lock, each recorded in `ReleaseActivity`)

| From | Action | To | Who | Conditions |
|---|---|---|---|---|
| `draft` | submit | `in_review` | owner, editor | Records submitter, owner and editors at submission; notifies approvers. |
| `in_review` | approve | `approved` | approver | Not blocked by FR-024. |
| `in_review` | send back | `draft` | approver | Comment required. |
| `approved`, `scheduled` | withdraw approval | `in_review` | approver | Unschedules. |
| `draft` | publish / schedule | `published` / `scheduled` | owner, editor | Approval not required, **or** patch exemption on and release is a patch release. Route recorded. Exempt publishes notify approvers. |
| `in_review` | publish / schedule | `published` / `scheduled` | owner, editor | Only if approval is not required. |
| `approved` | publish | `published` | owner, editor | |
| `approved` | schedule | `scheduled` | owner, editor | `publish_at` in the future, valid zone. |
| `scheduled` | unschedule | `approved` or `draft` | owner, editor | By `review_route` (FR-032). |
| `scheduled` | time reached | `published` | system | Re-checks eligibility (research R-7); otherwise back to `draft`. |
| `approved`, `scheduled` | add/remove item, change targeting | `in_review` | owner, editor | Only when `review_route = approved`; unschedules; notifies approvers (FR-029). |
| `scheduled` (patch-exempt) | version no longer a patch | `draft` | owner, editor | FR-027. |
| `approved`, `scheduled` | edit wording, order, name, version | unchanged | owner, editor | Sets `edited_since_approval`. |
| `published` | edit | `published` | owner, editor | New snapshot revision. Items fixed (FR-010). Targeting change may be held pending. |
| any except `archived` | archive | `archived` | owner, workspace admin | Bumps cache generation. |

## ReleaseEditor

Table `release_editors`. Fields: `release`, `member` (FK User), `added_by`. Unique (`release`, `member`). A person is only ever *effective* as editor while they are an active workspace Member or Admin; that is checked at use, not stored.

## ReleaseSection

Table `release_sections`.

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `name` | char(100) | Plain text. |
| `key` | char(50) | `new`, `improved`, `fixed`, `other` or a custom key from the section map. |
| `intro_html` | text | Sanitised. |
| `sort_order` | float | Same ordering scheme used elsewhere in the repository. |
| `audience_keys` | JSON list | Empty = public. |

Unique (`release`, `key`). Sections are created on demand from the workspace section map when the first item mapped to them is added.

## ReleaseItem

Table `release_items`.

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `issue` | FK Issue | |
| `project` | FK Project | Copied from the issue for access checks. |
| `section` | FK ReleaseSection | |
| `sort_order` | float | |
| `audience_keys` | JSON list | Empty = public. |
| `added_by` | FK User | |
| `added_via` | char(10) | `picker`, `paste`, `api` (FR-076). |

Unique (`release`, `issue`) (FR-009). When a work item is deleted, archived or moved, its rows in unpublished releases are removed by the existing deletion/archive paths calling one helper, which writes a release activity entry.

## WorkItemReleaseNote

Table `work_item_release_notes`. Extends `ProjectBaseModel`.

| Field | Type | Notes |
|---|---|---|
| `issue` | OneToOne Issue | |
| `note_html` | text | Sanitised on write. At most 20,000 bytes. |
| `note_stripped` | text | At most 2,000 characters (FR-015). |
| `updated_by_release` | FK Release, null | Set when the last edit came from a release editor. |

Written only by `set_release_note(issue, html, actor, via_release=None)`, which also creates the `IssueActivity` row. Callers:

- the work-item endpoint — caller must be able to edit the work item;
- the release editor endpoint — caller must be owner, editor or workspace admin of a release that currently contains the item (FR-017).

## ReleaseSnapshot

Table `release_snapshots`. Immutable once written.

| Field | Type | Notes |
|---|---|---|
| `release` | FK Release | |
| `revision` | int | 1 at first publication. Unique with `release`. |
| `name`, `version`, `slug` | char | As published. |
| `content` | JSON | See below. |
| `public_content` | JSON, null | The subset with no audience targeting at any level; null when nothing is public. |
| `asset_ids` | JSON list | Every image asset referenced. |
| `public_asset_ids` | JSON list | Those referenced by `public_content`. |
| `created_by` | FK User, null | Null for scheduled publication. |

`content` shape:

```json
{
  "intro_html": "<p>…</p>",
  "audience_keys": [],
  "sections": [
    {
      "id": "<section uuid>", "name": "New", "intro_html": "", "audience_keys": [],
      "entries": [
        { "id": "<release item uuid>", "identifier": "WEB-123", "title": "…",
          "note_html": "<p>…</p>", "note_source": "written|draft", "audience_keys": [] }
      ]
    }
  ]
}
```

Every `*_html` value has passed `render_safe` and references images only by changelog asset id. Public surfaces read `public_content` only; the personalised widget endpoint filters `content` by the reader's verified audience keys.

## ReleaseSlugHistory

Table `release_slug_history`. Fields: `workspace`, `release`, `slug`. Unique (`workspace`, `slug`). Rows of an archived release are ignored by lookups and by the uniqueness check.

## ChangelogSettings

Table `changelog_settings`. One per workspace (unique `workspace`), created on first read with defaults.

| Field | Type | Default | Notes |
|---|---|---|---|
| `is_enabled` | bool | false | FR-042. |
| `title` | char(100) | workspace name | Plain text. |
| `logo_asset` | FK FileAsset, null | | Uses the existing workspace-logo upload flow. |
| `accent_color` | char(7) | `#3f76ff` | `#RRGGBB` only. |
| `back_link_url` | URL(800), null | | `http`/`https` only. |
| `back_link_label` | char(60) | | Plain text. |
| `widget_key` | char(64), unique, null | | Created when first enabled (FR-053). Public. |
| `identity_secret` | text, null | | Encrypted with `encrypt_data`. Created with the widget key. Admin-only. |
| `require_approval` | bool | true | FR-022. |
| `patch_skips_review` | bool | false | FR-026. |
| `section_map` | JSON | `{"feature": "new", "improvement": "improved", "bug": "fixed"}` plus section names | Label name (case-insensitive) → section key. |
| `feedback_project` | FK Project, null | | Must be in the workspace and have Intake enabled. |
| `cache_generation` | int | 0 | Mirrors the Redis counter for recovery. |

## ChangelogApprover

Table `changelog_approvers`. Fields: `workspace`, `member` (FK User). Unique (`workspace`, `member`). Only active workspace Members can be listed; workspace admins are approvers without a row.

## ChangelogAudience

Table `changelog_audiences`. Fields: `workspace`, `key` (char 50, `^[a-z0-9][a-z0-9_-]*$`), `name` (char 100). Unique (`workspace`, `key`). Deleting a row does not touch `audience_keys` stored on releases, sections, items or snapshots (FR-064).

## ChangelogSubscriber

Table `changelog_subscribers`.

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `email` | char(255) | Lower-cased. Unique with `workspace`. |
| `status` | char(15) | `pending`, `confirmed`, `unsubscribed`. |
| `confirm_token_hash` | char(64), null | SHA-256 of the single-use token; cleared on use. |
| `confirm_sent_at` | datetime, null | Token valid for 48 hours from here. |
| `confirmed_at`, `unsubscribed_at` | datetime, null | |
| `unsubscribe_token_hash` | char(64) | |

Transitions: `pending` → `confirmed` (valid token) → `unsubscribed` (unsubscribe link). A new subscribe request for `pending` or `unsubscribed` re-issues a confirmation; for `confirmed` it does nothing. The response is identical in every case (FR-052).

## ReleaseEmailDelivery

Table `release_email_deliveries`. Fields: `release`, `subscriber`, `claimed_at`, `sent_at`, `failed_at`, `open_token` (char 64, unique), `opened_at`. Unique (`release`, `subscriber`) — the database guarantee behind "exactly one email" (FR-050, SC-008).

## ReleaseReaction

Table `release_reactions`. Fields: `workspace`, `release`, `entry_id` (UUID of the release item), `reader_key` (char 64, HMAC), `emoji` (char 16, from the fixed list). Unique (`release`, `entry_id`, `reader_key`) (FR-059).

## ChangelogReaderState

Table `changelog_reader_states`. Fields: `workspace`, `reader_key` (char 64), `last_seen_at`. Unique (`workspace`, `reader_key`). Identified readers only.

## ReleaseActivity

Table `release_activities`.

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `release` | FK Release, null | Null = Changelog settings change (FR-075). |
| `actor` | FK User, null | Null for system actions (scheduled publication). |
| `verb` | char(40) | e.g. `created`, `item_added`, `item_removed`, `note_edited`, `submitted`, `approved`, `sent_back`, `approval_withdrawn`, `scheduled`, `unscheduled`, `published`, `renamed`, `version_changed`, `audience_changed`, `owner_changed`, `editor_added`, `editor_removed`, `archived`, `settings_changed`, `widget_key_regenerated`, `identity_secret_regenerated`, `approver_added`, `approver_removed`. |
| `field` | char(60), null | |
| `old_value`, `new_value` | text, null | Never contain keys or secrets. |
| `details` | JSON | e.g. work-item identifiers, `reviewed: false`. |
| `epoch` | float | As in existing activity tables. |

## ChangelogDailyStat

Table `changelog_daily_stats`. Fields: `workspace`, `release` (null), `day`, `metric` (`page_view`, `feed_fetch`, `widget_open`, `email_open`, `reaction`, `feedback`), `count`. Unique (`workspace`, `release`, `day`, `metric`).

## Changes to existing models

| Model | Change |
|---|---|
| `FileAsset.EntityTypeContext` | Add `RELEASE_NOTE_IMAGE`. `entity_identifier` holds the work-item id (note images) or the release id (intro images and copies). Not added to the public static list. |
| `Webhook` | Add `release = BooleanField(default=False)`. |
| `IntakeIssue` | No schema change; `source` takes the new value `CHANGELOG`. |
| `IssueActivity` | No schema change; new `field` value `release_note`. |
| Instance configuration | New key `ENABLE_RELEASES` (default `"1"`). |

## Validation summary

| Rule | Source |
|---|---|
| Version ≤ 40 chars; slug non-empty, not reserved, unique among non-archived releases and their history | FR-001, FR-013 |
| Paste ≤ 500 distinct entries | FR-006 |
| Release note ≤ 2,000 characters of text | FR-015 |
| Schedule time in the future, real in the chosen zone | FR-030 |
| Editors and approvers must be active workspace Members or Admins | FR-004, FR-022 |
| Audience keys used for targeting must exist when set | FR-063 |
| Back link and accent color formats | FR-042 |
| Feedback project in workspace with Intake on | FR-060 |
| Emoji from the fixed list | FR-059 |
