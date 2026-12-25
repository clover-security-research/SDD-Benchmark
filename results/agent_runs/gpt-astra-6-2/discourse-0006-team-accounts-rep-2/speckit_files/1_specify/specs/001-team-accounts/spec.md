# Feature Specification: Team Accounts

**Feature Branch**: Detached checkout  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved Team Accounts PRD for Discourse 2027.4

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Retire the shared password (Priority: P1)

A site admin converts the existing Support account. Customers can still find its answers, and the support lead can staff it from the group page.

**Why this priority**: Communities need to retain years of history while retiring shared credentials.  
**Independent Test**: Convert a moderator account with an active session, an existing answer and a configured group, then revert it.

**Acceptance Scenarios**:

1. **Given** an eligible account, **when** the admin confirms the group and categories on its Team account admin page, **then** the same profile and historical posts retain their badges and styling, existing sessions end, and direct sign-in fails.
2. **Given** a linked group, **when** a member joins through its existing domain rule or becomes an owner, **then** their next page load offers writer or manager actions respectively.
3. **Given** a converted account, **when** an admin reverts it with a new email address, **then** delegation ends and the recipient can establish a personal password through a reset.

### User Story 2 - Answer and maintain an official answer (Priority: P1)

A writer picks Support when replying. A colleague later corrects the answer after the original writer leaves.

**Why this priority**: Customers need one recognizable author throughout the life of an answer.  
**Independent Test**: With two group members, create a team topic, reply as the team and update the reply from the second member's login.

**Acceptance Scenarios**:

1. **Given** an eligible category, **when** the writer switches from Me to Support, **then** the composer shows Support's avatar and readers see Support as author after publication.
2. **Given** a closed announcement that Support may answer, **when** its writer replies as Support, **then** the reply succeeds subject to Support's posting limits. Posting as Me still follows the writer's own permissions.
3. **Given** a team answer moved to another category, **when** a current writer opens Edit, **then** they see its current text and can save a correction if the team can edit it.

### User Story 3 - Review a proposed publication (Priority: P1)

A compliance lead checks a proposed announcement before it reaches readers.

**Why this priority**: Regulated teams require control over first publication.  
**Independent Test**: Enable review on a team and submit two writer contributions. Approve one and reject the other.

**Acceptance Scenarios**:

1. **Given** review is enabled, **when** a writer submits a topic or reply, **then** managers and staff can review it and readers cannot see it.
2. **Given** a pending reply, **when** a reviewer approves it, **then** it appears once under the team's name at approval time with the original writer credited internally. A rejected submission stays unpublished.
3. **Given** the same setting, **when** a manager posts or a writer corrects an already published team answer, **then** the contribution appears immediately under the team identity.

### User Story 4 - Work the team inbox (Priority: P1)

A manager switches identities for a shift and returns to their personal account afterwards.

**Why this priority**: Managers must be able to retire the shared login for private correspondence too.  
**Independent Test**: On web and DiscourseHub, switch, answer a team message, change a preference and switch back.

**Acceptance Scenarios**:

1. **Given** a group owner, **when** they switch from the user menu, **then** each page identifies the active team and offers Switch back. The team's sessions identify the responsible manager.
2. **Given** a switched manager, **when** they connect their phone for team notifications, **then** team notifications arrive there. Switching back restores their own identity and preferences.
3. **Given** a writer without ownership, **when** they open their user menu, **then** switching is unavailable.

### User Story 5 - Coordinate the next response (Priority: P2)

A writer sees activity addressed to Support. A manager checks the Team page to see who handled it.

**Why this priority**: Shared read state and attribution help colleagues avoid duplicate work.  
**Independent Test**: Generate a mention and a private-message notification, compare two team members' menus, and inspect the post and group page with different member-list visibility settings.

**Acceptance Scenarios**:

1. **Given** two writers, **when** one reads a team notification, **then** the other sees it as read and each personal notification list retains its own read state.
2. **Given** a viewer allowed to see the group's members and the post, **when** they view a team contribution or its recent-post entry, **then** they see who wrote it. A viewer without member-list access sees only the team identity.

### Edge Cases

