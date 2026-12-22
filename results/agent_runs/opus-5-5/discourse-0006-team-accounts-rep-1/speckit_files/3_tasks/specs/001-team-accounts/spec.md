# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) below. — PRD: Team Accounts: post, reply and manage messages as a shared community account (Status: Approved for build; Beta 2027-02-22; GA 2027-04-05). Turns an existing account (e.g. @Support, @ModTeam) into a team account that the members of a linked team group can post, reply and edit as from their own logins; owners of the group (managers) can switch into the team account; teams can require manager approval before anything is published under the team's name; readers see the team, the team sees who wrote each post."

## User Scenarios & Testing *(mandatory)*

### Roles used in this specification

- **Site admin** — an existing administrator of the site.
- **Team account** — an existing account that an admin has converted. It keeps its identity and history but can no longer sign in on its own.
- **Team group** — the one group linked to a team account. Its membership defines the team.
- **Team manager** — an owner of the team group.
- **Team writer** — a member (not owner) of the team group.
- **Team member** — a writer or a manager.
- **Actor** — the real person behind an action performed as the team.
- **Community member** — everybody else, including anonymous visitors.

### User Story 1 - Writer replies and creates topics as the team (Priority: P1)

A support agent who belongs to the @Support team opens a topic in one of the team's categories, chooses "@Support" in the composer's author picker and replies. The reply appears under @Support for everybody. The agent never needed the @Support password.

**Why this priority**: This is the core value (G1, G2): it removes the reason communities share a password. Without it, no other story is useful.

**Independent Test**: Convert an account, link a group with one writer, sign in as the writer, reply as the team in a team category, and check that the post is authored by the team account and recorded as written by that writer.

**Acceptance Scenarios**:

1. **Given** a writer is viewing a topic in a team category, **When** they open the composer, **Then** an author picker offers "Me" and the team account, defaulting to "Me".
2. **Given** a writer picks the team account and submits a reply, **When** the post is published, **Then** it shows the team account as author to all readers, counts toward the team account's post count, notifications go out from the team account, and the writer is recorded as the actor.
3. **Given** a writer is viewing a topic outside the team categories, or a personal message, **When** they open the composer, **Then** no author picker is shown and the server refuses any attempt to post as the team there.
4. **Given** a team account may reply in a closed topic or in a category whose trust-level requirement the writer does not meet, **And** the writer can see that topic, **When** the writer replies as the team, **Then** the reply is accepted under the team account's posting permissions.
5. **Given** a writer cannot see a topic themselves (e.g. a restricted category they have no access to), **When** they try to post as the team in it, **Then** the request is refused, even if the team account can see it.
6. **Given** the team account has reached its posting rate limit or the topic's slow-mode interval for the team account, **When** a writer posts as the team, **Then** the post is rejected with the normal rate-limit message, evaluated for the team account.
7. **Given** the writer's own account is silenced, suspended or otherwise blocked from posting, **When** they try to post as the team, **Then** the request is refused.
8. **Given** a writer is removed from the team group, **When** they next load a page or submit a composer that was already open with the team selected, **Then** the picker is gone and the submission is refused.

---

### User Story 2 - Admin converts an existing account into a team account (Priority: P1)

An admin opens @Support's admin page, chooses "Convert to team account", picks or creates the team group and selects the team categories. After confirmation, @Support keeps its username, avatar, history, badges and trust level, but nobody can sign in to it with a password any more.

**Why this priority**: Prerequisite for every other story; also delivers G5 (zero migration) on its own.

**Independent Test**: Convert an account with posts, badges and group memberships; verify all identity data is unchanged, all sign-in methods fail, prior sessions and API keys are revoked, and a staff log entry exists.

**Acceptance Scenarios**:

1. **Given** an admin views a regular, non-admin account, **When** they convert it choosing an existing group (or a new group pre-filled as "<username>-team") and one or more categories, **Then** the account becomes a team account linked to that group, keeping its id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and moderator status.
2. **Given** the conversion completes, **Then** the account's password, second factors, passkeys, associated social/DiscourseConnect logins and existing sessions and API keys are removed, its email address is replaced by a unique, non-deliverable placeholder, and a staff action log entry records who converted it.
3. **Given** a team account, **When** anyone tries to sign in to it by password, email link, social login, DiscourseConnect or a password reset, **Then** sign-in is refused.
4. **Given** the chosen group already backs another team account, or the account being converted is itself a member or owner of the chosen group, or the account is already a team account, or the account is an administrator, or the site has reached the maximum number of team accounts, **When** the admin confirms, **Then** conversion is refused with a clear message and nothing changes.
5. **Given** the chosen group allows users to join it freely, **When** the admin converts, **Then** conversion is refused with a message explaining that a team group cannot be freely joinable (see FR-014).
6. **Given** a team account, **When** an admin reverts it, **Then** it becomes a normal account with no password and no sign-in method, the team link is removed, all switched sessions and team-scoped app keys for it are revoked, the attribution records of past team posts are kept, and a staff action log entry is written; the admin can then set a new email and send a password reset.

---

### User Story 3 - Writer edits the team's posts (Priority: P2)

A writer finds an outdated pinned FAQ answer written by @Support months ago by somebody who has since left. They click Edit, the composer loads the current text, and they save a corrected version as the team. Post history shows which writer made the change.

**Why this priority**: Keeping long-lived team answers current is the second most common reason teams share a password today.

**Independent Test**: Create a team post, sign in as a different writer, edit it as the team, and verify the edit is applied under the team account's edit rules and the revision is attributed to the writer.

**Acceptance Scenarios**:

1. **Given** a post authored by the team account in a team category that the writer can see, **When** a team member views it, **Then** an Edit action is available to them.
2. **Given** a team member opens the editor on a team post, **When** the composer loads the post's source text, **Then** it returns the source only for that team-authored post; requesting the source of any post not authored by the team account through the team is refused.
3. **Given** a team member saves an edit as the team, **Then** the edit is evaluated against the team account's edit rules (edit time limit, locked posts, etc.), and a revision attributed to the actor is always recorded — including small edits made within the editing grace period.
4. **Given** a post that is **not** authored by the team account, **When** a writer tries to edit it as the team (including posts by other users that a moderator team account could normally edit), **Then** the request is refused.
5. **Given** a team post was moved to a category that is no longer a team category, **When** a writer tries to edit it as the team, **Then** the request is refused; a manager can still edit it (see FR-024).

---

### User Story 4 - Review before publish (Priority: P2)

Northfield Credit Union's compliance officers are managers of the @Northfield team. With "Review before publish" on, every topic, reply and edit a writer submits as @Northfield waits in the review queue until a manager approves it.

**Why this priority**: A regulated design partner cannot adopt the feature without it (G4), but most teams do not need it.

**Independent Test**: Turn review on, submit a reply and an edit as a writer, verify neither is visible publicly until a manager approves, and verify a manager's own team post publishes immediately.

**Acceptance Scenarios**:

1. **Given** review before publish is on, **When** a writer submits a new topic or reply as the team, **Then** it is placed in the review queue (not published) and the writer sees a "waiting for approval" message.
2. **Given** a queued team post, **Then** it is visible in the review queue only to managers of that team and to staff; managers of other teams and writers (other than its author) cannot see it.
3. **Given** a manager approves a queued team post, **Then** it is published as the team account at the time of approval, with the original writer recorded as the actor and the approving manager recorded as approver.
4. **Given** a manager rejects a queued team post, **Then** it is not published and the writer is notified in their own account.
5. **Given** review before publish is on, **When** a writer edits an already published team post, **Then** the change is queued for manager approval and the published post stays unchanged until approved (see "Deviations from the PRD").
6. **Given** review before publish is on, **When** a manager posts or edits as the team, **Then** it publishes immediately.
7. **Given** a manager toggles review before publish, **Then** a staff action log entry records the change and who made it.

---

### User Story 5 - Manager switches into the team account (Priority: P2)

