# Feature Specification: Team Accounts

**Feature Branch**: Detached checkout (feature 001-team-accounts)  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved Team Accounts PRD following the 2026-12-03 design-partner review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Retire the shared password (Priority: P1)

An administrator converts an established moderator account while preserving its public identity. The group owner then manages staffing independently.

**Why this priority**: Communities need continuity and individual sign-in from day one.

**Independent Test**: Convert a populated account with an active session, change group membership and revert it.

**Acceptance Scenarios**:

1. **Given** an existing moderator, **When** an admin confirms a group and categories in Admin > Users > Team account, **Then** old sessions end, direct sign-in fails and historical posts retain their profile and staff styling.
2. **Given** a linked group, **When** an owner adds a member and later removes them, **Then** writer choices appear and disappear on the next page load and stale submissions after removal fail.
3. **Given** a converted account, **When** an admin reverts it, **Then** delegation ends and the admin can send a reset to a new address without restoring shared credentials.

### User Story 2 - Answer as one team (Priority: P1)

A writer chooses the official identity for a topic or reply and updates a colleague’s older answer from their own login.

**Why this priority**: This is the primary daily workflow.

**Independent Test**: Use two writers, a closed announcement the team may answer and a moved FAQ.

**Acceptance Scenarios**:

1. **Given** an eligible announcement and review off, **When** a writer who cannot personally reply selects the team, **Then** the composer shows its avatar and the reply appears under the team with its staff badge.
2. **Given** a moved team FAQ, **When** another writer opens Edit, **Then** the current text loads and saving updates the team answer if team edit rules permit.
3. **Given** a reader without member-list visibility, **When** they inspect the answer and revisions, **Then** they see the official identity without personal attribution.

### User Story 3 - Review outgoing posts (Priority: P1)

A manager enables review and checks writers’ submissions before publication.

**Why this priority**: Regulated teams depend on a publication decision.

**Independent Test**: Submit a topic and reply as a writer, approve one and reject the other.

**Acceptance Scenarios**:

1. **Given** review is enabled, **When** a writer submits, **Then** they see pending status and readers see neither content nor publication notices.
2. **Given** pending items, **When** a manager approves one and staff reject another, **Then** only the approved item appears, dated at approval with its original writer credited internally.
3. **Given** review is enabled, **When** a manager posts or a writer makes a permitted edit, **Then** neither enters team review.

### User Story 4 - Work the team inbox (Priority: P1)

A manager switches identities for a shift and returns to their personal account.

**Why this priority**: Inbox work otherwise still requires shared credentials.

**Independent Test**: Repeat a message reply and preference change on web and DiscourseHub.

**Acceptance Scenarios**:

1. **Given** an owner, **When** they switch from the user menu, **Then** every page identifies the team and offers Switch back, and the session list identifies the manager.
2. **Given** a switched manager, **When** they answer a message, change the avatar and switch back, **Then** the reply and avatar belong to the team and their original personal profile returns.
3. **Given** a writer without ownership, **When** they request switching, **Then** access is denied.

### User Story 5 - Coordinate responses (Priority: P2)

Members share notification status and authorized readers identify who handled a post.

**Why this priority**: Shared status helps avoid duplicate work.

**Independent Test**: Compare two members’ menus and the group page before and after a mention.

**Acceptance Scenarios**:

1. **Given** an unread mention, **When** one writer marks it read in Team, **Then** both members see the updated team count and unchanged personal read states.
2. **Given** permission to see members and the post, **When** a viewer visits the group Team tab, **Then** the recent post credits the same writer shown beneath it.

### Edge Cases

