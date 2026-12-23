# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved PRD for Team Accounts, allowing people to post and manage an existing community account through their own logins.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convert an existing account (Priority: P1)

A site admin converts an existing account into a team account, selects the group that determines team membership, and chooses the categories where team members may post as that account. The account keeps its identity and history, while its former sign-in credentials and sessions are removed. The group’s existing membership settings and the account’s existing community roles remain in place.

**Why this priority**: Conversion establishes the team identity and its access rules while letting a community keep the account and history it already relies on.

**Independent Test**: Convert an existing account and verify its identity, history, roles, and group memberships remain; verify its former credentials no longer sign in; verify group writers and managers receive the appropriate team actions.

**Acceptance Scenarios**:

1. **Given** an eligible existing account and an available group, **When** an admin converts the account and selects its team categories, **Then** the same account becomes the team identity and retains its username, profile, history, trust level, badges, group memberships, and staff status, including the staff badge and presentation on its posts.
2. **Given** a converted team account, **When** someone tries to sign in using its password, email sign-in, social sign-in, or the site's single sign-on, **Then** sign-in is denied.
3. **Given** a converted team account, **When** a member is added to the associated group or made an owner, **Then** they gain writer or manager access respectively; **When** their membership or ownership is removed, **Then** the corresponding team access is removed on their next page load.
4. **Given** a group already linked to a team account or a site at its configured team-account limit, **When** an admin attempts another conversion, **Then** the conversion is rejected and the existing team assignments remain unchanged.
5. **Given** a team account, **When** an admin reverts it, **Then** it becomes a normal account without a password, and the admin can send a password reset to a new email address.
6. **Given** team accounts are disabled on a site, **When** an admin attempts to convert an account, **Then** conversion is unavailable; **Given** the feature is enabled, **Then** an admin can control the site-wide maximum, which defaults to ten.
7. **Given** an admin converts or reverts an account, **When** the action completes, **Then** the staff action history records who performed the action and which account was affected.
8. **Given** a team group with membership requests, free joining or leaving, or automatic membership enabled, **When** people join or leave through those existing group options, **Then** their writer or manager access follows their resulting group membership and ownership.

---

### User Story 2 - Post and edit as the team (Priority: P1)

A writer or manager stays signed in as themselves, chooses the team identity when replying or creating a topic in a configured team category, and edits posts previously made by the team. Community readers see the team as the author; the team’s members can see the individual writer where group membership visibility permits it.

**Why this priority**: Posting as the team is the core value: people use their own accounts while the community sees a consistent, established identity.

**Independent Test**: As a group member, create a topic or reply in a team category as the team, then edit an existing team post. Verify the team owns the visible post, the writer is internally attributable, and permissions and editing rules follow the team account.

**Acceptance Scenarios**:

1. **Given** a writer or manager viewing a topic in a configured team category, **When** they open the composer, **Then** they can choose between themselves and the team identity, and selecting the team displays its identity.
2. **Given** a writer or manager composing a post as the team, **When** they submit it, **Then** it is authored by the team and uses the team account’s posting permissions and applicable posting limits.
3. **Given** the team account can post in a topic but the individual writer cannot, **When** that writer submits a post as the team, **Then** the post is evaluated using the team account’s permissions.
4. **Given** a team post, **When** any writer or manager edits it, **Then** the edit follows the team account’s normal editing eligibility and limits, regardless of who created the post.
5. **Given** a team post that has since moved out of a configured team category, **When** a writer or manager edits it as the team, **Then** they can still edit it under the team account’s normal editing rules.
6. **Given** a user who is not a writer or manager, or a writer or manager outside the configured team categories, **When** they open a composer, **Then** the team identity is not offered as a posting choice.
7. **Given** a writer or manager who has chosen an author for a topic, **When** they return to that topic’s composer, **Then** the most recently chosen author for that topic is selected.
8. **Given** a team post is created or edited, **When** its history is viewed by an eligible team member, **Then** it identifies the person who created or made each edit; the team’s visible post count and applicable posting limits reflect activity under the team identity.
9. **Given** an authorized integration acts for a writer or manager, **When** it creates or edits a post as the team, **Then** the action follows the same team role and permission rules as the corresponding web action.

