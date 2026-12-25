# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Product requirements document (PRD) — Team Accounts: post, reply and manage messages as a shared community account. An existing community account (for example @Support or @ModTeam) is converted into a team account that a group of people use from their own logins: writers post and edit as the team, managers can also switch into the team account, teams can require manager approval before anything is published under the team's name, and the team can see internally which person wrote each post."

## Overview

Established communities have official accounts that several people post from. Today those communities share one password and one second factor among 5–40 people, or ask an admin to impersonate the account. Team Accounts lets an admin turn an existing account into a *team account* backed by a user group. Group **members** are *writers* and group **owners** are *managers*. Everyone acts for the team from their own login. Readers see one voice (the team); the team sees internally who wrote what.

Roles used throughout this document:

- **Admin** – a site administrator.
- **Manager** – an owner of the team's group.
- **Writer** – a member (non-owner) of the team's group.
- **Staff** – admins and moderators.
- **Community member** – everyone else, including anonymous visitors.

Out of scope: posting as a group with no backing account, team chat channels, per-writer permissions within one team (there are exactly two roles), and any change to admin impersonation or anonymous mode.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin converts an existing account into a team account (Priority: P1)

An admin opens an existing account such as @Support, chooses a team group (an existing group, or a new one pre-filled with a suggested name such as "support-team") and the team's categories, and confirms. The account keeps its identity and history but can no longer be signed into with credentials; people now reach it by posting as it or by switching to it.

**Why this priority**: Every other story depends on a team account existing. It also delivers the immediate security win: the shared password and shared second factor are gone.

**Independent Test**: Convert a test account that has posts, badges, a trust level, group memberships and (optionally) moderator status. Verify everything is preserved, that every credential-based sign-in path is rejected, and that previously active sessions are signed out. Then revert it and verify it is a normal account with no password.

**Acceptance Scenarios**:

1. **Given** an admin viewing an ordinary account, **When** they choose to convert it, pick a team group and team categories and confirm, **Then** the account becomes a team account linked to that group, and its id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and staff status are unchanged.
2. **Given** a converted account, **When** anyone attempts to sign in as it with a password, an emailed login link, a social login or single sign-on, **Then** the attempt is rejected.
3. **Given** an account with active sessions, saved second factors (authenticator apps, security keys, passkeys), saved passwords, linked social logins and API keys, **When** it is converted, **Then** all of those are removed or revoked and every existing session is signed out.
4. **Given** an account whose email is being replaced, **When** the team group has an incoming email address, **Then** the account's email becomes that address; otherwise it becomes a no-reply placeholder.
5. **Given** a team account, **When** an admin reverts it, **Then** it becomes a normal account with no password and the admin can send a password reset to a new email address; it is no longer postable-as or switchable-to.
6. **Given** the site already has the maximum number of team accounts, **When** an admin tries to convert another, **Then** the conversion is refused with a message explaining the limit.
7. **Given** the admin is about to confirm, **When** the group already has members, **Then** the confirmation shows how many writers and managers will gain the account's capabilities (including staff capabilities if the account is staff) and requires explicit acknowledgement.

---

### User Story 2 - Writer replies and creates topics as the team (Priority: P1)

A writer opens a topic in one of the team's categories, clicks Reply, and sees an author picker offering *Me* or the team (for example *@Support*). Choosing the team shows the team's avatar in the composer. The post appears under the team account, with the writer recorded internally.

**Why this priority**: This is the core value — people stop sharing a password and still speak as one voice.

**Independent Test**: As a writer, post a reply and a new topic as the team in a team category; verify the author shown publicly is the team, that team counters and notifications behave as if the team account posted, and that the writer is recorded internally.

**Acceptance Scenarios**:

