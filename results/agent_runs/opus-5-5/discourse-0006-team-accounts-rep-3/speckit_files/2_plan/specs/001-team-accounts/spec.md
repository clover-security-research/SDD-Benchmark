# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Team Accounts: post, reply and manage messages as a shared community account. Turn an existing account (e.g. @Support, @ModTeam) into a team account that the members of a linked group can post as, edit as and, for group owners, switch into, all from their own logins. Teams can also require approval before publishing. Readers see the team; the team and staff see who wrote each post. (Full PRD: 'Team Accounts', approved for build, GA 2027-04-05.)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Writer replies and creates topics as the team (Priority: P1)

A support agent who is a writer on the @Support team opens a topic in one of the team's categories, picks "@Support" in the composer's author picker and posts. The post appears under @Support, with @Support's avatar, title, flair and staff styling. The agent never needs @Support's password.

**Why this priority**: This is why the feature exists. Sharing passwords to post as an official account is what produced the 186 support tickets and breaks login notifications and second factors (G1, G2).

**Independent Test**: Convert an account, add a user to the team group, have that user reply as the team in a team category, and check that the reply is authored by the team account and that the writer is recorded internally.

**Acceptance Scenarios**:

1. **Given** Alice is a writer on @Support and is viewing a topic in a team category, **When** she opens the composer, **Then** an author picker offers "Me" and "@Support", and choosing "@Support" shows the team avatar in the composer.
2. **Given** Alice picked "@Support", **When** she submits the reply, **Then** the post is published with @Support as author, counts toward @Support's post count, and notifications it triggers come from @Support.
3. **Given** Alice is viewing a topic outside the team categories, or a personal message, **When** she opens the composer, **Then** no author picker is shown, and a request to post as the team there is refused.
4. **Given** a closed announcement topic in a team category where @Support can post and Alice cannot, **When** Alice replies as @Support, **Then** the reply is published.
5. **Given** Alice is silenced or suspended, **When** she tries to post as @Support, **Then** the request is refused. Her own restrictions still apply when she acts for the team.
6. **Given** Bob is not on the team, **When** he sends a request to post as @Support by any means (web, API key), **Then** it is refused and nothing is created.

---

### User Story 2 - Admin converts an existing account into a team account (Priority: P1)

An admin opens the @Support user in the admin area, chooses "Convert to team account", picks or creates the team group and chooses the team categories. @Support keeps its identity and history, but nobody can sign in to it directly any more.

**Why this priority**: Every other story depends on a converted account. Keeping the existing account, history and badges is what makes adoption effortless (G5).

**Independent Test**: Convert a regular account that has posts, badges and a password, then check that its identity and history are unchanged and that every direct sign-in route fails.

**Acceptance Scenarios**:

1. **Given** @Support has posts, badges, a title, flair, a trust level and group memberships, **When** an admin converts it, **Then** all of these are unchanged and its id and username stay the same.
2. **Given** @Support had a password, second factors and active sessions, **When** it is converted, **Then** the password and second factors are removed, all existing sessions and API keys are revoked, and its email is replaced by the team group's incoming email (if any) or a no-reply placeholder.
3. **Given** a converted team account, **When** anyone tries to sign in to it by password, email link, social login, DiscourseConnect or password reset, **Then** the sign-in is refused.
4. **Given** the account is an admin, the system user, a bot, already a team account, or a member of the chosen team group, **When** an admin tries to convert it, **Then** the conversion is refused with an explanation.
5. **Given** the chosen group already backs another team account, or the site has reached its maximum number of team accounts, **When** an admin tries to convert, **Then** the conversion is refused.
6. **Given** the chosen group allows users to join freely, **When** an admin tries to convert, **Then** the conversion is refused until that option is turned off (see FR-010).
7. **Given** a team account, **When** an admin reverts it, **Then** it becomes a normal account with no password, and the admin can send a password reset to a new email address. The conversion and the revert are recorded in the staff action log.

---

### User Story 3 - Team membership is managed through the team group (Priority: P1)

Membership of the team group decides who is on the team: members are writers and owners are managers. Managers onboard and offboard people from the group page, and admins are not involved.

**Why this priority**: Without this there is no way to grant or revoke the ability to act for the team (G6). Revoking access promptly is also a security requirement.

**Independent Test**: Add and remove members and owners and check that the ability to post as, edit as and switch to the team follows immediately.

