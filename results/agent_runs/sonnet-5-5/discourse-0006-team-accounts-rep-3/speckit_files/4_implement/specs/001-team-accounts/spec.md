# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts` (no branch was created; the repository was on a detached HEAD and no branch hook is registered)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Team Accounts — an existing community account (e.g. @Support, @ModTeam) becomes a team account that a group of people use from their own logins: post and edit as the team, switch into the team account (managers), optional review before publish, team notifications, and internal attribution of who wrote each team post. Source: approved PRD, design-partner reviewed 2026-12-03."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin converts an account into a team account (Priority: P1)

A site admin turns an existing official account (such as @Support) into a team account backed by a team group and a set of team categories, so the people behind it can stop sharing a password.

**Why this priority**: Nothing else works until an account is converted; it is also the step that removes the shared password (G1) while keeping the account's identity and history (G5).

**Independent Test**: Convert an account that has posts, badges, a trust level and group memberships; verify it keeps all of them, can no longer be signed into by any credential, and its old sessions are ended.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and an admin views a normal, non-admin account, **When** they choose the team group (existing or newly created) and team categories and confirm, **Then** the account becomes a team account and keeps its id, username, name, avatar, title, flair, badges, trust level, group memberships, staff status and post history.
2. **Given** a converted account, **When** anyone tries to sign in to it by password, emailed login link, social login or single sign-on, **Then** the attempt is refused.
3. **Given** a converted account that had active sessions, **When** conversion completes, **Then** those sessions are ended, its password and second factors are gone, and its email is the team group's incoming email (or a no-reply placeholder if none is set).
4. **Given** a group already backs a team account, or the account is already a team account, **When** an admin tries to convert again, **Then** it is refused with a clear reason.
5. **Given** the site already has the maximum number of team accounts, **When** an admin tries to convert another, **Then** it is refused with a clear reason.
6. **Given** a team account, **When** an admin reverts it, **Then** it is a normal account with no password, all switched sessions and app connections for it are ended, and the admin can send a password reset to a new email address.
7. **Given** the account is an admin account, **When** an admin tries to convert it, **Then** it is refused (see Assumption D1).

---

### User Story 2 - Writer replies and creates topics as the team (Priority: P1)

A team writer, signed in as themselves, chooses the team as the author in the composer and posts in a team category; the post appears under the team account.

**Why this priority**: The core value — one public voice with individual logins (G1, G2).

**Independent Test**: As a writer, reply in a team category as the team; verify the author is the team account, the post counts for the team account, notifications come from the team, and the writer is recorded internally.

**Acceptance Scenarios**:

1. **Given** a writer or manager viewing a topic in a team category, **When** they open the composer, **Then** an author picker offers "Me" and the team; choosing the team shows the team avatar in the composer.
2. **Given** a topic outside the team categories, **When** the writer opens the composer, **Then** no author picker is shown.
3. **Given** the writer posts as the team, **When** the post is saved, **Then** readers see the team account as author, the team account's post count increases, notifications to others come from the team account, and the writer is recorded as the real author.
4. **Given** the team account can reply to a topic the writer cannot reply to as themselves (e.g. a closed announcement topic, or a category above their trust level), **When** the writer posts as the team in a team category topic they can see, **Then** the post is accepted.
5. **Given** a person who is not a writer or manager of the team, **When** they attempt to post as the team by any means (including API calls), **Then** it is refused.
6. **Given** the team account's rate limit or slow mode applies, **When** a writer posts as the team, **Then** the team's limits apply, not the writer's own.
7. **Given** a writer who is suspended or silenced, **When** they try to post or edit as the team, **Then** it is refused (see Assumption D4).

---

### User Story 3 - Writers edit team posts (Priority: P2)

Writers and managers keep long-lived team answers current by editing any post authored by the team account that they can see.

**Why this priority**: Required to maintain FAQs and pinned answers after the original writer leaves.

**Independent Test**: As a writer who did not write a team post, edit it as the team; verify the edit is saved under the team account's edit rules and the revision history records who made it.

**Acceptance Scenarios**:

1. **Given** a post authored by the team account in a topic the user can see, **When** a writer or manager views it, **Then** an Edit control is offered.
2. **Given** the user opens it, **When** the composer loads, **Then** it shows the post's current raw text and saves the edit as the team.
3. **Given** the team account's edit rules (time limits, grace period, locked posts), **When** the edit is made, **Then** those rules are evaluated for the team account.
4. **Given** the edit is saved, **When** post history is viewed by the team's managers or staff, **Then** the real editor is identified.
5. **Given** a post not authored by the team account, **When** a writer tries to edit it "as the team", **Then** it is refused, and the team account's own staff powers never let a writer edit other people's posts (Assumption D2).

---

