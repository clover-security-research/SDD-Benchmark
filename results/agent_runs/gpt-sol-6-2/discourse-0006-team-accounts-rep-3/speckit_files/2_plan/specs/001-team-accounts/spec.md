# Feature Specification: Team Accounts

**Feature Branch**: No branch created (checkout at detached HEAD)

**Created**: 2026-12-09

**Status**: Draft

**Input**: Approved Team Accounts PRD for shared posting, review, and account management.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convert an existing official account (Priority: P1)

An admin converts @Support so the team can retire its shared credentials and keep its public history.

**Why this priority** — Existing communities need continuity and individual sign-in before they can adopt delegation.

**Independent Test** — Convert a moderator account with posts and active sessions, then revert it.

**Acceptance Scenarios**

1. **Given** an existing moderator account, **when** an admin confirms conversion with an eligible group and categories, **then** its profile, posts, badges and moderator presentation are preserved, its existing sessions end, and its previous sign-in methods stop working.
2. **Given** a converted account, **when** an admin reverts it with a replacement email, **then** delegation ends and the account can regain normal sign-in through a password reset sent to that email.

### User Story 2 - Publish and maintain team posts (Priority: P1)

A writer creates topics, replies, and updates the team's existing answers while signed in as themselves.

**Why this priority** — Teams need a consistent public identity without sharing credentials.

**Independent Test** — Use a writer's personal account to create a topic and reply as the team and edit an older team post.

**Acceptance Scenarios**

1. **Given** a writer in an eligible category and a topic both accounts can access and reply to, **when** the writer selects the team and submits a reply, **then** readers see the team's avatar and authorship and the team receives the post credit.
2. **Given** an editable team post moved out of its original category, **when** an authorized writer opens the edit composer and saves, **then** the edit uses the team identity and retains the original author attribution.
3. **Given** a writer loses membership while the composer is open, **when** they try to submit as the team, **then** the submission is denied and the next page load omits the team options.

### User Story 3 - Review team submissions (Priority: P1)

A manager enables review so that writer submissions reach the community only after approval.

**Why this priority** — Regulated teams need control over what is published under their name.

**Independent Test** — Enable review and submit a writer topic, a writer reply, a manager reply, and an edit.

**Acceptance Scenarios**

1. **Given** review is enabled, **when** a writer submits a new topic or reply, **then** eligible managers and staff can review it and readers cannot see it until approval.
2. **Given** a pending submission, **when** an authorized reviewer approves or rejects it, **then** approval publishes it once as the team at approval time with the original writer recorded, and rejection leaves it unpublished.
3. **Given** review is enabled, **when** a manager submits a new post or an authorized teammate updates a published post, **then** team review adds no queue entry and normal site rules still apply.

### User Story 4 - Manage the team's inbox and preferences (Priority: P2)

A manager switches into the team on web or DiscourseHub, handles team work, and returns to their own account.

**Why this priority** — Managers need a shared inbox and notification preferences during a shift.

**Independent Test** — Switch on each supported client, reply to a team message, change a preference and switch back.

**Acceptance Scenarios**

1. **Given** a current manager, **when** they switch, **then** the site shows the active team and a switch-back action on every page, and team inbox and preference changes apply to the team.
2. **Given** a writer or former manager, **when** they attempt to switch or continue an existing switched session, **then** manager access is denied, including access through a previously connected device.

### User Story 5 - Staff the team and follow its activity (Priority: P2)

A manager staffs the team through the group, and teammates use shared notifications and recent posts to coordinate.

**Why this priority** — Teams need to run daily operations without an admin changing a second roster.

**Independent Test** — Add a member through an existing group membership flow, then check team notifications and compare the Team tab as a manager, writer and visitor.

**Acceptance Scenarios**

1. **Given** a group with automatic email-domain membership, **when** a matching user joins, **then** the existing group flow grants writer access and the team presents the new roster.
2. **Given** a team receives a public reply notification, **when** one writer marks it read, **then** teammates see the updated shared unread state and their personal notifications retain their own state.
3. **Given** a public group and a team post, **when** an authorized manager and an ordinary visitor view the post and recent activity, **then** the manager sees the writer identity and the visitor sees only the team identity.

