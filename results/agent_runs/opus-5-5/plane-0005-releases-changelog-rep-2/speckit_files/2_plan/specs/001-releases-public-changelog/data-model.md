# Data Model: Releases & Public Changelog

**Feature**: `001-releases-public-changelog` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are Django models in the `db` app (`apps/api/plane/db/models/release.py` and `apps/api/plane/db/models/changelog.py`), created by **one** migration (`makemigrations db -n releases_public_changelog`), which also rewrites `apps/api/migrations_lockfile.txt`. Unless stated otherwise, models inherit `BaseModel` (UUID `id`, `created_at`, `updated_at`, `created_by`, `updated_by`, soft-delete `deleted_at`) or `WorkspaceBaseModel` (adds `workspace` FK and `project` nullable FK — `project` is unused here). Uniqueness constraints follow the repository pattern: a partial `UniqueConstraint(..., condition=Q(deleted_at__isnull=True))`.

Notation: `?` = nullable. Workspace roles: Admin 20, Member 15, Guest 5.

---

## 1. Changes to existing models

### 1.1 `Issue` (`apps/api/plane/db/models/issue.py`) — Release note (FR-011)

| Field | Type | Notes |
|---|---|---|
| `release_note_html` | Text, default `""` | Sanitized on input with `validate_html_content` |
| `release_note_json` | JSON, default `{}` | Editor document |
| `release_note_stripped` | Text? | Kept in sync in `save()` via `strip_tags`; used for the 2,000-char limit and search |

Validation: `len(release_note_stripped) <= 2000`. No backfill. Activity field name: `release_note`.

### 1.2 `FileAsset.EntityTypeContext` (`apps/api/plane/db/models/asset.py`)

New values:

- `RELEASE_NOTE_DESCRIPTION` — image uploaded into a work item's Release note (project-scoped like `ISSUE_DESCRIPTION`).
- `RELEASE_DESCRIPTION` — image uploaded into a release or section intro (workspace-scoped; readable by users who can view the release).
- `CHANGELOG_IMAGE` — image copied for a snapshot (`entity_identifier = snapshot.id`); `asset_url` → `/api/public/changelog/{slug}/assets/{asset_id}/`; readable only while its snapshot is `live`.

### 1.3 `Webhook` (`apps/api/plane/db/models/webhook.py`)

| Field | Type | Notes |
|---|---|---|
| `release` | Boolean, default `False` | Subscribe to `release.published` (R17) |

---

## 2. Release-side entities (`release.py`)

### 2.1 `Release` (`WorkspaceBaseModel`, table `releases`)

| Field | Type | Notes |
|---|---|---|
| `name` | Char(255) | required |
| `version` | Char(40) | free text, trimmed; required |
| `version_major` / `version_minor` / `version_patch` | PositiveInteger? | set by `parse_version` (R2); all null if unparsed |
| `version_slug` | Char(64) | canonical slug (R2); unique per workspace among non-deleted |
| `target_date` | Date? | |
| `status` | Char(16), choices `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`; default `draft` | changed only by the workflow service |
| `owner` | FK `User` (PROTECT) | creator by default |
| `intro_html` / `intro_json` | Text / JSON | release intro (FR-014) |
| `audience_ids` | `ArrayField(UUID)`, default `[]` | whole-release targeting (FR-044) |
| `approved_by` | FK `User`? (SET_NULL) | |
| `approved_at` | DateTime? | |
| `approved_content` | JSON? | canonical content at approval (R14) |
| `approved_content_hash` | Char(64)? | |
| `published_without_approval` | Boolean, default False | FR-018 |
| `scheduled_from` | Char(16)? | `approved` or `draft`; target of unschedule |
| `publish_at` | DateTime? | absolute UTC instant, seconds = 0 |
| `schedule_timezone` | Char(64)? | IANA name, display only |
| `schedule_token` | UUID? | regenerated on schedule/unschedule; stale ETA tasks are no-ops (R4) |
| `published_at` | DateTime? | first publish |
| `publish_generation` | PositiveInteger, default 0 | incremented on every (re)publish claim |
| `live_snapshot` | FK `ReleaseSnapshot`? (SET_NULL, related_name `+`) | |
| `archived_at` | DateTime? | |

Indexes: `(workspace, status)`, `(status, publish_at)` (publisher sweep), `(workspace, version_major, version_minor, version_patch)`.
Constraints: unique `(workspace, version_slug)` where `deleted_at IS NULL`; check `status <> 'scheduled' OR publish_at IS NOT NULL`.

**State transitions** (enforced in `plane/utils/releases/workflow.py`, see research R3):

