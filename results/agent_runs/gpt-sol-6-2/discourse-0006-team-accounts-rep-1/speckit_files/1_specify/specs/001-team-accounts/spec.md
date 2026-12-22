# Feature Specification: Team Accounts

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved Team Accounts PRD for shared posting, review, inbox management, and attribution.

## User Scenarios & Testing

### User Story 1 - Convert an established account (Priority: P1)

An admin converts an existing official account and links it to an existing or newly created group.

**Why this priority**: The community keeps its official identity and history while retiring shared credentials.

**Independent Test**: Convert an existing moderator account with posts, credentials, and active sessions, then revert it.

**Acceptance Scenarios**:

1. **Given** an admin and an eligible account, **when** the admin confirms conversion with a group and categories, **then** the same profile and history remain, existing sessions end, and direct sign-in fails.
2. **Given** a team account, **when** an admin reverts it and sends a reset to a new address, **then** delegated access ends and the recipient can establish a new password through the reset.

### User Story 2 - Publish and maintain team posts (Priority: P1)

A writer uses their own login to create topics, reply, and maintain shared answers under the team's name.

**Why this priority**: This replaces the most common use of a shared password.

**Independent Test**: Use a writer and a team moderator with different posting permissions, including a closed topic in a team category.

**Acceptance Scenarios**:

1. **Given** a writer who can see a closed topic in a team category, **when** they choose the team and reply, **then** the reply publishes under the team if the team can reply and its posting limits allow it.
2. **Given** an older team post moved to another category, **when** a writer who can see it opens and saves an edit, **then** the team remains the public author and the team's ordinary editing rules apply.

### User Story 3 - Approve new team content (Priority: P1)

A manager enables review and approves or rejects submissions from writers.

**Why this priority**: Teams with publishing controls need a reliable approval gate for new topics and replies.

**Independent Test**: Submit a topic and reply as a writer, reject one, approve the other, and publish directly as a manager.

**Acceptance Scenarios**:

1. **Given** review is enabled, **when** a writer submits a topic or reply, **then** it is visible in review only to authorized reviewers and creates no public post or publication notification.
2. **Given** a pending item, **when** an authorized reviewer approves it, **then** it publishes once as the team at approval time and retains the original writer's attribution. Rejection leaves it unpublished.

### User Story 4 - Work the team inbox (Priority: P2)

A manager switches into the team on web or DiscourseHub and returns to their personal account when finished.

**Why this priority**: Teams can manage private conversations and preferences without sharing credentials.

**Independent Test**: Switch as a manager, reply to a team message, change a preference, verify mobile push, and switch back.

**Acceptance Scenarios**:

1. **Given** a manager eligible to switch, **when** they switch, **then** the interface identifies the active team and offers a return to their own account while team inbox and permitted preferences are accessible.
2. **Given** a writer or a former manager, **when** they attempt to switch or reuse revoked switched access, **then** access is denied.

### User Story 5 - Staff a team and coordinate its work (Priority: P2)

Group owners manage staffing through the group page. Delegates track shared notifications, while authorized viewers can identify who wrote team posts.

**Why this priority**: Teams can run day to day without admin intervention or exposing internal activity to readers.

**Independent Test**: Add a writer through an existing membership rule and compare the Team tab, notifications, and post attribution as a writer, manager, staff member, and outsider.

**Acceptance Scenarios**:

1. **Given** an eligible user joins through an existing group rule, **when** they load the site, **then** their writer options are available. Once removed, subsequent delegated actions fail and the next page load omits the options.
2. **Given** two delegates can see the same team notification, **when** one marks it read, **then** it is read for both and the combined unread count reflects that change.
3. **Given** a team post and a publicly visible group roster, **when** an outsider views the post or group, **then** the team is the public author and the individual's attribution stays private.

### Cross-cutting Acceptance Scenarios

1. **Given** an eligible team and a caller using a supported integration, **when** the caller performs a team operation, **then** the same role, category, visibility, and review checks apply as in the UI. Event subscribers without attribution access receive no individual writer details.
2. **Given** a new site using the beta or GA defaults, **when** an admin opens feature settings, **then** the toggle reflects the release default, can be changed, and the default cap is ten teams.
3. **Given** a team with a configured incoming address and delegates with different permissions, **when** it receives a public reply and a personal message, **then** eligible delegates see the public reply notification, only managers can access the private notification in the team context, and team notification mail uses the group address.
4. **Given** a team is converted, staffed, used to publish and review posts, and reverted, **when** authorized operators inspect logs and reporting, **then** they can find the configuration and staffing actions and verify the four product measures against those activities.

