# Contract: `dataTable` Document Node

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [research.md](../research.md) (R-01, R-09, R-10)

The live table is a ProseMirror block in `shared/editor/nodes/DataTable.tsx`. Its attributes are the only persisted configuration. Rows are never stored in the node (FR-038).

## Node name

`dataTable`

## Group and kind

- Group: `block`.
- Atom: `true`. Editing happens through the insert dialog and the table menu, not inline.
- Content: none.

## Attributes

| Attribute | Type | Default | Notes |
|---|---|---|---|
| `id` | string (UUID) | assigned by `RepairPlugin` | Equals `DataTable.id` in the index (data-model.md) |
| `sourceType` | `"connection" \| "link" \| "sheet"` | required | |
| `connectionId` | string \| null | null | Set for `connection`; kept after the connection is deleted |
| `path` | string \| null | null | Appended to the connection `baseUrl`; may include a query string; must not change host or scheme (FR-012) |
| `arrayPath` | string \| null | null | JSON array selector, dot and bracket notation (`$.items`, `$.data.rows`) (FR-013) |
| `link` | string \| null | null | `http` or `https` only, for `link` sources |
| `spreadsheetId` | string \| null | null | Set for `sheet` |
| `range` | string \| null | null | Set for `sheet`, for example `KPIs!A1:H40` |
| `authorId` | string \| null | null | Sheets only. Member whose Google account reads the sheet (FR-030) |
| `columns` | `{ key: string, label: string }[]` | `[]` | Selected columns and display labels (FR-011) |
| `refreshInterval` | `"5m" \| "15m" \| "1h" \| "6h" \| "daily" \| "manual"` | `"1h"` | (FR-018) |
| `title` | string \| null | null | Optional caption |

**Validation** (`validate` on attrs and in `DataTable.schema`):
- `sourceType` is required, and only the attributes for that source are set.
- `link` is rejected unless it parses as `http` or `https` (US3 scenario 3).
- `columns` keys are unique. Labels are plain text.

## Parse rules

- From HTML (`parseDOM`): `div[data-type="data-table"]`. Attributes are read from `data-*` attributes. Unknown attributes are dropped.
- Rows are not parsed from HTML. A pasted or imported table with no configuration becomes an ordinary table, not a `dataTable` node.

## Serialize rules

- `toDOM`: renders a placeholder `div[data-type="data-table"]` with the `data-*` attributes. Any URL written to `href` or `src` passes through `sanitizeUrl()` (AGENTS security rule). Rows are not written to the DOM.
- Markdown (`toMarkdown`): writes a leading blank line separately from the block opener. Lists and blockquotes add their prefixes to the opener (AGENTS rule for block serializers). The configuration is not written to Markdown. Only the static table produced at export is written (FR-036, FR-037).
- Parse, serialize, and parse again must produce the same node inside lists and blockquotes, including after empty paragraphs. Covered by a round-trip test.

## Export contract

| Export | Node output |
|---|---|
| HTML, Markdown, PDF | Static `table` built from the node's latest `DataTableResult.rows` and `columns`. The table is not live. A caption shows "Updated N minutes ago" from `lastSuccessAt`. A table with no result shows "Data not loaded yet". (FR-036) |
| JSON | The full node with all attributes. Import restores it as a live table that resumes refreshing (FR-037). |
| Markdown import | Static table only, without configuration (FR-037). |
| Document copy, paste, duplicate, template, move | The node is copied with all attributes. Copies share a result only when their request hash matches (FR-008, edge cases). |

## Document load and save

- Load: the node is included in `Document.content` like any other block. Results load separately through `dataTables.results` (FR-038).
- Save: the server syncs `data_tables` rows from the node list in a transaction after the document update commits (`DataTablesIndexProcessor`, scheduled from `afterCommit`, non-fatal, research.md R-03).
- Revision history: restoring a revision restores the node's attributes. Results are fetched again (edge case).

## Collaboration

- Node repairs (missing `id`, invalid attributes) run through `RepairPlugin`.
- Any `appendTransaction` change is guarded with `isLocalDocChange` from `shared/editor/lib/multiplayer.ts`, so remote edits do not trigger writes from every client.

## Permissions summary

| Action | Who |
|---|---|
| View the table and its result | Anyone who can read the document, or a public share visitor (stored result only) |
| Edit range, columns, label, interval, path | Anyone who can edit the document (FR-031) |
| Refresh now, Inspect | Anyone who can edit the document (FR-019, FR-040) |
| Use my Google account | Any editor (FR-032) |
| Download CSV | Anyone who can read, if the document's download permission allows (FR-039) |
