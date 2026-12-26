# Contract: Export Template Definition (schema version 1)

A template is a JSON document stored in `PageExportTemplate.definition`. It is **data only**: there is no expression language, no conditionals, no loops, no includes, no URLs and no file paths. The schema is closed — unknown keys are rejected. The same rules are enforced by the Django serializer on save and by the live server before use.

## Shape

```json
{
  "page": {
    "size": "A4",
    "orientation": "portrait",
    "margins": { "top": 72, "right": 56, "bottom": 72, "left": 56 }
  },
  "cover": {
    "enabled": true,
    "logo_asset_id": "<uuid or null>",
    "title": "{{page_title}}",
    "subtitle": "Prepared by {{author}} on {{export_date}}",
    "align": "center"
  },
  "header": { "left": "Acme Corp", "center": "", "right": "{{page_title}}", "logo_asset_id": null },
  "footer": { "left": "{{export_date}}", "center": "", "right": "Confidential", "show_page_numbers": true },
  "styles": {
    "font_family": "Inter",
    "base_font_size": 11,
    "text_color": "#1f2937",
    "heading_color": "#111827",
    "accent_color": "#3f76ff",
    "headings": { "h1": { "font_size": 22 }, "h2": { "font_size": 17 }, "h3": { "font_size": 14 } },
    "section_spacing": 12
  }
}
```

## Rules

| Path | Rule |
|------|------|
| whole document | JSON object; serialized size ≤ 32 KB; only the keys shown above; every key optional (defaults apply) |
| `page.size` | one of `A4`, `A3`, `A2`, `LETTER`, `LEGAL`, `TABLOID` |
| `page.orientation` | `portrait` or `landscape` |
| `page.margins.*` | number, 0–200 (points) |
| `cover.enabled`, `footer.show_page_numbers` | boolean |
| `cover.align` | `left`, `center` or `right` |
| `*.logo_asset_id` | null or the UUID of an image asset in the same workspace |
| text fields (`cover.title`, `cover.subtitle`, `header.*`, `footer.left/center/right`) | string, ≤ 200 characters, plain text |
| `styles.font_family` | one of the fonts bundled with the export service (initially `Inter`) |
| `styles.base_font_size`, `styles.headings.*.font_size` | number, 6–48 |
| `styles.*_color` | `#rrggbb` |
| `styles.section_spacing` | number, 0–72 |

## Computed fields

Text fields may contain these tokens and no others:

| Token | Value |
|-------|-------|
| `{{page_title}}` | the page's title at export time |
| `{{export_date}}` | the export date in the workspace's timezone, ISO `YYYY-MM-DD` |
| `{{author}}` | the page owner's display name |

- Substitution is a literal string replacement performed once; substituted values are never scanned for tokens again.
- Any other `{{…}}` sequence, or an unterminated `{{`, makes the template invalid.
- Values are rendered as text; nothing in a template or a substituted value is interpreted as markup.

## Rejection

A template that breaks any rule is rejected with a list of `{ "path": "<json path>", "rule": "<which rule>" }` entries. It is not saved, and no export is produced from it (US6-7). A stored template that no longer validates (for example after a schema change) makes the export fail with the same explanation rather than falling back silently.

## Processing bounds

Template validation and application count against the export's overall 60-second deadline and output-size limit ([live-http.md](./live-http.md)).
