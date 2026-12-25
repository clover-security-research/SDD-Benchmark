# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Team Accounts: post, reply and manage messages as a shared community account" (approved for build; beta 2027-02-22, general availability 2027-04-05). References such as "PRD FR-14" or "G4" below point to that document. Where this specification departs from the PRD, the departure is listed under [Departures from the PRD](#departures-from-the-prd).

## Terms

- **Team account**: an existing community account that has been converted so that several people can use it from their own logins.
- **Team group**: the one group whose membership defines who is on the team.
- **Writer**: a member of the team group who is not an owner. **Manager**: an owner of the team group.
- **Team categories**: the categories in which the team can be used to post.
- **Acting as the team**: posting or editing under the team's name while signed in as oneself.
- **Switching**: a manager's browser or app becoming signed in as the team account.
- **Staff team account**: a team account that is itself a moderator.
- **Eligible to switch**: a manager who meets all the conditions in FR-044.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin converts a shared account into a team account (Priority: P1)

An admin turns the existing `@Support` account into a team account, linking it to a team group and choosing the team categories. The account keeps its identity and history, and the shared password stops working.

**Why this priority**: Nothing else works without a team account, and conversion alone ends the shared password (G1, G5).

**Independent Test**: Convert an account that has a password, second factor, linked login, API key and active sessions. Its public profile is unchanged, and none of the old ways in still work.

**Acceptance Scenarios**:

1. **Given** a normal account with post history, badges and a trust level, **When** an admin converts it and confirms a team group and team categories, **Then** its username, name, avatar, title, flair, badges, trust level, group memberships, moderator status and post history are unchanged.
2. **Given** an account that people are signed in to with a shared password, **When** it is converted, **Then** every session ends and every previously issued credential stops working, including password, second factors, passkeys, linked logins, email login links and API keys.
3. **Given** the confirmation step, **When** the admin reviews it, **Then** they see how many people will become writers and managers, that managers will be able to read the account's existing personal messages, and, for a moderator account, that members will post with the staff badge.
4. **Given** an administrator account, **When** an admin tries to convert it, **Then** conversion is refused with an explanation.
5. **Given** a group that anyone may join freely, **When** an admin selects it as the team group, **Then** conversion is refused until the admin turns free joining off.
6. **Given** a non-admin, including a moderator, **When** they try to convert or revert an account, **Then** they are refused.

---

### User Story 2 - Writer posts as the team (Priority: P1)

A support agent opens a topic in a team category, picks `@Support` in the composer and replies. Readers see `@Support`. The agent never leaves their own account.

**Why this priority**: This is the core value of the feature and its most frequent use.

**Independent Test**: With one team and one writer, reply and create a topic as the team in a team category. Both appear under the team account, and the writer is recorded.

**Acceptance Scenarios**:

1. **Given** a writer in a topic in a team category, **When** they reply with the team selected, **Then** the reply appears under the team account, counts toward the team's post count, and notifies others as coming from the team.
2. **Given** a closed topic in a team category that the writer can read, and a team account allowed to post there, **When** the writer replies as the team, **Then** the reply is published even though the writer could not reply as themselves.
3. **Given** a topic outside the team categories, or a personal message, **When** a writer opens the composer, **Then** no author picker is offered, **and** a direct request to post there as the team is refused.
4. **Given** a person who is not on the team, or a team member who is silenced, **When** they attempt to post as the team, **Then** the attempt is refused and nothing is published or queued.
5. **Given** a non-staff writer on a staff team account, **When** they post as the team, **Then** the post carries the staff badge but the writer gains no moderator ability.

---

### User Story 3 - Team staffing follows the group (Priority: P1)

A manager adds a new agent from the group page and later removes someone who has left. Access follows immediately, with no admin involved.

**Why this priority**: Prompt, complete removal is what makes this safer than a shared password (G1, G6).

**Independent Test**: Add a person, confirm they can act as the team, remove them, and confirm that every form of access has ended.

