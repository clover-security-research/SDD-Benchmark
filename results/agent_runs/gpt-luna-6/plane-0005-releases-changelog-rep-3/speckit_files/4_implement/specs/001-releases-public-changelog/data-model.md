# Data Model: Releases and Public Changelog

This design extends the existing Django models in `apps/api/plane/db/models/` and stores records in the existing PostgreSQL database. Workspace-owned records use the current UUID/audit model conventions. Names below describe logical models; field names can follow the repository's existing snake_case style.

## Entities

### Release

Workspace announcement and lifecycle owner.

- `workspace` → Workspace (required); `owner` → User (required); editors → active workspace Members/Admins through `ReleaseEditor`.
- `name` (required), `version` (free text, max 40), `target_date` (nullable), `status` (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`).
- `publish_at` (nullable UTC instant), `publish_timezone` (IANA timezone used to display/edit the selected local time).
- `submitted_at`, `approved_at`, `approved_by`, `approval_comment`, `published_at`, `archived_at` (nullable lifecycle metadata).
- `audience_keys` (workspace-validated list; empty means public), `published_snapshot` (sanitized JSON rendering of sections and items at the last publication/update), `first_published_at` (stable for resend prevention).
- `version_parse` is derived from the supported full `MAJOR.MINOR.PATCH` pattern with optional `v`; incomplete/unparseable values remain free text and sort after parsed versions.
- Validation: owner and editors must be active workspace Members/Admins; version has at most 40 characters; transitions follow lifecycle rules; publication snapshot changes only on publication or an authorized edit of an already published release.

### ReleaseEditor

Join entity for delegated release editing.

- `release` → Release; `member` → User; `invited_by` → User.
- Unique active `(release, member)`; member must be an active workspace Member/Admin. Workspace Admins can edit without a join row.
- Ownership transfer updates `Release.owner` and creates a release activity row.

### ReleaseSection

Ordered named section within a release.

- `release` → Release; `name`, `introduction` (rich text), `position`, `audience_keys`.
- Validation: section names and target audience keys are bounded and belong to the release workspace; positions are deterministic within a release.

### ReleaseItem

Association between a release and a work item, reusable across releases.

- `release` → Release; `issue` → Issue; `section` → ReleaseSection (nullable for Other/default); `position`; `added_by` → User; `audience_keys`.
- `published_snapshot` (JSON, nullable) records public-facing identifier, title, state, assignees, labels, note content, and copied asset references as of publication.
- Unique `(release, issue)` prevents duplicate inclusion in one release while allowing the same Issue in other releases.
- An item can be removed before publication; removal or note/order/section changes are recorded in activity. Pasted resolution accepts at most 500 entries, deduplicates valid workspace items, and returns unresolved inputs without attaching them.

### Issue Release note

Add `release_note_json` and `release_note_html` (or equivalent editor document and rendered form) to the existing Issue model.

- Rich-text content capped at 2,000 user-visible characters after normalization; empty content is allowed and triggers the clearly labeled title/first-description-paragraph draft in the release editor.
- Only users with normal issue edit permission or authorized release owner/editor/Admin can update it. Release-based edits still create an `IssueActivity` row with actor and timestamp.
- Draft generation is presentation data, not a persisted change to the Issue note.

### ChangelogSettings

One-to-one workspace configuration.

- `workspace`; `enabled`; `title`; `logo_asset` (nullable FileAsset); `accent_color`; `return_url`.
- `approval_required` (default true); `approvers` → workspace Members/Admins.
- `section_map` (label identifier to section name); `feedback_project` (nullable destination); `allowed_internal_image_sources` (validated host/source list).
- Widget access configuration: current public `widget_key` identifier embedded in the snippet; private `widget_identity_key_digest`; `widget_key_generation`; and key creation/rotation metadata. The private identity key is shown only at generation and never returned by ordinary settings reads. A widget request with a prior public key is rejected immediately after rotation.
- Validation: settings changes require workspace Admin; approvers must be active Members/Admins; return URL and image source entries are validated; map entries reference valid workspace labels or supported default label keys.

### Audience

Workspace-defined targeting cohort.

- `workspace`, `key` (unique within workspace), `display_name`.
- Targeting is represented on Release, ReleaseSection, and ReleaseItem as validated audience keys. A record with no keys is untargeted. A section/item is eligible in the widget only if the reader matches its own keys and all ancestor targeting restrictions.
- Audience definitions are manageable by workspace Admins; keys referenced by content must exist in the same workspace.

### ReleaseActivity

Append-only release history.

- `release`, `actor` (nullable for automated publication), `action`, `created_at`, `details` JSON.
- Records creation, ownership/editor changes, item/section/note edits, submission, approval/return, schedule/unschedule, publication, name/version changes, and archive. Details contain safe identifiers and concise changed values, not copied secrets.

### ReleaseSubscriber and ReleaseAnnouncement

Double-opt-in subscription and delivery deduplication.

- Subscriber: `workspace`, normalized `email`, `status` (`pending`, `confirmed`, `unsubscribed`), hashed confirmation token and expiry, hashed unsubscribe token, confirmation/unsubscribe timestamps.
- Unique active email per workspace; confirmation expires after 48 hours. Only confirmed subscribers are eligible for announcements.
- Announcement: `release`, `subscriber`, `queued_at`, `sent_at`, delivery status/error metadata; unique `(release, subscriber)` ensures retry-safe single delivery. Targeted sections/items are omitted from announcement rendering.

### ReleaseReaderState, ReleaseReaction, ReleaseFeedback

Reader activity for the widget.

- Reader state: `workspace`, pseudonymous `reader_key` digest, `last_seen_at`; unread count is computed from eligible published entries after the watermark (or materialized if needed for the latency target).
- Reaction: `release_item`, `reader_key` digest, reaction value, `is_anonymous`, timestamps; unique `(release_item, reader_key)` enforces one active reaction per reader/entry. Anonymous browser identifiers are random and scoped to the workspace.
- Feedback: entry/release references, customer name/email when supplied, message, resulting feedback Issue reference, and creation time. Creation is allowed only for verified readers when a feedback destination is configured.
- Reader keys are pseudonymous and must not be exposed in public reaction counts or analytics responses.

## Relationships

```text
Workspace ──1:1── ChangelogSettings
Workspace ──1:N── Release ──1:N── ReleaseSection
                         ├──1:N── ReleaseItem ──N:1── Issue
                         ├──1:N── ReleaseActivity
                         ├──N:M── ReleaseEditor ──N:1── User
                         └──1:N── ReleaseAnnouncement ──N:1── ReleaseSubscriber
ChangelogSettings ──N:M── Approver(User)      Workspace ──1:N── Audience
ReleaseItem ──1:N── ReleaseReaction           ReleaseItem ──1:N── ReleaseFeedback
Issue ──1:1 fields── Release note JSON/HTML
```

## Lifecycle and Publication Rules

```text
draft ──submit (when approval applies)──> in_review ──approve──> approved ──schedule──> scheduled ──due──> published
  │                                           │                    │                       │
  ├──publish/schedule (patch or approval off)─┴────────────────────┘                       └──edit: refresh snapshot
  └──patch unschedule returns to draft; otherwise unschedule returns to approved
published ──owner/Admin archive──> archived
in_review ──return with comment──> draft
```

The version exception applies only when the entire supported version parses and patch is non-zero. A schedule stores UTC plus its IANA timezone. Due publication is an atomic status transition; the public API only returns `published` records whose `published_at` is at or before the current time. Archiving removes the release from pages, feeds, and widget queries and makes its public release URL return not found.

## Integrity and Query Notes

- Add database indexes for workspace/status/date, published timestamp, release/position, and the unique relationship constraints above.
- Apply workspace equality checks in serializers/services for every cross-entity relationship, including Issue, Audience, approver, feedback destination, and uploaded asset.
- Public rendering reads only the stored snapshot, never live Issue fields. Filter by audience before serialization, not in the browser.
- Keep subscriber sends and webhook dispatch after commit; use unique rows/status transitions to make Celery retries safe.
