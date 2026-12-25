# Contract: User Interface

Built from existing `ui-kit` components, FormKit and `DMenu`. All text is in `client.en.yml` in sentence case, with placeholders for names.

## Composer author choice

- Appears only when at least one team can be used here: a new topic in a team category, a reply in `can_create_post_as_team_ids`, or an edit of a post with `team_edit_account_id`. Never in private messages.
- A `DMenu` button in the composer header shows the avatar and "Posting as @Support" or "Posting as me". It is a real button with an accessible name and menu semantics.
- Defaults to "Me". The choice is remembered in the browser by user id and topic id. New topics always start as "Me".
- Changing category re-checks the choice. If it is no longer allowed, it returns to "Me" and says so in a visible notice that is announced to screen readers.
- The save button names the identity: "Reply as @Support", or "Submit for review" when the submission will be held.
- When editing, the identity is fixed: a post the person can edit only through the team opens as the team. If they can edit it both ways, they choose.
- On a 403, the composer stays open with its text and draft.
- Presence is never entered while a team is selected.
- Whisper, unlisted, no-bump and shared-draft options are hidden while a team is selected.
- In a closed topic, the reply button is shown to people whose team can reply, and opens with that team selected because "Me" is not possible.

## Posts and history

- "Written by @alice" appears near the post date for permitted viewers only, as text and not colour alone.
- Public edit history shows the team account. Permitted viewers also see the person.

## User menu

- Profile tab: one "Switch to @Support" button per team the person manages.
- One Team tab per team, using `UserMenuTab` and the existing notification list. "Mark all read" explains that it applies to the whole team.
- The badge is the personal count plus the visible team counts.

## Switched session

- A banner on every page: "You are using @Support. Signed in as @bob." with "Switch back". It uses the same position as the impersonation notice and updates the header offset.
- Password, email, second factor, passkey, associated account and API key controls are hidden from preferences. The server refuses them regardless.

## Group page: Team tab

Route `group.team`, for the team and staff. Shows writers, managers, team categories, the review setting, the edit window, recent posts, and, for managers and staff, open sessions and the switch log. Settings use FormKit. A warning appears when there is no manager; on a reviewed team it adds that submissions are waiting for staff.

## Review queue

A component registered for `ReviewableTeamSubmission` shows the kind, team, writer and content; edits are shown as a difference. If there is a conflict, the current version is displayed and the approve button becomes "Approve over the current version".

## Admin user page

A "Team account" section with "Convert to a team account" or "Revert". The convert dialog uses FormKit:

1. Choose an existing group or create one. The name is pre-filled from the username.
2. Choose team categories and the review setting.
3. Confirm the summary: number of writers and managers, email-domain joining, moderator status, edit window, access to existing private messages, and that every sign-in and any automation using the account will stop.

Blockers are listed next to the group field with what to change. Revert asks for the new email address.