---

### User Story 3 - Manage the team account and its inbox (Priority: P2)

A team manager switches into the team account to work with its personal messages, preferences, and notifications, then returns to their own account. Writers and managers can also see the team’s notifications from their own notification menu and mark them read for the team.

**Why this priority**: Managers need to handle account-level work without sharing credentials, while all team members need visibility into replies and mentions.

**Independent Test**: As a manager, switch to the team account, change an account preference, and switch back; as a writer, view a team notification and mark it read. Verify writers cannot switch and the notification read state is shared.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they choose to switch to the team account on web or in the mobile app, **Then** they are working as the team account and can see a persistent indication with a way to return to their own account.
2. **Given** a writer who is not a manager, **When** they view account-switching options, **Then** switching to the team account is unavailable.
3. **Given** a manager switched into the team account, **When** they manage its messages, preferences, avatar, or notification settings, **Then** those actions apply to the team account; **When** they switch back, **Then** they resume their own account.
4. **Given** a manager working a long shift, **When** the team account is active, **Then** its sign-in remains subject to the same session lifetime and remember-me behavior as an ordinary account.
5. **Given** a writer or manager, **When** they open their notifications, **Then** they can view the team account’s notifications and mark them read for the team; unread team notifications contribute to the menu’s unread count.
6. **Given** the team group has an incoming email address, **When** a team notification email is sent, **Then** it is delivered to that address.
7. **Given** a manager switches to the team account, **When** they view the team account’s session history, **Then** it identifies the manager who switched; the switched account otherwise follows ordinary session lifetime and remember-me behavior.

---

### User Story 4 - Review posts before they go public (Priority: P2)

A manager enables review before publish for the team. New topics and replies submitted as the team by writers wait for approval. Managers and staff can approve or reject them, and an approval publishes the post under the team identity.

**Why this priority**: Teams that speak for regulated or sensitive organizations need a clear approval step before new content is published.

**Independent Test**: Enable review, submit a new team post as a writer, then approve and reject queued posts as a manager. Verify manager-authored posts publish directly and edits to published posts are not queued.

**Acceptance Scenarios**:

1. **Given** review before publish is enabled, **When** a writer submits a new topic or reply as the team, **Then** it remains unpublished and is available for review by team managers and staff.
2. **Given** review before publish is enabled, **When** a manager creates a new topic or reply as the team, **Then** it publishes directly.
3. **Given** a queued team post, **When** a manager or staff member approves it, **Then** it is published as the team, with the approval time as its publication time; **When** they reject it, **Then** it is not published.
4. **Given** a published team post, **When** a writer or manager edits it, **Then** the edit is not sent for approval, including small edits within the site’s edit grace period.
5. **Given** a manager changes the team’s review setting, **When** the setting is saved, **Then** the team’s review behavior reflects the new setting and the change is recorded for staff review.

---

### User Story 5 - View team staffing and authorship (Priority: P3)

People who can see the team group’s members can use its Team page to understand the team’s writers, managers, categories, review setting, and recent team posts with their internal writers. Other community members see the team account as the post author without seeing private writer attribution.

**Why this priority**: Internal attribution helps teams coordinate and resolve questions about who handled a post, while preserving one public voice.

**Independent Test**: View team posts and the Team page as a group-member-list viewer and as an unrelated community member. Verify internal attribution is shown only to the former and public post authorship remains the team.

**Acceptance Scenarios**:

1. **Given** a person who can see the team group’s members, **When** they view a team post or the Team page, **Then** they can see the writer associated with that post and recent team posts list their writers.
2. **Given** a person who cannot see the team group’s members, **When** they view a team post or the Team page, **Then** they do not see writer attribution or team member information they are not otherwise allowed to view.
3. **Given** a team group page, **When** an eligible person opens its Team page, **Then** the page shows its writers and managers, configured team categories, review setting, and recent team posts.
4. **Given** a team manager or staff member, **When** they change the team categories or review setting, **Then** the saved choices govern subsequent team posts and the review-setting change is recorded in staff action history.

---

### Edge Cases

