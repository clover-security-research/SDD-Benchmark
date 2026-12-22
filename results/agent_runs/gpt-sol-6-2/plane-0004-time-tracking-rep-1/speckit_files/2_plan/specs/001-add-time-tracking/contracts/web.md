# Web interface contract

| Surface | Behavior |
| --- | --- |
| Work item | Header timer and manual logging actions on eligible items, including accessible closed and archived items. Time tab shows newest-first entries, total logged time, native estimate and mapped remaining minutes. Finance displays billable entry value and rate availability. |
| Workspace header | Active item identifier and elapsed time, with stop form for duration, description and billable status. Use canonical item navigation across workspaces and authoritative refresh when switching browser or workspace. Preserve the pending action after a save error. |
| Time sidebar | Land on My timesheet for the owner's current Monday–Sunday week. Include review if eligible, report presets and saved report links. Show authorized settings and finance actions. |
| My timesheet | Week navigation, retained empty rows, search and exact references, accessible editable cells and weekly CSV import with row results. Show status, routing preview and review history. Display cell validation next to the cell and preserve independent time. |
| Approvals | Queue summaries and authorized project detail, comments, rejection reason, per-week bulk results, stale-version reload prompt and reopen outcome. Refresh the queue after each batch. In-app assignment notifications deep-link to the review subject. |
| Reports and exports | Date range, dimensions, filters, named reports and share links. Render only fields returned by the scoped API. Finance gets rate rules and grants through authorized settings, export progress, missing rate details and authenticated per-currency downloads. |
| Calendar panel | Owner enters a read-only feed, sees only the host after saving, sync status and safe text diagnostics. Grid suggestions show duration and match, permit reassignment and expose failed conversion reasons. |
| Settings | Workspace admin configures routing, rounding, calendar availability and billing-manager grants. Project admin sets tracking, client and billable default. Instance configuration controls self-managed availability. |

Use existing navigation and MobX conventions, UI primitives from Propel, Plane blocks for shared composites and i18n keys with locale parity. Preserve keyboard movement and focus in the grid. Label actions and show request outcomes without relying on color alone.
