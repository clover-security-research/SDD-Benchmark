# Document Block Contract: `dataTable`

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

This contract describes how a data table block is represented in document content, Markdown, JSON export and shared or exported output. It is the interface between the editor, the server and the export pipeline.

## Node definition

- **Node name**: `dataTable`
- **Group**: `block`. **Atom**: yes (no editable content).
- **Implementation location**: `shared/editor/nodes/DataTable.tsx`, registered in `shared/editor/nodes/index.ts`.
- **Attributes**: as listed in data-model.md, "Data table block (document content)".

## ProseMirror JSON

```json
{
  "type": "dataTable",
  "attrs": {
    "sourceType": "connection",
    "connectionId": "3f1c1e7a-6d2b-4f9e-9c1a-2b7e0c9d4a11",
    "path": "/items?status=active",
    "linkUrl": null,
    "spreadsheetId": null,
    "range": null,
    "authorId": null,
    "arrayPath": "items",
    "columns": [
      { "key": "sku", "label": "SKU" },
      { "key": "name", "label": "Product" }
    ],
    "refreshInterval": "1h"
  }
}
```

**Rules**
- The attributes contain no credential, no secret and no fetched rows (FR-007, FR-002).
- Node attributes are validated at parse time. Invalid attributes are repaired through `RepairPlugin` (missing column keys, default refresh interval). An invalid `linkUrl` scheme is kept but blocks preview (FR-030).
- `href` or `src` values derived from user input pass through `sanitizeUrl()` when rendered (AGENTS.md).

## DOM representation

- Rendered as a container element with `data-type="dataTable"` and the attributes in data attributes. The visible table is produced by the React block view, not by `toDOM` rows.
- `parseDOM` recognizes `div[data-type="dataTable"]` so pasted content from Outline keeps configuration. External HTML does not create a `dataTable` node.

## Markdown representation (FR-035, FR-036, research.md D-09)

Serialized as two parts, separated by a blank line:

1. The latest cached result as a standard Markdown table, with headers from the configured labels in configured order. If there is no cached result, a single line `_Data not loaded yet._` is written instead.
2. A fenced code block with info string `outline-data-table` containing the JSON configuration (the `attrs` object, with no fetched rows).

Example:

````markdown
| SKU | Product |
| --- | --- |
| A-100 | Widget |

```outline-data-table
{"sourceType":"connection","connectionId":"3f1c1e7a-6d2b-4f9e-9c1a-2b7e0c9d4a11","path":"/items?status=active","arrayPath":"items","columns":[{"key":"sku","label":"SKU"},{"key":"name","label":"Product"}],"refreshInterval":"1h"}
```
````

**Parsing rules**
- A fence with info string `outline-data-table` is parsed as the configuration and replaces the static table that precedes it.
- A table without a following fence imports as an ordinary table (no `dataTable` node is created).
- A fence whose JSON fails validation imports as a plain code block and logs a warning with no configuration values.

**Serializer rules (AGENTS.md)**
- The leading blank line is written separately from the block opener, so list indentation and blockquote prefixes apply to the opener.
- Parse, serialize, parse must be structurally equal inside lists and blockquotes and after empty paragraphs. Tests cover these cases in `shared/editor/nodes/DataTable.test.ts`.
- Markdown patch edits preserve untouched nested blocks.

## JSON export and import (FR-036)

- JSON export includes the `dataTable` node with its `attrs`, and no rows, results or secrets.
- On import, the configuration is restored and the table loads data from its source on the next view (US7-4). A missing connection produces `source_removed` status, not an import error.

## Revision history, copy, duplication and templates (FR-007)

- These flows copy node attributes as part of document content. No additional handling is required.
- A copied or duplicated document keeps reading the same source identity (spec edge case). Sheets tables keep the same `authorId`.

## Shared pages and static exports (FR-033, FR-034, FR-035)

| Output | Renders |
|--------|---------|
| Shared page (including custom domain) | Latest cached result with "Updated N minutes ago". "Data not loaded yet" when none is cached. No source request. No refresh control. |
| HTML export | Static table from the latest cached result. |
| PDF export | Same static table as HTML export. |
| Markdown export | Static table plus configuration fence (see above). |
| JSON export | Configuration only. |

## Reader-side behavior summary

| Reader role | Sees rows | Sort and filter | Refresh | Inspect | Download CSV |
|-------------|-----------|-----------------|---------|---------|--------------|
| Editor | Yes | Yes (not saved) | Yes | Yes | If download allowed |
| Member or viewer (cannot edit) | Yes | Yes (not saved) | No | No | If download allowed |
| Guest (cannot edit) | Yes | Yes (not saved) | No | No | If download allowed |
| Shared page visitor | Yes (cached only) | Yes (not saved) | No | No | No |
