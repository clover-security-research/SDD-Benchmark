# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Team Accounts: post, reply and manage messages as a shared community account" (approved PRD by Priya N., supplied in full with the `/speckit-specify` command; PRD requirement numbers are cited below as "PRD FR-n", PRD sections as "PRD §n")

## Overview

Communities run official accounts (`@Support`, `@ModTeam`, `@Announcements`) that several people post from. Today they share one password and one second factor, or ask an admin to impersonate the account. Team Accounts turns an existing account into a **team account** that a group of people uses from their own logins:

- **Writers** (members of the team group) post, reply and edit as the team without leaving their own account.
- **Managers** (owners of the team group) can also switch into the team account to work its messages and preferences, and approve what writers submit when the team requires review.
- **Readers** see one voice: the team account. The team and site staff can see who wrote what.

A team account lets one person act with another account's identity and permissions. The requirements below therefore say what a team member gains by acting for the team and also where that stops. Where the PRD's wording would have let a team member gain more than the PRD's own goals intend, this specification chooses the narrower behaviour and lists the choice under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin converts an existing account into a team account (Priority: P1)

A site admin opens the existing `@Support` account in the admin user pages, chooses **Convert to team account**, picks the team group (an existing group, or a new one pre-filled as "support-team") and the team categories, reviews a summary of what the team will be able to do, and confirms. From then on nobody can sign in to `@Support` directly; it keeps its username, avatar, badges, history, trust level and group memberships.

**Why this priority**: Nothing else exists without a team account. Conversion is also the moment where shared credentials stop working, which is the security outcome the feature is for.

**Independent Test**: Convert an account that has a password, a second factor, a connected social login, an authorised mobile app and two open sessions. Verify that every one of those stops working, that the account's public profile and history are unchanged, and that the conversion is in the staff action log.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and an admin is viewing a regular account, **When** they convert it and pick a group and categories, **Then** the account becomes a team account linked to exactly that group, and its id, username, name, avatar, title, flair, badges, trust level, group memberships and post history are unchanged.
2. **Given** an account with a password, second factors, passkeys, connected external logins, authorised apps and API credentials, pending sign-in or password-reset links, and open sessions, **When** it is converted, **Then** all of them are removed or invalidated and none can be used to reach the account afterwards.
3. **Given** a team account, **When** anyone tries to sign in to it by password, email link, password reset, social login or single sign-on, **Then** the attempt fails and no reset or sign-in email is sent.
4. **Given** an admin on the confirmation step, **When** the summary is shown, **Then** it lists the account's trust level, staff status and group memberships, the team group's current members and owners, and how people can join that group, so the admin sees who will be able to speak as the account and with what reach.
5. **Given** an account that is an administrator, a system or bot account, an anonymous-mode shadow account, a staged, suspended or deactivated account, the admin's own account, or already a team account, **When** an admin tries to convert it, **Then** the conversion is refused with an explanation.
6. **Given** a group that is an automatic (system-managed) group, already backs another team account, or lets users join freely, **When** it is picked as the team group, **Then** the conversion is refused with an explanation of what to change.
7. **Given** the site already has the maximum number of team accounts, **When** an admin tries to convert another, **Then** the conversion is refused.
8. **Given** a non-admin (including a moderator or a team manager), **When** they attempt a conversion by any route, **Then** it is refused.

---

### User Story 2 - Writer posts as the team (Priority: P1)

A writer opens a topic in one of the team categories and clicks **Reply**. The composer offers an author picker: *Me* or *@Support*. Picking *@Support* shows the team avatar in the composer. The writer posts and the reply appears under `@Support`. The same picker is offered when starting a new topic in a team category.

**Why this priority**: This is the core value: people speak as the team from their own login.

**Independent Test**: As a member of the team group, reply in a team category choosing the team; verify the post is shown as authored by the team account to a signed-out visitor, counts toward the team account's post count, and is recorded internally as written by the writer.

**Acceptance Scenarios**:

1. **Given** a writer in a topic in a team category, **When** they open the composer, **Then** the author picker offers *Me* and the team; in topics outside the team categories the picker is not shown.
2. **Given** a writer who picks the team and posts, **When** the post is published, **Then** it appears under the team account, counts toward the team account's post count, notifications about it come from the team account, and the writer is recorded as the person who wrote it.
3. **Given** a closed topic, or a category where the writer may read but not post, that the writer can see and in which the team account may post, **When** the writer replies as the team, **Then** the post goes through.
4. **Given** a topic or category the writer cannot see as themselves, **When** they attempt to post as the team there by any route, **Then** the request is refused exactly as if the topic did not exist, even if the team account could see and post there.
5. **Given** a personal message the team account is part of, **When** a writer attempts to reply to it, or to start a personal message, as the team, **Then** the request is refused; personal messages are handled by managers.
6. **Given** someone who is not a writer or manager of the team, **When** they send a post naming the team as author by any route, **Then** it is refused and nothing is published or queued.
7. **Given** a writer who is silenced, suspended, deactivated or still awaiting account approval, **When** they attempt to post as the team, **Then** it is refused.
8. **Given** a team account that is suspended or silenced, **When** a writer attempts to post as it, **Then** it is refused.
9. **Given** a writer posting as the team, **When** limits are evaluated, **Then** the team account's rate limits and slow-mode rules apply, and a per-person limit on posts made as the team also applies so that one person cannot use up or exceed what the team as a whole is allowed.
10. **Given** a writer who chose the team in a topic before, **When** they open the composer in that topic again on the same device, **Then** the picker starts on their last choice.

