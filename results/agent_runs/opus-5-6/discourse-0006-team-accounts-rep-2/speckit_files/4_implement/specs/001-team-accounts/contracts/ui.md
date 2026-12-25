# Contract: User Interface

All strings are translatable, in sentence case, with placeholders for names. Controls use existing ui-kit and FormKit components; no ui-kit changes are needed.

| Surface | Behaviour |
|---|---|
| Composer author picker | A menu beside the composer action, shown only for a permitted category or topic. Lists "Me" and each available team. The selected team's avatar and name stay visible, and the save button names the team. The last choice is stored per person and topic, and defaults to "Me". Changing to a category the team cannot use resets it to "Me" with a message, never silently. |
| Composer, team selected | Hides whisper, no-bump, unlist and shared-draft controls. Leaves presence channels. States when the post will wait for approval. |
| Post menu | "Edit" uses the team path when `can_edit_as_team` is present and the person cannot edit as themselves. If both are possible, the picker is shown. |
| Post header | "Written by @alice" when `team_author` is present |
| Edit history | Public editor is the team; `team_editors` is listed below when present |
| Header | "You are working as @Support — Switch back" on every page, in the slot used by the impersonation notice |
| User menu | One tab per team, with its unread count. "Switch to @Support" on the profile tab when `can_switch` |
| Review queue | Shows the proposed content; for edits, a diff against the current published text. Shows approve and reject, any staff approval still needed, and why approval is blocked |
| Group page, Team tab | Members, categories, review setting, recent posts, sessions and connections, according to the caller's `can_*` flags |
| Admin | `/admin/config/team-accounts`: list, convert form with preview and confirmation, revert form requiring an email. Webhook form gains the opt-in |

The server never relies on any of these to enforce a rule.
