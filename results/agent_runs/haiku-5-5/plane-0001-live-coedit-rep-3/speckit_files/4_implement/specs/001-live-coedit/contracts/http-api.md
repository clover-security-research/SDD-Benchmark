# Contract: HTTP API (apps/api)

**Feature**: `001-live-coedit` | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md)

All paths are under the existing Django API base (`/api/`). Paths follow the style of `apps/api/plane/app/urls/page.py`. Every endpoint requires an authenticated session and checks the page through `ProjectPagePermission` (or the equivalent for work items and workspace administration). A denial is a 404 for pages, so existence is not confirmed (same rule as `PageLiveAccessEndpoint`).

## Access (existing, unchanged)

`GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/access/?action=view|edit`

- 200 `{"project_id": "...", "read_only": false}` for view, or `{"project_id": "..."}` for edit.
- 404 `{"error": "Page not found"}` when the user cannot view or edit.
- Used by the live server on connect and every 4 minutes (research R3).

## Embeds: resolve (new, FR-008, FR-017–FR-021)

`POST /api/workspaces/{slug}/embeds/resolve/`

Request:

```json
{
  "containing_page_id": "uuid",
  "embeds": [
    { "source_type": "page", "source_id": "uuid" },
    { "source_type": "work_item", "source_id": "uuid" }
  ]
}
```

- At most 50 embeds per request (research R6). A larger list returns 400.
- Each embed gets its own access decision for the caller. Access to the containing page does not grant access to the source (FR-008).
- Nested embeds inside a resolved page are followed to depth 3. Each nested embed is also decided separately.

Response 200:

```json
{
  "results": [
    {
      "source_type": "page",
      "source_id": "uuid",
      "status": "ok | restricted | unavailable | cycle | depth_exceeded",
      "depth": 1,
      "content": { "...": "TipTap JSON, present only when status is ok" },
      "children": []
    }
  ]
}
```

- `restricted` carries no title, text, or image data (FR-007, SC-007).
- `unavailable` covers deleted or archived sources (FR-021).
- `cycle` marks a repeated source already shown above (FR-020).
- `depth_exceeded` marks content beyond the depth limit (FR-019).
- For guests on published pages, only published sources return `ok` (FR-009).

## Version history (existing list and detail, plus restore)

Existing (unchanged shape): `GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/` and `.../versions/{pk}/`.

New: `POST /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{pk}/restore/`

- Requires edit access (FR-024). A view-only caller gets 403 with `{"error": "Restore requires edit access"}` (US4 scenario 5). An unknown page or hidden page gets 404.
- Behaviour: records the current content as a new version (FR-025), then applies the chosen version as a CRDT change in the live server if a session is open, otherwise writes `description_binary` directly.
- Response 202 `{"restored_version": "uuid", "replaced_version": "uuid"}`.
- Concurrent restores are applied in arrival order, each recorded in history (edge case in the spec).

Version listing and detail responses keep their current fields. The new retention rule (at least 1 year) changes what is returned, not the shape.

## Catch-up (new, FR-033–FR-035)

`GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/updates/?since_seq={n}`

- Returns the updates after `since_seq`, in order, as `{"seq": n, "update": "<base64 Yjs update>", "actor": "uuid|null", "created_at": "..."}`. Nothing at or before `since_seq` is returned (FR-033).
- `410 Gone` with `{"action": "fetch_full_page"}` when `since_seq` is older than the earliest retained entry (FR-034).
- 404 for callers who cannot view the page, with no content (US7 scenario 3).

`POST /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/updates/`

- Body: `{"base_seq": n, "updates": ["<base64 Yjs update>", ...]}`.
- Applied only for callers with edit access. Callers without edit access get 403 with no changes applied.
- If the page has changed since `base_seq` and the request carries updates that cannot be applied, the response is `409` with `{"action": "fetch_full_page"}`. Otherwise `200` with `{"applied": n, "head_seq": n}`.
- Rules for waiting changes are the same as FR-013 and FR-014: no age limit, and access is checked at the time of the request.

## Export (existing live route, extended)

`POST /pdf-export/` on `apps/live` (existing `apps/live/src/controllers/pdf-export.controller.ts`).

- Existing body fields are kept (`pageId`, `workspaceSlug`, `projectId`, `title`, `author`, `subject`, `pageSize`, `pageOrientation`, `fileName`, `noAssets`).
- New behaviour: embeds resolved with the caller's identity (R6); images resized and converted (FR-028); a template applied when the workspace has one (FR-029, FR-032); a 60-second deadline (FR-031).
- Response on success: the PDF file, with headers `X-Export-Report` carrying JSON `{"missing_images": [...], "template_version": n|null, "embeds": {"ok": n, "restricted": n, "unavailable": n}}`.
- Response on failure: `408` with `{"error": "export_timeout"}` after 60 seconds, or `422` with the reason for an invalid template.

## Export template (new, FR-029, FR-030)

`GET /api/workspaces/{slug}/export-template/` returns the current template and its version. Administrators only for write.

`PUT /api/workspaces/{slug}/export-template/`

- Body: the declarative `definition` (`header`, `footer`, `cover`, `section_styles`).
- Validated against the allowlist (elements, computed fields `page_title`, `export_date`, `author`, and size limits).
- 200 `{"version": n}` on success. 422 with `{"errors": [{"field": "...", "message": "..."}]}` when refused. A refused upload is not stored, and no version is applied partially (US6 scenario 5).

## Feature flag (new)

`GET /api/workspaces/{slug}/features/live_coedit/`

- 200 `{"enabled": true|false}`. True only when the environment flag `LIVE_COEDIT_ENABLED` is set and the workspace row is enabled (research R2).
- The web client and the live server read this on load. When false, the existing single-writer editor is used.

## Errors and logging

- Error bodies use the existing DRF shape `{"error": "..."}`, or `{"errors": [...]}` for validation.
- Logs must not contain page content. Log IDs and status codes only.
