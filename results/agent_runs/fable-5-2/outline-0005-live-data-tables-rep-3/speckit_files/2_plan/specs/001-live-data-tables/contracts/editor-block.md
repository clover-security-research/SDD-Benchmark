# Editor Block Contract: `data_table`

**Feature**: `001-live-data-tables` | **API**: [api.md](./api.md)

This is the format that is stored in documents, revisions, templates, JSON exports and the collaborative state. It must stay backwards compatible once released.

## Node

- **Name**: `data_table`
- **Defined in**: `shared/editor/nodes/DataTable.tsx`, registered in `shared/editor/nodes/index.ts`
- **Group**: `block`. **Atom**: yes. **Content**: none. **Selectable**: yes. **Draggable**: yes.
- **Results are never part of the node.** Rows are loaded separately through `dataTables.results`.

## Attributes

| Attribute | Type | Default | Used by source | Notes |
|---|---|---|---|---|
| `id` | string | `null` | all | Unique within the document. Assigned and de-duplicated by a `RepairPlugin`. |
| `source` | `"connection"` \| `"link"` \| `"sheets"` | `"link"` | all | |
| `connectionId` | string \| null | `null` | connection | A request to use that connection; grants nothing. |
| `path` | string \| null | `null` | connection | Starts with `/`; may include a query string. |
| `url` | string \| null | `null` | link | `http` or `https`. |
| `spreadsheetId` | string \| null | `null` | sheets | |
| `range` | string \| null | `null` | sheets | A1 notation, for example `Sheet1!A1:F200`. |
| `rowsPath` | string \| null | `null` | connection, link | Which list in a JSON response supplies rows, for example `$.items`. Null for CSV or a top-level array. |
| `columns` | array of `{ key: string, label: string }` | `[]` | all | Chosen columns in display order. |
| `refreshInterval` | `300` \| `900` \| `3600` \| `21600` \| `86400` \| `null` | `3600` | all | Seconds; `null` is manual only. |

Rules:

- Every attribute has a ProseMirror `validate` function so a malformed pasted or imported node is rejected by the schema rather than rendered.
- There is **no** author attribute. An `authorId` or similar value found in imported content is dropped by the schema.
- There are no attributes for headers, credentials or reader identity.
- Unknown `refreshInterval` values are treated as the default by the server.

## Behaviour in the editor

- **Insert**: `/data` in the block menu opens the insert dialog (source, preview, columns, interval). For Sheets the dialog calls `dataTables.claim` after inserting.
- **Table menu** (editors): Settings, Refresh now, Inspect, Download as CSV, and for Sheets tables **Use my Google account** or **Confirm change** when the server reports `needs_author`.
- **Readers**: sort and filter in local component state only; Download as CSV when permitted.
- **Rendering**: column labels and cells are rendered as text. No value from a source is ever passed to `href`, `src`, `innerHTML` or a Markdown parser.
- **Repair**: missing or duplicate `id` values are fixed with `RepairPlugin`, so the fix is only written in response to a local change.
- **Feature off**: the node view shows "Data tables are not enabled." and makes no request. The node is left unchanged.

## Markdown form

```text

:::data-table {"id":"…","source":"connection","connectionId":"…","path":"/releases","rowsPath":"$.items","columns":[{"key":"name","label":"Release"}],"refreshInterval":3600}
| Release |
|---------|
| 1.15    |
:::
```

- The opener carries the configuration as single-line JSON. The body is the static table of the latest stored result when the serializer is given one (exports), otherwise it is empty.
- The serializer writes the leading blank line separately from the opener so list indentation and blockquote prefixes apply to the opener.
- The parser restores attributes from the opener, validates them with the same schema as the API, and ignores the body.
- Required round trip: parse → serialize → parse yields a structurally equal document, at top level, inside lists and inside blockquotes, including after empty paragraphs.

## HTML form

- `toDOM` produces `<div class="data-table" data-id="…">` with the configuration in `data-*` attributes for copy and paste between signed-in editors. Any URL-valued attribute written to the DOM passes through `sanitizeUrl()`.
- Static HTML for exports and for public pages is produced on the server from a materialised `table` node, not from this node.

## Public form

For share visitors the node is delivered as `{ "type": "data_table", "attrs": { "id": "…" } }` only. The node view on shared pages uses `id` and the share id to request results.
