# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Team Accounts: post, reply and manage messages as a shared community account" (approved for build; product manager Priya N., engineering lead Tomás R.). The PRD turns an existing account such as `@Support` or `@ModTeam` into a team account that a group of people use from their own logins: post as the team, edit the team's posts, switch into the team account, review before publish, and internal attribution of who wrote what.

## User Scenarios & Testing *(mandatory)*

Terms used throughout:

- **Team account** — an existing account that has been converted so that it can no longer be signed into directly and is used only through its team.
- **Team group** — the one group linked to the team account. Its **owners** are the team's **managers**; its other **members** are the team's **writers**.
- **Team categories** — the categories chosen for the team, where its people answer as the team.
- **Acting as the team** — creating a topic or reply, or editing a team post, under the team account's name while signed in as oneself.
- **Switching** — a manager moving their signed-in session into the team account, and back.
- **Attribution audience** — the people allowed to know which person wrote a team post: the team's managers and site staff (and each person for their own work).

### User Story 1 - Admin converts an existing account into a team account (Priority: P1)

A site admin opens the admin page of an existing account (for example `@Support`), chooses "Convert to team account", picks the team group (an existing group, or a new one pre-filled as "support-team") and the team categories, reviews a confirmation summary and confirms. From that moment nobody can sign in to the account directly; it keeps its identity and history and is reachable only through the team.

**Why this priority**: Nothing else in the feature exists without a team account. Conversion is also the moment a shared password stops working, which is the core problem being solved.

**Independent Test**: Convert an account that has a password, a second factor and active sessions; verify its profile, history and badges are unchanged, that every direct way of signing in to it now fails, and that the conversion appears in the staff action log.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and an admin is viewing a normal account, **When** they convert it with a team group and team categories, **Then** the account keeps its id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and moderator status.
2. **Given** an account that has just been converted, **When** anyone tries to sign in to it with its old password, an emailed login link, a password reset, a linked social login, single sign-on, a passkey, or a previously issued API or app credential, **Then** the attempt fails and no login or reset email is sent anywhere.
3. **Given** an account with open sessions on several devices, **When** it is converted, **Then** all of those sessions are signed out.
4. **Given** the admin has picked a team group, **When** the confirmation step is shown, **Then** it states how many people will become managers and writers immediately, and names every way people can currently join that group without a manager or admin deciding (free joining, automatic membership by email domain), and the admin must explicitly acknowledge these before confirming.
5. **Given** the account is an admin account, a system account, the converting admin's own account, or already a team account, **When** conversion is attempted, **Then** it is refused with an explanation.
6. **Given** the chosen group is an automatically maintained group (for example "everyone" or a trust-level group) or already backs another team account, **When** conversion is attempted, **Then** it is refused.
7. **Given** the account being converted is a moderator and the chosen group allows free joining or automatic membership by email domain, **When** conversion is attempted, **Then** it is refused until those options are turned off for the group.
8. **Given** the site already has the maximum number of team accounts, **When** an admin tries to convert another, **Then** conversion is refused and the limit is stated.
9. **Given** a non-admin (including a moderator or a team manager), **When** they try to convert or revert an account, **Then** they are refused.

---

### User Story 2 - Writer replies and creates topics as the team (Priority: P1)

A writer, signed in as themselves, opens a topic in a team category and clicks Reply. The composer offers an author choice — "Me" or the team. Choosing the team shows the team avatar in the composer; on submit the post appears to the community as written by the team account.

**Why this priority**: This is the everyday action the feature exists for and the direct replacement for sharing a password.

**Independent Test**: With one converted account and one writer, post a reply as the team in a team category and verify the community sees the team as author, the team's post count increases, and the writer's own public profile and activity show nothing about it.

**Acceptance Scenarios**:

1. **Given** a writer or manager viewing a topic in a team category, **When** they open the composer, **Then** an author choice of "Me" or the team is shown, defaulting to "Me" the first time.
2. **Given** a topic outside the team categories, or a personal message, **When** a writer opens the composer, **Then** no author choice is shown, and an attempt to create a post as the team there by any other means is refused.
3. **Given** a writer posts as the team, **When** the post is published, **Then** it is shown as authored by the team account, counts toward the team account's post count, and notifications about it come from the team account.
4. **Given** a topic in a team category that the writer can see but could not post in as themselves (for example a closed announcement topic, or a category where their trust level does not allow replying) and where the team account may post, **When** the writer posts as the team, **Then** the post is published.
5. **Given** a topic the writer cannot see as themselves, **When** they attempt to post as the team in it, **Then** the attempt is refused and nothing about the topic is revealed.
6. **Given** a person who is not currently a writer or manager of the team, **When** they attempt to post as the team by any means, **Then** the attempt is refused.
7. **Given** a writer who is personally silenced, suspended or otherwise barred from posting, **When** they attempt to post as the team, **Then** the attempt is refused.
8. **Given** the team account is a moderator and the writer is not staff, **When** the writer posts as the team, **Then** they can create an ordinary topic or reply only; no moderator-only posting option or moderation action becomes available to them.
9. **Given** a writer has been removed from the team group, **When** they next load a page, **Then** the team is no longer offered as an author, and any attempt to post as the team is refused immediately regardless of what their screen still shows.

---

### User Story 3 - Writer edits a team post (Priority: P2)

Any writer or manager sees an Edit button on posts authored by the team account. The composer opens with the post's current text and the edit is saved as the team, so long-lived answers and pinned FAQ posts can be kept current after the original writer has moved on.

**Why this priority**: Shared upkeep of the team's content is a main reason teams share an account today, but it depends on Stories 1 and 2.

**Independent Test**: Have writer A post as the team, then have writer B edit that post; verify the community sees a team post edited by the team, and that managers and staff can see that B made the change.

**Acceptance Scenarios**:

1. **Given** a post authored by the team account that the writer can see, **When** a writer or manager views it, **Then** an Edit option is shown and opens the composer with the post's current text.
2. **Given** a post not authored by the team account, **When** a writer attempts to edit it as the team, **Then** the attempt is refused, even if the team account itself would be allowed to edit that post (for example because it is a moderator).
3. **Given** a team post the writer cannot see as themselves (for example in the team's personal messages, when the writer is not a participant), **When** they request its text or attempt to edit it as the team, **Then** the attempt is refused.
4. **Given** a team post that the team account may no longer edit under the site's rules (edit time limit passed, post locked), **When** a writer attempts to edit it as the team, **Then** the edit is refused as it would be for the team account.
5. **Given** a team post that has been moved to a category that is no longer a team category, **When** a writer who can see it edits it as the team, **Then** the edit is accepted.
6. **Given** writer B edits a team post whose current text was written by writer A, **When** the edit is saved within the site's editing grace period, **Then** the change is still recorded as a distinct revision attributed to B.
7. **Given** a member of the community views the edit history of a team post, **When** the history is shown, **Then** every revision names the team account as editor and no writer's identity is shown.

---

### User Story 4 - Manager switches into the team account and back (Priority: P2)

A manager chooses "Switch to @Support" in the user menu. Their browser is now working as the team account, with a banner on every page: "You are working as @Support — Switch back". They read and answer the team's messages, change its avatar or notification preferences, and switch back to their own account.

**Why this priority**: The team's inbox and settings need an owner, and today that requires the shared password or admin impersonation. It is separable from posting as the team.

**Independent Test**: As a manager, switch to the team, reply to a personal message addressed to the team, change the team's avatar, switch back; verify you are returned to your own account, and that a writer who is not a manager cannot switch.

**Acceptance Scenarios**:

1. **Given** a manager signed in as themselves, **When** they choose "Switch to" the team, **Then** they are working as the team account and a persistent banner names the team and offers "Switch back".
2. **Given** a writer who is not a manager, or anyone outside the team, **When** they look for or attempt the switch, **Then** it is not offered and the attempt is refused.
3. **Given** a manager who has switched, **When** they choose "Switch back", **Then** they are returned to their own account — the same account that switched — and to no other.
4. **Given** a manager who has switched, **When** they work for a long shift, **Then** the session lasts as long as any normal session on the site would.
5. **Given** a manager who has switched, **When** they try to set a password, change the account's email address, add a second factor or passkey, link a social login, create an API credential other than a mobile app connection, delete or anonymise the account, enter anonymous mode, or switch onward into another account, **Then** the action is unavailable.
6. **Given** a manager who has switched, **When** they are removed as an owner of the team group, suspended, or deactivated, **Then** their switched session stops working no later than their next request.
7. **Given** a manager who has switched and writes a post or personal message, **When** it is saved, **Then** it is recorded as written by that manager for the attribution audience.
8. **Given** the team account is a moderator and the manager is not themselves staff, **When** they attempt to switch, **Then** the switch is refused with an explanation; they can still post, edit and approve as a manager.
9. **Given** a manager who has switched, **When** they connect the mobile app to the team account, **Then** team notifications arrive in that app, the connection is recorded as created by that manager, and it stops working when that manager stops being a manager of the team.
10. **Given** anyone views the team account's list of sessions, **When** a switched session is listed, **Then** it shows which manager signed in via Switch.

---

### User Story 5 - Review before publish (Priority: P2)

A team that speaks for a regulated brand turns on "Review before publish". From then on, what writers submit under the team's name — new topics, replies and edits — waits for a manager's approval. Managers approve or reject from the review queue; managers' own posts publish directly.

**Why this priority**: It is a hard requirement for regulated teams, but teams without it can use the rest of the feature.

**Independent Test**: Turn review on for a team; as a writer submit a reply and an edit; verify neither is visible to the community until a manager approves, that rejection leaves the published content unchanged, and that a manager's own post publishes immediately.

**Acceptance Scenarios**:

1. **Given** review is on, **When** a writer submits a new topic or reply as the team, **Then** it is not published; it appears in the review queue for the team's managers and for staff, and the writer is told it is awaiting approval.
2. **Given** review is on, **When** a manager posts as the team (or while switched), **Then** the post publishes directly.
3. **Given** review is on, **When** a writer edits a published team post (text, title, category or tags), **Then** the published post is unchanged until a manager approves the edit.
4. **Given** a queued item, **When** a manager or staff member approves it, **Then** it is published as the team account, dated at approval time, with the original writer recorded as its writer.
5. **Given** a queued item, **When** it is rejected, **Then** nothing is published and the writer is informed.
6. **Given** a queued item, **When** a writer (including its author) or a person outside the team tries to view the queue or approve it, **Then** they are refused; a writer can see only the status of their own pending items.
7. **Given** a manager on the Team tab, **When** they turn review on or off, **Then** the change takes effect for subsequent submissions, items already queued stay queued until decided, and the change is recorded in the staff action log with who made it.
8. **Given** review is on, **When** a queued item is awaiting a decision, **Then** no notification, mention or email about its content is sent to the community.

---

### User Story 6 - Team notifications in each member's own menu (Priority: P3)

Writers and managers see a "Team" tab in their own notification menu showing the team account's notifications, so mentions of and replies to the team are picked up by whoever is online. Marking one read marks it read for the whole team.

**Why this priority**: It speeds up response but the team can function without it by visiting topics directly.

**Independent Test**: Mention the team account in a public topic in a team category; verify every writer and manager sees it in their Team tab and unread badge, that one of them marking it read clears it for all, and that a notification about a personal message to the team appears for managers only.

**Acceptance Scenarios**:

1. **Given** a writer or manager, **When** the team account receives a notification about content that person can see as themselves, **Then** it appears in their Team tab with the usual title and excerpt, and their menu badge includes it.
2. **Given** the team account receives a notification about a personal message or other content a particular writer cannot see as themselves, **When** that writer opens the Team tab, **Then** that notification — including its title and excerpt — is not shown to them and is not counted in their badge.
3. **Given** a manager, **When** the team account receives a notification about a personal message addressed to the team, **Then** it appears in the manager's Team tab.
4. **Given** a team notification visible to a member, **When** that member marks it read, **Then** it is read for the team.
5. **Given** a person who is not a writer or manager of the team, **When** they request the team's notifications by any means, **Then** they are refused.
6. **Given** the team group has an incoming email address, **When** the team account receives a notification that would normally be emailed, **Then** the email is sent to that address, subject to the limits in the requirements below.

---

### User Story 7 - Attribution and the Team page (Priority: P3)

Readers see one voice: the team. The team's managers and site staff see a small "written by @alice" line under each team post, and the team group's page has a Team tab with the writers and managers, the team categories, the review setting and recent team posts with their writers.

**Why this priority**: It resolves "who wrote this?" disputes and gives managers oversight; it builds on posts already being made as the team.

**Independent Test**: Have a writer post as the team; verify a manager and a moderator see "written by", and that an anonymous visitor, an ordinary member and a different team's writer do not see it anywhere — on the post, in edit history, in search, on profiles or in emails.

**Acceptance Scenarios**:

1. **Given** a team post, **When** a team manager or a staff member views it, **Then** a "written by" line names the person who wrote it.
2. **Given** a team post, **When** an anonymous visitor or a community member outside the attribution audience views it by any means, **Then** nothing identifies the writer — regardless of how visible the team group's member list is.
3. **Given** a writer views a team post they wrote themselves, **When** it is displayed, **Then** they can see that it is theirs.
4. **Given** the team group's page, **When** a manager or staff member opens the Team tab, **Then** it lists managers and writers, team categories, the review setting and recent team posts with their writers.
5. **Given** a manager or staff member on the Team tab, **When** they change the team categories or the review setting, **Then** the change is saved and logged; a writer cannot make these changes.
6. **Given** a writer's own public profile, activity and post count, **When** anyone views them, **Then** posts the writer made as the team do not appear there.

---

### User Story 8 - Admin reverts a team account (Priority: P3)

An admin reverts a team account to a normal account. It has no password; the admin supplies a new email address and sends a password reset to it.

**Why this priority**: Needed for completeness and as the exit path, but rare.

**Independent Test**: Revert a team account that has a switched session, a mobile app connection and a queued post; verify all three stop, that the account can be recovered only through the admin-sent reset, and that the revert is logged.

**Acceptance Scenarios**:

1. **Given** a team account, **When** an admin reverts it, **Then** it becomes a normal account with no password, all switched sessions and app connections end, nobody can act as it or see its notifications through the team, and the revert is in the staff action log.
2. **Given** a reverted account, **When** the admin enters a new email address and sends a password reset, **Then** the reset goes only to that address.
3. **Given** items awaiting approval for the team, **When** the team account is reverted, **Then** they are not published and their writers are informed.
4. **Given** past team posts after a revert, **When** staff view them, **Then** the record of who wrote each is still available to staff, and remains hidden from everyone else.

---

### Edge Cases

- **Role changes mid-action**: a writer is removed while their composer is open, or between writing and submitting — the submission is refused; their role is checked at the moment of each action, never taken from what their browser was told earlier.
- **Manager demoted while switched**: the switched session and that manager's app connections end; other managers' sessions are unaffected.
- **Writer removed while their item is in the review queue**: the item stays queued for managers to decide; if approved it is still recorded as written by that former writer.
- **Writer's own account is later deleted or anonymised**: team posts stay under the team account; the attribution record shows the writer as removed rather than naming them.
- **Team group deletion, or deletion/merging/anonymising of the team account**: refused while the account is a team account; the admin must revert first.
- **Team group becomes an unsafe fit after conversion**: for a moderator team account, free joining and automatic email-domain membership cannot be turned on for the team group while it backs that account.
- **Team account is itself a member or owner of another team's group**: a team account cannot act as or switch into another team; chains are not possible.
- **Team account is suspended or silenced**: acting as the team and switching follow the team account's restrictions — posts as the team are refused while it cannot post.
- **Feature turned off site-wide**: acting as the team and switching are refused and switched sessions end; existing team accounts stay unable to sign in directly (turning the feature off never reopens direct sign-in) and remain listed for admins, who can still revert them.
- **Site limit lowered below the current number of team accounts**: existing teams keep working; no new conversions until under the limit.
- **A single writer floods under the team's name, or uses up the team's posting allowance**: per-person limits apply in addition to the team's (see FR-020).
- **Mail sent to the site claiming to come from the team group's incoming address or the team account's address**: never treated as a post by the team account.
- **Notification email to the team group's incoming address is itself an address the site reads**: must not create an endless loop of messages and notifications.
- **Someone requests a password reset or email login for the team account's username**: the response is the same as for any account, and no email is sent.
- **A team category is deleted or the manager can no longer see it**: it drops out of the team categories; existing team posts there remain.
- **Automation acting for a writer (API credential)**: may act as the team only where that credential could already create or edit posts for that writer, and with the same checks.

## Requirements *(mandatory)*

### Functional Requirements

**Conversion and reversion**

- **FR-001**: Site admins — and only site admins — MUST be able to convert an existing account into a team account by choosing one team group (existing or newly created) and a set of team categories, and to revert a team account to a normal account.
- **FR-002**: Conversion MUST preserve the account's id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and moderator status, so its posts keep the staff badge and colour.
- **FR-003**: Conversion MUST refuse: admin accounts (admin status must be removed first), system and automated accounts, the converting admin's own account, and accounts that are already team accounts.
- **FR-004**: A team account MUST have exactly one team group and a group MUST back at most one team account. Automatically maintained groups (such as "everyone", staff and trust-level groups) MUST NOT be usable as team groups.
- **FR-005**: On conversion the system MUST remove or invalidate every means of entering the account directly: password, second factors and backup codes, passkeys and security keys, linked social and single-sign-on identities, API and app credentials issued for the account, outstanding login, activation, password-reset and email-change links, and all existing sessions.
- **FR-006**: On conversion the account's email address MUST be replaced by a placeholder that cannot receive mail and that is not an address the site accepts mail from or for.
- **FR-007**: A team account MUST NOT be reachable by password, emailed link, password reset, social login, single sign-on, passkey or any newly created credential. The system MUST NOT send login, reset, activation or other account-security email for a team account to any address. The only ways to use a team account are acting as the team and switching.
- **FR-008**: Before conversion is confirmed, the admin MUST be shown the number of people who will immediately become managers and writers and every route by which people can join the team group without a manager's or admin's decision, and MUST explicitly acknowledge them.
- **FR-009**: When the account is a moderator, conversion MUST be refused while the team group allows free joining or automatic membership by email domain, and those options MUST NOT be enabled on the group while it backs a moderator team account.
- **FR-010**: Reverting MUST produce a normal account with no password, end all switched sessions and app connections for it, discard items awaiting approval (informing their writers), and stop all acting-as and team notification access. Recovery of the account is by an admin-sent password reset to a new email address supplied by the admin.
- **FR-011**: The number of team accounts on a site MUST be limited by an admin-configurable maximum (default 10), and the whole feature MUST be controlled by an admin-configurable on/off setting (off by default during beta). Turning the feature off MUST stop acting-as and switching without restoring direct sign-in to any team account.
- **FR-012**: A team group and a team account MUST NOT be deletable, mergeable or anonymisable while the team exists.

**Who is on the team**

- **FR-013**: Team roles MUST be derived solely from the team group: owners are managers, other members are writers. There is no separate team list.
- **FR-014**: The team group's existing membership features (adding members from the group page, membership requests, free joining and leaving, automatic membership by email domain) MUST continue to work as for any group, subject to FR-008 and FR-009.
- **FR-015**: A person's role MUST be evaluated at the time of every action taken for the team. Losing membership or ownership MUST take effect for that person's next action, including for sessions and app connections already established (FR-031, FR-034), and the related options MUST disappear from their interface on next page load.
- **FR-016**: To take any action for a team, a person MUST be in good standing on their own account (active, not suspended, and meeting the site's own sign-in requirements such as mandatory second factor); a person who is silenced or otherwise barred from posting MUST NOT be able to post or edit as the team.

**Acting as the team (without switching)**

- **FR-017**: In topics in the team categories, the composer MUST offer writers and managers an author choice between themselves and the team, show the team avatar when the team is chosen, and remember the last choice per topic. The choice MUST NOT be offered elsewhere.
- **FR-018**: Acting as the team MUST be limited to exactly three actions: creating a topic as the team, creating a reply as the team, and editing a post authored by the team account (including obtaining that post's current text for editing). No other ability of the team account — moderation actions, personal messages, reading content, changing settings, deleting, flagging, liking, or anything else — is available through acting as the team.
- **FR-019**: New topics and replies as the team MUST be accepted only in team categories, never in personal messages, and only in topics the acting person can see as themselves. Within those bounds the team account's own permission to post decides the outcome, even where the acting person could not post as themselves (closed topics, categories their trust level cannot post in).
- **FR-020**: A post made as the team MUST be the team account's post in every community-facing respect (author shown, post count, notifications sent from the team). The team account's rate limits and slow-mode treatment apply; in addition, each person's activity as the team MUST be bounded per person, so that one person can neither post without limit under the team's name nor exhaust the team's allowance for others, even when the team account is exempt from limits.
- **FR-021**: When the team account has moderator status, a person acting as the team MUST NOT gain any moderator-only posting option or capability that they do not hold on their own account, other than the ability to post where the team account may post (FR-019).
- **FR-022**: Writers and managers MUST be able to edit posts authored by the team account that they can see as themselves, wherever those posts now are, following the edit rules that apply to the team account (time limits, locked posts). They MUST NOT be able to edit, as the team, any post not authored by the team account.
- **FR-023**: Every change to a team post MUST be recorded with the person who made it. The editing grace period MUST only fold together consecutive edits by the same person; a change by a different person MUST always produce its own revision.
- **FR-024**: Acting as the team through an automation credential MUST be possible only for a credential that may already create or edit posts on behalf of that team member, and MUST be subject to all the same rules.

**Review before publish**

- **FR-025**: Managers and staff MUST be able to turn "Review before publish" on and off for a team. While it is on, everything a writer submits under the team's name — new topics, replies, and edits to team posts (text, title, category, tags) — MUST be held for approval and MUST NOT be visible to the community or cause notifications until approved. Submissions by managers publish directly.
- **FR-026**: Held items MUST be visible to, and decidable by, the team's managers and site staff only. A writer MUST be able to see the status of their own held items and MUST NOT be able to approve anything.
- **FR-027**: Approving a held item MUST publish it as the team account at approval time, attributed internally to the writer who submitted it; rejecting it MUST publish nothing and inform the writer. Items already held when review is turned off remain held until decided.

**Switching**

- **FR-028**: Managers — and only managers — MUST be able to switch their session into the team account from the user menu on the web and in the mobile app, and switch back. Switching back MUST always return to the account that switched and MUST NOT be usable to enter any other account.
- **FR-029**: When the team account has moderator status, only managers who are themselves staff MUST be able to switch into it.
- **FR-030**: While switched, a persistent banner MUST state which team account is in use and offer "Switch back". The manager MUST be able to read and answer the team's personal messages, and change its avatar, preferences and notification settings.
- **FR-031**: A switched session MUST have the same lifetime and "remember me" behaviour as a normal session, and MUST additionally stop working — no later than the next request — when the person who switched stops being a manager of that team, is suspended or deactivated, has their own sessions revoked, or when the team account is reverted or the feature is turned off.
- **FR-032**: While switched, the following MUST be unavailable: setting a password; changing the account's email address; adding second factors, passkeys or linked logins; creating API credentials other than the mobile app connection in FR-034; deleting or anonymising the account; anonymous mode; and switching or acting onward as any other team.
- **FR-033**: Each switch MUST be durably recorded with who switched, into which team account and when, viewable by admins; the team account's session list MUST show which manager each switched session belongs to. Posts and messages written while switched MUST be attributed internally to that manager.
- **FR-034**: A switched manager MUST be able to connect the mobile app to the team account to receive team notifications. Each such connection MUST be recorded against the manager who created it, be limited to what the app needs, and stop working when that manager stops being a manager of the team or the team account is reverted.

**Notifications**

- **FR-035**: Writers and managers MUST see a Team tab in their own notification menu, and a combined unread badge, showing the team account's notifications that concern content the viewer can see as themselves. Notifications about the team's personal messages and other content a viewer cannot see as themselves MUST NOT be shown to that viewer in any form (title, excerpt or count); managers see the team's personal-message notifications.
- **FR-036**: Marking a team notification read MUST mark it read for the team. A person MUST only be able to read or mark notifications they are shown under FR-035, and only while they are a writer or manager.
- **FR-037**: When the team group has an incoming email address, notification emails for the team account MUST be sent to it. Such emails MUST contain only notifications that every member of the team may see (FR-035), MUST NOT include account-security messages, and MUST NOT cause the site to create new messages or notifications from its own outgoing mail. Mail arriving at the site MUST never be accepted as written by a team account.

**Attribution**

- **FR-038**: Every team post, message and revision MUST record the person who wrote it, whether made by acting as the team, while switched, or by approval of a held item.
- **FR-039**: The writer of a team post MUST be shown ("written by @name") to the team's managers and to site staff, and each person MUST be able to recognise their own team posts. The writer MUST NOT be disclosed to anyone else by any surface, including the post itself, edit history, the writer's profile, activity and counts, search, notifications, emails, feeds, and data offered to integrations other than those configured by site admins. This holds regardless of the team group's visibility or member-list settings.
- **FR-040**: The team group's page MUST have a Team tab showing managers and writers, team categories, the review setting and recent team posts with their writers. The list of recent posts with writers is visible to the attribution audience only; the rest of the tab is visible to the team's members and staff. Managers and staff MUST be able to change the team categories (limited to categories the person changing them can see) and the review setting there.

**Logging**

- **FR-041**: Conversion, reversion, changes to the review setting and changes to team categories MUST be recorded in the staff action log with who made them. Changes to who is on the team continue to be recorded in the existing group history.

### Key Entities

- **Team account**: the link between one converted account and one team group, with the team categories, the review-before-publish setting, who converted it and when. Exists only between conversion and reversion.
- **Team group**: an ordinary group that backs exactly one team account; its owners are managers and its members are writers.
- **Team post authorship**: for each post or message made under the team's name, the person who wrote it and the team it was written for. Kept after reversion and after the writer leaves the team.
- **Team post revision authorship**: for each change to a team post, the person who made it — distinct from the editor shown to the community, which is always the team.
- **Held team item**: a writer's new topic, reply or edit awaiting a manager's decision, with its writer, its team, and the decision and decider once made.
- **Switched session**: a session in the team account that belongs to a specific manager, valid only while that person remains a manager.
- **Team app connection**: a mobile app link to the team account created by a specific manager, valid only while that person remains a manager.
- **Switch record**: a durable entry of who switched into which team account and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After conversion, 100% of attempts to sign in directly to a team account — by any method that worked before conversion — fail, and no account-security email is sent for it.
- **SC-002**: A writer can publish a reply as the team in a team category in no more steps than a normal reply plus one (choosing the author), and in under 30 seconds beyond typing time.
- **SC-003**: In testing, people outside the attribution audience (anonymous visitors, ordinary members, writers of other teams) can identify the writer of a team post through 0 of the surfaces listed in FR-039.
- **SC-004**: On a team with review before publish on, 0 pieces of writer-submitted content (new topics, replies or edits) become visible to the community without a recorded approval by a manager or staff member.
- **SC-005**: After a person is removed from a team or loses manager status, 100% of their subsequent attempts to act for the team — including through a session or app connection established earlier — are refused from their next request onward.
- **SC-006**: Through acting as the team, a writer gains access to 0 pieces of content they could not already see as themselves, and can change 0 posts not authored by the team account.
- **SC-007**: For 100% of team posts and revisions, managers and staff can determine who wrote them.
- **SC-008**: An admin can convert an existing account, including choosing the group and categories, in under 3 minutes, with no change to the account's public profile or history.
- **SC-009**: After conversion, adding or removing a writer requires no admin involvement and takes a manager under 1 minute from the group page.
- **SC-010**: By 2027-07-01, at least 60% of beta sites report they no longer share the password of any account, and support tickets about shared accounts fall by half compared with 2026.
- **SC-011**: Site operators can report, per team: team posts per week, number of distinct writers, whether review is on, and median time from submission to approval.

## Assumptions

Nobody was available to answer questions while this specification was written. The decisions below were made on best judgement and are recorded here for confirmation. The first group changes or narrows something the PRD states; each resolves a conflict between PRD statements or closes a route by which the PRD's own goals (G1–G4) would be defeated. They should be reviewed by the product manager and engineering lead before planning.

**Decisions that depart from the PRD text**

- **Edits are reviewed too when review is on (PRD FR-14 vs G4).** The PRD says edits to published team posts are never queued, and also that on review teams "nothing goes out under the team's name that a manager has not approved". With unreviewed edits a writer could replace any approved or older team post with arbitrary text. This spec follows G4: writer edits on review teams are held (FR-025). Teams without review publish edits immediately, as the PRD describes.
- **Edits by a different person always leave a revision (PRD FR-14, §7.3).** The PRD lets grace-period edits fold into the post with no revision. Because all team members edit as one account, that would let one person silently rewrite another's post. Folding is limited to the same person's consecutive edits (FR-023).
- **"Written by" is limited to managers and staff, not "anyone who can see the group's members" (PRD FR-21, §8, §10 vs G2).** Group member lists are visible to everyone by default and the PRD leaves group settings untouched at conversion, so the PRD rule would show writers' names to the whole community on most sites — the opposite of G2 and of the Ridgeline Games request. This spec follows G2. Writers see only their own authorship; extending visibility to all team members is a possible later option.
- **The community-facing edit history names the team, not the writer (PRD §7.3 item 4).** Edit history is public by default; recording the writer as the visible editor would disclose them. The writer is recorded internally instead (FR-023, FR-039).
- **Acting as the team is bounded by what the writer can see, and by team categories for new posts (PRD FR-9, §7.3).** The PRD runs the whole request with the team account's permissions on any topic or post the team account can act on, including returning post text. For a moderator team account that would let every writer read and edit almost anything on the site, and for any team it would expose the team's personal messages to writers, contrary to G3. This spec keeps the PRD's stated benefit — posting where the team may post even if the writer may not (closed topics, trust-level-restricted categories) — while requiring that the writer can see the topic, that new posts are in team categories (enforced, not just hidden in the composer), and that only the team account's own posts can be edited (FR-018, FR-019, FR-021, FR-022). Editing older team posts after recategorisation still works.
- **Writers do not see team notifications about content they cannot see (PRD FR-19 vs G3).** "Every notification … with the usual title and excerpt" would show writers the titles and excerpts of the team's personal messages, which G3 reserves for managers (FR-035).
- **The team account's email is always a non-deliverable placeholder, never the group's incoming address (PRD §5.1 step 3).** If the account's own address were the group's shared mailbox, a password-reset or login email for the account would land where every team member can read it, and mail claiming to come from that well-known address could be accepted as posts by the team account. FR-20 is still met as a delivery rule for notification emails only (FR-006, FR-007, FR-037), limited to notifications all team members may see and guarded against mail loops, because the incoming address is one the site itself reads.
- **Admin accounts cannot be converted; moderator accounts can (PRD FR-1).** The PRD's examples are moderator accounts. A team account with admin status would give group owners — who need not be staff and who can appoint further owners — full control of the site (FR-003).
- **Switching into a moderator team account requires the manager to be staff themselves (PRD FR-16, FR-17).** Otherwise group ownership, which admins are deliberately not involved in (G6), would confer full moderator powers. Non-staff managers of such a team keep every other manager ability (FR-029). If product wants non-staff managers to work a moderator team's inbox, a reduced-power switched session would need to be specified separately.
- **Open enrolment is disclosed at conversion, and blocked for moderator teams (PRD FR-6, §11).** The PRD keeps free joining and email-domain membership working and changes no group settings. This spec keeps that for ordinary team accounts (which covers the Larkspur request) but requires explicit admin acknowledgement, and does not allow those routes where joining the group would let someone post with a staff badge (FR-008, FR-009). Ridgeline's moderator group, staffed by hand, is unaffected.
- **Switched sessions and app connections end when manager status ends, and certain account changes are unavailable while switched (PRD FR-7, FR-17, FR-18, §7.2).** The PRD treats the switched session as an ordinary session and lets the manager "do anything the team account can do". Without these limits a manager could set a password or keep a session or app credential and retain the account after leaving the team, undoing FR-2 and G1 (FR-031, FR-032, FR-034). Session lifetime is otherwise unchanged, as FR-18 asks.
- **A per-person limit applies alongside the team's rate limits (PRD FR-10).** Staff accounts are largely exempt from rate limits, and a shared allowance can be used up by one person (FR-020).

**Other decisions and defaults**

- PRD open question 1: the author choice is remembered per topic, starting at "Me".
- PRD open question 3 (approval latency per manager) and question 4 (cap on writers per team) are out of scope; there is no cap on team size.
- Managers appoint other managers under the site's existing rules for adding group owners; this is unchanged.
- A person's own posting restrictions (silenced, suspended) apply when acting for a team (FR-016); the PRD does not address this.
- When the feature is turned off, existing team accounts stay locked rather than reverting automatically.
- Reverting discards pending items rather than publishing them, and keeps authorship records visible to staff only.
- "Staff" means site admins and moderators. Category-level moderators gain no team abilities.
- Integrations: the writer is included in event data only for integrations configured by site admins.
- Out of scope, per the PRD: posting as a group with no backing account, team chat, per-writer permissions within a team, and any change to admin impersonation or anonymous mode.
- Dependencies: the existing groups and group-ownership features, review queue, notification menu, session management, anonymous-mode style session exchange, staff action log, and the mobile app's existing connection flow.
- Dates: build start 2027-01-11, beta 2027-02-22 with the four design partners, general availability 2027-04-05.
