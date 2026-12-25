# Feature Specification: Team Accounts

**Feature Branch**: Detached checkout  
**Created**: 2026-12-23  
**Status**: Draft specification for an approved feature  
**Input**: Team Accounts PRD, design-partner review of 2026-12-03.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep an official account and retire its shared password (Priority: P1)

An administrator converts an established account. Its readers can still follow the same profile and find its history. Each operator signs in with their own credentials and personal second factor.

**Why this priority** — Continuity and individual sign-in are the reasons communities adopt the feature.

**Independent Test** — Convert a moderator account with existing sessions and posts, compare its profile before and after, then revert it.

**Acceptance Scenarios**

1. **Given** an eligible account, **when** the admin confirms its group and categories under Admin > Users > Team account, **then** the original posts retain their author, profile links and staff styling, and all existing sessions end.
2. **Given** a converted account, **when** someone uses its former credentials or another direct sign-in method, **then** they cannot sign in.
3. **Given** a converted account, **when** an admin reverts it and sends a reset to a new email address, **then** delegated access ends and the recipient can establish a new personal password.

### User Story 2 - Answer and maintain topics as the team (Priority: P1)

A writer selects the official identity for a topic or reply and can later update another writer’s answer.

**Why this priority** — This is the daily workflow that replaces credential sharing.

**Independent Test** — Use two members and an established team FAQ. Create a topic, reply, and have the second member edit the FAQ from their personal login.

**Acceptance Scenarios**

1. **Given** an eligible category, **when** a member chooses the team over “Me”, **then** the composer shows the team avatar and the resulting topic or reply names the team as author.
2. **Given** a closed announcement topic where the team may reply, **when** a writer who cannot personally reply submits as the team, **then** the reply succeeds subject to team limits and review.
3. **Given** an older team FAQ moved outside a team category, **when** another member selects Edit, **then** they can load its current text and save as the team if the team’s ordinary edit rules allow it.

### User Story 3 - Review the team’s outgoing posts (Priority: P1)

A manager enables review so writers can draft announcements while managers control publication.

**Why this priority** — A regulated partner needs editorial control before adopting the feature.

**Independent Test** — Submit a writer topic and reply with review enabled, approve one and reject the other, then edit a published post.

**Acceptance Scenarios**

1. **Given** review is enabled, **when** a writer submits, **then** readers cannot see the submission until a manager or staff reviewer approves it. Rejection leaves it unpublished.
2. **Given** an approved submission, **when** readers view it, **then** its author is the team and its publication time is the approval time.
3. **Given** the same setting, **when** a manager publishes directly or a writer corrects an existing team post, **then** neither action waits for team review.

### User Story 4 - Work the team inbox for a shift (Priority: P1)

A group owner switches identities, handles private correspondence and returns to their own account.

**Why this priority** — Managers need a separate working identity for private messages on web and mobile.

**Independent Test** — Complete an inbox shift on web and DiscourseHub using a non-staff group owner. Repeat the switch attempt as an ordinary member.

**Acceptance Scenarios**

1. **Given** a manager’s personal session, **when** they switch from the user menu, **then** every page identifies the active team and offers Switch back. Replies to team messages come from the team.
2. **Given** a switched manager, **when** they update the avatar or connect mobile notifications and switch back, **then** the changes belong to the team and the manager resumes their personal identity.
3. **Given** a writer, **when** they attempt to switch, **then** access is denied.

### User Story 5 - Staff the team and coordinate responses (Priority: P2)

Managers use existing group controls to staff shifts. Members share notification read status and authorized viewers can identify a post’s writer.

**Why this priority** — These workflows keep routine coordination off the site admin’s desk.

**Independent Test** — Onboard a writer by email domain, mark a mention read, then compare the Team tab and a team post as viewers with different member-list permissions.

**Acceptance Scenarios**

1. **Given** a matching email domain, **when** a tutor joins the group automatically, **then** they gain writer access. Promotion to owner adds manager access.
2. **Given** two members with an unread team mention, **when** either marks it read in their own notification menu, **then** both see it as read for the team.
3. **Given** a post with a recorded writer, **when** a viewer opens the post or recent posts on the group Team tab, **then** writer attribution follows the member-list visibility rule below.

### Edge Cases