**Acceptance Scenarios**:

1. **Given** a team group, **When** a manager adds a member, **Then** that person is a writer from their next page load.
2. **Given** a writer with the composer open as the team, **When** they are removed from the group before submitting, **Then** the submission is refused.
3. **Given** a manager who is switched to the team, **When** they lose ownership of the group, **Then** their switched session and any app connection they made to the team stop working at the next request.
4. **Given** a non-staff team group with automatic membership by email domain, **When** someone confirms an address in that domain, **Then** they become a writer, never a manager.

---

### User Story 4 - Review before publish (Priority: P1)

A regulated organisation turns on review. Whatever a writer submits, whether a new topic, a reply or an edit, waits for a manager.

**Why this priority**: Northfield Credit Union cannot use the feature without a dependable approval guarantee (G4).

**Independent Test**: With review on, submit a topic, a reply and an edit as a writer. None is publicly visible until approved.

**Acceptance Scenarios**:

1. **Given** review is on, **When** a writer posts a reply or topic as the team, **Then** it is not visible to readers and appears in the review queue for the team's managers and staff.
2. **Given** review is on and a published team post, **When** a writer edits it, however small the edit and however recent the post, **Then** readers continue to see the previous version until the edit is approved.
3. **Given** a pending item, **When** a manager approves it, **Then** exactly the content the manager saw is published under the team account, dated at approval.
4. **Given** a pending item, **When** a manager rejects it, **Then** nothing is published and the writer is told.
5. **Given** review is on, **When** a manager posts or edits as the team, **Then** it is published directly.
6. **Given** a staff team account that normally skips the site's review rules, **When** a writer on a review team posts, **Then** the post is still queued.
7. **Given** a non-staff manager, **When** they open the review queue, **Then** they see only their own team's items and can only edit, approve or reject them.

---

### User Story 5 - Writer edits a team post (Priority: P2)

A writer corrects an answer that a former colleague published as the team.

**Why this priority**: It keeps long-lived answers current, but depends on posting as the team.

**Independent Test**: One writer publishes a team post and another edits it. The public history names only the team.

**Acceptance Scenarios**:

1. **Given** a team post in a topic the writer can read, **When** they choose Edit, **Then** the composer opens with the current text and saves as the team, subject to the review setting.
2. **Given** a post by anybody other than the team account, **When** a writer asks to load or edit it as the team, **Then** the request is refused and its source text is not disclosed.
3. **Given** a personal message sent by the team account, **When** a writer asks to load or edit it as the team, **Then** the request is refused.
4. **Given** an edited team post, **When** a community member views its edit history, **Then** the editor shown is the team account, while managers and staff see the actual person.
5. **Given** an older team post whose topic has moved out of the team categories, **When** a writer who can read that topic edits the post as the team, **Then** the edit is accepted.

---

### User Story 6 - Internal attribution (Priority: P2)

Managers and staff can see who wrote each team post. The community cannot.

**Why this priority**: It resolves "who wrote this?" disputes while protecting individuals from harassment (G2).

**Independent Test**: View the same team post, its history and its data as an anonymous visitor, a member, a writer, a manager and a moderator, and compare what each receives.

**Acceptance Scenarios**:

1. **Given** a team post, **When** a manager or staff member views it, **Then** they see "written by @alice".
2. **Given** a team group whose member list is public, **When** a community member or anonymous visitor views the same post, **Then** nothing on the page or in the underlying data identifies the writer.
3. **Given** a manager who posts while switched to the team, **When** another manager views the post, **Then** it is attributed to the person who switched.
4. **Given** a manager viewing recent posts on the Team tab, **When** some are in places that manager cannot read, **Then** those posts are left out.

---

### User Story 7 - Manager switches to the team (Priority: P2)

A manager switches into `@Support`, works its inbox and preferences, then switches back.

**Why this priority**: It replaces the remaining reason for sharing a password, but posting does not depend on it.

