# UI Contract: Team Accounts

**Feature**: `001-team-accounts` | **Plan**: [../plan.md](../plan.md)

All strings are translatable (`client.en.yml` / `server.en.yml`), in sentence case, and use placeholders rather than concatenation. The UI is built from ui-kit primitives and FormKit, with BEM class names under the `team-account-*` block.

| Surface | Who sees it | Behaviour | Spec |
|---|---|---|---|
| Composer author picker (`.team-account-author-picker`) | Team members, when replying or creating a topic in a team category of their team (not in PMs) | Options are "Me" plus each eligible team ("@support"). It defaults to "Me" every time it opens. Picking a team swaps the composer header avatar to the team's and sends `as_team_account_id`. If the server refuses with 403, the composer shows the error and keeps the draft in the writer's own drafts. | FR-017, Story 1 AS-1/3/8 |
| Composer notice | Writers on review-on teams | "Posts as @{{team}} are reviewed by a manager before they are published." | FR-027 |
| Post "written by" line (`.team-account-post-attribution`) | Members of that team, and staff, when `post.team_actor` is present | "Written by @{{username}}". When the post was approved, it also says "approved by @{{approver}}" (Team tab only). | FR-039 |
| Post menu "Edit as @team" | When `post.can_edit_as_team` | Opens the composer in edit mode. The source comes from `/team-accounts/:id/posts/:post_id/source`, and the save goes to `PUT /posts/:id` with `as_team_account_id`. | FR-022 – FR-026 |
| User menu "Team" tab (one per team, icon = team avatar) | Team members | A notification list fed by `/team-accounts/:id/notifications`, with a "Mark all read" button. The tab badge shows the team's unread count. The avatar badge shows personal + team unread combined, and team unread uses the distinct `--team` modifier dot. | FR-035 – FR-037, Story 6 AS-5 |
| User menu profile tab "Switch to @{{team}}" | Managers (and only staff managers for moderator teams) | Calls switch, handles the 2FA challenge, then reloads. | FR-029, FR-031 |
| Switch banner (`.team-account-switch-banner`) | Every page while switched | "You are working as @{{team}}" with a "Switch back" button. It can't be dismissed. | FR-030 |
| Team account preferences while switched | Switched sessions | Email, username, password, 2FA, passkeys, associated accounts and API-key sections are hidden and show "Managed by the site admin". | FR-033 |
| Group page "Team" tab (`/g/:name/team`) | Team members and staff | Shows managers, writers, team categories, the review toggle and recent team posts with actor. Managers and staff get a FormKit form (category chooser + toggle). Writers see it read-only. The tab isn't rendered for anybody else. | FR-040, Story 7 |
| Group settings | Managers and admins of a team group | The "Anyone can join" option is disabled with an explanation. For moderator teams, membership requests and automatic email domains are disabled with an explanation. | FR-014, FR-015 |
| Admin user page actions | Admins | "Convert to team account" opens a modal (FormKit): group (existing chooser, or new with the name pre-filled `{{username}}-team`), categories (≥1), and a confirmation listing the effects. A team account shows a "Team account" badge, a link to the team group and a "Revert to regular account" action with confirmation. | FR-003, FR-009, Story 2 |
| Review queue | Team managers (own team items only) and staff | `ReviewableTeamPost`/`ReviewableTeamEdit` items show the team as author and "Written by @{{actor}}". Edits show a diff of current vs proposed content. Managers get a "Review" link in their user menu when items are pending. | FR-028 |
| Composer, team suspended or silenced | Team members | The picker option is disabled, with "@{{team}} can't post right now because the account is silenced or suspended." | Edge case |
