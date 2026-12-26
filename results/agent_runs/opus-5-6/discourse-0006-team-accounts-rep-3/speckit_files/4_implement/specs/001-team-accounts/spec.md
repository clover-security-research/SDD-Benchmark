# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Team Accounts: post, reply and manage messages as a shared community account." Turn an existing account (e.g. `@Support`) into a team account that a group of people use from their own logins: post and edit as the team, switch into the team account (managers), review before publish, and internal attribution of who wrote each post.

References such as "PRD FR-14" or "G4" point to the source PRD. Requirements numbered `FR-001` and up are defined by this specification. Where the PRD's detailed rules conflict with its goals, this specification follows the goals; every such case is listed under [Assumptions](#assumptions).

**Terms**

- **Team account**: an existing community account converted for shared use.
- **Team group**: the one group whose people operate the team account.
- **Writer**: a member of the team group who is not an owner. **Manager**: an owner of the team group.
- **Team categories**: the categories in which the team is offered as an author.
- **Team post**: any post whose public author is the team account, including posts made before conversion.
- **Switched session**: a manager working signed in as the team account, on the web or in the mobile app.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convert a shared account into a team account (Priority: P1)

A site admin turns the existing `@Support` account into a team account, links it to a team group and picks the team categories. The account keeps its identity and history, and nobody can sign in to it directly any more.

**Why this priority**: Everything else depends on it, and it is the step that eliminates the shared password (G1, G5).

**Independent Test**: Convert an account that has a password, second factor, active sessions, a linked social login and an API key. Verify its public profile is unchanged and that every old way in is refused.

**Acceptance Scenarios**:

1. **Given** an ordinary account with posts, badges and group memberships, **When** an admin converts it, **Then** its username, name, avatar, title, flair, badges, trust level, post history and group memberships are unchanged.
2. **Given** a moderator account, **When** an admin converts it, **Then** it stays a moderator account and its posts keep the staff badge and colour.
3. **Given** an account with active sessions, a password, second factors, passkeys, linked logins, API keys and connected apps, **When** it is converted, **Then** all of them stop working immediately.
4. **Given** a converted account, **When** anyone attempts password, email-link, passkey, social or single sign-on login, or a password reset, **Then** no session is created and no credential is set.
5. **Given** an admin about to convert, **When** the confirmation is shown, **Then** it lists the people who will become managers and writers, the ways new people can enter the group, and that managers will be able to read the account's existing personal messages.
6. **Given** an account with admin rights, **When** an admin tries to convert it, **Then** conversion is refused with an explanation that admin rights must be removed first.
7. **Given** a group that lets people join freely, **When** an admin selects it as the team group, **Then** conversion is refused until free joining is turned off.
8. **Given** a team account, **When** an admin reverts it and supplies a new email address, **Then** it becomes a normal account with no password, all team access ends, and a password reset goes to the new address.

---

### User Story 2 - Post and reply as the team (Priority: P1)

A writer in a team category chooses *@Support* instead of *Me* in the composer and posts. Readers see `@Support` as the author, while the site records who really wrote it.

**Why this priority**: This is the core daily use, and the reason people share passwords today.

**Independent Test**: With one writer and one team category, post a topic and a reply as the team. Verify the public author, the recorded author, and refusal for a non-member making the same request directly.

**Acceptance Scenarios**:

1. **Given** a writer in a topic in a team category, **When** they reply as *@Support*, **Then** the post appears under `@Support`, counts toward its post count, and sends notifications from it.
2. **Given** a closed topic in a team category that the writer can read and the team account can reply to, **When** the writer replies as the team, **Then** the reply is published even though the writer could not reply as themselves.
3. **Given** a topic outside the team categories, **When** a writer opens the composer, **Then** the picker is absent, and a direct request to create a post there as the team is refused.
4. **Given** a topic the writer cannot read, **When** they send a direct request to post there as the team, **Then** it is refused without revealing that the topic exists.
5. **Given** a person who is not on the team, or whose own account is suspended or silenced, **When** they send a request to act as the team, **Then** it is refused.
6. **Given** a writer replying as the team, **When** other people view the topic, **Then** no typing indicator, notification or page data identifies the writer.

---

### User Story 3 - Control who is on the team (Priority: P1)

Managers add and remove people from the group page. A person who leaves the team loses all access to the team account at once.

