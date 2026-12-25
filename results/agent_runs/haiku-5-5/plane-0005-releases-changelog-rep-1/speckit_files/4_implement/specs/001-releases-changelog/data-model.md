# Data Model: Releases & Public Changelog

**Feature**: `001-releases-changelog` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

This document lists entities, fields, constraints, the status machine and the snapshot shape. Field types are logical; the exact Django types are chosen when the migration is written (see the code locations in [plan.md](./plan.md)). New models follow the repo's base classes: `WorkspaceBaseModel` for workspace-scoped rows and `ProjectBaseModel` where a row belongs to a project. The `db` app migration is `0126_releases_changelog`.

---

## Entities

### Release

One named, versioned collection of work items.

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | required, `on_delete=CASCADE` |
| `name` | text | required, max 255 |
| `version` | text | required, max 40 (FR-001, edge case: longer is refused) |
| `version_major`, `version_minor`, `version_patch` | int, nullable | set when `version` matches `^v?\d+\.\d+\.\d+$` (FR-003); null otherwise |
| `is_patch` | bool, derived | `version_patch` is not null and `> 0` (FR-020) |
| `duplicate_version` | bool | true when another release in the workspace has the same normalised version (edge case) |
| `slug` | text | URL-safe from `version`; unique per workspace; numeric suffix for duplicates (D15) |
| `target_date` | date, nullable | FR-001 |
| `status` | enum | `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived` (FR-002) |
| `owner` | FK User | required; the creator (FR-004) |
| `publish_at` | timestamptz, nullable | required when `status = scheduled`; may be in the past only transiently (edge case) |
| `publish_timezone` | text | IANA zone name used for display and for the scheduled time input |
| `submitted_at`, `submitted_by` | timestamptz / FK User, nullable | set on `in_review` |
| `approved_at`, `approved_by` | timestamptz / FK User, nullable | set on `approved`; the approver (FR-019) |
| `published_at`, `published_by` | timestamptz / FK User, nullable | set on `published` |
| `snapshot` | JSON, nullable | the published, sanitised, audience-tagged copy (FR-033); see *Snapshot shape* |
| `snapshot_version` | int, default 0 | incremented on each publish; the idempotency key (FR-026) |
| `archived_at` | timestamptz, nullable | set on `archived` |
| `created_at`, `updated_at`, `created_by`, `updated_by` | from base models | |

**Constraints**:
- `UNIQUE (workspace, slug)`.
- `CHECK (status <> 'scheduled' OR publish_at IS NOT NULL)`.
- `CHECK (status <> 'published' OR snapshot IS NOT NULL)`.

### ReleaseEditor

A user invited to edit a release (FR-004). Each user appears at most once per release.

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release | `CASCADE` |
| `user` | FK User | must be a workspace Member or Admin (checked in the service layer) |

**Constraints**: `UNIQUE (release, user)`.

### ReleaseSection

A named group of items inside a release (FR-015, FR-016).

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release | `CASCADE` |
| `key` | text | `new`, `improved`, `fixed`, `other`, or `custom` |
| `title` | text | max 100; defaults from the workspace section map |
| `intro` | text, nullable | free text, max 500 |
| `position` | int | order within the release |
| `audiences` | M2M Audience | optional targeting (FR-047) |

**Constraints**: `UNIQUE (release, key)` for the four default keys; `UNIQUE (release, position)`.

### ReleaseItem

The link between a release and a work item (FR-007).

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release | `CASCADE` |
| `issue` | FK Issue | `CASCADE` |
| `section` | FK ReleaseSection, nullable | null means the section is derived from the item's labels through the section map (FR-015) |
| `position` | int | order within the section |
| `added_by` | FK User | the actor who added it |
| `audiences` | M2M Audience | optional targeting (FR-047) |

**Constraints**: `UNIQUE (release, issue)` (an item appears at most once per release, FR-007). Items can belong to any number of releases (FR-007).

### Issue (existing model, new fields)

| Field | Type | Rules |
|---|---|---|
| `release_note_html` | text, default `''` | sanitised with `nh3` on write and again at snapshot build (D6) |
| `release_note_stripped` | text, default `''` | plain text; used for search and the 2,000-character check (FR-012) |
| `release_note_updated_at` | timestamptz, nullable | optimistic-concurrency token (D6) |
| `release_note_updated_by` | FK User, nullable | |

**Validation**: `len(release_note_stripped) <= 2000` (FR-012); refused with a message stating the limit (US2 AC4).

### ReleaseActivity

One row per action in FR-028.

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release | `CASCADE` |
| `actor` | FK User, nullable | |
| `verb` | text enum | `created`, `item_added`, `item_removed`, `note_edited`, `submitted`, `approved`, `sent_back`, `scheduled`, `unscheduled`, `published`, `renamed`, `archived`, `editor_added`, `editor_removed`, `owner_changed`, `section_changed`, `audience_changed` |
| `payload` | JSON | e.g. `{ "identifier": "WEB-1412" }`, `{ "comment": "..." }`, `{ "publish_at": "...", "timezone": "..." }` |
| `created_at` | timestamptz | |

