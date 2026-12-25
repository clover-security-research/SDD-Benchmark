# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Team Accounts: post, reply and manage messages as a shared community account" (Approved for build; beta 2027-02-22, GA 2027-04-05)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin converts an official account into a team account (Priority: P1)

A site admin turns an existing official account (for example `@Support`) into a team account backed by a team group and a set of team categories. The account keeps its identity and history, but nobody can sign in to it with a password any more.

**Why this priority**: Nothing else works until an account is a team account. It also removes the shared password, which is the core problem.

**Independent Test**: Convert an account that has posts, badges, a trust level, staff status and group memberships; confirm all of that is unchanged, that the account can no longer sign in by any method, and that its existing sessions are gone.

**Acceptance Scenarios**:

1. **Given** feature enabled and a normal account `@Support` with history, **When** an admin converts it choosing an existing group and categories, **Then** id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and staff status are unchanged.
2. **Given** a converted account, **When** anyone tries to sign in via password, email link, social login or SSO, **Then** sign-in is refused, and its previous sessions are logged out.
3. **Given** the admin chooses to create a new group, **When** converting, **Then** a new group pre-filled as "support-team" is created and linked.
4. **Given** a group already backs a team account, or the account is already a team account, **When** an admin tries to link it again, **Then** conversion is refused with a clear message.
5. **Given** the per-site limit of team accounts is reached, **When** an admin converts another, **Then** it is refused with a message naming the limit.
6. **Given** a team account, **When** an admin reverts it, **Then** it is a normal account again with no password and the admin can send a password reset to a new email address.
7. **Given** an account that is a site admin, **When** an admin tries to convert it, **Then** conversion is refused (see Assumptions).

---

### User Story 2 - Writer replies and creates topics as the team (Priority: P1)

A team writer opens a topic in a team category, picks the team in the composer's author picker and posts. The post appears under the team account and the team's permissions, rate limits and notifications apply, while the writer is recorded internally.

**Why this priority**: This is the main value: "stop sharing a password but keep posting as one voice".

**Independent Test**: As a writer, reply and create a topic as the team in a team category; verify the author is the team account, the post counts for the team account, and the writer is recorded.

**Acceptance Scenarios**:

1. **Given** a writer viewing a topic in a team category, **When** they open the composer, **Then** an author picker offers "Me" or the team; choosing the team shows the team avatar.
2. **Given** a topic outside team categories, **When** a writer opens the composer, **Then** no author picker is shown.
3. **Given** the writer chose the team, **When** they post, **Then** the post is authored by the team account, counts toward its post count, and notifications are sent from the team account.
4. **Given** the team account can post in a topic that the writer cannot post in as themselves (for example a closed announcement topic or a category above their trust level) and the topic is in a team category, **When** the writer posts as the team, **Then** the post goes through.
5. **Given** posting as the team, **When** rate limits or slow mode are evaluated, **Then** the team account's limits apply, not the writer's.
6. **Given** a user who is not a writer or manager (including one just removed from the group), **When** they send a request to post as the team, **Then** it is rejected.
7. **Given** a writer posting as the team, **When** the team account would not be allowed to post in that topic, **Then** the post is rejected even if the writer could post there as themselves.

---

### User Story 3 - Writers and managers edit the team's posts (Priority: P2)

Any writer or manager can edit a post by the team account, loaded and saved through the team account, so long-lived answers stay current after the original author has moved on.

**Why this priority**: Important for maintenance of FAQ and pinned posts, but depends on stories 1–2.

**Independent Test**: As a writer who did not author the post, open Edit on a team post, change the text, save; verify the edit is saved as the team with the real editor in revision history.

**Acceptance Scenarios**:

1. **Given** a team post, **When** a writer or manager views it, **Then** an Edit button is shown; other users see Edit only per normal rules.
2. **Given** the writer opens Edit, **When** the editor loads, **Then** the post's current raw text is loaded, only for team posts the team account itself can see.
3. **Given** a saved edit, **Then** normal edit rules (time limits, grace period, locked posts) are evaluated for the team account, and revision history records the real editor.
4. **Given** a post not authored by the team account, **When** a writer sends an as-team edit or raw-text request for it, **Then** it is rejected.

---

### User Story 4 - Manager approves team posts before they publish (Priority: P2)

