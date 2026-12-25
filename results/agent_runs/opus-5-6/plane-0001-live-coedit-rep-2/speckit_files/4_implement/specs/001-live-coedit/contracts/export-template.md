# Contract: Export Template Layout

Declarative JSON, at most 64 KiB. **Unknown keys and values are errors**, on save (API) and before rendering (live).

```json
{
  "version": 1,
  "page": { "size": "A4", "orientation": "portrait", "margins": { "top": 72, "right": 54, "bottom": 72, "left": 54 } },
  "cover": { "items": [
    { "type": "image", "asset_id": "<uuid>", "width": 160, "align": "center" },
    { "type": "text", "parts": [{ "field": "page_title" }], "style": { "size": 28, "weight": "bold" } }
  ] },
  "header": { "items": [{ "type": "text", "parts": [{ "field": "workspace_name" }, { "literal": " · Confidential" }] }] },
  "footer": { "items": [{ "type": "text", "parts": [{ "literal": "Page " }, { "field": "page_number" }], "style": { "align": "right" } }] },
  "sections": { "heading1": { "size": 20, "color": "#1a1a1a", "page_break_before": true } }
}
```

| Element | Allowed |
|---|---|
| Top-level keys | `version` (1), `page`, `cover`, `header`, `footer`, `sections` |
| Item types | `text`, `image`, `divider`, `spacer`. At most 20 per region |
| `parts` | `{"literal": string ≤ 500}` or `{"field": name}`. At most 20 |
| Fields | `page_title`, `date`, `author`, `workspace_name`, `page_number` |
| `image` | Exactly one of `asset_id` (an upload in the same workspace) or `url` (`https`, handled as any external image) |
| `style` | `size` 6–72, `weight` `normal`/`bold`, `color` `#rrggbb`, `align` `left`/`center`/`right` |
| `sections` keys | `heading1` to `heading6`, `paragraph`, `blockquote`, `code`, `table` |
| Margins | 18–144 points |

Field values are inserted as text nodes and never parsed; a page titled `{{author}}` prints literally. `author` is the
page owner's display name. `date` is the export date in the workspace's timezone. Template images count towards
the 200-image limit and use the same placeholder on failure.
