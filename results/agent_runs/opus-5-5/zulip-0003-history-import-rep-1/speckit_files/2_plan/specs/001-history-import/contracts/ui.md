# Contract: Web UI

**Feature**: `001-history-import`

## Organization settings → Import history (`#organization/import-history`)

Visible when `realm_history_import_enabled` and the user is an owner or in
`can_import_history_group`. Module `web/src/settings_history_imports.ts`. The
templates live under `web/templates/settings/`.

1. **List** (FR-042): table with source, status badge, started by, approved by,
   scheduled time, and created. Same layout as `data_exports_admin.hbs`. Button
   **Import history**.
2. **Create modal** (US1): source radio (Slack / Mattermost / Microsoft Teams).
   The credentials fields depend on the source (Slack bot token; Teams tenant ID,
   client ID and client secret; none for Mattermost) and link to the "import
   from" help article for creating them. Archive: **Upload file** (Uppy/tus,
   size limit shown) or **Link** (`https` only). Validation errors are shown
   inline.
3. **Import detail** (`#organization/import-history/<id>`):
   - `previewing`: spinner + "We'll send you a message when the preview is ready."
   - `ready`: preview (counts, merge list "`#design` → existing channel
     `#design`", 🔒 private-merge marker, role increases table, estimates,
     warnings). Each source channel has a checkbox for including it (FR-012). The
     start choice is "Start as soon as approved" or a date-time picker
     (`flatpickr`, as for scheduled messages). The button reads **Submit for
     approval**, or **Start import** for owners. Merges into existing
     conversations are labelled "imported messages will appear after existing
     messages" (research R2).
   - `awaiting_approval`: owners see **Approve** / **Decline**. The creator sees
     "Waiting for approval from an organization owner". Schedule and link can be edited.
   - `approved`: shows the schedule, with **Edit schedule**, **Update archive
     link**, and **Cancel** (owners).
   - `running`: phase + counts (FR-039), live-updated via `history_import` events.
   - terminal: summary or failure reason, plus **Resume** when allowed.

## Organization permissions

**Who can import history** group-setting picker, added next to the other
owner-only settings. Non-owners see it disabled with the standard tooltip
(US7-AS2).

## Verification

Use `/visual-test` for every state above in light and dark themes, at narrow
and wide widths, with a long channel name, a long workspace name, and a
non-English locale.