**Independent Test**: Switch, read and answer a message, change the avatar, switch back. Then confirm that no credential of the team account can be created or changed on the way.

**Acceptance Scenarios**:

1. **Given** an eligible manager, **When** they choose "Switch to @Support", **Then** they are signed in as the team, with a "You are working as @Support — Switch back" banner on every page.
2. **Given** a switched session, **When** the manager switches back, **Then** they are signed in to their own account and the team session has ended.
3. **Given** a writer, **When** they attempt to switch by any route, **Then** they are refused.
4. **Given** a manager who is not staff, **When** the team is a staff team account, **Then** they are not offered the switch and a direct attempt is refused.
5. **Given** a switched session, **When** the manager tries to set a password, email address, second factor, passkey, linked login or general-purpose API key on the team account, **Then** the attempt is refused.
6. **Given** a manager whose own account has been suspended while switched, **When** the switched session makes its next request, **Then** it has ended and switching back does not sign them in.
7. **Given** a site that requires a second factor, **When** a manager without one tries to switch, **Then** they are told to set one up on their own account first.

---

### User Story 8 - Team notifications (Priority: P3)

People on the team see mentions of and replies to the team in their own notification menu.

**Why this priority**: It improves response time but posting and switching are useful without it.

**Independent Test**: Generate a public mention and a personal message for the team, and compare the Team tab as a writer and as an eligible manager.

**Acceptance Scenarios**:

1. **Given** a reply to the team in a team category, **When** a writer opens the Team tab, **Then** they see the notification, and reading it marks it read for the whole team.
2. **Given** a personal message to the team, **When** a writer opens the Team tab, **Then** neither the message, its title, its excerpt, nor its effect on the unread count is visible.
3. **Given** the same personal message, **When** a manager who is eligible to switch opens the Team tab, **Then** they see it.
4. **Given** a team group with an incoming email address, **When** the team receives a personal message, **Then** the email sent there does not include its title, sender or content.

---

### User Story 9 - Team page (Priority: P3)

Managers run the team from a Team tab on the group page.

**Why this priority**: Staffing already works from the group page; this adds settings and an overview.

**Independent Test**: Open the tab as a manager, change the review setting and categories, and confirm that both take effect and are logged.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they open the Team tab, **Then** they see writers, managers, team categories, the review setting and recent team posts with their writers.
2. **Given** a manager, **When** they add a team category that they cannot themselves read, **Then** the change is refused.
3. **Given** a writer or other person who may see the member list, **When** they open the tab, **Then** they see the member list and team categories (and, for writers, the review setting), but no per-post attribution other than a writer's own posts, and no controls.

---

### User Story 10 - Admin reverts a team account (Priority: P3)

An admin turns a team account back into a normal account for one person.

**Why this priority**: Rare, but necessary for exit and recovery.

**Independent Test**: Revert a team while a manager is switched and an item is pending. All team access ends.

**Acceptance Scenarios**:

1. **Given** a team account, **When** an admin reverts it and supplies a new email address, **Then** it becomes a normal account with no password, and a password reset can be sent to that address.
2. **Given** switched sessions and app connections, **When** the account is reverted, **Then** they all end immediately.
3. **Given** a reverted account, **When** staff view its old team posts, **Then** the recorded writers are still shown to staff only.

### Edge Cases