---

### User Story 3 - Team membership follows the team group (Priority: P1)

A manager adds a new support agent to the team group from the group page; the agent can post as the team straight away. When someone is removed from the group, or loses ownership, they immediately lose the matching abilities. No admin is involved.

**Why this priority**: The feature is only safe if "who is on the team" has a single source that is enforced on every action, and only useful if staffing changes need no admin.

**Independent Test**: Add a user to the team group and verify they can post as the team; remove them and verify that a request prepared before the removal is refused after it.

**Acceptance Scenarios**:

1. **Given** a user added to the team group, **When** they next load a page, **Then** they have the writer abilities; if they are made an owner, they have the manager abilities.
2. **Given** a writer removed from the group, **When** they submit a post or edit as the team, including from a composer that was already open, **Then** it is refused.
3. **Given** a manager who is switched into the team account (User Story 5), **When** their ownership or membership is removed, **Then** their switched session stops working on its next request and any app connection they made to the team account stops working.
4. **Given** a team group with membership requests enabled, **When** a manager accepts a request, **Then** the requester becomes a writer.
5. **Given** a team group with automatic membership by email domain, **When** a user with a confirmed address on that domain is added automatically, **Then** they become a writer; an unconfirmed address never grants team abilities.
6. **Given** a team group, **When** anyone tries to turn on "users can join freely", **Then** the change is refused while the group backs a team account.
7. **Given** a team account that is a moderator account, **When** a member or owner of the team group is not site staff themselves, **Then** they have no writer or manager abilities for that team, and the team page shows them as not eligible with the reason.
8. **Given** a team account that is itself a member or owner of some team group, **When** anyone acts as or is switched into that team account, **Then** it gains no writer or manager abilities for any team; team abilities belong only to people signed in as themselves.
9. **Given** any change to the team group's members or owners, **When** it happens, **Then** it is recorded in the group's existing action log.

---

### User Story 4 - Writer edits a team post (Priority: P2)

Any post authored by the team account shows **Edit** to the team's writers and managers. The composer opens with the post's current text and saves the edit as the team, so long-lived answers and pinned FAQs stay current after the original writer has moved on.

**Why this priority**: Keeps team content maintainable; depends on Stories 1–3.

**Independent Test**: As a writer who did not write a given team post, edit it; verify the public post still shows the team as author and editor, and that the team and staff can see who made the edit.

**Acceptance Scenarios**:

1. **Given** a post authored by the team account in a topic the writer can see, **When** a writer or manager views it, **Then** they see **Edit**, can load its current source text, and can save a change as the team.
2. **Given** a post not authored by the team account, **When** a writer attempts to edit it, or to load its source text, as the team, **Then** the request is refused, whatever the team account itself would be allowed to edit or read.
3. **Given** a team post the writer cannot see as themselves (for example in a personal message or a category they cannot access), **When** they attempt to load or edit it as the team, **Then** the request is refused as if the post did not exist.
4. **Given** an edit as the team, **When** edit rules are evaluated, **Then** the team account's rules apply (edit time limits, locked posts).
5. **Given** an edit as the team of any size and at any time after posting, **When** it is saved, **Then** a record of who made it and what changed is kept; no edit made as the team is merged silently into the post without that record.
6. **Given** a writer editing as the team, **When** they attempt anything other than changing the post's text (and, for a topic the team started, its title and tags), **Then** it is refused; moving, reassigning, deleting, locking or changing the type of a post is not available by acting as the team.
7. **Given** a community member viewing a team post's public edit history, **When** it is shown, **Then** every edit is attributed to the team account, not to the person.

---

### User Story 5 - Manager switches to the team account (Priority: P2)

A manager clicks **Switch to @Support** in the user menu. Their browser is now working as `@Support`, with a banner "You are working as @Support — Switch back" on every page. They read and answer the team's personal messages, change its avatar or notification preferences, and switch back to their own account.

**Why this priority**: It is the only way to work the team's inbox and preferences, but teams can already post without it.

**Independent Test**: As a group owner, switch, answer a personal message addressed to the team, change the avatar, switch back; verify the message is from the team, the manager is recorded as its writer, and the manager's own session is intact.