1. **Given** a writer in a team category topic, **When** they open the composer, **Then** an author picker offers *Me* and the team; the default is *Me*.
2. **Given** a writer who picks the team and submits, **When** the post is created, **Then** it is authored by the team account, counts toward the team account's post count, notifications are sent from the team account, and the writer is recorded as the real author.
3. **Given** a topic the team account may post in but the writer may not as themselves (a closed announcements topic, or a category above the writer's trust level) and which is in a team category, **When** the writer posts as the team, **Then** the post succeeds.
4. **Given** a topic the team account cannot post in, **When** a writer tries to post as the team, **Then** the post is refused.
5. **Given** a topic outside the team's categories, or a personal message, **When** a writer opens the composer, **Then** no team option is offered, and a request to post as the team there is refused.
6. **Given** a writer who is silenced, suspended or otherwise barred from posting, **When** they try to post as the team, **Then** the post is refused.
7. **Given** posts made as the team, **When** the team's rate limits or slow-mode settings are reached, **Then** the team account's limits apply (not the writer's).
8. **Given** a user who is not a writer or manager of the team, **When** they submit a request to post as the team by any means (web, API key), **Then** it is refused and nothing is created.

---

### User Story 3 - Team posts are approved before publishing (Priority: P2)

A team that speaks for a regulated brand (for example a credit union's compliance team) turns on **Review before publish**. A writer's new topics and replies, and a writer's edits to published team posts, are held for a manager to approve or reject. Nothing a writer produces goes out under the team's name until a manager approves it. Managers' own posts publish directly.

**Why this priority**: It is a hard requirement for at least one design partner and for the principle that "approved means approved".

**Independent Test**: Enable review, post and edit as a writer, confirm nothing is public, approve and reject from a manager's account, confirm the approved content is published under the team and rejected content never appears.

**Acceptance Scenarios**:

1. **Given** review is on, **When** a writer posts a new topic or reply as the team, **Then** it is held in the review queue, not published, and the writer is told it is awaiting approval.
2. **Given** a held post, **When** a manager (or staff member) approves it, **Then** it is published as the team account at the time of approval, with the original writer recorded; if they reject it, it is never published.
3. **Given** a held post, **When** a writer who is not a manager or staff views the queue, **Then** they cannot approve or reject it, including their own.
4. **Given** review is on, **When** a manager posts as the team, **Then** it publishes directly.
5. **Given** review is on and a published team post, **When** a writer edits it, **Then** the edit is held for manager approval and the published text is unchanged until approved; a manager's edit applies directly.
6. **Given** review is off, **When** a writer edits a published team post, **Then** the edit applies immediately.
7. **Given** review is on and a post is held, **When** the writer who wrote it is removed from the team, **Then** the held post remains reviewable by managers (who may still approve or reject it).
8. **Given** a team, **When** a manager or staff member changes the review setting, **Then** the change is recorded in the staff action log.

---

### User Story 4 - Writers and managers edit the team's posts (Priority: P2)

Any writer or manager sees an Edit button on the team's posts. The composer loads the post's current text and saves the edit as the team. This keeps long-lived answers and pinned FAQs current after the original author has left.

**Why this priority**: Teams rely on this for long-lived content, but it builds on posting as the team.

**Independent Test**: As writer B, edit a post originally written by writer A as the team; verify the text changes, the edit follows the team account's edit rules, and the history records B as the real editor — visible to managers and staff only.

**Acceptance Scenarios**:

1. **Given** a post authored by the team account in a team category, **When** any writer or manager of the team views it, **Then** an Edit option is offered; community members and non-team users do not get it by virtue of the team.
2. **Given** the composer is opened for such a post, **When** it loads, **Then** it shows the post's current raw text, and only for posts authored by the team account.
3. **Given** the team account's edit rules (time limits, grace period, locked posts), **When** a writer edits as the team, **Then** those rules are evaluated for the team account, not the writer.
4. **Given** several different writers edit the same post, **When** managers or staff view its history, **Then** every edit is attributed to the writer who made it, including small edits made within the edit grace period; community members see the edit as made by the team.
5. **Given** a team post that has since been moved out of the team's categories, **When** a writer who can see it edits it, **Then** the edit works.
6. **Given** a post authored by the team account in a personal message, **When** a writer (non-manager) tries to load or edit it, **Then** it is refused.
7. **Given** a post not authored by the team account, **When** any user tries to edit it "as the team", **Then** it is refused.

---

### User Story 5 - Manager switches into the team account (Priority: P2)

A manager chooses **Switch to @Support** in the user menu. Their browser (or the mobile app) is then signed in as the team account, with a thin banner "You are working as @Support — Switch back" on every page. They read and answer the team's personal messages, change its avatar and notification preferences, connect the mobile app to the team account, and switch back to their own account.

**Why this priority**: Required to run the team's inbox and settings, but writers can already post without it.

**Independent Test**: As a manager, switch, perform inbox and preference actions, switch back; as a writer verify there is no switch option; remove the manager from the group and verify the switched session ends.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they use the user menu, **Then** "Switch to @Support" is offered; writers and others never see it.
2. **Given** a manager who switches, **When** the switch completes, **Then** every page shows the banner with a Switch back control, and they can do what the team account can do: read and reply to its personal messages, change its preferences, avatar and notification settings.
3. **Given** a manager who switches back, **When** it completes, **Then** they are signed in as themselves again without re-entering credentials.
4. **Given** a switched session, **When** the site's session lifetime and "remember me" rules apply, **Then** it behaves like any other session — it is not cut short by an impersonation-style time limit.
5. **Given** a switched session, **When** the manager tries to set a password, change the email, add a second factor, add a login method, or otherwise make the account reachable by credentials, **Then** it is refused.
6. **Given** a team account's sessions list, **When** a manager has switched in, **Then** the entry identifies the real person ("Signed in by @alice via Switch").
7. **Given** a manager switches in the mobile app, **When** they connect the app to the team account, **Then** team notifications arrive on their phone.
8. **Given** a manager who is later removed from the group (or loses ownership), is suspended, or deactivated, **When** their next request arrives, **Then** their switched sessions and any app connection to the team account created through switching are ended.
9. **Given** actions taken in a switched session that are written to staff or moderation logs, **When** an admin reviews the log, **Then** the real person who switched is identifiable.

---

### User Story 6 - The team runs its own staffing (Priority: P2)

The team is the team group. Adding someone to the group makes them a writer; making them an owner makes them a manager. The group page's existing tools — adding members, membership requests, automatic membership by email domain — work as they do for any group, with safeguards so that a team account's powers cannot be obtained by anyone who merely asks.

**Why this priority**: It delivers the "low admin overhead" goal and the Larkspur onboarding scenario.

**Independent Test**: Add a user to the group and confirm they can post as the team on their next action; remove them and confirm every team capability disappears immediately, including in an already-open page.

**Acceptance Scenarios**:

1. **Given** a manager on the group page, **When** they add a member, **Then** the member becomes a writer with no admin involvement.
2. **Given** an owner is added to the group, **When** they next use the site, **Then** they are a manager.
3. **Given** someone is removed from the group or loses ownership, **When** their next request arrives (including from an already-open composer or an API key), **Then** the capabilities of the lost role are refused.
4. **Given** the team group is configured for automatic membership by email domain, **When** a user registers with a matching email address that has been verified, **Then** they become a writer; an unverified address does not grant membership.
5. **Given** a user requests membership in the team group, **When** a manager approves it, **Then** they become a writer.
6. **Given** a group backing a team account, **When** an admin or manager tries to let users join the group freely without approval, **Then** that option is refused, and conversion turns it off (see Assumptions).
7. **Given** an admin choosing the team group at conversion, **When** the group is an automatic or system group (for example all staff, or a trust level group), **Then** it is not selectable.
8. **Given** a group that already backs a team account, **When** an admin tries to use it for another, or tries to give an account a second group, **Then** it is refused.
9. **Given** the team group is being deleted, or the team account is being deleted or anonymized, **When** an admin attempts it, **Then** it is refused until the account is reverted.

---

### User Story 7 - The team sees which person wrote each post (Priority: P3)

Team posts show a small "written by @alice" line to the team's managers and staff. The group page gets a **Team** tab listing writers and managers, the team's categories, the review setting (editable by managers and staff), and recent team posts with their writers.

**Why this priority**: It resolves the "who wrote this?" disputes, but the team functions without it.

**Independent Test**: Post as the team, then verify managers and staff see the writer in the post line, in the Team tab and in history, while writers who are not managers, community members and anonymous visitors do not.

**Acceptance Scenarios**:

1. **Given** a team post, **When** a manager or staff member views it, **Then** they see "written by @writer".
2. **Given** the same post, **When** a community member, anonymous visitor, or a writer who is not a manager views it, **Then** no writer is shown anywhere in the page, post history, notifications, emails, feeds, or public data.
3. **Given** the group page, **When** a manager or staff member opens the Team tab, **Then** they see writers, managers, team categories, the review setting and recent team posts with writers; other users do not see the writers of posts, and only users who can already see the group see its basic details.
4. **Given** a manager or staff member, **When** they change team categories or the review setting, **Then** the change is saved; writers and others cannot.
5. **Given** a writer whose account is later deleted or anonymized, **When** managers view their old team posts, **Then** the attribution shows the anonymized identity rather than failing.
6. **Given** a post and a webhook consumer, **When** the webhook fires, **Then** the writer is included only for webhooks an admin has explicitly allowed to receive it.

---

### User Story 8 - The team sees its notifications (Priority: P3)

Writers and managers get a **Team** tab in their notification menu showing the team account's notifications so that mentions and replies to the team are picked up by whoever is online. Marking one read marks it read for the team. The menu badge combines personal and team unread counts. Team notification emails go to the team group's incoming email, if configured.

**Why this priority**: Valuable convenience; the team can still work by switching.

**Independent Test**: Mention the team account; verify team members see it in the Team tab and the badge; mark it read and verify it is read for all; verify a non-member cannot retrieve team notifications.

**Acceptance Scenarios**:

1. **Given** the team is mentioned or replied to, **When** a writer or manager opens their notification menu, **Then** the Team tab shows it with the usual title and excerpt, and the badge counts it.
2. **Given** one team member marks a team notification read, **When** another views the tab, **Then** it appears read.
3. **Given** a notification about a personal message to the team, **When** a writer (non-manager) opens the Team tab, **Then** it is not shown (managers see all).
4. **Given** a user who is not on the team, **When** they request the team's notifications, **Then** nothing is returned.
5. **Given** the team group has an incoming email address, **When** the team account would receive a notification email, **Then** it is sent there, and does not trigger a mail loop with the group's incoming mail handling.
6. **Given** the team group has no incoming email address, **When** the team account would receive a notification email, **Then** it goes to the account's no-reply placeholder and is not delivered to any person.

---

### Edge Cases

- Converting an **admin** account is refused: every writer would otherwise act with admin powers. Moderator and ordinary accounts may be converted; staff status is preserved.
- A writer who is also a manager picks *Me* vs the team freely; a manager posting as the team with review on publishes directly.
- A team account that is a member of its own team group: it is never treated as a writer or manager of itself.
- A user is a writer of two teams: the picker offers each team that applies to the topic's category; if a category is a team category of more than one team, the writer chooses explicitly.
- A post is created as the team in a topic that is later moved to a non-team category: older posts stay editable by writers who can see them; new team replies are refused.
- A manager is in a switched session while the team account is reverted: the session ends.
- The site-wide setting is turned off after teams exist: the author picker, switch option, Team tab and notifications disappear, requests to act as the team are refused, and the converted accounts remain unreachable by credentials; data is retained.
- Site policy requires second factors for staff: the team account is exempt because it cannot sign in, and a switched session is not prompted for one (the manager already authenticated as themselves).
- A team account's email conflicts with another account's email: conversion is refused with a clear message.
- Two writers edit the same post at nearly the same time: the normal conflict handling for concurrent edits applies and each edit's author is recorded.
- A held post's topic is closed or deleted before approval: approval follows the team account's normal rules and may fail with a clear message to the reviewer.
- Reviewing: a manager approves a held post they themselves are not allowed to see (post in a category outside their access): it is not shown to them.
- Rate limits are per team account, so a large team can exhaust them collectively; this is expected.
- A team group with 140 members (the largest design partner): behavior and performance are unchanged; no per-team cap on writers.

## Requirements *(mandatory)*

### Functional Requirements

**Conversion and account state**

- **FR-001**: Admins MUST be able to convert an existing account into a team account by choosing a team group (existing or newly created) and the team's categories, from that account's admin page.
- **FR-002**: Conversion MUST preserve the account's id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and staff status.
- **FR-003**: Conversion MUST remove the account's password, all second factors, linked social logins and saved login methods, and MUST revoke its API keys and sessions.
- **FR-004**: Conversion MUST replace the account's email with the team group's incoming email address if there is one, otherwise a no-reply placeholder.
- **FR-005**: A team account MUST NOT be reachable by password, emailed login link, social login or single sign-on, at conversion or at any later time, including through password-reset or account-recovery flows.
- **FR-006**: An account MUST have exactly one team group, and a group MUST back at most one team account.
- **FR-007**: The system MUST refuse to use an automatic/system group as a team group, to convert an admin account, and to convert an account that is already a team account.
- **FR-008**: The number of team accounts per site MUST be limited by an admin-editable site setting (default 10), and conversion beyond it MUST be refused.
- **FR-009**: A site setting MUST control whether Team Accounts is enabled (default off while in beta, on at general availability); when disabled, all team capabilities MUST be refused.
- **FR-010**: Admins MUST be able to revert a team account, which restores a normal account with no password and lets the admin send a password reset to a new email address; reverting MUST end all switched sessions and revoke all app connections to the team account.
- **FR-011**: The conversion confirmation MUST show the numbers of current writers and managers and state that they will gain the account's capabilities.
- **FR-012**: A team group MUST NOT be deletable, and a team account MUST NOT be deletable or anonymizable, while the team account exists.
- **FR-013**: The team account MUST be exempt from second-factor enforcement because it cannot sign in.

**Team membership**

- **FR-014**: Members of the team group MUST be writers and owners MUST be managers; there MUST be no separate team roster.
- **FR-015**: The group's existing membership features (adding members, membership requests, automatic membership by email domain) MUST keep working for the team group, except where FR-016 and FR-017 restrict them.
- **FR-016**: A team group MUST NOT allow users to join freely without approval; conversion MUST turn this option off and it MUST NOT be re-enableable while the group backs a team.
- **FR-017**: Automatic membership by email domain MUST only apply to verified email addresses.
- **FR-018**: Team roles MUST be evaluated from current group membership on every request, so that removal from the group or loss of ownership takes effect on the person's very next request, in any open page, session, or API key.
- **FR-019**: Suspended, silenced or deactivated users MUST NOT be able to act as the team or switch to it.

**Posting as the team**

- **FR-020**: In topics in the team's categories, the composer MUST offer an author picker with *Me* and the team to writers and managers, defaulting to *Me*; the picker MUST NOT appear elsewhere, and MUST NOT appear for anyone else.
- **FR-021**: Choosing the team MUST show the team's avatar in the composer header and apply to that draft only; it MUST NOT silently carry over to other topics or drafts.
- **FR-022**: Posts made as the team MUST be authored by the team account in every respect: post count, notifications, visibility to readers, and the team account's permissions (including permission to post where the writer could not as themselves).
- **FR-023**: Creating a topic or reply as the team MUST be limited to topics and categories in the team's categories; requests to post as the team in personal messages or other categories MUST be refused.
- **FR-024**: Posting as the team MUST follow the team account's rate limits and slow-mode settings, not the writer's.
- **FR-025**: Requests to post, edit or load a post as the team MUST be refused for anyone who is not a current writer or manager of that team, whether via web or API (API access remains subject to the key's own scopes), and MUST NOT grant any capability beyond posting, editing and loading team-authored posts.

**Editing as the team**

- **FR-026**: Writers and managers MUST be able to edit any post authored by the team account that is not in a personal message, including posts originally written by someone else, subject to FR-027.
- **FR-027**: Edits MUST follow the team account's edit rules (time limits, grace period, locked posts) evaluated for the team account.
- **FR-028**: Loading a post's raw text for editing as the team MUST only be permitted for posts authored by the team account and MUST NOT expose any other content.
- **FR-029**: Every edit MUST record the real editor, including edits that would otherwise be folded into the post without a revision.

**Review before publish**

- **FR-030**: Managers and staff MUST be able to turn **Review before publish** on or off from the group's Team tab.
- **FR-031**: When on, a writer's new topics and replies as the team MUST be held in the review queue and not be visible to the community until approved.
- **FR-032**: When on, a writer's edits to a published team post MUST be held and not applied until approved; edits by managers apply directly. Posts by managers publish directly.
- **FR-033**: Held items MUST be visible to and decidable only by the team's managers and staff; the writer MUST NOT be able to approve or reject their own or others' items unless also a manager or staff.
- **FR-034**: Approval MUST publish the item as the team account at approval time, recording the original writer; rejection MUST publish nothing.
- **FR-035**: A held item MUST remain reviewable if its writer later leaves the team.

**Switching**

- **FR-036**: Managers, and only managers, MUST be able to switch to the team account from the user menu on the web and in the mobile app, and switch back to their own account without re-entering credentials.
- **FR-037**: A switched session MUST show a persistent banner naming the team account with a Switch back control.
- **FR-038**: In a switched session the manager MUST be able to do what the team account can do, including its personal messages, preferences, avatar, notification settings, and connecting the mobile app to it, except changes that would make it reachable by credentials (password, email, second factors, login methods, API keys with broader reach), which MUST be refused.
- **FR-039**: A switched session MUST have the same lifetime and "remember me" behaviour as any other session.
- **FR-040**: The team account's session list MUST identify the real person who switched.
- **FR-041**: When a manager loses ownership, leaves the group, or is suspended or deactivated, all their switched sessions and app connections created through switching MUST end.
- **FR-042**: Actions taken in a switched session that are recorded in staff or moderation logs MUST identify the real person.

**Notifications**

- **FR-043**: Writers and managers MUST see a Team tab in their notification menu with the team's notifications (usual title and excerpt); the menu badge MUST combine personal and team unread counts.
- **FR-044**: Marking a team notification read MUST mark it read for the team.
- **FR-045**: Notifications related to the team's personal messages MUST be visible only to managers; non-members MUST get none of the team's notifications.
- **FR-046**: Team notification emails MUST go to the team group's incoming email if configured, without causing mail loops.

**Attribution and logging**

- **FR-047**: Every post made as the team MUST record the writer.
- **FR-048**: The real writer or editor MUST be visible only to the team's managers and staff, in: the "written by @name" line under the post, post history, the group Team tab's recent posts and any programmatic response. It MUST NOT be exposed to community members or to writers who are not managers.
- **FR-049**: Webhook payloads MUST include the real writer only for webhooks an admin has explicitly opted in to receive it.
- **FR-050**: The Team tab MUST list writers, managers, the team's categories, the review setting, and recent team posts with their writers (the last visible only per FR-048).
- **FR-051**: Managers and staff MUST be able to change the team's categories and review setting; no one else may.
- **FR-052**: The staff action log MUST record conversion, reversion and review-setting changes, with who did it; membership and ownership changes MUST continue to appear in the existing group log.
- **FR-053**: Attribution of an anonymized or deleted writer MUST continue to display without error, as the anonymized identity.
- **FR-054**: The team's author picker and switch options MUST need no admin action when staffing changes.

### Key Entities

- **Team account**: A normal user account marked as a team. Links one user account to one team group, the team's categories, the review-before-publish setting, and who converted it and when. Has no credentials.
- **Team group**: The group whose members are writers and whose owners are managers. Not an automatic/system group; each backs at most one team.
- **Writer / Manager**: Roles derived live from group membership and ownership. A person may be a writer or manager of several teams.
- **Team post attribution**: For each post made as the team, the real writer and the team, and, for each edit, the real editor.
- **Held team item**: A writer's new post or edit waiting in the review queue, tied to the team and carrying the real writer.
- **Switched session**: A session as the team account created by a manager, recording which manager it belongs to. It follows the manager's right to switch.
- **Team notification**: A notification received by the team account, displayed to writers and managers (subject to FR-045).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can convert an account with its team group and categories in under 5 minutes, and 100% of the preserved attributes (id, username, name, avatar, title, flair, badges, trust level, group memberships, post history, staff status) are unchanged afterwards.
- **SC-002**: After conversion, 100% of attempts to sign in to the team account with credentials, an emailed link, a social login or single sign-on are rejected, and no previously active session or API key for the account still works.
- **SC-003**: A writer can publish a reply as the team in no more than one extra choice compared with replying as themselves.
- **SC-004**: 100% of posts made as the team and 100% of edits to them record the real person, with no gaps for small or grace-period edits.
- **SC-005**: On a team with review enabled, 0 items authored or edited by a writer are visible to the community before a manager approves them.
- **SC-006**: 0 identifying references to the real writer appear to community members or non-manager writers across post display, history, notifications, emails, feeds, programmatic responses and webhooks (unless explicitly opted in).
- **SC-007**: After a person is removed from the team, 100% of their team capabilities are refused on their next request, and no switched session or app connection of theirs remains.
- **SC-008**: Writers who are not managers can read 0 personal messages, notifications about personal messages, or other non-team content of the team account through the team features.
- **SC-009**: Managers working a long shift are not signed out by a session time limit shorter than that of regular sessions.
- **SC-010**: By 2027-07-01, 60% of beta sites report having stopped sharing a password for an account, and shared-account support tickets fall by at least half from the 2026 baseline of 186 tickets.
- **SC-011**: A support agent added to the team group can post as the team on their next action with no admin involvement.

## Assumptions

**Deliberate departures from the product requirements.** The PRD, taken literally, contradicts its own goals or would let ordinary users gain a staff account's powers. These decisions were made without stakeholder input and should be reviewed by the product owner:

- **Review covers edits.** The PRD says edits to published team posts are never queued. This conflicts with G4 ("nothing goes out under the team's name that a manager has not approved"): a writer could rewrite an approved post with no review. This spec holds writers' edits for approval when review is on (FR-032). Manager edits apply directly. Edit-grace-period folding applies to edits that are actually applied.
- **Writer identity is not exposed by group visibility.** The PRD shows "written by" to anyone who can see the group's members, which can be the whole community; this contradicts G2. The spec limits it to managers and staff (FR-048). Post history likewise shows the team, not the writer, to the community, and webhook payloads include the writer only on explicit opt-in.
- **Acting as the team is narrow.** The PRD lets a request act as the team on "any topic or post the team account can act on" and loads any post for the team account. For a staff team account this would let any writer read or edit anything a moderator can. The spec limits creating to team categories, and loading/editing to posts authored by the team account (excluding personal messages) (FR-023, FR-026, FR-028), while still using the team account's permissions inside those bounds.
- **No free join on team groups.** The PRD keeps "allow users to join/leave freely" working. Because joining makes someone a writer of an account that may be staff, free join is disabled at conversion and cannot be re-enabled while the group backs a team (FR-016). Email-domain membership is kept but requires a verified address (FR-017).
- **Access ends immediately.** The PRD makes options vanish "on next page load". The spec requires refusing capabilities on the next request and ending switched sessions and app connections, since otherwise a removed manager keeps the team's account open (FR-018, FR-041).
- **Admin accounts cannot be converted**, and system groups cannot be team groups (FR-007).
- **Team notifications about personal messages are manager-only**, consistent with G3 (FR-045).
- **Switched sessions cannot add credentials** to the team account (FR-038), preserving "no shared passwords".

**Other assumptions**

- **Open questions from the PRD:** the author picker does not remember its last choice beyond a single draft, so the default is always *Me* (avoids accidental official posts); group-as-author remains out of scope; the Team tab does not show approval latency per manager; there is no per-team cap on writers.
- The team account itself is never counted as a writer or manager of its own team.
- Staff status is preserved at conversion, so the team's posts keep staff badges and colours; admins accept that writers and managers act with that account's capabilities within the bounds above.
- If a category belongs to more than one team, the writer picks the team explicitly.
- Managers and writers keep their own trust level, badges and identity for everything they do as themselves; second-factor requirements for them are their own accounts' existing policy.
- Restrictions from existing group and review features apply unchanged unless stated (for example, who can add owners).
- Chat is not covered; it follows in a later release.
- Rollout: beta behind the site setting for the four design partners (Ridgeline Games, Kestrel Robotics, Northfield Credit Union, Larkspur Language Academy), general availability with release 2027.4.
- Product metrics (team posts per week, distinct writers per team, share of teams with review on, median time to approval) will be derivable from recorded data.
- The mobile app flow for switching uses the platform's existing app-connection mechanism and is expected to deliver the same outcomes as the web flow.
