# Contract: User Interface

**Feature**: [../spec.md](../spec.md) | **HTTP API**: [http-api.md](./http-api.md)

What each surface shows, to whom, and which data drives it. All strings are translatable and in sentence case; controls come from ui-kit and FormKit; class names follow BEM. The UI is a convenience layer: every rule here is also enforced on the server.

| Surface | Shown to | Shown when | Behaviour | Data |
|---------|----------|------------|-----------|------|
| **Composer author picker** | Writers and managers, in their own session | New topic or reply whose category is in a team's categories; never for personal messages, never in a switched session | Options: *Me* and each matching team. Picking a team shows the team avatar. Starts on the last choice for that topic on this device (browser storage only). Sends `as_team_account_id` on save. On a review team, writers see "This will be sent for approval". | `currentUser.team_accounts` |
| **Composer in team edit mode** | Same | Opened from **Edit** on a post with `can_edit_as_team` and no `can_edit` | Author fixed to the team; only body (and title/tags for a team-started topic) editable. | `post.can_edit_as_team` |
| **Post Edit button** | Same | `post.can_edit \|\| post.can_edit_as_team` | Opens the composer in ordinary or team edit mode. | Post JSON |
| **"Written by @alice" line** | Team writers, managers, staff | `post.team_writer` present | Small line under the post; absent from the DOM for everyone else. | Post JSON |
| **Edit history "edited by" line** | Same | `revision.team_editor` present | Shows the person next to the team account. | Revision JSON |
| **Pending approval notice** | The submitting writer | Create result is `enqueued` with `reason: "team_review"` | Existing pending-post notice with team wording. | Create result |
| **User menu: Switch to @Team** | Managers | `team_accounts[].can_switch` | Calls switch, then reloads. | `currentUser.team_accounts` |
| **Switch banner** | Switched managers | `currentUser.team_switch` present | On every page: "You are working as @Support" and **Switch back**. Mounted where the impersonation notice is mounted. | `currentUser.team_switch` |
| **User menu: Team tab** | Writers and managers | At least one team | Lists the team's visible notifications; badge adds the visible unread total to the personal one; marking read marks it read for the team. | Team notification endpoints |
| **Preferences while switched** | Switched managers | Always | Password, email, second factor, passkey, connected accounts, username, API key, anonymous mode, deactivate/delete controls hidden. Sessions list shows "Signed in by @alice via Switch". | Session list JSON |
| **Group page: Team tab** | Anyone who can see the group | Group backs a team account | Writers and managers (members per the group's visibility), team categories, review setting, recent team posts (with writer for the team and staff), "not eligible" rows with the reason, warning when there is no manager. Settings form for managers and staff. | Team page endpoint |
| **Group settings: Users can join freely** | Group managers | Group backs a team account | Disabled, with an explanation. | Group JSON |
| **Review queue item** | Staff; managers for team-review items | `ReviewableTeamPost` | Shows team, writer, "writer has left the team" marker; **Approve** and **Reject** only. | Review JSON |
| **Admin user page: Convert to team account** | Admins | Regular account, feature on | Two-step modal: (1) group — existing or new, pre-filled `<username>-team` — and categories; (2) summary (trust level, moderator status, group memberships, group owners and members, ways to join, credentials that will be removed, any blocking errors) and confirm. | Admin preview and convert endpoints |
| **Admin user page: Team section** | Admins | Team account | Team group, categories, review setting, converted by/when, no-manager warning, **Revert** with confirmation. Delete/anonymise/merge/grant admin disabled with "revert first". | Admin user JSON |
| **Admin web hook form** | Admins | Always | Checkbox "Include the writer of team posts". | Web hook JSON |