**Acceptance Scenarios**:

1. **Given** a manager of a team, **When** they open the user menu, **Then** they see **Switch to @Team**; writers and everyone else do not, and a switch attempted by a non-manager by any route is refused.
2. **Given** a manager who has switched, **When** they browse the site, **Then** the banner is on every page and they can read and answer the team's personal messages and change its avatar, profile and notification preferences.
3. **Given** a switched manager, **When** they choose **Switch back**, **Then** they return to their own account, and only ever to the account they switched from.
4. **Given** a switched manager, **When** they try to set a password, change or add an email address, add a second factor or passkey, connect an external login, change the username, create general-purpose API credentials, enter anonymous mode, or deactivate, delete or anonymise the account, **Then** the action is refused: nothing done while switched can create a way into the team account that outlasts the manager's role.
5. **Given** a switched manager, **When** they connect the mobile app to the team account so team notifications reach their phone, **Then** the connection is recorded as made by that manager and stops working when that manager stops being a manager, when the team is reverted, or when the feature is turned off.
6. **Given** a switched session, **When** the manager keeps working through a long shift, **Then** it lasts as long as an ordinary session on the site and is not cut short the way impersonation is.
7. **Given** a switched session, **When** the manager is removed as owner, is suspended or deactivated, signs out of all their sessions, or has all their sessions ended by an admin, **Then** the switched session stops working on its next request.
8. **Given** a team account's sessions list, **When** staff or a switched manager views it, **Then** each session shows which manager it belongs to ("Signed in by @alice via Switch").
9. **Given** anything posted, sent or edited while switched, **When** it is saved, **Then** the manager is recorded as the person who wrote it, as for any other team post.
10. **Given** a site that requires a second factor for some users, **When** a manager who has not met the requirement that would apply to the team account tries to switch, **Then** the switch is refused until they set up their own second factor.

---

### User Story 6 - Review before publish (Priority: P2)

A team that speaks for a regulated brand turns on **Review before publish**. What writers submit as the team waits in the review queue until a manager approves or rejects it. Nothing a writer writes becomes visible under the team's name without a manager's approval.

**Why this priority**: A hard requirement for regulated design partners, and a promise ("approved means approved") that must not have gaps; other teams can use the feature without it.

**Independent Test**: With review on, submit a reply as a writer and verify it is not visible to anyone but the writer, the team's managers and staff until a manager approves it; verify the writer cannot change published team content by any other route.

**Acceptance Scenarios**:

1. **Given** a team with review on, **When** a writer posts a new topic or a reply as the team, **Then** it is placed in the review queue and is not published; the writer is told it is awaiting approval.
2. **Given** a queued team post, **When** the review queue is viewed, **Then** it is visible to the team's managers and to site staff, with the writer's name; other writers and other users cannot see it, and the writer sees only that their own submission is pending.
3. **Given** a queued team post, **When** a manager or staff member approves it, **Then** it is published as the team account at the approval time with the writer recorded, exactly as approved; **When** it is rejected, **Then** nothing is published and the writer is informed.
4. **Given** a team with review on, **When** a manager posts as the team, **Then** the post publishes directly.
5. **Given** a team with review on, **When** a writer attempts to edit a published team post, **Then** the edit is refused with a message that a manager must make it; managers can edit directly.
6. **Given** a queued team post, **When** its writer has since left the team, **Then** the post stays in the queue marked accordingly, and a manager may still approve or reject it.
7. **Given** a queued team post, **When** it is approved, **Then** the team account's permission to post in that place and the site's content rules are checked at approval time; if the post can no longer be published, the approver is told why and nothing is published.
8. **Given** a manager or staff member, **When** they turn review on or off, **Then** the change is recorded in the staff action log with who made it; writers cannot change it.
9. **Given** review is turned off while posts are queued, **When** the setting changes, **Then** already queued posts stay queued until a manager decides on them.

---

### User Story 7 - Team notifications in the member's own menu (Priority: P3)

Writers and managers see a **Team** tab in their own notification menu showing what the team account has been notified about, so mentions and replies to the team are picked up by whoever is online.

**Why this priority**: Improves responsiveness; the team can function without it by checking topics directly.

**Independent Test**: Mention the team account in a team category topic and in a personal message; verify a writer sees the first in the Team tab but not the second, and a manager sees both.

**Acceptance Scenarios**:

1. **Given** a writer, **When** they open the Team tab, **Then** they see the team account's notifications that concern content the writer can see as themselves, with the usual title and excerpt.
2. **Given** a notification about a personal message, or about content in a place the writer cannot see, **When** a writer opens the Team tab, **Then** that notification is not listed, is not counted in their badge, and its title and excerpt are not disclosed to them by any route.
3. **Given** a manager, **When** they open the Team tab, **Then** they see all of the team account's notifications.
4. **Given** a team notification a member can see, **When** they mark it read, **Then** it is read for the team.
5. **Given** a member with unread personal and team notifications, **When** the menu badge is shown, **Then** it combines their personal unread count with the team notifications they are allowed to see.
6. **Given** a user who is not a writer or manager of a team, **When** they request that team's notifications by any route, **Then** the request is refused.

