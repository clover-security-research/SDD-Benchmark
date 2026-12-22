# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Team Accounts: post, reply and manage messages as a shared community account. An existing account (e.g. @Support) is converted into a team account backed by a team group; group members (writers) post and edit as the team from their own logins, group owners (managers) can also switch into the account, teams can require review before publish, and readers see the team while the team sees who wrote each post."

## Overview

Communities run official accounts (`@Support`, `@ModTeam`, `@Announcements`) that many people post from. Today they share one password and one second factor, or rely on admin impersonation. Team Accounts lets a site admin turn an existing account into a **team account** linked to a **team group**. Group members are **writers** (post and edit as the team in the team's categories); group owners are **managers** (everything a writer can do, plus switching into the account to work its messages, preferences and notifications, and running the team). Readers see only the team; the team and staff can see who wrote each post.

The PRD is approved for build, but a few of its requirements, read literally, would let people gain powers or see data the PRD's own goals say they should not have. This spec settles those cases on the side of the goals (G1 no shared passwords, G2 one voice with internal-only attribution, G3 writers write / managers run the account, G4 approved means approved). Each place where the spec narrows or departs from the PRD text is listed under **Decisions that refine the PRD** in the Assumptions section, so product and engineering can review them.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Writer posts as the team (Priority: P1)

A support agent who is a member of the `support-team` group opens a topic in the *Help* category, picks **@Support** in the composer's author picker, and posts a reply. The community sees the reply from @Support. The agent never needed the @Support password.

**Why this priority**: This is the core value: it removes the main reason sites share passwords (52 "post as a group" tickets, 41% of Business/Enterprise sites sharing a password).

**Independent Test**: Convert an account, add a user to the team group, have that user reply as the team in a team category, and check that the post is authored by the team account and counts toward its post count.

**Acceptance Scenarios**:

1. **Given** Alice is a writer of @Support and the topic is in a team category, **When** she opens the composer, **Then** an author picker offers "Me" and "@Support", and picking @Support shows the team avatar in the composer header.
2. **Given** Alice picks @Support and submits a reply, **When** the post is created, **Then** it shows @Support as author, counts toward @Support's post count, and notifications it triggers come from @Support.
3. **Given** a closed topic in a team category that @Support is allowed to reply to and Alice is not, **When** Alice replies as @Support, **Then** the reply is accepted.
4. **Given** a topic outside the team categories, **When** Alice opens the composer, **Then** no author picker is shown, and a request to post there as @Support is refused.
5. **Given** Alice composes a new private message, or replies in a personal message the team account takes part in, **When** she tries to post as @Support, **Then** the picker is not offered and the request is refused (personal messages are a manager-only, switched activity).
6. **Given** Alice is suspended or silenced, **When** she tries to post as @Support, **Then** the request is refused.
7. **Given** Alice was removed from the team group, **When** she loads any page, **Then** the author picker no longer offers @Support, and a request already in flight to post as @Support is refused.

---

### User Story 2 - Admin converts an existing account into a team account (Priority: P1)

An admin opens @Support in the admin user page, chooses **Convert to team account**, selects or creates the team group and selects the team categories. The account keeps its identity and history, and nobody can sign in to it directly any more.

**Why this priority**: No other story works without a converted account; this is also where the "no shared password" goal is enforced.

**Independent Test**: Convert an account that has posts, badges, a title and group memberships; check that everything is kept, that its password, second factors and sessions are gone, and that every sign-in method is refused.

**Acceptance Scenarios**:

1. **Given** a regular account with posts, badges, title, flair, trust level and group memberships, **When** an admin converts it, **Then** id, username, name, avatar, title, flair, badges, trust level, group memberships and post history are unchanged.
2. **Given** a converted account, **When** anyone tries to sign in to it by password, email link, social login, DiscourseConnect, or password reset, **Then** sign-in is refused, and all of its pre-existing sessions and API keys have been revoked.
3. **Given** the admin picks "create a new group", **When** the form opens, **Then** the group name is pre-filled from the account name (e.g. "support-team").
4. **Given** a group that already backs a team account, or an account that is already a team account, **When** an admin tries to convert with it, **Then** conversion is refused with an explanation.
5. **Given** an account that is an admin, **When** an admin tries to convert it, **Then** conversion is refused (admin accounts cannot be team accounts).
6. **Given** the site already has the maximum number of team accounts, **When** an admin tries to convert another, **Then** conversion is refused with the limit shown.
7. **Given** a team group that lets anyone join freely, **When** an admin tries to convert with it, **Then** conversion is refused until free joining is turned off.
8. **Given** a team account, **When** an admin reverts it, **Then** it becomes a normal account with no password, all team links, switched sessions and switch-created app keys are removed, and the admin is prompted to set a new email address and send a password reset.
9. **Given** any conversion or revert, **When** it completes, **Then** it appears in the staff action log with the acting admin, the account and the group.

---

### User Story 3 - Writer edits a team post (Priority: P1)

A writer updates a pinned FAQ answer that @Support posted two years ago by someone who has since left the team.

**Why this priority**: Keeping long-lived team answers up to date is a primary reason teams share accounts today.

**Independent Test**: As a writer, open an existing @Support post, edit it as the team, and check the change is saved under the team, with the writer recorded in the internal revision history.

**Acceptance Scenarios**:

1. **Given** Alice is a writer and a post by @Support is in a topic she can see, **When** she views it, **Then** an Edit button is shown, and the composer loads the post's current text.
2. **Given** Alice saves the edit, **When** the revision is recorded, **Then** readers see the post as edited by @Support, and team members and staff can see that Alice made the revision.
3. **Given** the post is locked, or the team account's edit time limit for it has passed, **When** Alice tries to edit it as the team, **Then** the edit is refused, the same as it would be for the team account itself.
4. **Given** a post not written by the team account (including a post by another user that @Support could edit because it is staff), **When** Alice requests to load or edit it as the team, **Then** the request is refused.
5. **Given** a @Support post inside a personal message, a deleted post, or a whisper, **When** Alice requests it as the team, **Then** the request is refused and no content is returned.
6. **Given** a @Support post that has been moved out of the team categories into a category Alice can see, **When** she edits it as the team, **Then** the edit is allowed.

---

### User Story 4 - Review before publish (Priority: P2)

A regulated credit union turns on **Review before publish**. Writers' posts as @Northfield wait in the review queue until a manager approves them.

**Why this priority**: A design partner needs it; it is required for regulated brands but not for most teams.

**Independent Test**: Turn on review, post and edit as a writer, and check nothing appears publicly until a manager approves; then post as a manager and check it publishes directly.

**Acceptance Scenarios**:

1. **Given** review is on, **When** a writer creates a topic or reply as the team, **Then** it is queued for review, is not visible to the community, and the writer is told it is awaiting approval.
2. **Given** a queued team post, **When** a manager of that team opens the review queue, **Then** they see the queued post with its writer, and can approve, edit-then-approve, or reject it; they do not see other items in the site's review queue unless they are staff.
3. **Given** a manager approves, **Then** the post is published as the team account at approval time, and the writer is recorded as its author internally.
4. **Given** review is on and a writer edits an already published team post, **When** the edit is submitted, **Then** the edit is held for manager approval and the published post is unchanged until approval (no grace-period folding bypasses this).
5. **Given** review is on, **When** a manager posts or edits as the team, **Then** it publishes directly.
6. **Given** a writer's queued post, **When** the writer is removed from the team before approval, **Then** the post stays in the queue and a manager can still approve or reject it.
7. **Given** a manager or staff member changes the review setting, **Then** the change is recorded in the staff action log.

---

### User Story 5 - Manager switches to the team account (Priority: P2)

A manager clicks **Switch to @Support** in the user menu, answers the team's personal messages and updates its notification preferences, then switches back.

**Why this priority**: Needed for the team's inbox and settings, but only managers use it and posting covers most daily work.

**Independent Test**: As a manager, switch, read and answer a team personal message, change a preference, switch back; check the team account's session list shows who switched in.

**Acceptance Scenarios**:

1. **Given** Bob is a manager, **When** he opens the user menu, **Then** "Switch to @Support" is shown; writers and other users do not see it, and a direct request from them is refused.
2. **Given** Bob switches, **Then** his browser is signed in as @Support, a banner "You are working as @Support — Switch back" is visible on every page, and the team account's session list shows "Signed in by @bob via Switch".
3. **Given** Bob is switched, **When** he reads and replies to the team's personal messages or changes its avatar, profile, or notification preferences, **Then** the changes are saved for @Support.
4. **Given** Bob is switched, **When** he tries to change the team account's email, password, second factors, passkeys, linked social logins, or create API keys, **Then** those options are not available (they are admin-only for team accounts).
5. **Given** Bob switches back, **Then** he is signed in as himself without re-entering credentials.
6. **Given** Bob loses ownership of the team group (or the team account is reverted), **When** the change is saved, **Then** every session and app key he created by switching to @Support is revoked immediately.
7. **Given** Bob uses the mobile app, **When** he switches, **Then** the app is connected to @Support through the normal app authorization flow, and team notifications reach his phone; the key is tied to Bob and revoked as in scenario 6.
8. **Given** @Support has staff status and Bob is not staff, **Then** Bob is not offered Switch, and a direct request is refused (see FR-022).
9. **Given** a switched session, **Then** it follows the site's normal session lifetime and "remember me" rules, not the impersonation time limit.

---

### User Story 6 - Team notifications in the writer's own menu (Priority: P2)

Writers and managers see a **Team** tab in their own notification menu showing @Support's notifications, so whoever is online picks up a mention.

**Why this priority**: Makes the team responsive without switching, but posting works without it.

**Independent Test**: Mention @Support in a public topic and check a writer sees it in the Team tab, marks it read, and it is read for the whole team.

**Acceptance Scenarios**:

1. **Given** @Support is mentioned or replied to in a public topic, **When** a writer opens the Team tab, **Then** the notification appears with the usual title and excerpt.
2. **Given** a writer marks a team notification read, **Then** it is read for every team member and for the team account.
3. **Given** @Support receives a notification about a personal message, or a staff-only notification (e.g. review queue, flags, moderator messages), **Then** writers do not see it in the Team tab; managers do.
4. **Given** a notification about a topic the writer cannot see themselves, **Then** the writer does not see it.
5. **Given** a user who is not on the team requests the team's notifications, **Then** the request is refused.
6. **Given** unread team notifications, **Then** the menu badge counts both personal and team unread items, and the Team tab shows its own count.

---

### User Story 7 - Internal attribution and the Team tab (Priority: P3)

Team posts show "written by @alice" to the team and staff. The group page gets a **Team** tab listing writers, managers, team categories, the review setting and recent team posts with their writer.

**Why this priority**: Resolves "who wrote this?" disputes, but posting works without it.

**Independent Test**: Post as the team, then view the post as a team member, a staff member, an ordinary user and an anonymous visitor.

**Acceptance Scenarios**:

1. **Given** a team post by Alice, **When** a team member or staff member views it, **Then** a "written by @alice" line is shown.
2. **Given** the same post, **When** an ordinary member or anonymous visitor views it — even if the team group's member list is public — **Then** no writer name appears in the page, the post data, the edit history, or any public feed.
3. **Given** a manager or staff member opens the Team tab, **Then** they can change the team categories and the review setting; writers see the tab read-only; other users cannot open the tab.
4. **Given** a team post is edited by writers, **When** a non-team user views the edit history (where the site allows it), **Then** revisions are shown as made by @Support.

---

### Edge Cases

- **Joining paths.** Members added by managers, approved membership requests, and automatic membership by email domain all make writers. Free joining ("anyone can join") is not allowed on a team group, because it would let anyone post under the team's name; turning it on for a team group is refused.
- **Staff team accounts.** Converting a moderator account keeps its moderator status and staff badge. For such accounts only group members who are themselves staff act as writers or managers; non-staff members are listed on the Team tab as "needs staff status" and get no team abilities.
- **Staff powers never pass through post-as.** Acting as the team (without switching) never lets a writer use the team account's moderation abilities: editing or deleting others' posts, seeing deleted posts or whispers, reading personal messages, handling flags, or managing users.
- **The team account is a member of its own team group.** It is ignored for team roles; it cannot switch to itself or post "as" itself.
- **Nested team accounts.** A team account cannot be a writer or manager of another team, and cannot switch.
- **Anonymous mode.** A writer's anonymous shadow account is not a team member. Team accounts cannot enter anonymous mode.
- **Writer in bad standing.** Suspended, silenced, deactivated or not-yet-approved users have no team abilities while in that state.
- **Rate limits.** Posts as the team use the team account's rate limits and slow-mode settings. Large teams may hit them; this is accepted for this release (FR-010).
- **Role removed mid-composition.** The server checks the role on every request; a draft written as the team cannot be submitted as the team after removal and stays a draft.
- **Team category removed.** Removing a category from the team categories hides the picker there; existing team posts in it can still be edited (US3-6).
- **Team account suspended or deactivated by staff.** Nobody can post as it or switch into it until it is restored.
- **Group deleted.** A group that backs a team account cannot be deleted until the account is reverted.
- **Feature disabled.** When the feature is turned off site-wide, picker, Edit-as-team, Switch, and Team tab disappear, and switched sessions are signed out. Conversions are kept and come back when it is turned on again.
- **Emails into the group inbox.** Team account email must never go to an address that would create messages visible to the whole group, or create reply-by-email paths for writers (see FR-024).
- **Large teams.** A 140-member group must work without per-writer configuration; no writer cap in this release.

## Requirements *(mandatory)*

### Functional Requirements

**Conversion and revert**

- **FR-001**: Site admins MUST be able to convert an existing non-admin account into a team account, choosing exactly one team group (existing or newly created) and one or more team categories.
- **FR-002**: Conversion MUST keep the account's id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and moderator status.
- **FR-003**: Conversion MUST remove the account's password, second factors, passkeys and linked external logins; revoke all its sessions and API keys; and replace its email address with a non-deliverable placeholder unique to the account.
- **FR-004**: A team account MUST NOT be able to sign in by password, email link, password reset, social login or single sign-on. It is reachable only by posting as it (writers/managers) or switching to it (managers).
- **FR-005**: A team account MUST have exactly one team group, and a group MUST back at most one team account. A site MUST NOT exceed the configured maximum number of team accounts (default 10).
- **FR-006**: Conversion MUST be refused for admin accounts, for accounts that are already team accounts, for groups that already back a team account, for automatic (built-in) groups, and for groups that allow anyone to join freely.
- **FR-007**: Site admins MUST be able to revert a team account to a normal account with no password. Revert MUST remove the team link, all switched sessions and switch-created app keys, and prompt the admin to set a new email address and send a password reset.
- **FR-008**: Conversion, revert and review-setting changes MUST be recorded in the staff action log with the acting user, the account and the group.

**Team membership**

- **FR-009**: Members of the team group MUST be writers and owners MUST be managers. Roles MUST be checked against current group membership on every request; no separate team list exists.
- **FR-010**: Existing group membership features MUST keep working for the team group (adding/removing members and owners from the group page, membership requests approved by owners, automatic membership by email domain), and these changes MUST continue to appear in the group's action log. Free joining MUST NOT be enabled on a team group.
- **FR-011**: Users who are suspended, silenced, deactivated, not approved, or are themselves team accounts or anonymous shadow accounts MUST have no team abilities. If the team account has moderator status, only members who are themselves staff MUST have team abilities.
- **FR-012**: Losing writer or manager status MUST take effect on the next request: picker, Edit-as-team, Switch and Team tab disappear on next page load, and any request relying on the role is refused.

**Posting and editing as the team**

- **FR-013**: In topics in the team categories, the composer MUST offer writers and managers an author picker with "Me" and the team account; it MUST NOT be shown elsewhere or in personal messages.
- **FR-014**: A writer or manager MUST be able to create topics and replies as the team account only in the team categories, and only in topics they can see themselves. Such a post MUST be created as the team account in every respect: authorship, post count, notifications sent, the team account's posting permissions (e.g. replying to closed topics in team categories, or categories the writer's own trust level doesn't reach), rate limits and slow mode.
- **FR-015**: Posting or editing as the team MUST NOT give writers or managers the team account's moderation abilities: editing, loading or deleting posts not written by the team account; seeing deleted posts, whispers, or personal messages; acting on flags or the review queue (beyond FR-020); or any user or topic administration.
- **FR-016**: Writers and managers MUST be able to load and edit the text (and, for a team-started topic, the title and category within the team categories) of any non-deleted, non-whisper post written by the team account in a public topic they can see themselves, including posts later moved out of the team categories. Personal-message posts are only editable while switched.
- **FR-017**: Edits as the team MUST follow the team account's normal edit rules (edit time limits, grace period, locked posts). The real editor MUST be recorded internally on each revision; publicly the revision MUST show the team account.
- **FR-018**: Post-as and edit-as MUST be available to signed-in sessions and to API callers acting for a writer or manager whose credentials allow writing; read-only credentials MUST be refused.

**Review before publish**

- **FR-019**: Managers and staff MUST be able to turn **Review before publish** on or off and change the team categories from the Team tab. Writers MUST NOT.
- **FR-020**: With review on, new topics, replies and edits made as the team by writers MUST be held in the review queue and MUST NOT be visible to the community until a manager or staff member approves them. No grace-period or small-edit rule may let a writer's change go out unapproved. Posts and edits by managers MUST publish directly. Managers MUST see and act only on their own team's queued items (staff see all).
- **FR-021**: Approving a queued team post MUST publish it as the team account at approval time, re-checking that the team account can still post there; approving a queued edit MUST apply it as a revision recorded to the writer. Rejected items MUST notify the writer, not the team account.

**Switching**

- **FR-022**: Managers (only) MUST be able to switch their web session, and connect the mobile app, to the team account from the user menu, and switch back without re-entering credentials. Managers MUST be staff themselves to switch into a team account with moderator status.
- **FR-023**: A switched session MUST follow the site's normal session lifetime and "remember me" rules, MUST be listed in the team account's sessions as "Signed in by @manager via Switch", MUST show a persistent "working as" banner with Switch back, and MUST be revoked immediately (with any switch-created app keys) when the manager loses manager status, the account is reverted, or the feature is disabled. While switched, the manager can do anything the team account can do, except change its email, password, second factors, passkeys, linked logins, username, or create API keys.

**Notifications**

- **FR-024**: Writers and managers MUST see a Team tab in their own notification menu listing the team account's notifications with the usual title and excerpt. Writers MUST only see notifications about topics they can see themselves, and MUST NOT see personal-message or staff-only notifications; managers see all. Marking a notification read MUST mark it read for the team. The menu badge MUST include team unread counts.
- **FR-025**: Team account notification emails MUST NOT be delivered to the team group's incoming email address or any address that would create messages visible to all group members. Email notifications to the team account are off by default; team notifications reach people through the Team tab and switched mobile app.

**Attribution and Team tab**

- **FR-026**: Every team post (including approved queued posts) MUST record the writer who wrote it.
- **FR-027**: The writer of a team post MUST be visible only to the team's writers and managers and to staff — in the "written by" line, post data, edit history, Team tab and webhook payloads — regardless of the group's member-list visibility. It MUST NOT appear to the community or anonymous visitors.
- **FR-028**: The team group's page MUST have a Team tab visible to team members and staff, listing writers and managers (and members lacking required staff status), team categories, the review setting, and recent team posts with their writer.

**Configuration**

- **FR-029**: The feature MUST be controlled by an admin-editable site setting (off during beta, planned on at GA) and a site setting for the maximum number of team accounts (default 10).
- **FR-030**: All new user-facing text MUST be translatable.

### Key Entities *(include if feature involves data)*

- **Team account**: A user account marked as a team account. Linked to exactly one team group; has a set of team categories, a review-before-publish flag, and the admin who converted it and when.
- **Team group**: An existing group that backs one team account. Members are writers; owners are managers. Its settings are unchanged by conversion, except that free joining cannot be on.
- **Team role**: Derived, not stored: writer or manager, from the user's current membership in the team group, subject to standing and staff rules (FR-011).
- **Team post authorship**: For each post created as a team account, the writer who wrote it. Visible only to the team and staff.
- **Team revision authorship**: For each edit made as a team, the real editor, shown publicly as the team account.
- **Switched session**: A session or app key for the team account created by a manager's switch; records the manager and is revoked when the manager loses the role.
- **Queued team item**: A topic, reply or edit held for review, with the team account as the public author and the writer recorded.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: By 2027-07-01, at least 60% of beta sites report (survey) that they no longer share the password of any team account.
- **SC-002**: Shared-account support tickets fall by at least 50% in the two quarters after GA compared with the same period of 2026.
- **SC-003**: After conversion, 100% of sign-in attempts to a team account by any direct method are refused, and the account's posts, badges, trust level and memberships match their pre-conversion state exactly.
- **SC-004**: A writer can reply as the team in a team category in no more extra steps than one author-picker selection compared to posting as themselves.
- **SC-005**: 0 posts or edits by writers become publicly visible under a team with review on without a manager or staff approval (verified by audit of the review log against published content).
- **SC-006**: In access tests, 0 cases where a non-team, non-staff viewer (including anonymous) can see a team post's writer, and 0 cases where a writer gains a capability through post-as that the writer lacks and FR-014/FR-016 do not grant (other users' posts, personal messages, deleted content, moderation actions).
- **SC-007**: Removing a manager revokes their switched sessions and app keys within one minute in 100% of cases.
- **SC-008**: Admins do not need to act for routine staffing changes: 100% of add/remove writer and manager changes in beta are made from the group page by managers or by automatic email-domain membership.
- **SC-009**: Median time from submission to approval of queued team posts is tracked and reported for review-enabled teams.