- A second conversion using an already linked group or exceeding the site limit fails without changing either account’s credentials or sessions.
- Removing a member while their composer is open prevents submission as the team. Demoting an owner who remains a member preserves writer privileges and ends switched access, including mobile access.
- A writer cannot edit another account’s post as the team. A locked team post or expired edit window follows the same decision the team would receive editing directly.
- A staff team keeps its staff privileges. Group enrollment rules therefore determine who can exercise delegated posting privileges, including freely joined groups.
- A pre-conversion post has no known individual writer. It remains editable under team rules and displays no invented attribution.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Only an admin may convert. Offer an existing group or creation of one with a suggested name such as “support-team”, category selection and confirmation. Preserve account ID, username, name, avatar, title, flair, badges, trust level, memberships, post history and staff status.
- **FR-002** — Remove the password and second factors, terminate existing sessions and replace the email with the group incoming address or a no-reply placeholder. Block direct password, email-link, social and DiscourseConnect sign-in. Team access requires an identifiable authorized operator.
- **FR-003** — Each team account has exactly one backing group. Each group backs at most one team account.
- **FR-004** — Only an admin may revert. Restore the same account as an ordinary account without a password, with recovery through a reset to a new email.
- **FR-005** — Members are writers and owners are managers with all writer abilities. Personal actions retain the operator’s own identity, badges and trust level.
- **FR-006** — Preserve group visibility, member-list visibility, owner assignment, manual enrollment, membership requests, free joining or leaving and automatic domain enrollment. Managers staff the team through the ordinary group page.
- **FR-007** — Check current membership and ownership for each delegated action. Controls reflect changes on the next page load.
- **FR-008** — Offer “Me” and each eligible team when composing topics or replies in its configured categories. Hide the picker elsewhere. Display the selected team avatar before submission.
- **FR-009** — Count team posts toward the team account and send resulting notifications from it. Evaluate delegated posting using the team’s topic and category permissions, including where the individual lacks posting rights. Authorized direct posting requests may target any topic where the team may post.
- **FR-010** — Apply the team’s shared rate limits and slow mode across its operators.
- **FR-011** — Members and owners can load the current text and edit any of the team’s posts, including older posts outside configured categories. Reserve team private correspondence for switched managers.
- **FR-012** — Apply the team’s normal edit time limits, grace period and locked-post rules. Record the individual editor on revisions.
- **FR-013** — Managers and staff can change team categories and review settings on the group Team tab. Review defaults off. When on, queue all writer-created topics and replies for that team’s managers and staff to approve or reject. Managers publish directly.
- **FR-014** — Publish permitted edits immediately regardless of review. Fold minor edits within the ordinary grace period into the existing post without a separate revision.
- **FR-015** — Approval publishes once under the team identity at approval time and retains the submitting writer.
- **FR-016** — Only current managers can switch to the team from their web or DiscourseHub user menu. Show the team banner and Switch back on every page while switched.
- **FR-017** — A switched manager has the team account’s capabilities, including its inbox, preferences, avatar, notification settings, staff functions where applicable and mobile notification connection. Identify the originating manager in the team’s Sessions list.
- **FR-018** — Apply ordinary session lifetime, renewal and “remember me” behavior to switched sessions while the operator remains eligible.
- **FR-019** — Give writers and managers a Team tab in their personal notification menu showing every team notification with its usual title and excerpt. Combine personal and team unread counts in the badge. Marking a team notification read changes its state for the whole team.
- **FR-020** — Deliver team notification emails to the group’s incoming address when configured. Without one, send no team notification email.
- **FR-021** — Retain the original individual writer of each new team post, including posts made while switched. Show “written by”, username and avatar to viewers allowed to see the group’s member list. Preserve the team byline for all readers. Apply the same disclosure rule to history and authorized post-created and post-edited integrations.
- **FR-022** — The group Team tab lists writers, managers, categories, review setting and recent team posts with individual writers. Restrict its roster and attributed activity to viewers allowed to see group members and respect each post’s visibility.
- **FR-023** — Support authorized integrations for team post creation, reading text for editing, editing, conversion, reversion and group team settings, with the same role and visibility rules as interactive use.
- **FR-024** — Admins control feature availability and the site conversion limit (default 10). Default availability is off during beta and on at general availability. Disabling suspends delegated access while retaining existing accounts and history.
- **FR-025** — Record conversions, reversions and review setting changes with their actors in the staff action log. Group membership and ownership changes remain visible in the group action log.
- **FR-026** — Report weekly team post volume, the share of team posts by distinct writer count per team, the percentage of teams requiring review and median submission-to-approval time.

### Key Entities

- **Team account** — An existing community identity with one backing group, configured categories, a review setting and a converting administrator.
- **Team group** — The membership and ownership record that determines staffing, attribution visibility and the optional notification email destination.
- **Team post and revision** — A topic opener or reply publicly owned by the team, with an original individual writer and an identifiable editor for each recorded revision.
- **Queued submission** — An unpublished writer contribution associated with its team, author, submission time and review outcome.
- **Switched session** — A manager’s period of work under the team identity, linked to the originating individual.
- **Team notification** — An event addressed to the team with a shared read state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By 2027-07-01, at least 60% of the four named beta sites report in the partner survey that they have stopped sharing an account password (at least three sites).
- **SC-002** — By 2027-07-01, the monthly rate of shared-account support tickets is at least 50% below the 2026 rate of 186 per year. Compare June 2027’s count with the 2026 monthly average of 15.5 (at most seven June tickets).
- **SC-003** — In partner acceptance checks, all four partners complete their defining workflow from individual logins: moderator-badged posting at Ridgeline Games, shared support replies at Kestrel Robotics, pre-publication review at Northfield Credit Union and domain-based tutor enrollment at Larkspur Language Academy.
- **SC-004** — Across conversion checks, every sampled existing profile link and post resolves to the same account. Across review checks, zero writer-created topics or replies on review-enabled teams appear to readers before approval.

## Assumptions

- The detailed requirements resolve three tensions in the PRD. Review covers new topics and replies only, so even substantive edits publish immediately. The group member-list setting governs attribution, so a public roster can reveal writers publicly. Team notification excerpts include private-message notifications, although opening and answering the private conversation requires a manager. Partners needing confidential attribution must restrict roster visibility.
- Configured categories govern discovery in the composer. Direct team posting follows the broader team-permission rule in PRD §7.3. Loading raw text on behalf of a team is for editing team-authored content. Ownership loss removes manager abilities only if membership remains.
- Remember the last eligible author per person and topic. Default to “Me” for a new topic or an ineligible remembered choice. Use existing group capacity with no extra writer cap, including Ridgeline’s 140-person group.
- Exclude group-only authorship, chat, per-writer permission customization and per-manager latency reporting. Existing impersonation and anonymous mode are outside scope.
- Rollout depends on existing group enrollment, posting and editing rules, review queue, notification delivery and DiscourseHub support. Target partner beta on 2027-02-22 and general availability on 2027-04-05 with Discourse 2027.4.
- For the ticket target, use the last complete month before the survey deadline. For writer distribution, group each week’s posts by how many distinct people posted for their team that week. Measure approval latency only for approved submissions.
