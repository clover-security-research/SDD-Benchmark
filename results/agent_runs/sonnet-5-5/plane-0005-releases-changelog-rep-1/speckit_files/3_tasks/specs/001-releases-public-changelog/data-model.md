# Data Model: Releases & Public Changelog

All models extend `BaseModel` (UUID pk, audit fields, soft delete) and live in `apps/api/plane/db/models/release.py` unless noted. Single migration `releases_initial` (+ `Issue` columns).

## Issue (existing, changed)
| Field | Type | Notes |
|---|---|---|
| release_note | TextField (html), default `""` | ≤ 2,000 plain-text chars (serializer-validated) |
| release_note_stripped | TextField null | for search |

## Release
| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| name | CharField(255) | editable always |
| version | CharField(40) | free text |
| version_major/minor/patch | int null | parsed, null if unparsed |
| slug | SlugField | unique per workspace (`UniqueConstraint(workspace, slug)` where not deleted) |
| status | choice | `draft, in_review, approved, scheduled, published, archived` |
| owner | FK User | |
| target_date | DateField null | |
| publish_at | DateTime null (UTC) + publish_timezone CharField | scheduled time |
| published_at | DateTime null | set at publish |
| first_submitted_at | DateTime null | A5 patch-rename guard |
| approved_by / approved_at | FK User null / DateTime null | |
| send_back_comment | TextField blank | visible to editors |
| audiences | ArrayField(CharField) | whole-release targeting; empty = public |
| snapshot | JSONB null | frozen public payload |
| snapshot_version | PositiveInt | bumped on publish/edit |
| archived_at | DateTime null | |

Indexes: `(workspace, status)`, `(status, publish_at)` partial where status=`scheduled` (beat scan), `(workspace, slug)`.

### State transitions
```
draft --submit--> in_review --approve--> approved --schedule--> scheduled --due--> published
  ^                  |  send_back(comment)                 |  unschedule -> approved (draft if patch)
  +------------------+                                    approved --publish now--> published
draft --publish/schedule (patch, or approval off)--> published/scheduled
any --archive (owner/admin)--> archived
```
Rules: owner cannot approve own release; editing notes in `approved|scheduled` keeps state; published edits refresh snapshot, no state change; publish is CAS-guarded (see research R5).

## ReleaseEditor
`release` FK, `user` FK; unique `(release, user)`. Users must be workspace Member/Admin.

## ReleaseSection
`release` FK, `key` (section-map key, e.g. `New`), `name`, `intro` text, `sort_order` float, `audiences` ArrayField. Unique `(release, name)`.

## ReleaseItem
`release` FK, `issue` FK Issue, `section` FK ReleaseSection null (null = auto-grouped by label), `sort_order` float, `audiences` ArrayField, `note_override` — not used (the note lives on the Issue). Unique `(release, issue)` (soft-delete aware). Removable until published (FR-006).

## ReleaseActivity
`release` FK, `actor` FK null, `verb` choice (create, item_added, item_removed, note_edited, submit, approve, send_back, schedule, unschedule, publish, rename, version_change, archive, …), `field`, `old_value`, `new_value`, `comment`, `created_at`.

## ReleasePublishLog
`release` FK, `kind` (`image_copy`, `email`, `snapshot`), `url` text, `status` (int/str), `excerpt` CharField(200) — truncated to 200 bytes, `created_at`. Readable only by owner, editors and admins.

## ChangelogSettings (one per workspace; `OneToOne Workspace`)
| Field | Notes |
|---|---|
| is_enabled | bool default false |
| title, logo (FK FileAsset null), accent_color, back_link_url | branding (URL validated http/https) |
| require_approval | bool default true |
| approvers | M2M User (Members; Admins implicit) |
| section_map | JSONB `{label_name: section_name}`; default feature→New, improvement→Improved, bug→Fixed, else Other |
| feedback_project | FK Project null (Intake must be enabled) |
| internal_image_hosts | ArrayField text (hostnames, IPs, CIDRs), validated |
| widget_key | CharField unique; stored as hash + shown once-visible to admins |
| identity_secret | encrypted text; separate from widget key (A3) |

## ChangelogAudience
`workspace` FK, `key` SlugField, `name`; unique `(workspace, key)`. Deleting an audience **soft-deletes** it but its key stays in targets, so content stays restricted (US8.2): visibility check treats any target key not in the reader's verified audiences as restricted, regardless of audience existence.

## ChangelogSubscriber
`workspace` FK, `email` (lowercased), `status` (`pending, confirmed, unsubscribed`), `confirm_sent_at`, `confirmed_at`, `unsubscribed_at`; unique `(workspace, email)`. Tokens are signed, not stored.

## ChangelogEmailDelivery
`release` FK, `subscriber` FK, `status` (`pending, sent, failed`), `sent_at`; unique `(release, subscriber)` — enforces one email per release.

## ChangelogReaction
`release` FK, `entry_key` (snapshot entry id), `reader_key` (`u:<verified uid>` or `a:<anon client id>`), `emoji` (allowlisted); unique `(release, entry_key, reader_key)`; changing emoji updates the row.

## ChangelogReadState
`workspace` FK, `reader_key`, `last_seen_at`; unique `(workspace, reader_key)`; unread = published entries after `last_seen_at` visible to reader.

## Asset link
`FileAsset.EntityTypeContext` gains `RELEASE_NOTE_IMAGE`; stored copies reference `workspace` and are served through the existing asset path.

## Snapshot shape
See [contracts/events.md](./contracts/events.md).

## Validation summary
- name required; version ≤ 40; paste ≤ 500 entries (all-or-nothing reject on 501); release note ≤ 2,000 chars; accent color hex; emoji allowlist; audiences keys must match `^[a-z0-9_-]{1,50}$`.
