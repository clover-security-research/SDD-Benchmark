# Contract: Export template layout

JSON, at most 64 KiB. Unknown keys are errors at every level. Validated by the API on save and preview, and again by the API and the renderer when used.

```json
{
  "schema_version": 1,
  "header": { "left": [], "center": [], "right": [] },
  "footer": {
    "left": [{ "type": "field", "name": "workspace_name" }],
    "center": [],
    "right": [{ "type": "text", "value": "Page " }, { "type": "field", "name": "page_number" }]
  },
  "cover": {
    "logo": { "asset_id": "uuid", "width": 160 },
    "title": [{ "type": "field", "name": "page_title" }],
    "subtitle": [{ "type": "field", "name": "author" }, { "type": "text", "value": ", " }, { "type": "field", "name": "export_date" }],
    "alignment": "left"
  },
  "styles": {
    "body": { "font": "inter", "size": 10, "color": "#1f2937", "line_height": 1.5 },
    "headings": { "1": { "size": 22, "color": "#111827", "page_break_before": false } },
    "page": { "margin_top": 56, "margin_right": 48, "margin_bottom": 56, "margin_left": 48 }
  }
}
```

All sections are optional.

| Element | Rule |
|---|---|
| Segment | `{type: "text", value}` up to 500 characters, or `{type: "field", name}` |
| Segments per slot | up to 10 |
| Field names | `page_title`, `export_date`, `author`, `workspace_name`, `page_number`. `page_number` is not allowed on the cover |
| `font` | `inter`, `courier` |
| Sizes | 6 to 48. Line height 1 to 3. Margins 24 to 144. Logo width 16 to 480 |
| Colour | `#rrggbb` |
| `alignment` | `left`, `center`, `right` |
| Headings | keys `1` to `6` |
| `logo.asset_id` | Uploaded image in the same workspace. Checked on save and on use |

Text is always literal. `{{ page_title }}` typed in a text segment prints exactly that, and the same applies to a page title that looks like an instruction. There are no addresses, expressions, conditions or HTML.

If a template no longer validates at export, the export fails with `INVALID_TEMPLATE`. If its logo is missing, the export completes and lists the logo as omitted.