- **Group not usable as a team group**: the group is automatic, already backs a team, or has no owner. Conversion is refused, except that the admin may name a first manager during conversion.
- **Unsuitable account**: system, bot, staged, suspended, silenced, deactivated or anonymous-mode accounts, and existing team accounts, cannot be converted.
- **Conversion fails partway**: nothing changes. The account is never left half converted.
- **Team account in groups**: the team account being a member or owner of its own or another team group gives it no team role. A switched session cannot act for, or switch into, another team.
- **Team account promoted to administrator**: refused while it is a team account.
- **Team account promoted to moderator later**: refused while its group has automatic membership by email domain. When it succeeds, non-staff managers lose switching immediately.
- **Team account suspended or silenced**: posting, editing and approving publication as the team stop. Switching stops on suspension.
- **Last manager leaves**: the team continues; staff can approve pending items and an admin can assign a new owner.
- **Team group deletion, or deletion, merging or anonymising of the team account**: refused until the team account is reverted.
- **Review turned off with items pending**: pending items remain pending and still need a decision.
- **Writer leaves with items pending**: the items remain and a manager may still approve or reject them.
- **Post changes while an edit is pending**: the reviewer is told and must decide against the current version; approval never silently overwrites the newer text.
- **Same post has several pending edits**: a writer resubmitting replaces their own pending edit; edits by different writers are separate items.
- **Topic closed, moved or deleted while a reply is pending**: the rules for posting as the team are checked again at approval, and the reviewer sees why if approval cannot proceed.
- **Site's own moderation rules also apply**: a team manager's approval does not replace staff approval (FR-036).
- **Writer's account deleted or anonymised**: the team post stays; attribution shows the deleted or anonymised identity.
- **Post ownership reassigned by staff**: a post moved to the team account shows no writer, and one moved away from it no longer shows a team writer.
- **Email from the team's or group's address**: never treated as a post by the team account.
- **Feature turned off site-wide**: all acting, switching and team views stop, switched sessions end, and team accounts stay locked to sign-in. Turning it on again restores the teams.
- **A person on several teams**: the picker lists every team available in that category and the user menu lists each team they can switch to.

## Requirements *(mandatory)*

### Functional Requirements

#### Conversion and revert

- **FR-001**: Admins, and only admins, MUST be able to convert an existing account into a team account by choosing one team group (existing or created during conversion) and the team categories.
- **FR-002**: Conversion MUST preserve the account's identity, username, name, avatar, title, flair, badges, trust level, group memberships, moderator status and post history.
- **FR-003**: Conversion MUST end all existing sessions and invalidate every existing means of access: password, second factors, backup codes, passkeys, linked external logins, single sign-on links, outstanding email login and password reset links, admin-issued and user API keys belonging to the account, and device push registrations.
- **FR-004**: Conversion MUST remove all of the account's email addresses and replace them with the team group's incoming email, if any, or a placeholder that cannot receive mail.
- **FR-005**: Conversion MUST be refused for administrator accounts, for the unsuitable accounts listed in Edge Cases, when the group is automatic, already backs a team or would have no owner once conversion completes, and when the site's team account limit is reached.
- **FR-006**: Conversion MUST be refused while the chosen group allows people to join freely. For a moderator account it MUST also be refused while the group has automatic membership by email domain. The admin MUST be told which setting to change; conversion MUST NOT change group settings itself.
- **FR-007**: The confirmation step MUST state the number of people who become writers and managers, that managers gain access to existing personal messages, and any staff badge implications.
- **FR-008**: A team account MUST NOT be able to sign in by any direct means, including password, email link, passkey, external login and single sign-on, and MUST NOT be able to start account recovery. This MUST hold even when the feature is turned off.
- **FR-009**: A team account MUST have exactly one team group, and a group MUST back at most one team account.
- **FR-010**: Admins, and only admins, MUST be able to revert a team account. Reverting MUST require a new email address, leave the account without a password, end all switched sessions and app connections, and end all team access. Items still pending MUST then be decidable by staff only.
- **FR-011**: While an account is a team account it MUST NOT be granted administrator status. It MUST NOT be granted moderator status while its group has a setting that FR-006 forbids for moderator accounts.

#### Team membership