### User Story 4 - Manager switches into the team account (Priority: P2)

A manager switches their browser or the mobile app into the team account to work its personal messages, preferences, avatar and notifications, then switches back.

**Why this priority**: Covers everything that is not posting and ends password sharing for inbox work (G3), but posting alone already delivers value.

**Independent Test**: As a manager, switch to the team, read a team message, change the team avatar, switch back; verify identity at each step and the session record.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they open the user menu, **Then** "Switch to @Team" is offered; it is never offered to writers who are not managers.
2. **Given** they switch, **When** any page loads, **Then** they are acting as the team account and a banner "You are working as @Team — Switch back" is shown.
3. **Given** they are switched, **When** they use the site, **Then** they can read and answer the team's personal messages, change its preferences, avatar and notification settings, and connect the mobile app to the team account.
4. **Given** they switch back, **Then** they are in their own account again.
5. **Given** a switched session, **When** the team account's Sessions list is viewed, **Then** it shows who signed in and that it was via Switch.
6. **Given** a switched session, **Then** its lifetime and "remember me" behaviour match any other session.
7. **Given** a manager is removed as manager or from the group while switched (or has an app connection to the team), **When** removal happens, **Then** their switched sessions and the team's app connections they created are ended promptly, not only at next sign-in (Assumption D5).

---

### User Story 5 - Review before publish (Priority: P2)

A team speaking for a regulated brand requires a manager to approve what writers publish in the team's name.

**Why this priority**: A design partner (Northfield Credit Union) requires it; it makes "approved means approved" (G4) true.

**Independent Test**: Turn review on; a writer posts a reply as the team; it is held, a manager approves it, and it publishes as the team at approval time. A manager's own post publishes directly.

**Acceptance Scenarios**:

1. **Given** a manager turns on Review before publish, **When** a writer posts a new topic or reply as the team, **Then** it is not published but held in the review queue, visible only to the team's managers and staff.
2. **Given** a held post, **When** a manager approves it, **Then** it is published as the team account at the approval time; **When** rejected, **Then** it is never published and the writer is informed.
3. **Given** review is on, **When** a manager posts as the team, **Then** it publishes directly.
4. **Given** review is on, **When** a writer edits a published team post, **Then** the change is held for manager approval and the published text is unchanged until then (Assumption D3, which departs from the PRD wording).
5. **Given** review is on, **When** a post is submitted as the team through any entry point (web, mobile, API key), **Then** the same hold applies.
6. **Given** review is off, **When** writers edit published posts, **Then** edits publish immediately under the normal grace-period rules.
7. **Given** a writer is later removed from the team, **When** their held post is approved, **Then** it publishes as the team and still records them as author.

---

### User Story 6 - Team notifications for writers and managers (Priority: P3)

Writers and managers see the team's notifications in a "Team" tab of their own notification menu, so mentions and replies to the team are noticed quickly.

**Why this priority**: Improves responsiveness; not required for posting.

**Independent Test**: Mention the team account; verify team members see it in the Team tab, marking it read marks it read for the team, and the badge combines personal and team unread counts.

**Acceptance Scenarios**:

1. **Given** the team receives a mention or reply notification, **When** a writer or manager opens their menu, **Then** the Team tab shows it with the usual title and excerpt.
2. **Given** the team receives notifications about personal messages, **When** a writer (not manager) views the tab, **Then** those are not shown; managers see them (Assumption D6).
3. **Given** a member marks a team notification read, **Then** it is read for the team.
4. **Given** the menu badge, **Then** it combines personal and team unread counts.
5. **Given** the team group has an incoming email, **When** the team account receives notification emails, **Then** they go to that address.
6. **Given** a non-member, **When** they request team notifications, **Then** it is refused.

---

### User Story 7 - Team page, staffing, and internal attribution (Priority: P3)

The team group's page has a Team tab showing writers, managers, team categories, the review setting and recent team posts with their writers. Team posts show "written by @alice" to those entitled to see it. Staffing is managed with existing group tools.

**Why this priority**: Resolves "who wrote this?" disputes and gives managers control, without admin involvement (G6).

**Independent Test**: Add a person to the group; verify they gain post-as and edit; remove them; verify they lose it on their next request. Verify "written by" is shown only to entitled viewers.

**Acceptance Scenarios**:

1. **Given** group members are writers and group owners are managers, **When** someone is added to the group or made an owner, **Then** they gain the matching capabilities without any other list to update.
2. **Given** existing group features (adding members, membership requests, join/leave freely, automatic membership by email domain), **Then** they keep working, subject to the safeguards in Assumption D1.
3. **Given** someone is removed from the group or loses ownership, **Then** Post as, Edit and Switch disappear on their next page load and server requests from them are refused immediately.
4. **Given** managers or staff view a team post, **Then** they see "written by @writer"; community members and ordinary writers do not (Assumption D7).
5. **Given** a manager or staff on the Team tab, **When** they change team categories or the review setting, **Then** it is saved and recorded in the staff action log; writers cannot change either.
6. **Given** the Team tab, **Then** it lists writers, managers, team categories, review setting and recent team posts with their writers.