**Acceptance Scenarios**:

1. **Given** Carol is added to the team group, **When** she next loads a page, **Then** she is offered the team in the author picker in team categories.
2. **Given** Carol is made an owner of the team group, **When** she next loads a page, **Then** she can also switch to the team account and change the team's settings.
3. **Given** Carol is removed from the group, **When** she makes any further request to act as the team, **Then** it is refused. Any switched session or app connection she opened for the team account is revoked at the same moment.
4. **Given** Carol loses ownership but stays a member, **When** she next acts, **Then** she can still post as the team, but her switched sessions and app connections for the team account are revoked and she can no longer switch.
5. **Given** the team group uses membership requests, or automatic membership by email domain (team account is not staff), **When** a matching user requests membership and is approved, or signs up with a matching verified email, **Then** that user becomes a writer exactly as with any group.
6. **Given** membership changes, **When** a manager or staff member views the group's action log, **Then** the additions and removals are listed as the team's staffing history.

---

### User Story 4 - Writers keep the team's posts up to date (Priority: P2)

Every writer and manager sees an Edit button on posts authored by the team account in topics they can see. They can update long-lived answers and pinned FAQs even after the original author has left the team.

**Why this priority**: Maintaining old answers is a daily need for support teams, but it builds on posting as the team (FR-011, FR-012 in the PRD).

**Independent Test**: Have writer A post as the team and writer B edit that post as the team. Check the edit rules that apply and the recorded editor.

**Acceptance Scenarios**:

1. **Given** a published post by @Support in a public topic, **When** writer Dave opens it for editing, **Then** the composer loads its current text and saving publishes the edit under @Support.
2. **Given** the post is locked, or past the edit time limit that applies to @Support, **When** Dave tries to edit as the team, **Then** the edit is refused just as it would be for @Support.
3. **Given** writer Dave edits a team post, **When** anyone who can see revisions views its history, **Then** the revision is attributed to @Support, and team managers and staff can see that Dave made it.
4. **Given** writer Erin edits a team post within the editing grace period after writer Dave edited it, **When** the edit is saved, **Then** a new revision is created rather than folding Erin's change into Dave's.
5. **Given** a post by another user (not the team account), or a personal message the team account took part in, **When** a writer tries to edit or load it "as the team", **Then** the request is refused. Acting as the team never grants access to other people's content or the team's private messages.
6. **Given** the team has review before publish on, **When** a writer (not a manager) tries to edit a published team post, **Then** the edit is refused and the writer is told that a manager must make the change.

---

### User Story 5 - Review before publish for regulated teams (Priority: P2)

A credit union turns on "Review before publish" for @Northfield. Writers' new topics and replies as the team go to a review queue that the team's managers and staff can see. Nothing is published under the team's name until a manager approves it.

**Why this priority**: Required by regulated design partners (G4), but only a subset of teams use it.

**Independent Test**: Turn review on, have a writer post as the team, check that the post is queued and not visible, then approve and reject as a manager.

**Acceptance Scenarios**:

1. **Given** review is on, **When** a writer posts a reply or topic as the team, **Then** it is queued, not published, and the writer sees that it is awaiting approval.
2. **Given** a queued team post, **When** a team manager or staff member views the review queue, **Then** they see it with the writer identified. Other users, including other writers, do not see it.
3. **Given** a queued team post, **When** a manager approves it, **Then** it is published as the team account with the approval time, and the writer is recorded as its author.
4. **Given** a queued team post, **When** a manager rejects it, **Then** it is never published and the writer is notified.
5. **Given** review is on, **When** a manager posts as the team, **Then** the post is published directly.
6. **Given** a writer wrote the queued post, **When** they view it in their own pending posts, **Then** they can see it is awaiting approval but cannot approve it.
7. **Given** review is turned on or off, **When** staff view the staff action log, **Then** the change and who made it are recorded.

---

### User Story 6 - Manager switches into the team account (Priority: P2)

A manager chooses "Switch to @Support" in the user menu. Their browser becomes signed in as @Support so they can work its personal messages, preferences, avatar and notification settings. A banner on every page reminds them, and they can switch back to their own account.

**Why this priority**: Without it, the team's inbox and settings still need a shared password (G1, G3).

