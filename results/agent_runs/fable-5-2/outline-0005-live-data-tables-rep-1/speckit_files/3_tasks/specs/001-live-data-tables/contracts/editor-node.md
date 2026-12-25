# Editor and UI Contract: `data_table`

## ProseMirror node

- **Name**: `data_table`. Block group, atom, selectable, draggable, not editable inline. Registered in `richExtensions` (not `basicExtensions`), so it does not exist in comments.
- **Attributes**: see [data-model.md](../data-model.md) section 3. Defaults make an empty node valid: `{ id: "", source: "link", columns: [], interval: 3600 }`, everything else null.

Example in document JSON:

```json
{
  "type": "data_table",
  "attrs": {
    "id": "6f1b6c9e-3c0d-4d55-9a7e-0b7f3b7a9d11",
    "source": "connection",
    "connectionId": "a3c1…",
    "path": "/stock?warehouse=RTM",
    "url": null,
    "spreadsheetId": null,
    "range": null,
    "authorId": null,
    "rowsPath": "items",
    "columns": [{ "key": "sku", "label": "SKU" }, { "key": "qty", "label": "In stock" }],
    "interval": 3600
  }
}
```

Share visitors receive `{ "type": "data_table", "attrs": { "id": "…" } }` only.

## Serialisation rules

| Target | Output |
|---|---|
| `toDOM` (server HTML, emails, share rendering) | `<div class="data-table" data-id="…">` with a neutral text placeholder. No configuration, no `href` or `src`. |
| In-editor clipboard | The app's clipboard serializer adds `data-config` (JSON of the attributes) so copy and paste inside Outline preserves the block (FR-010). |
| `parseDOM` | Accepts `div.data-table`; `data-config` is parsed and validated against the attribute schema; invalid values fall back to defaults. The pasted block gets a new `id` when the id already exists in the document. |
| `toMarkdown` | One neutral placeholder line. Never the configuration, never rows. |
| HTML, Markdown and PDF export | Replaced on the server before serialisation by an ordinary table of plain-text cells with the selected columns and labels, plus an "Updated" caption, or by a placeholder paragraph. |
| JSON export and import | The node unchanged. |

## Repair

A `RepairPlugin` spec assigns an id when missing and a new id to the second and later blocks that share one. It acts only on local changes. The server assigns missing ids through `ProsemirrorHelper.assignMissingIds`.

## Commands and menus

- Block menu item **Data table**, name `data_table`, keywords `data live api csv json sheet`, so typing `/data` finds it. Hidden when the feature is off or the reader cannot edit.
- Insert dialog with three choices: **From a connection**, **From a link**, **From Google Sheets**. Steps: source details, preview of 50 rows with list selection for JSON, column selection and labels, refresh interval, **Inspect**. Inserting writes the node; for Sheets it first calls `dataTables.approveSheet`.
- Table menu, by permission:

  | Item | Reader | Editor | Share visitor |
  |---|---|---|---|
  | Sort, filter (local, not saved) | yes | yes | yes |
  | Download as CSV | only with the `download` policy | only with the `download` policy | no |
  | Refresh now | no | yes | no |
  | Settings | no | yes | no |
  | Inspect, Copy as cURL | no | yes | no |
  | Use my Google account (Sheets) | no | yes | no |

## Rendering states

Mapped one to one from the `state` field of `dataTables.load` ([api.md](./api.md)):

| State | Reader sees | Editor additionally sees |
|---|---|---|
| `ok` | Rows, "Updated … ago", truncation notice when rows were cut | |
| `error` | Last good rows with age, or an empty state | The error and **Inspect** |
| `pending` | Loading placeholder (or the rows from the insert preview) | |
| `not_loaded` | "Data not loaded yet" | |
| `unavailable` | Neutral placeholder, no rows | "This connection is not available in this collection." |
| `source_removed` | "Source removed" with the last result while it is kept | |
| `needs_account` | Last result with age while it is kept, otherwise placeholder | "Reconnect Google" or "Connect it with your own Google account" |
| `personalised` | "This table is personalised. Sign in to view it." | |
| `disabled` | Neutral placeholder | |

All cell values and labels are rendered as React text nodes. No value from a source is rendered as markup, turned into a link, or placed in an attribute (FR-020).

## Settings screens

- **Settings → Data** (plugin `Hook.Settings`, visible to members when the feature is on): connection list for everyone; create, edit, test and delete for admins; **Reach internal services** switch with a consequence explanation (admins, self-hosted only); **Needs a new owner** (admins).
- **Settings → Integrations → Google Sheets**: connect and disconnect, and the list of tables that read with the member's account with a **Stop** action.