### Edge Cases

- A failed conversion leaves the original account usable. Duplicate account or group links and conversions above the site limit are rejected before credentials are changed.
- Ownership removal ends manager access immediately. A remaining member retains writer access. A disabled or reverted team loses delegated access, including on mobile.
- Stale composer selections, group removals, and permission changes are checked again on submission. A rejected team action never silently publishes under the person's identity.
- A category change can remove the picker without preventing otherwise eligible edits to older team posts. Deleted or inaccessible content cannot be published or edited through a stale reference.
- Concurrent reviewers cannot publish the same submission twice. Disabling review does not release pending submissions automatically.
- Personal-message content and metadata stay out of writer notifications. Notifications and attribution respect their audience on refresh, direct access, and integration delivery.

## Requirements

### Functional Requirements

- **FR-001** — The admin user page MUST support conversion with a choice of an existing group or a new group prefilled from the account name, plus team categories. Each converted account MUST have exactly one backing group, and each group MUST back at most one team. The site limit defaults to 10.
- **FR-002** — Conversion MUST retain the account ID, username, display name, avatar, title, flair, badges, trust level, group memberships, staff status, and history. Existing staff presentation MUST carry over to team posts.
- **FR-003** — Conversion MUST remove the password and second factors, revoke existing signed-in access, and set the account email to the group's incoming address when available or a no-reply placeholder. Direct sign-in MUST be blocked, including password, email link, social login, and DiscourseConnect.
- **FR-004** — Only admins MAY revert a team. Reversion MUST end delegation, preserve published history, and restore a normal account without a password so the admin can send a reset to a new address.
- **FR-005** — Current group members MUST be writers and owners MUST be managers with writer capabilities. Group visibility and all existing membership behavior MUST carry over, including manual additions, requests, free join and leave, and automatic domain membership. Existing rules for appointing owners MUST apply.
- **FR-006** — The composer MUST offer Me and eligible teams, with the chosen team's avatar, for new topics and replies in configured categories. Team posting MUST require current delegation, personal visibility of the destination, and the team's permission to create the topic or reply. Team posting MUST use the team's rate limits and slow mode, count toward the team's totals, and send publication notifications from the team.
- **FR-007** — Writers and managers MUST be able to load and edit team-authored posts they can personally see, including after recategorization, subject to the team's edit limits, grace period and locks. Public authorship remains with the team. Published edits take effect immediately and ordinary grace-period edits can be folded into the post.
- **FR-008** — The Team tab MUST show the roster, configured categories, review setting, and recent team posts subject to the viewer's visibility. Managers and staff MUST be able to change categories and review settings there. Review defaults to off.
- **FR-009** — With review enabled, a writer's new team topics and replies MUST queue for managers and staff, including submissions through supported integrations. Managers publish directly subject to ordinary site moderation. Approval publishes once as the team at approval time and preserves writer attribution. Rejection creates no public post.
- **FR-010** — Managers MUST be able to switch from the user menu on web and DiscourseHub and switch back. The switched interface MUST show the active team and return action throughout. Switched sessions MUST follow ordinary session lifetime and remember-me behavior, and the team's session history MUST identify the initiating manager.
- **FR-011** — While switched, managers MUST be able to read and reply to team personal messages, change the team's avatar and ordinary preferences, and receive team notifications on a connected DiscourseHub device. Privileged actions require corresponding authority on the manager's personal account. Team delegation MUST NOT grant access to the manager's personal account or allow changes that restore direct team sign-in.
- **FR-012** — Writers and managers MUST see permitted team notifications in a Team tab in their personal notification menu with usual titles and excerpts. Read state MUST be shared and the menu badge MUST combine personal and accessible team unread counts. Team notification email MUST go to the configured group incoming address when available.
- **FR-013** — Each new team post MUST record its actual writer and publicly display the team as author. The byline and recent-post attribution MUST be available to current team members and staff who can see the post and the group roster. Team edit history MUST record the actual editor when a revision is created and apply the same attribution visibility rules.
- **FR-014** — Supported integrations MUST offer equivalent authorized conversion, reversion, team settings, and team post creation, reading for editing, and updating. Post creation and edit event deliveries MUST expose writer attribution only to authorized recipients with explicit attribution access. Integration access MUST follow the same role, content visibility, review, and revocation rules as interactive access.
- **FR-015** — The admin-editable feature toggle MUST default to off for the design-partner beta starting February 22, 2027 and on for general availability on April 5, 2027. The beta cohort comprises Ridgeline Games, Kestrel Robotics, Northfield Credit Union, and Larkspur Language Academy.
- **FR-016** — The staff action log MUST record conversion, reversion, and review-setting changes. Group staffing changes MUST remain in the existing group action history. Product reporting MUST track weekly team posts, the distribution of team posting by distinct writer count, the share of teams with review enabled, and median approval time.
- **FR-017** — Delegated access MUST be checked against current eligibility on each action. Losing access MUST invalidate affected switched and mobile access, including notification delivery, while personal actions remain governed by the person's own identity and permissions.