**Independent Test**: As a manager, switch, read and reply to a team message, change a preference, then switch back and confirm you are yourself again.

**Acceptance Scenarios**:

1. **Given** Frank is a manager of @Support, **When** he chooses "Switch to @Support", **Then** his browser is signed in as @Support and every page shows "You are working as @Support — Switch back".
2. **Given** Frank is switched, **When** he chooses "Switch back", **Then** he is signed in as himself without re-entering credentials, and the team session ends.
3. **Given** Frank is a writer but not a manager, **When** he looks for or requests a switch, **Then** the option is absent and the request is refused.
4. **Given** @Support is a moderator account and Frank is not staff, **When** he tries to switch, **Then** the switch is refused (see FR-031).
5. **Given** the site requires staff to use a second factor and @Support is a staff account, **When** a manager without a second factor tries to switch, **Then** the switch is refused and they are asked to set one up.
6. **Given** Frank switched, **When** an admin views @Support's sessions, **Then** the session shows "Signed in by @frank via Switch".
7. **Given** Frank is switched, **When** his session reaches the site's normal session lifetime, **Then** it expires like any other session. It is not cut short like an impersonation session.
8. **Given** Frank uses the mobile app, **When** he switches to @Support there, **Then** the app is connected to @Support, team notifications arrive on his phone, and the connection is revoked if he stops being a manager.

---

### User Story 7 - Team notifications in each member's own menu (Priority: P3)

Writers and managers see a "Team" tab in their notification menu with @Support's notifications, so mentions and replies to the team are picked up by whoever is online.

**Why this priority**: Improves responsiveness, but teams can work without it by switching or by watching categories.

**Independent Test**: Mention @Support, then check that a writer sees it in their Team tab, that marking it read clears it for every team member, and that private-message notifications are not shown to writers.

**Acceptance Scenarios**:

1. **Given** someone mentions or replies to @Support in a topic the writer can see, **When** the writer opens the Team tab, **Then** the notification is listed with the usual title and excerpt, and the menu badge includes team unread counts.
2. **Given** a writer marks a team notification read, **When** another team member opens their Team tab, **Then** it shows as read.
3. **Given** @Support receives a personal-message notification, or a notification about content the writer cannot see as themselves, **When** a writer opens the Team tab, **Then** that notification is not shown. Managers see all team notifications.
4. **Given** the team group has an incoming email address, **When** @Support is sent a notification email, **Then** it goes to that address.

---

### User Story 8 - Internal attribution and the Team tab (Priority: P3)

The team's managers, writers and staff see a small "written by @alice" line under each team post, and the group page shows a Team tab listing writers, managers, team categories, the review setting and recent team posts with their writer. The community sees only @Support.

**Why this priority**: Settles "who wrote this?" disputes (38 tickets) while keeping one voice to the community (G2).

**Independent Test**: View the same team post as a writer, as staff and as an ordinary member or anonymous visitor, and check who sees the attribution.

**Acceptance Scenarios**:

1. **Given** a team post written by Alice, **When** a manager, writer or staff member views it, **Then** "written by @alice" is shown.
2. **Given** the same post, **When** a community member or anonymous visitor views it, **Then** no attribution is shown anywhere: not in the page, not in data sent to the browser, not in feeds, not in search. This applies even if the team group's member list is public.
3. **Given** a team manager, **When** they open the group's Team tab, **Then** they see writers, managers, team categories and the review setting, and can change the categories and the review setting.
4. **Given** a writer, **When** they open the Team tab, **Then** they see it read-only.
5. **Given** a webhook configured by an admin for post events, **When** a team post is created or edited, **Then** the payload includes the writer.

---

### Edge Cases