```text
           submit              approve
  draft ───────────▶ in_review ─────────▶ approved
    ▲  ◀─────────────────┘ send_back          │
    │                                         │ schedule / publish_now
    │  (patch exemption or approval off:      ▼
    │   schedule / publish_now from draft)  scheduled ──publish_due──▶ published
    │                                         │                          │
    └────── unschedule (scheduled_from=draft) │ unschedule               │
            or patch exemption lost ◀─────────┘ (→ approved)             │
                                                                         ▼
  any non-archived ─────────────────── archive ─────────────────────▶ archived
```

Derived values (not stored): `parsed_version`, `is_patch`, `may_skip_review`, `changed_since_approval`, `item_count`, `project_ids`.

### 2.2 `ReleaseEditor` (`BaseModel`, table `release_editors`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK `Release` (CASCADE, related_name `editors`) | |
| `member` | FK `User` (CASCADE) | must be an active workspace Member/Admin when added (FR-003) |

Constraint: unique `(release, member)` where `deleted_at IS NULL`. Effective access is re-checked on every request against current `WorkspaceMember` role (a demoted Guest loses access immediately — edge case).

### 2.3 `ReleaseSection` (`BaseModel`, table `release_sections`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK `Release` (CASCADE, related_name `sections`) | |
| `name` | Char(100) | `New`, `Improved`, `Fixed`, `Other`, or custom |
| `intro_html` / `intro_json` | Text / JSON | section intro |
| `sort_order` | Float | |
| `audience_ids` | `ArrayField(UUID)` | |
| `is_default_other` | Boolean | the fallback "Other" section |

Constraint: unique `(release, name)` where `deleted_at IS NULL`.

### 2.4 `ReleaseItem` (`BaseModel`, table `release_items`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK `Release` (CASCADE, related_name `items`) | |
| `issue` | FK `Issue` (CASCADE, related_name `release_items`) | |
| `section` | FK `ReleaseSection` (SET_NULL)? | null → rendered in "Other" |
| `section_locked` | Boolean, default False | set on manual move (R19) |
| `sort_order` | Float | |
| `audience_ids` | `ArrayField(UUID)` | |
| `added_by` | FK `User` (SET_NULL)? | |

Constraint: unique `(release, issue)` where `deleted_at IS NULL` (FR-006; re-adding is a no-op). Removal is refused when `release.status == published` (FR-006). Rows whose issue is deleted, archived, or moved out of the workspace are reported as `unavailable` and excluded from snapshots.

### 2.5 `ReleaseSnapshot` (`BaseModel`, table `release_snapshots`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK `Release` (CASCADE, related_name `snapshots`) | |
| `revision` | PositiveInteger | per release, increasing |
| `state` | Char(16): `prepared`, `live`, `superseded` | |
| `content` | JSON | sanitized render (see shape below) |
| `content_hash` | Char(64) | SHA-256 of canonical source content used to detect stale preparations |
| `rendered_at` | DateTime | |

Constraints: unique `(release, revision)`; partial unique `(release)` where `state = 'live'` (at most one live snapshot).

`content` shape:

```json
{
  "release": {"id": "…", "name": "Web", "version": "3.8.0", "version_slug": "3.8.0",
              "intro_html": "<p>…</p>", "audience_ids": [], "published_at": "…"},
  "sections": [
    {"id": "…", "name": "New", "intro_html": "", "audience_ids": [],
     "entries": [{"id": "<release_item id>", "title": "…", "html": "<p>…</p>",
                  "audience_ids": []}]}
  ]
}
```

Entry `id` is the `ReleaseItem` id so reactions survive re-renders. Work-item identifiers, assignees, project names and user IDs are **not** in the snapshot.

### 2.6 `ReleasePublication` (`BaseModel`, table `release_publications`)

Marks side-effect ownership for exactly-once (R4).

| Field | Type | Notes |
|---|---|---|
| `release` | FK `Release` (CASCADE) | |
| `snapshot` | FK `ReleaseSnapshot` (PROTECT) | |
| `kind` | Char(16): `initial`, `update` | |
| `trigger` | Char(16): `manual`, `scheduled` | |
| `actor` | FK `User`? | null for scheduled |

Constraint: partial unique `(release)` where `kind = 'initial'`. Only the transaction that inserts the `initial` row enqueues emails and the webhook.

### 2.7 `ReleasePublishLog` (`BaseModel`, table `release_publish_logs`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK `Release` (CASCADE) | |
| `snapshot` | FK `ReleaseSnapshot` (CASCADE) | |
| `image_results` | JSON list | `[{"url": "…", "result": "ok"|"timeout"|"too_large"|"blocked_address"|"not_an_image"|"http_error"|"invalid_url"|"too_many_redirects"|"connection_error", "status_code": 404?, "at": "…"}]` — never a response body (FR-029) |
| `summary` | JSON | counts, durations |

