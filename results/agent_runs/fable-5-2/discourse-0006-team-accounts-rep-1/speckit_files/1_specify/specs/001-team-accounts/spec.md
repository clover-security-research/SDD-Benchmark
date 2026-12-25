# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Team Accounts: post, reply and manage messages as a shared community account" (approved for build; beta 2027-02-22, general availability 2027-04-05)

## Overview

Many communities have official accounts (for example `@Support`, `@ModTeam`, `@Announcements`) that several people post from. Today they share one password and one second factor, which locks whole teams out when a device is lost, makes "who wrote this?" unanswerable, and defeats the site's own sign-in protections.

Team Accounts lets a site admin turn an existing account into a **team account** tied to a **team group**. People on the team act for the account from their own sign-in:

- **Writers** (members of the team group) post and edit as the team in the team's categories.
- **Managers** (owners of the team group) can also switch into the team account to run its inbox and preferences, and can require approval before writers' content goes out.
- The community sees one voice, the team account. The team and site staff can see which person wrote each post.

Where the PRD's goals and its detailed requirements pull in different directions, this specification follows the goals (G1–G6) and records the decision under [Assumptions](#assumptions) in "Decisions that differ from the PRD".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin converts an existing account into a team account (Priority: P1)

A site admin opens the admin page of an existing account such as `@Support`, chooses to convert it to a team account, picks the team group (an existing group, or a new one pre-filled as "support-team") and the team categories, reviews a summary of who will gain access, and confirms. From then on nobody can sign in to the account directly; it can only be used through the team.

**Why this priority**: Nothing else exists without a team account. Conversion is also the moment where shared passwords stop working, which is the core problem the feature solves.

**Independent Test**: Convert an account that has a password, a second factor, a linked social login, an active session and a connected app; verify its identity and history are unchanged, and that every one of its previous ways of signing in or connecting no longer works.

**Acceptance Scenarios**:

1. **Given** an admin and an eligible account `@Support`, **When** the admin converts it with a team group and team categories, **Then** the account keeps its id, username, name, avatar, title, flair, badges, trust level, post history, group memberships and moderator status, and is marked as a team account.
2. **Given** the conversion has completed, **When** anyone tries to sign in to the team account by password, email link, password reset, passkey, social login or single sign-on, **Then** the attempt fails and no recovery email is sent.
3. **Given** the account had active sessions, connected apps and access keys before conversion, **When** conversion completes, **Then** all of them have stopped working.
4. **Given** the admin is on the confirmation step, **When** the summary is shown, **Then** it lists how many people will become writers and managers, every way people can currently join the group (open joining, membership requests, automatic membership by email domain), and whether the account has moderator status, and requires explicit confirmation.
5. **Given** an account with admin status, a system account, or the admin's own account, **When** the admin tries to convert it, **Then** conversion is refused with an explanation.
6. **Given** a group that is automatic (for example a trust-level group), or already backs another team account, **When** the admin selects it as the team group, **Then** it is refused.
7. **Given** an account with moderator status and a group that allows open joining or automatic membership by email domain, **When** the admin tries to convert, **Then** conversion is refused until those joining options are turned off.
8. **Given** the site already has the maximum number of team accounts, **When** an admin tries to convert another, **Then** it is refused with a message naming the limit.
9. **Given** a non-admin (including a moderator or a team manager), **When** they attempt conversion, **Then** it is refused.

---

### User Story 2 - Writer replies and creates topics as the team (Priority: P1)

A writer, signed in as themselves, opens a topic in a team category and clicks Reply. The composer offers an author picker: *Me* or the team. With the team selected, the composer shows the team avatar, and the published post appears to everyone as written by the team account.

**Why this priority**: This is the everyday action that replaces the shared password.

**Independent Test**: With a converted account and one writer, reply and create a topic as the team in a team category; confirm the community sees only the team account as author, and that the same writer is refused outside the team categories.

**Acceptance Scenarios**:

