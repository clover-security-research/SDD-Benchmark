# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Team Accounts: post, reply and manage messages as a shared community account" (product requirements document, approved for build; beta 2027-02-22, general availability 2027-04-05 in Discourse 2027.4)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin converts an existing account into a team account (Priority: P1)

A site admin turns an existing community account, such as `@Support` or `@ModTeam`, into a team account and links it to a team group. After conversion the account keeps its identity and history, and nobody can sign in to it with a password.

**Why this priority**: Every other story depends on a team account existing. It is also the migration path that lets established sites keep their official accounts without losing history (the "zero migration effort" goal).

**Independent Test**: On a site with an existing staff account that has posts and badges, an admin converts it, links a team group, and checks that the account's username, avatar, badges, trust level, group memberships, staff status and post history are unchanged, and that password sign-in is refused.

**Acceptance Scenarios**:

1. **Given** an admin is viewing an existing staff account with posts and badges, **When** the admin converts it to a team account and selects a team group and team categories, **Then** the account keeps its identifier, username, name, avatar, title, flair, badges, trust level, group memberships, staff status and post history.
2. **Given** a converted team account, **When** anyone attempts to sign in with a password, an email link, a social login or DiscourseConnect, **Then** the sign-in is refused.
3. **Given** an account has active sessions, **When** the admin converts it, **Then** all of its existing sessions are ended.
4. **Given** a team group already backs a team account, **When** an admin tries to link that group to a second account, **Then** the conversion is refused and the admin is told why.
5. **Given** a team account exists, **When** an admin reverts it to a normal account, **Then** the account has no password, and the admin can send a password reset to a new email address to regain access.

---

### User Story 2 - Writer posts as the team (Priority: P1)

A member of a team group (a writer) creates a topic or replies in a team category, choosing the team as the author from their own signed-in account. The post appears under the team account, counts toward the team account, and is subject to the team account's permissions and rate limits rather than the writer's.

**Why this priority**: This is the core value of the feature: the team speaks with one voice without anyone sharing a password (G1, G2).

**Independent Test**: Put a writer in a team group, open a topic in a team category, select the team as the author, and post. Confirm the post is shown under the team account and the writer's own account is not the visible author.

**Acceptance Scenarios**:

