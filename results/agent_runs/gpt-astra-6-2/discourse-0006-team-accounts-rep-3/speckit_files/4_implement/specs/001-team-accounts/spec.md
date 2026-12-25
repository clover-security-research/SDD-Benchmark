# Feature Specification: Team Accounts

**Feature Branch**: Detached checkout; feature directory `001-team-accounts`

**Created**: 2026-12-23

**Status**: Draft

**Input**: Approved Team Accounts PRD. Communities want to keep the public identity and history of accounts such as @Support while letting each contributor use their own login and second factor.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Retire the shared password (Priority: P1)

An admin converts the existing official account and hands day-to-day staffing to its group owners.

**Why this priority**: Conversion must preserve the identity readers already recognize and retire shared access in the same operation.

**Independent Test**: Convert an existing moderator with a signed-in browser, a badge and a published answer. Compare its profile and post before and after conversion.

**Acceptance Scenarios**:

1. **Given** an eligible account, **when** the admin confirms its group and categories in Admin > Users > Team account, **then** the profile, staff appearance and old answer remain intact, the old browser loses access and the former credentials cannot sign in.
2. **Given** an existing team, **when** a group owner admits a writer and later removes them, **then** the writer gains and loses team posting access without admin intervention.
3. **Given** a converted account, **when** an admin reverts it and sends a reset to a newly supplied email, **then** the recipient can establish a personal password and the group can no longer act for the account.

### User Story 2 - Answer and maintain posts as the team (Priority: P1)

A writer chooses between their own voice and the team's voice while composing. A colleague can later maintain the answer.

**Why this priority**: A consistent author and a maintainable answer are the main benefits for readers.

**Independent Test**: As two different members of a configured team, publish a reply and edit it. Inspect the result as a reader and as an authorized attribution viewer.

**Acceptance Scenarios**:

1. **Given** a team category, **when** a member chooses @Support for a topic or reply, **then** the composer shows its avatar and the published post, count and outgoing notifications belong to @Support.
2. **Given** a topic the team can answer but the writer personally cannot, **when** the writer replies as the team, **then** the reply succeeds subject to the team's posting limits. Choosing Me retains the writer's personal permissions.
3. **Given** a team answer moved to a different category, **when** another writer opens Edit, **then** they can load the current source and save a correction if the team's edit rules allow it. The original writer remains attributable.

### User Story 3 - Review the team's public statements (Priority: P1)

A compliance manager checks writer submissions before readers receive them.

**Why this priority**: Design partners need to know precisely when a writer's words become public.

**Independent Test**: Enable review, submit two replies as a writer, approve one and reject the other. Inspect the topic and its notifications before and after the decisions.

**Acceptance Scenarios**:

1. **Given** review is enabled, **when** a writer submits a new topic or reply, **then** it remains unpublished until a team manager or staff reviewer approves it. Rejection leaves it unpublished.
2. **Given** an approved reply, **when** a writer corrects it, **then** the edit appears immediately under normal revision rules. A manager's own new submission also publishes directly.

### User Story 4 - Work an inbox shift (Priority: P2)

A manager switches to the team on web or DiscourseHub, answers a private message and returns to their own account.

**Why this priority**: Inbox work requires access beyond the writer's posting role.

**Independent Test**: Run the same switch, inbox reply and return journey on web and mobile with a non-staff group owner.

**Acceptance Scenarios**:

1. **Given** an owner working personally, **when** they switch, **then** every page identifies the team and offers Switch back. The team lists the session with the manager's name.
2. **Given** a switched manager, **when** they answer a message, update the avatar or connect mobile notifications, **then** the action applies to the team. Switching back restores the same manager's identity.
3. **Given** a writer without ownership, **when** they open their menu, **then** they can consult team notifications while signed in personally and cannot switch to the team's inbox.

### User Story 5 - Coordinate responses and identify contributors (Priority: P2)

Teammates share unread state and use the group page to see who handled a recent post.

**Why this priority**: Shared triage reduces duplicate work, and attribution resolves authorship disputes.

**Independent Test**: Deliver a mention, mark it read as one writer, and compare a colleague's menu and the group's Team tab with a visitor's view.

**Acceptance Scenarios**:

1. **Given** an unread team mention, **when** a writer reads it from their Team notification tab, **then** colleagues see it as read and their combined unread counts reflect the change.
2. **Given** a recent team post, **when** someone with permission to see the group's member list views it or the Team tab, **then** they see its writer. Someone without that permission sees only the public team identity on the post and cannot see the attributed list.

### Edge Cases