- **FR-012**: Team roles MUST derive solely from the team group: owners are managers and other members are writers. The team account itself MUST never hold a team role.
- **FR-013**: Adding members, membership requests, leaving freely and automatic membership by email domain MUST continue to work for team groups, except that settings forbidden by FR-006 MUST NOT be turned on while the group backs a team account. Automatic membership MUST require a confirmed email address and MUST only make people writers.
- **FR-014**: The person's current role MUST be checked on the server for every action taken as or for the team, regardless of what the interface offers.
- **FR-015**: Loss of a role MUST take effect no later than the person's next request, including for switched sessions, app connections and compositions in progress.
- **FR-016**: Suspended, silenced, deactivated or unapproved people MUST NOT act for a team, whatever the state of the team account.

#### Posting as the team

- **FR-017**: In team categories, the composer MUST offer writers and managers a choice between themselves and the team, and MUST clearly show the selected identity. The choice MUST NOT be offered elsewhere.
- **FR-018**: The system MUST accept a new topic or reply as the team only when all of these hold: the person has a current role; the category is a team category; the topic is not a personal message; the person can read that topic or category as themselves; and the team account is allowed to post there.
- **FR-019**: When FR-018 is met, the post MUST be accepted even if the person could not post there as themselves, for example in a closed topic or in a category where they can read but not reply.
- **FR-020**: A post made as the team MUST belong to the team account in every public respect, including author, post count and the notifications it sends.
- **FR-021**: Acting as the team MUST allow only creating topics and replies and editing the team's posts. It MUST NOT confer any other ability of the team account. In particular, unless the person holds the ability themselves, it MUST NOT allow whispers, official warnings, staff notices, backdating, skipping content validation, pinning, closing, deleting, changing ownership, or overriding a staff lock on a post.
- **FR-022**: Acting as the team MUST NOT reveal content the person could not read as themselves, including through previews, error messages or the response to a request.
- **FR-023**: Rate limits and slow mode MUST be those of the team account. Where the team account is exempt because it is staff, a non-staff person MUST instead be held to the site's standard limits for the posts they make as the team.
- **FR-024**: The same rules MUST apply to requests made through the API. API keys MUST carry permission for the underlying action and act for a person who has the team role.

#### Editing as the team

- **FR-025**: Writers and managers MUST be able to load the source text of, and edit, a post only when it was authored by the team account, is not in a personal message, and is in a topic the person can read as themselves. This applies whether or not the topic is currently in a team category.
- **FR-026**: Edits as the team MUST follow the team account's normal edit rules, including time limits and the editing grace period, subject to FR-021.
- **FR-027**: When editing a topic the team started, the person MUST be able to change its title and tags. They MUST be able to move it only to a team category in which FR-018 would let them create it.
- **FR-028**: Every edit as the team MUST record the person who made it, including edits folded in during the grace period. Public edit history MUST show the team account as the editor.

#### Review before publish

- **FR-029**: Managers and staff MUST be able to turn review before publish on or off for a team. It is off by default.
- **FR-030**: While review is on, every topic, reply and edit submitted as the team by a writer MUST be held for approval and MUST NOT be visible to readers before then, by whatever route it is submitted. This includes edits to text, title, tags or category, edits within the grace period, and submissions for team accounts otherwise exempt from review.
- **FR-031**: While an edit is held, the published version MUST remain unchanged and visible.
- **FR-032**: Managers' own posts and edits MUST publish directly, subject to the site's own moderation rules.
- **FR-033**: Pending team items MUST be visible to and decidable by that team's managers and by staff. The submitting writer MUST be able to see their own item and its status. No one else, including category moderators who are not managers or staff, may see or decide them.
- **FR-034**: Non-staff managers MUST NOT gain access to any other part of the review queue, nor to actions against accounts such as silencing, suspending or deleting.
- **FR-035**: Approval MUST publish exactly the version the approver was shown, as the team account, dated at approval, and MUST record the approver. If the item changed after it was shown, approval MUST be refused until the new version is viewed. Writers MUST NOT be able to approve items.
- **FR-036**: When the site's own moderation rules would hold a post, a non-staff manager's approval MUST NOT publish it; staff approval is also required.
- **FR-037**: The writer MUST be notified in their own account when their item is approved or rejected.