### 2.8 `ReleaseActivity` (`BaseModel`, table `release_activities`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK `Release` (CASCADE, related_name `activities`) | |
| `actor` | FK `User`? | null = system (scheduled publish, auto-unschedule) |
| `verb` | Char(40) | `created`, `items_added`, `items_removed`, `note_edited`, `intro_edited`, `section_changed`, `submitted`, `approved`, `sent_back`, `scheduled`, `unscheduled`, `auto_unscheduled`, `published`, `renamed`, `version_changed`, `owner_changed`, `editor_added`, `editor_removed`, `audience_changed`, `edited_after_approval`, `archived` |
| `details` | JSON | e.g. `{"identifiers": ["WEB-1412"]}`, `{"comment": "…"}`, `{"without_approval": true}`, `{"from": "3.8.0", "to": "3.8.1"}` |
| `via` | Char(16): `app`, `api`, `system` | FR-046 |

Append-only (no update/delete endpoint). Ordered by `created_at`.

### 2.9 `ReleaseSlugRedirect` (`BaseModel`, table `release_slug_redirects`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `old_slug` | Char(64) | |
| `release` | FK `Release` (CASCADE) | |

Created when the version of a published release changes; the public release endpoint returns `301` to the current slug. Unique `(workspace, old_slug)`; a new release may not take a slug that has a redirect (refused at validation).

---

## 3. Changelog-side entities (`changelog.py`)

### 3.1 `ChangelogSettings` (`BaseModel`, table `changelog_settings`) — one per workspace

| Field | Type | Default | Notes |
|---|---|---|---|
| `workspace` | OneToOne `Workspace` (CASCADE, related_name `changelog_settings`) | | |
| `is_enabled` | Boolean | False | FR-031 |
| `title` | Char(120) | workspace name | |
| `logo_asset` | FK `FileAsset`? | | uses `WORKSPACE_LOGO`-style static asset |
| `accent_color` | Char(7) | `#3F76FF` | validated `^#[0-9A-Fa-f]{6}$` |
| `back_link_url` | URL(1024)? | | `https` / `http` only |
| `show_reaction_counts` | Boolean | True | |
| `widget_theme` | Char(8): `auto`, `light`, `dark` | `auto` | |
| `approval_required` | Boolean | True | FR-016 |
| `allow_patch_without_approval` | Boolean | True | FR-018 |
| `section_map` | JSON list | `[{"label":"feature","section":"New"},{"label":"improvement","section":"Improved"},{"label":"bug","section":"Fixed"}]` | R19 |
| `feedback_project` | FK `Project`? (SET_NULL) | | admin must be a member when selecting (US8-AS3) |
| `widget_key` | Char(36), unique? | generated on first enable | `pcw_` + 32 hex |
| `identify_secret_encrypted` | Text? | | `encrypt_data` (R9) |
| `identify_secret_rotated_at` | DateTime? | | |
| `content_version` | PositiveBigInteger | 1 | bumped on every public-affecting change (R8) |

### 3.2 `ChangelogApprover` (`BaseModel`, table `changelog_approvers`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `member` | FK `User` | must be a workspace Member when added |

Unique `(workspace, member)` where `deleted_at IS NULL`. Effective approvers = workspace Admins ∪ listed Members whose current role ≥ Member.

### 3.3 `ChangelogInternalImageHost` (`BaseModel`, table `changelog_internal_image_hosts`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `value` | Char(255) | hostname (`wiki.corp.example`) or CIDR (`10.20.0.0/16`) |
| `kind` | Char(8): `host`, `cidr` | |

Validation: CIDRs overlapping loopback, link-local or metadata ranges are refused; hostnames must be valid DNS names (no IP literals in `host`). At fetch time `never_allow=is_always_blocked_ip` still applies (R6). Changes are recorded in `ChangelogSettingsActivity`.

### 3.4 `ChangelogSettingsActivity` (`BaseModel`, table `changelog_settings_activities`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `actor` | FK `User` | |
| `field` | Char(64) | e.g. `internal_image_hosts`, `widget_key`, `identify_secret`, `approval_required` |
| `old_value` / `new_value` | JSON? | secrets are recorded as `"rotated"`, never the value |

### 3.5 `ChangelogAudience` (`BaseModel`, table `changelog_audiences`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `key` | Char(64) | `^[a-z0-9][a-z0-9_-]{0,63}$` |
| `name` | Char(120) | display name |

Unique `(workspace, key)` where `deleted_at IS NULL`. Deletion is soft; content targeted to it stays hidden (R20).

