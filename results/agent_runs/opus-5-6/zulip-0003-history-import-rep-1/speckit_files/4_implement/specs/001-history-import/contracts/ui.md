# Contract: Web interface

## Organization settings → Import history

New section `history-import`, next to data exports. It follows `settings_exports.ts` and existing settings components. It is hidden unless the feature is on and the user may import history.

| View | Contents |
|---|---|
| List | imports with source, manager, status and date; **Import history** button |
| Setup | source; upload or link; credentials (write-only, "Saved" when present); link requirements |
| Preview | the order below; channel exclusions; schedule; submit |
| Decision (owners) | same preview; private-merge checkboxes, unchecked by default; **Approve** and **Decline** |
| Progress | phase and counts |
| Result | summary, files not imported, **Send announcement** (prefilled compose box; the user sends it) |

**Preview order**: blocking problems; role increases and new privileged accounts, by name; access to existing private channels; warnings; channels; people; messages and files. Sensitive effects are never collapsed or shown only as a count.

- The approval confirmation repeats the counts of role increases and private merges, and says so if the import will start at once.
- If the preview changes while open, the actions are disabled until the new one is shown.
- Refused hosts: "`<host>` is not an allowed address." Self-hosted servers add that the server administrator can allow it.
- On Zulip Cloud and self-hosted servers with uploads disabled, only the link option is shown, with the reason.

## Organization permissions

**Who can import history** (`can_import_history_group`): only owners can change it. The description notes that guests can never import.

## Message views

No label or styling for imported messages. Ordering uses a single comparator module, `web/src/message_order.ts`. Direct comparisons of message IDs for ordering are replaced; equality checks are not.

## Quality

Tested in light and dark themes, narrow widths and with long names. Untrusted names from the archive are always escaped by Handlebars.