### Key Entities

- **Team account** — Existing user identity linked to one team group, with designated categories and an optional publishing review policy.
- **Team group** — Membership and ownership determine delegation roles and provide the team's configured incoming email.
- **Team post attribution** — The relationship between a team-authored post and its actual writer, with actual editors recorded on revisions.
- **Review submission** — Pending team topic or reply with an original writer, reviewer decision, and publication time if approved.
- **Switched session** — Team access linked to the manager who initiated it.
- **Team notification** — A notification owned by the team account with shared read state and audience restrictions.

## Success Criteria

### Measurable Outcomes

- **SC-001** — By July 1, 2027, at least 60% of beta sites surveyed report retiring a shared password for at least one account converted to a team.
- **SC-002** — By July 1, 2027, shared-account support tickets fall by 50% compared with the preceding 12 months, using equal 12-month reporting windows.
- **SC-003** — In acceptance testing, all new topics and replies submitted by writers on a review-enabled team remain unpublished until approved, and rejected submissions remain unpublished.
- **SC-004** — In design-partner testing, at least 90% of participants assigned the writer workflow can publish or submit their first team reply within two minutes without assistance.
- **SC-005** — A representative 140-member team can onboard through group membership, publish, review, and revoke access through the same workflows as a smaller team.

## Assumptions

- Personal visibility is required for delegated content access. Team permissions can allow posting where the writer can read but cannot personally post. New delegated topics and replies are limited to configured categories across interfaces. Existing team posts can be edited outside those categories subject to the same personal visibility and team edit rules. These limits resolve the conflict between category-scoped writing and unrestricted delegated requests in the PRD.
- Public roster visibility alone grants no attribution access. Staff and current team members also need access to the post and roster. Attribution created before reversion remains restricted. Posts written before conversion have no delegated writer attribution.
- The managers-only inbox boundary takes precedence over the request to show every notification to writers. Writers see only notifications for content they can personally view, excluding all team personal-message notifications. Managers access private material in the switched context. Without an incoming group address, team notification mail is suppressed.
- Group membership options remain available. Admins select and confirm the group's enrollment settings when delegating a staff identity. Switching supports routine account management, with staff and admin operations bounded by the manager's own privileges. Ownership changes take effect on subsequent actions even with an active switched session.
- Review covers new topics and replies. Immediate edits are an explicit exception per FR-14 of the PRD. Previously queued items remain pending when review is turned off. An authorized reviewer can approve an existing submission after the writer leaves, subject to current team publishing permissions. Reversion closes unpublished submissions without publishing them.
- The picker defaults to Me on first use and remembers an eligible selection for the same topic in the current browser. Lost eligibility resets it to Me. A new topic starts with Me.
- Group-as-author, chat, per-writer permissions, per-manager approval latency, and changes to impersonation or anonymous mode are outside this release. No separate writer cap is introduced.
- The feature relies on existing group membership, category access, moderation, account recovery, notification, and DiscourseHub capabilities.
- The PRD supplies the adoption and ticket targets. The 12-month ticket measurement window and first-reply usability target are specification assumptions.