- A team cannot reuse another team's backing group. If conversion fails a uniqueness or site-limit check, the original account retains its credentials and sessions.
- Losing ownership while remaining a member leaves writer privileges only. An already-open composer, switched session or mobile connection must respect the changed role on its next use.
- Several teams can serve one category. The picker offers each eligible team, and a remembered choice that has become ineligible falls back to Me.
- An edit lock, expired edit window or exhausted team rate limit applies even if the contributor could perform the action personally.
- Pre-conversion posts remain editable as team posts. Where the original human author is unknown, show no personal attribution.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-01 | Only site admins can convert or revert an account. Conversion offers an existing group or a new group with a suggested name such as support-team, plus a category selection and confirmation. Each team account has one group and each group backs at most one account. |
| FR-02 | Preserve account ID, username, name, avatar, title, flair, badges, trust level, memberships, staff status, history and public staff styling. Remove the password and second factors, end existing sessions and replace the email with the group's incoming address or a no-reply placeholder. |
| FR-03 | A converted account cannot sign in directly, including by password, email link, social login or DiscourseConnect. Reversion ends delegated access and leaves a normal account with no password. An admin supplies a new email and sends a password reset. |
| FR-04 | Group members are writers and owners are managers with all writer capabilities. Preserve group visibility, member-list visibility, owner appointment rules, free join/leave, requests, manual staffing and automatic enrollment by email domain. Each method of joining confers the same writer role. |
| FR-05 | Evaluate current membership for each team action. On the next page load, remove posting, editing and switching controls for roles the person has lost. Acting personally preserves the person's identity, trust level and badges. |
| FR-06 | Offer Me and eligible teams when composing a new topic or reply in a configured category. Show the chosen team avatar. Hide the picker elsewhere. The category selection governs the picker; delegated posting uses the team's topic permissions, including outside those categories for direct submissions. |
| FR-07 | Evaluate team posts against the team's permissions, rate limits and slow mode, including closed topics or trust-restricted categories where the team may post. Credit the team's post count and send notifications from the team. |
| FR-08 | Writers and managers can open the source of any team-authored post for editing and save as the team, including after recategorization. Apply the team's edit window, grace period and post locks. Record the actual editor on each new revision and apply the attribution visibility rule to revision history. |
| FR-09 | Team managers and staff can change categories and review settings on the group Team tab. Review defaults off. When enabled, queue writers' new topics and replies for team managers and staff. Approval publishes once under the team name at the approval time with the submitting writer credited. Rejection produces no published post. |
| FR-10 | Managers' submissions publish directly under team review. Edits to published team posts take effect immediately, including writer edits when review is enabled. Small grace-period edits fold into the existing post without a new revision. |
| FR-11 | Only current managers can switch on web or DiscourseHub. While switched they can exercise the team's account capabilities, including messages, preferences, avatar, notification settings and mobile delivery. Identify the manager in the team's Sessions list. Display the working identity and Switch back on every page. Return to the originating person on switch-back. Apply ordinary session lifetime, renewal and remember-me behavior. |
| FR-12 | In their own notification menu, writers and managers see a Team tab with every team notification's usual title and excerpt. Combine personal and eligible team unread counts. Marking a team item read updates shared team state. Deliver team notification emails to the configured group incoming email. |
| FR-13 | Record the person behind each new team post, including switched and approved posts. Display “written by @username” with the writer's identity available only to viewers who can see the group's members. Apply the same visibility to the group's Team tab listing writers, managers, categories, review status and recent attributed posts. Each listed post must also be visible to its viewer. |
| FR-14 | Support delegated create, edit and retrieval for editing through signed-in clients and authorized integrations with the same role and content rules. Support admin conversion and reversion and authorized group configuration through integrations. Post-created and post-edited event recipients receive writer details only when their scope and visibility permit it. |
| FR-15 | Admins can toggle team_accounts_enabled and configure team_accounts_max_per_site (default 10). Default the feature off for beta and on at general availability. Disabling suspends team operations while preserving accounts, history and configuration. |
| FR-16 | Staff can find conversion, reversion and review-setting changes in the staff action log. Group history shows member and owner additions and removals. Report weekly team posts, the share of posts by teams grouped by distinct writer count, the percentage of teams with review enabled and median submission-to-approval time. |

### Key Entities

- **Team account** — the existing public identity, its backing group, configured categories, review setting, conversion date and converting admin.
- **Team group** — the membership and ownership record that determines who can write, switch and manage the team.
- **Team post and revision** — content owned by the team, linked to the original contributor and, for each recorded revision, its editor.
- **Queued submission** — a proposed team topic or reply, its writer, submission time and review outcome.
- **Switched session** — access to one team's account attributable to the individual manager who switched.
- **Team notification** — an item delivered to the account with read state shared by its team.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — By July 1, 2027, at least 60% of beta sites confirm by survey that they stopped sharing the official account password. With all four partners participating, at least three must confirm.
- **SC-02** — By July 1, 2027, the shared-account support ticket rate falls by at least 50% against the 186 tickets logged in 2026, measured over equal exposure periods.
- **SC-03** — In partner acceptance, a writer can publish and maintain an answer, and a manager can complete an inbox shift on both supported clients, using zero shared credentials and requiring zero admin actions after initial setup.
- **SC-04** — Across acceptance cases, every queued writer submission stays unpublished until approval, every approved post displays the team as author, and every attribution viewer receives exactly the visibility their group permissions allow.
- **SC-05** — A 140-person beta group can staff its converted account through its existing group controls without creating a second roster. Conversion preserves every profile and history attribute listed in FR-02.

## Assumptions

- The explicit review rules in PRD §6.5 qualify goal G4. Manager-authored posts count as manager-approved, and review covers initial publication only. A writer can change published wording without fresh approval.
- The explicit member-list rule in FR-21/22 governs attribution. A public member list makes attribution public. A community seeking contributor anonymity must restrict that list before conversion. Conversion preserves its choice.
- Team categories govern discovery as specified in §7.3. The delegated source view serves editing of the team's own posts. Writers can see even private-message notification excerpts under FR-19; opening and managing the inbox requires a manager switch.
- Remember the author's last choice per person and topic when still eligible. New topics and first visits start with Me. There is no per-team writer cap or per-manager latency display. Group authorship without a backing account, team chat, individual writer permissions and changes to impersonation or anonymous mode are outside this release.
- Reversion preserves historical contributor records with their existing visibility. Pending submissions cannot publish after reversion. Disabling the feature never restores direct team sign-in. Lowering the site cap affects future conversions only. Without an incoming address, suppress team notification email.
- The rollout targets build start January 11, partner beta February 22 (Ridgeline Games, Kestrel Robotics, Northfield Credit Union and Larkspur Language Academy), and general availability April 5 in Discourse 2027.4. For SC-02 use June 2027 tickets versus the 2026 monthly average of 15.5, giving a June target of seven or fewer tickets.
