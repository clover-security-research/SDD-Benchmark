# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Team Accounts: turn an existing community account (for example @Support or @ModTeam) into a team account that a group of people can post, reply, edit, switch into and review from their own logins, without sharing a password. Source: Product requirements document, 'Team Accounts: post, reply and manage messages as a shared community account' (Approved for build; beta 2027-02-22; general availability 2027-04-05)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Writer replies and starts topics as the team (Priority: P1)

A team writer (a member of the team's group) signs in with their own account, opens a topic in one of the team's categories, and chooses the team account as the author in the composer. The post appears under the team's name, not the writer's name, and the writer never needs the team's password.

**Why this priority**: This is the core value of the feature. Communities currently share a password so that people can answer as the team; without posting as the team nothing else is useful. It is the smallest slice that removes the shared-password problem (G1) and delivers one voice to the community (G2).

**Independent Test**: With a converted team account and one writer in its group, the writer opens a topic in a team category, picks the team in the author picker, and posts. The post is shown as written by the team account, the team account's post count increases, and the writer's own account is not shown as the author.

**Acceptance Scenarios**:

1. **Given** a writer who is a member of a team's group and a topic in one of the team's categories, **When** the writer opens the reply composer, **Then** the author picker offers both "Me" and the team account, and the team avatar and name appear in the composer header when the team is selected.
2. **Given** the writer has selected the team as author, **When** the writer posts a reply, **Then** the reply is published with the team account as its author and counts toward the team account's post count.
3. **Given** a writer who is not a member of any team, **When** the writer opens a topic in a team category, **Then** no team option appears in the author picker.
4. **Given** a writer opens a topic outside the team's categories, **When** the writer opens the reply composer, **Then** the author picker does not offer the team.
5. **Given** a writer who is a member of a team, **When** the writer creates a new topic in a team category with the team selected as author, **Then** the topic is created with the team account as its author.

---

### User Story 2 - Admin converts an existing account into a team account (Priority: P1)

A site admin takes an existing account (for example @Support, which already has history, badges and staff status) and converts it into a team account linked to a team group and a set of team categories. The account keeps its identity and history, and it can no longer be signed into directly.

**Why this priority**: Conversion is the prerequisite for every other story. It is also where the "zero migration effort" promise (G5) is either kept or broken, so it must be in the first release.

**Independent Test**: An admin converts an existing account that has posts, a staff badge and group memberships. The account keeps all of them, the password and second factors are gone, and the account cannot sign in by any method.

**Acceptance Scenarios**:

1. **Given** an existing account with posts, badges, a title, a flair, a trust level, group memberships and staff status, **When** an admin converts it to a team account, **Then** its id, username, name, avatar, title, flair, badges, trust level, group memberships, staff status and post history are unchanged.
2. **Given** an account being converted, **When** the admin confirms conversion, **Then** its password and second factors are removed, its email address is replaced (by the team group's incoming email if one is configured, otherwise by a no-reply placeholder), and all of its existing sessions end.
3. **Given** a team account, **When** anyone attempts to sign in with a password, an email login link, a social login or an external single sign-on, **Then** the sign-in is refused.
4. **Given** a group that already backs a team account, **When** an admin tries to convert another account to use that group, **Then** the conversion is refused.
5. **Given** a team account, **When** an admin reverts it, **Then** the account becomes a normal account with no password, and the admin is prompted to send a password reset to a new email address.
6. **Given** the site has already reached its maximum number of team accounts, **When** an admin attempts another conversion, **Then** the conversion is refused with a message stating the limit.
7. **Given** a site where the team account feature is disabled, **When** an admin looks for conversion, **Then** the conversion action is not offered.

---

### User Story 3 - Staffing the team through the group (Priority: P1)

Team staffing is managed through the team group exactly as any group is managed today. Adding someone to the group makes them a writer; making them an owner makes them a manager; removing them removes their access. Nobody maintains a second list.

**Why this priority**: Without this, every staffing change needs an admin (violating G6) or a second list to keep in sync. It also controls who can act for the team, which is the core security boundary of G1.

**Independent Test**: A team manager adds a new person to the team group, sees them gain writer access on their next page load, promotes them to owner and sees manager access, then removes them and confirms all team access is gone.

**Acceptance Scenarios**:

1. **Given** a team group, **When** a manager adds a user as a member, **Then** that user can act as a writer for the team.
2. **Given** a team group, **When** a manager makes a member an owner, **Then** that user can act as a manager for the team.
3. **Given** a user who is removed from the team group, **When** the user next loads a page, **Then** the team author option, the Edit option on team posts and the Switch option are no longer offered to them, and the team cannot be acted for on their behalf.
4. **Given** a manager who has been demoted to a plain member, **When** they next load a page, **Then** they keep writer access but lose manager access.
5. **Given** a group with membership requests, "allow users to join and leave freely" or automatic membership by email domain configured, **When** those features are used, **Then** they behave exactly as they do for any other group, and the new members become writers.
6. **Given** a team group's membership changes, **When** an admin or manager looks at the group's action log, **Then** each addition, removal, promotion and demotion is recorded with who made it.

---

### User Story 4 - Writers edit the team's posts (Priority: P2)

Any writer or manager on the team can edit any post published by the team account, so that long-lived answers and pinned FAQ posts stay current after the original author has left the team.

**Why this priority**: Keeping answers current is a daily need for support teams, and it closes the "who wrote this?" problem by letting anyone on the team maintain the team's posts. It depends on User Story 1 for the posting model.

**Independent Test**: A writer who did not write an existing team post opens it, edits it through the team account, saves it, and sees the change; the edit history records the writer as the person who made the change.

**Acceptance Scenarios**:

1. **Given** a team post written by another team member, **When** a writer opens the post, **Then** an Edit option is shown and the editor loads the post's current raw text.
2. **Given** a writer edits a team post and saves, **When** the edit is saved, **Then** the post shows the new text and the post's revision history records the writer as the editor.
3. **Given** a team post whose edit time window has passed or that is locked, **When** a writer tries to edit it, **Then** the edit is refused with the same rule that applies to the team account.
4. **Given** a team post in a category that the team account can no longer post to after a recategorisation, **When** a writer edits it, **Then** the edit is still allowed if the team account can still edit the post.
5. **Given** a non-member of the team, **When** they view a team post, **Then** no Edit option is shown to them.

---

### User Story 5 - Review before publish (Priority: P2)

A team manager can turn on "review before publish". While it is on, new topics and replies that writers post as the team wait in a review queue; managers (and staff) approve or reject them. Posts by managers publish immediately. Approval publishes the post under the team's name.

**Why this priority**: This is the requirement for regulated brands such as Northfield Credit Union, where nothing goes out unapproved (G4). It is needed for the beta's regulated partner but not for the common case, so it follows the basic posting story.

**Independent Test**: With review turned on, a writer posts a reply as the team. The reply does not appear publicly; it appears in the team's review queue. A manager approves it and it then appears under the team's name with the approval time.

**Acceptance Scenarios**:

1. **Given** review before publish is on, **When** a writer posts a new topic or reply as the team, **Then** the post is held in the review queue and is not visible to the community.
2. **Given** review before publish is on, **When** a manager posts as the team, **Then** the post publishes immediately.
3. **Given** a queued team post, **When** a manager or staff member approves it, **Then** it is published under the team account at the time of approval, and the writer who submitted it is still recorded.
4. **Given** a queued team post, **When** a manager or staff member rejects it, **Then** it is not published and the writer is notified of the rejection through the normal review-queue behaviour.
5. **Given** a writer, **When** they look at the review queue, **Then** they cannot approve or reject queued team posts.
6. **Given** review before publish is on, **When** a writer edits an already published team post, **Then** the edit is published immediately and is not queued; a small edit inside the editing grace period is folded into the post without a new revision.
7. **Given** a manager turns review before publish off, **When** writers post as the team afterwards, **Then** their posts publish immediately; posts already in the queue remain in the queue until handled.
8. **Given** an approval of a queued post, **When** the post's topic has since been closed or the team account no longer has permission, **Then** the approval is refused with a message and the post stays in the queue.

---

### User Story 6 - Manager switches the browser into the team account (Priority: P2)

A team manager can switch their browser session into the team account to work the team's personal messages, preferences, avatar and notification settings, and then switch back to their own account. While switched, a banner shows that they are working as the team.

**Why this priority**: Managers need to run the team's inbox and settings, which posting alone does not cover (G3). It is important, but writers can post without it, so it is second priority.

**Independent Test**: A manager switches to the team account, reads and replies to a team personal message, changes the team avatar, and switches back. The banner appears throughout the switched session and disappears after switching back.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they open the user menu, **Then** a "Switch to" option for the team account is offered.
2. **Given** a writer who is not a manager, **When** they open the user menu, **Then** no Switch option is offered.
3. **Given** a manager who has switched, **When** they view any page, **Then** a banner "You are working as [team] — Switch back" is shown.
4. **Given** a switched manager, **When** they reply to a team personal message, change the team's preferences or avatar, or connect the DiscourseHub mobile app to the team account, **Then** those actions act on the team account.
5. **Given** a switched manager, **When** they choose "Switch back", **Then** their browser returns to their own account and the banner disappears.
6. **Given** the team account's sessions list, **When** a manager has switched, **Then** the session is listed as signed in by that manager via switching.
7. **Given** a manager removed from the team group while switched, **When** they next load a page, **Then** the switched session ends and they return to their own account.

---

### User Story 7 - Team notifications in the writer's own menu (Priority: P2)

Writers and managers see a "Team" tab in their notification menu listing the team account's notifications, so that mentions and replies to the team are picked up by whoever is online. Marking one read marks it read for the team.

**Why this priority**: It makes team mentions quick to pick up without switching (supports G3), but writers can still work from the team's personal messages without it.

**Independent Test**: A community member mentions the team account in a post. A writer who is online sees the notification in the Team tab with the usual title and excerpt, and marks it read; the notification is then read for the team account.

**Acceptance Scenarios**:

1. **Given** a writer or manager, **When** they open their notification menu, **Then** a Team tab lists the team account's notifications with the usual title and excerpt.
2. **Given** a team notification, **When** a writer marks it read, **Then** it is marked read for the team account and for every team member's Team tab.
3. **Given** a user who is not on the team, **When** they request the team's notifications, **Then** nothing is returned for that team.
4. **Given** unread team and personal notifications, **When** the notification badge is shown, **Then** it shows the combined unread count.
5. **Given** a team notification email, **When** the team group has an incoming email address configured, **Then** the email is sent to that address; otherwise it is sent to the team account's configured email address.

---

### User Story 8 - Who wrote this? Attribution for the team (Priority: P3)

Each team post records the writer who created it. The team's managers and staff can see "written by" under each team post and on the team's page in the group, which lists the team's writers and managers, team categories, the review setting and recent team posts with their writers.

**Why this priority**: It answers the "who wrote this?" disputes (38 tickets in 2026) and gives managers staffing visibility, but the feature works without it.

**Independent Test**: A writer posts as the team. A manager sees "written by" with the writer's username under the post and sees the writer in the team's recent posts on the group's team tab. A community member sees no writer name.

**Acceptance Scenarios**:

1. **Given** a team post created by a writer, **When** a team manager or staff member views it, **Then** a "written by [writer]" line appears under the post.
2. **Given** a team post, **When** a community member who is not a team manager or staff views it, **Then** no "written by" line appears.
3. **Given** the team group's page, **When** a manager or staff member opens the Team tab, **Then** it lists team writers and managers, team categories, the review setting and recent team posts with their writers.
4. **Given** a team's group whose member list is visible only to its members, **When** a non-member opens the group page, **Then** the Team tab's writer details are not shown to them.
5. **Given** a team post whose writer has since left the team, **When** a manager views it, **Then** the writer is still shown as the author of the post.

### Edge Cases

- A writer is removed from the team group while composing a reply as the team: the post is refused on submit with a message that they are no longer on the team; no partial post is created.
- A writer is removed from the team while a queued post from them is in the review queue: the queued post remains and managers can still approve or reject it.
- A team account's group is deleted: the team account stops being offered to anyone, existing posts remain, and conversion must be reverted by an admin before the account can be used again.
- A team account is itself a member of another group, or a group is being converted that already holds the team account as a member: conversion keeps the account's existing group memberships unchanged.
- A team account is used with an API key: posting, editing and reading team posts via the API work for a user who is a writer or manager, and are refused for everyone else.
- A user is both a writer of two different teams: the author picker and Team tab show each team separately; each team's posts are attributed to that team only.
- The team account is also staff: its posts keep the staff badge and colour, as they do before conversion.
- A rate limit or slow-mode limit that the team account has reached: a team post is refused with the team account's limit message, not the writer's.
- A switched manager opens the team account's personal messages on a page the team cannot view: the same visibility rules that apply to the team account apply.
- The team account's topic is closed or archived after a writer started a reply as the team: the submission is refused with the same message the team account would receive.
- Two writers edit the same team post at the same time: the later save is refused with the normal edit-conflict behaviour.
- A post made as the team is later moved to a category that is not a team category: writers and managers can still edit it.

## Requirements *(mandatory)*

### Functional Requirements

**Conversion and identity**

- **FR-001**: Site admins MUST be able to convert an existing account into a team account and link it to one team group and a set of team categories.
- **FR-002**: Conversion MUST keep the account's id, username, name, avatar, title, flair, badges, trust level, group memberships, staff status and post history unchanged.
- **FR-003**: Conversion MUST remove the account's password and second factors, replace its email address, and end all of its existing sessions.
- **FR-004**: A team account MUST NOT be able to sign in by password, email login link, social login or external single sign-on; it is reachable only by acting as it through a writer or manager's own account or by a manager switching to it.
- **FR-005**: One team account MUST be linked to exactly one team group, and one group MUST back at most one team account.
- **FR-006**: Site admins MUST be able to revert a team account to a normal account with no password; reverting MUST prompt the admin to send a password reset to a new email address.
- **FR-007**: The number of team accounts on a site MUST be capped by an admin-editable site setting (default 10).
- **FR-008**: The team account feature MUST be controlled by an admin-editable site setting that is off during beta and on at general availability.

**Membership and roles**

- **FR-009**: Members of the team group MUST be the team's writers; owners of the team group MUST be the team's managers. No separate team membership list may exist.
- **FR-010**: The team group's existing membership features (adding members from the group page, membership requests, joining and leaving freely, and automatic membership by email domain) MUST work for the team group exactly as for any group.
- **FR-011**: Removing a user from the team group, or removing their ownership, MUST remove their writer or manager access on their next page load, and MUST end any switched session they have into the team account.
- **FR-012**: Team managers MUST be able to change the team's categories and review setting, and to add and remove writers and managers from the group page. Staff MUST have the same ability.
- **FR-013**: Every change to team membership and roles MUST be recorded in the team group's action log with the person who made it.

**Posting as the team**

- **FR-014**: Writers and managers MUST be able to choose the team as the author of new topics and replies, and the team option MUST be offered only in topics in the team's categories.
- **FR-015**: The server MUST accept the team as the author of a post on any topic that the team account is allowed to post in, including topics outside the team's categories, so that the picker's scope does not block legitimate work.
- **FR-016**: A post made as the team MUST be created as the team account in every respect: it counts toward the team account's post count, notifications for it are sent from the team account, and the team account's permissions apply, even where the writer could not post themselves.
- **FR-017**: A team post MUST be subject to the team account's rate limits and slow-mode settings, not the writer's.
- **FR-018**: For every team post, the system MUST record the writer who created it, and this record MUST persist after the writer leaves the team.
- **FR-019**: The author picker MUST remember, for each user and topic, the last author chosen, and default to that choice on the next reply to the same topic. (See Assumptions.)

**Editing as the team**

- **FR-020**: Writers and managers MUST be able to edit any post published by the team account, including posts written by other team members.
- **FR-021**: Edits to a team post MUST follow the normal edit rules (edit time window, grace period, locked posts) as evaluated for the team account.
- **FR-022**: Each edit to a team post MUST record the writer who made it in the post's revision history.
- **FR-023**: The composer MUST load the current raw text of a team post for editing only for writers and managers of that team.

**Review before publish**

- **FR-024**: Managers MUST be able to turn review before publish on or off. The setting MUST be shown on the team's Team tab.
- **FR-025**: While review before publish is on, new topics and replies posted as the team by writers MUST be held in a review queue and MUST NOT be visible to the community until approved.
- **FR-026**: Posts made as the team by managers MUST publish immediately, even when review before publish is on.
- **FR-027**: Only managers and staff MUST be able to approve or reject queued team posts. The queue MUST show each queued post's writer.
- **FR-028**: An approved queued post MUST be published under the team account at the time of approval, and MUST remain attributed to the writer who submitted it.
- **FR-029**: Edits to already published team posts MUST NOT be queued for review; they publish immediately. Small edits within the editing grace period MUST be folded into the post without creating a new revision.
- **FR-030**: Turning review before publish off MUST NOT change posts already in the queue.

**Switching**

- **FR-031**: Only managers MUST be offered a switch to the team account from the user menu, on web and in the DiscourseHub mobile app.
- **FR-032**: While switched, the manager MUST be able to act as the team account: read and reply to the team's personal messages, change its preferences, avatar and notification settings, and connect the DiscourseHub mobile app to the team account so that team notifications reach the manager's phone.
- **FR-033**: A switched session MUST show a banner on every page reading "You are working as [team] — Switch back", and switching back MUST return the manager to their own account.
- **FR-034**: A switched session MUST have the same lifetime, "remember me" behaviour and session limits as any other session on the site.
- **FR-035**: The team account's sessions list MUST show that a session was started by a named manager via switching.

**Notifications**

- **FR-036**: Writers and managers MUST see a Team tab in their notification menu listing the team account's notifications, with the usual title and excerpt.
- **FR-037**: Marking a team notification as read MUST mark it read for the team account.
- **FR-038**: The notification badge MUST show the combined unread count of personal and team notifications.
- **FR-039**: Notification emails for the team account MUST go to the team group's incoming email address when one is configured.

**Attribution visibility**

- **FR-040**: The "written by" line under a team post MUST be shown only to the team's managers and to staff. It MUST NOT be shown to community members or to team writers who are not managers. (See Assumptions for why this is narrower than the source document.)
- **FR-041**: The Team tab on the team group's page MUST list team writers and managers, team categories, the review setting and recent team posts with their writers, visible only to team managers and staff.
- **FR-042**: Team posts and their writers MUST be included in post data returned to API consumers only for callers who may see the "written by" line, and webhook payloads for team posts MUST include the writer only for consumers with the matching scope.

**Access to the API**

- **FR-043**: Creating, editing and reading a post as the team through the API MUST be permitted for both session-authenticated and API-key callers, but only when the caller is a writer or manager of that team.

### Key Entities

- **Team account**: An existing user account converted into a team account. Has one team group, a set of team categories, the review-before-publish setting, and a record of the admin who converted it. It has no password and cannot sign in directly.
- **Team group**: The existing group that defines the team's people. Members are writers; owners are managers. It also carries the team's incoming email address and its existing membership settings.
- **Team post attribution**: The link between a team post and the writer who created it. Persists after the writer leaves the team.
- **Queued team post**: A new topic or reply by a writer that is waiting for review. Refers to the team account as the author and to the writer who submitted it.
- **Switched session**: A browser session that a manager has moved into the team account. Records the manager who switched and has the same session lifetime rules as any other session.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A writer can publish a reply as the team in a team category in under 30 seconds from opening the composer, without signing out of their own account.
- **SC-002**: 100% of team posts show the team account as the author to community members, and 0% of those community views show a writer's name.
- **SC-003**: After a conversion, 100% of the converted account's identity attributes listed in FR-002 are unchanged, and the account cannot be signed into by any method listed in FR-004.
- **SC-004**: When review before publish is on, 0 writer-submitted team posts are visible to the community before a manager or staff member approves them.
- **SC-005**: A user removed from the team group loses all team posting, editing and switching access on their next page load, and no later than their next page load after removal.
- **SC-006**: By 2027-07-01, 60% of beta sites report that they no longer share a password for any account that acts for a team (survey).
- **SC-007**: Shared-account support tickets for beta and general-availability sites fall by at least half compared with the 2026 baseline of 186 tickets.
- **SC-008**: Every team membership change, conversion, revert and review-setting change appears in the appropriate action log with the person who made it.

## Assumptions

- **Scope of the release**: The feature is delivered in full for the 2027.4 general-availability release, with a beta behind the team-accounts site setting. Team chat channels, group-as-author posting, and per-writer permissions inside one team are out of scope.
- **Users and roles**: A team has exactly two roles, writer (group member) and manager (group owner). Managers and writers keep their own trust level, badges and identity for everything they do as themselves.
- **Existing features reused**: Group membership, membership requests, automatic membership by email domain, edit rules, rate limits, slow mode, review queue, notifications, session limits and the existing mobile app key flow are reused as they behave today, applied to the team account.
- **Existing sessions**: Ordinary sessions are ended at conversion; switched sessions follow the same lifetime rules as any session, not the shorter limits of admin impersonation.
- **Admin impersonation and anonymous mode**: Unchanged by this feature.
- **Team categories**: The categories a team is configured with are the categories where the author picker is offered; posting outside them is still possible via the server rule in FR-015, so older posts remain manageable after recategorisation.
- **Membership changes are immediate**: Access changes take effect on the next page load; no separate cache-expiry period is promised beyond that.
- **Deleted team group**: If the team group is deleted, the team account is disabled for posting and switching until an admin reverts it. Existing posts remain.
- **Team categories and posting permissions**: The team account is granted posting permission in the team's categories through its normal account permissions, which is how FR-016 is met without a second permission model.
- **Writer cap**: No per-team cap on the number of writers is introduced in this release. Very large groups (for example a 140-member moderator group) are supported; the open question about a cap is deferred until after beta metrics are available.
- **Approval latency per manager**: Not shown on the Team tab in this release. Median time-to-approval is measured as a product metric only.
- **"Last author" memory (FR-019)**: The author picker remembers the last author chosen per user and topic. This follows the design team's stated leaning, and is a low-risk default that can be turned off later if design decides otherwise.
- **Decision: "written by" visibility (FR-040, FR-041, FR-042)**: The source document says the "written by" line is visible to "anyone who can see the team group's members". For a public group, that would reveal writers to the community, which contradicts goal G2 and the non-community visibility stated in the goals. This spec follows G2: attribution is visible to managers and staff only. This is a deliberate narrowing and should be confirmed by the product manager before beta.
- **Decision: edits and goal G4 (FR-029)**: The source document says edits to published team posts are not queued (FR-14), while goal G4 says nothing goes out under the team's name without manager approval. This spec keeps the explicit functional requirement (edits publish immediately, so typo and link fixes are not blocked), and reads G4 as covering new topics and replies. Regulated partners such as Northfield Credit Union may need edits queued too; this is flagged for the product manager and design partner review.
- **Decision: rejection notification (User Story 5, scenario 4)**: Rejecting a queued team post notifies the writer through the same behaviour the review queue uses for any queued post.
- **Decision: no approval-time permission check bypass**: When a queued post is approved, the team account's current permissions are checked; a post that can no longer be published is refused and stays in the queue (User Story 5, scenario 8).
- **Dependencies**: The DiscourseHub mobile app already supports creating a user API key for an account through the existing user API key flow; the switch-to-team action in the app reuses it.
- **Data**: Team accounts, team post attribution and the switched-session marker are new stored records. Their exact schema is a planning concern and is not defined here.
- **Measurement**: The 2026 baseline of 186 shared-account tickets and the 41% of Business and Enterprise sites sharing a password (2026 hosted-customer survey) are the reference points for SC-006 and SC-007.