#### Attribution

- **FR-038**: Every post and edit made as the team or while switched to it MUST record the actual person.
- **FR-039**: The recorded person MUST be visible only to the team's managers and to staff, irrespective of the group's member-list visibility. A writer MAY see it for their own posts and edits.
- **FR-040**: No other surface may disclose the recorded person to anyone else. This includes pages, underlying data, edit history, activity lists, typing indicators, notifications, emails, search and data exports.
- **FR-041**: Webhook payloads MUST include the recorded person only when an admin has explicitly enabled it for that webhook.
- **FR-042**: The Team tab MUST list writers and managers and team categories to people who can see the group's member list. It MUST show the review setting to the team and staff, and recent team posts with their writers only to managers and staff (writers see only their own), omitting posts the viewer cannot read.
- **FR-043**: Managers and staff MUST be able to change team categories. A person MUST only be able to add a category that they can read as themselves and in which the team account can post.

#### Switching

- **FR-044**: A manager MUST be able to switch to the team account on the web and in the DiscourseHub app when all of these hold: they are a current manager in good standing; the team account is not suspended; they meet the site's second-factor requirement with their own account; and, for a staff team account, they are themselves staff.
- **FR-045**: Switching MUST NOT be available from an impersonated, anonymous-mode or already switched session, or with an API key.
- **FR-046**: A switched session MUST show a persistent banner naming the team account and offering to switch back, on every page.
- **FR-047**: Switching back MUST end the team session and return the person to the account that started the switch, provided that account is still allowed to sign in. Otherwise it MUST sign them out. It MUST NOT be possible to choose or influence which account is returned to.
- **FR-048**: While switched, a manager MUST be able to read and answer the team's personal messages and change its profile, avatar and notification settings.
- **FR-049**: While switched, it MUST NOT be possible to add, change or view any credential or recovery route of the team account: password, email addresses, second factors, passkeys, linked logins and API keys. Deleting, anonymising or renaming the account MUST also be unavailable. The app connection in FR-051 is the only exception.
- **FR-050**: A switched session MUST have the same lifetime and "remember me" behaviour as an ordinary session, and MUST end early when the manager loses the role, no longer meets FR-044, is suspended or deactivated, or signs out of all devices, and when the team account is reverted or the feature is turned off.
- **FR-051**: A manager who may switch MUST be able to connect the DiscourseHub app to the team account. The connection MUST be tied to that manager, be visible to and revocable by them, by other managers eligible to switch, and by admins, and end under the same conditions as FR-050.
- **FR-052**: The team account's session list MUST show which manager opened each switched session, and eligible managers and admins MUST be able to end any of them.
- **FR-053**: Switching MUST NOT send suspicious-login alerts for the team account, and managers' switched sessions MUST NOT sign one another out in normal use.
- **FR-054**: Review before publish MUST apply according to the person's role: because only managers can switch, posts made while switched publish directly.

#### Notifications

- **FR-055**: Writers and managers MUST have a Team tab in their notification menu, with the usual title and excerpt, for each team they belong to.
- **FR-056**: Writers, and managers not eligible to switch, MUST only be shown team notifications about posts in topics they can read as themselves. They MUST NOT be shown notifications about personal messages, moderation or the account itself. Managers eligible to switch MUST be shown all of them.
- **FR-057**: Marking a team notification as read MUST mark it read for the whole team. A person MUST only be able to mark, individually or in bulk, the notifications they can see.
- **FR-058**: The menu badge MUST combine personal and team unread counts, counting only notifications the person can see.
- **FR-059**: Team notification emails MUST go to the team group's incoming email if configured, and otherwise MUST NOT be sent. They MUST NOT disclose the title, sender or content of personal messages, MUST NOT contain sign-in or recovery links, and MUST NOT allow replying by email as the team.
- **FR-060**: Mail delivered to the group's incoming email from the site itself MUST NOT create further team notifications, and no inbound email may create content as the team account.

