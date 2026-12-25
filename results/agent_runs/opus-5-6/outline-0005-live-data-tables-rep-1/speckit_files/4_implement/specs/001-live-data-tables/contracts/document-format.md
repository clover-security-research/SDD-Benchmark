# Contract: Document Format

## Node

Name `data_table`; group `block`; atom with no content. Defined in `shared/editor/nodes/DataTable.tsx`, with types and validation in `shared/editor/lib/dataTable.ts`, used by client and server.

| Attribute | Type | Default |
| --- | --- | --- |
| `id` | string, null | `null`; filled by `assignMissingIds` or the repair plugin |
| `source` | `DataTableSource`, null | `null` |
| `rowPath` | JSON Pointer string, null | `null`: the response root for JSON; unused for CSV and Sheets |
| `columns` | `{key: string, label: string}[]` | `[]` |
| `interval` | 5, 15, 60, 360, 1440 or `null` | 60; `null` is manual only |

```ts
type DataTableSource =
  | { type: "connection"; connectionId: string; path: string }
  | { type: "link"; url: string }
  | {
      type: "googleSheets";
      spreadsheetId: string;
      sheetId: number;
      range: GridRange;
      authorId: string;
    };
```

In the document, `source` and `columns` are stored as **JSON strings** with a fixed field order, and `null` or `"[]"` when empty. `y-prosemirror` compares object attributes by reference when it updates a node, and would rewrite them in unrelated edits. `toDataTableConfig` and `toDataTableAttrs` convert between the two forms, and reading also accepts plain objects. Clipboard and Markdown use plain JSON as shown below.

Rules:

- The schema accepts any value of the right shape, so an unexpected document still opens. The server validates again before use.
- An invalid `interval` in a document is treated as 60. The API and dialog refuse other values (FR-030).
- At most 100 columns, 200 characters per label, 2,048 per path or URL.
- `leafText` is an empty string, so settings do not reach search, summaries or page descriptions.
- An empty `columns` list shows a prompt to choose columns; it does not mean "all".
- The node renders from `toDOM` on the server (`allowComponentInStaticHTML` is `false`).

## Clipboard

`toDOM` writes `<div class="data-table" data-config="…">`. The app's extension adds `data-copy-token` when copying. Paste must remove the token before the content enters the document, and call `dataTables.claim`.

## Public form

On shared pages the node is `{ "type": "data_table", "attrs": { "id": "…" } }`. No other attribute is present. Labels arrive with the rows.

## Markdown

```markdown
<!-- outline:data-table {"id":"…","source":{…},"rowPath":null,"columns":[…],"interval":60} -->

| Name | Owner |
| --- | --- |
| API | Sam |

_Updated 24 December 2026, 10:15 UTC_

<!-- /outline:data-table -->
```

- `<`, `>`, `&` and `-` in the JSON are written as `\u` escapes, so a value cannot end the comment.
- The parser rebuilds the node from the first comment and discards everything up to the closing one. Without a closing comment, only the opening comment is consumed.
- Invalid JSON is left as ordinary text.
- Internal Markdown (`document.text`, patch edits) has the comments without rows.
- Public Markdown has the table and update time only.
- The leading blank line is written separately from the opener, as `AGENTS.md` requires. Round trips are tested inside lists and blockquotes.
- Cell text is escaped for Markdown and pipes; line breaks become spaces.

## Placement

Supported in documents and templates. The node is in the shared schema, so it can also be parsed in collection descriptions; there it is not offered in the menu and shows a short "not supported here" message. Comments use a different schema and drop it.