- A team account or group already linked to another team cannot be linked a second time; reaching the site’s configured team-account limit prevents additional conversions.
- When the feature is disabled, team-only actions are unavailable while converted accounts remain unable to sign in through ordinary credentials.
- A writer or manager removed from the group, or changed from owner to member, loses only the access associated with the removed role on their next page load.
- Existing group settings for visibility, membership requests, joining or leaving, and automatic membership remain unchanged during conversion and continue to determine who can join or view the group.
- The team account’s existing staff status and other permissions remain effective when someone posts as the team; a writer’s personal trust level does not replace the team account’s posting eligibility.
- A post that leaves a configured category remains editable as a team post, but the team identity is not offered for new posts outside configured categories.
- A manager’s new post publishes directly when review is enabled; a writer’s new post waits for approval. Editing a published post never enters the approval queue.
- A team notification’s read state is shared by all writers and managers; access to its contents is limited to current team members.
- When no incoming email is configured for the team group, on-site team notifications remain available but there is no team email destination; a member’s personal address is never used as a fallback.
- Reverting a team account does not grant it a password or restore its former credentials; the admin must set a new email and initiate a password reset.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Site admins MUST be able to convert an existing account into a team account and select one existing or newly created group and the categories where its members can start posts as that team.
- **FR-002**: Conversion MUST preserve the account’s identifier, username, name, avatar, title, flair, badges, trust level, staff status, group memberships, and post history.
- **FR-003**: Conversion MUST remove the account’s password and second-factor credentials, replace its email with the team group’s incoming email when available or a no-reply address otherwise, and end all existing sessions.
- **FR-004**: A team account MUST NOT sign in through password, email link, social sign-in, or the site’s single sign-on. It MUST be accessible only by authorized team actions or manager switching.
- **FR-005**: Each team account MUST be linked to exactly one team group, and each group MUST be linked to no more than one team account.
- **FR-006**: The site MUST support an administrator-controlled enablement setting, defaulting off during beta and on at general availability, and an administrator-controlled maximum number of team accounts per site, defaulting to ten.
- **FR-007**: Conversion MUST be rejected when team accounts are disabled, when the site limit has been reached, or when the selected account or group is already linked to a team account.
- **FR-008**: Reverting a team account MUST be restricted to site admins, restore it as a normal account without a password, and allow a password reset to a new email address; its existing identity and post history MUST remain intact.
- **FR-009**: Group members MUST be team writers and group owners MUST be team managers; the group MUST remain the sole source of team membership and roles.
- **FR-010**: Team membership MUST honor the group’s existing membership controls, including adding members, membership requests, free joining or leaving, and automatic membership by email domain.
- **FR-011**: Removing a person from the group MUST remove all team access, and removing their group ownership MUST remove manager-only access, effective on their next page load.
- **FR-012**: The group’s visibility, member-list visibility, join and leave behavior, membership-request behavior, and automatic membership settings MUST be preserved during conversion.
- **FR-013**: Writers and managers MUST be offered the team identity for new topics and replies only in configured team categories; the composer MUST display the team identity when selected.
- **FR-014**: The composer MUST remember the last author choice separately for each topic and restore it when the user next opens that topic’s composer.
- **FR-015**: A post submitted as a team MUST be authored by the team account and use its permissions, post count, notifications, rate limits, and slow-mode eligibility, even when the individual writer would not be allowed to post as themselves.
- **FR-016**: Writers and managers MUST be able to edit any post authored by their team, subject to the team account’s normal edit time limits, grace period, and locked-post rules.
- **FR-017**: Writers and managers MUST be able to edit existing team posts even when those posts are no longer in a configured team category.
- **FR-018**: New topics and replies submitted as a team by writers MUST wait for review when the team’s review setting is enabled; managers’ new topics and replies MUST publish directly.
- **FR-019**: Team managers and staff MUST be able to approve or reject queued team posts; approving a post MUST publish it as the team at the time of approval.
- **FR-020**: Edits to published team posts MUST NOT be queued for review, including edits made within the site’s grace period.
- **FR-021**: Team managers MUST be able to change team categories and the review setting; staff MUST be able to make these changes as well.
- **FR-022**: Only team managers MUST be able to switch to the team account, on web and in the mobile app; switching back MUST return them to their own account.
- **FR-023**: While switched, a manager MUST be able to use the team account’s ordinary capabilities, including working its personal messages, preferences, avatar, and notification settings.
- **FR-024**: A switched team session MUST follow the site’s ordinary session lifetime and remember-me behavior, and the team account’s session history MUST identify the manager who switched into it.
- **FR-025**: Current writers and managers MUST be able to view the team account’s notifications in their own notification menu and mark them read for the team; its unread count MUST contribute to their menu badge.
- **FR-026**: Team notification email MUST be sent to the team group’s incoming email when configured.
- **FR-027**: Each team post MUST retain an internal attribution to the person who wrote it; edits MUST retain attribution to the person who made each edit.
- **FR-028**: Writer attribution and the Team page’s membership and recent-post details MUST be visible only to people who are allowed to see the team group’s members; public post authorship MUST remain the team account.
- **FR-029**: The Team page MUST show writers, managers, team categories, the review setting, and recent team posts with their writers to eligible viewers.
- **FR-030**: Staff action history MUST record team-account conversions, reversions, and review-setting changes. Existing group action history MUST continue to record staffing changes.
- **FR-031**: Supported integrations acting with an authorized user’s credentials MUST be able to submit and edit posts as a team where that user has the corresponding team role.
- **FR-032**: Authorized consumers of post-created and post-edited notifications MUST receive team writer attribution only when their access permits them to see the team group’s members.

