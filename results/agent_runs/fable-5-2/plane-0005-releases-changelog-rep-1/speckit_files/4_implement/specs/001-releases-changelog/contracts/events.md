# Contract: Events, email and activity

## `release.published` webhook

Delivered through the existing workspace webhook mechanism (`plane/bgtasks/webhook_task.py`): same signing header, retries, logs and outbound-address protections. A webhook receives it when its new `release` toggle is on. Destinations are only those configured by the workspace's admins.

**Fires**: once, after the transaction that first publishes a release commits — whether published immediately or by the scheduler. **Does not fire** on update (refresh), rename, version change or archive.

```text
{
  "event": "release",
  "action": "published",
  "webhook_id": uuid,
  "workspace_id": uuid,
  "data": {
    "id": uuid,
    "name": string,
    "version": string,
    "published_at": timestamp,
    "public_url": string | null,          # null when the release is targeted as a whole
    "is_targeted": bool,
    "published_under_patch_exemption": bool
  }
}
```

The payload carries no note content, work-item data or member data.

## Subscriber email

| Email | When | Content |
|---|---|---|
| Confirm subscription | A new, re-subscribing or (at most once per 24 h) still-pending address is submitted | Changelog title, a link to the Space confirmation page (valid 48 h, single use) |
| Release published | After first publication of a release that has public content and is not targeted as a whole; one per confirmed subscriber | Release name, version, the anonymous projection of the snapshot (sections, notes, Plane-hosted images), link to the release page, unsubscribe link; headers `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` |

Never sent: before the publish moment; on update, rename or archive; to pending or unsubscribed addresses; for content targeted to an audience. Templates live in `apps/api/templates/emails/changelog/` and are sent with the existing instance email configuration.

## In-app notifications

| Event | Recipient |
|---|---|
| Release submitted for review | Approvers who are eligible to approve it |
| Approved / sent back (with comment) | Owner and editors |
| Scheduled release could not publish (changelog off; no longer eligible) | Owner |
| Published by the scheduler, with any failed images | Owner and editors |

## Release activity verbs

Each row: `actor`, `created_at`, `verb`, optional `field`, `old_value`, `new_value`, `issue_identifier`, `comment` (FR-069).

| Verb | Extra data |
|---|---|
| `created` | |
| `item_added` | `issue_identifier`, `new_value` = `picker` / `paste` / `api` |
| `item_removed` | `issue_identifier`; `comment` = `work_item_deleted` when automatic |
| `note_edited` | `issue_identifier`, old/new note |
| `draft_accepted` | `issue_identifier` (or `comment` = `bulk`, with count) |
| `pending_update_accepted` / `pending_update_ignored` | `issue_identifier` |
| `intro_edited`, `section_added`, `section_edited`, `section_removed`, `item_moved` | old/new values |
| `owner_changed` | old/new user; `comment` = `transfer` / `admin_reassign` |
| `editor_added`, `editor_removed` | user |
| `submitted`, `withdrawn` | |
| `approved` | `new_value` = content digest |
| `sent_back` | `comment` |
| `approval_reset` | `comment` = reason (`item_added`, `audience_widened`, `version_no_longer_patch`, `approval_now_required`) |
| `scheduled` | `new_value` = instant + zone; `comment` = `patch_exemption` when applicable |
| `unscheduled` | |
| `published` | `comment` = `patch_exemption` / `scheduler` when applicable |
| `updated` | snapshot revision |
| `update_review_requested`, `update_review_approved` | |
| `name_changed`, `version_changed`, `target_date_changed` | old/new values |
| `audience_changed` | level (`release` / `section` / `item`), old/new audience keys |
| `archived` | |

## Work-item activity

Release-note edits — from the work item or from a release editor — add an `IssueActivity` row with `field = "release_note"`, the acting person as `actor`, and old/new text. It is rendered in the existing work-item activity list.

## Changelog settings audit

`ChangelogSettingsActivity` rows for every settings change (FR-066): field, old/new value, actor, time. For `widget_key` and `identity_secret` only the fact of regeneration (and, for the secret, each reveal) is recorded.