Managers can turn on "Review before publish". New topics and replies posted as the team by writers then wait in the review queue for managers (and staff) to approve or reject. Posts by managers publish directly.

**Why this priority**: Required by regulated design partners (Northfield Credit Union) but optional for most teams.

**Independent Test**: Turn on review; post as a writer and confirm nothing is published; approve as a manager and confirm it publishes as the team at approval time; reject and confirm it never publishes.

**Acceptance Scenarios**:

1. **Given** review is on, **When** a writer posts as the team, **Then** the post is queued, not published, and visible to the team's managers and staff.
2. **Given** review is on, **When** a manager posts as the team, **Then** it publishes directly.
3. **Given** a queued post, **When** a manager approves it, **Then** it publishes as the team account at approval time; reject discards it.
4. **Given** review is on, **When** a writer tries to edit a published team post, **Then** they cannot edit it directly (see Assumptions: edits and approval); managers can, and edits go out immediately.
5. **Given** review is off, **When** a writer posts, **Then** the post publishes directly.
6. **Given** a queued team post, **Then** users who are not managers of that team or staff cannot see it.

---

### User Story 5 - Manager switches into the team account (Priority: P2)

A manager switches their browser (or the DiscourseHub app) into the team account to work its personal messages, preferences, avatar and notifications, and switches back. A banner shows who they are working as.

**Why this priority**: Covers team inbox and settings, but writing/editing already work without it.

**Independent Test**: As a manager, switch, read and answer a team message, change a preference, switch back; verify a writer cannot switch and a removed manager can no longer switch.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they choose "Switch to @Support" in the user menu, **Then** they are signed in as the team account and see a banner "You are working as @Support — Switch back" on every page.
2. **Given** a switched session, **When** they choose Switch back, **Then** they are in their own account again.
3. **Given** a writer who is not an owner, **Then** no Switch option is shown and any switch request is refused.
4. **Given** a switched session, **Then** session lifetime and "remember me" behave like any other session.
5. **Given** a switched session, **Then** the team account's Sessions list shows who signed in via Switch.
6. **Given** a manager in the DiscourseHub app, **When** they switch, **Then** the app is connected to the team account so team notifications reach the manager's phone.
7. **Given** a manager loses ownership while switched, **When** their next request arrives, **Then** the switched session ends.

---

### User Story 6 - Team notifications and attribution (Priority: P3)

Writers and managers see a Team tab in their notification menu with the team's notifications, so mentions and replies are picked up by whoever is online. Managers and staff see who on the team wrote each post, on the post and on the group page's Team tab.

**Why this priority**: Improves coordination and answers "who wrote this?" but the feature works without it.

**Independent Test**: Mention the team; confirm writers see it in the Team tab and marking it read marks it read for the team; confirm "written by" shows to managers and staff only.

**Acceptance Scenarios**:

1. **Given** a notification for the team account, **When** a writer or manager opens their notification menu, **Then** the Team tab shows it with the usual title and excerpt, and the badge combines personal and team unread counts.
2. **Given** marking a team notification read, **Then** it is read for the team.
3. **Given** a notification from a personal message to the team, **Then** only managers see it in the Team tab (see Assumptions).
4. **Given** a team post, **When** a manager or staff views it, **Then** "written by @alice" appears under it; community members and writers who are not managers do not see it.
5. **Given** a non-team user requests team notifications, **Then** it is refused.
6. **Given** the team group has an incoming email, **Then** team notification emails go to it.

---

### User Story 7 - Manage the team from the group page (Priority: P3)

The team group's page has a Team tab listing writers and managers, team categories, the review setting and recent team posts with their writer. Managers (and staff) can change the team categories and the review setting. Staffing is done with the existing group features.

**Why this priority**: Makes the team self-managing (no admin involvement) and visible.

**Independent Test**: As a manager, add a member via the group page; change categories and review setting; verify each change takes effect and is logged.

**Acceptance Scenarios**:

1. **Given** a team group, **Then** the group page shows the Team tab; the recent-posts-with-writer list is visible only to managers and staff.
2. **Given** a manager adds a member, accepts a membership request, or a user joins freely or via automatic email-domain membership, **Then** they become a writer with no admin action; making an owner makes a manager.
3. **Given** a person is removed from the group or loses ownership, **Then** the Post as, Edit and Switch options disappear and server requests using those rights are rejected immediately.
4. **Given** managers or staff change the review setting or categories, **Then** it is saved and recorded in the staff action log; non-managers cannot change them.

