# Feature Specification: Team Accounts

**Feature Branch**: Existing checkout at `b69b9c02e63` (detached)  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved Team Accounts PRD for Discourse 2027.4. Communities want to retire shared credentials while retaining one established identity and a record of individual contributions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Retire a shared password (Priority: P1)

An admin converts @Support once. Group owners then staff the team without routine admin intervention.

**Why this priority**: Conversion must preserve years of community history and end independent sign-in.

**Independent Test**: Convert an active moderator with two sessions, compare its profile and history, change group roles and revert it.

**Acceptance Scenarios**:

1. **Given** an eligible account and unused group, **when** an admin confirms conversion, **then** both sessions end, direct sign-in fails and past posts retain their author and staff styling.
2. **Given** a group with automatic enrollment, **when** a qualifying tutor joins, becomes an owner and later loses ownership while remaining a member, **then** they gain writing, gain management and finally retain only writing rights.
3. **Given** a converted account, **when** an admin reverts it, **then** team access ends and the admin can send a reset to a new address. The previous password remains invalid.

### User Story 2 - Answer as the team (Priority: P1)

A writer chooses an official identity for a topic or reply and updates answers left by former colleagues.

**Why this priority**: This is the daily alternative to sharing credentials.

**Independent Test**: Use a writer and an existing team with different posting privileges, then compare personal and team activity.

**Acceptance Scenarios**:

1. **Given** a configured category and review off, **when** a writer selects @Support and replies where only the team may post, **then** the composer shows its avatar, the reply counts toward @Support and the writer remains personally signed in.
2. **Given** a team FAQ moved outside configured categories, **when** a different writer opens Edit, **then** they see the current text and can save as the team if its edit rules permit. The new reply picker is absent there.
3. **Given** two eligible teams, **when** the writer chooses Me, **then** only personal permissions, limits, counts and identity apply.

### User Story 3 - Review proposed publications (Priority: P1)

A manager requires review of writer submissions and decides which ones become public.

**Why this priority**: Regulated teams need a predictable publication decision.

**Independent Test**: Queue a writer topic and reply, approve one later, reject the other and compare manager posting and subsequent edits.

**Acceptance Scenarios**:

1. **Given** review is on, **when** a writer submits, **then** managers and staff can review the proposal and readers see no publication or announcement.
2. **Given** two proposals, **when** a manager approves one and staff reject the other, **then** only the approved text appears, once, at approval time with the original writer credited internally.
3. **Given** review is on, **when** a manager posts or a writer makes a permitted edit to published content, **then** neither enters team review.

### User Story 4 - Work the shared inbox (Priority: P1)

A manager switches identity for a shift, handles messages and returns to personal work.

**Why this priority**: Managers need private correspondence and account controls without the shared password.

**Independent Test**: Repeat a switch, message reply, preference change and return on the web and in DiscourseHub with a non-staff owner.

**Acceptance Scenarios**:

1. **Given** a manager, **when** they switch, **then** every page identifies the team and offers return, the reply comes from the team and changed preferences belong to it.
2. **Given** a switched manager with phone notifications enabled, **when** ownership ends, **then** team actions and further phone delivery through that connection cease and personal access remains available.
3. **Given** a writer without ownership, **when** they seek to switch or open the team inbox as the team, **then** both actions are denied.

### User Story 5 - Coordinate responses and identify contributors (Priority: P2)

Team members share unread state. Eligible viewers can trace who handled an answer.

**Why this priority**: Shared triage prevents duplicate work and attribution resolves authorship disputes.

**Independent Test**: Compare two members’ menus and view a post and group page before and after changing member-list visibility.

**Acceptance Scenarios**:

1. **Given** a team mention, **when** one writer marks it read, **then** both members see the team unread count fall and personal notifications remain unchanged.
2. **Given** a publicly readable answer and restricted roster, **when** an eligible viewer and a visitor read it, **then** both see the team and only the eligible viewer sees the writer on the answer and in recent activity.
3. **Given** a public roster, **when** a visitor reads that same answer, **then** the writer is visible under the roster rule.

### Edge Cases

- At the site limit, with an already linked group or on concurrent conflicting conversions, reject the excess conversion without changing credentials or sessions.
- If a writer leaves while composing, reject submission under the team identity and never silently publish personally. If ownership alone ends, deny pending management actions.
- When the team itself is blocked by slow mode, a lock or an expired edit window, changing contributors cannot lift that restriction.
- A notification about a private message includes its usual preview. Opening it requires independent access or an authorized manager switch.
- A second decision on an already resolved proposal cannot publish another copy. Reversion cancels outstanding proposals without publication.

## Requirements *(mandatory)*

### Functional Requirements

#### Conversion and staffing

- **FR-001** Admins must control availability (default off for beta, on at general availability) and the site maximum (default ten teams). Disabling suspends delegated use while preserving conversions and allowing admin reversion. Lowering the limit blocks further conversions until below it.
- **FR-002** Only admins may convert or revert from account administration or authorized administrative integrations. Conversion must offer category selection and an existing group or a new group with a suggested name such as support-team. Require confirmation and enforce exactly one group per team and at most one team per group.
- **FR-003** Preserve account identity, username, name, avatar, title, flair, badges, trust level, memberships, history, counts, staff status and associated styling.
- **FR-004** Remove passwords and second factors, end existing sessions and independent access, and replace email with the group incoming address or a non-delivering placeholder. Block all direct sign-in including password, email link, social login and DiscourseConnect. Contributors authenticate personally under their own second-factor rules.
- **FR-005** Reversion must end delegated access, release the group and restore a normal passwordless account with an admin-initiated reset to a new email.
- **FR-006** Derive writers from current members and managers from current owners, including all writer capabilities. Preserve group and roster visibility, owner administration, manual staffing, membership requests, free joining and leaving, and automatic domain enrollment. Owners manage members on the existing group page.
- **FR-007** Check current rights for every action across browsers, mobile and authorized integrations. Withdraw lost capabilities immediately, including ongoing switched access, and remove obsolete choices by next page load. Staff status alone grants no team writing or switching rights.

