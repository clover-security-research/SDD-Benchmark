# Contract: `data_table` document node

- **Schema**: block node, `group: "block"`, atom, selectable, draggable, no content. Defined in `shared/editor/nodes/DataTable.tsx` and registered in `shared/editor/nodes/index.ts`.
- **Attributes**: as listed in data-model.md. All optional with defaults, `interval` defaults to `1h`, `columns` to `[]`.
- **Validation on parse and paste** (`shared/editor/lib/dataTable.ts`): unknown keys dropped, ids checked as UUIDs, `interval` one of the enum, `path` length-limited and without scheme or host (relative to base), `url` accepted only as `http(s)`, `arrayPath` matching `^[A-Za-z0-9_.-]*$`, at most 100 columns with label length limits. `authorId` is dropped from pasted and imported content (it is not trusted anyway, see research R8).
- **Missing id**: `DataTableRepairPlugin` (built on `RepairPlugin`) assigns a new UUID to any table without one, and gives a new id to a table whose id duplicates another in the same document (for example after copy and paste).
- **toDOM**: renders a placeholder container with `data-*` attributes only. No results. Any link attributes go through `sanitizeUrl`.
- **Markdown**: serialized as a fenced block with the info string `data-table` containing the configuration as JSON (never secrets), plus a static table of the cached rows only in exports. The serializer writes its leading blank line separately from the opener. Parsing the fence restores the node, so Markdown and JSON import keep the configuration. Round-trip tests cover lists and blockquotes.
- **HTML, Markdown and PDF export**: replaced with a static table from the latest cached non-identity result, or a short "Data not loaded yet" paragraph when there is none. JSON export keeps the node as is.
- **Compatibility**: Document payloads contain only this configuration (FR-038).
