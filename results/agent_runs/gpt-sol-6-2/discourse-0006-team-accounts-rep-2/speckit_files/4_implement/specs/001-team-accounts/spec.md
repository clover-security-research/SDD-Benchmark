# Feature Specification: Team Accounts

**Feature Branch** — Current checkout (detached HEAD)

**Created** — 2026-12-09

**Status** — Draft

**Input** — Approved Team Accounts PRD covering shared posting, editing, review, messaging, notifications, and attribution.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convert an existing account (Priority: P1)

A site admin converts an established support account so the team can keep its public identity and stop sharing credentials.

**Why this priority** — Conversion is the starting point for every existing shared account.

**Independent Test** — Convert an active account, compare its profile and history, verify direct sign-in is disabled, then revert it and complete a password reset.

**Acceptance Scenarios**

1. **Given** an existing moderator account and an eligible group, **when** an admin confirms conversion and selects team categories, **then** the same account retains its history, public identity, and staff presentation, and its previous credentials and sessions cease to work.
2. **Given** an active team, **when** an admin reverts it and supplies a new email address, **then** delegated access ends and the account can be recovered through a password reset at that address.

### User Story 2 - Publish and maintain team posts (Priority: P1)

A writer uses their personal login to answer as the team and update answers written by teammates.

**Why this priority** — Shared authorship lets the team maintain one public posting history.

**Independent Test** — With an existing team and two writers, create a topic and reply as the team, edit each as the other writer, and compare the public and manager views.

**Acceptance Scenarios**

1. **Given** a writer in an eligible team category, **when** they select the team and submit a topic or reply, **then** the composer shows the team avatar and the published post counts toward the team's history with the team as public author.
2. **Given** a published team post, **when** an authorized teammate edits it within the team's normal edit rules, **then** the team remains the public author and authorized viewers can identify the original writer and the editor of any separately recorded revision.
3. **Given** a user leaves the group, **when** they submit from a composer opened before removal, **then** the operation is denied and the next page load omits the former team options.

### User Story 3 - Review outgoing team content (Priority: P2)

A manager reviews writer submissions before they appear under the team name.

**Why this priority** — Teams with approval requirements need a clear publishing workflow.

**Independent Test** — Enable review, submit a topic and reply as a writer, approve one as a manager, and reject the other.

**Acceptance Scenarios**

1. **Given** review is enabled, **when** a writer submits, **then** only the team's managers and authorized staff can access the queued item for review and the submission remains unpublished.
2. **Given** a pending submission, **when** an authorized reviewer approves it, **then** it appears once under the team name with the writer attributed internally and the approval time as its publication time. Rejection leaves it unpublished.
3. **Given** review is enabled, **when** a manager posts or a teammate edits an existing team post, **then** the team review setting adds no queue step.

### User Story 4 - Work the team inbox and manage the roster (Priority: P2)

A manager switches into the team to handle messages and preferences, and uses the group page to run the roster.

**Why this priority** — Daily account operations and staffing can continue without an admin.

**Independent Test** — As a manager, switch on web and DiscourseHub, answer a team message, change a preference, return to the personal account, and update group membership.

**Acceptance Scenarios**

1. **Given** a manager signed in personally, **when** they switch, **then** the active identity is the team, the interface identifies that identity and offers Switch back, and returning restores the original personal identity.
2. **Given** a manager loses ownership while switched but remains a group member, **when** they next access the team, **then** switched access ends and writer capabilities remain available from their personal account.
3. **Given** a group has an existing automatic membership rule, **when** a qualifying user joins through that rule, **then** the user receives writer capabilities through the same group membership.

### User Story 5 - Follow team activity (Priority: P3)

A teammate follows notifications from their personal menu and authorized viewers check who's handling recent posts.

**Why this priority** — Shared visibility helps the team coordinate ongoing work.

**Independent Test** — Create a team mention and a team post, compare writer, manager, staff, and public views, and mark the notification read from two member accounts.

**Acceptance Scenarios**

1. **Given** an eligible team notification, **when** a member marks it read, **then** the team's unread count updates for other members and personal read state is preserved.
2. **Given** a recent team post, **when** an authorized manager or staff member opens the post or Team tab, **then** they see writer attribution. The public post, revision history, and external delivery omit attribution for unauthorized recipients.

