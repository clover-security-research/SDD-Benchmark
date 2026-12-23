# Data Model: Releases and Public Changelog

This model extends the centralized Django domain under `plane.db.models`. Workspace-owned records use UUID keys and existing audit fields. The database constraints below describe invariants the API and migrations must preserve; the API remains responsible for transition and authorization rules.

## Entities

### Release

Workspace announcement and lifecycle aggregate.

- `workspace`: required FK to Workspace.
- `name`: required, max 255 characters.
- `version`: required free text, max 40 characters. A strict `v?MAJOR.MINOR.PATCH` parser supplies numeric sorting and patch-release behavior; invalid semantic syntax remains valid free text.
- `slug`: stable per-workspace public identifier, unique within workspace.
- `target_date`: optional date used for planning and filtering.
- `status`: `draft`, `in_review`, `approved`, `scheduled`, `published`, or `archived`.
- `owner`: required FK to User; creator is assigned at creation.
- `editors`: many-to-many through ReleaseEditor; every editor must be an active Member or Admin of the release workspace.
- `scheduled_at`, `published_at`, `archived_at`: nullable timezone-aware timestamps. `scheduled_at` retains the instant and timezone label chosen by the editor.
- `review_comment`, `reviewed_by`, `reviewed_at`: latest decision details; every decision is also preserved as activity.
- `published_snapshot`: JSON snapshot of current public release content, set on publication and replaced atomically when a published release is edited.
- `published_snapshot_version`: monotonically increasing version for cache invalidation and content consistency.
- `created_by`, `updated_by`, timestamps, and soft deletion: inherited from BaseModel.

**Validation and transitions**:

- A release belongs to exactly one workspace. Its owner and editors must be active members of that workspace.
- Guests cannot create, list, preview, or edit releases.
- `draft → in_review → approved` is the review path. Return sends `in_review → draft` with a comment.
- With approval required, major/minor releases must be approved before scheduling or publishing. A parsed patch with a non-zero patch value may publish or schedule directly from draft.
- Without approval required, eligible drafts may publish or schedule directly.
- Scheduling records an absolute instant and timezone label; only a still-eligible due release can transition `scheduled → published`.
- Unscheduling returns reviewed releases to `approved` and patch bypass releases to `draft`.
- Edits to approved/scheduled releases retain their state and add activity. Published edits replace the current public snapshot without sending a second publication email.
- Only published releases can be archived. Archived content is excluded from all public projections; an archived release page resolves as not found.

### ReleaseEditor

Through relationship between Release and User.

- `release`, `member`, `added_by`, `created_at`.
- Unique constraint on `(release, member)`.
- Validation requires the user to be an active workspace Member or Admin. Owner remains separate and cannot approve their own release.

### ReleaseItem

Unique inclusion of a work item in one release. An Issue may be included in multiple releases.

- `release`: FK to Release.
- `issue`: FK to Issue.
- `section`: FK to ReleaseSection.
- `sort_order`: stable decimal/order value within section.
- `published_snapshot`: frozen item title, identifier, state label, release note, section, audience projection, ordering, and copied image references as of publication.
- `image_copy_status` and diagnostic metadata for source images used by the item note.
- Unique constraint on `(release, issue)`; deleting an item removes only this association.

**Validation**: The issue's project workspace must equal the release workspace. A release editor can add/remove the association and edit its release note without project membership. Batch adds accept at most 500 values, deduplicate resolved issues, and return unresolved inputs individually.

### Issue release note

Add rich-text release note fields to the existing Issue record so the note is available in work-item detail/peek and shared with release editors.

- `release_note_json`: editor document JSON (default empty object).
- `release_note_html`: sanitized/renderable HTML.
- `release_note_text`: plain-text projection for search, counting, and safe fallback.
- Maximum 2,000 characters according to the existing rich-text/plain-text validation boundary.

An empty note shows an unsaved draft composed from the issue title and first description paragraph in the release editor. It does not write contributor-authored content back to Issue until an editor explicitly saves it. Saving from either surface updates the issue activity history.

### ReleaseSection

Ordered section inside one release.

- `release`: FK to Release.
- `name`: required display name.
- `sort_order`: order among sections.
- `introduction_json`, `introduction_html`: optional rich-text section introduction.
- Unique constraint on `(release, normalized_name)`.
- Every ReleaseItem belongs to exactly one section.

The workspace section map associates issue label identifiers with section names. Defaults map `feature → New`, `improvement → Improved`, and `bug → Fixed`; unmatched issues are placed in `Other`. Owners/editors may move items, reorder them and maintain introductions.

### ReleaseActivity

Append-only audit events for release actions.

- `release`: FK to Release.
- `actor`: nullable User FK for system work; required for user actions.
- `event_type`: create, metadata edit, item add/remove, release note edit, section edit/reorder, submit, approve, return, schedule, unschedule, publish, archive, audience change, or image-copy result.
- `target_id`: optional related issue, release item, section or audience identifier.
- `details`: bounded JSON payload containing only needed before/after values and decision comments.
- `created_at`: actor/system event time.

Activity is append-only and records actor and time for the FR-017 events. Do not put subscriber emails, widget credentials, or raw confirmation/identity tokens in details.

### ChangelogSettings

One-to-one workspace configuration, distinct from the deployment/rollout gate.