Index: `(release, created_at)`.

### ReleasePublishLog

One row per failed image copy (FR-029, US9 AC6), and one per publish outcome for diagnostics.

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release | `CASCADE` |
| `snapshot_version` | int | the publish this belongs to |
| `image_url` | text | the source address |
| `status_code` | int, nullable | response status, if a response was received |
| `body_excerpt` | text | the first 200 bytes of the response (FR-029) |
| `error` | text, nullable | e.g. `blocked_host`, `too_large`, `timeout`, `unreachable` |
| `created_at` | timestamptz | |

### ReleaseImage

A copy of an external or internal image stored by the product (FR-051, US9 AC7).

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | `CASCADE` |
| `source_url` | text | the original address |
| `storage_key` | text | key in the configured storage backend |
| `content_type` | text | the type reported by the source (US9 AC2) |
| `byte_size` | int | ≤ `RELEASES_IMAGE_MAX_BYTES` (FR-052) |
| `created_at` | timestamptz | |

**Constraints**: `UNIQUE (workspace, source_url)`. A URL already present is reused and not fetched again (US9 AC7).

### ReleaseEmailDelivery

Ledger that guarantees one email per subscriber per published version (FR-026, SC-004, D4, D13).

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release | `CASCADE` |
| `snapshot_version` | int | |
| `subscriber` | FK Subscriber | `CASCADE` |
| `sent_at` | timestamptz | |

**Constraints**: `UNIQUE (release, snapshot_version, subscriber)`.

### ChangelogSettings

One row per workspace (spec: "one per workspace").

| Field | Type | Rules |
|---|---|---|
| `workspace` | OneToOne Workspace | `CASCADE` |
| `is_enabled` | bool, default false | FR-030 |
| `title` | text | |
| `logo` | FK asset or URL, nullable | |
| `accent_color` | text | hex colour |
| `back_link_url` | URL, nullable | "Back to product" (FR-030) |
| `section_map` | JSON | label → section key; default `feature→new`, `improvement→improved`, `bug→fixed`; unmapped labels → `other` (FR-015) |
| `approval_required` | bool, default **true** | FR-018 |
| `approvers` | M2M User | Members listed as approvers; Admins are always approvers (FR-018) |
| `feedback_project` | FK Project, nullable | FR-045 |
| `internal_image_hosts` | JSON list | host names or CIDR ranges (FR-049) |
| `widget_key` | text, unique | `pcw_` + 32 hex; regenerated on request (FR-040) |
| `widget_identity_secret` | text | server-only HMAC secret for identity tokens (D8); shown once; never returned by read endpoints |
| `updated_at` | timestamptz | part of the public `ETag` (D9) |

### Audience

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | `CASCADE` |
| `key` | text | unique per workspace; lowercase slug (FR-046) |
| `display_name` | text | |

**Constraints**: `UNIQUE (workspace, key)`.

Targeting is stored as M2M on `Release`, `ReleaseSection` and `ReleaseItem` (FR-047). Untargeted content has no audience rows and is public.

### Subscriber

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | `CASCADE` |
| `email` | text | normalised (lowercased, trimmed) |
| `confirmed_at` | timestamptz, nullable | set on confirmation |
| `confirmation_token_hash` | text, nullable | SHA-256; cleared on use (D12) |
| `confirmation_expires_at` | timestamptz, nullable | 48 h after issue (FR-036) |
| `unsubscribe_token_hash` | text | SHA-256 of a random token (D12) |
| `unsubscribed_at` | timestamptz, nullable | idempotent (edge case) |

**Constraints**: `UNIQUE (workspace, email)`.

### Reaction

| Field | Type | Rules |
|---|---|---|
| `release` | FK Release | `CASCADE` |
| `entry_key` | text | the work item id of the entry |
| `reader_key` | text | the token `sub` of the identified reader (D10) |
| `emoji` | text | max 32 |
| `created_at`, `updated_at` | timestamptz | |

**Constraints**: `UNIQUE (release, entry_key, reader_key)` (FR-044, D10). A different emoji replaces the existing row.

---

## Relationships (summary)

```text
Workspace 1─1 ChangelogSettings ──M2M── User (approvers)
                              └── FK Project (feedback_project)
Workspace 1─* Audience
Workspace 1─* Subscriber 1─* ReleaseEmailDelivery *─1 Release
Workspace 1─* ReleaseImage
Release 1─* ReleaseEditor *─1 User
Release 1─* ReleaseSection 1─* ReleaseItem *─1 Issue
Release *─* Issue  (through ReleaseItem)
Release *─* Audience (through Release / ReleaseSection / ReleaseItem targeting)
Release 1─* ReleaseActivity
Release 1─* ReleasePublishLog
Release 1─* Reaction
```

---

## Status machine

States: `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived` (FR-002).

