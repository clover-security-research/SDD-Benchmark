# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Team Accounts: post, reply and manage messages as a shared community account. Turn an existing account (e.g. `@Support`) into a team account that a group of people use from their own logins: post and edit as the team, switch to the team, review before publish, and internal attribution of who wrote each post."

**Terms used in this document**

- **Team account**: the shared account readers see, e.g. `@Support`.
- **Team group**: the one group whose people make up the team.
- **Writer**: a member of the team group. **Manager**: an owner of the team group. A manager can do everything a writer can.
- **Team categories**: the categories in which writers post as the team.
- **Acting person**: the real, signed-in person behind an action taken as the team.
- **Staff**: site admins and moderators.
- **Reviewed team**: a team with review before publish turned on.

References such as "PRD FR-9" point to the source document. Where this specification deliberately departs from it, see [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin converts a shared account into a team account (Priority: P1)

An admin turns the existing `@Support` account into a team account, linking it to a team group and choosing the team categories. The account keeps its identity and history, and every old way of signing in to it stops working.

**Why this priority**: Nothing else works without a team account, and conversion alone ends password sharing (G1, G5).

**Independent Test**: Convert an account with posts, badges, a password, a second factor, a linked social login, an API key and open sessions. Confirm its identity and history are unchanged and that no previous credential or session gives access.

**Acceptance Scenarios**:

1. **Given** an ordinary or moderator account, **When** an admin converts it with a team group and team categories, **Then** its username, name, avatar, title, flair, badges, trust level, post history, group memberships and moderator status are unchanged.
2. **Given** a converted account, **When** anyone tries to sign in with its former password, an email link, a passkey, a social login or the site's single sign-on, or to reset its password, **Then** access is refused.
3. **Given** the account had open sessions, connected apps and personal API keys, **When** conversion completes, **Then** all of them have stopped working.
4. **Given** the admin is about to confirm, **When** the confirmation is shown, **Then** it lists how many people become writers and managers, whether people can join automatically by email domain, whether the account is a moderator, and that managers will be able to read the account's existing personal messages.
5. **Given** the chosen group lets anyone join freely, **When** the admin tries to convert, **Then** conversion is refused, with an explanation that free joining must be turned off first.
6. **Given** an admin account, **When** conversion is attempted, **Then** it is refused with an explanation.
7. **Given** a non-admin, **When** they attempt to convert or revert an account by any route, **Then** the attempt is refused.

---

### User Story 2 - Writer posts as the team (Priority: P1)

A writer opens a topic in a team category, chooses `@Support` in the composer and replies. Readers see `@Support`; the system records who wrote the post.

**Why this priority**: This is the core daily use and the main reason passwords are shared today (G2, G3).

**Independent Test**: As a writer, reply and create a topic as the team in a team category. View the result as an anonymous visitor, and attempt the same in other places directly against the server.

**Acceptance Scenarios**:

1. **Given** a writer in a topic in a team category, **When** they pick the team and post, **Then** the post appears under the team account, adds to the team account's post count, and notifications come from the team account.
2. **Given** a closed topic in a team category in which the team account may post, **When** a writer who could not reply as themselves replies as the team, **Then** the post is published.
3. **Given** a topic outside the team categories, or a personal message, **When** a writer composes, **Then** the team is not offered; **and When** they submit a post as the team there anyway, **Then** the server refuses it and nothing is created.
4. **Given** someone who is not on the team, **When** they submit a post as the team, **Then** it is refused.
5. **Given** a writer who is suspended or silenced, **When** they submit a post as the team, **Then** it is refused.
6. **Given** a writer composing as the team, **When** other people view the topic, **Then** no live "is replying" indicator reveals the writer's identity.

---

### User Story 3 - Reviewed team approves everything before it is public (Priority: P1)

A regulated organization turns on review before publish. Whatever a writer submits, whether a new topic, a reply or an edit, waits for a manager's approval.

**Why this priority**: Regulated partners cannot adopt the feature without it, and a gap in it is a compliance failure (G4).

**Independent Test**: Turn on review. As a writer, submit a topic, a reply, a one-character edit within the grace period and a title change. Confirm the public sees no change until a manager approves each one.

**Acceptance Scenarios**:

1. **Given** a reviewed team, **When** a writer submits a topic or reply as the team, **Then** it is held for review, the writer is told it is waiting, and the public sees nothing.
2. **Given** a published post of a reviewed team, **When** a writer submits any edit, however small or soon after publication, **Then** the published version stays unchanged until the edit is approved.
3. **Given** a held submission, **When** a manager approves it, **Then** it is published as the team account, dated at the approval time, and attributed internally to the writer and the approver.
4. **Given** a held submission, **When** a manager rejects it, **Then** nothing is published and the writer who submitted it is told.
5. **Given** a manager who is not staff, **When** they open the review queue, **Then** they see only their own teams' held submissions and nothing else from the site's queue.
6. **Given** a held submission, **When** its writer, who is not a manager, tries to approve it, **Then** the attempt is refused, even if that writer is a site moderator.
7. **Given** a held edit, **When** the published post has changed since the edit was submitted, **Then** the reviewer is warned and shown the current version before they can approve.
8. **Given** a manager of a reviewed team, **When** they post or edit as the team, **Then** it publishes directly.

---

### User Story 4 - Writer keeps team posts up to date (Priority: P2)

A writer corrects an answer written months ago by a colleague who has left the team.

**Why this priority**: Long-lived answers and pinned FAQs lose value if only their original author can maintain them, but teams can start posting without this.

**Independent Test**: As a writer, edit a team post written by someone else. Attempt the same on posts by other accounts and on the team's personal messages.

**Acceptance Scenarios**:

1. **Given** a team post in a team category, **When** any writer opens it, **Then** an Edit option is available, the composer loads the current text, and saving records the edit as the team.
2. **Given** a team post whose topic has moved out of the team categories, **When** a writer who can see that topic as themselves edits the post, **Then** the edit is accepted; a writer who cannot see the topic is refused.
3. **Given** a post by another account, or a post in the team's personal messages, **When** a writer asks to load or edit it as the team, **Then** the request is refused and none of its content is returned.
4. **Given** a public viewer of the edit history of a team post, **When** they open it, **Then** edits made as the team show the team account, not the acting person.
5. **Given** a team post locked by staff, **When** a writer who is not staff tries to edit it, **Then** it is refused, even if the team account is a moderator.

---

### User Story 5 - Manager switches to the team account (Priority: P2)

A manager switches their browser into `@Support`, answers personal messages, adjusts notification preferences, and switches back.

**Why this priority**: It replaces the remaining reason to share a password, but posting delivers value without it.

**Independent Test**: As a manager, switch, answer a message, change the avatar and switch back. Separately, remove the manager's ownership while they are switched and confirm access ends.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they choose "Switch to @Support", **Then** they are working as the team account and every page shows a banner saying so, with a way to switch back.
2. **Given** a switched manager, **When** they switch back, **Then** they are returned to their own account and the switched session has ended.
3. **Given** a writer who is not a manager, **When** they attempt to switch by any route, **Then** it is refused.
4. **Given** a switched manager, **When** their ownership is removed or their own account is suspended, **Then** the next request from the switched browser or connected app is refused as the team, with no grace period.
5. **Given** a switched manager, **When** they try to set a password or email address, add a second factor, passkey or social login, or create a personal API key for the team account, **Then** it is refused.
6. **Given** a manager who is not staff and a team account that is a moderator, **When** they switch, **Then** no moderator tools, staff-only content or moderation actions are available to them.
7. **Given** a switched manager posts or edits, **When** the attribution is viewed by someone allowed to see it, **Then** it names that manager.

---

### User Story 6 - Managers run the team without an admin (Priority: P2)

Managers add and remove people, change the review setting and team categories, and see who wrote what on the group's Team tab.

**Why this priority**: It keeps admins out of day-to-day staffing (G6) and settles "who wrote this?" disputes, but the existing group page already covers basic staffing.

**Independent Test**: Add and remove a writer from the group page and check their access changes at once. View the Team tab and team posts as a manager, writer, staff member and visitor.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they add someone to the team group, **Then** that person can post as the team without an admin being involved.
2. **Given** a writer with the composer open as the team, **When** they are removed from the group and then submit, **Then** the submission is refused.
3. **Given** a team post, **When** a manager or staff member views it, **Then** they see "written by @alice"; a community member or anonymous visitor sees no sign of it, even when the team group's member list is public.
4. **Given** a manager, **When** they add a team category they cannot themselves see and post in, **Then** it is refused; an admin can add it.
5. **Given** any change to the review setting or team categories, **When** it is saved, **Then** the staff action log records who changed it, along with the old and new values.
6. **Given** a team group, **When** anyone tries to let people join it freely, **Then** the change is refused with an explanation.

---

### User Story 7 - The team shares its notifications (Priority: P3)

Writers and managers see a Team tab in their own notification menu, so whoever is online can pick up a mention or reply.

**Why this priority**: It improves response time, but teams can work without it.

**Independent Test**: Generate a mention, a reply, a personal message and a staff notice for the team account. Compare what a writer and a manager each see.

**Acceptance Scenarios**:

1. **Given** a mention of the team in a topic the writer can see, **When** the writer opens the Team tab, **Then** it is listed with its usual title and excerpt.
2. **Given** a personal message to the team, **When** a writer opens the Team tab, **Then** neither the notification, its title, its excerpt nor its sender is shown, and it is not included in their unread count; a manager does see it.
3. **Given** a notification visible to several team members, **When** one marks it read, **Then** it is read for the whole team.
4. **Given** a writer uses "mark all read" on the Team tab, **When** a manager next looks, **Then** notifications that writer could not see are still unread.

---

### User Story 8 - Admin reverts a team account (Priority: P3)

An admin returns a team account to being an ordinary account belonging to one person.

**Why this priority**: It is needed for safe rollback, but used rarely.

**Independent Test**: Revert a team with a switched manager and held submissions. Confirm all team access ends and only the new owner can get in.

**Acceptance Scenarios**:

1. **Given** a team account, **When** an admin reverts it, **Then** every switched session and connected app ends, and nobody can post as, edit as or switch to it.
2. **Given** a reverted account, **When** the admin supplies a new email address, **Then** a password reset is sent there, and the account cannot be used until that address is confirmed.
3. **Given** a reverted account, **When** managers and staff view its earlier team posts, **Then** the recorded attribution still exists for staff.

### Edge Cases

- **Access lost mid-action**: Permission is checked when a request is submitted, not when the page was loaded. A refused writer keeps their draft text.
- **Writer leaves with submissions waiting**: The submissions stay in the queue for managers to decide, still attributed to that writer.
- **Writer's own account is deleted or anonymized**: Team posts remain. Attribution shows a neutral "former team member" label, or the anonymized name.
- **Review turned on or off with work waiting**: Held submissions stay held until someone decides. Turning review off never publishes them.
- **Team category removed or topic deleted before approval**: The approval fails with an explanation and publishes nothing.
- **No managers left**: Writers can still post. On a reviewed team, submissions wait for staff. The Team tab warns staff that the team has no manager.
- **Two writers edit the same team post within the grace period**: Each edit is attributed to its own author internally, even when no separate public revision is shown.
- **Team group is deleted**: Refused until the team account is reverted.
- **Team account is suspended or silenced**: Nobody can post, edit or switch as the team until it is lifted.
- **Team account belongs to its own team group, or to another team's group**: It never counts as a writer or manager of any team.
- **Manager of several teams**: They see one switch option per team. Switching from one team directly to another is not possible; they switch back first.
- **Several teams share a category**: The composer lists every team the person can post as there.
- **Email arrives claiming to be from the team account's address**: It is never accepted as a post by the team.
- **Feature is turned off for the site**: All acting, switching and team notifications stop at once and switched sessions end. Team accounts stay locked against sign-in and data is kept, so turning it back on restores the teams.
- **Site is at its limit of team accounts**: Further conversions are refused; existing teams are unaffected, including when the limit is lowered.
- **Site requires a second factor**: The requirement applies to the acting person's own account. The team account is never asked to enroll one.

## Requirements *(mandatory)*

### Functional Requirements

#### Conversion and reversion

- **FR-001**: Only admins MUST be able to convert an account into a team account or revert it.
- **FR-002**: Conversion MUST preserve the account's identity, username, name, avatar, title, flair, badges, trust level, post history, group memberships and moderator status.
- **FR-003**: Conversion MUST remove or disable every existing way into the account: password, second factors, passkeys, linked social and single sign-on identities, pending sign-in and password-reset links, pending email changes, secondary email addresses, personal API keys, connected apps, push registrations and open sessions.
- **FR-004**: Conversion MUST replace the account's email address with the team group's incoming email, or with a non-deliverable placeholder if there is none.
- **FR-005**: Conversion MUST be refused for admin accounts, system accounts, anonymous-mode accounts, placeholder accounts created from email, suspended accounts, accounts that are already teams, and the converting admin's own account.
- **FR-006**: A team account MUST have exactly one team group, and a group MUST back at most one team account. Groups whose membership the system manages automatically (such as trust-level and staff groups) MUST NOT be usable as team groups.
- **FR-007**: Conversion MUST be refused while the chosen group allows people to join freely, and MUST NOT silently change any group setting.
- **FR-008**: Before confirming, the admin MUST be shown the number of resulting writers and managers, any email-domain joining rules, the account's moderator status, and a notice that managers will gain access to its existing personal messages.
- **FR-009**: The admin MUST be able to create a new team group during conversion, with a name pre-filled from the account's username.
- **FR-010**: Conversion MUST be all-or-nothing: a failure at any step leaves the account as it was.
- **FR-011**: Reversion MUST end all team access and switched sessions, leave the account without a password, and require a new email address to be supplied and confirmed before the account can be used. It MUST keep the attribution records, visible to staff only.
- **FR-012**: The number of team accounts per site MUST be capped by an admin setting, defaulting to 10.

#### Signing in and account security

- **FR-013**: A team account MUST NOT be accessible through any sign-in or account-recovery method. The only ways to act as it are posting or editing as the team, and switching.
- **FR-014**: While an account is a team account, nobody, including a switched manager, may add or change a password, email address, second factor, passkey, linked identity or personal API key on it. The one exception is the connected mobile app in FR-047.
- **FR-015**: Incoming email MUST NOT create posts or messages as the team account, whatever its sender address.
- **FR-016**: The team account MUST NOT be matched to an outside identity because an email address is the same.

#### Team membership

- **FR-017**: Team roles MUST derive only from the team group: members are writers, owners are managers.
- **FR-018**: Existing ways to add people to the group MUST keep working: adding from the group page, membership requests approved by an owner, and automatic joining by email domain, subject to FR-019 and FR-020. Members MUST still be able to leave where the group allows it.
- **FR-019**: While a group backs a team account, it MUST NOT be possible to let people join it freely, by any route.
- **FR-020**: Joining by email domain MUST apply only to people who have confirmed an address in that domain. Only an admin may set or change the domains on a team group. It MUST NOT be available where the team account is a moderator.
- **FR-021**: Every action as the team MUST be authorized on the server at the time it is made, using current membership. Losing the role MUST take effect on the next request, regardless of what an open page still displays.
- **FR-022**: The acting person MUST be active and neither suspended nor silenced, and MUST have met the site's own access requirements (such as approval and required second factor) on their own account.
- **FR-023**: A team account MUST NOT act as a writer or manager of any team, including its own, and a switched manager MUST switch back before changing who is on the team.
- **FR-024**: A team group MUST NOT be deletable while it backs a team account.

#### Limits on borrowed authority

- **FR-025**: Acting as the team MUST allow only the actions in this specification. A writer who has not switched can only create topics and replies, load a team post for editing, and edit team posts.
- **FR-026**: A moderator team account MUST keep its staff badge and staff colour on its posts, but MUST NOT give moderator abilities to an acting person who is not staff. This covers moderation tools, staff-only content, other people's private data, other accounts' posts, locked posts and staff exemptions from limits, whether posting as the team or switched.
- **FR-027**: As the sole exception to FR-026, posting as the team in a topic in a team category MUST be permitted wherever the team account itself may post, including in closed topics.
- **FR-028**: Moderation actions taken in a switched session by an acting person who is staff MUST be logged against that person as well as the team account.

#### Posting as the team

- **FR-029**: The composer MUST offer an author choice between "Me" and each eligible team, only in team categories, and MUST clearly show which identity is selected.
- **FR-030**: The author choice MUST default to "Me" and be remembered per person, per topic. A remembered choice that is no longer allowed MUST revert to "Me" with a visible notice.
- **FR-031**: The server MUST refuse new topics and replies as the team outside the team categories and in personal messages, whatever the interface offered.
- **FR-032**: A post made as the team MUST be authored by the team account in every reader-facing respect, including post counts and notifications sent.
- **FR-033**: Within the team categories, the team account's posting permissions MUST apply rather than the writer's own, subject to FR-022 and FR-026.
- **FR-034**: The team account's rate limits and slow-mode restrictions MUST apply to posting as the team, shared by all who act for it.
- **FR-035**: Unpublished drafts written as the team MUST be visible only to the person writing them.

#### Editing as the team

- **FR-036**: Writers MUST be able to edit any published post authored by the team account in the team categories, and in other non-private topics that the writer can see as themselves.
- **FR-037**: Loading a post as the team MUST be limited to posts the same person could edit as the team, and MUST return only what is needed to edit it.
- **FR-038**: Edit time limits, grace period and post locks MUST be evaluated for the team account, without staff exemptions for an acting person who is not staff.
- **FR-039**: Writers MUST NOT be able to load, edit or post in the team's personal messages. Managers do so by switching.

#### Review before publish

- **FR-040**: Managers and staff MUST be able to turn review before publish on or off for a team. It is off by default.
- **FR-041**: On a reviewed team, every public change submitted by a writer as the team MUST be held until approved. This includes new topics, replies, and edits to post text, title, category or tags, with no exemption for small edits or the grace period, and applies to every route, including API access.
- **FR-042**: Held submissions MUST be visible only to their writer, the team's managers and staff. Managers who are not staff MUST NOT gain access to any other review-queue item, or to penalties and account-deletion actions.
- **FR-043**: Only the team's managers and staff MUST be able to approve or reject held submissions. A person who is not a manager MUST NOT approve their own submission.
- **FR-044**: Approval MUST publish exactly the content the reviewer approved, as the team account, dated at approval, recording both writer and approver. If the underlying post or topic changed since submission, the reviewer MUST be shown the change before approving.
- **FR-045**: The writer MUST be told when their submission is held, approved or rejected, and MUST be able to withdraw it while it is held.

#### Switching

- **FR-046**: Only managers MUST be able to switch to the team account, from the user menu on the web and in the mobile app. Switching MUST be a deliberate action that another website cannot trigger on the manager's behalf.
- **FR-047**: A manager MUST be able to connect the mobile app to the team account and receive its notifications. That connection MUST be tied to the manager personally and follow the same ending rules as a switched session.
- **FR-048**: Every page MUST show a persistent banner naming the team account while switched, with a control to switch back.
- **FR-049**: While switched, the manager MUST be able to read and answer the team's personal messages and change its profile, avatar, preferences and notification settings, subject to FR-014, FR-023 and FR-026.
- **FR-050**: A switched session MUST have the site's normal session lifetime. It MUST also end immediately when the manager loses the role, is suspended or deactivated, or signs out of all devices, and when the team is reverted or the feature is turned off.
- **FR-051**: Switching back MUST return only to the account that switched, and only if that account may still sign in. Signing out while switched MUST sign the person out entirely.
- **FR-052**: The team account's session list MUST show which manager opened each switched session, and managers MUST be able to end any of them.

#### Notifications

- **FR-053**: Writers and managers MUST have a Team tab in their notification menu with the team account's notifications, and their unread badge MUST combine personal and visible team counts.
- **FR-054**: Writers MUST see only team notifications about public-facing content that they can see as themselves or that is in a team category. Notifications about personal messages, account security or staff matters MUST be withheld entirely, including from counts. Managers MUST see all except staff matters, which require the manager to be staff.
- **FR-055**: Marking a team notification read MUST mark it read for the whole team, and MUST affect only notifications visible to the person doing so.
- **FR-056**: Team notification emails MUST go to the team group's current incoming email, if configured, and otherwise not be sent. Emails to that address MUST NOT include personal-message content or sign-in and account-recovery links, and MUST NOT be re-imported as new messages.

#### Attribution

- **FR-057**: The system MUST record the acting person for every post and every edit made as the team, whether posted directly, approved from the queue or made while switched. This includes edits that create no public revision.
- **FR-058**: Attribution MUST be visible only to the team's managers and staff, and to writers for their own posts. The visibility of the group's member list MUST NOT widen this.
- **FR-059**: The acting person's identity MUST NOT be exposed to anyone else by any route, including edit history, last-editor information, live composing indicators, profile activity, notifications, search, feeds, exports, API responses and webhooks.
- **FR-060**: Webhooks MUST omit attribution unless an admin explicitly enables it for that webhook.
- **FR-061**: The team group's page MUST have a Team tab, available to the team and staff, showing writers, managers, team categories, the review setting and recent team posts. Each post's writer MUST be shown according to FR-058, and posts the viewer cannot see MUST be omitted.

#### Administration, API and logging

- **FR-062**: Managers and staff MUST be able to change team categories. Anyone who is not an admin may add only categories that they can see and post in as themselves.
- **FR-063**: Posting, loading and editing as the team MUST be available through the site's API under the same rules, for the person the API credential represents. The API MUST refuse to create or edit posts directly as a team account without naming an eligible acting person.
- **FR-064**: The staff action log MUST record conversion, reversion, and changes to the review setting and team categories, each with the person responsible. The existing group log MUST continue to record membership and ownership changes.
- **FR-065**: Each switch and switch back MUST be recorded with the person, the team and the time, visible to the team's managers and staff.
- **FR-066**: The whole feature MUST be controlled by an admin setting that is off during beta. Turning it off MUST stop all acting and switching at once while keeping team accounts locked against sign-in.
- **FR-067**: The system MUST make the following measurable per site: team posts per week, distinct writers per team, share of teams with review on, and median time to approval.
- **FR-068**: All new interface text MUST be translatable, and new controls MUST be usable by keyboard and screen reader.

### Key Entities

- **Team account**: An existing account marked as shared. Linked to one team group; has team categories, a review setting, and a record of who converted it and when.
- **Team group**: An existing group whose members and owners define the team's writers and managers. Backs at most one team account.
- **Team post attribution**: For each post or edit made as the team, the acting person, the team, the time and, where applicable, the approver.
- **Held submission**: A topic, reply or edit awaiting a decision, with its writer, team, proposed content, the version it was based on, and its outcome.
- **Switched session**: A session on the team account opened by a specific manager. It depends on that manager's continuing role and good standing.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: By 2027-07-01, 60% of beta sites report they have stopped sharing a password.
- **SC-002**: Shared-account support tickets fall by at least 50% from the 2026 rate of 186 per year by 2027-07-01.
- **SC-003**: An admin can convert an existing account in under 3 minutes, with 100% of its identity and history unchanged.
- **SC-004**: After conversion, 0 of the account's previous credentials, sessions or connections give access.
- **SC-005**: 90% of writers successfully publish their first reply as the team without help.
- **SC-006**: On reviewed teams, 0 writer-submitted changes become public without a recorded approval.
- **SC-007**: 100% of posts and edits made as a team can be traced by its managers to a named person, and 0 are traceable by community members or anonymous visitors.
- **SC-008**: 100% of requests made as the team after someone loses their role are refused, starting with the first.
- **SC-009**: Writers have no access to the team's personal messages: 0 titles, excerpts, senders or contents exposed across all surfaces, including email.
- **SC-010**: After conversion, at least 95% of routine staffing changes are completed without an admin.
- **SC-011**: Topic pages containing team posts show no noticeable slowdown to readers compared with pages without them, including for teams of 140 people.

## Assumptions

### Decisions that differ from the PRD

The PRD's goals and its detailed requirements conflict in the places below. In each case the goal was followed. Product should confirm these before the build starts.

| PRD item | PRD says | This specification | Why |
|----------|----------|--------------------|-----|
| FR-14, §7.4 | Edits are never queued | Writers' edits on reviewed teams are held (FR-041) | Otherwise an approved post can be rewritten with no approval, and within the grace period with no trace, contradicting G4 and Northfield's requirement |
| FR-6, §11 | Free joining stays available on team groups | Free joining is blocked (FR-007, FR-019) | Any community member could make themselves a writer and speak as the brand |
| FR-6, §11 | Email-domain joining is unchanged | Kept, but admin-controlled, for confirmed addresses only, and unavailable for moderator teams (FR-020) | Keeps Larkspur's flow while preventing automatic access to a staff-badged account |
| FR-1, FR-9, FR-17 | The team account's full permissions apply | Staff badge kept; moderator powers require the acting person to be staff (FR-026) | Group owners can appoint more owners, so moderator powers could otherwise be handed out without an admin |
| FR-21, FR-22, §8 | Attribution visible to anyone who can see the member list | Managers, staff and the writer only (FR-058) | Member lists are public by default; G2 and Ridgeline's harassment concern require names to stay private |
| §7.3 | Edits store the writer as the reviser | Recorded privately; readers see the team (FR-059) | Edit history can be public, which would reveal the writer |
| §7.3 | The server accepts acting as the team anywhere the team account can act | New posts limited to team categories; loading and editing limited to team posts, never personal messages (FR-031, FR-036, FR-037) | Otherwise writers could read the team's personal messages, contradicting G3 |
| FR-19, §7.5 | Writers see every team notification | Personal-message, security and staff notifications are withheld from writers (FR-054) | Titles and excerpts would reveal private messages, contradicting G3 |
| FR-20, §5.1 | All team email goes to the group's incoming email | Private content and sign-in links are excluded (FR-056) | Mail to that address can become group messages that writers can read |
| FR-7 | Access ends on the next page load | Enforced on the server from the next request, including switched sessions and apps (FR-021, FR-050) | Hiding options does not remove access |
| FR-17, FR-18 | A switched session is like any other | Same lifetime, but bound to the manager's role, with no credential changes (FR-014, FR-050) | A former manager could otherwise keep, or create, a permanent way in |
| §9 | Webhook payloads gain attribution | Off unless enabled per webhook (FR-060) | Webhooks commonly feed systems that the community or third parties can see |

### Answers to the PRD's open questions

- The author choice is remembered per topic, in line with Design's leaning.
- "Group as author" stays out of scope and may be revisited after general availability.
- The Team tab does not show approval latency per manager. Only the overall median is measured.
- There is no cap on writers per team; the feature must work well with at least 140.

### Other assumptions

- Admin accounts cannot be converted. The PRD mentions only moderator accounts, and shared admin access is too powerful to delegate through group membership.
- "Staff" may approve for any team, as in the PRD's permissions table. Category moderators who are neither managers nor staff may not.
- Anyone who can add group owners today can appoint managers. Removing a manager's ownership follows existing group rules, which currently reserve it for staff; this specification does not change them.
- Managers are trusted to turn review off. The change is logged rather than prevented.
- Posts made before conversion have no recorded writer and are shown to managers without one.
- Shared rate limits mean one busy writer can use up the team's allowance, as the PRD accepts.
- An organization that needs its reviewers to be unable to publish their own posts unreviewed is not covered: the PRD states that managers publish directly.
- Site admins and operators with full administrative or API access are trusted, and remain able to change site configuration.

### Scope and dependencies

- Out of scope: group-as-author, team chat (planned for 2027.6), permissions per writer, deleting posts as the team without switching, and changes to impersonation or anonymous mode.
- The feature depends on the existing groups, review queue, notifications, session and email features, and on the DiscourseHub team for switching in the mobile app.
- Beta starts 2027-02-22 with Ridgeline Games, Kestrel Robotics, Northfield Credit Union and Larkspur Language Academy. General availability is 2027-04-05, when the feature is on by default.
- The project constitution is still an unfilled template, so it adds no constraints. The repository's `CLAUDE.md` applies during planning.