### Edge Cases

- Conversion fails without changing the account if the group is already linked, the site cap is reached, or the target is ineligible.
- A remembered composer choice is discarded when the team is unavailable or posting access changes. The user must select an available identity before resubmitting.
- A team post moved outside the configured categories remains editable by authorized teammates with access to its destination, subject to the team's edit rules.
- Removing group membership ends all delegated access. Removing ownership ends manager access even if the person remains a writer. An already queued submission remains available for review.
- Approval checks current team access to the destination. Repeated approval cannot publish duplicates. Turning review off leaves existing submissions pending.
- Reverting an account or disabling the feature ends active delegated access and prevents pending team submissions from publishing while the team is unavailable.
- With multiple teams, a user can select among eligible teams in the composer, switch menu, and Team notification tab. A missing group email uses a no-reply address and disables team notification email delivery.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Site admins MUST be able to convert an eligible existing account from its admin user page, choose an existing group or create a prefilled group such as `support-team`, and select team categories. Each team must have exactly one group and each group may back at most one team. Conversion must preserve account ID, username, name, avatar, title, flair, badges, trust level, group memberships, staff status and presentation, and content history.
- **FR-002** — Conversion MUST clear the password and second factors, invalidate existing sessions and personal sign-in credentials, and replace the email with the group incoming address or a no-reply placeholder. Direct password, email-link, social, and DiscourseConnect sign-ins must be disabled for the team. Admin-only reversion must end delegated access and restore a normal account without a password, with recovery through a reset sent to a new email address.
- **FR-003** — Group members MUST be writers and group owners MUST be managers. Managers inherit writer capabilities. Existing group permissions and workflows for assigning owners, managing membership, membership requests, free join/leave, and automatic email-domain membership must remain available. Delegated actions must reflect current membership and ownership, with unavailable actions absent at the next page load.
- **FR-004** — Writers and managers MUST be able to select Me or an eligible team when creating a topic or reply in a configured category, see the selected avatar, and publish under the selected identity. A team submission must use the team's authorship, counters, sender identity, posting permissions, rate limits, and slow-mode rules. Team posting must also respect the person's access to the destination and the configured category scope.
- **FR-005** — Writers and managers MUST be able to open the current editable text of and edit any post authored by their team, including older posts and posts moved between categories, provided they can access it and the team can edit it under applicable time limits, locks, and grace periods. Grace-period edits follow ordinary revision behavior.
- **FR-006** — Managers and authorized staff MUST be able to change team categories and review settings. Review defaults off. When enabled, new writer topics and replies enter the review queue for the team's managers and authorized staff. Managers' new posts and edits to published posts follow ordinary publishing rules without an extra team review step. Rejected submissions remain unpublished and approved submissions publish as the team at approval time.
- **FR-007** — Managers MUST be able to switch from the user menu on web and in DiscourseHub, manage the team's personal messages, avatar, preferences and notifications, receive team notifications on their phone, and switch back to their own account. The switched identity and return action must be present throughout the switched experience. Session lifetime, remember-me behavior, and team session listings must follow normal site behavior, with the originating manager identified in the team's session listing. Team switching must preserve the manager's own authorization for administrative and moderation actions.
- **FR-008** — Writers and managers MUST see a Team notification tab while signed in personally. Eligible notifications must use the usual title and excerpt and contribute to the combined unread badge. Shared read state must update for all eligible viewers. Notifications that expose private messages or other restricted content must follow the viewer's access to that content. Team notification emails must go to the group's incoming address if configured.
- **FR-009** — The system MUST retain the original writer for each new team post, including approved submissions and posts created while switched. Recorded revisions must identify their actual editor internally. Managers and authorized staff must be able to view attribution on posts and in recent team activity, subject to content access. Unauthorized viewers must receive only the public team identity across post views, revisions, and integrations. Historical posts with unknown writers must retain their team author with no inferred attribution.
- **FR-010** — The team group's Team tab MUST list writers, managers, configured categories, the review setting, and recent team posts. Roster visibility follows existing group member-list rules, recent posts follow content visibility, and writer attribution follows FR-009.
- **FR-011** — Authorized integrations MUST support team create, edit and editing-text retrieval, admin conversion and reversion, and team configuration under the same applicable access rules as interactive use. Existing post-created and post-edited deliveries must expose attribution only to recipients authorized for that attribution and content.
- **FR-012** — Site admins MUST be able to enable or disable Team Accounts and configure the maximum number of teams. The default is off during the design-partner beta and on at general availability, and the default maximum is 10 teams per site.
- **FR-013** — Staff MUST be able to audit conversion, reversion, and changes to the review setting. Existing group logs must continue recording membership and ownership changes. Product reporting must cover weekly team posts, distribution of teams' posting activity by distinct writer count, percentage of teams with review enabled, and median time from submission to approval.
- **FR-014** — Personal posting MUST continue to use each person's own identity, trust level, badges and permissions.

