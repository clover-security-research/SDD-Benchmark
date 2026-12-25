# Contract: Django HTTP endpoints (`/api/...`, session-cookie auth unless noted)

Common rules: every endpoint is workspace-scoped; capability comes from `evaluate_page_capability`; when `FEATURE_COEDIT` is off, new endpoints return 404; denials for pages the caller cannot read are **404 with an identical body** whether the page exists or not (FR-030). Mutations write an audit event (FR-035).

## Existing (extended)
### GET `/workspaces/{slug}/pages/{page_id}/live-access/?action=view|edit`
- 200 `{project_id, read_only}` (view) / `{project_id}` (edit); 404 on any denial; 400 bad action. Unchanged shape; now backed by the shared capability function.

## Embeds
### POST `/workspaces/{slug}/pages/embeds/resolve/`
Request: `{ "container_page_id": uuid, "refs": [{"type":"page"|"work_item","id":uuid,"block_id"?:string}] }` (≤50 refs).
Response 200: `{ "results": [ {"ref_index":0,"status":"ok","depth":1,"content":{...}} | {"status":"no_access"} | {"status":"limit","reason":"depth|cycle|size|time"} ] }`.
- `no_access` is returned for both unreadable and missing sources and carries no other field.
- `work_item` content is an allow-listed field subset.
- Container must be readable by caller, else 404.

## Versions
### GET `/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/` (existing, extended)
200 list `{id, kind, last_saved_at, owned_by, contributors:[{id,display_name,avatar}], restored_from}`; requires read. Adds `retention: {days, versions}` visible to workspace admins.
### GET `.../versions/{id}/` – read-only preview (existing).
### POST `.../versions/{id}/restore/`
Requires edit permission (403/404 otherwise). 202 `{ "restore_version_id": uuid }` after live server confirms; 409 if another restore is in progress; 503 if live server unreachable (nothing changed).

## Export templates (workspace admins only for writes)
### GET `/workspaces/{slug}/export-templates/` – members: approved only; admins: all.
### POST `/workspaces/{slug}/export-templates/`, PATCH/DELETE `/{id}/`
Body `{name, definition, is_approved}`; `definition` validated against `export-template.schema.json`; 400 `{errors:[{path,message}]}` on failure; 403 non-admin; 402/403 when the plan lacks the feature.

## Mobile catch-up
### GET `/workspaces/{slug}/pages/{page_id}/updates/?since={seq}&limit={n≤200}`
200 `{ "updates":[{"seq":int,"update":"<base64>","author_id":uuid|null,"at":iso}], "next": seq|null, "head": seq }` ordered ascending, or `{ "snapshot_required": true, "snapshot": "<base64>", "seq": int }` for compacted/very large gaps (paged via `next` otherwise). Rate-limited (throttle scope `page_catchup`, default 60/min/user). 404 for any unauthorized/unknown page.

## Public config
`GET /instances/` (existing) gains `is_coedit_enabled: boolean`.
