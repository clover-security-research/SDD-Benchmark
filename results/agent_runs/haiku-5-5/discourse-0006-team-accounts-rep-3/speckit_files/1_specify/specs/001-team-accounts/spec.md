# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts` (directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Team Accounts: post, reply and manage messages as a shared community account" (product requirements document, Status: Approved for build; beta 2027-02-22 behind flag; general availability 2027-04-05)

## User Scenarios & Testing *(mandatory)*

Terms used below:

- **Team account**: an existing community account (for example `@Support`) that a group of people act for.
- **Team group**: the group that backs one team account. Its **members** are **writers**; its **owners** are **managers**.
- **Team categories**: the categories in which writers post as the team.

### User Story 1 - Admin converts an existing account into a team account (Priority: P1)

A site admin turns an existing community account (such as `@Support` or a moderator account) into a team account and links it to a team group and a set of team categories. The account keeps its identity and history, so readers see no change except that it can no longer be signed into with a password.

**Why this priority**: Nothing else in this feature works until an account can be converted. It is also the migration path that lets existing shared accounts stop being shared (G5, G1).

**Independent Test**: Convert a test account that has posts, badges, a staff flag and group memberships. Verify that its identity, history, staff status and memberships are unchanged, that password sign-in no longer works, and that it is listed as a team account for the chosen group.

**Acceptance Scenarios**:

1. **Given** an admin viewing an account that is not a team account, **When** they choose to convert it and select a team group and team categories, **Then** the account becomes a team account linked to that group and those categories.
2. **Given** a converted account, **When** anyone tries to sign in to it by password, email link, social login or single sign-on, **Then** the sign-in is refused.
3. **Given** an account that is a moderator or other staff member, **When** it is converted, **Then** it keeps its staff status, badges, trust level, title, flair, avatar, name and existing posts.
4. **Given** an account with active sessions, **When** it is converted, **Then** all of its existing sessions are ended.
5. **Given** a group that already backs a team account, **When** an admin tries to convert another account to that group, **Then** the conversion is refused.
6. **Given** a site that has already reached the maximum number of team accounts, **When** an admin tries to convert another account, **Then** the conversion is refused with a message that names the limit.
7. **Given** a team account, **When** an admin reverts it, **Then** it becomes a normal account with no password, the admin must supply a new email address, and a password reset is sent to that address.

---

### User Story 2 - Writer replies to and starts topics as the team (Priority: P1)

A team writer signed in with their own account replies to, or starts, a topic in a team category and chooses the team as the author. The post appears under the team account, and the writer does not need the team's password or to leave their own session.

**Why this priority**: This is the core value of the feature: the reason teams share passwords today (G1, G2).

**Independent Test**: As a writer of a team, reply to a topic in a team category choosing the team as author. Verify the post shows the team as its author, the writer's own account is not shown as the author, and the writer remains signed in as themselves.

**Acceptance Scenarios**:

1. **Given** a writer of a team, **When** they open a topic in a team category and reply, **Then** the author picker offers both "Me" and the team, and the picker is shown with the team's avatar when the team is chosen.
2. **Given** a writer has chosen the team as author, **When** they submit the reply, **Then** the post is published under the team account and readers see the team as its author.
3. **Given** a topic in a team category that the writer's own trust level could not reply to, **When** the writer replies as the team, **Then** the reply is published, because the team account has permission to post there.
4. **Given** a team account that is in a closed topic or a restricted category, **When** a writer replies as the team, **Then** the reply follows the team account's permissions, not the writer's.
5. **Given** a team post, **When** it is published, **Then** it counts toward the team account's post count and notifications about it are sent to the team account.
6. **Given** a team post is made, **When** the team's rate limits or slow-mode limits apply, **Then** those limits are those of the team account, not the writer's.
7. **Given** a person who is not a writer or manager of the team, **When** they try to post as the team (including by sending the team's identifier directly), **Then** the post is refused.
8. **Given** a writer who has been removed from the team while composing, **When** they submit as the team, **Then** the submission is refused and the text they typed is not lost.

---

### User Story 3 - Team members edit team posts (Priority: P2)

Any writer or manager of a team can edit any post published under the team account, so long-lived answers and pinned FAQ posts stay up to date after the original author has moved on.

**Why this priority**: Keeping team answers current is a common need for support teams, but the team can still post without it (G3).

**Independent Test**: Publish a team post as writer A. Sign in as writer B of the same team, edit the post and save. Verify the edit is saved as the team account and that the post history records writer B as the editor.

**Acceptance Scenarios**:

1. **Given** a team post by one writer, **When** another writer or a manager of the same team opens it, **Then** an Edit control is shown to them.
2. **Given** a writer opens the Edit control, **When** the editor loads, **Then** it shows the post's current text as stored, not a rendered or summarised version.
3. **Given** a writer saves an edit, **When** the save completes, **Then** the post is updated under the team account and the post history records the writer as the person who made the change.
4. **Given** a team post whose edit window has closed for the team account, **When** a writer tries to edit it, **Then** the edit is refused with the same rule that applies to the team account.
5. **Given** a team post that is locked, **When** a writer tries to edit it, **Then** the edit is refused.
6. **Given** a team post in a category that is no longer a team category, **When** a writer edits it, **Then** the edit still works, because edit permission follows the post's team, not the current category.

---

### User Story 4 - Manager switches the browser into the team account (Priority: P2)

A team manager switches their browser to the team account to read and answer the team's personal messages, change its preferences, avatar and notification settings, and then switches back to their own account.

**Why this priority**: Managers need to run the team's inbox and settings. It replaces the admin impersonation workaround and the shared-password practice (G3).

**Independent Test**: As a manager, switch to the team account, verify the banner and the team's identity, read a team personal message and reply to it, then switch back and verify the browser is signed in as the manager again.

**Acceptance Scenarios**:

1. **Given** a manager of a team, **When** they open the user menu, **Then** a "Switch to [team]" option is shown.
2. **Given** a writer who is not a manager, **When** they open the user menu, **Then** no switch option is shown for the team.
3. **Given** a manager has switched, **When** they view any page, **Then** a banner states that they are working as the team and offers a way to switch back.
4. **Given** a manager has switched, **When** they read and answer the team's personal messages, change its preferences or avatar, or connect the team's mobile app, **Then** each action is recorded against the team account.
5. **Given** a manager has switched, **When** they switch back, **Then** their browser is signed in as themselves again.
6. **Given** a manager has switched, **When** the team's Sessions list is viewed, **Then** the switched session shows that it was started by that manager through switching.
7. **Given** a manager has switched and is on a long shift, **When** the session reaches the same lifetime and "remember me" rules that apply to any other session, **Then** the session is governed by those same rules.
8. **Given** a manager is removed as an owner of the team while switched, **When** their next request is made, **Then** the switched session stops working and they are returned to their own account.

---

### User Story 5 - Team posts wait for manager approval when review is on (Priority: P2)

Managers can turn on "Review before publish" for a team. When it is on, new topics and replies that writers post as the team wait in a review queue. Managers and staff approve or reject them. Edits to published team posts are not queued.

**Why this priority**: Regulated brands need a guarantee that nothing goes out under their name without approval (G4). This is important to the beta partner Northfield Credit Union, but not needed by every team.

**Independent Test**: Turn on review for a team. As a writer, post a reply as the team. Verify it does not appear publicly, appears in the managers' review queue, and publishes under the team account only after a manager approves it.

**Acceptance Scenarios**:

1. **Given** review before publish is on, **When** a writer posts a new topic or reply as the team, **Then** the post is held in the review queue and is not visible to readers.
2. **Given** review before publish is on, **When** a manager posts as the team, **Then** the post publishes immediately.
3. **Given** a queued team post, **When** a manager approves it, **Then** it is published under the team account at the time of approval.
4. **Given** a queued team post, **When** a manager rejects it, **Then** it is never published and the writer who submitted it is told it was rejected.
5. **Given** a queued team post, **When** two managers act on it at about the same time, **Then** only the first decision takes effect and the second manager is told it has already been handled.
6. **Given** review before publish is on, **When** a writer edits a published team post, **Then** the edit is saved immediately and is not held for review.
7. **Given** review before publish is on and an edit is made within the site's editing grace period, **When** it is saved, **Then** it is folded into the existing post without creating a new revision, as for any other edit.
8. **Given** review before publish is on, **When** the team has no owners other than the writer, **Then** staff can still approve queued posts.
9. **Given** a manager turns review off, **When** posts already in the queue exist, **Then** they remain in the queue until they are approved or rejected.

---

### User Story 6 - Writers and managers see team notifications in their own menu (Priority: P3)

Writers and managers see a "Team" tab in their notification menu that lists the team account's notifications, so mentions and replies to the team are noticed by whoever is online. Marking one read marks it read for the team.

**Why this priority**: It makes the team's activity visible without switching, but team posts and the personal-message inbox work without it (G3).

**Independent Test**: As a writer, have a reader reply to a team post. Verify the reply appears in the writer's Team tab with its title and excerpt, the unread count changes, and marking it read clears it for other members.

**Acceptance Scenarios**:

1. **Given** a writer or manager of a team, **When** they open the notification menu, **Then** a Team tab shows the team account's notifications with the usual title and excerpt.
2. **Given** an unread team notification, **When** any writer or manager marks it read, **Then** it is marked read for everyone on the team.
3. **Given** the notification menu badge, **When** team notifications are unread, **Then** the badge includes their count alongside the person's own unread notifications.
4. **Given** a team account notification, **When** an email is sent for it, **Then** the email goes to the team group's incoming email address if one is configured, and is not sent to individual writers.
5. **Given** a person who is not a writer or manager, **When** they request the team's notifications, **Then** they receive nothing for that team.

---

### User Story 7 - Team roster and attribution (Priority: P3)

Each team post records which writer wrote it. Staff and team managers can see "written by" against team posts, and the team group's page lists the team's writers, managers, categories, the review setting and recent team posts with their writers.

**Why this priority**: Internal attribution answers "who wrote this?" disputes, but readers do not need it (G2).

**Independent Test**: Publish team posts as two different writers. Verify that a manager sees "written by" against each, that an ordinary community member does not, and that the team's page lists both posts with their writers.

**Acceptance Scenarios**:

1. **Given** a team post, **When** a team manager or staff member views it, **Then** a "written by" line naming the writer who published it is shown under the post.
2. **Given** a team post, **When** a community member who is neither a manager nor staff views it, **Then** no "written by" line is shown.
3. **Given** a team post that was edited by a different writer, **When** the post history is viewed by a manager or staff, **Then** each revision shows the writer who made it.
4. **Given** the team group's page, **When** a manager or staff member views the Team tab, **Then** it lists writers, managers, team categories, the review setting and recent team posts with their writers.
5. **Given** a person who can see the team group's member list but is neither a manager nor staff, **When** they view the Team tab, **Then** the recent team posts are shown without the writer names.

---

### User Story 8 - Joining and leaving the team through group membership (Priority: P2)

Adding someone to the team group, or making them an owner, is how they join the team. Removing them removes them from it. Every membership feature the group already has keeps working for the team group.

**Why this priority**: Without this, staffing changes need an admin, which contradicts G6. The team group's existing membership features are what onboarding relies on today.

**Independent Test**: Add a new person to the team group. Verify they are a writer immediately after the next page load and can post as the team. Remove them and verify the team options disappear on their next page load.

**Acceptance Scenarios**:

1. **Given** a team group, **When** a manager adds a person as a member, **Then** that person becomes a writer of the team.
2. **Given** a team group, **When** a manager makes a member an owner, **Then** that person becomes a manager of the team.
3. **Given** a team group with membership requests enabled, **When** a person's request is approved, **Then** they become a writer.
4. **Given** a team group that allows people to join or leave freely, **When** a person joins, **Then** they become a writer.
5. **Given** a team group with automatic membership by email domain, **When** a new person signs up with a matching domain, **Then** they become a writer without any manager action.
6. **Given** a writer or manager is removed from the group, **When** their next page load occurs, **Then** the post-as-team, edit-as-team and switch options are no longer shown to them.
7. **Given** a team's owner is removed as an owner, **When** they next act for the team, **Then** their manager rights are withdrawn while any writer rights they still hold as a member are kept.

---

### Edge Cases

- A person is both a member and an owner of the team: they are a manager, and their posts publish directly even when review is on.
- A team loses its last owner: managers' actions (switching, review settings, approvals) become unavailable; staff can still approve queued posts and manage the team's settings, and the team's posts remain readable.
- A team's account is suspended or silenced by staff: team posts and switching are refused; the team's existing published posts remain as they are.
- A team post is made in a category that is later removed from the team's categories: the post remains and can still be edited by team members.
- The team account is the author of a topic it started: the topic's author shows as the team; the writer who created it is recorded for attribution only.
- A writer is removed from the team after a team post is queued: the queued post remains in the review queue and is handled by managers and staff as normal; it is not published unless approved.
- A converted team account is also reached through its old password-reset or social link: those paths are refused with the same message as any sign-in attempt.
- A team account is reverted while its team has queued posts: the queued posts are rejected and their writers are told.
- An admin tries to convert an account that already has posts in categories the team will use: those posts are kept, and the team account's identity on them is unchanged.
- A manager switches to the team and tries to switch to another team at the same time: one switched session is active at a time per browser; switching to another team first returns to the manager's own account.

## Requirements *(mandatory)*

### Functional Requirements

**Conversion and identity**

- **FR-001**: Admins MUST be able to convert an existing account into a team account, choosing one team group and a set of team categories.
- **FR-002**: Conversion MUST keep the account's identifier, username, name, avatar, title, flair, badges, trust level, group memberships, existing posts and staff status.
- **FR-003**: Conversion MUST remove the account's password and second factors, replace its email address with the team group's incoming email address or a no-reply placeholder, and end its existing sessions.
- **FR-004**: A team account MUST NOT be able to sign in by password, email link, social login or single sign-on. It MUST only be used by posting as it or by switching to it.
- **FR-005**: A team account MUST be linked to exactly one team group, and a team group MUST back at most one team account.
- **FR-006**: Admins MUST be able to revert a team account to a normal account. Reverting MUST remove its password, require a new email address, and send a password reset to that address.
- **FR-007**: Admins MUST be able to choose, when converting, whether to create a new team group pre-named "support-team" or use an existing group.
- **FR-008**: The number of team accounts on a site MUST be capped by a site setting (default 10); conversions beyond the cap MUST be refused.

**Membership and roles**

- **FR-009**: Members of the team group MUST be writers; owners of the team group MUST be managers. No separate team roster MUST exist.
- **FR-010**: All existing membership features of the team group MUST keep working for it: adding members from the group page, membership requests, free joining and leaving, and automatic membership by email domain.
- **FR-011**: Removing a person from the team group, or removing their ownership, MUST remove their writer or manager rights on their next request.
- **FR-012**: A person who is not a writer or manager MUST NOT be able to post as, edit as, or switch to the team, including when they supply the team's identifier directly.

**Posting as the team**

- **FR-013**: In topics in team categories, the reply and new-topic forms MUST let writers and managers choose the team as author, alongside "Me". The author choice MUST NOT be offered outside team categories.
- **FR-014**: When a writer chooses the team as author, the post MUST be created as the team account in every respect: it counts toward the team account's post count, notifications for it go to the team account, and the team account's permissions decide whether it is allowed.
- **FR-015**: Posting as the team MUST use the team account's rate limits and slow-mode settings, not the writer's.
- **FR-016**: The team MUST be able to publish in a topic or category that the writer could not post in as themselves, provided the team account is allowed to post there.
- **FR-017**: The writer's own account MUST remain signed in throughout; posting as the team MUST NOT require the team's password or a switch.
- **FR-018**: The writer who wrote each team post MUST be recorded, for attribution only.

**Editing as the team**

- **FR-019**: Writers and managers MUST be able to edit any post published under the team account, including posts that were written by other people.
- **FR-020**: Edits as the team MUST follow the edit time limit, grace period and locked-post rules that apply to the team account.
- **FR-021**: The edit form MUST load the post's current stored text.
- **FR-022**: Each edit MUST be recorded in the post history against the writer who made it.
- **FR-023**: Edit permission MUST follow the post's team, so that a post that is no longer in a team category can still be edited by its team.

**Review before publish**

- **FR-024**: Managers MUST be able to turn "Review before publish" on or off for their team.
- **FR-025**: While review is on, new topics and replies posted as the team by writers MUST be held in a review queue and MUST NOT be visible to readers until approved.
- **FR-026**: Posts made as the team by managers MUST publish immediately, even when review is on.
- **FR-027**: Managers and staff MUST be able to approve or reject queued team posts. Approval MUST publish the post under the team account at the time of approval.
- **FR-028**: A writer whose queued post is rejected MUST be notified of the rejection.
- **FR-029**: When two people act on the same queued post, only the first decision MUST take effect; the second MUST be told it was already handled.
- **FR-030**: Edits to already-published team posts MUST NOT be held for review. Edits within the site's editing grace period MUST be folded into the existing post without a new revision, as for any other post.
- **FR-031**: Turning review off MUST NOT remove or publish posts already in the queue.

**Switching**

- **FR-032**: Only managers MUST be able to switch to the team account, from the user menu on web and from the mobile app.
- **FR-033**: While switched, a manager MUST be able to do anything the team account can do: read and reply to its personal messages, change its preferences, avatar and notification settings, and connect the mobile app to the team account.
- **FR-034**: A switched browser MUST show a persistent banner naming the team and offering to switch back. Switching back MUST return the browser to the manager's own account.
- **FR-035**: A switched session MUST follow the same lifetime, "remember me" and session-limit rules as any other session on the site.
- **FR-036**: The team's list of sessions MUST show that a session was started by a named manager through switching.
- **FR-037**: A switched session MUST stop working on the manager's next request after they are no longer a manager of the team, and the browser MUST return to their own account.

**Notifications**

- **FR-038**: Writers and managers MUST see a Team tab in their notification menu listing the team account's notifications, with the usual title and excerpt.
- **FR-039**: Marking a team notification as read MUST mark it read for the team.
- **FR-040**: The notification menu badge MUST include unread team notifications alongside the person's own.
- **FR-041**: Team notification emails MUST go to the team group's incoming email address when one is configured, and MUST NOT be sent to individual writers.

**Attribution and visibility**

- **FR-042**: Team posts MUST show a "written by" line naming the writer to team managers and staff only, not to community members.
- **FR-043**: Post history for team posts MUST show the writer of each revision to team managers and staff.
- **FR-044**: The team group's page MUST have a Team tab listing writers, managers, team categories, the review setting and recent team posts. Writer names on those posts MUST be shown to the same people as in FR-042.

**Rollout and audit**

- **FR-045**: The feature MUST be controlled by an admin-editable site setting that is off during the beta and on at general availability.
- **FR-046**: Conversion, reversion and changes to the review setting MUST be recorded in the staff action log.
- **FR-047**: Changes to team membership MUST appear in the team group's existing action log.

### Key Entities

- **Team account**: a community account converted for shared use. Attributes: its identity (unchanged from before conversion), the linked team group, the team categories, the review-before-publish setting, who converted it and when.
- **Team group**: the existing group that backs one team account. Its members are writers, its owners are managers.
- **Team post attribution**: the link between a post published as the team and the writer who wrote it. Exists for each team post.
- **Queued team post**: a new topic or reply held for review, awaiting a manager's or staff member's decision. Records the writer who submitted it.
- **Switched session**: a browser session of the team account started by a named manager; it records who started it and follows the normal session rules.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A site admin can convert an existing account into a team account in under 3 minutes, without developer help.
- **SC-002**: 100% of team posts record the writer who published them, and 100% of published team posts show the team as author to community members.
- **SC-003**: No queued team post is visible to readers before a manager or staff member approves it, in every test run of the review workflow.
- **SC-004**: A writer can publish a reply as the team in under 30 seconds from opening the reply form, without leaving their own signed-in session.
- **SC-005**: A new team member can post as the team within one page load of being added to the team group, with no admin action.
- **SC-006**: A removed writer or manager loses team actions on their next page load, with no stale access beyond that.
- **SC-007**: By 2027-07-01, 60% of beta sites report they have stopped sharing a password for at least one account (survey).
- **SC-008**: Shared-account support tickets fall by half compared with the 186 logged in 2026, measured over the first two quarters after general availability.
- **SC-009**: Converted accounts keep 100% of their pre-conversion identity attributes (name, avatar, badges, staff status, trust level, group memberships, post count) in the acceptance review of each beta conversion.

## Assumptions

Each item below was a decision made without a human to ask. Items marked **Conflict** resolve a contradiction in the source PRD and should be confirmed by the product manager before general availability.

- **A-01 — Attribution visibility (Conflict)**: PRD §10 says "written by" is visible to anyone who can see the team group's members, while Goal G2 says it is visible to managers and staff only. This spec follows G2 (managers and staff only, FR-042 to FR-044), because it is the stricter reading and protects writer identity.
- **A-02 — Edits on review-enabled teams (Conflict)**: Goal G4 says nothing goes out under a team's name unless a manager approved it, but FR-14 of the PRD exempts edits from review. This spec keeps the approved PRD behaviour (FR-030) and notes the tension for regulated teams such as Northfield Credit Union. If the product manager decides edits must also be reviewed on those teams, FR-030 changes and no other requirement does.
- **A-03 — Author picker memory**: Open question 1 is resolved as "yes": the picker remembers the writer's last author choice per topic. It is a usability detail and does not change any permission.
- **A-04 — Approval latency per manager**: Open question 3 is out of scope for this release; the Team tab does not show approval latency per manager.
- **A-05 — Writer cap per team**: Open question 4 is resolved as "no per-team writer cap" for this release. The site-wide team cap (FR-008) is the only limit; very large groups such as the 140-person Ridgeline moderator group are supported by the normal group member list.
- **A-06 — Group as author**: Out of scope, as stated in the PRD's non-goals. Open question 2 is deferred until after general availability.
- **A-07 — Team chat**: Out of scope; chat support is planned for a later release.
- **A-08 — Staff-only approval fallback**: When a team has no owners other than writers, staff approve queued posts (edge case above); the team is flagged to admins as having no managers.
- **A-09 — Rejection notice**: Writers of rejected queued posts receive a notification in their own account; no email is required by default.
- **A-10 — Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no project principles or governance gates were applied.
- **A-11 — Repository conventions**: Discourse's own conventions (ACL/permission patterns, service objects, site settings, BEM styling, translation rules) are left to the planning and implementation steps. This spec describes behaviour only.
- **A-12 — Beta scope**: Beta runs behind the feature setting with the four design partners named in the PRD. Behaviour at general availability is the same as in beta.
- **A-13 — Existing features unchanged**: Admin impersonation, anonymous mode, group settings, and the post history display are unchanged except where the requirements above say otherwise.
- **A-14 — Rate limits**: The team account's own rate limits apply to all team posts, as the PRD states; no new limit values are introduced by this spec.
- **A-15 — Revert email**: On reversion the admin supplies a new email address; the spec does not require verifying that address beyond normal account rules.