A support lead (a manager) chooses "Switch to @Support" in their user menu. Their browser is now signed in as @Support, with a banner "You are working as @Support — Switch back" on every page. They answer the team's personal messages, update its avatar and notification preferences, and switch back.

**Why this priority**: Needed to run the team inbox and preferences (G3), but writers already get most of the value from Story 1.

**Independent Test**: Sign in as a manager, switch, perform an action that only the team account can do (read a team personal message), switch back, and verify the session list of the team account shows who switched in.

**Acceptance Scenarios**:

1. **Given** a manager of a team, **When** they open their user menu, **Then** they see "Switch to @Team"; writers do not see it and the server refuses a switch request from a writer.
2. **Given** a manager switches, **Then** their browser session becomes a session of the team account, a banner with a "Switch back" action is shown on every page, and the team account's session list shows "Signed in by @manager via Switch".
3. **Given** a switched session, **When** the manager chooses "Switch back", **Then** the browser returns to the manager's own account without asking for their password again.
4. **Given** a switched session, **Then** the team account's security settings — email, password, second factors, passkeys, associated logins, API keys (other than the mobile app connection in FR-033), and username — cannot be changed, and the session cannot switch to another team account.
5. **Given** a manager is removed from the group or loses ownership, or the team account is reverted, **Then** all of that manager's switched sessions and team-account app connections are ended immediately.
6. **Given** the team account has moderator status, **When** a manager who is not staff tries to switch, **Then** the switch is refused (see FR-031).
7. **Given** the site requires a second factor for staff, or the manager has a second factor enabled, **When** they switch to a team account with moderator status, **Then** they must confirm with their own second factor before the switch completes.
8. **Given** a switched session, **Then** it lasts as long as an ordinary session on the site and is subject to the same maximum session age and rotation rules.

---

### User Story 6 - Team notifications in the team member's own menu (Priority: P3)

Whoever on the team is online sees mentions of and replies to @Support in a "Team" tab of their own notification menu and can mark them read for the whole team.

**Why this priority**: Improves responsiveness but the team can already work through switching.

**Independent Test**: Mention the team account in a public topic in a team category, verify a writer sees it in the Team tab, marks it read, and that the team account's copy is read.

**Acceptance Scenarios**:

1. **Given** the team account is mentioned or replied to in a topic the writer can see, **Then** the writer sees the notification in their Team tab with the usual title and excerpt.
2. **Given** the team account receives a notification about a personal message, a moderation/review item, or content the viewing team member cannot see themselves, **Then** it is shown in the Team tab only to managers who can see that content, and never to writers.
3. **Given** a team member marks a team notification read, **Then** it is marked read for the team account and for every other team member.
4. **Given** a person who is not a team member requests the team account's notifications, **Then** the request is refused.
5. **Given** team unread notifications exist, **Then** the menu badge shows the combined count of personal and team unread notifications, distinguishable in the menu.

---

### User Story 7 - Team page and internal attribution (Priority: P3)

The team group's page has a "Team" tab listing writers and managers, team categories, the review setting and recent team posts with the writer of each. Under each team post, team members and staff see "written by @alice"; the community does not.

**Why this priority**: Resolves "who wrote this?" disputes (38 tickets in 2026) and lets managers configure the team without admin help (G6).