- Concurrent conversions competing for one group or the last slot yield one success. Failed conversions leave credentials and sessions intact.
- A stale author choice requires reselection if eligibility changes. Never silently publish under another identity.
- A repeated approval cannot duplicate publication. If the team loses posting permission, approval fails without publishing.
- Removing ownership while retaining membership ends switching and manager actions immediately. The former owner retains writer rights only.
- Historical posts without individual attribution remain editable without inventing a writer.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Admins can enable Team Accounts and set the site maximum (default 10). Default enablement is off for beta on 2027-02-22 and on at general availability on 2027-04-05, preserving explicit choices.
- **FR-02** Only admins can convert or revert. Conversion requires confirmation, selected categories and exactly one unlinked group, existing or newly created with a suggested name such as support-team for @Support. Enforce one team per group and the site maximum.
- **FR-03** Preserve account identifier, username, name, avatar, title, flair, badges, trust level, memberships, staff status, post history and counts. Remove passwords and second factors, end existing sessions and replace email with group incoming mail or a no-reply placeholder.
- **FR-04** Block direct access including password, reset, email link, social sign-in, DiscourseConnect and pre-conversion credentials. Team access requires an individually authenticated delegate using their own required factors. Reversion unlinks the group and leaves a normal passwordless account pending reset at a new address.
- **FR-05** Derive writers from current group members and managers from owners, who also have writer rights. Preserve visibility, member-list rules, membership requests, free joining and leaving, domain enrollment and existing member and owner management permissions. Show admins who can join and the account’s privileges before confirmation.
- **FR-06** Check current authority for every action across web, mobile and integrations. Withdraw lost options by next load and end switched and mobile team access on loss of ownership. Staff status alone grants no delegation.
- **FR-07** Managers and staff can change categories and review on the group Team tab. Show roles, categories, review state and recent attributed posts to member-list viewers, respecting each post’s visibility.
- **FR-08** Offer Me and all eligible teams for new topics and replies only in configured categories. Show the selected avatar. Personal activity retains personal permissions, identity and limits.
- **FR-09** Apply team posting permissions, rate limits and slow mode across delegates, including where personal posting is restricted. Credit counts, authorship and outgoing notifications to the team.
- **FR-10** Offer Edit on all team posts to delegates, including older and moved posts. Load current source for eligible edits and enforce team time limits, locks and grace periods. Delegated editing grants no access to unrelated content or inboxes.
- **FR-11** Review defaults off. When enabled, queue every writer topic and reply for that team’s managers and staff to approve or reject. Publish approved text once as the team at approval time. Rejections remain unpublished. Managers publish directly.
- **FR-12** Publish permitted edits immediately regardless of review. Fold qualifying minor edits within the grace period into the current revision.
- **FR-13** Only managers can switch on web and DiscourseHub. Provide continuous identity and return controls, identify the originating manager in Sessions and honor normal session age, renewal and remember-me choices.
- **FR-14** While switched, managers have the account’s full capabilities including personal messages, preferences, avatar, notification settings and connecting DiscourseHub for phone alerts. Direct sign-in remains disabled.
- **FR-15** In personal notification menus show members a Team tab with every team notification’s usual title and excerpt. Combine personal and team unread counts. Read status is shared per team. Send team notification emails only to configured group incoming mail.
- **FR-16** Record the actual writer of every new team post, including switched and reviewed posts. Preserve original credit through edits and record the individual editor on each new revision. Show “written by @username” with avatar only to viewers permitted to see group members and the content. Apply equivalent protection to history and recent activity.
- **FR-17** Support delegated creation, edit and source retrieval for signed-in users and authorized integrations, administrative conversion and reversion, and authorized team settings changes. Include attribution in post creation and edit event deliveries only with matching scope and visibility.
- **FR-18** Staff history records conversion, reversion and review changes with actor, team and time. Group history records member and owner additions and removals.
- **FR-19** Report weekly team publication counts, share of posts grouped by distinct writers per team that week, percentage of teams requiring review and median submission-to-approval time.

### Key Entities

- **Team account** — existing identity linked to one group, selected categories, review choice and conversion history.
- **Team group** — sole staffing record, with owners, members, visibility and optional incoming address.
- **Team contribution** — team content with original writer, revision editors and, when reviewed, submission time, decision and reviewer.
- **Switched session** — team access tied to an individual manager and device.
- **Team notification** — an account alert with shared read status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** By 2027-07-01 at least 60% of beta sites confirm by survey that they stopped sharing account passwords (at least three of four partners).
- **SC-02** By 2027-07-01 shared-account support tickets for January through June fall at least 50% against the same months of 2026.
- **SC-03** In beta exercises all four partners preserve all listed identity attributes and history while retiring direct sign-in. A 140-member group can participate without manual enrollment.
- **SC-04** In acceptance trials every reviewed writer submission stays unpublished until approval, every approved post credits the original writer correctly and no unauthorized viewer sees personal credit.
- **SC-05** At least 90% of participating writers and managers complete their respective reply and inbox exercises unaided and report confidence about which identity they used.

## Assumptions

- For new topics and replies the category boundary follows G3 and FR-8. This narrows the unrestricted submission described in PRD §7.3. Moved team posts retain edit access. Remember the last valid choice per person and topic, initially Me.
- Explicit PRD permissions govern where goals differ. Public member lists can expose writer names. Free joining or automatic enrollment grants writer rights even for staff teams. Notification previews can reveal message excerpts to writers, while opening the team inbox requires switching. Conversion must disclose these consequences.
- Review covers new writer topics and replies only. Managers count as approving their own work, staff can decide queued submissions, and even substantive edits bypass review. Pending submissions still need a decision after review is turned off.
- Disabling pauses delegation and pending publication while preserving configuration and administrative reversion. Reversion cancels pending items and ends delegated access. Lowering the cap leaves existing teams intact.
- Existing group controls, review queue, notification delivery and DiscourseHub support are dependencies. No separate writer cap, per-manager latency display, group-only authorship, chat, custom writer permissions or changes to impersonation or anonymous mode are included.
- The ticket comparison uses matching half-years to account for seasonality. The usability threshold is a proposed beta benchmark.