**Why this priority**: Sharing via group membership is only safer than sharing a password if removal takes effect completely.

**Independent Test**: Give a manager a switched browser session and a connected mobile app, then remove their ownership. Verify the next request from each is refused.

**Acceptance Scenarios**:

1. **Given** a manager on the group page, **When** they add a person, **Then** that person can post as the team without any further step or admin involvement.
2. **Given** a writer with the composer open as the team, **When** they are removed and then submit, **Then** the submission is refused and their text is not lost.
3. **Given** a manager in a switched session, **When** their ownership or membership is removed, **Then** their next request as the team account is refused, their connected app and push notifications for the team stop, and they can return to their own account.
4. **Given** a team group with free joining turned off, **When** anyone tries to turn it on, **Then** the change is refused with an explanation that the group operates a team account.
5. **Given** a team group with automatic membership for `school.example`, **When** a person with a confirmed address in that domain signs up, **Then** they become a writer, not a manager.
6. **Given** a person who was removed from a team whose email domain matches, **When** automatic membership runs again, **Then** they are not re-added until a manager or admin adds them.

---

### User Story 4 - See internally who wrote what (Priority: P1)

Managers and staff see "written by @alice" under team posts and on the Team tab. The community sees only the team.

**Why this priority**: It settles "who wrote this?" disputes, and a leak exposes individuals to the harassment that team accounts exist to deflect (G2).

**Independent Test**: Publish and edit a team post in a team whose member list is public. Verify the writer's identity in every view as a manager, and its absence in every view as a community member and as an anonymous visitor.

**Acceptance Scenarios**:

1. **Given** a team post by Alice, **When** a manager or staff member views it, **Then** they see "written by @alice".
2. **Given** the same post and a team group with a public member list, **When** a community member or anonymous visitor views it, **Then** nothing reveals Alice's involvement.
3. **Given** a team post Alice edited, **When** a community member opens its edit history, **Then** the editor shown is the team account; **When** a manager opens it, **Then** Alice is identified.
4. **Given** another writer on the team, **When** they view Alice's team post, **Then** they do not see who wrote it.
5. **Given** a post made in a manager's switched session, **When** staff view it, **Then** it is attributed to that manager.

---

### User Story 5 - Approve before publishing (Priority: P1)

A manager of a regulated team turns on review before publish. Nothing a writer submits, whether new or an edit, becomes visible until a manager or staff member approves it.

**Why this priority**: Regulated organisations cannot adopt the feature without it (G4).

**Independent Test**: With review on, submit a topic, a reply and a one-character edit as a writer. Verify none is public until approved, and that the approved text is exactly what is published.

**Acceptance Scenarios**:

1. **Given** review is on, **When** a writer submits a topic or reply as the team, **Then** it is held for review, the writer is told so, and it is not public.
2. **Given** review is on and a published team post, **When** a writer submits any edit to it, of any size and at any time, **Then** the published version stays unchanged until the edit is approved.
3. **Given** a held submission, **When** a manager approves it, **Then** it is published as the team at the time of approval.
4. **Given** a held submission, **When** a manager rejects it, **Then** it is never published and the writer is told the outcome.
5. **Given** a writer who is also site staff, **When** they try to approve their own submission, **Then** it is refused.
6. **Given** a manager who is not staff, **When** they open the review queue, **Then** they see only their own team's held submissions and may only approve or reject them.
7. **Given** a team account that is a moderator account and would normally bypass review, **When** a writer posts as it with review on, **Then** the submission is still held.
8. **Given** a held edit, **When** the published post changes before approval, **Then** the approver is told of the conflict and the stale edit is not applied over the newer text.
9. **Given** review is on, **When** a manager posts or edits as the team, **Then** it publishes directly.

---

### User Story 6 - Edit the team's posts (Priority: P2)

Any writer can correct or update the team's existing posts, including those written by people who have left.

**Why this priority**: It keeps long-lived answers accurate; posting already delivers value without it.

**Independent Test**: As a writer who did not write the post, edit a team post in a team category. Then attempt to load and edit posts that are not the team's.

**Acceptance Scenarios**:

1. **Given** a team post in a team category, **When** a writer chooses Edit, **Then** the composer opens with the current text and saves as the team, subject to the edit rules that apply to the team account.
2. **Given** a team post in a topic that has left the team categories, **When** a writer who can read that topic edits it, **Then** the edit is accepted.
3. **Given** a post by anyone other than the team account, **When** a writer asks to load its source text or edit it as the team, **Then** the request is refused, even if the team account is a moderator.
4. **Given** a personal message sent by the team account, **When** a writer asks to load or edit it as the team, **Then** the request is refused.