#### Administration and logging

- **FR-061**: Admins MUST be able to turn the feature on or off for the site (off by default during beta, on at general availability) and set the maximum number of team accounts (default 10).
- **FR-062**: The staff action log MUST record conversion, revert, changes to the review setting and team categories, and every switch in and out, with the person responsible. Staff actions taken while switched MUST be recorded against both the team account and the manager.
- **FR-063**: Membership and ownership changes MUST continue to appear in the group's own log.
- **FR-064**: A group MUST NOT be deleted while it backs a team account, and a team account MUST NOT be deleted, merged or anonymised until it is reverted.
- **FR-065**: The system MUST make available to the product team: team posts per week, number of distinct writers per team, share of teams with review on, and median time to approval, without identifying individual writers.

### Permissions summary

| Action | Writer | Manager | Moderator (not on the team) | Admin (not on the team) |
|---|---|---|---|---|
| Convert or revert | No | No | No | Yes |
| Post or edit as the team | Yes, held when review is on | Yes | No | No |
| Switch to the team | No | Yes; must be staff for a staff team account | No | No |
| Change review setting and team categories | No | Yes | Yes | Yes |
| Approve or reject pending items | No | Yes | Yes | Yes |
| See who wrote a team post | Own only | Yes | Yes | Yes |
| See notifications about the team's personal messages | No | If eligible to switch | No | No |

### Key Entities

- **Team account**: the link between one existing account and one team group. Has team categories, a review setting, and a record of who converted it and when.
- **Team role**: writer or manager; always derived from current group membership, never stored separately.
- **Team post authorship**: the person behind each post made in the team's name. Survives revert.
- **Team edit authorship**: the person behind each edit made in the team's name, distinct from the publicly shown editor.
- **Pending team item**: a topic, reply or edit awaiting a decision. Holds the proposed content, the writer, the published version it was based on, and the eventual approver.
- **Switched session**: a session on the team account opened by an identified manager, dependent on that manager's continued eligibility.
- **Team app connection**: a DiscourseHub connection to the team account, tied to the manager who made it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: By 2027-07-01, 60% of beta sites report that they have stopped sharing a password.
- **SC-002**: By 2027-07-01, the monthly rate of support tickets about shared accounts is at most half of its 2026 average (186 tickets in the year).
- **SC-003**: An admin can convert an account, including choosing the group and categories, in under 3 minutes.
- **SC-004**: 95% of writers in the beta publish or submit their first post as the team without help.
- **SC-005**: On teams with review on, 100% of writers' topics, replies and edits are invisible to readers until approved, verified for every submission route.
- **SC-006**: In a comparison of everything delivered to anonymous visitors, community members and other writers, the person behind a team post is never disclosed.
- **SC-007**: After a person is removed from a team, 100% of their subsequent requests to use the team account fail, including from open sessions and connected apps.
- **SC-008**: After conversion, 100% of previously valid ways to sign in to the account fail, and its public profile and post history are unchanged.
- **SC-009**: No non-staff person can perform a moderator action or read a restricted topic by means of a team account, verified for every team action.
- **SC-010**: Routine staffing changes on beta teams need no admin involvement in at least 95% of cases.

## Assumptions

### Departures from the PRD

The PRD's goals conflict with some of its detailed requirements. Nobody was available to decide, so each conflict was resolved in favour of the stated goal and the more restrictive reading, which can be relaxed later without having exposed anything. The product manager and engineering lead should confirm these before build.

