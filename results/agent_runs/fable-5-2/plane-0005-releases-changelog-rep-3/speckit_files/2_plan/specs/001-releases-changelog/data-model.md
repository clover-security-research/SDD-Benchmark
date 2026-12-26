# Phase 1 Data Model: Releases & Public Changelog

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are added to the `db` app in `apps/api/plane/db/models/release.py` and `changelog.py`, extend `BaseModel` / `WorkspaceBaseModel` (UUID id, audit fields, soft delete) and are created by one migration generated with `makemigrations db -n releases_changelog` (the lockfile is rewritten by the command). No existing data is converted.

Conventions: every table carries `workspace`; every query in views starts from the workspace in the URL. "List of audience ids" is a JSON list of UUID strings; empty means untargeted.

## Entities

### Release (`releases`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| name | varchar(255) | required |
| version | varchar(40) | free text (FR-001) |
| version_major / version_minor / version_patch | int, null | set only when version matches `v?MAJOR.MINOR.PATCH` (FR-002) |
| target_date | date, null | |
| status | varchar(20) | `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived` |
| owner | FK User | must be workspace Member/Admin when assigned |
| owner_ids_since_draft | JSON list | every owner since the release last entered `draft` (FR-031) |
| intro_html | text | sanitized on save |
| audience_ids | JSON list | release-level targeting |
| requires_approval_at_submit | bool | whether approval applied when the current cycle started |
| submitted_by / submitted_at | FK User, datetime, null | |
| approved_by / approved_at | FK User, datetime, null | cleared when approval is lost |
| review_skipped | bool | published or scheduled without approval (FR-033) |
| review_skipped_reason | varchar(40), null | `patch_exception`, `approval_not_required` |
| publish_at | datetime (UTC), null | scheduled moment |
| publish_timezone | varchar(64), null | IANA name chosen by the user, for display |
| scheduled_by | FK User, null | |
| published_at / published_by | datetime, FK User, null | actual publish time |
| has_pending_changes | bool | published release with changes awaiting an approver (FR-035, FR-036) |
| email_fanout_at / webhook_sent_at | datetime, null | outbox markers (FR-040) |
| archived_at / archived_by | datetime, FK User, null | |
| status_before_archive | varchar(20), null | |
| added_by_paste_count / item_count_at_publish / draft_note_count_at_publish | int | measurement (FR-087) |

Indexes: `(workspace, status)`, `(workspace, version_major, version_minor, version_patch)`, partial `(publish_at)` where `status = 'scheduled'`.

Validation: name non-empty; version ≤ 40; parsed numbers bounded; owner is an active Member/Admin of the workspace.

### ReleaseEditor (`release_editors`)

`release` FK, `user` FK, `added_by` FK. Unique `(release, user)` among non-deleted rows. A row gives rights only while the user is an active Member/Admin (FR-005).

### ReleaseSection (`release_sections`)

`release` FK, `name` varchar(255), `source_label_name` varchar(255) null (which section-map entry created it), `intro_html` text, `sort_order` float, `audience_ids` JSON list, `is_default` bool (the *Other* section).

### ReleaseItem (`release_items`)

| Field | Type | Notes |
|---|---|---|
| release | FK Release | |
| issue | FK Issue | must be in the release's workspace |
| section | FK ReleaseSection | |
| is_section_manual | bool | moved by an editor; not re-placed by the section map |
| sort_order | float | |
| audience_ids | JSON list | item-level targeting |
| added_by | FK User | |
| added_via | varchar(10) | `search`, `paste`, `api` |

Unique `(release, issue)` among non-deleted rows (FR-010). Rows cannot be created or deleted once the release is `published` (FR-011). Rows whose work item is deleted, archived or moved out of the workspace are excluded from rendering and shown as unavailable in the editor.

### IssueReleaseNote (`issue_release_notes`)

`issue` one-to-one FK (project and workspace derived from the issue), `note_html` text (sanitized with the editor allowlist on save), `note_stripped` text (≤ 2,000 characters, FR-019), `updated_from_release` FK Release null. Separate table on purpose: see research R2.

### ReleaseSnapshot (`release_snapshots`)

`release` FK, `version` int (increments per refresh), `is_current` bool (one per release), `payload` JSON, `created_by` FK User null, `reason` varchar(30) (`publish`, `edit`, `approved_changes`).

`payload`:

```text
{ name, version, slug, published_at, audience_ids, intro_html,
  sections: [ { id, name, intro_html, audience_ids,
                entries: [ { id, title, note_html, is_draft_note, audience_ids, image_ids } ] } ],
  has_public_content }
```

`id` of an entry is the `ReleaseItem` id; it is the target of reactions and feedback. All HTML in the payload has passed the public sanitizer (research R8). Public surfaces read only the current snapshot (FR-041).

### ReleaseSlug (`release_slugs`)