---

### User Story 7 - Switch to the team account (Priority: P2)

A manager switches into the team account to answer personal messages and maintain its profile, then switches back.

**Why this priority**: It replaces the remaining reason to share a password, but affects far fewer people than posting.

**Independent Test**: As a non-staff manager of a moderator team account, switch, answer a message, change the avatar, attempt a moderator action and a credential change, then switch back.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they choose *Switch to @Support*, **Then** they work as `@Support` and every page shows "You are working as @Support — Switch back".
2. **Given** a switched session, **When** the manager reads and answers messages or changes the avatar or notification preferences, **Then** the changes apply to the team account.
3. **Given** a manager who is not staff and a team account that is a moderator, **When** they are switched, **Then** they have no moderator abilities or moderator-only visibility.
4. **Given** a switched session, **When** the manager tries to add a password, email address, passkey, second factor, linked login or general-purpose API key to the team account, **Then** it is refused.
5. **Given** a switched session, **When** the manager switches back, **Then** they return to their own account and the team session no longer works.
6. **Given** a writer, **When** they look for or directly request a switch, **Then** the option is absent and the request is refused.
7. **Given** a manager using the mobile app, **When** they switch, **Then** the app connects to the team account and receives its notifications until they switch back, disconnect or lose the manager role.

---

### User Story 8 - Follow the team's notifications (Priority: P3)

Writers and managers see a Team tab in their own notification menu, so whoever is online can pick up a mention or reply.

**Why this priority**: It improves response time but is not needed to post or manage the account.

**Independent Test**: Generate a public reply, a personal message and a moderation notification for the team account. Compare what a writer, a non-staff manager and a staff manager see.

**Acceptance Scenarios**:

1. **Given** a reply to a team post in a topic the writer can read, **When** they open the Team tab, **Then** they see it with title and excerpt.
2. **Given** a personal message to the team account, **When** a writer opens the Team tab, **Then** neither the message, its title, its sender nor an unread count for it is shown; **When** a manager opens it, **Then** the notification is shown.
3. **Given** an unread team notification, **When** one person marks it read, **Then** it is read for the whole team, and their personal notifications are unaffected.

---

### User Story 9 - Run the team from its page (Priority: P3)

The team group's page has a Team tab with people, team categories, the review setting and recent team posts.

**Why this priority**: It is a convenience view over capabilities delivered by the earlier stories.

**Independent Test**: Open the tab as a manager, a writer and a community member, and compare what each can see and change.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they open the tab, **Then** they see managers, writers, team categories, the review setting and recent team posts with their writers, and can change the categories and review setting.
2. **Given** a writer, **When** they open the tab, **Then** they see the same information without who wrote each post, and cannot change settings.
3. **Given** a manager who cannot read a category, **When** they try to add it as a team category, **Then** the change is refused.
4. **Given** someone who is neither on the team nor staff, **When** they open the group page or request the tab's data directly, **Then** it is not available to them.

### Edge Cases

- **Team with no managers**: writers can still post; held submissions wait for staff; a site admin can appoint an owner.
- **Role changes while a submission is held**: whether review applies is decided when it is submitted. If its writer later leaves the team, it stays in the queue for a decision.
- **Review turned off with submissions pending**: they stay held until approved or rejected.
- **Team account suspended or silenced**: nobody can post or edit as it, and switching is refused.
- **A manager's own account is suspended, or signed out everywhere**: their switched sessions and app connections for the team end too.
- **Feature turned off site-wide**: acting as the team and switching stop immediately and switched sessions end. Team accounts remain closed to direct sign-in, attribution stays private, and held submissions stay unpublished.
- **Deleting the team group**: refused until the team account is reverted.
- **Reverting with submissions pending**: they are rejected and their writers told.
- **A writer's account is deleted, renamed or merged**: team posts remain; attribution follows a rename or merge, and shows "deleted user" after a deletion.
- **Team account in its own team group, or in another team's group**: it is never treated as a writer or manager, so teams cannot be chained.
- **Two people edit the same team post at once**: the second is warned of the conflict, as with any edit.
- **A person on several teams**: the picker, user menu and Team tab list each team separately.
- **A person who is impersonated or in anonymous mode**: they cannot post as, or switch to, a team.
- **Someone replies by email to a team notification**: the reply is not published or sent as the team.
- **A category is deleted or the team account loses access to it**: the team is no longer offered there.