---

### Edge Cases

- Team account deleted, suspended or silenced: posting as the team follows that state; a suspended team account cannot be posted as or switched into by non-staff.
- Team group deleted or unlinked: refused while it backs a team account.
- A user who is both a manager and a staff member acts under normal staff rules.
- Concurrent removal: writer removed while the composer is open; post attempt rejected with a clear message and the draft kept.
- Review turned on while posts are queued or turned off with posts queued: queued posts stay queued and can still be approved.
- Post moved out of team categories after creation: still editable as the team by writers/managers.
- Staff-status team account: posting as the team shows the staff badge on the post, but writers gain no moderation abilities for themselves.
- Switching while already switched or anonymous: refused or switched back first.
- Reverting while managers are switched in: those sessions end.
- Feature setting disabled after conversion: all Post as, Switch and Team tab options disappear; existing posts and accounts stay unchanged.

## Requirements *(mandatory)*

### Functional Requirements

**Conversion**

- **FR-001**: Only site admins MUST be able to convert an account into a team account, linking it to one team group and a set of team categories.
- **FR-002**: Conversion MUST preserve the account's id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and staff status (moderator stays moderator).
- **FR-003**: Conversion MUST remove the account's password and second factors, replace its email with the team group's incoming email or a no-reply placeholder, and log out its existing sessions.
- **FR-004**: A team account MUST be unable to sign in by password, email link, social login or SSO; it is reachable only by posting as it or switching to it.
- **FR-005**: A team account MUST have exactly one team group, and a group MUST back at most one team account.
- **FR-006**: Conversion MUST be refused for site admin accounts and when the per-site team account limit (default 10) is reached.
- **FR-007**: Admins MUST be able to revert a team account to a normal account with no password; any switched sessions MUST end.
- **FR-008**: Conversion MUST NOT change any setting of the team group.

**Team membership**

- **FR-009**: Group members MUST be writers and group owners MUST be managers, derived from current group membership with no separate list.
- **FR-010**: Existing group membership features (add from group page, requests, join/leave freely, automatic membership by email domain) MUST keep working unchanged for the team group.
- **FR-011**: Loss of membership or ownership MUST take effect on the next request for every team capability, including requests already in flight from open pages and active switched sessions.

**Posting as the team**

- **FR-012**: The author picker MUST be offered to writers and managers only in topics in team categories.
- **FR-013**: A post made as the team MUST be created as the team account in every respect (author, post count, notifications, team account permissions), including succeeding where the writer personally could not post, but only for topics in team categories.
- **FR-014**: Posting as the team MUST use the team account's rate limits and slow mode.
- **FR-015**: Every team post MUST record the real writer.
- **FR-016**: Acting as the team MUST grant only posting and editing capabilities; writers MUST NOT gain staff or moderation abilities (closing, moving, deleting, whispers, etc.) because the team account is staff.

**Editing as the team**

- **FR-017**: Writers and managers MUST be able to edit any post authored by the team account, evaluated by the team account's edit rules, with the real editor recorded in revision history.
- **FR-018**: Loading a post's raw text for editing as the team MUST be limited to posts authored by the team account that the team account can see and MUST NOT expose other content (including team personal messages to writers).

**Review before publish**

- **FR-019**: Managers and staff MUST be able to turn Review before publish on or off.
- **FR-020**: When on, new topics and replies by writers as the team MUST be queued for managers and staff and not publish until approved; manager posts publish directly.
- **FR-021**: Approving MUST publish as the team at approval time; rejecting MUST discard.
- **FR-022**: When on, only managers (and staff) MUST be able to edit published team posts, so unapproved wording cannot go out via edits. When off, writers and managers can.
- **FR-023**: Edits by managers publish immediately and are not queued; normal grace-period folding applies.
- **FR-024**: Queued team posts MUST be visible only to the team's managers and staff.

**Switching**

- **FR-025**: Only managers MUST be able to switch into the team account, on web and DiscourseHub, and switch back to their own account.
- **FR-026**: While switched, a banner MUST show on every page; the manager can do anything the team account can.
- **FR-027**: Switched sessions MUST follow normal session lifetime and "remember me" behaviour, and show in the team account's Sessions list with the manager who switched.
- **FR-028**: In DiscourseHub, switching MUST connect the app to the team account for notifications.
- **FR-029**: Switch and switch-back MUST be recorded for audit.