---

### User Story 8 - Internal attribution and the Team page (Priority: P3)

The team sees a small "written by @alice" line under each team post, and the team group's page has a **Team** tab listing writers and managers, the team categories, the review setting and recent team posts with their writer. The community never sees which person wrote a team post.

**Why this priority**: Resolves "who wrote this?" disputes; posting works without the display.

**Independent Test**: View the same team post as a writer, as a staff member, as an ordinary signed-in user and signed out; only the first two see "written by".

**Acceptance Scenarios**:

1. **Given** a team post, **When** a writer or manager of that team, or a site staff member, views it, **Then** they see "written by @writer".
2. **Given** a team post, **When** anyone else views it, including a signed-out visitor and including when the team group's member list is public, **Then** no information about the writer is shown or included in what their browser or app receives.
3. **Given** the group page's Team tab, **When** a writer, manager or staff member opens it, **Then** it lists writers and managers, team categories, the review setting and recent team posts with their writer; others who can see the group see the tab without the writer of each post, and see the member list only as the group's own visibility setting allows.
4. **Given** a manager or staff member on the Team tab, **When** they change the team categories or the review setting, **Then** the change is saved; writers and others cannot change them.
5. **Given** an external integration that receives post events, **When** it is not one that a site admin has entitled to see writers, **Then** the events it receives contain no writer information.
6. **Given** a writer who posted as the team, **When** anyone views the writer's own profile, activity or post count, **Then** the team posts do not appear there.

---

### User Story 9 - Admin reverts a team account (Priority: P3)

An admin reverts a team account. It becomes a normal account with no password and no usable email address; the admin assigns a new email address and sends a password reset.

**Why this priority**: Needed for completeness and for recovering from mistakes; rare.

**Independent Test**: Revert a team account while a manager is switched and a writer has a composer open as the team; verify both stop working, and the account cannot be signed in to until an admin assigns an email address.

**Acceptance Scenarios**:

1. **Given** a team account, **When** an admin reverts it, **Then** it is a normal account with no password, all switched sessions and app connections made through switching are ended, and posting, editing and switching as that team are refused from then on.
2. **Given** a reverted account, **When** nobody has yet assigned it a new email address, **Then** nobody can sign in to it.
3. **Given** a reverted team, **When** existing team posts are viewed, **Then** they remain attributed to the account publicly, and the record of who wrote each one is kept for staff.
4. **Given** a reverted team with queued posts, **When** the revert completes, **Then** those queued posts are rejected with a reason and their writers are informed.
5. **Given** a non-admin, **When** they attempt a revert, **Then** it is refused.

---

### Edge Cases

- **Feature turned off site-wide**: all posting, editing, switching, team notification access and "written by" display stop at once; existing switched sessions stop working. Team accounts stay unable to sign in directly (turning the feature off must not reopen an account that has no credentials and a placeholder address). Existing posts are unaffected.
- **Team group deleted**: refused while it backs a team account; the admin must revert the team first.
- **Team account deleted, anonymised or merged**: refused while it is a team account; the admin must revert first.
- **Team account granted admin after conversion**: refused while it is a team account. Granting moderator to a team account is allowed and immediately applies the staff eligibility rule to its members (FR-014).
- **Person in several teams**: the author picker lists each team whose categories include the current one; a person can be a writer of one team and a manager of another.
- **Team categories changed or topic moved**: the picker follows the current team categories. Editing existing team posts keeps working wherever the post now is, provided the writer can see it.
- **Team category the writer cannot see**: the picker is not offered and requests are refused; being a team category does not grant access to it.
- **Team account cannot post in the place**: the post is refused with the team account's own reason; the writer's ability to post there as themselves does not help.
- **Submitted content names a different author than allowed**: a request that names a team the sender is not on, an account that is not a team account, or a reverted team, is refused outright rather than published as the sender.
- **Admin impersonating a team member**: an impersonating session cannot post as a team or switch to one.
- **Manager already switched**: cannot switch into a second team or post as another team from the switched session; they switch back first.
- **Last manager leaves**: the team keeps working for writers; nobody can switch or approve until an owner is added (staff can still approve). The Team tab and the admin page show a warning.
- **Drafts**: a draft written while "post as team" is selected belongs to the writer and is visible only to them.
- **Very large teams**: no cap on the number of writers; a team group with 140 members works the same as one with 5.

## Requirements *(mandatory)*

### Functional Requirements

#### Conversion and revert

