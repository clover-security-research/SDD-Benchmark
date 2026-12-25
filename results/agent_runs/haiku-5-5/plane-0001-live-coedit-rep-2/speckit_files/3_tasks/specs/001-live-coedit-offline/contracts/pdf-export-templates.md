# Contract: PDF Export and Export Templates

**Covers**: FR-038..FR-046, SC-009, US6
**Server**: `apps/live` (existing `pdf-export` controller and service, extended) and `apps/api` (template upload)
**Routes**: export keeps its existing route `POST /pdf-export` on the live server; template upload is a workspace admin route `POST /api/workspaces/{slug}/export-templates/`, and `GET` lists the active template.

## Export — POST `/pdf-export` (live server, existing route)

Request (existing body plus one optional field):

```json
{
  "pageId": "<uuid>",
  "workspaceSlug": "acme",
  "projectId": "<uuid>",
  "title": "Runbook",
  "author": "Ana",
  "subject": "...",
  "pageSize": "A4",
  "pageOrientation": "portrait",
  "fileName": "runbook.pdf",
  "noAssets": false,
  "templateId": "<uuid, optional>"
}
```

- Authentication: the caller's cookie (existing). Read access is checked through the page access call. Guests may export only published pages and only content they may see (FR-046).
- Response: the PDF stream as today, with `Content-Type: application/pdf`. The file is streamed and not stored (FR-045).

### Behavior

| Requirement | Behavior |
|-------------|----------|
| Text, images, embeds (FR-038) | Embeds are resolved with the viewer's access (`embeds.md`). Denied or unavailable embeds render as their placeholder text. |
| Image fetch (FR-039, FR-040) | Each image URL goes through `lib/pdf/safe-fetch.ts`: only `http`/`https`; private, loopback, link-local, and metadata addresses are refused, on the first request and on every redirect hop. A refused or failed image becomes a placeholder box at its position. The export still completes. |
| Image limits (FR-041) | 10 s and 20 MB per image. Exceeding either counts as a failed image (placeholder). |
| Export limits (FR-041) | 60 s total and 200 pages. Exceeding either fails the whole export. No partial file is delivered. |
| Template (FR-042) | If `templateId` is given, the active template's header, footer, cover, and styling are applied, and the computed fields `page.title`, `export.date`, and `page.author` are filled. |

### Export errors

| Status | Code | When |
|--------|------|------|
| 400 | `invalid_request` | Body fails validation |
| 401 | `authentication_required` | No cookie |
| 404 | `page_not_found` | No read access (no content returned) |
| 413 | `export_too_large` | Page exceeds 200 pages |
| 504 | `export_timeout` | Export exceeds 60 s |
| 400 | `template_not_found` | `templateId` not an active template in the workspace |

## Template definition (declarative, FR-043)

Only these top-level keys are allowed. Anything else is rejected.

```json
{
  "header": { "left": "<text>", "center": "<text>", "right": "<text>" },
  "footer": { "left": "<text>", "center": "{{page.number}} of {{page.count}}", "right": "<text>" },
  "cover": { "enabled": true, "title": "{{page.title}}", "subtitle": "<text>", "date": "{{export.date}}", "author": "{{page.author}}" },
  "styles": {
    "fontFamily": "Inter | Helvetica | Times-Roman",
    "headingColor": "#1F2937",
    "bodyColor": "#111827",
    "fontSize": 11,
    "marginMm": 20
  }
}
```

### Computed fields (only these three)

- `{{page.title}}`
- `{{export.date}}`
- `{{page.author}}`

`{{page.number}}` and `{{page.count}}` are layout fields the renderer provides for footers. They are not data fields. Any other `{{...}}` token fails validation.

## Upload — POST `/api/workspaces/{slug}/export-templates/` (workspace admin)

Request:

```json
{ "name": "Compliance", "schema_version": 1, "definition": { } }
```

Validation (FR-043, FR-044), each failure returns the offending path:

| Check | Example message |
|-------|-----------------|
| Unknown key | `definition.footer.logo: unsupported key "logo"` |
| Non-declarative content (URLs, file refs, code, template expressions) | `definition.header.left: external URL is not allowed` |
| Unknown computed field | `definition.cover.title: unsupported field "{{page.secret}}"` |
| Font not in allow-list | `definition.styles.fontFamily: "Comic Sans" is not an allowed font` |
| Colors not hex | `definition.styles.bodyColor: must be a hex color` |
| Size over 64 KB | `definition: template exceeds 64 KB` |

Response:
- 201 with the stored template when valid. Uploading a new template makes it the active one, and the previous active template is deactivated in the same transaction (partial unique constraint, data-model.md).
- 400 with `{ "errors": [ { "path": "definition.footer.logo", "message": "unsupported key \"logo\"" } ] }` when invalid. Nothing is stored (FR-044).
- 403 for non-admins.

## Tests (per AGENTS.md)

- `apps/live/tests/lib/pdf/safe-fetch.test.ts`: private, loopback, link-local, metadata addresses refused; redirect to a private address refused (edge case); DNS rebinding (connected IP re-checked).
- `apps/live/tests/lib/pdf/limits.test.ts`: 10 s and 20 MB per image produce placeholders; 60 s or 200 pages fail with no partial output (US6 scenario 5).
- `apps/live/tests/lib/pdf/template-render.test.ts`: header, footer, cover, and the three computed fields appear (US6 scenario 3).
- `apps/api/plane/tests/unit/utils/test_export_template_validation.py`: every rejection row above produces a path and a message (US6 scenario 4).
