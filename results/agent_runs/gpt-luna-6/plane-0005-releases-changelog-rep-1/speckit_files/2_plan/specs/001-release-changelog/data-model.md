# Data Model: Releases & Public Changelog

All records are workspace-scoped directly or through their parent release. Use the existing UUID/audit model conventions in `apps/api/plane/db/models/base.py`. Store instants in UTC (`USE_TZ = True`); preserve the submitted IANA timezone where it is needed for schedule display. Names below describe domain records and may be split across Django model files during implementation.

## Entities

### Release

Workspace-level release workflow and public identity.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key, inherited convention |
| `workspace` | FK Workspace | Required; workspace scope for all access |
| `name` | string | Required |
| `version` | string | Required, maximum 40 characters; free text |
| `target_date` | date, nullable | Optional planning/filter field |
| `owner` | FK User | Required; creator is initial owner |
| `status` | enum | `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived` |
| `publish_at` | datetime, nullable | Scheduled UTC instant; only set for a scheduled release |
| `publish_timezone` | IANA timezone string, nullable | Retained for editor display and DST interpretation |
| `approved_at`, `approved_by` | datetime/FK User, nullable | Latest approval decision; history is in `ReleaseActivity` |
| `published_at` | datetime, nullable | Actual publication time |
| `public_slug` | string, nullable | Unique per workspace; version-derived at first publication and retained after version corrections |
| `snapshot_revision` | integer | Incremented when published content is intentionally refreshed |
| `snapshot_updated_at` | datetime, nullable | Time active public snapshot was generated |
| `created_at`, `updated_at`, `created_by`, `updated_by` | audit fields | Inherited audit convention |

**Relationships**: one workspace; one owner; many editors through `ReleaseEditor`; many sections, release items, activity records, and target audiences; one active `ReleaseSnapshot` after publication.

**Validation/state rules**:

- Owner and editors must be active workspace Members or Admins; Guests cannot access releases.
- Release item workspaces must match the release workspace. Project membership is not required for item association or release-editor note changes.
- `draft -> in_review -> approved` applies when approval is required. An eligible parsed patch (`patch > 0`) may publish or schedule directly from draft. With approval disabled, eligible releases can follow the configured direct path.
- `scheduled` is private until its publication task succeeds at or after `publish_at`; an unscheduled approval-required release returns to `approved`, while a direct-publish patch returns to `draft`.
- Published content is read from the active snapshot, not live issue fields. A release edit refreshes the active snapshot in the same transaction as the release edit.
- Archiving removes the release from public surfaces; the public endpoint returns unavailable for its canonical URL.
- Parse semantic versions with an optional `v` prefix. Keep malformed versions unchanged and sort them after parsed versions, then by target date and stable creation/ID order.

### ReleaseEditor

Join record linking a release and an editor User. Unique on `(release, user)`. Validate that the user is an active workspace Member or Admin. Ownership transfer updates `Release.owner` and records an activity event; the previous owner can remain an editor if explicitly retained.

### ReleaseSection

An ordered grouping belonging to one release.

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release | Required |
| `name` | string | Required; initial names derive from the workspace section map, with `Other` fallback |
| `position` | integer | Non-negative order within release |
| `introduction` | rich-text JSON/text | Optional; sanitize/render with Plane's shared editor pipeline |
| `target_audiences` | M2M Audience | Empty means untargeted at section level |

Section-to-release order must be deterministic. Deleting or reordering a section must preserve or explicitly reassign its release items.

### ReleaseItem

Association between a release and a Plane issue (work item).

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release | Required |
| `issue` | FK Issue | Required; same workspace as release |
| `section` | FK ReleaseSection, nullable | Must belong to the same release |
| `position` | integer | Non-negative order within section/release |
| `target_audiences` | M2M Audience | Empty means untargeted at item level |
| `added_by` | FK User | Required for audit attribution |
| `created_at`, `updated_at` | datetime | Audit convention |

Unique on `(release, issue)`; an issue may appear in multiple releases. Removal is allowed until that release is published. Effective visibility is restricted by any audience targeting on the release, section, or item; the reader must match at least one audience for each targeted ancestor/content record.

### Work-item Release note

An optional rich-text field on the existing Issue model (or its canonical work-item detail model). Validate a maximum of 2,000 characters using normalized plain text extracted from the editor document. Contributors with existing issue-edit permission may edit it in item detail/peek. Release owners/editors may edit the same field for items on their release without project membership. Record those changes in the existing issue activity history with actor, time, and release context.

### ReleaseSnapshot

One active publication snapshot per Release, replaced atomically only when a published release is intentionally edited.