## Assumptions

- The beta and GA dates, design partners and metrics come from the PRD unchanged.
- The feature reuses existing site concepts: groups (membership, ownership, requests, email-domain membership, group action log), the review queue, the session/anonymous-mode session exchange, the mobile app's authorization flow, staff action log and site settings.
- Team accounts keep their existing site-level standing; staff can still suspend or silence a team account through normal tools.
- Chat, "group as author" without a backing account, per-writer permissions, and changes to impersonation and anonymous mode are out of scope (PRD non-goals).
- PRD open questions resolved: (1) the author picker remembers the last choice per topic within the writer's draft only; (2) "group as author" stays out of scope; (3) per-manager approval latency is not shown in this release, only the overall median (SC-009); (4) no per-team writer cap in this release.
- Mobile app support is limited to what the existing app authorization flow allows; no app-specific UI beyond switching is in scope.

### Decisions that refine the PRD

No product owner was available. These choices were made because a literal reading of the PRD text would break its own goals or create privilege escalation. Each needs sign-off from product (Priya N.) and the engineering lead (Tomás R.) before planning is final.

1. **Post-as does not grant the team account's full permissions (PRD FR-9, FR-11, §7.3).** The PRD runs post-as requests with the team account's permission checks on "any topic or post the team account can act on". For a moderator team account this would let any writer edit or read raw any post on the site, read personal messages, and see deleted content. For any team account, it would let writers read and reply in the team's personal messages, against G3. The spec keeps what support teams asked for (closed topics and higher-trust-level categories within the team categories, editing the team's own posts) and removes the rest (FR-014–FR-016).
2. **Staff team accounts need staff writers and managers (PRD FR-1, FR-6, FR-16).** Keeping moderator status (as G5 and Ridgeline want) together with "owners need not be staff" and automatic email-domain membership would make moderator powers available to anyone who joins the group. The spec keeps moderator status and the staff badge, but only staff can act for a staff team account (FR-011, FR-022). Admin accounts cannot be converted (FR-006).
3. **Free joining is blocked on team groups (PRD FR-6, §11).** "Anyone can join freely" would let any user post under the team's name. Membership requests and email-domain membership (Larkspur's need) are kept.
4. **Edits on review-enabled teams are reviewed (PRD FR-14).** Sending writer edits out unreviewed would let a writer get a harmless post approved and then rewrite it, breaking G4 ("nothing goes out … that a manager has not approved"). Writer edits are queued on review-enabled teams; managers' edits and all edits on teams without review publish directly.
5. **Attribution stays inside the team (PRD FR-21, FR-22, §8).** Tying "written by" to the group's member-list visibility would show it to everyone when the member list is public, the default for many groups, against G2. The spec limits it to team members and staff, and the public edit history shows the team account instead of the writer (PRD §7.3 step 4).
6. **Team notification emails are not routed into the group inbox (PRD §5.1 step 3, FR-20).** Mail sent to a group's incoming address becomes a group message readable by every group member. Team notification emails would then expose the team's personal messages to writers and give them reply-by-email paths into the team's conversations. The team account gets a placeholder address, and its email notifications are off by default (FR-003, FR-025).
7. **Writers' Team tab excludes personal-message and staff-only notifications (PRD FR-19).** Per G3, and so moderator-account notifications don't leak to non-staff users.
8. **Switching is revocable and can't be used to persist access (PRD FR-17, FR-18, §7.2).** Sessions and app keys created by switching are tied to the manager and revoked when the role is lost. While switched, sign-in credentials (email, password, second factors, passkeys, linked logins, API keys) cannot be changed. Otherwise a former manager could keep signing in to the team account, which also breaks FR-2.
9. **Writers in bad standing lose team abilities.** Without this, a suspended or silenced writer could keep posting through the team account and avoid moderation.
