# Feature Specification: Team Accounts

**Feature Branch**: Detached checkout (feature directory `001-team-accounts`)

**Created**: 2026-12-23

**Status**: Draft

**Input**: Approved Team Accounts PRD covering shared authorship, review and account management from individual logins.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Retire a shared password (Priority: P1)

An administrator converts @Support and hands staffing to the support lead.

**Why this priority**: The community needs continuity of identity and an end to shared credentials.

**Independent Test**: Convert and revert a moderator with existing posts, active sessions and a group with owners.

**Acceptance Scenarios**:

1. **Given** an eligible account, **When** an admin confirms the group and categories, **Then** the profile, history and moderator badge remain intact, all prior sessions end and direct login fails.
2. **Given** the linked group, **When** its owner adds an agent and later removes them, **Then** the agent gains and loses writer access without admin intervention.
3. **Given** a converted account, **When** an admin reverts it, **Then** team access ends and the admin can send a reset to a new address.

### User Story 2 - Answer and maintain official posts (Priority: P1)

A writer replies as @Support and a colleague updates an older answer.

**Why this priority**: This is the daily workflow that replaces password sharing.

**Independent Test**: Use two writers, a restricted roster and a team allowed to post in a closed topic.

**Acceptance Scenarios**:

1. **Given** a writer who can read but cannot personally reply, **When** they select the permitted team, **Then** its avatar appears and the reply carries its identity and counts toward its totals.
2. **Given** an old team answer moved outside team categories, **When** another writer edits it, **Then** the composer loads the current text and the team's edit rules determine whether saving succeeds.
3. **Given** a team topic, **When** a roster viewer and a visitor without roster access read it, **Then** both see the team and only the roster viewer sees the writer.

### User Story 3 - Review new contributions (Priority: P1)

A manager checks proposed announcements before they reach readers.

**Why this priority**: Teams need a predictable publication decision for writer submissions.

**Independent Test**: Enable review on a configured team and compare writer and manager submissions.

**Acceptance Scenarios**:

1. **Given** review is on, **When** a writer starts a topic and submits a reply, **Then** neither appears publicly until separately approved.
2. **Given** two pending submissions, **When** a manager approves one and staff reject the other, **Then** only the approved one appears, dated at approval with the original writer credited internally.
3. **Given** review is on, **When** a manager posts or a writer edits a published answer, **Then** team review adds no delay.

### User Story 4 - Work the team inbox (Priority: P2)

A manager switches identities for a shift and returns to their own account.

**Why this priority**: Managers need inbox and account controls without admin assistance.

**Independent Test**: Repeat a switch, message reply, preference change and return on web and DiscourseHub.

**Acceptance Scenarios**:

1. **Given** a group owner, **When** they switch and navigate, **Then** every page identifies the team and offers a return to their personal identity.
2. **Given** a switched manager, **When** they answer a message and change the avatar, **Then** both actions belong to the team and switching back restores their own profile.
3. **Given** a writer without ownership, **When** they try to switch, **Then** access is denied.

### User Story 5 - Coordinate responses (Priority: P2)

Agents monitor shared alerts and check who handled recent posts.

**Why this priority**: Shared read status and attribution help agents avoid duplicate work.

**Independent Test**: Send a mention to a team with two agents and inspect both menus and the group page.

**Acceptance Scenarios**:

1. **Given** an unread mention, **When** one agent marks it read, **Then** the other sees it read on refresh and personal alerts remain unchanged.
2. **Given** a visible roster, **When** a viewer opens the group Team tab, **Then** they see roles, categories, review status and writers of recent posts they can read.

### Edge Cases