#### Publishing and review

- **FR-008** Offer Me and all eligible teams for new topics and replies only in each team's selected categories. Show the selected team's avatar. Remember the last valid choice per person and topic, defaulting to Me for new topics and invalid choices.
- **FR-009** Apply team posting rights, rate limits and slow mode to team submissions, including where the contributor personally cannot post. Attribute public authorship, counts and outgoing notifications to the team. Preserve personal identity and privileges for personal actions.
- **FR-010** Allow every writer and manager to load current source text and edit any team-authored forum post, including older and moved posts, under team edit windows, locks and grace rules. Team delegation alone grants no editing of other authors’ posts or access to the inbox.
- **FR-011** Managers and staff may change categories and review on the group Team tab. Review defaults off. When enabled, queue every writer topic and reply for that team's managers and staff. Only these reviewers may approve or reject. Managers publish directly under normal site rules.
- **FR-012** Publish approved content once as the team at approval time, retaining the submitting person. Rejected content stays unpublished. Apply permitted published edits immediately regardless of size or review setting. Fold qualifying small grace-period corrections into the existing version.
- **FR-013** Support the same team creation of topics and replies, retrieval for editing, edits and configuration through authorized integrations as through interactive use, subject to caller permissions and team role.

#### Switching and notifications

- **FR-014** Only managers may switch from the user menu on web and DiscourseHub. Display “You are working as @Support — Switch back” with the active username throughout. Return to the originating person on switch back. Identify the initiating manager in the team's session list.
- **FR-015** Switched managers exercise the team's full account rights, including staff capabilities where held, personal messaging, preferences, avatar, notification settings and connecting DiscourseHub for team alerts. Apply normal session lifetime, renewal and remember-me rules while authorized. Direct sign-in remains disabled.
- **FR-016** Give writers and managers a Team tab in their personal notification menu with all team notifications, usual titles and excerpts, and identifiable team sources. Combine personal and team unread counts. Marking a team item read must update it for everyone on that team.
- **FR-017** Deliver team notification emails to the configured group incoming address only. Suppress delivery without one.

#### Accountability and measurement

- **FR-018** Record the real contributor for every new team post, including switched and reviewed posts. Retain the original writer through edits and identify actual editors on revisions. Show “written by @alice” with the writer's username and avatar only to viewers permitted to see both the post and the group roster. Apply equivalent privacy to revision identities and creation and edit event recipients, requiring matching integration scope.
- **FR-019** The group Team tab must list managers, writers, categories, review status and recent posts with writers under roster visibility rules. Omit posts the viewer cannot read.
- **FR-020** Record actor, team and time for conversion, reversion and review setting changes in the staff action log. Preserve membership and ownership changes in group history.
- **FR-021** Report weekly team post volume, share of posts by teams grouped by distinct weekly writer count, percentage of teams requiring review and median elapsed time from submission to approval for approved posts.

### Key Entities *(include if feature involves data)*

- **Team account** — An existing community identity linked to one staffing group, category selections, review choice and conversion history.
- **Team group** — The authoritative roster, owners, visibility, joining policies and optional incoming address.
- **Team contribution** — A published post with its original person and any recorded revision editors.
- **Review proposal** — Proposed text, destination, team, writer, submission time, decision and decision time.
- **Switched session** — A period of team access attributable to the initiating manager.
- **Team notification** — A team event with shared read state across contributors.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** By 2027-07-01 at least 60% of beta sites confirm by survey that they stopped sharing the converted account's password (at least three of the four named partners).
- **SC-002** By 2027-07-01 shared-account support ticket volume falls at least 50% against the same first six months of 2026.
- **SC-003** In partner acceptance trials, 100% of converted accounts retain the listed profile and history attributes and zero previous sessions or direct login methods retain access.
- **SC-004** Across all four partner trials, every sampled writer submission requiring review stays unpublished until approval, every rejection stays unpublished and every published team contribution is attributable to the correct person by eligible viewers.
- **SC-005** At least 90% of participating writers complete a team reply and managers complete an inbox reply and switch back without admin help in their respective trials. At least 90% in each role report knowing which identity was active before sending.

## Assumptions

- Detailed PRD rules govern conflicts with broader goals. Categories control picker visibility, not authorization. Direct team submissions may target other forum destinations the team can use. This includes staff posting privileges even for automatically enrolled or freely joining members.
- Roster visibility governs attribution even when public. A public roster can expose writers to community readers. Sites needing confidentiality must restrict roster visibility. Historical posts without known contributors receive no invented credit.
- Review covers new writer topics and replies only. Substantive edits can change approved text immediately. Managers authorize their own publications and staff may decide queued submissions. Turning review off leaves existing proposals pending.
- Full notification previews can reveal message excerpts to writers despite manager-only inbox access. Each role's access depends on current group status. Demotion preserves writer rights only while membership continues.
- Remember topic choices as design suggested. Keep a backing account, omit individual manager latency displays and impose no additional writer cap, including for the 140-member pilot. Exclude chat, custom writer roles and changes to impersonation or anonymous mode.
- Delivery depends on existing account, group, posting, review, notification and session behavior and coordinated DiscourseHub support. Beta targets Ridgeline Games, Kestrel Robotics, Northfield Credit Union and Larkspur Language Academy on 2027-02-22, with general availability targeted for 2027-04-05.
- Comparable half-year ticket counts avoid comparing six months with the full 2026 total. Trial thresholds supplement the PRD's survey and ticket targets.