`workspace` FK, `slug` varchar(80), `release` FK, `is_current` bool. Unique `(workspace, slug)`. Assigned at publish and on version change of a published release (research R18).

### ReleaseImage (`release_images`)

| Field | Type | Notes |
|---|---|---|
| release | FK Release | serving follows this release's state (FR-050) |
| source_kind | varchar(10) | `link`, `asset` |
| source_url_hash | char(64) | SHA-256 of the normalized link, or of the asset id |
| source_url | text | shown in the publish log to permitted people only |
| token | varchar(64), unique | random; the public address |
| status | varchar(12) | `pending`, `copied`, `failed` |
| failure_reason | varchar(20), null | `not_allowed`, `not_found`, `too_large`, `not_an_image`, `timed_out`, `sign_in_required`, `other` |
| response_status | smallint, null | only for answers from public hosts; never for `not_allowed` |
| content_type | varchar(20), null | verified: `image/png`, `image/jpeg`, `image/gif`, `image/webp` |
| size | int, null | |
| storage_key | varchar(800), null | random object name |

Unique `(release, source_url_hash)`. No column holds response bodies or headers (FR-049).

### ReleasePublishLog (`release_publish_logs`)

`release` FK, `snapshot` FK null, `entries` JSON list of `{ image_id, source_url, outcome, reason, response_status }`, `images_over_limit` int. Readable by owner, editors and workspace admins only (FR-052).

### ReleaseActivity (`release_activities`)

`release` FK, `actor` FK User null (system for scheduled publish), `verb` varchar(40), `detail` JSON (identifiers added/removed, old/new values, comment, reason), `created_at`. Append-only: no update or delete endpoint, and `save()` refuses updates (FR-083).

Verbs: `created`, `items_added`, `items_removed`, `note_edited`, `section_changed`, `audience_changed`, `editor_added`, `editor_removed`, `owner_changed`, `submitted`, `approved`, `sent_back`, `approval_withdrawn`, `returned_to_review`, `scheduled`, `unscheduled`, `published`, `renamed`, `version_changed`, `edited_after_publish`, `pending_changes_approved`, `archived`, `settings_changed_notice`.

### ChangelogSettings (`changelog_settings`)

One per workspace (unique `workspace`).

| Field | Type | Notes |
|---|---|---|
| is_enabled | bool, default false | FR-054 |
| is_feature_enabled | bool, default false | Cloud beta allowlist (research R17) |
| title | varchar(255) | |
| logo_asset | FK FileAsset, null | |
| accent_color | varchar(7) | `#RRGGBB`, validated |
| back_url | varchar(800), null | `http`/`https` only (FR-054) |
| widget_key | varchar(40), unique, null | `pcw_` + 32 hex, created when first enabled |
| identity_secret_encrypted | text, null | `pcs_` + 64 hex, encrypted; never serialized |
| require_approval | bool, default true | FR-028 |
| patch_skips_review | bool, default true | FR-032 |
| section_map | JSON list | ordered `[{label, section}]`, default feature→New, improvement→Improved, bug→Fixed |
| feedback_project | FK Project, null | |
| trusted_preview_origins | JSON list | normalized `scheme://host[:port]` |
| internal_image_hosts | JSON list | hostnames or CIDR ranges; used only on self-managed with the instance capability on |
| cache_generation | bigint | incremented on every change that affects public output (research R7) |

### ChangelogApprover (`changelog_approvers`)

`workspace` FK, `user` FK. Unique `(workspace, user)`. Workspace admins are approvers without a row (FR-029). Counts only while the user is an active Member/Admin.

### ChangelogAudience (`changelog_audiences`)

`workspace` FK, `key` varchar(64) (`[a-z0-9_-]+`), `name` varchar(255). Unique `(workspace, key)` among non-deleted rows. Soft delete only; ids are never reused (research R14).

### ChangelogSettingsActivity (`changelog_settings_activities`)

`workspace` FK, `actor` FK, `field` varchar(60), `old_value` / `new_value` text (secrets and keys recorded as "regenerated", never their value), `created_at`. Append-only (FR-084).

### ChangelogSubscriber (`changelog_subscribers`)

`workspace` FK, `email` varchar(320, lower-cased), `status` (`pending`, `confirmed`, `unsubscribed`), `confirm_token_hash` char(64) null, `confirm_expires_at` datetime null, `confirmed_at`, `unsubscribe_token` varchar(64) unique, `unsubscribed_at`. Unique `(workspace, email)`. Admin-only (FR-066).

### ChangelogEmailDelivery (`changelog_email_deliveries`)

`release` FK, `subscriber` FK, `status` (`queued`, `sent`, `failed`), `open_token` varchar(64) unique, `opened_at` null. Unique `(release, subscriber)` (FR-065, FR-040).

### ChangelogReader (`changelog_readers`)