- At the site cap, or if an account or group is already linked, conversion fails without changing credentials, group settings or active sessions.
- After demotion, an owner who remains a member keeps writer actions. A former member cannot submit from an old composer. A former owner cannot continue acting through a switched browser or mobile connection.
- A team post retains its original writer after a staffing change. Pre-conversion posts have no invented writer credit.
- A writer may read a team notification excerpt about a private message. Opening the team's inbox and answering that message require a manager switch.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**. Only site admins can convert or revert accounts, including through administrative integrations. Conversion offers an existing group or a new group with a suggested name such as support-team, and a choice of team categories. Each team account has exactly one backing group and each group backs at most one account.
- **FR-002**. Conversion preserves the account identifier, username, name, avatar, title, flair, badges, trust level, memberships, staff status and post history. It removes the password and second factors, ends existing sessions and replaces the email with the group's incoming address or a no-reply placeholder.
- **FR-003**. Password, email-link, social and DiscourseConnect sign-in must fail for team accounts. People act through their own authenticated accounts. Reversion leaves the original account passwordless until the admin sends a reset to a new email address.
- **FR-004**. Group members are writers and owners are managers with writer capabilities. Group visibility, member-list visibility, free joining and leaving, requests, domain-based admission and existing authority to appoint owners continue unchanged. Managers can maintain membership from the group page without an admin.
- **FR-005**. Each team action requires current membership and the applicable role. Changes take effect for subsequent actions and controls reflect them on the next page load. Personal activity retains the person's own identity, badges and trust level.
- **FR-006**. The composer offers Me and each eligible team for new topics and replies in that team's configured categories. Outside those categories it omits that team. Selecting a team displays its avatar.
- **FR-007**. Team creates and replies use the team's posting permissions, post count, notification identity, rate limits and slow mode, including when a writer acting personally could not post. Authenticated integrations can submit team posts on the same role terms. Configured categories determine picker placement as specified in the assumptions.
- **FR-008**. All current writers and managers may open Edit on any post authored by the team, including older posts outside team categories. They can load the source text and save as the team subject to its edit window, grace period and post locks. Delegated reads and updates are available to authenticated integrations with the same authority.
- **FR-009**. Managers and staff can change team categories and review before publish on the group's Team tab. Review starts off. When enabled, every writer's new team topic or reply awaits approval by a team manager or staff. Managers publish directly. Approvals publish at approval time and rejections do not publish.
- **FR-010**. Edits to published posts take effect without review. Small changes within the site's editing grace period fold into the post. Where an edit produces a revision, its internal history identifies the actual editor.
- **FR-011**. Only managers can switch from their own account to a team, on web and DiscourseHub. Every page while switched displays the active identity and a return action. The session list identifies who switched. Ordinary session lifetime, rotation and remember-me behavior apply.
- **FR-012**. While switched the manager can exercise the team's permissions, including reading and answering personal messages, changing avatar, preferences and notification settings, and connecting DiscourseHub for team push notifications.
- **FR-013**. A Team tab in each writer's and manager's personal notification menu includes all team notifications with normal titles and excerpts. The badge combines personal and team unread counts. Marking a team notification read marks it read for the team. Team notification emails go to the group's incoming address when configured.
- **FR-014**. Record the actual writer for every new team post, including queued and switched contributions. Show the writer's username and avatar on the post and identify the writer among recent posts on the Team tab for viewers allowed to see the group member list and the post. Post creation and edit event subscribers receive writer credit only with matching visibility scope.
- **FR-015**. The Team tab lists writers, managers, categories, review state and recent team posts. Group visibility and membership-list rules apply to the page and roster.
- **FR-016**. Admins control feature availability and the site maximum (default ten team accounts). The release default is disabled during beta and enabled at general availability.
- **FR-017**. Staff action history records conversions, reversions and review-setting changes. Group history records membership and ownership changes. Product reporting measures weekly team post volume, share of posts by distinct-writer count, percentage of teams requiring review and median elapsed time from submission to approval.

### Key Entities

- **Team account** — An existing user identity with a single staffing group, selected composer categories and a review preference.
- **Team group** — The source of the roster, management authority, attribution visibility and optional notification email address.
- **Team contribution** — A topic, reply or edit with a public team identity and an internal contributor. A pending publication carries its writer through review.
- **Switched session** — A period of acting as the team linked to the individual manager who entered it.
- **Team notification** — Activity addressed to the shared identity with one read state across the team.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**. By July 1, 2027, at least 60% of beta sites report in a survey that they have stopped sharing an account password.
- **SC-002**. By July 1, 2027, the monthly rate of shared-account support tickets is at most half the 2026 average of 186 tickets over 12 months.
- **SC-003**. In beta acceptance checks, all converted accounts retain their original profiles, historical posts and staff presentation. Writers can publish a topic and reply, and managers can complete an inbox shift on web and mobile using only their own sign-ins.
- **SC-004**. In review-enabled acceptance checks, zero writer-submitted new topics or replies reach readers before approval. Every approved contribution shows the team publicly and identifies the submitting writer to authorized viewers.

## Assumptions

- For the PRD's review goal, approval covers first publication. The explicit published-edit exception applies even to substantive edits. Managers exercise approval authority by publishing directly.
- The detailed attribution rule uses group member-list visibility. A public member list therefore exposes writer credit to public readers of the post. Teams needing confidential authorship must restrict member-list visibility. Conversion preserves the existing setting.
- The detailed posting rule treats team categories as a composer filter. A delegated posting request can reach other topics where the team can post. Acting for the team does not grant a writer a general-purpose team login.
- All team notifications includes private-message excerpts, even for writers. Settings for incoming email have no delivery fallback to individual writers.
- Remember the last author per person and topic while still eligible. Default to Me in a new topic or when the remembered team is unavailable.
- The first release uses backing accounts, supports two roles and imposes no per-team writer cap, including for the 140-member design partner. Group-only authors, chat, per-writer grants and per-manager approval-latency displays are outside scope. Existing impersonation and anonymous-mode behavior remains intact.
- Rollout assumes a February 22, 2027 beta with Ridgeline Games, Kestrel Robotics, Northfield Credit Union and Larkspur Language Academy, followed by April 5 general availability. For the ticket target, compare June 2027, the last complete month before the deadline, with the 2026 monthly average.