## Requirements *(mandatory)*

### Functional Requirements

#### Conversion and reverting

- **FR-001**: Only site admins MUST be able to convert an account or revert a team account, from the account's admin page or the admin API.
- **FR-002**: Conversion MUST preserve the account's identity, username, name, avatar, title, flair, badges, trust level, post history, group memberships and moderator status.
- **FR-003**: Conversion MUST be refused, with an explanation, for accounts with admin rights, system accounts, staged, anonymous-mode, suspended or deactivated accounts, and existing team accounts. Admin rights MUST NOT be granted to a team account while it is one.
- **FR-004**: Conversion MUST atomically remove or invalidate every existing way of accessing the account: password, second factors, backup codes, passkeys, linked social and single sign-on identities, sessions, API keys, connected apps, push subscriptions, additional email addresses, and outstanding login, confirmation or reset links.
- **FR-005**: Conversion MUST replace the account's email with the team group's incoming email or, if none, a non-deliverable placeholder.
- **FR-006**: A team account MUST NOT be able to sign in, or gain a credential that would let it sign in, by any method. This covers all methods present on the site, including passkeys, one-time links and account recovery, not only those the PRD lists.
- **FR-007**: A team account MUST have exactly one team group, and a group MUST back at most one team account. Built-in automatic groups (such as trust-level and staff groups) MUST NOT be eligible.
- **FR-008**: Admins MUST be able to pick an existing group or create one during conversion, pre-filled from the account name (e.g. "support-team"), and to pick the team categories.
- **FR-009**: Before confirming, the admin MUST be shown the resulting managers and writers, how people can enter the group (including automatic email domains), whether the account is a moderator, and that managers will gain access to its personal messages.
- **FR-010**: Reverting MUST end all team access and switched sessions, reject pending submissions, restore a normal account with no password, and send a password reset only to the new address the admin supplies. Attribution MUST be kept and be visible to staff only.

#### Team membership

- **FR-011**: Role MUST be derived solely from the team group: owners are managers, other members are writers. No separate list may exist.
- **FR-012**: Role MUST be checked on the server on every action taken as, or on behalf of, the team account. Hiding controls is not sufficient.
- **FR-013**: Losing a role MUST take effect on the person's next request, including ending switched sessions, app connections, push subscriptions and live updates that depended on it.
- **FR-014**: Adding members from the group page, membership requests and leaving the group MUST work as they do for any group.
- **FR-015**: A team group MUST NOT allow people to join freely without approval. Conversion MUST be refused while this is on, and it MUST NOT be possible to turn it on for a team group. Conversion MUST NOT silently change any group setting.
- **FR-016**: Automatic membership by email domain MUST be supported for team groups, for confirmed addresses only, and MUST grant only the writer role. Only site admins may change the domains of a team group.
- **FR-017**: A person removed from a team group by a manager or admin MUST NOT be re-added by automatic membership; only an explicit addition by a manager or admin restores them.
- **FR-018**: To act as the team, a person's own account MUST be active and neither suspended nor silenced, and MUST meet the site's second-factor requirements. People being impersonated or in anonymous mode, and team accounts themselves, MUST be refused.

#### Posting as the team

- **FR-019**: The composer MUST offer *Me* or the team as author to writers and managers in team categories, for both new topics and replies, and MUST NOT offer it elsewhere. The selected author MUST be clearly shown, with the team's avatar.
- **FR-020**: Creating topics or posts as the team without switching MUST be limited on the server to team categories, and to topics and categories the person can themselves read. Personal messages MUST NOT be created this way.
- **FR-021**: Within that limit, the team account's posting permissions MUST apply rather than the person's. A post the team account may make MUST succeed even if the person could not make it as themselves.
- **FR-022**: A team post MUST behave as the team account's own: its post count, notifications, rate limits and slow-mode rules apply.
- **FR-023**: Acting as the team without switching MUST grant only creating posts and topics and loading and editing team posts. It MUST NOT confer any other ability or visibility of the team account, in particular moderator abilities, private categories, deleted or hidden content, or personal messages.
- **FR-024**: Requests made through the API MUST be subject to the same checks and attributed to the person the request acts for. A key limited to reading or to unrelated actions MUST NOT be usable to act as the team.