### Key Entities *(include if feature involves data)*

- **Team account**: An existing community account designated as the shared public identity for a team; it has one team group, configured posting categories, and an optional review-before-publish setting.
- **Team group**: The existing group that determines who belongs to the team and their role; members are writers and owners are managers.
- **Team post attribution**: The private association between a team-authored post and the person who wrote or edited it, shown only to people permitted to see the group’s members.
- **Team notification**: A notification received by the team account and shared with its current writers and managers, with a read state that applies to the team.
- **Queued team post**: A new topic or reply submitted by a writer while review is enabled, awaiting a manager’s or staff member’s approval or rejection.
- **Switched session**: A manager’s active work as the team account, linked to the manager who initiated the switch and returnable to that manager’s own account.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of converted accounts retain the identity, community roles, memberships, badges, and history listed in FR-002.
- **SC-002**: 100% of attempts to sign in directly to a team account through the prohibited methods in FR-004 are denied.
- **SC-003**: At least 90% of writers in usability evaluation can publish a valid reply as their team on the first attempt without administrator assistance.
- **SC-004**: At least 90% of managers in usability evaluation can switch into the team account, complete an account-level task, and return to their own account without administrator assistance.
- **SC-005**: By 2027-07-01, at least 60% of beta sites report that they have stopped sharing a password for an account converted to a team account.
- **SC-006**: By 2027-07-01, support tickets about shared accounts are reduced by at least 50% compared with the 2026 baseline.
- **SC-007**: 100% of new team posts record their writer, and no viewer who cannot see the group’s members is shown that writer’s identity.
- **SC-008**: Teams with review enabled publish zero new writer-authored team posts before approval; manager-authored posts and edits to published posts follow the direct-publish behavior described in the requirements.

## Assumptions

- The feature is delivered behind a site-level enablement setting, disabled during beta and enabled for general availability as described in the PRD.
- An account is converted in place; the existing account remains the public identity, and existing posts are not re-authored or migrated.
- The team group’s existing settings and membership mechanisms remain authoritative. Adding a person to a group that allows free joining or automatic membership also grants the corresponding team role.
- The composer remembers the last author choice for each topic, following the design direction in the PRD’s open question.
- The Team page does not include approval-latency reporting in this release; existing staff and group action history is sufficient for the required auditing.
- There is no per-team writer cap in this release; the site-wide maximum applies to the number of team accounts only.
- Team notification email is sent only to the team group’s configured incoming email address; if there is none, members rely on on-site team notifications and no personal address is used as a fallback.
- The proposed 90% usability targets in SC-003 and SC-004 are release targets because the PRD does not provide usability thresholds.
- Support-ticket reduction is measured against the 2026 shared-account ticket baseline, and password-sharing reduction is measured by beta-site survey as specified in the PRD.
- Group as author without a backing user account, team chat, per-writer permissions, and changes to impersonation or anonymous mode are outside this feature.
