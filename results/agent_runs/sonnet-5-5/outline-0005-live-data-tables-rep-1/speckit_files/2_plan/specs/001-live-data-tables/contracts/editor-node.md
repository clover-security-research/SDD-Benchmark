# Editor Node Contract: `data_table`

**Group**: block, atom (non-editable content), draggable.

## Attributes
| Attr | Type | Notes |
|---|---|---|
| `id` | string | stable block id, assigned by a `RepairPlugin`-based plugin when missing |
| `source` | `"connection" \| "link" \| "sheets"` | |
| `connectionId` | string \| null | |
| `path` | string | appended to base URL; may include query string |
| `link` | string \| null | public CSV/JSON URL |
| `spreadsheetId`, `range` | string \| null | e.g. `KPIs!A1:H40` |
| `arrayPath` | string \| null | e.g. `$.items` for JSON |
| `authorId` | string \| null | Sheets author (display hint; the server binding is authoritative) |
| `columns` | `{key: string, label: string}[]` | only these are ever served |
| `refreshInterval` | `300 \| 900 \| 3600 \| 21600 \| 86400 \| 0` | `0` = manual; default 3600 |

No rows, results or secrets are stored in the node.

## Serialization
- **JSON / Y.js**: attrs as above (round-trips on JSON export/import).
- **Markdown**: opener written separately from the leading blank line; body is the latest stored result rendered as a static GFM table, preceded by a hidden comment marker carrying the attrs so re-import restores the block. Reader-identity tables emit a placeholder paragraph.
- **HTML/PDF**: static `<table>` from the stored result or placeholder; no fetch.
- **toDOM**: `div[data-data-table]` with only sanitized attributes (no raw URLs).

## Commands and UI
- Slash `/data` with items "From a connection", "From a link", "From Google Sheets" (hidden when the feature is off).
- Node view states: loading, ok (with "Updated … ago"), stale/error indicator (editors), `needsSetup`, `needsReconnect`, `sourceRemoved`, `notLoaded`, `unavailable`, reader-specific placeholder.
- Menu: Inspect, Refresh now, Edit source, Use my Google account (editors only); Download CSV (if permitted); local sort/filter for all readers.

## Plugins
`DataTableIdPlugin` (RepairPlugin) assigns ids and regenerates duplicates; it does not write the server binding. Pasting a block mints a new id (so it needs setup) except within the same document revision/duplication flows handled server-side.
