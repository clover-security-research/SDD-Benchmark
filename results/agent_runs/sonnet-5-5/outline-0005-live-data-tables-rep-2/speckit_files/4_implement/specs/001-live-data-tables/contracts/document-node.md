# Contract: `data_table` document node

Block, atom, non-editable content, group `block`. Attributes:

| Attr | Type | Default |
|---|---|---|
| tableId | string UUID | generated; regenerated on copy/duplicate/template/import and on in-document duplicates |
| sourceType | `connection` \| `link` \| `sheets` | `connection` |
| connectionId | string \| null | null |
| path | string | "" (appended to base address; may include query) |
| url | string \| null | link source (http/https) |
| spreadsheetId | string \| null | |
| range | string \| null | e.g. `Sheet1!A1:F100` |
| authorId | string \| null | Sheets author |
| jsonPath | string[] \| null | keys to the rows array (JSON) |
| columns | `{key,label}[]` | [] (empty = all columns) |
| refreshInterval | `5m`\|`15m`\|`1h`\|`6h`\|`1d`\|`manual` | `1h` |

- `toDOM`: placeholder container with `data-table-id`; any URL written only via `sanitizeUrl()`.
- Markdown: `<!-- data-table:<base64url(JSON attrs)> -->` followed by a static table (latest result) on export; parser consumes comment + following table into the node.
- Plain text / email: static table if available, else omitted.
- Never contains rows, secrets, or response data.