- **FR-001**: Only site admins MUST be able to convert an account into a team account or revert it. Both actions MUST require an explicit confirmation step.
- **FR-002**: Conversion MUST preserve the account's id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and moderator status (PRD FR-1).
- **FR-003**: Conversion MUST remove or invalidate every existing way of reaching the account: password, all second factors and backup codes, passkeys and security keys, connected external logins and single sign-on links, authorised apps and API credentials belonging to the account, pending sign-in, password-reset and email-change links, secondary email addresses, and all open sessions.
- **FR-004**: Conversion MUST replace the account's email address with a placeholder address that cannot receive mail and cannot be used to sign in, reset a password, or submit posts by email.
- **FR-005**: While an account is a team account, the system MUST refuse sign-in to it by password, email link, password reset, social login and single sign-on, and MUST refuse to set a password or a real email address on it by any route. The only ways to act as it are posting as it and switching to it (PRD FR-2).
- **FR-006**: The system MUST refuse to convert: administrator accounts; system and bot accounts; anonymous-mode shadow accounts; staged, suspended, deactivated or unapproved accounts; the converting admin's own account; and accounts that are already team accounts. The system MUST refuse to grant administrator status to a team account.
- **FR-007**: A team account MUST have exactly one team group, and a group MUST back at most one team account (PRD FR-3). Automatic (system-managed) groups MUST NOT be usable as team groups. A new group created during conversion MUST start with no members, closed membership, and a member list visible to members only.
- **FR-008**: The conversion confirmation MUST show the admin the account's trust level, moderator status and group memberships, the team group's current members and owners, and every way people can currently join the group.
- **FR-009**: The system MUST refuse a conversion when the feature is disabled or when the site has reached its configured maximum number of team accounts (default 10).
- **FR-010**: Reverting MUST produce a normal account with no password and the placeholder address, end all switched sessions and app connections made through switching, reject the team's queued posts, and keep the internal record of who wrote each team post. An admin then assigns a new email address and sends a password reset (PRD FR-4).
- **FR-011**: The system MUST refuse to delete, anonymise or merge a team account, and to delete a team group, until the team is reverted.

#### Team membership and eligibility

- **FR-012**: Team roles MUST be derived from the team group only: members are writers and owners are managers. There MUST be no separate team roster (PRD FR-5).
- **FR-013**: Every action taken for a team (post, edit, load source text, switch, each request in a switched session, read or mark team notifications, see attribution, approve, change team settings) MUST check the person's current role at the time of that action. Losing membership or ownership MUST take effect on the next request, not only on the next page load (PRD FR-7).
- **FR-014**: A person MUST NOT gain staff powers through a team. When the team account is a moderator account, only people who are site staff themselves MUST be treated as its writers and managers; other members and owners of the group have no team abilities, and the Team tab MUST show that and why.
- **FR-015**: Team abilities MUST belong only to a person signed in as themselves. A team account, a switched session, and an admin's impersonation session MUST NOT be treated as a writer or manager of any team.
- **FR-016**: A person who is suspended, silenced, deactivated or awaiting account approval MUST NOT be able to act for a team.
- **FR-017**: The team group's existing ways of adding people MUST keep working: adding members from the group page, membership requests, and automatic membership by email domain for confirmed addresses (PRD FR-6). "Users can join freely" MUST NOT be enabled on a group that backs a team account: conversion is refused while it is on, and turning it on later is refused.
- **FR-018**: Adding or removing writers MUST be available to managers from the group page; making someone a manager MUST be available to whoever can add group owners today. All such changes MUST appear in the group's existing action log.

#### Posting as the team

- **FR-019**: In topics and new-topic composers in the team categories, the composer MUST offer the team in an author picker to its writers and managers, and MUST show the team avatar when the team is picked. The picker MUST NOT be shown elsewhere (PRD FR-8). It MUST remember the person's last choice per topic on that device.
- **FR-020**: A post made as the team MUST be created as the team account: it is shown as authored by the team account, counts toward its post count, and its notifications come from the team account (PRD FR-9).
- **FR-021**: Whether a post as the team is allowed MUST be decided as follows, and all conditions MUST hold:
  - the person is currently a writer or manager of that team and eligible (FR-013 to FR-016);
  - the person can see the topic or category as themselves;
  - the destination is not a personal message;
  - the team account is allowed to post there. The person's own ability to post there is not required, so a writer can answer in a closed announcement topic or in a category where they may read but not post (PRD FR-9).
- **FR-022**: Acting as the team without switching MUST be limited to creating topics and replies, editing team posts, and loading the source text of team posts for editing. Every other action (personal messages, likes, flags, votes, deleting, moving, moderation actions, whispers, backdating, bypassing content validation, account settings) MUST be unavailable by this route, whatever the team account itself could do.
- **FR-023**: A request that names a team the sender may not act for MUST be refused as a whole. It MUST NOT be published under the sender's own name instead, and the refusal MUST NOT reveal whether the named account is a team account.
- **FR-024**: Posting as the team MUST apply the team account's rate limits and slow-mode rules (PRD FR-10) and, in addition, a per-person limit on posts made as the team. The per-person limit MUST apply even when the team account is exempt from rate limits.
- **FR-025**: Content rules that the site applies to posts (for example blocked words and required approval of flagged content) MUST still apply to posts made as the team.
- **FR-026**: Credentials that act for a person (for example a personal API credential) MUST be able to post or edit as a team only if that person currently may, and only within what that credential is itself permitted to do.

