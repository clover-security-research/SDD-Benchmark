# Contract: Export template definition (`PageExportTemplate.definition`, schema_version 1)

The definition is **declarative only**: there are no expressions, scripts, HTML, CSS or URLs except as noted. Unknown keys anywhere are rejected. It is validated by DRF serializers at upload (Django) and again by an Effect `Schema` before rendering (live).

```jsonc
{
  "page": {
    "size": "A4" | "A3" | "A2" | "LETTER" | "LEGAL" | "TABLOID",       // default A4
    "orientation": "portrait" | "landscape",                          // default portrait
    "margins": { "top": 0-144, "right": 0-144, "bottom": 0-144, "left": 0-144 } // points
  },
  "cover":  { "enabled": true,  "blocks": [Block, ...] },             // optional
  "header": { "blocks": [Block, ...], "height": 0-144 },              // optional, every page
  "footer": { "blocks": [Block, ...], "height": 0-144 },              // optional, every page
  "styles": {                                                         // optional
    "body":    Style,
    "heading1": Style, "heading2": Style, "heading3": Style,
    "code": Style, "table": Style
  }
}
```

**Block** (exactly one of):

| `type` | Fields |
|---|---|
| `text` | `value: string ≤ 2000` (may contain placeholders), `style?: Style` |
| `image` | `asset_id: uuid` (a workspace asset) **or** `url: https URL whose host is on COEDIT_EXPORT_IMAGE_HOSTS`, `width?: 1-600`, `height?: 1-600`, `align?: left\|center\|right` |
| `page_number` | `format?: "{page}" \| "{page} / {total}"`, `style?: Style` |
| `spacer` | `height: 1-288` |
| `divider` | `color?: #RRGGBB`, `thickness?: 0.5-4` |

**Style**: `{ fontSize?: 6-72, fontWeight?: "normal"|"bold", italic?: boolean, color?: "#RRGGBB", align?: "left"|"center"|"right"|"justify", marginTop?: 0-72, marginBottom?: 0-72 }`. The font family is fixed to the bundled Inter font.

**Placeholders**: the only allowed placeholders are `{{page_title}}`, `{{export_date}}`, `{{author}}` (the exporting user's display name), `{{workspace_name}}` and `{{page_owner}}` (display name). Any other `{{…}}` token makes the definition invalid. Substitution is literal string replacement after rendering-safe escaping, and nothing is evaluated.

**Limits**: at most 200 blocks in total, and at most 64 KiB once serialised.