- `workspace`: unique FK to Workspace.
- `enabled`: workspace administrator's public changelog switch.
- `title`, `logo_asset` or supported logo URL, `accent_color`, optional `back_to_product_url`.
- `approval_required`: defaults true.
- `approvers`: many-to-many through ChangelogApprover; approvers are active workspace Members or Admins.
- `section_map`: validated JSON mapping of workspace label IDs to section names.
- `feedback_project`: nullable FK to a project in the same workspace.
- `internal_image_hosts`: explicit normalized host allowlist for image-copy retrieval.
- `widget_enabled`, `widget_credential_encrypted`, `widget_credential_rotated_at`, `widget_embed_config`.
- Unique workspace constraint.

Regeneration replaces the credential in one transaction and invalidates tokens signed with the previous value. Show the raw credential only in the regeneration response; store it encrypted using the application's protected secret-storage mechanism and never include it in normal settings serialization or logs. The separate release feature availability gate handles rollout (Cloud beta cohorts and the self-managed instance switch).

### ChangelogApprover

Through relationship between ChangelogSettings and User; unique `(settings, member)`. The user must be an active workspace Member or Admin. A release owner cannot approve their own release even if also configured as an approver.

### Audience and AudienceTarget

Workspace-defined customer-reader segment and assignment to release content.

- `Audience`: `workspace`, unique `key`, `display_name`, timestamps. Key is stable and suitable for signed widget identity claims.
- `AudienceTarget`: one target attached to exactly one of `release`, `section`, or `release_item`, plus a many-to-many set of Audience records.
- A database check constraint requires exactly one target FK to be non-null; target and audiences must share the workspace through their owning release/settings.

Untargeted content is public. At a given target, membership in any selected audience qualifies. If a release or section is restricted, that restriction also applies to all contained content.

### Subscriber and ReleaseDelivery

Email opt-in and idempotent publication delivery.

- `Subscriber`: workspace, normalized email, `confirmed_at`, `confirmation_token_hash`, `confirmation_expires_at`, `unsubscribe_token_hash`, `unsubscribed_at`, timestamps.
- Unique active subscriber per `(workspace, normalized_email)`; resubscribe rotates confirmation state and tokens.
- Confirmation token expires after 48 hours. Tokens are random, stored hashed, and are invalid after confirmation or replacement. Unsubscribe is one-click and invalidates future delivery.
- `ReleaseDelivery`: subscriber, release, state (`queued`, `sent`, `failed`), attempt metadata, `sent_at`, timestamps.
- Unique constraint on `(subscriber, release)` ensures at most one delivery record for a publication, including task retries. Email includes only public content from the release snapshot and a per-subscriber one-click unsubscribe token.

### WidgetReaderState, ReleaseReaction and ReleaseFeedback

Persistent customer reader interactions without requiring Plane user accounts.

- `WidgetReaderState`: workspace, keyed digest of stable external reader `sub`, `last_seen_at`; unique `(workspace, reader_digest)`.
- `WidgetEntryRead`: reader state and release entry; unique `(reader_state, entry)`. Entries are the release item entries returned by the widget. Unread counts are computed only from currently published, non-archived entries visible to that reader.
- `ReleaseReaction`: release entry, reader digest or anonymous visitor digest, reaction value, created time; unique by entry plus reader identity, enforcing one reaction per entry. Anonymous reactions use a server-issued opaque visitor token; identified reactions use the validated identity subject digest.
- `ReleaseFeedback`: release entry, reader digest, external requester display/email metadata where supplied, body, created time, and FK to the created Issue. Each feedback record links the new issue back to its release entry.

Identity tokens are signed by the customer backend using the generated workspace credential, include `workspace`, stable external `sub`, audience keys, `iat`, and `exp`, and expire within 15 minutes. Audience keys are validated against current workspace audiences. The signing credential is never sent in embed JavaScript; only a signed, short-lived identity token is used by the widget.

## Relationships

```text
Workspace 1 ── * Release 1 ── * ReleaseItem * ── 1 Issue
    │                 │              │
    │                 ├── * ReleaseEditor ── 1 User
    │                 ├── * ReleaseSection
    │                 └── * ReleaseActivity
    ├── 1 ChangelogSettings ── * ChangelogApprover ── 1 User
    ├── * Audience 1 ── * AudienceTarget ── (Release | ReleaseSection | ReleaseItem)
    ├── * Subscriber 1 ── * ReleaseDelivery ── 1 Release
    └── * WidgetReaderState ── * WidgetEntryRead / ReleaseReaction / ReleaseFeedback
```

## Indexing and consistency

- Index releases by `(workspace, status, target_date)` and `(workspace, version)`; query recent public releases by `(workspace, published_at)` with an archived/status filter.
- Index release items by `(release, section, sort_order)` and enforce the release/issue uniqueness constraint.
- Index due publication by `(status, scheduled_at)` and lock due rows during publication. Use bounded batches and `transaction.on_commit` for external work.
- Index subscriber delivery state and enforce unique delivery identity in the database; serialize retries against the unique delivery record.
- Index audience key by workspace and public lookup keys by workspace/slug.
- Keep public response caching disabled for preview and audience-personalized widget responses; cache public-only projections only with keys that include the snapshot version.