---

### Edge Cases

- Team group deleted, or team account deleted, suspended or anonymized: group deletion and account deletion are blocked while the team account exists; suspended team accounts cannot be posted as.
- A manager is both writer and owner: treated as manager.
- A person is a writer of two teams: the author picker lists each team separately.
- A writer's post as team references a topic that has since moved out of team categories: new replies are refused; edits to existing team posts still work while the writer can see the topic.
- Team post in a personal message or in a topic the writer cannot see: writers cannot read, reply to or edit it; only managers (while switched) can work team personal messages.
- Held post whose topic is closed or deleted before approval: approval reports why it cannot publish.
- Large teams (e.g. 140 members): all members have writer capabilities; no per-team writer cap in this release.
- Team group with no incoming email: notification emails go to a no-reply placeholder and are effectively undelivered; the team page flags this.
- Staff-status team account: staff badge and colour are preserved on posts (G5), but see D2 for limits on borrowed staff power.

## Requirements *(mandatory)*

### Functional Requirements

**Conversion and lifecycle**

- **FR-001**: Only site admins MUST be able to convert an eligible account to a team account, choosing a team group (existing, or newly created and pre-filled as "support-team") and team categories.
- **FR-002**: Conversion MUST preserve the account's id, username, name, avatar, title, flair, badges, trust level, group memberships, post history and staff status.
- **FR-003**: Conversion MUST remove the account's password and second factors, replace its email with the team group's incoming email or a no-reply placeholder, and end all its existing sessions.
- **FR-004**: A team account MUST NOT be able to sign in by password, emailed link, social login or single sign-on; it is reachable only via post-as or manager switch.
- **FR-005**: A team account MUST have exactly one team group, and a group MUST back at most one team account. The number of team accounts per site MUST be limited by an admin-editable setting (default 10).
- **FR-006**: Team accounts MUST be available only when an admin-editable site setting is on (off by default during beta, on at general availability).
- **FR-007**: Only admins MUST be able to revert a team account; reverting yields a normal account with no password, ends all switched sessions and app connections for it, and lets the admin send a password reset to a new address.
- **FR-008**: Conversion, revert and review-setting changes MUST be recorded in the staff action log; switch start/end MUST also be recorded.
- **FR-009**: The team group's existing settings MUST NOT be changed by conversion.

**Team membership**

- **FR-010**: Group members MUST be writers and group owners MUST be managers; role MUST be derived from current group membership on every request, with no separate list.
- **FR-011**: Existing group membership features MUST keep working for the team group, subject to the safeguards in D1.
- **FR-012**: Removing a person from the group or from ownership MUST immediately refuse their further team actions and remove their team options at next page load.

**Posting as the team**