- A duplicate group link or conversion above the limit fails without changing credentials, sessions or group settings.
- A former owner who remains a member retains writer rights only. An open composer cannot preserve lost privileges. A switched manager who loses ownership can return to their own account but cannot continue acting as the team.
- If the remembered team becomes unavailable, reset to Me and require confirmation before sending a draft under a different identity.
- A locked post or exhausted team posting allowance remains restricted even when the individual has greater privileges.
- Repeated approval publishes once. Turning review off leaves pending items awaiting decisions. Reversion cancels outstanding submissions without publishing them.
- A public roster can disclose writers to visitors. A freely joinable group can grant visitors who register and join the ability to publish with staff authority. Show these consequences before conversion.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Administrators can enable or disable Team Accounts and set the site maximum, initially 10. Default to disabled in beta and enabled at general availability. Lowering the limit preserves existing teams but blocks additional conversions at or above the limit.
- **FR-002** Only admins can convert from the user's Team account panel or revert. Require confirmation of exactly one existing or newly created group, suggested name “support-team” for @Support, and selected categories. Each group backs at most one account. Show membership rules, roster visibility and staff privileges before confirmation.
- **FR-003** Preserve account identifier, username, name, avatar, title, flair, badges, history, trust level, memberships and staff status including badge and colour. Remove password and second factors, end existing sessions and replace email with the group's incoming address or a no-reply placeholder.
- **FR-004** Block direct access including password, email link, social login and DiscourseConnect. Require an individual's own authenticated identity and applicable second factor for delegated access. Reversion ends delegation and leaves a passwordless normal account for an admin to reset using a new email.
- **FR-005** Derive rights from current group membership on each action. Owners are managers with all writer rights, other members are writers. Preserve group visibility, roster visibility, requests, free joining and leaving, domain enrollment and existing owner appointment rules. Managers staff the team through the group page. Refresh controls on next page load.
- **FR-006** Managers and staff can change categories and review on the group Team tab. Show roles, categories, review status and recent readable posts with writers to roster viewers. Staff status alone grants neither switching nor team authorship.
- **FR-007** For new topics and replies in configured categories offer Me and all eligible teams, showing the selected avatar. Hide the picker elsewhere. Personal actions retain the individual's identity, badges, trust and limits.
- **FR-008** Apply the team's permissions, post counts, sender identity, rate limits and slow mode to team submissions, even where the individual cannot post. Categories govern picker availability. Authorized submissions through connected clients may target any topic the team can post in.
- **FR-009** Offer Edit to every writer and manager on any team-authored forum post, including pre-conversion and recategorized posts. Load its current source text with team permissions and apply team time limits, locks and grace periods. Team editing grants no access to other authors' source text or the private inbox.
- **FR-010** Default review to off. When enabled, queue all writer topics and replies for that team's managers and staff. Prevent publication and reader notifications pending approval. Rejection never publishes. Approval publishes once as the team at decision time. Manager submissions bypass team review.
- **FR-011** Publish permitted edits immediately regardless of size or review status. Fold qualifying small edits within the normal grace period into the post without a new revision. Credit the individual editor on recorded revisions.
- **FR-012** Only managers can switch from the user menu on web and DiscourseHub. Display “You are working as @Support — Switch back” with the actual username throughout. Return to the originating identity. Identify the initiating manager and switch method in the team's session list.
- **FR-013** Switched managers have the team's full powers including staff capabilities, private messaging, avatar, preferences, notification settings and mobile notification connection. Apply ordinary session lifetime, renewal and remember-me rules. End delegated access on loss of eligibility across devices.
- **FR-014** Show writers and managers every team notification with usual title and excerpt in their personal notification menu's Team tab. Combine personal and eligible team unread totals. Marking a team item read updates shared state. Send team notification emails only to a configured group incoming address.
- **FR-015** Record the individual behind every new team post including switched and approved posts. Retain original authorship through edits and departures. Show “written by @alice” with the actual username and avatar under posts and corresponding attribution on the group tab only to viewers permitted to see the roster and content. Apply the same privacy rule to editor identities in history.
- **FR-016** Support equivalent authorized actions through connected clients for conversion, reversion, team settings, post creation, loading and editing. Enforce the same role checks for signed-in and key-based access. Include writer details in post creation and edit event deliveries only with matching authorization and attribution scope.
- **FR-017** Record conversions, reversions and review changes with actor, team and time in staff history. Preserve group history for member and owner additions and removals.
- **FR-018** Report weekly team post counts, share of posts grouped by distinct writer count per team that week, percentage of teams with review enabled and median elapsed time from submission to approval for approved posts.

### Key Entities

- **Team account** — An existing community identity linked to one staffing group, selected categories, review choice and conversion history.
- **Team group** — The roster whose memberships and ownership confer roles and whose visibility controls attribution.
- **Team contribution** — A team-authored post with an individual originator and any recorded editors.
- **Review submission** — Proposed content, destination, team, writer, submission time, decision and decision time.
- **Switched session** — A manager's period of access under the team identity, tied to that manager for return and accountability.
- **Team notification** — An alert belonging to the team with one shared read state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** By 2027-07-01 at least 60% of beta sites report in a survey that they stopped sharing the account password (at least three of four original partners).
- **SC-002** By 2027-07-01 shared-account support ticket volume falls at least 50% against the equivalent prior-year period.
- **SC-003** In partner acceptance testing, all four sites convert an existing identity without losing any listed profile or history attributes and complete a team reply without shared credentials.
- **SC-004** In review trials, zero pending or rejected writer submissions reach readers and every approved item appears exactly once with correct attribution.
- **SC-005** In web and mobile shift trials, every manager can answer a team message and return to their own identity without administrator help. No writer-only participant can switch.

## Assumptions

- Detailed PRD rules take precedence over broader goals. Roster visibility can expose attribution publicly, including to nonmembers. Teams seeking anonymity must restrict the roster. Historical posts without a known writer receive no invented credit.
- Review covers new writer topics and replies only. Substantive edits and manager posts can publish without independent approval. This release cannot guarantee compliance review of every published change.
- Notification previews include private-message alerts even for writers. Opening the inbox requires manager switching. Categories guide discovery and do not confine delegated posting authority.
- Remember the last eligible choice per person and topic, defaulting to Me for new topics. Support multiple teams and at least 140 members without an additional writer cap. Show aggregate approval timing only, with no per-manager ranking.
- Disabling the feature suspends delegated actions and mobile access while preserving conversion records and admin reversion. Reversion preserves historical attribution for authorized staff.
- Depend on existing groups, staff permissions, moderation, notifications and DiscourseHub support. Exclude group-only authors, chat, individual writer permissions and changes to impersonation or anonymous mode.
- Target beta on 2027-02-22 with Ridgeline Games, Kestrel Robotics, Northfield Credit Union and Larkspur Language Academy, then general availability on 2027-04-05. Compare January through June 2027 tickets with January through June 2026 because the supplied 186 tickets cover a full year.