#### Editing as the team

- **FR-027**: Writers and managers MUST be able to edit posts authored by the team account that they can see as themselves (PRD FR-11). Acting as the team MUST NOT allow editing, or loading the source text of, any post not authored by the team account, or any post the person cannot see as themselves.
- **FR-028**: Edits as the team MUST follow the team account's edit rules: edit time limits and locked posts (PRD FR-12).
- **FR-029**: Edits as the team MUST be limited to the post's text and, for a topic started by the team account, its title and tags.
- **FR-030**: Every edit made as the team MUST keep a record of the person who made it and what changed, regardless of size or timing. The grace period that folds small edits into a post without a record MUST NOT hide an edit made by a different person than the previous one.

#### Review before publish

- **FR-031**: Managers and staff MUST be able to turn **Review before publish** on or off per team. Writers MUST NOT be able to change it.
- **FR-032**: With review on, every new topic and reply a writer submits as the team MUST be held in the review queue and MUST NOT be visible as published content until approved. Posts by managers publish directly (PRD FR-13).
- **FR-033**: With review on, a writer MUST NOT be able to change published team content: writer edits of published team posts are refused, and managers make them.
- **FR-034**: Queued team posts MUST be visible only to the team's managers and site staff, plus the submitting writer for their own submission. Being a member of the team group MUST NOT by itself give access to the team's queue.
- **FR-035**: Only managers and staff MUST be able to approve or reject queued team posts. Approval MUST publish the post as the team account at approval time with the writer recorded (PRD FR-15), MUST publish exactly the approved content, and MUST re-check at approval time that the team account may post there.
- **FR-036**: With review on, no route available to a writer (composer, API credential, email, edit, or any other) MUST result in writer-authored content appearing under the team's name without a manager's or staff member's approval.

#### Switching

- **FR-037**: Only current, eligible managers MUST be able to switch to the team account, from the user menu on web and in the mobile app (PRD FR-16). Switching back MUST return them to the account they switched from and to no other.
- **FR-038**: While switched, a manager MUST be able to read and answer the team's personal messages and change its avatar, profile and notification preferences (PRD FR-17), and a banner naming the team with a **Switch back** control MUST be shown on every page.
- **FR-039**: While switched, the following MUST be refused: setting a password; adding or changing email addresses; adding second factors, passkeys or external logins; changing the username; creating API credentials other than the mobile app connection in FR-041; entering anonymous mode; and deactivating, deleting or anonymising the account.
- **FR-040**: A switched session MUST record the manager it belongs to, MUST be shown with that manager's name in the team account's sessions list, and MUST have the same lifetime and "remember me" behaviour as an ordinary session (PRD FR-18). It MUST stop working on its next request when the manager stops being an eligible manager of that team, signs out of or loses all their own sessions, or when the team is reverted or the feature is disabled.
- **FR-041**: A mobile app connection to the team account made while switched MUST record the manager who made it, MUST be limited to what the mobile app needs (reading and answering as the team, receiving notifications), and MUST be revoked under the same conditions that end a switched session (FR-040).
- **FR-042**: When the site requires a second factor from users with the team account's level of access, a manager MUST meet that requirement on their own account before they can switch.
- **FR-043**: Anything posted, sent or edited in a switched session MUST record the manager as the person who wrote it.

#### Team notifications

- **FR-044**: Writers and managers MUST see a **Team** tab in their own notification menu listing the team account's notifications (PRD FR-19), limited as follows: a manager sees all of them; a writer sees only those about content the writer can see as themselves, and never those about personal messages.
- **FR-045**: Notifications a person may not see MUST be excluded from the list, from the unread badge, and from every title and excerpt delivered to that person.
- **FR-046**: Marking a visible team notification as read MUST mark it read for the team. People who are not writers or managers of the team MUST be refused any access to its notifications.
- **FR-047**: The system MUST NOT send the team account's notification emails to the team group's incoming email address or to any other mailbox in this release (see Decisions that depart from the PRD, D8).

#### Attribution

- **FR-048**: Every post made as the team, whether by posting as the team, by approval of a queued post, or in a switched session, MUST record the person who wrote it (PRD FR-21).
- **FR-049**: "Written by" MUST be shown under team posts, and in the Team tab's list of recent team posts, only to the team's current writers and managers and to site staff. It MUST NOT depend on who can see the team group's member list.
- **FR-050**: Information identifying the writer or editor of a team post MUST NOT be delivered to anyone else through any surface: the post itself, public edit history, "last edited by" indicators, the writer's own profile, activity and counts, notifications and emails about the post, search, feeds, or data exports available to non-staff.
- **FR-051**: Integrations that receive post events MUST receive the writer only when a site admin has configured that integration to receive it.