- **FR-013**: Writers and managers MUST be offered the team in the composer author picker in topics in team categories, and nowhere else.
- **FR-014**: A post made as the team MUST be created as the team account in every respect (author, post count, notifications, team account's posting permissions), and MUST succeed where the team account may post even if the writer could not post as themselves, provided the writer can see the topic and it is in a team category.
- **FR-015**: Posting as the team MUST use the team account's rate limits and slow mode.
- **FR-016**: Only current, non-suspended, non-silenced writers and managers MUST be able to act as the team, through every entry point including API keys.
- **FR-017**: Acting as the team MUST NOT grant the actor the team account's moderation or administrative powers over content they are not otherwise allowed to affect (D2).

**Editing as the team**

- **FR-018**: Writers and managers MUST be able to edit any post authored by the team account that they can see, excluding personal messages, loading its raw text for editing.
- **FR-019**: Team edits MUST follow the team account's edit rules (time limits, grace period, locked posts).
- **FR-020**: Each edit's revision MUST record the real editor.

**Review before publish**

- **FR-021**: Managers and staff MUST be able to turn Review before publish on or off per team.
- **FR-022**: When on, new topics and replies posted as the team by writers MUST be held for approval, visible only to the team's managers and staff, who can approve or reject; manager posts publish directly.
- **FR-023**: When on, writer edits to published team posts MUST be held for approval and the published text MUST remain unchanged until approved (D3).
- **FR-024**: Approval MUST publish as the team account at approval time, preserving the real writer; rejection MUST never publish.
- **FR-025**: When review is off, edits MUST publish immediately under normal grace-period rules.

**Switching**

- **FR-026**: Only managers MUST be able to switch to the team account, on web and in the mobile app; switching back returns them to their own account.
- **FR-027**: While switched, the manager MUST be able to do what the team account can do, including team personal messages, preferences, avatar, notification settings, and connecting the mobile app to the team account.
- **FR-028**: Switched sessions MUST have the same lifetime and "remember me" behaviour as any other session; a banner MUST show on every page while switched; the team account's Sessions list MUST show who switched in.
- **FR-029**: Losing manager status, group membership, or the team being reverted MUST end that person's switched sessions and app connections created via switching (D5).

**Notifications**

- **FR-030**: Writers and managers MUST see a Team tab in their notification menu with the team account's notifications (usual title and excerpt), excluding personal-message notifications for writers; marking one read marks it read for the team; the unread badge MUST combine personal and team counts.
- **FR-031**: Team notification emails MUST go to the team group's incoming email when configured.

**Attribution and team page**

- **FR-032**: Every team post MUST record its real writer.
- **FR-033**: "Written by @writer" MUST be shown only to the team's managers and staff (D7); the same restriction MUST apply to post history, the team page and integration payloads.
- **FR-034**: The team group's page MUST have a Team tab listing writers, managers, team categories, review setting, and recent team posts with their writers (visible per FR-033).
- **FR-035**: Managers and staff MUST be able to change team categories and the review setting; writers MUST NOT.

### Key Entities

- **Team account**: A normal user account flagged as team-run; has one team group, team categories, a review-before-publish setting, and a record of who converted it and when.
- **Team group**: The existing group whose members are writers and whose owners are managers.
- **Team post author record**: Links a team post to the real writer and team, with time.
- **Switched session**: A session of the team account that records which manager switched in.
- **Held team post**: A queued post or edit awaiting manager approval, linked to the team and real writer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can convert an account, with group and categories chosen, in under 3 minutes, with 100% of identity, history, badges, trust level and memberships preserved.
- **SC-002**: A writer can post as the team in no more than one extra action versus posting as themselves.
- **SC-003**: 100% of team posts record a real writer; 0 are visible as written by an individual to community members.
- **SC-004**: With review on, 0 writer-authored posts or edits become visible to the community before manager approval, across all entry points.
- **SC-005**: After removal from the team, 100% of that person's team actions are refused on the next request and any switched session ends within 1 minute.
- **SC-006**: Onboarding a new agent requires only existing group actions and no admin involvement.
- **SC-007**: By 2027-07-01, 60% of beta sites report they no longer share a password, and shared-account support tickets fall by half.
- **SC-008**: Managers on a long shift are not signed out earlier than any other user would be.
- **SC-009**: Team admin actions (convert, revert, review changes, switches) are all present in the audit log.

## Assumptions

PRD points that were ambiguous, conflicting or risky were resolved as follows, since no one was available to answer. These need stakeholder confirmation during planning.

- **D1 (Privilege via group membership)**: The PRD lets anyone who joins the group (free join, membership requests, email-domain auto-join) act with the team account's authority, including a staff account's. To keep that safe: admin accounts cannot be converted; and when the team account holds staff status, the group MUST NOT allow free join or automatic email-domain membership, and conversion/settings changes enforcing this are refused with a reason. Non-staff teams (e.g. a tutors team) keep all membership features, as the Larkspur use case needs.
- **D2 (Borrowed power)**: "Team account's permissions apply" (PRD FR-9/11) is limited to what a post-as request needs: posting in team-category topics, and editing the team's own posts. It never lets a writer moderate, edit others' posts, or see hidden content (whispers, private categories, personal messages) via the team's staff status. Staff badge and colour on posts are retained. Managers get full team-account power only while switched, which is explicit and audited.
- **D3 (Review vs edits)**: PRD G4 ("nothing goes out that a manager has not approved") conflicts with FR-14 (edits never queued). G4 wins for teams with review on: writer edits are held. Teams without review are unchanged. Managers' edits publish directly.
- **D4**: Suspended or silenced writers cannot use the team to bypass their sanctions.
- **D5**: Switched sessions and app connections end on removal or revert, beyond the PRD's "options disappear on next page load".
- **D6**: Writers are not shown team personal-message notifications, consistent with G3 (managers handle personal messages).
- **D7**: PRD G2 (managers and staff) conflicts with FR-21/22 (anyone who can see the group's member list, which may be public). The stricter G2 applies.
- The author picker remembering the last choice, per-manager approval latency, and per-team writer caps are out of scope (open questions in the PRD); group-as-author, team chat and per-writer permissions are out of scope.
- Mobile switching reuses the existing app-connection flow; web and mobile behave equivalently.
- Product metrics (team posts per week, distinct writers, % teams with review, median time-to-approval) are collected but not surfaced in the UI.
- Webhook/API payloads include the writer only for consumers entitled under D7.
