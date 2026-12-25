# Contract: App API

Base: `/api/workspaces/<slug>/dashboards/`. Session login, implemented in `apps/api/plane/app/`. Not added to the API-key API (`/api/v1/`).

## Rules for every endpoint

- Feature off for the workspace: 404, except `feature/`.
- Dashboard not viewable by the caller: 404 `{"error": "The required object does not exist."}`, the same as an unknown ID. This includes every nested route. The routes marked **A** below are the only exception, for workspace admins.
- Viewable but not permitted: 403.
- Nested IDs are always looked up through the dashboard in the URL.
- Edits to widgets, layout and dashboard details send `version`. A mismatch returns 409 `{"error", "code": "version_conflict", "current_version"}` and changes nothing.
- Validation errors: 400. Limits reached: 400 with `code` (`widget_limit`, `digest_limit`, `recipient_limit`). Rate limits: 429.

Roles: **O** owner, **E** editor, **V** viewer (guests included), **M** active admin or member, **A** workspace admin.

## Dashboards

| Method and path | Who | Notes |
|---|---|---|
| GET `feature/` | any member | `{is_enabled, can_create, is_public_allowed, is_external_metrics_allowed, internal_sources_available}` |
| GET (base) | any member | Only dashboards the caller can view |
| POST (base) | M | `name`, `description`, `logo_props` → 201 |
| GET `<id>/` | V, E, O | See below |
| PATCH `<id>/` | O, E | `name`, `description`, `logo_props`, `filters`, `version` |
| DELETE `<id>/` | O, A | Ends public access in the same transaction |
| PATCH `<id>/layout/` | O, E | `{version, items: [{id, x, y, w, h}]}`; must list every widget |
| POST `<id>/duplicate/` | M who can view | `{name}` → 201 |
| GET `<id>/filter-options/` | V, E, O | Labels and people from projects the caller can open |

**Reader response** (`GET <id>/` for viewers): name, description, icon, owner's display name, sharing level, `my_role`, saved filters, and per widget `id, type, title, display, layout, measure, group_by`. Filter values the caller cannot see are replaced by `hidden_count`. Project lists, widget filters and external settings are not included.

**Editor response** adds `config`, external settings without the credential, `is_public`, `needs_attention`, and for projects the editor cannot open: `hidden_projects: [{"ref": "<opaque>"}]`. The ref is an HMAC of widget and project, so it does not reveal the ID.

**Duplicate** follows FR-011 and FR-012. If the caller is not owner or editor, the copy of an external metric widget keeps only title, unit and display options. Last value, history and errors are never copied.

## Widgets

| Method and path | Who | Notes |
|---|---|---|
| POST `<id>/widgets/` | O, E | 24 maximum |
| PATCH, DELETE `<id>/widgets/<wid>/` | O, E | PATCH needs `version`; `removed_hidden_refs` drops hidden projects, otherwise they are kept |
| GET `<id>/project-options/` | O, E | Projects that pass the `scope_covers` check |
| POST `<id>/data/` | V, E, O | Results for the page |
| GET `<id>/widgets/<wid>/items/?bucket=&filters=&cursor=` | V, E, O | Work items behind the chart or one group |
| GET `<id>/widgets/<wid>/export/?filters=` | V, E, O | Streamed CSV: ID, title, state, assignee, due date. 400 for external metrics |
| POST `<id>/external-metrics/test/` | O, E | 10 per person per minute |

### `POST <id>/data/`

A POST so that filters stay out of the address. It changes nothing except the view time.

```json
{ "widget_ids": ["…"], "filters": { "priority": ["urgent", "high"] } }
```

`widget_ids` is optional. A field present in `filters` replaces the saved one for this request; an absent field uses the saved one. Values the caller cannot see give 400.

```json
{
  "widgets": {
    "<id>": {
      "status": "ok",
      "computed_at": "2026-12-25T08:00:00Z",
      "is_partial": false,
      "total": 42,
      "data": [{ "key": "<bucket>", "name": "In progress", "value": 12, "color": "#f59e0b" }]
    }
  }
}
```