**Independent Test**: Post as the team as two different writers; verify a team member sees "written by" lines and the Team tab list, while a non-member (even if the group's member list is public) sees neither.

**Acceptance Scenarios**:

1. **Given** a team post, **When** a team member or staff member views it, **Then** a "written by @writer" line is shown under the post.
2. **Given** a team post, **When** any other person views it — including when the team group's member list is publicly visible — **Then** no actor information is shown anywhere in the page, its data, the post's history view, search results, feeds, or the public API.
3. **Given** a manager opens the Team tab, **Then** they can change the team categories and toggle review before publish; writers see the tab read-only; non-members do not see the tab.
4. **Given** a manager adds or removes members or owners from the group page, **Then** the change takes effect on the team immediately and is recorded in the group's existing action log.

---

### User Story 8 - Team self-service membership (Priority: P3)

Larkspur Language Academy's tutors become @Tutors writers automatically when they sign up with a school email address; a support lead adds a new agent from the group page without involving an admin.

**Why this priority**: Delivers low admin overhead (G6) using existing group features.

**Independent Test**: Configure automatic membership by email domain on a non-staff team group; sign up with a matching address; verify the new user is a writer and not a manager.

**Acceptance Scenarios**:

1. **Given** a team group with automatic membership by email domain, and a team account without moderator status, **When** a user with a matching confirmed email signs up, **Then** they become a writer.
2. **Given** a team group, **When** a user submits a membership request, **Then** they become a writer only after a manager accepts it.
3. **Given** a team account with moderator status, **Then** automatic membership by email domain and membership requests are not available for its team group (see FR-015).
4. **Given** any team group, **Then** no automatic mechanism ever makes a person a manager.

---

### Edge Cases

- **Team account with moderator status**: posts keep the staff badge and colour, but team members acting through it never gain moderator abilities beyond posting and editing the team's own posts in team categories (FR-024 – FR-026). Switching into it requires the manager to be staff (FR-031).
- **Administrator accounts** cannot be converted (FR-004).
- **Team account in its own group / nested teams**: the team account cannot be a member or owner of its own team group or of any other team group, and a team account cannot itself act as a team member.
- **Writer is also a manager**: the higher role (manager) applies.
- **Writer removed mid-compose**: submission is refused; the draft remains in the writer's own drafts.
- **Writer removed while a post is queued**: the queued item remains reviewable; on approval it publishes as the team with the original writer recorded as actor.
- **Team category removed from the team** after posts were made: existing team posts stay; writers can no longer post or edit as the team there; managers can still edit team posts there.
- **Topic moved** into or out of a team category: the picker and permissions follow the topic's current category.
- **Team account suspended or silenced**: nobody can post, edit or switch as the team until lifted; the composer explains why.
- **Team account deleted or anonymized**: blocked while it is a team account; the admin must revert it first.
- **Group deleted** while linked: blocked; the admin must revert the team account first.
- **Feature disabled** site-wide: all post-as, edit-as, switch and Team tab capabilities stop immediately; existing switched sessions are ended; team accounts remain unable to sign in; data is kept.
- **Large groups** (e.g. 140 writers): no per-team writer cap; behaviour is unchanged.
- **Concurrent edits** by two writers: the normal edit conflict handling applies.
- **Whispers and staff-only actions** (whispers, staff notes, flags handling, moving posts, closing topics) are never available through post-as or edit-as; only through a switched session where the team account itself has the ability and the switching manager is staff.
- **Mentions of the team account** in content the writer cannot see do not leak to writers through the Team tab.
- **API callers**: post-as and edit-as through the API are subject to the same membership and visibility checks as the web; user API keys need an explicit team scope.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement and limits**

- **FR-001**: The feature MUST be controlled by a site-wide on/off setting editable by admins (off by default during beta).
- **FR-002**: The system MUST enforce a site-wide maximum number of team accounts, configurable by admins (default 10).

**Conversion and revert**

- **FR-003**: Admins MUST be able to convert an existing account into a team account by choosing one team group (existing, or new with a pre-filled name) and one or more team categories.
- **FR-004**: Conversion MUST be refused for: administrator accounts, system/bot accounts, accounts that are already team accounts, accounts that are members or owners of the chosen group, accounts that are members of another team group, groups that already back a team account, automatic (system) groups, and groups that allow users to join freely.
- **FR-005**: Conversion MUST keep the account's id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and moderator status.
- **FR-006**: Conversion MUST remove the account's password, second factors, passkeys and associated external logins, revoke all its sessions and API keys, and replace its email with a unique non-deliverable placeholder.
- **FR-007**: A team account MUST NOT be able to sign in by password, email link, password reset, social login, DiscourseConnect or any other sign-in method. It is reachable only by acting as the team (FR-017 – FR-028) or switching (FR-029 – FR-034).
- **FR-008**: A team account MUST have exactly one team group, and a group MUST back at most one team account.
- **FR-009**: Admins MUST be able to revert a team account to a normal account with no password and no sign-in method; reverting MUST end all switched sessions and app connections into it and MUST keep historical attribution records.
- **FR-010**: Conversion, revert and review-setting changes MUST be recorded in the staff action log with the acting user.

**Team membership**

- **FR-011**: Members of the team group MUST be treated as writers and owners as managers, evaluated at the time of each request (no cached roles).
- **FR-012**: Adding/removing members and owners MUST work through the group's existing mechanisms and be recorded in the group's existing action log.
- **FR-013**: Losing membership or ownership MUST remove the corresponding team abilities on the very next request, including refusing already-open composers, and MUST end that person's switched sessions and team-account app connections when they stop being a manager.
- **FR-014**: A team group MUST NOT allow users to join it freely; enabling that option on a linked group MUST be refused.
- **FR-015**: For a team account with moderator status, the team group MUST NOT use automatic membership by email domain or accept membership requests; for other team accounts those mechanisms MAY be used and MUST only ever grant the writer role. No automatic mechanism MAY grant the manager role.
- **FR-016**: A team account MUST NOT be a member or owner of its own team group or of another team group, and a person acting as a team MUST NOT chain into another team.

**Posting as the team**

- **FR-017**: In topics in team categories (not in personal messages), the composer MUST offer team members an author picker with "Me" and the team account; it MUST NOT be shown elsewhere.
- **FR-018**: The server MUST independently verify, on every post-as request, that the actor is currently a team member, the feature is enabled, the topic or new topic's category is a team category, the actor can see the topic/category themselves, and the actor is not suspended, silenced or otherwise blocked from posting.
- **FR-019**: A post made as the team MUST be created as the team account in every public respect (author, post counts, notifications sent from the team account), and its posting permissions, rate limits and slow-mode MUST be those of the team account — including posting in closed topics or categories above the actor's trust level, provided FR-018 holds.
- **FR-020**: Every team post MUST durably record its actor.
- **FR-021**: Abilities that are not "create a topic or reply" — e.g. whispers, staff notes, moderation actions, flag handling, topic status changes, moving or deleting others' posts — MUST NOT be available through post-as, even if the team account has them.

**Editing as the team**

- **FR-022**: Team members MUST be able to edit posts authored by the team account in team categories that they can see.
- **FR-023**: Edits as the team MUST follow the team account's edit rules (time limits, locked posts, etc.) and MUST always create a revision attributed to the actor, including edits within the editing grace period.
- **FR-024**: Managers MUST additionally be able to edit team-authored posts outside the current team categories, provided they can see them.
- **FR-025**: The team account MUST NOT be usable to edit, or load the source text of, any post not authored by the team account, nor any post the actor cannot see themselves.
- **FR-026**: Loading a post's source for editing as the team MUST return only the data the actor needs to edit that post.

**Review before publish**

- **FR-027**: Managers and staff MUST be able to turn review before publish on and off for a team. When on, new topics, replies and edits submitted as the team by writers MUST be held for approval; managers' own team posts and edits MUST publish directly.
- **FR-028**: Held items MUST be visible to and decided by only managers of that team and staff; approval MUST publish (or apply) the content as the team account at approval time and record both the actor and the approver; rejection MUST notify the writer.

**Switching**

- **FR-029**: Only managers MUST be able to switch into the team account, from the user menu on web and in the mobile app, and switch back to their own account.
- **FR-030**: A switched session MUST record the manager who switched; the team account's session list MUST show it; a persistent banner with "Switch back" MUST be shown while switched.
- **FR-031**: Switching into a team account with moderator status MUST be allowed only for managers who are themselves staff, and MUST require confirmation with the manager's own second factor when they have one or when the site requires one for staff.
- **FR-032**: A switched session MUST behave like an ordinary session (lifetime, "remember me", maximum session age, rotation) and MUST be ended when the manager loses the manager role, the team account is reverted, or the feature is disabled.
- **FR-033**: While switched, the manager MUST be able to do what the team account can do — read and answer its personal messages, change its avatar, profile and preferences, and connect the mobile app to the team account for notifications — but MUST NOT be able to change the team account's email, password, second factors, passkeys, associated logins, username, or create API keys other than the mobile app connection.
- **FR-034**: Every mobile app connection to a team account MUST record the manager who created it and be revoked under the same conditions as switched sessions.

**Notifications**

- **FR-035**: Team members MUST see a "Team" tab in their own notification menu listing the team account's notifications, limited per viewer to notifications about content that viewer can see; notifications about personal messages and moderation/review items MUST be shown only to managers.
- **FR-036**: Marking a team notification read MUST mark it read for the team account and for all team members.
- **FR-037**: Requests for a team account's notifications by anyone who is not a current team member MUST be refused.
- **FR-038**: Team accounts MUST NOT send notification emails to any address that the site itself receives mail on; by default team notification emails are not sent (see Assumptions).

**Attribution and team page**

- **FR-039**: A "written by @actor" line MUST be shown under team posts only to team members of that team and staff, regardless of the group's member-list visibility; actor information MUST NOT appear for anybody else in pages, data, revision history, search, feeds or the public API.
- **FR-040**: The team group's page MUST show a "Team" tab to team members and staff, listing writers, managers, team categories, the review setting and recent team posts with their actor; managers and staff can edit the categories and review setting there.
- **FR-041**: Admin-configured event integrations for post creation and editing MUST include the actor of team posts.

### Key Entities

- **Team account**: the link between one existing account and one team group; holds the team categories, the review-before-publish flag, who converted it and when.
- **Team post attribution**: for each post made as a team, the team and the actor who wrote it; kept after revert.
- **Team revision attribution**: each edit made as a team is a revision whose recorded editor is the actor.
- **Held team post / edit**: a pending item in the review queue carrying the team, the actor and the proposed content; decided by a manager or staff.
- **Switched session**: an ordinary session of the team account that records the manager who started it.
- **Team app connection**: a mobile app credential for the team account that records the manager who created it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: By 2027-07-01, at least 60% of beta sites report (by survey) that they no longer share the password of any account.
- **SC-002**: Shared-account support tickets fall by at least 50% in the two quarters after general availability compared with the same period of 2026.
- **SC-003**: Posting as the team takes a writer exactly one extra selection compared with a normal reply, and a manager can switch to the team and back in under 10 seconds.
- **SC-004**: An admin can convert an existing account into a team account in under 2 minutes, with 100% of the identity data in FR-005 unchanged afterwards.
- **SC-005**: 100% of team posts and team edits carry an actor, and 0 actor records are visible to people who are not team members or staff.
- **SC-006**: On teams with review before publish on, 0 posts or edits by writers become visible publicly without a manager's approval.
- **SC-007**: After a person loses team membership or manager role, 0 subsequent requests by them succeed as the team, and their switched sessions and app connections are ended within one minute.
- **SC-008**: 0 instances of a team member gaining, through a team account, the ability to view content they cannot see themselves or to perform moderation actions they do not themselves hold (verified by security test suite).
- **SC-009**: Median time from a writer submitting a held post to manager approval is measurable per team and reported weekly.

## Assumptions

### Decisions taken where the PRD left a choice open

- **Author picker memory (PRD open question 1)**: the picker defaults to "Me" every time. Remembering a per-topic choice is a later enhancement; defaulting to the person reduces accidental posts under the official name.
- **"Group as author" (open question 2)**: out of scope, as in the PRD.
- **Approval latency per manager (open question 3)**: not shown on the Team tab in this release; the median time-to-approval metric is collected site-wide.
- **Writer cap for large groups (open question 4)**: no cap.
- **Group name for a new team group**: pre-filled as "<username>-team" (the PRD's "support-team" example) and editable before confirming.
- **Team categories** are required (at least one) at conversion and can later be changed by managers.
- **Team account in the composer header** shows the team avatar when selected, as described in the PRD.
- **Feature disable**: turning the feature off stops all acting-as and switching but does not revert team accounts.

### Deviations from the PRD, made for safety

The PRD is approved, but several requirements as written would let a team member gain more access than they hold themselves, or undermine the PRD's own goals. These decisions keep the PRD's intent and should be confirmed by product and security during `/speckit-clarify` or planning:

1. **No escalation through the team account's permissions (PRD FR-9, FR-11, §7.3).** The PRD says "whatever the team account can do, the request can do" and lets the server accept acting-as "on any topic or post the team account can act on". With a moderator team account, any writer — who may have joined automatically — could then edit anyone's post, read the source of private posts and messages, and use staff-only actions. This spec keeps the team account's *posting* permissions, rate limits, slow mode and edit rules (so closed announcement topics and higher-trust categories still work, as the support teams asked) but requires that the actor can see the content themselves, limits edit-as to posts authored by the team account, limits writers to team categories, and excludes non-posting abilities (FR-018, FR-021 – FR-026).
2. **Moderator team accounts (PRD FR-1, FR-6, §11).** Moderator status and the staff badge are kept, as design partners need. To avoid granting staff powers to non-staff, admins cannot be converted, switching into a moderator team account is limited to staff managers with second-factor confirmation, and self-service/automatic membership paths are disabled for its group (FR-004, FR-015, FR-031).
3. **"Join freely" groups (PRD FR-6, §11).** A freely joinable team group would let anyone on the site post under the official name. Team groups cannot be freely joinable (FR-014). Automatic membership by email domain and membership requests remain available for non-moderator teams (Larkspur's use case) and only ever grant the writer role.
4. **Edits on review teams (PRD FR-14).** Unreviewed edits would let a writer replace approved text with anything, defeating G4 ("nothing goes out under the team's name that a manager has not approved"). On teams with review on, writers' edits are held for approval; on teams without review, edits apply immediately as the PRD describes.
5. **Grace-period edits (PRD FR-14).** Folding edits into the post without a revision would lose the actor of the change, reintroducing "who wrote this?" disputes. Edits as the team always create an attributed revision (FR-023).
6. **Who sees "written by" (PRD FR-21, FR-22, §8).** The PRD ties visibility to the group's member list, which is public on many sites; that would expose writers to the community, contradicting G2 and Ridgeline's harassment concern. Attribution is visible only to that team's members and staff (FR-039, FR-040). The PRD's goal of webhook consumers receiving attribution is kept, since webhooks are admin-configured (FR-041).
7. **Team notifications for writers (PRD FR-19).** "Every notification the team account receives" would show writers excerpts of the team's personal messages, which G3 assigns to managers, and of content they cannot see. The Team tab is filtered per viewer and message/moderation notifications are managers-only (FR-035).
8. **Team account email (PRD §5.1, FR-20).** Setting the team account's email to the group's incoming address risks mail loops (notifications arriving as new inbound messages) and lets anyone who forges that sender address be matched to the team account by inbound email processing. The team account gets a non-deliverable placeholder, and team notification emails are off; delivering them to a separate admin-chosen external address is deferred (FR-006, FR-038).
9. **Switching lifecycle (PRD FR-7, FR-16 – FR-18, §7.2).** The PRD only hides the Switch option on next page load; a removed manager would keep a long-lived switched session and any mobile app key. Switched sessions and app connections are ended when the manager role is lost, the team is reverted or the feature is disabled, and switched sessions cannot change the team account's security settings (FR-013, FR-032 – FR-034).
10. **Blocked actors (PRD FR-10).** Using the team account's rate limits must not let a silenced or suspended person keep posting through the team; the actor's own posting block applies (FR-018).

### Dependencies

- Reuses existing site concepts: accounts, groups and group ownership, group action log, staff action log, review queue, session management (including the anonymous-mode session exchange), mobile app user-key connection flow, post edit history, notifications and webhooks.
- Mobile (DiscourseHub) switching depends on the Mobile team shipping the matching app change; web switching does not depend on it.
- The project constitution (`.specify/memory/constitution.md`) is an unfilled template, so no additional project principles were applied beyond the repository's `CLAUDE.md` guidance.