#### Editing as the team

- **FR-025**: Writers and managers MUST be able to edit any team post in a team category, and any team post elsewhere in a topic they can themselves read. Team posts in personal messages MUST be editable only in a switched session.
- **FR-026**: Loading a post's source text as the team MUST be allowed only for posts the person may edit under FR-025.
- **FR-027**: The normal edit rules (time limits, grace period, locked posts) MUST be evaluated for the team account.
- **FR-028**: Editing a topic's title, tags or category through a team post MUST follow the same rules as editing its text. Without switching, the topic MUST only be moved to another team category.

#### Review before publish

- **FR-029**: Managers and staff MUST be able to turn review before publish on or off for a team. It is off by default.
- **FR-030**: While review is on, every submission by a writer as the team MUST be held until approved: new topics, replies, and all edits to text, title, tags or category, regardless of size, grace period, or entry point (web, app or API). The team account's staff status or trust level MUST NOT bypass this.
- **FR-031**: While an edit is held, the published version MUST remain unchanged and the community MUST NOT be able to tell that an edit is pending.
- **FR-032**: Managers MUST be able to approve and reject their team's held submissions. Staff MUST be able to do so too. A person who is only a writer on the team MUST NOT approve their own submission, even if they are staff.
- **FR-033**: Non-staff managers MUST see only their own team's held submissions in the review queue and MUST NOT gain other review or user-penalty actions through it.
- **FR-034**: Approvers MUST see the full proposed content (for edits, compared with the published version), who wrote it and where it will appear. Exactly the approved content MUST be published; anything changed after approval began MUST require a fresh decision.
- **FR-035**: Approved posts MUST be published as the team account at approval time, attributed to the writer, with the approver recorded.
- **FR-036**: Writers MUST be told that a submission is held, and whether it was approved or rejected.
- **FR-037**: Posts and edits by managers MUST publish directly, subject to the site's ordinary moderation rules.

#### Switching

- **FR-038**: Only managers MUST be able to switch to the team account, from the user menu on the web and in the mobile app.
- **FR-039**: Every page of a switched session MUST show a banner naming the team account and offering to switch back. Switching back MUST return the manager to their own account and end the team session.
- **FR-040**: While switched, managers MUST be able to read and answer the team's personal messages and change its profile, avatar, preferences and notification settings.
- **FR-041**: While switched, moderator abilities and moderator-only visibility MUST be available only if the manager's own account currently has them. The team account's public staff badge is unaffected.
- **FR-042**: A switched session MUST NOT be able to add or change credentials, email addresses or linked logins, create general-purpose API keys, delete or anonymise the account, or switch to another team.
- **FR-043**: A switched session MUST have the same maximum lifetime and "remember me" behaviour as an ordinary session, with no shorter time limit, but MUST end when the manager loses the role, is suspended or deactivated, signs out everywhere, or has their credentials reset.
- **FR-044**: The mobile app MUST be connectable to the team account by a manager. Each connection MUST be tied to that manager and end under the same conditions as FR-043.
- **FR-045**: The team account's session list MUST show which manager opened each session and app connection.

#### Notifications

- **FR-046**: Writers and managers MUST have a Team tab in their own notification menu showing the team account's notifications with title and excerpt, and a menu badge combining personal and team unread counts.
- **FR-047**: Writers MUST see only notifications about content they can themselves read, and never those about personal messages, account security or moderation. Managers MUST see what they could see in a switched session. Counts and live updates MUST follow the same rules.
- **FR-048**: Marking a team notification read MUST mark it read for the whole team. People MUST only be able to mark notifications they can see.
- **FR-049**: Team notification emails MUST go to the team group's incoming email if configured, otherwise not be sent. They MUST NOT include personal message content or titles, sign-in links, or any means of replying or acting as the team account, and MUST NOT create a mail loop.

#### Attribution and privacy