| Field | Type | Rules |
|---|---|---|
| `release` | one-to-one FK Release | Required |
| `revision` | integer | Matches `Release.snapshot_revision` |
| `schema_version` | integer | Allows snapshot format evolution |
| `content` | JSON | Public rendering payload: display name/version, ordered sections, item identifiers/titles/states/assignees/labels/notes/images, target rules, canonical slug |
| `captured_at` | datetime | Snapshot creation time |

The snapshot contains source item presentation fields as they stood at publication. It must not be mutated by ordinary Issue edits. Audience metadata is retained so the widget can apply authorization before serializing content. Public page/feed/email serializers remove targeted nodes before output.

### ChangelogSettings

One-to-one with Workspace. Stores `enabled`, `title`, logo asset/reference, accent color, optional return-to-product URL, approval-required flag (default `true`), approver membership links, section map, feedback project, widget identifier, public identity-verification key, and internal image host allow-list. Validate URL/color/host values, workspace ownership of related assets/projects, and uniqueness of section map keys and audience keys. Generate an RS256 key pair at credential setup/rotation, store the public key, and disclose the private key once so the customer's backend can sign tokens.

The widget credential is represented as a rotatable pair: an embed identifier safe to place in iframe configuration and a private RS256 signing key retained by the customer. Plane stores the matching public verification key. Regeneration changes the identifier/key pair immediately; tokens signed by the previous private key are rejected.

### Audience

Workspace-defined group with `workspace`, unique `key`, and `display_name`. The key is the stable integration claim; the display name is for administration. A release, section, or release item can target multiple audiences. Audience claims in reader tokens are key strings and are resolved only within the selected workspace.

### ReleaseActivity

Append-only event record with `release`, `actor` (nullable for system actions), `action`, `occurred_at`, and structured `details`. Cover creation, owner/editor changes, item changes, note edits, section changes, submission, approval/return and comment, schedule/unschedule, publish, name/version correction, snapshot refresh, and archive. Do not place secret credentials or full private audience payloads in activity details.

### Subscriber

Workspace subscriber record with normalized `email`, `confirmation_token_hash`, `confirmation_expires_at`, `confirmed_at`, `unsubscribed_at`, and audit timestamps. Unique active normalized email per workspace. Confirmation is valid for 48 hours; store token hashes rather than usable links. Unconfirmed or unsubscribed rows are excluded from delivery.

### SubscriberDelivery

Durable idempotency record linking `Subscriber` and `Release`, unique on `(subscriber, release)`, with state (`pending`, `sent`, `failed`), attempt count, last error, and `sent_at`. The task sends no targeted content and does not send a second email after successful delivery.

### ReaderEntryRead

Per-workspace external reader identity and entry/release read marker, keyed by an opaque normalized `reader_id` hash plus published entry identifier. Used to calculate per-reader unread counts; do not expose identity claims in public responses. Expired tokens cannot update read state.

### ReaderReaction

Reaction on a published release entry with emoji, anonymous/identified reader key hash, and creation time. Enforce at most one reaction per reader per entry with a unique constraint; public counts aggregate only eligible, non-targeted reactions, while widget counts are audience-filtered.

### ReaderFeedback

Accepted feedback submission with reader identity/contact, workspace, release and optional entry, and created Plane issue reference. Validate an unexpired identified-reader token, a configured feedback project in that workspace, and an in-workspace release. Deduplicate only according to request idempotency key; do not accept feedback from anonymous readers.

### ReleaseImageCopy

Tracks a source image URL and its copy state for editor diagnostics: owning release/section/item note reference, source URL, allowed-host classification, status (`pending`, `copied`, `failed`), copied `FileAsset` reference, HTTP response status, and bounded response detail. Run copies asynchronously through existing URL security validation. Retain the source link on failure; never include unrestricted fetch response bodies in editor diagnostics.

## Identifier Resolution and Constraints

- A pasted identifier is resolved by workspace project identifier plus issue sequence; a pasted Plane link is parsed and resolved to an issue. Resolve all entries independently, deduplicate successful issue IDs, cap input at 500 entries, and return per-entry outcomes so a bad reference does not roll back successful additions.
- Bulk association must use a transaction for each accepted item or a single transaction after validation, with database uniqueness preventing duplicates within a release. Cross-workspace items are reported unresolved.
- All public queries use the active snapshot and require changelog enabled, status `published`, not archived, and `published_at <= now`. Public surfaces never load unpublished content via a broad queryset.
- Widget responses validate the workspace widget identifier and, when present, the signed reader token and expiration. Apply audience filtering on the server before constructing the response.
- Activity and email/webhook dispatch occur after database commit. Publication, subscriber delivery, image-copy completion, and webhook delivery tasks are idempotent under retry.
