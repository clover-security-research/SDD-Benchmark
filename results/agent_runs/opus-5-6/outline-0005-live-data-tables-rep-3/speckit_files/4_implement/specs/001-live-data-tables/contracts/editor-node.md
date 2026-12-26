# Contract: Editor Block and Document Formats

## Node

`data_table`: block, atom, selectable, no content, no marks. Not allowed in basic or comment editors.

```jsonc
{
  "type": "data_table",
  "attrs": {
    "id": "0b5c3a52-…",
    "source": { "type": "connection", "connectionId": "…", "path": "/stock?warehouse=RTM" },
    "selector": { "format": "json", "rowPath": "/items" },
    "columns": [{ "key": "sku", "label": "Item" }],
    "refreshInterval": 3600
  }
}
```

Other sources:

```jsonc
{ "type": "link", "url": "https://example.com/prices.csv" }
{ "type": "sheets", "spreadsheetId": "1AbC…", "range": "KPIs!A1:H40", "authorId": "…" }
```

## Forms of the block

| Where | Contents |
|---|---|
| Signed-in document data, revisions, JSON export | All attributes, no rows |
| Shared page data | `id` and `columns: [{ label }]` only |
| Clipboard HTML | All attributes as JSON, plus the source document id |
| Internal Markdown | `[[data-table:<id>]]` on its own line |
| Exported Markdown, HTML, PDF | Static table and "Updated <date>", or "Data not loaded yet" |
| Plain text, search index, email | Nothing from the source |

**Rules**
- `toDOM` output is safe only after `removeDataTableSources`. Server code that renders HTML removes sources first.
- A token in Markdown can only restore a table that is already in the document being edited. Otherwise it is dropped.
- JSON import keeps the block as it is. A connection or author from another workspace shows a placeholder.

## Editing

- `/data` shows **From a connection**, **From a link** and **From Google Sheets**. Connections need at least one that is usable in the document's collection.
- Changing a source, columns, labels or interval is one attribute change, so undo and collaboration work as normal.
- Two blocks with the same id: the locally added copy gets a new id. Documents written through the API or import are corrected on save.
- Unknown attributes are ignored. An unreadable block shows "This table is not set up".

## Display

| Situation | Reader | Editor also sees |
|---|---|---|
| Rows | Table, "Updated 12 minutes ago", sort, filter | Refresh now, Settings, Inspect |
| Stale | Rows, stale notice | Error and Inspect |
| No rows yet | "Data not loaded yet" | Refresh now |
| Cut at a limit | "Showing the first 5,000 rows" | Same |
| Personalized, on a share | "This table is personal to each reader" | n/a |
| Not available here, removed, needs an account | General message, plus last rows where allowed | Reason and the action that fixes it |

- Sort and filter are held in memory for that reader only.
- Cells are rendered as text. `http`, `https` and `mailto` values become links through `sanitizeUrl`.
- The table uses semantic markup with header cells, `aria-sort`, and a live region for refresh results.
- Older revisions show a placeholder, not current rows.
- `EDITOR_VERSION` is 18.0.0.
