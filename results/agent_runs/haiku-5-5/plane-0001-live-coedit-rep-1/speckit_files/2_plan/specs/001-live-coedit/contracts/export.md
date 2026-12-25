# Contract: PDF Export and Export Template

**Feature**: `001-live-coedit` | **Covers**: FR-035..FR-043, User Story 5 | **Services**: `apps/live` (export), `apps/api` (template admin, job status)

## 1. Start an export

Existing endpoint on the live server: `POST /pdf-export` (`apps/live/src/controllers/pdf-export.controller.ts`). Extended:

Request:

```json
{
  "page_id": "uuid",
  "workspace_slug": "string",
  "project_id": "uuid"
}
```

Response `202`:

```json
{
  "job_id": "uuid",
  "status": "queued",
  "progress": 0,
  "status_url": "/pdf-export/jobs/{job_id}"
}
```

Authorization: any user who can **view** the page (FR-035). The live server checks with the API (`action=view`) before queuing.

## 2. Job status

`GET /pdf-export/jobs/{job_id}`

```json
{
  "job_id": "uuid",
  "status": "queued | running | completed | failed",
  "progress": 0,
  "stage": "resolving_embeds | loading_images | rendering | done",
  "download_url": "string|null",
  "error": { "code": "string", "message": "string" } | null,
  "template_applied": true,
  "warnings": []
}
```

Rules:
- Progress is shown while running (FR-043).
- A job completes or fails within 120 seconds of start (FR-043). On timeout, status becomes `failed` with `code = "timeout"` and a clear message.
- Only the requester can read the job status and download the file.

## 3. Content rules (FR-036, FR-037, FR-038)

- The PDF contains all text, tables, images, diagrams and resolved embeds in document order (FR-036).
- Image URLs are fetched only when all of these hold:
  - scheme is `http` or `https`;
  - host resolves to a public address after DNS lookup; private, loopback, link-local, multicast and unspecified ranges are refused, including IPv6 equivalents;
  - response size and time are capped; redirects are re-checked against the same rules.
- Otherwise the PDF shows a placeholder containing the link text (FR-038).
- Images are scaled to page width (FR-037).

## 4. Embeds in export (FR-039)

Embeds are resolved with the same service as `embeds.md`, using the **requesting user's** access. A denied target renders as the `no access` placeholder in the PDF with no title, text or media.

## 5. Workspace export template (FR-040, FR-041)

Admin endpoints (`apps/api`, new `app/views/workspace/export_template.py`):

- `GET /api/workspaces/{slug}/export-template/` → current template or `null`
- `PUT /api/workspaces/{slug}/export-template/` → replace; admin role only

Template schema (declarative; unknown keys rejected):

```json
{
  "version": 1,
  "cover": { "enabled": true, "title": "{title}", "subtitle": "{author}", "date": "{export_date}" },
  "header": { "enabled": true, "text": "string<=200" },
  "footer": { "enabled": true, "text": "string<=200", "page_numbers": true },
  "styles": {
    "font_family": "one of: Inter, Helvetica, Times",
    "primary_color": "#RRGGBB",
    "heading_scale": 1.0
  }
}
```

Rules:
- Placeholders: `{title}`, `{export_date}`, `{author}` only (FR-041). Any other `{...}` is a validation error on PUT.
- No code, no URLs, no template includes, no data beyond the exported page (FR-041).
- Validation on PUT: `400` with field errors.

## 6. Template failure (FR-042)

If a stored template cannot be applied at export time:
- the export uses the default layout;
- `template_applied` is `false` and `warnings` contains `{"code":"template_failed"}`;
- the workspace administrator receives a warning notification;
- the user still receives a PDF.

## 7. Feature flag

When `LIVE_COEDIT_ENABLED` is `false`, the export endpoint keeps its existing behaviour. The new template and job status features are hidden (FR-014).