### Key Entities

- **Team account** — An existing user identity linked to one team group, with eligible posting categories, a review preference, and a conversion record.
- **Team group** — The existing roster and ownership relationship that determines writer and manager roles.
- **Team post and revision** — Content publicly authored by the team with restricted attribution to the original writer and actual editor.
- **Review submission** — A proposed topic or reply carrying the team identity, submitting writer, review decision, and publication time if approved.
- **Switched session** — A team session linked to the manager who started it and their return identity.
- **Team notification** — A team activity item with shared read state and access-dependent visibility.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By 2027-07-01, at least 60% of beta sites report that they stopped sharing an account password.
- **SC-002** — Shared-account support ticket volume falls by at least 50% against the comparable 2026 period, measured through 2027-07-01.
- **SC-003** — In release acceptance, 100% of tested converted accounts retain their expected identity and history, and none can sign in through their former credentials or sessions.
- **SC-004** — In release acceptance, zero new writer submissions on review-enabled teams appear publicly before approval, and every approved submission publishes exactly once.
- **SC-005** — At least 90% of design-partner participants complete their first assigned core task without assistance. Tasks include publishing as the team, reviewing a submission, and switching to handle a message.
- **SC-006** — A 140-member team can use existing roster workflows and authorized team actions without a feature-specific writer cap.

## Assumptions

- The picker remembers the last successful author choice for the same person and topic while it remains eligible. A new topic starts with Me. An unavailable choice requires a fresh selection.
- Group-only authorship, chat, per-writer permissions, and per-manager approval latency are out of scope. Group-only authorship can be reconsidered after general availability. Admin impersonation and anonymous mode are outside this feature's scope.
- The specific review rules govern the broad approval goal. Writer topics and replies require review when enabled. Manager submissions, including while switched, and edits to published posts follow the PRD's exceptions.
- The PRD gives conflicting instructions on attribution. The privacy goal and community persona govern writer and editor attribution, which is limited to current team managers and authorized staff. Ordinary roster visibility still follows existing group settings.
- Group membership grants scoped team authorship. Team categories constrain new posts, while edits can follow older team posts across categories. An actor needs access to the destination or post, and a manager's personal privileges govern privileged staff operations during a switch. Accounts with site-admin privileges are ineligible for conversion. Retained moderator badges and staff presentation serve the public identity.
- Notification access follows underlying content access. A writer can follow team activity but receives no private inbox or staff excerpts through the Team tab unless independently authorized to see that content.
- Loss of ownership demotes a manager who retains membership. Authorization is checked when performing actions, including through existing browser and mobile sessions. Pending items can be reviewed after their writer leaves, with original attribution retained.
- The recent activity view shows up to 20 accessible published team posts, newest first. The ticket comparison uses January 1 through July 1 in each year. The first-attempt completion target is a proposed beta validation threshold.
- Rollout targets the four named design partners on 2027-02-22, with general availability targeted for Discourse 2027.4 on 2027-04-05. DiscourseHub switching and phone notifications depend on a corresponding app release.

### Release measurement inputs

- SC-001 uses the design-partner survey response for each participating site, including whether it stopped sharing an account password. Results are pending beta participation.
- SC-002 compares shared-account support tickets from January 1 through July 1 in 2026 and 2027 using the same classification. Results are pending the comparison window.
- SC-005 records the assigned core task and whether the participant completed their first attempt without assistance. Results are pending design-partner sessions.
