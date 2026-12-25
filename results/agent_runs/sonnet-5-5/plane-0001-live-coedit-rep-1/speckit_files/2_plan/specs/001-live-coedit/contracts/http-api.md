# Contract: HTTP API (Django, `/api/`)

All endpoints: session-cookie auth (existing), `FEATURE_COEDIT` off ⇒ `404`. Denials for pages the caller cannot
see are always `404` (never `403`) so existence is not revealed. Access is evaluated on every request via the shared
`get_page_capability()` seam. Paths are relative to `/api/workspaces/<slug>/`.

## Access (existing, extended)
`GET pages/<page_id>/live-access/?action=view|edit` → `200 {project_id, read_only, ttl_seconds}` | `404`.
`ttl_seconds` (≤ 10) tells the live server how long it may cache. Internal-only invalidation is via Redis, not HTTP.

## Versions
| Method & path | Capability | Result |
|---|---|---|
| `GET projects/<pid>/pages/<page_id>/versions/` | edit | list `{id, kind, last_saved_at, contributors[{id,display_name,avatar}]}` (paged) |
| `GET .../versions/<id>/` | edit | version detail (embeds as reference nodes only) |
| `POST .../versions/<id>/restore/` | edit | `202 {restore_id, pre_restore_version_id}`; `404` read-only/no access; `409` page locked/archived |
Restore writes a `PageAuditEvent(action=restore)`.

## Embeds
`POST pages/<page_id>/embeds/resolve/` body `{embeds:[{type:"page"|"issue", id}]}` (≤ 20) →
`200 {results:[{id, status:"ok"|"no_access"|"unavailable"|"cycle"|"depth"|"limit", html?, title?}]}`.
Evaluated against the **requesting user**; `html` omitted unless `ok`. Depth ≤ 3, total ≤ 256 KiB.

## Export
| Method & path | Capability | Notes |
|---|---|---|
| `POST pages/<page_id>/export/` body `{template_id?, page_size?, orientation?}` | read | `202 {job_id}`; `429` when queue full (`Retry-After`) |
| `GET pages/<page_id>/export/<job_id>/` | requester only | `{status, error_code?, download_url?}` |
| `GET/POST/PATCH/DELETE export-templates/` | workspace admin, enterprise plan | template CRUD; `400 {errors:[{path,message}]}` on invalid |

Template `definition` schema (declarative; unknown keys rejected):
```json
{ "version": 1,
  "cover": { "enabled": true, "blocks": [ {"type":"text","text":"{{title}}","style":"h1"} ] },
  "header": { "blocks": [ {"type":"text","text":"{{title}} — {{date}}","style":"small"} ] },
  "footer": { "blocks": [ {"type":"text","text":"{{author}}","style":"small"} ] },
  "styles": { "fontFamily": "Inter", "accentColor": "#3f76ff", "marginPt": 48 } }
```
Allowed placeholders: `{{title}}`, `{{date}}`, `{{author}}`. Block types: `text`, `image` (workspace asset id only).
No expressions, URLs, or scripts.

## Mobile catch-up
`GET pages/<page_id>/sync/?since=<server_version>&limit=<≤500>` (read) →
`200 {updates:[{server_version, update(base64), author_id}], head_version, has_more}`;
empty `updates` when current; `410 {reset:true, head_version}` when `since` < compaction floor.
`POST pages/<page_id>/sync/` (edit) body `{updates:[{update(base64), client_update_id, created_at}], base_version, confirmed?}` →
`200 {accepted, duplicates, head_version}`; `409 {code:"stale_requires_confirmation"}` when oldest `created_at` > 30 d and
`confirmed` is not true; `413` size; `422` malformed; `429` rate. Author is always the session user; any author field is ignored/rejected.