```text
                 submit (approval required, non-patch)
   draft ─────────────────────────────────────────────▶ in_review
    │  ▲                                                 │   │
    │  └──────── send back (comment) ────────────────────┘   │ approve (not owner)
    │                                                        ▼
    │  publish now (approval off, or patch)              approved ◀──── unschedule
    ├──────────────────────────────────────────┐            │  │          (→ approved, or draft for patch)
    │                                          │  schedule  │  │
    │  schedule (approval off, or patch)       │            ▼  │
    ├──────────────────────────────────────────┼───▶ scheduled ┘
    │                                          │       │
    │                                          ▼       │ scheduler or publish now (due)
    │                                       published ◀┘
    │                                          │
    └──────── archive (only published) ────────┴──▶ archived
```

**Transition rules** (all enforced in one service layer under a row lock):

| From | To | Who | Condition |
|---|---|---|---|
| `draft` | `in_review` | owner, editors | approval required; version is not patch (FR-019) |
| `in_review` | `approved` | approver | approver is not the owner (FR-019) |
| `in_review` | `draft` | approver | comment required; comment recorded (FR-019) |
| `approved` | `scheduled` | owner | `publish_at`, `publish_timezone` set (FR-022) |
| `approved` | `published` | owner, editors | publish checks pass (FR-022, FR-027) |
| `draft` | `scheduled` / `published` | owner, editors | approval off, **or** patch release (FR-020, FR-022) |
| `scheduled` | `published` | scheduler or owner | `publish_at <= now`; idempotent under lock (FR-026) |
| `scheduled` | `approved` | owner | unschedule (FR-024) |
| `scheduled` | `draft` | owner | unschedule of a patch release (FR-024) |
| `published` | `archived` | owner, editors | FR-010 |

**Invariants**:
- Editing notes, items, sections or audiences of `approved` or `scheduled` does **not** change status (FR-021, SC-005).
- Editing name or version of `published` changes the working copy only; public output changes at the next publish. The public pages and feed read `snapshot`, so the name/version correction in FR-009 is applied by re-snapshotting the header fields on save (see *Snapshot shape* and `contracts/public-changelog-api.md`). This is the only edit to a published release that updates public output without a new email.
- `archived` is terminal; archiving does not delete emails already sent (spec open question 3).

---

## Snapshot shape

`Release.snapshot` is the only input to the page, feed, widget and emails (FR-033). It is built by `plane/utils/release/snapshot.py` and stored at publish time. A header-only refresh (name, version) updates the header fields in place (FR-009).

```json
{
  "schema": 1,
  "release": {
    "id": "uuid",
    "name": "Web",
    "version": "3.8.0",
    "slug": "3-8-0",
    "version_parts": [3, 8, 0],
    "is_patch": false,
    "published_at": "2026-12-24T10:00:00Z",
    "duplicate_version": false
  },
  "sections": [
    {
      "key": "new",
      "title": "New",
      "intro_html": "<p>…</p>",
      "audiences": [],
      "items": [
        {
          "entry_key": "uuid-of-issue",
          "identifier": "WEB-1412",
          "title": "Add dark mode",
          "note_html": "<p>…</p>",
          "note_is_draft": false,
          "audiences": [],
          "images": [
            { "source_url": "https://…", "served_url": "/api/public/changelog/images/…", "copied": true }
          ]
        }
      ]
    }
  ]
}
```

**Filtering rule** (`plane/utils/release/audience.py`): given the reader's audience keys (empty for anonymous readers), a section or item is included if it has no audience tags, or if it has at least one tag matching the reader's keys. The release-level audience tags, when present, gate the whole release. This one filter is used by the page, feed, widget and email, so SC-008 holds by construction.

**Sanitisation**: `note_html` and `intro_html` are sanitised again at snapshot build (D6). Any `img` whose image was not copied keeps its original address, and its failure is logged (FR-053).

**Preview**: Draft, in-review, approved and scheduled releases are not snapshotted for readers. Preview renders the live release through the same builder, and the response is marked `preview: true` and sent `Cache-Control: private, no-store` (D9, FR-034).

---

## Validation summary

| Rule | Source | Enforced in |
|---|---|---|
| Version ≤ 40 characters | FR-001 | serializer and model `clean` |
| Note ≤ 2,000 plain-text characters | FR-012 | service layer, before save |
| Paste ≤ 500 entries | FR-006, US1 AC4 | serializer, before resolution |
| Publish refused with no items or no text | FR-027 | publish service |
| Approver cannot approve own release | FR-019 | approve service |
| Scheduled needs `publish_at` | FR-022 | model `CHECK` |
| Widget key format `pcw_` + 32 hex | FR-039 | model field and generator |
| Subscriber confirmation ≤ 48 h | FR-036 | confirm endpoint |
| Identity token ≤ 24 h, valid signature | FR-042 | `plane/utils/release/identity.py` |
| Image ≤ 10 MB, timeout 30 s, ≤ 5 redirects | FR-052 | `plane/utils/release/images.py` |
