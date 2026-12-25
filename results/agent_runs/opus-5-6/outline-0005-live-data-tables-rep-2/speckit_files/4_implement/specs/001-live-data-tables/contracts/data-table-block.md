# Contract: Data Table Block

The block as stored in documents, exchanged in Markdown and shown to the public. Everything here is untrusted input when read by the server.

## Editor node

Name `data_table`. Block-level atom, no content, selectable, draggable.

| Attribute | Type | Rules |
|---|---|---|
| `id` | string | UUID. A `RepairPlugin` replaces missing or repeated IDs in response to local edits only |
| `source` | object or null | See `source` in [api.md](./api.md#other-endpoints). Default `null`, as in public content |
| `rowsPath` | string or null | JSON row list, for example `$.data.rows`; at most 500 characters |
| `columns` | array | `{ key, label }`; 1 to 100; keys unique |
| `refreshInterval` | number or null | 300, 900, 3600 (default), 21600, 86400, or `null` for manual only |

- An invalid block is kept unchanged in the document, shows "This table's settings are not valid" and is never loaded.
- The account holder is not an attribute. A `holder` or similar field in content is ignored.
- `leafText` is empty, so settings never appear in plain text, search context or notifications.
- `toDOM` writes `<div class="data-table" data-…>` with JSON attributes, for copy and paste within Outline. Server-side HTML always passes through the public form first.
- The node stays in the schema when the feature is off.

## Public form

```json
{ "type": "data_table", "attrs": { "id": "…", "columns": [{ "key": "sku", "label": "SKU" }] } }
```

`source`, `rowsPath` and `refreshInterval` are left out of the JSON. The node's defaults fill them in as `null` when the page renders, and the block treats a `null` source as public content.

## Markdown

```markdown
<!-- outline-data-table {"id":"…","source":{"kind":"link","url":"https://…"},"columns":[…],"refreshInterval":3600} -->

| SKU | Stock |
| --- | --- |
| A-100 | 42 |

<!-- /outline-data-table -->
```

- Other tools show an ordinary table.
- In the JSON, `<`, `>`, `&` and `-` are written as `\u003c`, `\u003e`, `\u0026` and `\u002d`, so a value cannot close the comment.
- A block rule recognizes the opening comment, reads the settings and discards everything up to the closing comment. Rows are never read back. A missing closing comment ends the block at the first line that is not blank or part of a table.
- Cell text escapes `|`, backslash, line breaks and Markdown syntax, so it stays plain text (FR-021).
- The opener is written separately from the leading blank line, so lists and quotes prefix it correctly. Parse, serialize, parse must give an equal structure inside both.

| Mode | Settings | Rows | Used by |
|---|---|---|---|
| `settings` (default) | yes | no | MCP and API editing, signed-in Markdown |
| `export` | yes | yes | Markdown, TextBundle and OKF exports |
| `public` | no | yes | Shared page Markdown |
| `omit` | no | no | `documents.text`, which feeds search |

With no stored rows, `export` and `public` write "Data not loaded yet". For identity connections they write "This table shows different rows to each reader."

## HTML

A plain `<table>` with escaped text, no links, and an "Updated …" caption. The same notices replace rows when there are none.

## Lifecycle

| Action | Settings | Loads? |
|---|---|---|
| Move document | Kept | Yes, by the existing approval |
| Duplicate, create from template, paste elsewhere | Kept | Connection: if available there. Link: yes. Sheet: after **Use my Google account** |
| Import, same workspace | Kept | As above |
| Import, other workspace | Kept | Connection: "Source removed" |
| Restore revision | Restored | If that source is still approved, or available now |