#### Team page and settings

- **FR-052**: The team group's page MUST have a **Team** tab showing writers and managers (subject to the group's own member-list visibility), team categories, the review setting, and recent team posts (PRD §5.5, FR-22).
- **FR-053**: Managers and staff MUST be able to change the team categories and the review setting. Team categories control only where the author picker is offered; they MUST NOT grant anyone access to a category.

#### Rollout, logging and metrics

- **FR-054**: A site-level setting MUST turn the feature on or off (off during beta, on at general availability), and a site-level setting MUST cap the number of team accounts per site (default 10). Both are editable by admins only.
- **FR-055**: The staff action log MUST record conversions, reverts and review-setting changes with who made them. Each switch into and out of a team account MUST be recorded with the manager, the team and the time, in a place staff can review.
- **FR-056**: The system MUST make these product metrics available: team posts per week, share of team posts by number of distinct writers, share of teams with review on, and median time from submission to approval.

### Key Entities *(include if feature involves data)*

- **Team account**: An existing user account converted for shared use. Linked to exactly one team group; has a list of team categories, a review-before-publish flag, and a record of the admin who converted it and when. Cannot be signed in to directly.
- **Team group**: An existing or new user group. Its members are the team's writers and its owners are the team's managers. Backs at most one team account.
- **Team role**: Not stored; derived at the time of each action from the person's membership or ownership of the team group and their eligibility (FR-013 to FR-016).
- **Team post attribution**: For each post made as the team, the person who wrote it and the team it was written for. For each edit made as the team, the person who made it. Internal: visible to the team and staff only.
- **Queued team post**: A topic or reply submitted by a writer of a team with review on, awaiting a manager's or staff member's decision; carries the writer, the team and the destination.
- **Switched session**: A session in which a manager works as the team account; records the manager it belongs to and ends when that manager's role ends.
- **Team app connection**: A mobile app connection to the team account created by a switched manager; records that manager and is revoked when their role ends.
- **Team notification view**: The team account's notifications as shown to a given member, filtered by what that member may see.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After conversion, 100% of the account's previous ways of signing in (password, second factor, external login, authorised apps, existing sessions, emailed links) fail when tried.
- **SC-002**: A writer can reply as the team in a team category in no more than one extra interaction (choosing the author) compared with replying as themselves.
- **SC-003**: A person removed from the team group cannot complete any team action from the moment of removal: 100% of attempts after removal are refused, including from composers and switched sessions opened before the removal.
- **SC-004**: On teams with review on, 0 posts and 0 content changes written by a writer become visible under the team's name without a recorded approval by a manager or staff member.
- **SC-005**: 0 team posts, edit histories, notifications or profile pages reveal the writer of a team post to anyone outside the team and site staff, including on teams whose group member list is public.
- **SC-006**: No person can, by acting for a team, read content, obtain staff powers, or take an action outside those listed in this specification that they could not as themselves; verified by tests that attempt each of: reading a hidden category or personal message through the team, editing a non-team post through the team, and acting for a moderator team account as a non-staff member.
- **SC-007**: Onboarding or offboarding a team member takes a manager under one minute and requires no admin action.
- **SC-008**: A manager's switched session lasts a full working shift (at least 8 hours of activity) without an unexpected sign-out.
- **SC-009**: By 2027-07-01, 60% of beta sites report they have stopped sharing a password for their official accounts (survey).
- **SC-010**: Support tickets about shared accounts fall by half compared with the 186 logged in 2026.
- **SC-011**: For any team post, staff and the team can identify who wrote it and who made each later edit in under 30 seconds.

## Assumptions

### Scope

- Out of scope, as in the PRD: posting as a group with no backing account; team chat channels; per-writer permissions inside one team; any change to admin impersonation or anonymous mode.
- Open question 1 (PRD §13): the author picker remembers the last choice per topic, per device, following the design lean. Nothing is stored on the server for this.
- Open question 3: approval latency per manager is not shown on the Team tab in this release; median time-to-approval is collected as a product metric only.
- Open question 4: there is no cap on the number of writers per team in this release.
- Mobile app support covers switching and receiving team notifications; the mobile composer's author picker follows the web composer where the app shows the web interface.
- Writers do not delete team posts, and do not like, flag, vote or bookmark as the team. Managers can do these while switched.
- A new team group's suggested name is the account's username followed by "-team".
- Managers are trusted with the whole team account, as the PRD intends: they can read its personal messages, and they can make other eligible people managers wherever group owners can add owners today.
- The team account's own trust level and group memberships are deliberately available to its team (a writer can post where the team account can). The conversion summary (FR-008) is how the admin accepts that.

