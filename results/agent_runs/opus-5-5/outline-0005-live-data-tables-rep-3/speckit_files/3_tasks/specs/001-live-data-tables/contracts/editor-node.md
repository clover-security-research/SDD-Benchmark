# Editor & Content Contract: `data_table` node

**Feature**: `001-live-data-tables` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md §2](../data-model.md#2-data-table-block-prosemirror-node-data_table)

This contract is the stable interface between the document content, the collaboration server, the API (`documents.*` JSON and Markdown), exports and imports.

## ProseMirror JSON

```json
{
  "type": "data_table",
  "attrs": {
    "id": "7c0e4b2a-3f1d-4a8e-9c55-1f2b7d3c9a10",
    "source": "connection",
    "connectionId": "0f6c…",
    "path": "/stock?warehouse=RTM",
    "url": null,
    "spreadsheetId": null,
    "range": null,
    "authorId": null,
    "format": "auto",
    "rowsPath": "$.items",
    "columns": [{ "key": "sku", "label": "SKU" }, { "key": "qty", "label": "Quantity" }, { "key": "cost", "label": "Cost", "hidden": true }],
    "refreshInterval": 3600
  }
}
```

- The node never contains rows, secrets or reader identity.
- Document payloads for signed-in readers and share visitors include the node unchanged (FR-031).
- Unknown extra attrs are dropped by the schema, and invalid values render the invalid placeholder ([data-model.md §2](../data-model.md#2-data-table-block-prosemirror-node-data_table)).

## Markdown (internal / API `text`)

````markdown
```datatable
{"id":"7c0e…","source":"connection","connectionId":"0f6c…","path":"/stock?warehouse=RTM","format":"auto","rowsPath":"$.items","columns":[{"key":"sku","label":"SKU"}],"refreshInterval":3600}
```
````

- The leading blank line is written separately from the opener, so the block nests in lists and blockquotes.
- The `authorId` is omitted, and imports always need Sheets re-authorization (FR-040).
- `parse → serialize → parse` must be structurally equal, including inside lists and blockquotes and after empty paragraphs.

## Markdown export (file leaves Outline)

````markdown
```datatable
{…config…}
```

| SKU | Quantity |
| --- | --- |
| A-1 | 12 |
````

- On re-import, a `datatable` fence immediately followed by a table becomes one `data_table` node, and the snapshot table is discarded.
- Personalized tables produce the paragraph `Personalized table not exported` instead of the table.
- Tables without a result produce `Data not loaded yet`.

## HTML / PDF export

Each node becomes an ordinary `<table>` of the latest cached result. Visible columns are used, with labels in `<th>` and text-only cells escaped by the serializer, followed by `<p>Updated {date}</p>`. Exports never fetch (FR-030).

## JSON export / import

The ProseMirror JSON is kept as is, and tables work again after import. Sheets tables show "Use my Google account" until re-authorized.

## Client behaviour (node view, `app/editor/components/DataTable/`)

| Viewer | Sees | Controls |
|--------|------|----------|
| Share visitor | Rows, "Updated N minutes ago", or "Data not loaded yet", "Sign in to view this table" or "Source removed" | Local sort and filter only |
| Reader (viewer, guest, member without edit) | Rows and "Updated …" | Local sort and filter, and Download CSV if `download` is allowed |
| Editor | The above plus error badge, status notices ("This connection isn't available in this collection", "Use my Google account", "Reconnect Google", "Needs a new owner") | Refresh now, Inspect, Settings, Download CSV |

- Sorting and filtering are component state and are never written to the document (FR-020).
- Cells are rendered as React text children, never with `dangerouslySetInnerHTML`, and values that look like URLs are not linkified (FR-022).
- CSV download uses visible columns and labels, with `CSVHelper.escapeCSVField` applied to every cell (FR-021).
- "Copy as cURL" builds the command from the masked `RequestSnapshot`. The secret stays the `<connection secret>` placeholder (FR-035).

## Block menu

The block menu has one entry, "Data table", with the keywords `data table csv json sheet sheets api connection`. It opens the insert dialog with three tabs: "From a connection", "From a link" and "From Google Sheets". The connection list in the dialog is filtered to connections that are `isAvailableIn(document.collectionId)`. The entry is hidden when the feature is disabled for the workspace or the instance.