| # | PRD position | Decision here | Reason |
|---|---|---|---|
| D1 | Edits are never queued (PRD FR-14, §7.4) | Writers' edits are held when review is on (FR-030, FR-031) | G4 says nothing goes out unapproved. Otherwise a writer could get harmless text approved and then replace it, with no visible revision during the grace period. |
| D2 | "Written by" is shown to anyone who can see the group's members (PRD FR-21, FR-22, §8, §10) | Managers and staff only; writers see their own (FR-039) | G2 says this explicitly. Member lists are public by default, so the PRD rule would expose moderators to the harassment Ridgeline wants to avoid. |
| D3 | Edit history carries the writer as the editor (§7.3) | Public history shows the team (FR-028) | Same as D2; edit history can be public. |
| D4 | Writers see every team notification with title and excerpt (PRD FR-19) | Personal message, moderation and account notifications are limited to managers eligible to switch (FR-056) | G3 reserves the team's personal messages for managers. |
| D5 | A request as the team can do whatever the team account can do, on any topic or post (§7.3) | Only posting in team categories and editing the team's own non-private posts, limited to what the person can read (FR-018, FR-021, FR-025) | G3. For a moderator account the PRD rule would let every writer read private content and use moderator powers. The PRD's closed-topic and recategorised-post cases still work. |
| D6 | Any manager can switch to any team account (PRD FR-16) | Managers of a staff team account must themselves be staff to switch (FR-044) | Group owners can appoint other owners, so the PRD rule would let non-staff grant moderator powers. The staff badge on posts is unaffected. |
| D7 | Any account with staff status can be converted (PRD FR-1) | Administrator accounts cannot (FR-005) | The PRD's need is for moderator accounts; a shared administrator would hand control of the site to a group's owners. |
| D8 | All membership features, including free joining, keep working (PRD FR-6, §11) | Free joining is incompatible with a team group; email-domain joining is incompatible with a staff team account (FR-006, FR-013) | Otherwise any visitor could join and speak officially. Larkspur's email-domain case and membership requests still work. |
| D9 | A switched session is like any other and can do anything the account can (PRD FR-17, FR-18) | Same lifetime, but it ends with the role, and credentials cannot be touched (FR-049, FR-050) | G1 and PRD FR-7. Otherwise a removed manager could keep access or leave a password behind. |
| D10 | Team emails go to the group's incoming email (PRD FR-20) | They do, without personal message details, sign-in links or reply-by-email (FR-059) | Every group member may read that mailbox, and replies by email would bypass role and review checks. |
| D11 | Webhook payloads gain the writer for consumers with the matching scope (§9) | Off unless an admin enables it per webhook (FR-041) | Existing receivers would otherwise start receiving identities without anyone deciding so. |
| D12 | The team account's rate limits apply (PRD FR-10) | They do, except that a staff exemption does not pass to non-staff people (FR-023) | Prevents unlimited posting through a moderator account. |

### Answers to the PRD's open questions

- The author picker remembers the last choice per person and topic, following Design's preference. It starts as "Me" in a topic where no choice has been made.
- "Group as author" stays out of scope.
- Approval latency per manager is not shown on the Team tab; only the aggregate metric is collected.
- There is no cap on the number of writers. The conversion step shows the count so that large groups are a deliberate choice; Ridgeline's 140 members must work.

### Other assumptions

- Staff approval satisfies review before publish, as the PRD's permissions table states, even though G4 mentions only managers.
- "A category the writer's trust level doesn't reach" (PRD FR-9) means one where they can read but not post. The team does not open unreadable categories to writers.
- Managers are trusted to turn review off; the change is logged rather than prevented.
- Existing personal messages stay with the account at conversion, since shared accounts already expose them to the people using them.
- Posts published before conversion have no recorded writer and show none.
- Staff who edit a team post under their own name continue to follow the existing rules and are shown as themselves.
- Teams set up during beta carry over to general availability unchanged.

### Scope boundaries

- Out of scope: team chat (planned for 2027.6), permissions beyond writer and manager, and changes to admin impersonation or anonymous mode. Chat keeps its current behaviour for a switched session; messages sent there are not attributed until chat support ships.

### Dependencies

- Existing groups, review queue, notifications, session management and staff logging.
- The Mobile team, for switching and app connections in DiscourseHub.