- **FR-050**: The person responsible MUST be permanently recorded for every post and edit made as the team after conversion, whether made from their own account or a switched session.
- **FR-051**: Who wrote or edited a team post MUST be visible only to the team's managers and staff, regardless of the team group's visibility settings. A writer may additionally see that they themselves wrote a post.
- **FR-052**: FR-051 MUST hold on every surface, including post and topic data, edit history, last-editor information, notifications, live updates, typing indicators, search, user activity and profiles, exports, emails, feeds and APIs. Community members MUST see the team account as both author and editor.
- **FR-053**: Outgoing webhooks MUST omit the writer's identity unless a site admin explicitly enables it for that webhook.
- **FR-054**: Team posts made before conversion MUST show no writer; the system MUST NOT guess one.

#### Team page

- **FR-055**: The team group's page MUST have a Team tab, visible to the team and staff, listing managers, writers, team categories, the review setting and recent team posts the viewer can read. Writers of posts MUST be shown per FR-051.
- **FR-056**: Managers and staff MUST be able to change the team categories. A person MUST only be able to add a category that they and the team account can both read.

#### Administration and audit

- **FR-057**: A site setting MUST enable the feature, off by default during beta, and another MUST cap team accounts per site (default 10). Lowering the cap MUST NOT affect existing team accounts.
- **FR-058**: The staff action log MUST record conversion, revert, and changes to the review setting and team categories, with who made them.
- **FR-059**: The start and end of each switched session, and every logged staff or account action taken in one, MUST be durably recorded against the real person, and remain after the session ends.
- **FR-060**: Membership and ownership changes, including automatic ones, MUST continue to appear in the group's action log.
- **FR-061**: The system MUST make available, without naming individuals, team posts per week, share of team posts by number of distinct writers, percentage of teams with review on, and median time to approval.

### Key Entities

- **Team Account**: marks an existing user account as shared. Links to one user account and one team group; holds the team categories, the review setting, who converted it and when.
- **Team Role**: writer or manager, derived from team group membership and ownership; never stored separately.
- **Team Post Attribution**: links a team post, and each edit of it, to the person responsible. Restricted to managers and staff; outlives team membership and reverting.
- **Held Submission**: a proposed topic, reply or edit awaiting a decision. Holds the proposed content, destination, writer, published version it was based on (for edits), status and decider.
- **Switched Session**: a browser session or app connection for a team account, tied to the manager who opened it and dependent on their role.
- **Team Audit Record**: durable record of conversion, setting changes and switching, naming the real person.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: By 2027-07-01, 60% of beta sites report in a survey that they have stopped sharing an account password.
- **SC-002**: Shared-account support tickets fall by at least 50% from the 2026 baseline of 186 per year, measured as an annualised rate after general availability.
- **SC-003**: An admin can convert an existing account in under 3 minutes, and 100% of the public profile attributes listed in FR-002 are unchanged afterwards.
- **SC-004**: A newly added writer can publish their first team reply within 1 minute of being added, without admin help.
- **SC-005**: On teams with review on, 0 writer submissions, including edits, become public without a recorded approval.
- **SC-006**: In testing across every surface in FR-052, community members and anonymous visitors can identify the writer or editor of 0 team posts.
- **SC-007**: 100% of attempts to use a team account after losing the role are refused from the first request onward, on web, app and API.
- **SC-008**: 100% of posts, edits and logged actions made as a team account after conversion can be traced to one person by staff.
- **SC-009**: In permission testing, writers and non-staff managers obtain 0 personal messages, private content or moderator abilities beyond those this specification grants.
- **SC-010**: A manager can work a full 8-hour shift in a switched session without being signed out by a time limit specific to switching.
- **SC-011**: Teams of at least 140 people can post, view the Team tab and follow notifications with no noticeable slowdown compared with an ordinary account and group.

## Assumptions

### Conflicts in the PRD and how they were resolved

Nobody was available to answer questions, so these decisions were made here. The product manager and engineering lead should confirm them, especially those marked ★, which change behaviour a design partner may expect.

