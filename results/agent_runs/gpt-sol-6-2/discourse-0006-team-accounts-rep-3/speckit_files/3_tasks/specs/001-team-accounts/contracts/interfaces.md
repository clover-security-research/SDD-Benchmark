# Team Accounts interface contracts

Proposed route names below follow Rails JSON conventions. Browser mutations use normal session and CSRF protection. Integrations need an actor-bound credential with operation scope, and the same Guardian permission checks as the UI. Reject missing authentication under standard Discourse handling. Deny unauthorized actions, hide inaccessible resources where applicable, and use the standard validation error envelope for invalid input or stale state.

| Interface | Input and result | Boundary |
|---|---|---|
| `POST /admin/users/:user_id/team-account.json` | Existing group ID or new-group name, category IDs. 201 with conversion ID and settings. | Site admin. Atomic group creation and conversion, with uniqueness, eligibility, capacity and email validation. |
| `DELETE /admin/users/:user_id/team-account.json` | Replacement email. 204 after reversion. | Site admin. Revokes grants and closes pending items. |
| `GET /groups/:group_id/team.json` | Paginated recent posts, existing visible roster and team settings. | Group, roster, and per-post visibility apply independently. Include individual identity only when permitted. |
| `PUT /groups/:group_id/team.json` | Category IDs and review setting. 200 with updated settings. | Current manager or authorized staff. Audit review changes. |
| Existing create, composer edit retrieval and post update endpoints | Create accepts optional `team_account_id` (conversion ID). Edit derives the team from the post and returns the allowed composer context. Use standard published or queued response shapes. | Personal identity is default outside switched access. Resolve the server principal independently. Check both creator identities and scope. Check actor visibility and team editability on edit. |
| Existing review UI and review actions | Approve or reject a visible pending team submission. Success uses the native review response. | Team managers for team review and staff within ordinary review scope. Recheck destination and effective publication rights. One committed post at most. |
| `POST /session/team-switch.json`, `DELETE /session/team-switch.json` | Select an active conversion or return to the initiating session. 204; refresh bootstrap. | Current manager. Dedicated switched capability checks across all routes. Logout remains available. |
| Existing Hub device authorization and push registration | Explicit team scope, bound device credential and initiating manager. | Credential may access the defined team capabilities only. Recheck ownership and destination visibility on requests and delivery. |
| `GET /notifications/team.json`, `PUT /notifications/team/read.json` | Eligible team items with normal title/excerpt, paginated results and visible unread counts. Mark specific eligible items read and return 204. | Team membership, content visibility, and manager inbox entitlement for private notifications. Recheck each requested item under the read predicate. |
| Post-created and post-edited integrations | Public post author remains team. Optional individual attribution on separately authorized delivery. | Explicit scope, current attribution entitlement, roster and underlying content access. Gate retries and omit restricted fields from generic serializers and events. |

## UI behavior

- Admin conversion and reversion confirm the identity and affected credentials. The group Team tab reuses the existing roster and shows scoped settings and recent activity.
- Composer offers eligible identities with avatars. Start new topics as personal. Remember the last eligible identity per individual and topic, falling back to personal. Show the original team on permitted edits after recategorization.
- Current-user bootstrap supplies eligible teams and role capabilities for the signed-in person. Switched mode displays its team and switch-back entry on every page. On access loss, withdraw team context and return to personal when its credential remains valid.
- The notification menu combines personal and eligible team unread counts and shows a Team tab. Team updates converge through existing notification refresh mechanisms with visibility checked per recipient.
- Post and revision responses may include individual attribution for current managers and authorized staff who can see the content and roster. Historical attribution after reversion uses the former group and its current visibility, with an authorized staff-only fallback if the group is unavailable. Unauthorized responses omit the field.
