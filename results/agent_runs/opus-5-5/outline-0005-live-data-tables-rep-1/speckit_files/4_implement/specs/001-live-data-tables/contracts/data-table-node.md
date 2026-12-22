# Contract: `data_table` Document Node

**Feature**: `001-live-data-tables` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md) §2

The block is part of the document schema shared by the web editor, the collaboration server, the API, importers and exporters. It is defined in `shared/editor/nodes/DataTable.ts` and added to `richExtensions` in `shared/editor/nodes/index.ts`.

## Schema

```ts
{
  name: "data_table",
  group: "block",
  atom: true,
  selectable: true,
  draggable: true,
  attrs: {
    id: { default: null },             // string
    sourceType: { default: "link" },   // "connection" | "link" | "sheets"
    connectionId: { default: null },
    path: { default: null },
    url: { default: null },
    spreadsheetId: { default: null },
    range: { default: null },
    rowsPath: { default: null },
    columns: { default: [] },          // { key: string; label: string }[]
    refreshInterval: { default: "1h" },// "5m" | "15m" | "1h" | "6h" | "1d" | "manual"
    authorId: { default: null },
  },
}
```

- `parseDOM`: `div[data-type="data-table"]` with attributes from `data-*` (JSON for `columns`); values are validated against `DataTableValidation` and invalid values fall back to defaults.
- `toDOM`: `div[data-type="data-table"][data-id]` containing a placeholder. Any URL written to an `href` uses `sanitizeUrl()` (`AGENTS.md` Security rule for `toDOM`). The placeholder never includes rows.
- Ids: a `RepairPlugin` assigns a UUID when `id` is missing and replaces duplicates (the later occurrence gets a new id) — FR-011. Server-side, `ProsemirrorHelper.assignMissingIds` is extended to cover `data_table` for API-created content.

## Editor commands

- `createDataTable(attrs)` — inserts the node at the selection (editors only).
- `updateDataTable(pos, attrs)` — replaces attrs; when `sourceType === "sheets"` and `spreadsheetId` or `range` changes, the client must call `dataTables.authorize` first and set `authorId` to the returned id in the same transaction.
- Commands accept `view` and pass it to chained steps, as other table commands do.

## Markdown

Serializer (used for signed-in text and clipboard; leading blank line written separately so list and blockquote prefixes apply):

````markdown
```data-table
{"id":"…","sourceType":"connection","connectionId":"…","path":"/stock?warehouse=RTM","rowsPath":"items","columns":[{"key":"sku","label":"SKU"}],"refreshInterval":"1h"}
```
````

Parser: a fence with info string `data-table` whose body is valid JSON becomes a `data_table` node with validated attributes; invalid JSON stays an ordinary code fence. Parse → serialize → parse must be structurally equal, including inside lists and blockquotes and after empty paragraphs.

Exports (`DataTableHelper.inlineResults`): the static table of the latest stored result (GFM table), or a paragraph note, followed by the same fenced config block so re-import restores the live table (FR-010, FR-044).

## Public share form

`DataTableHelper.stripForPublic(data)` replaces attributes with `{ id }` (all other attributes take their defaults) before data and text are sent to share visitors (FR-043).

## Plain text / search

`toPlainText` returns the column labels only, so search indexes never contain source details or rows.