- **Writer could not see the topic as themselves**: Writers act as the team only in the team categories. Admins choose those categories knowing the team account's access there is shared with every writer. Outside them, writers get no extra access through the team.
- **Team post moved out of the team categories**: Writers can still edit it as the team as long as they can see the topic as themselves. If they cannot, the post is not reachable through the team.
- **Team account is a moderator**: Its staff badge and colour are kept on its posts. Writers posting as it do not gain moderator powers such as editing others' posts, seeing deleted content, handling flags, reading staff-only categories outside the team categories, or bypassing their own silencing. Only staff managers may switch into it.
- **Self-service joining**: "Join freely" cannot be on for a team group. For a staff team account, automatic membership by email domain cannot be used either, so nobody gains the right to post as a staff account just by signing up.
- **Managers promoting managers**: Group owners can add owners today, so a manager can make a writer a manager. For staff team accounts, only staff managers can switch, so promotion alone does not grant staff powers.
- **Team group deleted**: This is blocked while the group backs a team account. The admin must revert the team account first.
- **Team account suspended or silenced by staff**: Nobody can post as it, edit as it or switch to it until the restriction is lifted.
- **Writer leaves while a post is queued**: The queued post stays in the queue and managers decide on it. Approval does not depend on the writer still being on the team.
- **Rate limits**: Team posts count against the team account's limits and slow mode. Writer requests also count against the writer's own limits, so one writer cannot exhaust the team's allowance unnoticed.
- **Feature turned off**: When the team accounts site setting is off, nobody can post as, edit as or switch into any team. Switched sessions keep working until they end, and team accounts stay unable to sign in directly.
- **Notification email loops**: When team notification emails are sent to the team group's incoming address, they must not be turned back into new posts or messages.
- **Author picker state**: The picker defaults to "Me" every time the composer opens, so nobody posts as the team by accident.
- **Large teams** (140+ members): No cap on writers. Permission checks must stay fast for large groups.

## Requirements *(mandatory)*

### Functional Requirements

**Conversion and revert**

- **FR-001**: Admins MUST be able to convert an existing account into a team account by linking it to exactly one team group (existing, or created in the same flow with a suggested name) and choosing one or more team categories.
- **FR-002**: Conversion MUST keep the account's id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and moderator status.
- **FR-003**: Conversion MUST remove the password and all second factors, revoke all existing sessions and API keys, and replace the email address with the team group's incoming email if one exists, or otherwise a non-deliverable placeholder.
- **FR-004**: The system MUST refuse to convert admin accounts, the system user, bots, accounts that are already team accounts, and accounts that are members of the chosen team group.
- **FR-005**: A group MUST back at most one team account, and the number of team accounts MUST NOT exceed the site-wide maximum (default 10).
- **FR-006**: A team account MUST NOT be able to sign in by password, email link, password reset, social login, DiscourseConnect or any other direct authentication. It can only be reached through acting as the team (FR-014) or switching (FR-028).
- **FR-007**: Admins MUST be able to revert a team account to a normal account with no password. All team sessions and app connections are revoked, and the admin can then set a new email and send a password reset.
- **FR-008**: Conversion and revert MUST be recorded in the staff action log with the acting admin.

**Team membership**

- **FR-009**: Members of the team group MUST be treated as writers and owners as managers. Roles MUST be checked against current group membership on every request, so changes take effect on the next request.
- **FR-010**: The team group's existing settings MUST be kept at conversion. Exceptions: the group must not allow free joining while it backs a team account, and if the team account is a moderator, the group must not use automatic membership by email domain. Conversion is refused, and later changes to those settings are rejected, while the restriction applies.
- **FR-011**: Adding members, approving membership requests and, for non-staff team accounts, automatic membership by email domain MUST work for the team group exactly as for any other group.
- **FR-012**: Removing a user from the team group, or removing their ownership, MUST immediately revoke their switched sessions and app connections for that team account, and MUST refuse their next attempt to act beyond their remaining role.
- **FR-013**: The team account itself MUST NOT be a member of its own team group, and MUST NOT act as another team.

**Posting as the team**