### Decisions that depart from the PRD

Nobody was available to answer questions, so each conflict between a PRD statement and the PRD's own goals, or between a PRD statement and the safety of the site, was resolved here in favour of the narrower behaviour. Each of these should be confirmed with the product manager and engineering lead before planning is final.

- **D1 — Staff accounts (PRD FR-1, FR-9, FR-17).** The PRD keeps staff status on conversion and lets group members act with the team account's permissions; group owners "need not be staff". Taken literally, any group owner could switch into a moderator or administrator account, and anyone a manager adds could post with staff authority. Decision: administrator accounts cannot be converted; moderator accounts can, and keep their badge, but only people who are staff themselves can act for them (FR-006, FR-014). This still serves the moderator-team case in Appendix A, where the members are moderators.
- **D2 — Joining freely (PRD FR-6, §11).** The PRD keeps every group setting, including "users can join freely". On a team group that would let any signed-in user make themselves a writer and speak as the official account. Decision: that one setting cannot be on for a team group; the other membership features are kept (FR-017). Automatic membership by email domain is kept for confirmed addresses because an admin configures it and a design partner depends on it.
- **D3 — What acting as the team can reach (PRD §7.3).** The PRD lets a request "do whatever the team account can do" and serialises posts "for the team account". That would let a writer read the source of any post the team account can see (personal messages, restricted categories) and edit any post the team account may edit. Decision: the team account's permissions decide whether a post or edit is allowed in a place, but the person must be able to see that place themselves, only team-authored posts can be loaded or edited, and personal messages are excluded for writers (FR-021, FR-022, FR-027). This matches PRD G3 and FR-11.
- **D4 — Rate limits (PRD FR-10).** Using only the team account's limits lets one person exhaust the team's allowance, or post without limit when the team account is exempt. Decision: the team account's limits apply and a per-person limit applies as well (FR-024). The per-person default is the limit that person would have for their own posts.
- **D5 — Edits on review teams (PRD FR-14 against G4).** The PRD publishes writer edits immediately, which lets a writer replace approved content with unapproved content. Decision: on teams with review on, writers cannot edit published team posts; managers do (FR-033). A queue for proposed edits is a possible follow-up. On teams without review, edits publish immediately as in the PRD.
- **D6 — Edit records (PRD FR-14, §7.3).** Folding small edits into a post without a revision would let one person silently change another's words, and showing the editor's identity in post history would reveal writers to the community. Decision: every edit as the team is recorded with its real editor for the team and staff, and public history shows the team account (FR-030, FR-050).
- **D7 — Who sees the queue (PRD §7.4).** Scoping queued posts to the team group would show them to all writers. Decision: managers and staff only, plus the submitter for their own (FR-034).
- **D8 — Team account email (PRD §5.1, FR-20).** The PRD sets the account's address to the team group's incoming address and sends team notification emails there. That address is a shared mailbox whose mail the site itself reads back in: notification content (including personal messages) would land in the group's inbox for every member, replies sent from that mailbox would post as the team without attribution or review, and the account would have a real address that reset and sign-in links could reach. Decision: the account always gets a non-deliverable placeholder address, and no team notification email is sent in this release (FR-004, FR-047). The Team tab and the mobile app connection cover the need; a safe email design can follow.
- **D9 — Team notifications for writers (PRD FR-19 against G3).** Showing writers every team notification with title and excerpt would show them personal messages and content they cannot otherwise see. Decision: writers see only notifications about content they can see themselves; managers see all (FR-044, FR-045).
- **D10 — Who sees "written by" (PRD FR-21, §8 against G2).** Tying visibility to the group's member list would show the writer to everyone on sites where that list is public, which is the default. Decision: the team's writers and managers and site staff only (FR-049). Writers are included, beyond G2's "managers and staff", because FR-21's purpose is that the team sees who is handling what.
- **D11 — Switched sessions and app connections (PRD FR-7, FR-17, FR-18, §7.2).** The PRD makes them ordinary and says options "disappear on the next page load". An ordinary session or app credential for the team account would keep working for weeks after a manager is removed, and a switched manager could set a password or add a login method and keep the account. Decision: both are tied to the manager, end when the role ends, and cannot be used to add credentials (FR-039 to FR-041). Normal session lifetime is kept.
- **D12 — What conversion removes (PRD §5.1).** The PRD lists the password, second factors and sessions. Decision: conversion also removes passkeys, external logins, authorised apps, API credentials and pending emailed links, since any of them would leave earlier password-sharers with access (FR-003).

### Dependencies

- Existing group membership, ownership, membership-request, email-domain membership and group action log features.
- The existing review queue for queued posts.
- The existing session exchange used by anonymous mode, as the basis for switching.
- The existing mobile app connection flow.
- The existing staff action log.