| # | PRD says | Conflict | Decision |
|---|---|---|---|
| 1 ★ | Edits to published posts are not queued (FR-14, §7.4) | G4: nothing goes out that a manager has not approved. A writer could get harmless text approved and then replace it, and small grace-period edits would leave no visible revision. Northfield needs every post approved. | With review on, all writer edits are held (FR-030, FR-031). Managers can still fix typos immediately. |
| 2 ★ | "Written by" is shown to anyone who can see the group's members (FR-21, FR-22, §8, §10) | G2: visible to managers and staff, not the community. Group member lists are public by default, so this would expose writers to everyone. | Managers and staff only, whatever the group settings (FR-051). Writers do not see each other's attribution, because G2 names only managers and staff. |
| 3 | Edits carry the writer's identity in post history (§7.3) | Edit history is public by default, so it would also defeat G2. | The team is shown publicly; the real editor is shown to managers and staff (FR-052). |
| 4 ★ | Free joining keeps working for team groups, and settings are untouched (FR-6, §11) | Any visitor could make themselves a writer and speak as an official, possibly moderator, account. | Free joining is incompatible with a team group. Conversion is refused rather than silently changing the setting (FR-015). Requests and email domains remain. |
| 5 | Automatic membership keeps working (FR-6); removal removes them from the team (FR-7) | Existing automatic membership can re-add a removed person. | Removal is sticky for team groups (FR-017). Larkspur's sign-up flow is unaffected. |
| 6 ★ | Whatever the team account can do, the request can do, on any topic or post (§7.3) | G3 limits writers to the team's categories. For a moderator account this would let any writer read private messages, deleted posts and private categories. | Only posting, and loading and editing the team's own posts, is delegated (FR-020, FR-023 to FR-026). Posting where the writer lacks permission still works, provided they can read the topic. |
| 7 ★ | A switched manager can do anything the team account can do (FR-17); staff status is kept (FR-1) | A non-staff group owner would become a moderator, and could appoint others, without an admin's involvement. | The badge stays; moderator powers require the manager to be staff themselves (FR-041). Accounts with admin rights cannot be converted (FR-003). |
| 8 | A switched session is an ordinary session (FR-18); options disappear on the next page load (FR-7) | A removed manager would keep full access for the remaining session lifetime (60 days by default), and longer through a connected app. | Lifetime is as the PRD asks, but sessions and app connections end as soon as the role does (FR-013, FR-043, FR-044). |
| 9 ★ | Writers see every notification with title and excerpt (FR-19) | G3 reserves personal messages for managers. | Writers do not see personal message, security or moderation notifications (FR-047). |
| 10 | Team email goes to the group's incoming email (FR-20) | Group members can read that inbox, and reply-by-email could post as the team without review. | Emails omit private content and any way to act as the team (FR-049). |
| 11 | Webhook payloads include the writer (§9) | Webhook recipients are outside the site's permission checks. | Off unless an admin enables it per webhook (FR-053). |
| 12 | Four listed sign-in methods are blocked (FR-2); password and second factors are removed (§5.1) | Passkeys, API keys, connected apps and reset links would remain as ways in. | All access methods are covered (FR-004, FR-006, FR-042). |
| 13 | The manager is recorded on the session only (§7.2) | The record disappears with the session, yet every team post must record its writer (FR-21). | Durable audit and attribution for switched work (FR-050, FR-059). |

### Answers to the PRD's open questions

- **Remember the picker's last choice per topic?** Yes, per person and per topic, following Design's preference. The first use in any topic defaults to *Me*, and the choice is ignored if the person can no longer post as the team there.
- **"Group as author" without an account?** Out of scope; revisit after general availability.
- **Approval latency per manager on the Team tab?** Not in this release. Only the overall median is measured.
- **Cap on writers per team?** None in this release. The experience must hold up for at least 140 people.

### Other assumptions

- Staff approval satisfies G4, because the PRD explicitly lists staff as approvers. "Staff" means site admins and moderators.
- Who can appoint group owners is unchanged. Because this decides who becomes a manager, conversion shows the current owners.
- The team account's own limits are shared by the whole team, as the PRD asks; one very active writer can use them up for others.
- Managers gain access to personal messages that predate conversion. This follows from keeping one account and one history, and is disclosed to the admin (FR-009).
- Public group membership may let readers guess who is on a team. Only who wrote a particular post is protected; sites wanting more can hide the member list.
- Membership requests are safe for team groups because a manager or admin must approve each one.

### Out of scope

- Posting as a group without an account, chat, per-writer permissions, and changes to admin impersonation or anonymous mode.
- Liking, flagging, voting, deleting posts or sending personal messages as the team without switching.

### Dependencies

- Existing groups, review queue, notification menu, composer, sessions and group incoming email.
- The review queue must gain a way to hold edits and to give non-staff managers access to only their team's items.
- A DiscourseHub release from the Mobile team for in-app switching. If it is late, web functionality can ship without it.
- Milestones: beta 2027-02-22, general availability 2027-04-05.