### 3.6 `ChangelogSubscriber` (`BaseModel`, table `changelog_subscribers`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `email` | Email(255), lowercased | |
| `status` | Char(16): `pending`, `active`, `unsubscribed` | |
| `confirm_token_hash` | Char(64)? | SHA-256 |
| `confirm_expires_at` | DateTime? | now + 48 h |
| `last_confirmation_sent_at` | DateTime? | ≤ 1 per 10 min |
| `confirmed_at` | DateTime? | |
| `unsubscribe_token_hash` | Char(64) | |
| `unsubscribed_at` | DateTime? | |

Unique `(workspace, email)` where `deleted_at IS NULL`. Transitions: `pending → active` (confirm within 48 h), `pending → pending` (resubscribe re-issues token), `active → unsubscribed`, `unsubscribed → pending` (subscribe again).

### 3.7 `ChangelogEmailDelivery` (`BaseModel`, table `changelog_email_deliveries`)

| Field | Type | Notes |
|---|---|---|
| `release` | FK `Release` (CASCADE) | |
| `subscriber` | FK `ChangelogSubscriber` (CASCADE) | |
| `status` | Char(16): `queued`, `sent`, `failed` | |
| `sent_at` | DateTime? | |

Unique `(release, subscriber)` — one email per subscriber per release (FR-034, FR-022).

### 3.8 `ChangelogReaction` (`BaseModel`, table `changelog_reactions`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `release_item` | FK `ReleaseItem` (CASCADE) | entry identity |
| `reader_key` | Char(64) | `sha256(workspace_id:sub)` or `sha256(anon:<uuid>)` |
| `reader_kind` | Char(12): `identified`, `anonymous` | |
| `emoji` | Char(16) | fixed allowlist |

Unique `(release_item, reader_key)`; upsert replaces (FR-041).

### 3.9 `ChangelogReaderState` (`BaseModel`, table `changelog_reader_states`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `reader_key` | Char(64) | identified readers only |
| `last_seen_at` | DateTime | |

Unique `(workspace, reader_key)`.

### 3.10 Feedback (no new table)

Stored as `Issue` + `IntakeIssue` in `ChangelogSettings.feedback_project`'s intake: `IntakeIssue.source = "CHANGELOG"`, `source_email = <reader email>`, `extra = {"release_id", "release_item_id", "reader_name", "reader_email", "reader_key"}` (R12).

---

## 4. Relationships overview

```text
Workspace 1─1 ChangelogSettings
Workspace 1─* ChangelogAudience, ChangelogApprover, ChangelogInternalImageHost,
              ChangelogSubscriber, ChangelogSettingsActivity, Release
Release   1─* ReleaseEditor, ReleaseSection, ReleaseItem, ReleaseSnapshot,
              ReleasePublication, ReleasePublishLog, ReleaseActivity, ReleaseSlugRedirect
Release   1─1 ReleaseSnapshot (live_snapshot)
ReleaseSection 1─* ReleaseItem
Issue     1─* ReleaseItem          (an issue can be in many releases, once each)
ReleaseItem 1─* ChangelogReaction
ReleaseSnapshot 1─* FileAsset (CHANGELOG_IMAGE)
Release 1─* ChangelogEmailDelivery *─1 ChangelogSubscriber
```

## 5. Validation rules summary (from the spec)

| Rule | Source | Where enforced |
|---|---|---|
| Version ≤ 40 chars; slug unique per workspace; reserved slugs refused | FR-001, edge cases | `ReleaseSerializer` + DB constraint |
| Paste ≤ 500 entries; uniform "not found or not accessible" | FR-005 | `ReleaseItemPasteSerializer` / view |
| Release note ≤ 2,000 plain-text chars | FR-011 | `Issue` serializers + note endpoint |
| Editors must be workspace Members/Admins | FR-003 | `ReleaseEditorSerializer` |
| Approver ≠ owner/editor of the release | FR-017 | workflow service |
| Send-back requires comment | FR-017 | workflow service |
| Schedule time in the future, exists, unambiguous | edge cases | `ReleaseScheduleSerializer` (R15) |
| No item removal after publish | FR-006 | `ReleaseItem` destroy view |
| Image types PNG/JPEG/GIF/WebP; ≤ 10 MB; 30 s | FR-027/028 | `image_fetch.py` |
| Identify token HS256, `exp−iat ≤ 24h`, `aud` = workspace | FR-040 | `identify.py` |
| Audience key format, unique among active | FR-043 | `ChangelogAudienceSerializer` + constraint |
| Feedback project: admin must be a member | US8-AS3 | settings serializer |
| Internal hosts: no loopback/link-local/metadata | FR-030 | serializer + fetch-time `never_allow` |