### Edge Cases

- Duplicate account or group links, invalid categories and conversion above the site cap fail without partial changes.
- If no group incoming email exists, conversion uses a non-deliverable address and team notification emails are suppressed.
- An ownership downgrade preserves writer access if membership remains, while ending switched sessions and mobile team access. Removing membership ends both roles.
- If a team has no managers, staff can resolve pending submissions within their review authority and group ownership can be restored through existing group administration.
- If posting becomes unavailable before approval, approval fails without publishing. Repeated approval cannot create duplicate posts.
- Legacy posts without recorded authorship display the team alone. Reversion preserves existing attribution for authorized historical viewing and closes pending team submissions without publishing.
- A writer who can see a topic but hits a team rate limit or an applicable slow-mode restriction receives the normal restriction. Edit limits, grace periods and locks still apply.
- Deleting a configured category removes it from the picker scope. No remaining categories means no team author choice for new posts.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Site admins MUST be able to convert an existing account from its admin user page, selecting an existing group or creating one with a suggested name, and selecting team categories. Each active team MUST link exactly one account to one group, with neither reused by another active team.
- **FR-002** — Conversion MUST preserve the account ID, username, name, avatar, title, flair, badges, trust level, staff status, group memberships and existing content. It MUST preserve the linked group's visibility, roster visibility and membership settings.
- **FR-003** — Conversion MUST remove passwords and second factors, replace the account email with the group's incoming address or a non-deliverable placeholder, end sessions and invalidate existing sign-in credentials. Direct sign-in by password, email link, social login or DiscourseConnect MUST be blocked while converted.
- **FR-004** — Only admins may revert. Reversion MUST end delegated access and restore a normal account with a new email and no password until reset.
- **FR-005** — Current group owners MUST act as managers, and current non-owner members as writers. Existing group management, membership requests, free join or leave, email-domain enrollment and rules for appointing owners MUST continue to apply. Every delegated action MUST use current membership, and role options MUST reflect changes on the next page load.
- **FR-006** — Writers and managers MUST be offered their eligible teams when creating a topic or replying in a configured category. The composer MUST offer the personal identity and display the selected team's avatar. New team submissions MUST obey category scope across all submission channels.
- **FR-007** — Published team posts MUST use the team's public identity, staff presentation where applicable, post counts, outgoing notifications, rate limits and slow-mode state. The operation MUST satisfy the team's normal permissions and the actor's own access and applicable action permissions.
- **FR-008** — Writers and managers MUST be able to load and edit team-authored posts, including older posts in recategorized topics, when the actor can view the content and the team can edit it. Team membership supplies permission to edit on the team’s behalf as its author. Team edit time limits, grace periods and post locks MUST apply. The edit MUST preserve the team's public authorship and record the actual editor when a revision is created.
- **FR-009** — The group Team tab MUST show the roster, team categories, review setting and recent team posts within the viewer's access. Team managers and site staff MUST be able to update categories and review settings. Staff access follows existing administrative permissions.
- **FR-010** — Review MUST default to off. When enabled, new topics and replies by writers MUST be held for managers and authorized staff to approve or reject. Manager submissions and edits to published posts MUST follow normal site handling without extra team review. Approval MUST publish once at approval time under the team's identity and preserve the original writer.
- **FR-011** — Current managers MUST be able to switch from their own account via the user menu on web and DiscourseHub and return to their own account. Switched access MUST use normal session lifetime and remember-me behavior, show the active identity and a switch-back action, and identify the manager in the team's session history.
- **FR-012** — Switched managers MUST be able to read and answer team personal messages, change team avatar and notification preferences, and connect DiscourseHub to receive team notifications. Switched access MUST preserve the link to the initiating manager and obey delegated permissions and revocation on all clients.
- **FR-013** — The personal notification menu MUST offer a Team tab to writers and managers and combine eligible team unread counts with personal counts. Visible team notifications MUST carry their usual title and excerpt. Read state MUST be shared for the team. Private message notifications and excerpts MUST be restricted to managers with inbox access. Team notification email MUST go to the configured group incoming address.
- **FR-014** — Every new team post MUST record its individual author, including posts written while switched. The post byline and Team tab MUST show that identity only to current team managers and authorized staff who can view the post and group roster. The same restrictions MUST apply to revision attribution and attribution shared through integrations.
- **FR-015** — Authorized integrations MUST support team administration, team settings, and delegated post creation, retrieval for editing, and editing with equivalent actor checks. Post-created and post-edited integrations MUST disclose attribution only with explicit authorization for that information and access to the underlying content.
- **FR-016** — Admins MUST control site availability and a maximum team count, defaulting to 10. The feature MUST default off during the design-partner beta and on at general availability. Disabling it MUST suspend delegation while keeping converted accounts protected against direct sign-in.
- **FR-017** — Staff history MUST record conversion, reversion and review-setting changes. Team staffing changes MUST remain available in group history. Reporting MUST capture weekly team posts, distribution by distinct writer count, share of teams with review enabled, and median approval time.

