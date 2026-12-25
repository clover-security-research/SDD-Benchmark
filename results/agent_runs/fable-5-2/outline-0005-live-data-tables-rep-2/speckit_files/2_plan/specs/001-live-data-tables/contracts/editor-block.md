# Editor Block Contract: `data_table`

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) (section 8)

The contract for the block as it appears in document content, Markdown, the clipboard, shared pages and exports.

## 1. ProseMirror node

| Property | Value |
|---|---|
| Name | `data_table` |
| Group | `block` |
| Atom | yes; no content, selectable, draggable |
| Defined in | `shared/editor/nodes/DataTable.tsx`, registered in `shared/editor/nodes/index.ts` |
| Attributes | `id`, `kind`, `connectionId`, `path`, `url`, `spreadsheetId`, `range`, `authorId`, `rowsPath`, `columns`, `refreshInterval` (types and limits in the data model) |

JSON form in `documents.content`, revisions, the collaborative state and JSON export:

```json
{
  "type": "data_table",
  "attrs": {
    "id": "0d6c6f0e-…",
    "kind": "connection",
    "connectionId": "7a1e…",
    "path": "items?status=open",
    "rowsPath": "data",
    "columns": [{ "key": "sku", "label": "SKU" }, { "key": "on_hand", "label": "On hand" }],
    "refreshInterval": "1h"
  }
}
```

Attributes that do not belong to the node's `kind` are dropped by the shared zod schema. Rows are never stored in the node.

## 2. Identity

- A node without an `id` gets one from `RepairPlugin` on the client and `ProsemirrorHelper.assignMissingIds` on the server.
- When a local change leaves two `data_table` nodes with the same `id` in one document, `RepairPlugin` gives the later one a new `id`.
- The server resolves an `id` to the first matching node in document order.

## 3. Markdown

Used for the document `text` field, the Markdown document API and MCP edits, so that a Markdown round trip does not lose the block.

```text

:::data-table
{"id":"0d6c6f0e-…","kind":"link","url":"https://example.org/report.csv","columns":[],"refreshInterval":"1h"}
:::
```

- Exactly one JSON line between the markers. Invalid JSON or attributes parse as a plain paragraph containing the text.
- The serializer writes the leading blank line separately from the opener so that list indentation and blockquote prefixes apply to the opener.
- Required tests: parse/serialize/parse equality at the top level, inside list items and inside blockquotes, including after an empty paragraph; a Markdown patch edit elsewhere in the document leaves the block untouched.

**File exports** in Markdown and HTML do not use this form. They contain a static table (section 6).

## 4. DOM and clipboard

`toDOM` emits:

```html
<div class="data-table" data-id="…" data-config="{…attrs as JSON…}"></div>
```

`parseDOM` reads `data-config` through the same zod schema. No attribute is used as `href` or `src`. Pasting into another document keeps the configuration; whether it loads there is decided by the server (research R2).

## 5. Rendering

| Context | Behavior |
|---|---|
| Document, signed-in reader | Rows from `dataTables.load`, "Updated … ago", sort and filter held in component state, **Download as CSV** when the reader has the document `download` ability. |
| Document, editor | Also the table menu: **Refresh now**, **Inspect**, **Settings**, and for Sheets **Use my Google account** / **Confirm** / **Reconnect Google**. Notices for truncation, missing columns and errors with their reason. |
| Shared page | Rows from the share variant of `dataTables.load`. No menu. "Data not loaded yet" when there is no stored result. A sign-in notice for personal tables. |
| Revision history, templates | Source summary and "Rows are shown only in the current document". No request. |
| Feature off | Neutral placeholder. No request. |

Cell rendering:

- Values are rendered as text nodes. No HTML, Markdown or editor marks are interpreted.
- A cell whose entire value is an `http:` or `https:` address is rendered as a link whose `href` has passed `sanitizeUrl`, with `rel="noopener noreferrer nofollow"` and `target="_blank"`.
- CSV download prefixes a cell beginning with `=`, `+`, `-`, `@`, tab or carriage return with `'`.

The node view obtains results through an editor prop supplied by the app; `shared/` does not import from `app/`. The component must receive stable props, must not subscribe to the whole results store, and derives "is this table loading" through a narrow computed value.

## 6. What leaves the server, by audience

| Audience | Node attributes | Rows |
|---|---|---|
| Signed-in reader (API and collaborative state) | All attributes (FR-048) | Chosen columns only, from `dataTables.load` |
| Shared page visitor | `{ "id": "…" }` only | Chosen columns only, from `dataTables.load` with `shareId` |
| HTML / Markdown / PDF export | None. The node is replaced by a static `table` with header labels and plain-text cells, or by a one-line notice when there is no stored result | Latest stored result, never fetched for the export |
| JSON export | All attributes | None |

## 7. Insert and settings dialog

Opened by the block menu item **Data table** (`/data`; also matched by "table"). Steps: choose **From a connection**, **From a link** or **From Google Sheets** → enter the source → preview (50 rows) with **Inspect** → choose and rename columns → choose the refresh interval → insert.

- **From a connection** lists `dataConnections.list` with the current `documentId`.
- **From a link** shows: "This link is visible to everyone who can open this document. Do not use a link that contains an access token."
- **From Google Sheets** is offered only when the Google integration is configured, and asks the member to connect Google when they have not. Inserting calls `dataTables.publish` and sets `authorId` to the current user.
- Changing a Sheets table's link or range as someone other than the author shows the choice **Use my Google account** or **Ask the author to confirm**.
