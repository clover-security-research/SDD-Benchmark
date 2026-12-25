# Data Model: Releases & Public Changelog

All tables extend `BaseModel` (UUID pk, created/updated, soft delete via `deleted_at`) unless noted. Workspace-scoped tables carry `workspace` FK. Names are provisional; the migration is generated with `makemigrations db -n releases_*`.

## Release
| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| name | char(255) | editable always |
| version | char(40) | free text (FR-001) |
| version_major/minor/patch | int, null | parsed (`vX.Y.Z` / `X.Y.Z`); null when unparsable (FR-002) |
| slug | char | unique `(workspace, slug)` where not deleted (FR-010, R15) |
| target_date | date, null | |
| status | enum `draft,in_review,approved,scheduled,published,archived` | change only via workflow module |
| status_before_archive | enum, null | for restore to `published` |
| owner | FK User | |
| submitted_by | FK User, null | blocks self-approval (D11) |
| approved_by / approved_at | FK User, ts | |
| scheduled_at / scheduled_timezone | ts UTC, char | |
| published_at / published_by | ts, FK | |
| overdue_at | ts, null | D8 |
| audiences | M2M ChangelogAudience (via JSON of keys) | release-level targeting |
| intro | JSON/HTML | optional |

**Validation**: version ≤ 40 chars; scheduled_at must be in the future and a valid local time; status transitions per workflow module. **Indexes**: `(workspace,status)`, `(workspace,published_at desc)`, `(workspace,version_major,version_minor,version_patch)`.

## ReleaseEditor
`release` FK, `user` FK, unique `(release,user)`. Only workspace Members/Admins (not Guests).

## ReleaseSection
`release` FK, `key` (e.g. `feature`, `custom-…`), `title`, `intro` (HTML), `sort_order`, `audiences` (list of audience keys).

## ReleaseItem
`release` FK, `issue` FK Issue, `section` FK ReleaseSection null (null = derive from labels), `sort_order`, `added_by` FK, `audiences`, `accepted_draft` bool (D6/FR-016: description-derived text accepted). Unique `(release,issue)` while not deleted. An issue can be in any number of releases (FR-006). Removal blocked once release is `published`.

## Issue additions
`release_note_json` (JSON), `release_note_html` (text), `release_note_stripped` (text, ≤2000 chars enforced). Changes written to `IssueActivity` (field `release_note`).

## ReleaseActivity
`release`, `actor` (FK, null for system), `verb` (create, update, rename, version_change, item_add, item_remove, note_edit, submit, approve, send_back, schedule, unschedule, publish, archive, restore, overdue, targeting_change), `old_value`, `new_value`, `comment`, `issue_identifier` (for item events), `created_at`. Append-only.

## ReleasePublishedSnapshot
`release` OneToOne, `version_no` (incremented on edit-after-publish), `content` JSON (sections → entries → sanitised HTML + audiences + images), `public_content` JSON (untargeted projection, precomputed), `generated_at`.

## ReleasePublishLog
`release`, `image_url_redacted`, `http_status`, `outcome` (`copied|failed|skipped`), `reason` (short text), `asset` FK FileAsset null. No response bodies.

## ChangelogSettings (one per workspace)
`workspace` OneToOne, `is_enabled`, `title`, `logo_asset` FK, `accent_color`, `back_to_product_url`, `section_map` JSON (label name → section title; default feature/improvement/bug), `require_approval` (default true), `approvers` M2M User (Members), `feedback_project` FK null, `widget_key` (unique, indexed), `identity_secret`, `internal_image_hosts` JSON (hosts/CIDRs; writable only if self-managed), `cache_version` int.

## ChangelogAudience
`workspace`, `key` (slug, unique per workspace), `display_name`.

## ChangelogSubscriber
`workspace`, `email` (lowercased), `status` (`pending|confirmed|unsubscribed`), `confirm_token_hash`, `confirm_sent_at`, `confirmed_at`, `unsubscribe_token_hash`. Unique `(workspace,email)`.

## ReleaseEmailDispatch / ReleaseEmailSend
Dispatch: `release` unique marker (publish emitted once). Send: `(release, subscriber)` unique, `sent_at`, `opened_at` (FR-050).

## ChangelogReaction
`workspace`, `release`, `entry_key` (section/item key in snapshot), `emoji`, `reader_key` (`user:<sub>`/`anon:<uuid>`). Unique `(release,entry_key,reader_key)`.

## ChangelogReadState
`workspace`, `reader_key`, `last_seen_at`. Unique `(workspace,reader_key)`.

## ChangelogPreviewCode
`workspace`, `created_by`, `code_hash`, `expires_at` (≤1 h).

## Relationships / state transitions
```
Release 1─* ReleaseItem *─1 Issue
Release 1─* ReleaseSection 1─* ReleaseItem
Release 1─1 ReleasePublishedSnapshot ; 1─* ReleasePublishLog ; 1─* ReleaseActivity
Workspace 1─1 ChangelogSettings ; 1─* ChangelogAudience ; 1─* ChangelogSubscriber

draft ─submit→ in_review ─approve→ approved ─schedule→ scheduled ─(time)→ published
draft ─publish (patch or approval off)→ published ; draft ─schedule (patch/approval off)→ scheduled
in_review ─send back→ draft ; scheduled ─unschedule→ approved|draft(patch)
approved|scheduled ─add item / change targeting→ in_review (schedule cancelled)
published ─archive→ archived ─restore→ published
```