### Key Entities *(include if feature involves data)*

- **Team account** — Existing account with its linked group, posting categories, review setting and conversion history.
- **Team group** — Existing roster and group settings. Membership and ownership determine writer and manager access.
- **Team post and revision attribution** — The team owns public authorship. The individual author and revision editors are recorded for authorized viewing.
- **Review submission** — Pending writer content associated with a team and its original writer, with a review outcome and approval time where applicable.
- **Switched access** — A web or mobile team session tied to its initiating manager.
- **Shared notification** — Team activity with team-wide read state and visibility governed by access to its underlying content.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By 2027-07-01, at least 60% of surveyed beta sites report that they stopped sharing an official account password.
- **SC-002** — Shared-account support tickets fall by at least 50% by 2027-07-01, comparing the post-GA weekly average with the 2026 weekly average.
- **SC-003** — At least 90% of design-partner participants complete their assigned core task on the first attempt without assistance in launch usability testing, covering writer posting, manager approval and manager switching.
- **SC-004** — In acceptance testing, every queued writer submission stays hidden until approval and every approved submission appears once under the team identity with its individual author visible only to eligible viewers.
- **SC-005** — A 140-member team can use its existing group roster for delegation without a separate enrollment step.

## Assumptions

- Group-backed accounts, web and DiscourseHub switching, and team notifications are in scope. Group-only authorship, chat, per-writer permission settings and changes to anonymous mode or impersonation are outside this release.
- For conflicting PRD provisions, use group membership to establish eligibility and require the individual to have independent content access and permission to create topics or replies as applicable, alongside the team’s normal permissions. Staff branding survives conversion. Delegation does not convey staff privileges, permit private content access through the composer, or allow changes to credentials, group ownership or other security-sensitive controls through a switched account. Team inbox access is an explicit manager capability. Converted accounts cannot retain site administrator status and are ineligible for conversion while they are site administrators.
- Configured categories govern new posts across channels. Editing older team content remains possible after recategorization subject to permissions. Removing an owner who remains a member downgrades them to writer.
- Attribution follows the privacy goal as well as existing roster and content visibility. A public roster alone grants no attribution access. Team notification visibility follows underlying content access, with private inbox activity reserved for managers.
- The specific review rules govern the initial release. Managers may publish directly and edits follow existing rules. Pending items remain subject to review after a setting change. A departed writer's pending item can still be approved if its destination and publication remain eligible.
- Within a topic, remember the last eligible author selection per person and fall back to the personal identity when it becomes unavailable. Start new topics with the personal identity. Defer per-manager approval latency reporting and any future reconsideration of group-only authorship. Apply no additional writer cap.
- Reversion retains historical attribution under the former group's current visibility rules for authorized managers and staff. If that group is unavailable, restrict history to authorized staff.
- Beta begins 2027-02-22 with Ridgeline Games, Kestrel Robotics, Northfield Credit Union and Larkspur Language Academy. General availability targets 2027-04-05 in Discourse 2027.4. The mobile partner release and existing group, review, notification and session capabilities are dependencies.