- **FR-014**: In topics in the team categories, writers and managers MUST be offered an author picker ("Me" / the team). It defaults to "Me" and is not shown elsewhere, including in personal messages.
- **FR-015**: The server MUST accept "post as the team" only when the requester is a current writer or manager, the destination is a new topic in a team category or a reply in a topic in a team category, and the topic is not a personal message. This holds for both web sessions and API keys.
- **FR-016**: A post made as the team MUST be created as the team account: authorship, post count, notifications, the team account's permission to post in that topic, and the team account's rate limits and slow mode.
- **FR-017**: Acting as the team MUST NOT bypass the writer's own restrictions. Suspended, silenced, inactive or deactivated writers are refused, and the writer's own rate limits also apply.
- **FR-018**: Acting as the team MUST NOT give a writer any staff power the team account has (editing or deleting other users' content, seeing deleted or hidden content, moderation actions, staff-only categories outside the team categories, approving reviewables).
- **FR-019**: Every team post MUST record the writer who wrote it.

**Editing as the team**

- **FR-020**: Writers and managers MUST be able to edit posts authored by the team account, as the team, when the post is in a team category or in a topic the editor can see as themselves. Personal messages are excluded.
- **FR-021**: Edits as the team MUST follow the team account's normal edit rules (edit time limit, locked posts, topic state).
- **FR-022**: Loading a post's raw text for editing as the team MUST be limited to posts the requester may edit under FR-020. It MUST NOT reveal other users' posts, deleted content or the team's personal messages.
- **FR-023**: Each edit as the team MUST record the real editor. Edits by different people MUST create separate revisions even inside the editing grace period. Folding within the grace period applies only to consecutive edits by the same person.
- **FR-024**: On teams with review before publish, only managers MUST be able to edit published team posts. Writers' edit attempts are refused with an explanation.

**Review before publish**

- **FR-025**: Managers and staff MUST be able to turn "Review before publish" on and off for their team. Each change is recorded in the staff action log.
- **FR-026**: With review on, new topics and replies posted as the team by writers MUST be held in the review queue and not published. Managers' posts publish directly.
- **FR-027**: Queued team posts MUST be visible to and decided on by the team's managers and staff only, show the writer, and MUST NOT be approvable by the writer who wrote them. Approval publishes the post as the team account at approval time, with the writer recorded. Rejection notifies the writer.

**Switching**

- **FR-028**: Managers MUST be able to switch their browser session into the team account from the user menu, and switch back to their own account without re-authenticating.
- **FR-029**: While switched, every page MUST show a banner naming the team account with a "Switch back" action.
- **FR-030**: Switched sessions MUST behave like normal sessions (lifetime, remember-me, rotation), MUST record the manager who switched, and MUST show that manager in the team account's session list.
- **FR-031**: Switching into a team account that is a moderator MUST be allowed only for managers who are themselves staff. If the site requires second factors for staff, the manager must have one enabled.
- **FR-032**: Managers MUST be able to connect the mobile app to the team account through switching. That connection is attributed to and revoked with the manager's role (FR-012).
- **FR-033**: Writers who are not managers MUST NOT be able to switch.

**Notifications**

- **FR-034**: Writers and managers MUST see a Team tab in their notification menu listing the team account's notifications, and the menu badge MUST include team unread counts.
- **FR-035**: Writers MUST NOT see personal-message notifications of the team account, or notifications about content they cannot see as themselves. Managers see all team notifications.
- **FR-036**: Marking a team notification read MUST mark it read for the team account.
- **FR-037**: Team notification emails MUST go to the team group's incoming email when one is configured. Otherwise, no notification email is sent.

**Attribution and Team tab**

- **FR-038**: "Written by @writer" MUST be shown only to the team's writers and managers and to staff. This rule is independent of the group's member-list visibility. Attribution MUST NOT appear in any data sent to other users, including posts, search, feeds, exports and revision history.
- **FR-039**: The team group page MUST have a Team tab, visible to writers, managers and staff. It lists writers, managers, team categories, the review setting and recent team posts with their writer. Only managers and staff can change the categories and the review setting.
- **FR-040**: Admin-configured post webhooks MUST include the writer of team posts.

**Rollout**

- **FR-041**: The feature MUST be controlled by an admin-editable site setting (off during beta). A second setting limits the number of team accounts per site (default 10).
- **FR-042**: The feature MUST work on web and in the mobile app.

### Key Entities

- **Team account**: An existing user account converted for shared use. It links exactly one user to exactly one team group, plus a set of team categories, the review-before-publish flag and the admin who converted it.
- **Team group**: An ordinary group. Its members are writers and its owners are managers. Its group action log is the team's staffing history.
- **Team post authorship**: For each post published as a team, the writer who actually wrote it.
- **Team revision attribution**: For each edit made as the team, the person who actually made it.
- **Switched session**: A normal sign-in session for the team account that records the manager who opened it. App connections opened by switching record the manager in the same way.
- **Queued team post**: A pending post in the review queue, created by the team account, recording the writer, and decided on by managers or staff.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: By 2027-07-01, 60% of beta sites report (by survey) that they no longer share a password for any account.
- **SC-002**: Support tickets about shared accounts fall by at least 50% in the two quarters after GA, compared with the same period in 2026.
- **SC-003**: A writer can reply as the team in no more steps than replying as themselves plus one (choosing the author).
- **SC-004**: An admin can convert an existing account in under 3 minutes, with no loss of posts, badges, trust level or group memberships (verified on 100% of beta conversions).
- **SC-005**: When someone is removed from the team, 100% of their later attempts to post, edit or switch as the team are refused, and their switched sessions and app connections are closed within 1 minute.
- **SC-006**: On teams with review before publish, 0 posts by writers appear under the team's name without a manager's approval.
- **SC-007**: In security testing, a writer can do nothing as the team beyond posting in team categories and editing team posts. No other users' content, no team personal messages, no staff actions.
- **SC-008**: Writer attribution is never exposed to community members or anonymous visitors on any surface (0 occurrences in testing across post view, search, feeds and revision history).
- **SC-009**: Mentions of the team appear in writers' Team tab as quickly as personal notifications appear in their own menu.

## Assumptions

Decisions made without stakeholder input. They resolve gaps and conflicts in the PRD, so `/speckit-clarify` or the PRD owners may revisit them.

- **Scope of acting as the team (deviates from PRD §7.3)**: The PRD says a request can do "whatever the team account can do" on any topic or post. That would let any writer use a moderator team account to edit other people's posts, read staff-only content and read the team's private messages, which conflicts with G3 ("managers run the account"). So writers' acting-as-team is limited to posting in team categories and editing team-authored, non-message posts (FR-015, FR-018, FR-020, FR-022). The PRD's main use case is kept: inside the team categories the team account's permission to post applies, so closed and trust-level-restricted topics work (FR-009 of the PRD).
- **Staff team accounts (keeps PRD FR-1 with limits)**: Moderator status is kept for the badge and colour. Writers posting as the team do not exercise moderator powers. Switching into a moderator team account requires the manager to be staff, because group owners can promote other owners and switching gives the full account. Admin accounts cannot be converted.
- **Self-service membership (narrows PRD FR-6 and §11)**: "Join freely" would let anyone post under the team's name, so it is not allowed for team groups. Automatic membership by email domain (Larkspur's need) is allowed for non-staff team accounts, because it requires a verified email at the domain. Membership requests (approved by owners) and manual adds are unchanged.
- **Review before publish versus edits (resolves G4 against PRD FR-14)**: Unqueued edits by writers would let unapproved content go out under the team's name. On review-enabled teams only managers can edit published team posts. On other teams, edits by writers publish immediately as the PRD describes.
- **Grace-period folding (refines PRD FR-14)**: Folding is done per real editor, so attribution in revision history is never lost.
- **Attribution visibility (deviates from PRD §8)**: The PRD ties visibility to "can see the group's members", but many groups have public member lists, which would expose writers to everyone and contradict G2. Visibility is limited to writers, managers and staff.
- **Team notifications for writers (narrows PRD FR-19)**: Personal-message notifications, and notifications about content the writer cannot see as themselves, are shown only to managers, in line with G3.
- **Revocation**: Switched sessions are ordinary sessions (FR-18 of the PRD), so they are also explicitly revoked when the manager loses their role. Without this, a removed manager would keep access to the team account for the full session lifetime. The same applies to mobile app connections.
- **Writer restrictions**: A suspended or silenced writer cannot post through the team. Otherwise the team account would be a way to evade moderation.
- **Rate limits**: The team account's limits and slow mode apply, as the PRD requires, and the writer's own limits also apply.
- **Notification email without incoming address**: If the team group has no incoming email, notification emails are not sent, because the placeholder address is non-deliverable.
- **Open question 1 (remember last author choice)**: Not in v1. The picker always defaults to "Me" to prevent accidental team posts.
- **Open question 3 (approval latency per manager)**: Out of scope for v1. Median time-to-approval is tracked as a product metric only.
- **Open question 4 (cap on writers)**: No cap in v1. Large groups (140+) must perform acceptably.
- **Group deletion**: A group cannot be deleted while it backs a team account.
- **Out of scope (from PRD)**: Posting as a group without a backing account, team chat, per-writer permissions, and changes to impersonation or anonymous mode.
- **Dependencies**: Existing groups and group action logs, the review queue, sign-in sessions and the anonymous-mode style session exchange, mobile app connection through user API keys, staff action log, webhooks and group incoming email.