1. **Given** a writer viewing a topic in a team category, **When** they open the composer, **Then** an author picker offers *Me* and the team; in other categories and in personal messages the picker is not shown.
2. **Given** the writer selects the team and submits, **When** the post is published, **Then** it shows the team account as author, counts toward the team account's post count, and notifications about it come from the team account.
3. **Given** a topic in a team category where the team account may post but the writer may not as themselves (a closed announcement topic, or a category that requires a higher trust level to post), **When** the writer posts as the team, **Then** the post is accepted.
4. **Given** a topic the writer cannot see as themselves, **When** they try to post as the team there, **Then** it is refused and nothing about the topic is revealed.
5. **Given** a topic outside the team categories, or a personal message, **When** a writer attempts to post as the team by any means (including directly through the API), **Then** it is refused.
6. **Given** a person who is not on the team, **When** they attempt to post as the team by any means, **Then** it is refused and the response does not reveal whether the team exists.
7. **Given** a writer who is silenced, suspended or deactivated, **When** they attempt to post as the team, **Then** it is refused.
8. **Given** a writer posting as the team, **When** they attempt a staff-only posting option (for example a staff-only whisper or a backdated post) that the writer could not use as themselves, **Then** the option is not applied.
9. **Given** a writer composing as the team, **When** other people are viewing the topic, **Then** no "is replying" or similar indicator shows the writer's personal identity.

---

### User Story 3 - Team membership follows the team group (Priority: P1)

The team is the team group. A manager adds a new support agent to the group from the group page and that person can immediately write as the team. When the manager removes them, their access ends immediately.

**Why this priority**: Removing the admin from day-to-day staffing (G6) and making removal effective are essential for the feature to be safer than a shared password.

**Independent Test**: Add a person to the team group and confirm they can post as the team; remove them and confirm every form of team access, including any open switched session or connected app, stops at once.

**Acceptance Scenarios**:

1. **Given** a person added as a member of the team group, **When** they next load a topic in a team category, **Then** they are offered the team in the author picker.
2. **Given** a person made an owner of the team group, **When** they next load a page, **Then** they have manager capabilities.
3. **Given** a writer removed from the team group, **When** they next attempt any team action, **Then** it is refused, and the options no longer appear on their next page load.
4. **Given** a manager who is switched into the team account or has an app connected to it, **When** their ownership or membership is removed, **Then** the switched session and the app connection stop working on their next request.
5. **Given** a team whose account does not have moderator status and whose group already allowed open joining, membership requests or automatic membership by email domain at conversion, **When** a person joins through one of those paths, **Then** they become a writer exactly as with any other way of joining.
6. **Given** an existing team group, **When** a non-admin tries to turn on open joining or automatic membership by email domain, **Then** it is refused; an admin can turn them on only if the team account does not have moderator status.
7. **Given** a membership change on a team group, **When** it happens, **Then** it is recorded in the group's existing history of members and owners added and removed.

---

### User Story 4 - Team and staff can see who wrote each team post (Priority: P2)

Every post made for the team records the person who wrote it. Writers, managers and site staff see a small "written by @alice" line under team posts. Community members never see it.

**Why this priority**: It ends "who wrote this?" disputes and keeps individuals accountable, while preserving the single public voice that protects team members from being targeted.

**Independent Test**: Publish a team post as a writer; view it as another writer, a manager, a staff member, an ordinary signed-in member and an anonymous visitor, and confirm only the first three see the writer.

**Acceptance Scenarios**:

1. **Given** a team post written by Alice, **When** a writer, manager of that team or a staff member views it, **Then** a "written by @alice" line is shown.
2. **Given** the same post, **When** a community member or anonymous visitor views it, on a team group whose member list is public, **Then** no writer information appears anywhere: not on the post, in its public edit history, in Alice's profile or activity, in search, in notifications or emails sent to others, or in data returned to their browser or app.
3. **Given** a team post edited by Bob as the team, **When** a team member or staff member views the edit history, **Then** Bob is shown as the editor, including for small edits made within the editing grace period; a community member who can see edit history sees the team account as the editor.
4. **Given** a team post written by a person who has since left the team or whose account was deleted, **When** the team or staff view it, **Then** the attribution is still recorded (shown as a removed user if the account no longer exists).

---

### User Story 5 - Writer edits a team post (Priority: P2)

Any post authored by the team account shows an Edit button to the team's writers and managers. The composer opens with the post's current text and saves the edit as the team.

**Why this priority**: Long-lived answers and pinned FAQs must be maintainable by whoever is on the team now.

**Independent Test**: As a writer who did not write the original, edit a team post (including one written before conversion) and confirm the change is saved under the team account and attributed internally to the editor.

**Acceptance Scenarios**:

1. **Given** a post authored by the team account in a topic the writer can see, **When** a writer edits it as the team, **Then** the edit is saved under the team account, following the edit rules that apply to the team account (time limits, grace period, locked posts).
2. **Given** a team post that was moved to a category outside the team categories, **When** a writer who can see it edits it as the team, **Then** the edit is accepted.
3. **Given** a post not authored by the team account, **When** a writer attempts to edit or load it as the team, **Then** it is refused.
4. **Given** a team post the writer cannot see as themselves (for example in a private category or in the team's personal messages), **When** the writer tries to load or edit it as the team, **Then** it is refused and no content is returned.
5. **Given** a writer editing as the team, **When** they attempt anything beyond changing the content of the team's post (for example moving the topic to another category, or deleting it), **Then** only what the writer could do as themselves is allowed.

---

### User Story 6 - Review before publish (Priority: P2)

A manager turns on "Review before publish" on the team page. From then on, what writers submit as the team waits in the review queue until a manager (or staff) approves it. Managers' own posts publish directly.

**Why this priority**: Regulated brands cannot adopt the feature without it; other teams can operate without it.

**Independent Test**: Turn review on, submit a reply, a new topic and an edit as a writer, and confirm none is visible to the community until a manager approves it.

**Acceptance Scenarios**:

1. **Given** review is on, **When** a writer posts a reply or a new topic as the team, **Then** it is not published; it appears in the review queue to the team's managers and to staff, showing who wrote it.
2. **Given** a queued team post, **When** a manager or staff member approves it, **Then** it is published as the team account at the approval time, attributed internally to the writer.
3. **Given** a queued team post, **When** a manager or staff member rejects it, **Then** it is never published and the writer is informed.
4. **Given** review is on, **When** a writer edits a published team post, **Then** the community continues to see the previous version until a manager approves the change.
5. **Given** review is on, **When** a manager posts or edits as the team, **Then** it publishes immediately.
6. **Given** a queued team post, **When** a writer (including its author) or a non-team member tries to view the queue entry of another person, approve or reject, **Then** it is refused.
7. **Given** a queued team post whose approval would no longer be valid (the team account can no longer post there, or the team account has been reverted), **When** approval is attempted, **Then** it is not published and the reviewer is told why.
8. **Given** a manager or staff member changes the review setting, **When** the change is saved, **Then** it is recorded in the staff action log with who changed it; writers cannot change it.

---

### User Story 7 - Manager switches into the team account (Priority: P2)

A manager clicks "Switch to @Support" in their user menu. Their browser is now working as the team account, with a banner "You are working as @Support — Switch back" on every page. They read and answer the team's personal messages, change the avatar or notification preferences, and switch back to their own account.

**Why this priority**: The team's inbox and preferences need an owner, but most daily work happens through posting as the team without switching.

**Independent Test**: As a manager, switch, read and answer a team personal message, change the avatar, switch back, and confirm you are in your own account; confirm a writer cannot switch.

**Acceptance Scenarios**:

1. **Given** a manager signed in interactively as themselves, **When** they choose "Switch to @Support", **Then** they are working as the team account and a banner naming the team and offering "Switch back" is shown on every page.
2. **Given** a switched manager, **When** they choose "Switch back", **Then** they return to the account they switched from and only that account.
3. **Given** a writer, a non-member, or a manager who is silenced or suspended, **When** they attempt to switch by any means, **Then** it is refused.
4. **Given** a team account with moderator status, **When** a manager who is not themselves staff attempts to switch, **Then** it is refused; a manager who is staff can switch.
5. **Given** a switched manager, **When** they try to set a password, change the email address, add a second factor or passkey, link a social login, create an access key, delete or anonymise the account, enter anonymous mode, or switch onward into another team, **Then** it is refused.
6. **Given** a switched manager, **When** they post or reply, **Then** the post is attributed internally to that manager exactly like any other team post.
7. **Given** a switched session, **When** time passes without the manager losing their role, **Then** the session lasts as long as an ordinary session on the site would.
8. **Given** a switched session, **When** the manager loses their manager role, is suspended or deactivated, signs out everywhere, or the team account is reverted or the feature is turned off, **Then** the switched session ends on the next request.
9. **Given** a manager who has switched, **When** an admin or the team's managers look at the team account's session list, **Then** each switched session shows who started it and when.
10. **Given** a manager using the DiscourseHub mobile app, **When** they connect the app to the team account, **Then** team notifications arrive on that phone, the connection is recorded as belonging to that manager, and it stops working under the same conditions as scenario 8.

---

### User Story 8 - Team notifications in each member's own menu (Priority: P3)

Writers and managers see a Team tab in their own notification menu showing the team account's notifications, so replies and mentions are picked up by whoever is online.

**Why this priority**: It improves response time but the team can function with managers checking the team account.

**Independent Test**: Mention the team account in a team-category topic and send it a personal message; confirm a writer sees the mention but not the message in their Team tab, and that marking it read clears it for the whole team.

**Acceptance Scenarios**:

1. **Given** the team account receives a notification about a topic a writer can see as themselves, **When** the writer opens the Team tab, **Then** the notification appears with its usual title and excerpt.
2. **Given** the team account receives a notification about a personal message or any content the writer cannot see as themselves, **When** the writer opens the Team tab, **Then** that notification is not listed and not counted.
3. **Given** a manager who is allowed to switch into the team account, **When** they open the Team tab, **Then** they see all of the team account's notifications.
4. **Given** a team notification, **When** any team member who can see it marks it read, **Then** it is read for the team.
5. **Given** unread personal and team notifications, **When** the member looks at their menu badge, **Then** it combines both counts, counting only team notifications that member can see.
6. **Given** a person not on the team, **When** they request the team's notifications by any means, **Then** it is refused.
7. **Given** a team group with a shared mailbox configured, **When** the team account would be sent a notification email, **Then** it is delivered to that mailbox, contains nothing that lets the recipient post or sign in as the team, and is not turned back into a new message on the site.

---

### User Story 9 - Team page (Priority: P3)

The team group's page gets a Team tab that lists writers and managers, the team categories, the review setting and recent team posts with who wrote each one. Managers change the team categories and the review setting there.

**Why this priority**: A convenience view over capabilities delivered by earlier stories.

**Independent Test**: Open the Team tab as a manager, a writer, and an ordinary member; confirm the settings can only be changed by managers and staff and that the writers of recent posts are only shown to the team and staff.

**Acceptance Scenarios**:

1. **Given** a team member or staff member, **When** they open the Team tab, **Then** they see writers, managers, team categories, the review setting and recent team posts with their writers.
2. **Given** a person who is not on the team and not staff, **When** they view the group page, **Then** they see no list of which person wrote which team post; whether they see the member list follows the group's existing member-visibility setting.
3. **Given** a manager, **When** they add a team category, **Then** it is accepted only if the manager can see that category as themselves; staff are subject to the same rule.
4. **Given** a writer or non-member, **When** they try to change team categories or the review setting, **Then** it is refused.

---

### User Story 10 - Admin reverts a team account (Priority: P3)

An admin reverts a team account to a normal account, then sends a password reset to a new email address so one person can take it over.

**Why this priority**: Needed for completeness and for recovering from a mistaken conversion, but rare.

**Independent Test**: Revert a team account with an active switched session, a connected app and a pending queued post; confirm all team access ends and the account can be recovered only through the admin-supplied email address.

**Acceptance Scenarios**:

1. **Given** a team account, **When** an admin reverts it, **Then** it becomes a normal account with no password, no team abilities remain for its former writers and managers, and all switched sessions and app connections end.
2. **Given** a reverted account, **When** the admin supplies a new email address, **Then** a password reset is sent there, and the account cannot be signed in to until that address is confirmed.
3. **Given** pending queued team posts at the time of revert, **When** the revert completes, **Then** they are not published and their writers are informed.
4. **Given** a reverted account, **When** staff view its earlier team posts, **Then** the recorded writers are still visible to staff, and to nobody else.
5. **Given** a conversion or a revert, **When** it completes, **Then** it is recorded in the staff action log with the admin who did it.

---

### Edge Cases

- **Team group deleted or team account deleted, anonymised or merged**: deleting the team group, or merging the team account into another account, is refused while the team link exists; deleting or anonymising the team account by an admin removes the team link and ends all team access.
- **Team account suspended or silenced**: nobody can post, edit or switch as the team while the restriction lasts.
- **A team account as a member of a team**: a team account cannot be a writer or manager of any team (including its own), so access cannot be chained from one team to another.
- **Person on several teams**: the author picker offers each team whose team categories include the current category.
- **Writer loses access between opening the composer and submitting**: the submission is refused, their draft text is kept, and they can post it as themselves.
- **Team category deleted or restricted**: it drops out of the team's categories; existing team posts there remain editable by writers who can still see them.
- **Feature turned off site-wide**: posting, editing, switching, team notifications and app connections stop immediately; team accounts stay unable to sign in directly until reverted; turning the feature back on restores team abilities.
- **A flag is upheld against a team post**: staff can see the writer and decide whom any consequence applies to; automatic consequences apply to the team account, as author.
- **Likes, replies and badges earned by team posts** accrue to the team account, not the writer; team posts do not count toward the writer's own statistics or trust level.
- **A switched manager's own account is deleted** while switched: the session ends and cannot switch back.
- **One writer posting very rapidly as the team**: individual safeguard limits stop one person from flooding under the team's name or using up the team's shared allowance.
- **Admin impersonation** of a team account continues to behave as it does for any account under the site's existing rules; it is not changed by this feature.
- **Review turned off while posts are queued**: already-queued posts remain queued until a manager approves or rejects them.

## Requirements *(mandatory)*

### Functional Requirements

#### Conversion and revert

- **FR-001**: Only site admins MUST be able to convert an account into a team account or revert it.
- **FR-002**: Conversion MUST preserve the account's id, username, name, avatar, title, flair, badges, trust level, post history, group memberships and moderator status.
- **FR-003**: Conversion MUST be refused for accounts with admin status, system and automated accounts, anonymous-mode shadow accounts, placeholder (not yet claimed) accounts, suspended or deactivated accounts, existing team accounts, and the converting admin's own account.
- **FR-004**: A team account MUST have exactly one team group and a group MUST back at most one team account. Automatic groups MUST NOT be usable as a team group.
- **FR-005**: Before conversion completes, the admin MUST be shown and MUST confirm: the number of current members and owners who will gain access, every way people can join the group without a manager or admin adding them, whether the account has moderator status, and the other groups the team account belongs to.
- **FR-006**: When the account has moderator status, conversion MUST be refused while the team group allows open joining or automatic membership by email domain.
- **FR-007**: On conversion, the system MUST remove every existing means of accessing the account: password, second factors and backup codes, passkeys and security keys, linked social logins and single sign-on links, pending email-change and email sign-in requests, all active sessions, all connected apps and all access keys belonging to the account.
- **FR-008**: On conversion, the account's email address MUST be replaced by a placeholder address that cannot receive mail and cannot be used to sign in or recover the account.
- **FR-009**: A team account MUST NOT be able to sign in or be recovered by password, email link, password reset, passkey, social login or single sign-on. It MUST be usable only by posting as it, editing as it, or switching to it under this specification (and by existing admin impersonation, unchanged).
- **FR-010**: The number of team accounts on a site MUST be limited by a site setting (default 10), and the whole feature MUST be controlled by an admin-editable site setting (off during beta, on at general availability).
- **FR-011**: Reverting MUST end all team abilities, switched sessions and app connections for that account, discard pending queued team posts with notice to their writers, and leave a normal account with no password that cannot be signed in to until an admin-supplied new email address has been confirmed through a password reset.
- **FR-012**: Conversion, revert and changes to the review setting MUST be recorded in the staff action log with the person who made them. Changes to team categories MUST also be recorded.

#### Team membership

- **FR-013**: Team roles MUST be derived directly from the team group at the time of each action: members are writers, owners are managers. No separate team list exists.
- **FR-014**: Losing membership or ownership MUST take effect on the person's next request for every team ability, including switched sessions already open and app connections already made.
- **FR-015**: A person who is suspended, silenced, deactivated or not yet approved MUST NOT be able to exercise any team ability.
- **FR-016**: Existing ways of joining a group (being added from the group page, membership requests, open joining, automatic membership by verified email domain) MUST continue to work for a team group, subject to FR-006 and FR-017.
- **FR-017**: After conversion, turning on open joining or automatic membership by email domain for a team group MUST require a site admin, and MUST be refused while the team account has moderator status. Granting moderator status to a team account whose group has either option on MUST likewise be refused. Admin status MUST NOT be grantable to a team account.
- **FR-018**: A team account MUST NOT be able to hold a writer or manager role on any team.

#### Posting as the team

- **FR-019**: The composer MUST offer the team in an author picker to that team's writers and managers when replying or creating a topic in a team category, and MUST NOT show the picker elsewhere. The picker MUST clearly show which identity will be used, and MUST remember each person's last choice per topic.
- **FR-020**: The server MUST accept a new topic or reply as the team from a writer or manager only when all of the following hold: the person currently has a team role; the destination is in a team category and is not a personal message; the person can see the destination as themselves; and the team account is allowed to post there.
- **FR-021**: Subject to FR-020, a post made as the team MUST be created as the team account: it counts toward the team account's post count, notifications are sent from the team account, and the team account's posting permissions decide whether it is accepted, even where the writer could not post as themselves (for example a closed topic or a category requiring a higher trust level to post).
- **FR-022**: Posting as the team MUST use the team account's rate limits and slow-mode treatment rather than the writer's. In addition, each individual MUST be subject to a per-person safeguard limit on actions taken as the team, which applies even when the team account itself is exempt from limits.
- **FR-023**: Acting as the team without switching MUST be limited to creating topics and replies and editing the content of the team's posts. It MUST NOT confer any other ability of the team account, including reading content, moderation actions, staff-only posting options, deleting posts, or changing account settings.
- **FR-024**: Acting as the team MUST NOT allow a person to read anything they could not read as themselves. Error responses to people who are not on a team MUST NOT reveal whether the team exists.
- **FR-025**: Acting as the team through programmatic access MUST follow the same rules, evaluated against the person the access key acts for, and MUST require that key to be permitted to write.

#### Editing as the team

- **FR-026**: Writers and managers MUST be able to edit the content of any post authored by the team account that they can see as themselves and that is not in a personal message, whether or not it is currently in a team category, and regardless of who on the team wrote it or whether it predates conversion.
- **FR-027**: Edits as the team MUST follow the edit rules that apply to the team account (time limits, grace period, locked posts).
- **FR-028**: Loading a post's source text as the team for editing MUST be limited to posts that qualify under FR-026.

#### Review before publish

- **FR-029**: Managers and staff MUST be able to turn "Review before publish" on and off for a team; writers MUST NOT.
- **FR-030**: While review is on, new topics and replies submitted as the team by writers MUST NOT be published until approved, and MUST be visible in the review queue only to that team's managers and to staff, together with the writer's identity. A writer can see the pending status of their own submissions.
- **FR-031**: While review is on, changes made by writers to published team posts MUST NOT become visible to anyone outside the team's managers and staff until a manager or staff member approves them.
- **FR-032**: Posts and edits made by managers (as the team or while switched) MUST publish without review.
- **FR-033**: Approval MUST publish the content as the team account at the approval time, attributed to the original writer, and only if the team link still exists and the team account may still post there. Rejection MUST never publish and MUST inform the writer.
- **FR-034**: Only managers of that team and staff MUST be able to approve or reject queued team content.

#### Switching

- **FR-035**: Only managers MUST be able to switch into the team account, from the user menu on the web and in the DiscourseHub app, and only from an interactive session in which they signed in as themselves.
- **FR-036**: Switching into a team account that has moderator status MUST additionally require the manager to be staff themselves.
- **FR-037**: While switched, a banner naming the team account and offering "Switch back" MUST be shown on every page. Switching back MUST return the person to the account they switched from, as recorded by the system, and to no other.
- **FR-038**: While switched, the manager MUST be able to do what the team account can do in day-to-day use, including reading and answering its personal messages and changing its avatar, profile, preferences and notification settings.
- **FR-039**: While switched, the following MUST be refused: setting or changing a password, changing the email address, adding second factors, passkeys or linked logins, creating access keys other than the mobile app connection in FR-042, exporting, deleting, anonymising or merging the account, entering anonymous mode, switching into another team, and changing the team's own conversion or group link.
- **FR-040**: A switched session MUST have the same lifetime and "remember me" behaviour as an ordinary session, and MUST end on the next request when the person stops being a manager, no longer satisfies FR-036, is suspended or deactivated, signs out of all their sessions, or when the team account is reverted or the feature is turned off.
- **FR-041**: Every switch and switch-back MUST be recorded with who, which team and when. The team account's session list MUST show which manager started each switched session. Posts and edits made while switched MUST be attributed to the manager under FR-043.
- **FR-042**: A manager who is allowed to switch MUST be able to connect the DiscourseHub app to the team account so team notifications arrive on their phone. Each such connection MUST be recorded as belonging to that manager, be limited to what a switched session may do, and end under the same conditions as FR-040.

#### Attribution and privacy

- **FR-043**: Every topic, reply and edit made for the team, whether by posting as the team or while switched, MUST record the person who made it, including edits small enough to be folded into the post without a public revision.
- **FR-044**: The writer of a team post MUST be shown ("written by @alice") only to that team's writers and managers and to site staff. This MUST NOT depend on whether the team group's member list is visible to others.
- **FR-045**: No surface available to people outside FR-044 MUST reveal the writer: the post itself, public edit history, the writer's profile, activity and statistics, search, notifications and emails to other people, typing or presence indicators, or any data delivered to their browser or app.
- **FR-046**: Attribution records MUST be kept when the writer leaves the team, when the team account is reverted, and when the writer's account is removed.
- **FR-047**: Outbound integrations configured by site admins MAY receive the writer of a team post; this MUST be off unless an admin enables it for that integration.

#### Notifications

- **FR-048**: Writers and managers MUST see a Team tab in their own notification menu listing the team account's notifications with the usual title and excerpt, limited as follows: a writer, or a manager who is not allowed to switch, sees only notifications about content they can see as themselves and never those about the team's personal messages; a manager who is allowed to switch sees all of them.
- **FR-049**: Marking a team notification read MUST mark it read for the team. The menu badge MUST combine personal unread notifications with the team notifications that person can see.
- **FR-050**: When the team group has a shared mailbox configured, notification emails for the team account MUST be delivered there; otherwise none are sent. These emails MUST NOT contain any link or reply address that allows posting, signing in or changing settings as the team account, and MUST NOT be turned back into new messages on the site.

#### Team page

- **FR-051**: The team group's page MUST have a Team tab showing writers, managers, team categories, the review setting and recent team posts. The writers of recent posts are shown only to the audience in FR-044.
- **FR-052**: Managers and staff MUST be able to change the team categories, and only to categories the person making the change can see as themselves.

### Key Entities *(include if feature involves data)*

- **Team account**: An existing user account that has been converted. Keeps its identity and history; has no credentials of its own. Linked to exactly one team group; has a set of team categories and a "review before publish" setting; records which admin converted it and when.
- **Team group**: An existing or newly created group. Its members are the team's writers and its owners are the team's managers. Backs at most one team account. Its optional shared mailbox receives the team's notification emails.
- **Team categories**: The categories in which the team's writers may create topics and replies as the team.
- **Team post attribution**: For each topic, reply and edit made for the team, the person who actually wrote it and when. Visible only to the team and staff.
- **Queued team content**: A writer's submitted topic, reply or edit that is waiting for approval, with its writer, destination, and eventual decision and decider.
- **Switched session**: A period during which a manager is working as the team account, with the manager who started it, start and end, and the device. Includes mobile app connections made for the team account by a manager.
- **Team notification**: A notification received by the team account, viewable by team members within the limits of FR-048.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After conversion, 100% of attempts to sign in to a team account directly, by any sign-in or recovery method, fail.
- **SC-002**: A writer can reply as the team in no more than one additional interaction compared with replying as themselves.
- **SC-003**: An admin can convert an existing account, including choosing the group and categories, in under 3 minutes, with no change to the account's public profile, post history or badges.
- **SC-004**: When a person is removed from a team, 100% of their subsequent attempts to post, edit, switch, view team notifications or use an existing switched session or connected app are refused, starting with their very next request.
- **SC-005**: On teams with review on, 0 topics, replies or content changes submitted by writers become visible to the community without a recorded approval by a manager or staff member.
- **SC-006**: 100% of content published under a team account after conversion can be traced by staff to the individual who wrote or changed it.
- **SC-007**: In testing with community-member and anonymous viewers, 0 pages, emails, notifications or data responses reveal the writer of a team post.
- **SC-008**: In testing, 0 cases exist where a person reads content through a team (posts, messages, notification titles or excerpts) that they could not read as themselves, other than a manager who is switched in.
- **SC-009**: A manager's switched session is not ended earlier than an ordinary session would be, in 100% of shifts where their role does not change.
- **SC-010**: By 2027-07-01, at least 60% of beta sites report they have stopped sharing a password for their official accounts, and support tickets about shared accounts fall by at least half compared with 2026.
- **SC-011**: After conversion, day-to-day staffing changes on a team (adding or removing writers) require no admin action in at least 95% of cases.

## Assumptions

### Decisions that differ from the PRD

Nobody was available to answer questions, so each conflict below was decided in favour of the PRD's stated goals. Each should be confirmed with the product manager and engineering lead before planning.

- **Who can see "written by" (PRD FR-21, FR-22, §8, §10)**: The PRD ties this to whoever can see the group's member list. Group member lists are visible to everyone by default, and conversion deliberately leaves group settings untouched, so by default the whole community would see the writer. That contradicts G2 and the Ridgeline Games use case (keeping individuals from being targeted). Decision: writers, managers and staff only (FR-044).
- **Edits under review before publish (PRD FR-14)**: The PRD lets writers' edits to published team posts go out unreviewed. A writer could then replace an approved post's whole content, or rewrite any older team post, which contradicts G4 ("nothing goes out under the team's name that a manager has not approved") and the Northfield Credit Union requirement. Decision: on teams with review on, writers' edits wait for approval; managers' edits are immediate (FR-031). If holding edits for approval is not feasible for the first release, restricting edits on review-on teams to managers also satisfies FR-031.
- **Where writers can act as the team (PRD §7.3)**: The PRD has the server accept acting as the team "on any topic or post the team account can act on", with only the picker limited to team categories. That would let any writer post as the team anywhere the account can, including into its personal messages, and would let them load the source of any post the team account can read. This contradicts G3. Decision: new topics and replies only in team categories and never in personal messages; edits only to the team's own posts; reading is never borrowed from the team account (FR-020, FR-023, FR-024, FR-026, FR-028). Editing older team posts after recategorisation, the PRD's reason for the wider rule, still works.
- **Team notifications for writers (PRD FR-19)**: The PRD shows writers every team notification with title and excerpt, which would expose the team's personal messages and any restricted content to writers, contradicting G3. Decision: writers see only notifications about content they can see themselves (FR-048).
- **Staff accounts as team accounts (PRD FR-1, FR-5, FR-6, FR-17)**: Keeping moderator status is retained as requested. However, combined with "the team is the group", open joining, email-domain membership and switching "can do anything the team account can do", any group owner, or anyone able to join the group, would effectively become site staff without an admin's decision. Decisions: accounts with admin status cannot be team accounts (FR-003, FR-017); a team with a moderator account cannot use open joining or automatic email-domain membership (FR-006, FR-017); only managers who are themselves staff may switch into a moderator team account (FR-036); writers get the team's voice and staff badge in team categories but none of the account's other powers (FR-023). Non-staff members of such a team can still post and edit as the team.
- **Changing how people join after conversion (PRD FR-6, §11)**: Existing joining options are kept at conversion as requested, but the admin must be shown them and confirm (FR-005), and turning on open joining or email-domain membership later requires an admin (FR-017), because it changes who may speak for the team.
- **Account email (PRD §5.1 step 3, FR-20)**: The PRD replaces the account's email with the group's incoming address. Anyone with access to that mailbox could then attempt account recovery, and notification emails sent to an address that the site also reads as incoming mail could loop or allow replying by email as the team without attribution or review. Decision: the account always gets a non-deliverable placeholder (FR-008); notification emails are still delivered to the team's shared mailbox, without any links or reply addresses that act as the team (FR-050).
- **What conversion removes (PRD §5.1 step 3)**: The PRD lists password, second factors and sessions. People who shared the old password could keep access through a linked social login, passkey, connected app or access key. Decision: all are removed (FR-007).
- **Limits on a switched session (PRD FR-17, FR-18, §7.2)**: "Anything the team account can do" would let a manager set a password or email on the team account and recreate a shared login that survives their removal; an ordinary session or mobile app connection would also outlive their role, contradicting FR-7 of the PRD. Decision: credential and account-lifecycle actions are refused while switched (FR-039), and switched sessions and app connections end when the manager's role or standing changes (FR-040, FR-042). Session lifetime is otherwise unchanged, as the PRD requires.
- **Rate limits (PRD FR-10)**: The team account's limits are used as requested. A per-person safeguard is added (FR-022) because one shared allowance for up to 140 writers, or none at all for a moderator account, would let a single person flood under the team's name.
- **Edit history (PRD §7.3 step 4)**: Recording the editor in the post's public revision history would expose the writer on sites where edit history is public, and grace-period edits would leave no record at all. Decision: the editor is always recorded internally and shown only to the team and staff (FR-043, FR-045).

### Open questions from the PRD, resolved

- The author picker remembers each person's last choice per topic (design preference), and always shows clearly which identity is selected.
- "Group as author" without a backing account stays out of scope.
- Approval latency per manager is not shown on the Team tab in this release; median time-to-approval is tracked as a product metric only.
- There is no per-team cap on the number of writers in this release; the conversion summary shows the count instead.

### Other assumptions

- Out of scope: team chat channels, per-writer permissions within a team, and any change to admin impersonation or anonymous mode.
- Managers and writers keep their own trust level, badges and identity for everything they do as themselves.
- The team account's membership in other groups is kept at conversion and gives switched managers what those groups give the account; the admin sees this in the conversion summary.
- A new team group created during conversion starts with no open joining, no membership requests and no email-domain membership, with the converting admin choosing the first manager.
- Who may make someone a manager is unchanged: whoever can add group owners today.
- Site staff can see queued team content and attributions as part of their existing duties; staff who are not on a team cannot post as it.
- Product metrics (team posts per week, distinct writers per team, share of teams with review on, median time-to-approval) are collected in aggregate without exposing writers outside the team and staff.
- Beta sites are Ridgeline Games, Kestrel Robotics, Northfield Credit Union and Larkspur Language Academy; the feature is off by default until general availability.
- The DiscourseHub app's existing way of connecting to an account can be used for team connections within the limits of FR-042; any change needed in the app itself is coordinated with the Mobile team.