1. **Given** a writer is a member of a team group, **When** they open a topic in a team category and reply, **Then** the composer offers the team as an author alongside themselves.
2. **Given** the writer selects the team as author and posts, **When** the post is published, **Then** it appears under the team account and the team account's post count increases.
3. **Given** the team account is able to post in a topic that the writer could not post in as themselves (for example, a closed announcement topic or a category the writer's trust level does not reach), **When** the writer posts as the team, **Then** the post is published.
4. **Given** a writer posts as the team many times in quick succession, **When** the team account's rate limit or slow-mode setting applies, **Then** the limit is applied to the team account and the writer's own limits are not used for this post.
5. **Given** a user who is not a member of the team group, **When** they try to post as the team, **Then** the post is refused and the team is not offered as an author to them.
6. **Given** a writer opens a topic outside the team categories, **When** they reply, **Then** the team is not offered as an author in the picker.

---

### User Story 3 - Writer or manager edits a team post (Priority: P2)

Any writer or manager of a team can edit any post made by the team account, so long-lived answers and pinned FAQ posts can be kept current after the original author has moved on.

**Why this priority**: Keeping pinned answers accurate is an important ongoing task, but teams can still post without it.

**Independent Test**: Post as the team from one writer's account, then have a different writer edit that post as the team and confirm the change is published.

**Acceptance Scenarios**:

1. **Given** a team post was written by writer A, **When** writer B (a member of the same team) opens the post, **Then** an Edit control is shown to writer B.
2. **Given** writer B opens the edit for a team post, **When** the composer loads, **Then** it shows the post's current raw text and saves the edit as the team account.
3. **Given** a team post is older than the team account's edit time limit, **When** a writer tries to edit it, **Then** the edit is refused under the same rule that applies to the team account's posts.
4. **Given** a team post is locked, **When** a writer tries to edit it, **Then** the edit is refused.
5. **Given** a writer edits a team post, **When** the edit is saved, **Then** the revision history records the writer as the person who made the change.

---

### User Story 4 - Review before publish (Priority: P2)

A team manager can turn on "review before publish" for the team. While it is on, posts that writers make as the team wait in a review queue until a manager or staff member approves or rejects them. Posts made by managers publish immediately.

**Why this priority**: Required by regulated brands (for example, a compliance-reviewed credit union), and by design partner Northfield. It is not needed by every team.

**Independent Test**: Turn review on for a team, have a writer post as the team, confirm the post is not visible to the community, approve it as a manager, and confirm it publishes under the team account at approval time.

**Acceptance Scenarios**:

1. **Given** review before publish is on, **When** a writer creates a topic or reply as the team, **Then** the post is held in the review queue and is not visible to the community.
2. **Given** a held post is in the review queue, **When** a manager of the team or a staff member approves it, **Then** it is published as the team account at the time of approval.
3. **Given** a held post is in the review queue, **When** a manager or staff member rejects it, **Then** it is not published and the writer is notified of the outcome.
4. **Given** review before publish is on, **When** a manager posts as the team, **Then** the post is published immediately.
5. **Given** a published team post, **When** a writer edits it while review is on, **Then** the edit is published immediately and is not held for review.
6. **Given** posts are waiting in the review queue, **When** a manager turns review off, **Then** the waiting posts remain in the queue until a manager or staff member acts on them.

---

### User Story 5 - Manager switches the browser to the team account (Priority: P2)

A team manager switches their browser into the team account to read and answer the team's personal messages, change its preferences, avatar and notification settings, and then switches back to their own account.

**Why this priority**: Needed for managing the team's inbox and settings, which writers do not do. Replaces the admin impersonation workaround that most hosted sites cannot use.

**Independent Test**: As a manager, switch to the team account, read a team personal message, change a team notification preference, and switch back. Confirm the banner is shown while switched and that the manager is back on their own account after switching back.

**Acceptance Scenarios**:

1. **Given** a manager of a team, **When** they choose "Switch to" the team from the user menu, **Then** their browser is signed in as the team account and a banner shows that they are working as the team, with a control to switch back.
2. **Given** a manager is switched to the team, **When** they read and answer the team's personal messages and change its preferences and avatar, **Then** those changes apply to the team account.
3. **Given** a manager is switched to the team, **When** they choose "Switch back", **Then** their browser is signed in as themselves again.
4. **Given** a writer who is not a manager, **When** they look at the user menu, **Then** no "Switch to" option is shown.
5. **Given** a manager is switched to the team, **When** the team account's sessions list is viewed, **Then** the switched session shows that it was started by that manager through switching.
6. **Given** a manager on a long shift, **When** they are switched to the team, **Then** the switched session lasts as long as any other session on the site and follows the same "remember me" behaviour, and is not ended by the switch itself.
7. **Given** a manager is switched to the team, **When** the manager is removed as an owner of the team group, **Then** they can no longer act as the team, including through the switched session.

---

### User Story 6 - Team notifications in the writer's own menu (Priority: P3)

Writers and managers see a Team tab in their own notification menu that lists the team account's notifications, so mentions and replies to the team are picked up by whoever is online. Marking an item read marks it read for the team.

**Why this priority**: Improves response time, but writers can still reach the team's messages through the switch flow for managers.

**Independent Test**: Mention the team account in a post, then as a writer open the Team tab in the notification menu, confirm the mention is listed, mark it read and confirm the team's unread count drops.

**Acceptance Scenarios**:

1. **Given** the team account receives a notification, **When** a writer or manager opens the Team tab in their notification menu, **Then** the notification is listed with the usual title and excerpt.
2. **Given** a writer marks a team notification as read, **When** any other writer or manager of the team looks at the Team tab, **Then** that notification is shown as read.
3. **Given** a user who is not a member of the team, **When** they view notifications, **Then** no Team tab is shown and they cannot see the team's notifications.
4. **Given** a team has unread notifications, **When** a writer views the notification menu, **Then** the menu badge includes both their personal unread count and the team's unread count.

---

### User Story 7 - Attribution inside the team (Priority: P2)

Readers see the team account as the author of each team post. People who are entitled to see the team's internal workings (team managers, writers, and staff) also see which writer wrote each post, and the group page has a Team tab listing team writers, managers, categories, the review setting and recent team posts with their writers.

**Why this priority**: Answers the "who wrote this?" disputes (38 tickets in 2026) without exposing individual writers to the community (G2).

**Independent Test**: Post as the team from one writer's account. As a community member, confirm the writer's name is not shown. As a team writer and as staff, confirm "written by" is shown under the post. Open the group's Team tab and confirm the post is listed with its writer.

**Acceptance Scenarios**:

1. **Given** a team post by writer A, **When** a community member views the post, **Then** the team account is the visible author and writer A is not shown.
2. **Given** a team post by writer A, **When** a team manager, a team writer or a staff member views the post, **Then** a "written by" line naming writer A is shown under the post.
3. **Given** an admin or manager opens the team group's page, **When** they open the Team tab, **Then** they see the writers and managers, the team categories, the review setting, and recent team posts with each post's writer.
4. **Given** a team post made before the writer was removed from the team, **When** a team manager or staff member views it, **Then** the "written by" line still names the original writer.

---

### Edge Cases

- A writer is removed from the team while their posts are waiting in the review queue: the queued posts stay in the queue for managers to approve or reject. Removal does not discard them.
- A writer is removed from the team while they are writing: any post they try to submit as the team after removal is refused on submission.
- A manager is removed as an owner while switched to the team: switching capability ends immediately for their next request and they are returned to their own account.
- A team account is converted while its password-based sessions are active: those sessions end, and the account is not reachable by password afterwards.
- A team group is deleted or emptied of owners: the team account has no managers; writers can still post and edit as the team, but no one can switch to the team, approve queued posts, or change team settings until an owner is added. Staff can still act on the team's settings.
- The site already has the maximum number of team accounts: a further conversion is refused with a clear message.
- A writer posts as the team in a topic where the team account can post but the writer cannot: the post is allowed (as required for the closed-announcement case).
- Review before publish is turned off while posts are held: held posts still require approval.
- A user tries to choose the team as author in a topic outside the team categories: the server accepts the post only if the team account can act on that topic; the picker is not offered there.
- A writer edits an older team post after the topic was moved to a different category: the edit is accepted if the team account is still permitted to edit that post.
- A team account's post is edited by a writer while review is on, and the edit is a large rewrite: the edit still publishes immediately (per the stated rule that edits to published posts are not queued); this is the accepted trade-off recorded in the Assumptions.
- A group member is added to a team that has automatic membership by email domain: they become a writer without any admin action.
- Team notification emails when the team group has no incoming email address: no team notification email is sent, and in-site notifications continue.

## Requirements *(mandatory)*

### Functional Requirements

**Conversion and team membership**

- **FR-001**: Admins MUST be able to convert an existing site account into a team account, selecting one team group and a set of team categories.
- **FR-002**: Conversion MUST keep the account's identifier, username, name, avatar, title, flair, badges, trust level, group memberships, staff status and post history.
- **FR-003**: Conversion MUST remove the account's password and second-factor methods, replace its email address, and end its existing sessions.
- **FR-004**: A team account MUST NOT be able to sign in by password, email link, social login or DiscourseConnect. It is reachable only by posting as it or switching to it.
- **FR-005**: Each team account MUST be linked to exactly one team group, and each team group MUST back at most one team account.
- **FR-006**: Admins MUST be able to revert a team account to a normal account. The reverted account MUST have no password, and the admin MUST be able to send a password reset to a new email address.
- **FR-007**: Members of the team group MUST be the team's writers, and owners of the team group MUST be its managers. Adding someone to the group, or making them an owner, MUST be the only way to join the team.
- **FR-008**: All existing group membership features (adding members from the group page, membership requests, joining and leaving freely, and automatic membership by email domain) MUST work for team groups exactly as they do for other groups.
- **FR-009**: Removing someone from the group, or removing their ownership, MUST remove their writer or manager rights for the team immediately, enforced on every request, not only on page display.

**Posting as the team**

- **FR-010**: Writers and managers MUST be able to choose the team as the author of new topics and replies in the team's categories. The team MUST NOT be offered as an author in other categories.
- **FR-011**: A post made as the team MUST be created as the team account in every respect: it counts toward the team account's post count, notifications are sent from the team account, and the team account's permissions apply.
- **FR-012**: Posting as the team MUST be subject to the team account's rate limits and slow-mode settings, not the writer's.
- **FR-013**: The server MUST accept a team-authored post on any topic that the team account is permitted to act on, including topics outside the team categories, so that older team posts remain editable after a topic is recategorised.

**Editing as the team**

- **FR-014**: Writers and managers MUST be able to edit any post made by the team account.
- **FR-015**: Edits to team posts MUST follow the normal edit rules (time limits, grace period, locked posts), evaluated against the team account.
- **FR-016**: The edit screen MUST load the post's current raw text for writers and managers of the team.
- **FR-017**: Every edit made by a writer MUST be recorded in the post's revision history with that writer as the person who made the change.

**Review before publish**

- **FR-018**: Managers MUST be able to turn "review before publish" on or off for their team.
- **FR-019**: While review is on, new topics and replies posted as the team by writers MUST be held in a review queue, not published, and MUST be visible to the team's managers and to staff.
- **FR-020**: Managers and staff MUST be able to approve or reject held posts. An approved post MUST be published as the team account at the time of approval.
- **FR-021**: Posts made as the team by managers MUST publish immediately, even while review is on.
- **FR-022**: Edits to published team posts MUST NOT be held for review. Small edits within the site's editing grace period MUST be folded into the existing post without creating a new revision, as with any edit.
- **FR-023**: Turning review off MUST NOT release held posts. Held posts remain in the queue until acted on.

**Switching**

- **FR-024**: Managers (and only managers) MUST be able to switch their browser to the team account from the user menu, and switch back to their own account.
- **FR-025**: While switched, a visible banner MUST show that the user is working as the team and offer a way to switch back.
- **FR-026**: While switched, the manager MUST be able to read and answer the team's personal messages, change the team account's preferences, avatar and notification settings, and connect the team account to the DiscourseHub mobile app.
- **FR-027**: A switched session MUST have the same lifetime, rotation and "remember me" behaviour as any other session on the site.
- **FR-028**: The team's sessions list MUST show when a session was started by a manager through switching, and which manager started it.
- **FR-029**: Switching MUST be available in the DiscourseHub app as well as on the web.

**Notifications**

- **FR-030**: Writers and managers MUST see a Team tab in their notification menu listing the team account's notifications, with the usual title and excerpt.
- **FR-031**: Marking a team notification as read MUST mark it read for the team, so every writer and manager sees it as read.
- **FR-032**: The notification menu badge MUST include both the user's personal unread count and the team's unread count.
- **FR-033**: Team notification emails MUST go to the team group's incoming email address, if one is configured.

**Attribution and visibility**

- **FR-034**: Every team post MUST record the writer who created it, and every edit MUST record the writer who made it.
- **FR-035**: The team account MUST be shown as the author of team posts to all users, including anonymous visitors. The writer MUST NOT be shown to community members.
- **FR-036**: A "written by" line naming the writer MUST be shown under each team post to team managers, team writers and staff.
- **FR-037**: The group's page MUST include a Team tab showing team writers and managers, team categories, the review setting, and recent team posts with each post's writer. The Team tab MUST be visible to team managers, team writers and staff.
- **FR-038**: Webhook payloads for post creation and edits MUST include the writer for API consumers whose access includes that writer's visibility.

**Permissions and administration**

- **FR-039**: Only site admins MUST be able to convert and revert team accounts.
- **FR-040**: Team managers and staff MUST be able to change the team's categories and review setting. Managers MUST be able to add and remove writers and managers through the group page.
- **FR-041**: Only existing group owners and staff who can already add group owners MUST be able to make someone a manager.
- **FR-042**: Site administrators MUST be able to enable or disable the feature site-wide, and cap the number of team accounts per site.
- **FR-043**: Conversion, reversion and review-setting changes MUST be recorded in the staff action log.
- **FR-044**: Team conversion MUST NOT change the team group's existing settings (visibility, member-list visibility, joining and leaving, membership requests, automatic membership by email domain).

### Key Entities

- **Team Account**: A site user account that has been converted to act for a team. It keeps its own identity, history and permissions, has no password, and is linked to one team group and a set of team categories. It also records whether review before publish is on.
- **Team Group**: The group whose members are the team's writers and whose owners are the team's managers. It backs at most one team account.
- **Writer**: A member of the team group. Can post, reply and edit as the team, and see the team's notifications.
- **Manager**: An owner of the team group. Has everything a writer can do, plus switching, review decisions and team settings.
- **Team Post Authorship**: The link between a team post and the writer who created it, and the writer recorded on each edit.
- **Held Team Post**: A post made as the team that is waiting in the review queue for a manager or staff decision. Records the writer who submitted it.
- **Switched Session**: A browser session signed in as the team account on behalf of a manager. Records the manager who started it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can convert an existing staff account into a team account in under 5 minutes, and 100% of the identity and history attributes listed in FR-002 are unchanged for the converted account when checked afterwards.
- **SC-002**: A writer can reply as the team in no more than one additional selection compared with replying as themselves.
- **SC-003**: In beta, 100% of team posts show the team account as the author to community members, and 100% of team posts show the writer to team members and staff.
- **SC-004**: With review before publish on, 0 team posts by writers are visible to the community before a manager or staff member approves them.
- **SC-005**: A removed writer or manager loses team posting, editing and switching ability on their next request, with 0 cases of a removed person still acting as the team.
- **SC-006**: A switched manager is not signed out by the switch itself; their switched session lasts as long as any other session on the site.
- **SC-007**: By 2027-07-01, 60% of beta sites report that they have stopped sharing a password for a team account (survey).
- **SC-008**: Shared-account support tickets on beta sites fall by at least half in the two quarters after general availability.
- **SC-009**: Median time from a writer submitting a held team post to a manager's decision is tracked and reported for each beta team, so teams can see their review latency.

## Assumptions

- **Scope of this specification**: It describes behaviour and outcomes. The PRD's internal design (service and model names, endpoints, data tables, and the exact request mechanism) is treated as input to the planning step, not as part of this specification.
- **Beta and rollout**: The feature is behind a site setting that is off during beta and on at general availability. The beta cohort is the four design partners named in the PRD. The site-wide cap on team accounts defaults to 10.
- **Existing features reused, not changed**: Admin impersonation and anonymous mode are unchanged. The switch flow reuses the session mechanism that anonymous mode already uses; it does not alter anonymous mode.
- **Writers have team-level posting rights**: The PRD requires that a team post follows the team account's permissions, which can let a writer post in a place they could not post as themselves (for example, a closed announcement topic). This is intended and is the main reason teams use the shared account.
- **Attribution visibility (decision)**: The PRD is inconsistent on who sees the writer. Goal G2 says managers and staff only, while FR-21 and the permissions table say "anyone who can see the team group's members". This specification follows G2: the writer is visible to team managers, team writers and staff, regardless of the group's member-list setting. Because the group member-list setting is not changed at conversion (FR-044), a public member list would otherwise expose writers to the community, which G2 rules out. Product should confirm this before beta.
- **Edits are not reviewed (decision, tension noted)**: FR-022 follows the PRD's explicit rule that edits to published team posts are not held. This sits in tension with goal G4 ("nothing goes out under the team's name that a manager has not approved"). The specification keeps the explicit rule. Product should confirm before beta whether substantial rewrites should be held.
- **Manager posts publish directly (decision)**: Managers are treated as the approvers, so a post by a manager while review is on publishes immediately. This follows the PRD.
- **Rejection notifies the writer (decision)**: The PRD does not say how a writer learns that a held post was rejected. The specification assumes the writer is notified of the outcome.
- **Author picker memory (decision, from open question 1)**: The composer remembers each writer's last author choice per topic in their own browser. Nothing about the choice is stored on the server.
- **No per-team writer cap in v1 (decision, from open question 4)**: Large groups such as the 140-member moderator group are supported without a cap. Revisit after general availability if performance data shows a need.
- **Out of scope for v1**: Group as author without a backing account (rejected, PRD §13 question 2), team chat channels (2027.6), per-writer permissions inside one team, and approval latency per manager on the Team tab (PRD §13 question 3). Median approval latency is reported per team, not per manager.
- **Staff status is kept at conversion**: A converted staff account keeps its staff badge and colour, as the PRD requires. Admins should expect the team's posts to carry staff styling.
- **Team account sign-in is never available**: A team account has no password, no email login and no social login. Any future change to this needs a separate decision.
- **Managers can already manage group owners**: Whoever can add group owners today keeps that ability; this feature does not add a new path to becoming a manager.
- **Dependencies**: The existing group membership features, the existing review queue, the existing session and anonymous-mode mechanisms, the DiscourseHub user API key flow, and the existing notification and webhook systems are all available and reused.
- **Recorded decisions for the PRD's open questions**: Open question 1 (picker memory) is decided as above. Open question 2 (group as author) is out of scope. Open question 3 (approval latency per manager) is out of scope. Open question 4 (writer cap) is decided as above.