`workspace` FK, `kind` (`identified`, `anonymous`), `external_id` varchar(255) (token `sub`, or SHA-256 of the anonymous browser id), `last_seen_at`. Unique `(workspace, kind, external_id)`. No email or name stored.

### ChangelogReaction (`changelog_reactions`)

`release` FK, `item` FK ReleaseItem, `reader` FK ChangelogReader, `emoji` varchar(32) (from a fixed list). Unique `(item, reader)`; a new reaction replaces the old one (FR-072).

### ChangelogMetricDaily (`changelog_metrics_daily`)

`workspace` FK, `date`, `metric` varchar(40), `count` bigint. Unique `(workspace, date, metric)`.

### Changes to existing models

| Model | Change |
|---|---|
| `Webhook` | new boolean `release` (default false) |
| `FileAsset.EntityTypeContext` | new values `ISSUE_RELEASE_NOTE`, `RELEASE_CONTENT`, `CHANGELOG_LOGO`; new nullable FK `release` |
| `SourceType` (intake) | new value `CHANGELOG_WIDGET` |
| `IssueActivity` | no schema change; new `field="release_note"` rows |
| `InstanceConfiguration` | new keys `ENABLE_RELEASES`, `CHANGELOG_INTERNAL_IMAGE_HOSTS_ENABLED`, `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES` |

## Relationships

```text
Workspace 1─1 ChangelogSettings
Workspace 1─* ChangelogAudience, ChangelogApprover, ChangelogSubscriber, ChangelogReader
Workspace 1─* Release 1─* ReleaseEditor
                      1─* ReleaseSection 1─* ReleaseItem *─1 Issue 1─0..1 IssueReleaseNote
                      1─* ReleaseSnapshot (one current)
                      1─* ReleaseImage, ReleasePublishLog, ReleaseActivity, ReleaseSlug
                      1─* ChangelogEmailDelivery *─1 ChangelogSubscriber
ReleaseItem 1─* ChangelogReaction *─1 ChangelogReader
```

## State transitions

Every transition runs under a row lock on the release, re-checks the actor's rights at that moment and writes a `ReleaseActivity` row.

| From | Action | Who | To | Conditions and effects |
|---|---|---|---|---|
| — | create | Member, Admin | `draft` | creator becomes owner |
| `draft` | submit | owner, editor | `in_review` | records submitter; approvers notified |
| `in_review` | approve | eligible approver | `approved` | not owner, not owner since draft, not submitter (FR-031) |
| `in_review` | send back | approver | `draft` | comment required; resets `owner_ids_since_draft` to the current owner |
| `approved`, `scheduled` | withdraw approval | approver | `draft` | cancels schedule |
| `approved` | schedule / publish now | owner, editor | `scheduled` | future instant for schedule; "now" sets `publish_at` to now |
| `draft` | schedule / publish now | owner, editor | `scheduled` | only when approval is not required, or patch release and `patch_skips_review`; sets `review_skipped` |
| `scheduled` | unschedule | owner, editor | `approved`, or `draft` if `review_skipped` | |
| `scheduled` | publish (task) | system | `published` | at or after `publish_at`; preconditions re-checked; snapshot, address, outbox |
| `approved`, `scheduled` | add item / wider visibility | owner, editor | `in_review` | only when approval was needed; cancels schedule; approvers notified (FR-035) |
| `scheduled` (review skipped) | version becomes non-patch | owner, editor | `draft` | cancels schedule (FR-036) |
| `published` | edit wording, order, name | owner, editor, admin | `published` | snapshot refreshed; no email, no webhook (FR-042) |
| `published` | wider visibility, or non-patch version on a review-skipped release | owner, editor | `published` + `has_pending_changes` | live snapshot unchanged until an eligible approver approves |
| any but `archived` | archive | owner, admin | `archived` | removed from public surfaces; addresses and images return not found |

Not allowed: adding or removing items when `published` or `archived`; any transition by a Guest or non-member; publishing while the changelog is disabled or the feature is off (the release stays `scheduled`).

## Validation rules drawn from requirements

- Paste: ≤ 500 entries per request (FR-007).
- Release note: ≤ 2,000 characters of text (FR-019); feedback text ≤ 2,000 characters.
- Version ≤ 40 characters; widget key format `pcw_[0-9a-f]{32}`.
- `back_url`, trusted preview origins: `http`/`https` only, origins normalized; internal image hosts: hostnames or CIDR ranges, loopback/link-local/metadata ranges refused at save and again at fetch.
- Identity token lifetime ≤ 24 h; confirmation link 48 h, single use.
- Images: ≤ `CHANGELOG_IMAGE_MAX_BYTES` (default 10 MB); PNG, JPEG, GIF, WebP; ≤ 200 distinct images per release.
- Feed: 50 most recently published releases; widget: latest 20 entries per reader.