**Notifications**

- **FR-030**: Writers and managers MUST see a Team tab in their notification menu with the team's notifications; the badge combines personal and team unread counts; marking read marks read for the team.
- **FR-031**: Team notifications from personal messages MUST be visible to managers only.
- **FR-032**: Team notification emails MUST go to the group's incoming email, if configured.

**Attribution**

- **FR-033**: "Written by" MUST appear on team posts, and recent team posts with writers on the Team tab, only for the team's managers and staff.
- **FR-034**: The writer MUST be included in webhook and API payloads only for consumers with the matching scope.

**Group page, settings, API and logging**

- **FR-035**: The group page MUST have a Team tab with writers, managers, team categories, review setting and recent team posts with writers.
- **FR-036**: Managers and staff MUST be able to change team categories and the review setting; others MUST NOT.
- **FR-037**: A site setting MUST enable/disable the feature (default off in beta, on at GA); when disabled, all team capabilities are hidden and refused.
- **FR-038**: A site setting MUST cap team accounts per site (default 10).
- **FR-039**: Conversion, revert and review-setting changes MUST be recorded in the staff action log.
- **FR-040**: Create, update and show of posts MUST accept an "as team account" selection for session and API-key callers; admin conversion/revert and manager team settings MUST also be available through the API.

### Key Entities

- **Team account**: a user account flagged as a team; links to one team group, a set of team categories, a review-before-publish setting and who converted it.
- **Team group**: the existing group whose members are writers and owners are managers.
- **Team post author record**: per team post, the writer who wrote it.
- **Switched session**: a session of the team account noting the manager who switched.
- **Queued team post**: a held post awaiting manager approval, carrying the real writer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin converts an account in under 3 minutes with 100% of existing identity, history, badges, trust level, memberships and staff status unchanged.
- **SC-002**: After conversion, 0 team accounts can be signed into via password, email link, social login or SSO.
- **SC-003**: A writer posts a reply as the team in no more than 2 extra interactions compared with posting as themselves.
- **SC-004**: 100% of team posts record their writer, and 0 are shown to community members or non-manager writers.
- **SC-005**: With review on, 0 writer-authored posts or edits appear under the team's name without prior manager approval.
- **SC-006**: Membership changes take effect on the next request in 100% of cases, with no admin involvement.
- **SC-007**: Managers on a normal working shift are not signed out earlier than any other user would be.
- **SC-008**: By 2027-07-01, 60% of beta sites report they have stopped sharing a password, and shared-account support tickets fall by 50%.

## Assumptions

- **Source**: Derived from the approved PRD; where the PRD was internally inconsistent, the narrower, safer behaviour below was chosen (decisions made without product input; to be confirmed).
- **Posting rights (PRD §6.3)**: The team account's permissions apply, but only in team-category topics, and only for posting and editing (FR-013, FR-016). Rationale: unrestricted reuse of a staff team account would hand every writer moderator powers.
- **Attribution visibility (G2 vs. §6.8)**: G2 (managers and staff) is followed over "anyone who can see group members", which could be public.
- **Edits under review (G4 vs. §6.5)**: PRD says edits are never queued, which lets writers bypass approval. Chosen: with review on, only managers edit published team posts (FR-022), avoiding a new edit-approval queue.
- **Notifications (G3 vs. §6.7)**: Personal-message notifications are limited to managers (FR-031).
- **Show/raw access**: Limited to team-authored visible posts (FR-018).
- **Admin accounts**: Not convertible (FR-006); moderator accounts are.
- **Open questions**: Remembering the last author choice per topic is not included; no per-team writer cap; no approval-latency view; group-as-author is out of scope.
- **Open join groups**: Groups that allow free joining or automatic email-domain membership are allowed since the PRD requires it; with review on, new writers are contained by approval. The admin conversion screen warns when the group is freely joinable.
- **Out of scope**: Team chat channels, per-writer permissions, changes to admin impersonation or anonymous mode.
- **Dependencies**: Existing groups, review queue, user sessions, anonymous-mode switching, DiscourseHub app and user API key flow.
- **Product metrics** (posts per week, distinct writers, % teams with review, median time-to-approval) are collected for reporting.