`status`: `ok`, `no_access` (nothing the viewer can see), `needs_setup`, `error`. One failing widget does not fail the request. Tables return `rows` (up to 50) and `total`. External metrics return `value`, `unit`, `history`, `is_stale`, `stale_since`; owner and editors also get `error: {status, code, excerpt}`.

### `POST <id>/external-metrics/test/`

Body `{widget_id?, url, header_name?, header_value?, json_path?}`. If `header_value` is absent and `widget_id` is given, the saved value is used only when scheme, host, port and header name are unchanged; otherwise 400 `credential_required`. Response `{status_code, excerpt, value?, error_code?}`, with the header value removed from `excerpt`. Nothing is stored.

Error codes: `blocked_destination`, `unresolvable`, `timeout`, `too_large`, `too_many_redirects`, `connection_failed`, `http_error`, `not_json`, `no_number_at_path`, `credential_required`, `feature_disabled`.

In widget PATCH, `header_value` absent means keep, `null` means remove, and a string means replace.

## Sharing and ownership

| Method and path | Who | Notes |
|---|---|---|
| GET `<id>/members/` | O, A | Editors and viewers |
| POST `<id>/members/` | O, A | `[{member_id, role}]` |
| PATCH, DELETE `<id>/members/<member_id>/` | O, A | |
| PATCH `<id>/sharing/` | O, A | `{sharing_level}` |
| POST `<id>/transfer/` | O, A | `{new_owner_id}`. Ends public access, pauses digests |

## Public access

| Method and path | Who | Notes |
|---|---|---|
| GET `<id>/publication/` | O, E, A | `{is_public, started_at}`; `url_path` for O and E only |
| GET `<id>/publication/summary/` | O, A | What will be visible. Titles for O; counts by type for an admin who cannot view it |
| POST `<id>/publication/` | O, A | `{confirmed: true}` → new link. 403 if disallowed, 409 if already public |
| DELETE `<id>/publication/` | O, A | Ends link and embeds |
| POST `<id>/publication/rotate/` | O, A | `{confirmed: true}` |
| POST `<id>/embeds/` | O, E | 201 `{url_path, expires_at}`. 409 if not public. The token is returned only here |

## Digests

`O, E*` means the owner, or an editor who can currently see all the work in the owner's view. Otherwise 403 `code: "owner_view_required"` with the owner's display name.

| Method and path | Who | Notes |
|---|---|---|
| GET `<id>/digests/` | O, E | Shows whether each recipient has unsubscribed |
| POST `<id>/digests/`, PATCH `<id>/digests/<did>/` | O, E* | Schedule, subject, `member_ids`, `external_emails` |
| DELETE `<id>/digests/<did>/` | O, E | |
| POST `<id>/digests/<did>/pause/` | O, E | |
| POST `<id>/digests/<did>/resume/` | O, E* | Owner only after a transfer |
| POST `<id>/digests/<did>/preview/` | O, E* | Only to the caller. Body is ignored |
| GET `<id>/digests/<did>/recipients/` | O, E* | Final list and `fingerprint` for confirmation |
| POST `<id>/digests/<did>/send/` | O, E* | `{confirmed: true, fingerprint}` → 202. 409 if the list changed |

Preview and send share a limit of 10 per dashboard per hour.

## Workspace administration (A only)

| Method and path | Notes |
|---|---|
| GET `admin/` | Every dashboard: id, name, owner, sharing level, public status, `needs_owner`. No contents |
| GET, PATCH `settings/` | `digest_sender_name`, `is_public_allowed`. Turning it off ends all public links in the workspace |
| GET, POST `internal-sources/`, DELETE `internal-sources/<sid>/` | 404 unless self-managed |
| GET `audit/` | Newest first, cursor pages |

## Instance administration

- `PATCH /api/instances/configurations/` accepts the four new keys. Ranges are validated as CIDR. A range that overlaps never-allowed destinations does not open them. Turning public sharing off ends all public links.
- `PATCH /api/instances/workspaces/<workspace_id>/dashboards/` with `{is_enabled}`. The workspace list gains `is_dashboards_enabled`.
