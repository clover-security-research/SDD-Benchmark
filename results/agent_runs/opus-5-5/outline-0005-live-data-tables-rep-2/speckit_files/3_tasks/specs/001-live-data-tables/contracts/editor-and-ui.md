# Contract: Editor Node, Markdown Form and UI Surfaces

## `data_table` node

- Name: `data_table`. Group `block`. `atom: true`, `selectable: true`, `draggable: true`. Attrs are listed in [data-model.md §1](../data-model.md#1-data_table-document-node-prosemirror-in-document-content).
- Inserted with the `createDataTable(attrs)` command from the insert dialog. The `id` is always a new uuid.
- Id repair: `RepairPlugin` with `needsRepair = !node.attrs.id || seenIds.has(node.attrs.id)`. It runs only on local changes (FR-019).
- `toDOM` (server/static HTML): `<div class="data-table" data-id="…">` with a neutral placeholder text. It never includes source attrs.
- `leafText`: the column labels joined by tabs (for search and plain text).

## Internal Markdown form (round-trippable)

````text
```datatable
{"id":"…","source":"connection","connectionId":"…","path":"/stock?warehouse=RTM","arrayPath":"data.rows","columns":[{"key":"sku","label":"SKU"}],"refreshInterval":3600}
```
````

- The serializer writes the leading blank line separately from the opener, so list indentation and blockquote prefixes apply (`AGENTS.md`).
- The parser accepts only valid JSON that passes `DataTableUtils.validate`. Anything else stays a normal code block.
- With `commonMark: true` (Markdown leaving Outline), data tables are materialized as GFM tables from stored results before serialization.

## Exports

| Format | Content |
|--------|---------|
| Markdown / TextBundle | GFM table of the latest stored result, followed by `_Updated <date>_`. |
| HTML / (enterprise) PDF | `<table>` of the latest stored result, followed by the updated text. |
| JSON | Unchanged node JSON (configuration preserved, FR-039). |
| Reader-identity tables | Rows from the exporting user's own result, or an empty table with "Data not loaded yet". |

## Slash command

Block menu item `name: "data_table"`, title "Data table", keywords `data table live csv json sheets`. It is reached by `/data` and by searching "table" (spec Assumption 4). It is hidden when `team.dataTablesEnabled` is false.

## Settings → Data (`/settings/data`)

| Viewer | Sees |
|--------|------|
| Member | Connection list (name, sign-in type, creator, available in). Rows are not clickable (FR-005). |
| Admin | List + **New connection**, edit, **Test**, delete. A **Reach internal services** toggle (shown with an explanation). A **Needs a new owner** section with a bulk **Notify editors** button. |
| Guest | No access to the page. |

The secret field is a password input that shows "Saved, enter a new value to replace it" when `hasSecret`. It is never pre-filled (Story 1 #2).

## Table UI states (signed-in)

| Status | Readers | Editors |
|--------|---------|---------|
| ok | Table + "Updated N minutes ago". Sort and filter are client-side and not saved. Download as CSV if allowed | + menu: Refresh now, Inspect, Edit |
| error | Last good rows + Updated label | + error marker and "Inspect" |
| unavailable | Neutral placeholder | "This connection isn't available in this collection." |
| sourceRemoved | "Source removed" + last rows (≤ 30 days) | same |
| reconnectGoogle | Last rows | "Reconnect Google" / **Use my Google account** |
| disabled | Static placeholder + last rows | same |
| notice truncatedRows | "Showing the first 5,000 rows" | same |

Shared pages show only the rows, the Updated label, "Data not loaded yet" or "Sign in to see this table". They never show actions.

## Google Sheets integration (plugin `googlesheets`)

- Settings → Integrations → Google Sheets: **Connect** starts OAuth (`googlesheets.callback` with state nonce and the scope `spreadsheets.readonly`). **Disconnect** calls `integrations.delete`.
- OAuth callback route: `GET /api/googlesheets.callback`. On success it redirects to the integration settings page, and on failure it redirects with `?error=`.
