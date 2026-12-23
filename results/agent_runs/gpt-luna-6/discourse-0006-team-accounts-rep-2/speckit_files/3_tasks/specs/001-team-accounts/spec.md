# Feature Specification: Team Accounts

**Feature Branch**: `001-team-accounts`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Team Accounts: post, reply and manage messages as a shared community account” (approved for build).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convert an existing account (Priority: P1)

A site administrator converts an established community account into a team account and links it to a group and the categories where team members should be offered the team identity. The account keeps its established public identity and history, while its former shared sign-in credentials and sessions are removed.

**Why this priority**: Conversion establishes the team identity without forcing a community to replace its existing account or lose its public history.

**Independent Test**: Convert a representative existing account and verify that its public identity and history remain intact, its selected group and categories are associated with it, and its former credentials can no longer sign in.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and an administrator selects an eligible existing account, **When** they convert it and select a team group and categories, **Then** the same account becomes the team identity and retains its username, profile, badges, trust level, staff status, group memberships, and post history.
2. **Given** an account has been converted, **When** someone attempts to sign in using its password, email link, social login, or site identity provider, **Then** sign-in is refused and sessions that existed before conversion are no longer valid.
3. **Given** a team account already backs a group or a group already backs a team account, **When** an administrator attempts a conflicting conversion, **Then** the conversion is refused with an explanation.
4. **Given** an administrator reverts a team account, **When** the reversion completes, **Then** it is a normal account without a password and can be recovered using a password reset sent to its newly assigned email address.
5. **Given** the feature is disabled or the site's team-account limit has been reached, **When** an administrator attempts to convert another account, **Then** conversion is unavailable and existing team account data remains intact.

---

### User Story 2 - Post and edit as the team (Priority: P1)

A team writer or manager uses their personal login to create or edit content under the team's established public identity. Readers see the team as author, while eligible team members and staff can see who wrote or edited the content.

**Why this priority**: This is the central day-to-day value: team members can stop sharing credentials while maintaining one recognizable community voice and history.

**Independent Test**: As a team member, create a reply in a team category and edit an existing team post. Verify the public author is the team, the actions use the team's permissions and posting limits, and attribution is available only to people allowed to see the team's members.

**Acceptance Scenarios**:

1. **Given** a writer or manager is composing in a team category, **When** they choose the team identity and publish a reply or topic, **Then** the team account is the visible author and receives the post, notifications, and post-count effects.
2. **Given** the team account is permitted to post in a topic but the writer's personal account is not, **When** the writer posts as the team, **Then** the post is allowed under the team's permissions and the team's rate limits and slow-mode rules apply.
3. **Given** a writer or manager opens a post authored by their team, **When** they edit it, **Then** the change is evaluated using the team's normal edit rules and the editor is recorded for eligible viewers.
4. **Given** someone is not a writer or manager, **When** they open the composer outside the team's configured categories, **Then** the team identity is not offered as an author choice.
5. **Given** a team post is visible to a community member, **When** they view it, **Then** the team remains the displayed author and no individual writer attribution is exposed to them.

---

### User Story 3 - Review writer posts before publication (Priority: P2)

A team manager enables review before publish for a team that requires approval. Writer-created topics and replies wait for approval; managers can approve or reject them. Manager-created posts remain direct, and edits to already published team posts are not held for review.

**Why this priority**: Regulated and brand-sensitive teams need an approval step before a writer's new content reaches the community.

**Independent Test**: Enable review for a team, submit a new post as a writer, approve one queued post and reject another as a manager, then verify manager posts publish directly and edits to published team posts take effect without entering review.

**Acceptance Scenarios**:

1. **Given** review before publish is enabled, **When** a writer submits a new topic or reply as the team, **Then** it is held from public view and is available to the team's managers and staff for review.
2. **Given** a manager reviews a queued team post, **When** they approve it, **Then** it is published as the team at the time of approval; **When** they reject it, **Then** it is not published.
3. **Given** review before publish is enabled, **When** a manager creates a new post as the team, **Then** it publishes directly.
4. **Given** a team post is already published, **When** a writer or manager edits it, **Then** the edit is applied without a new approval step, subject to the team's normal edit rules.

---

### User Story 4 - Manage and switch into the team account (Priority: P2)

A group owner manages team membership through the existing group, and can switch their own web or mobile session into the team account to handle its personal messages, profile, preferences, and notifications. The manager can return to their own account afterward.

**Why this priority**: Managers need to run the team's account without sharing its credentials, while staffing changes should remain part of familiar group management.

**Independent Test**: Add and remove a group member and change a member's owner status; verify writer and manager capabilities follow those changes. Switch as an owner, use team account settings, then switch back and verify each identity is restored.

**Acceptance Scenarios**:

1. **Given** a person is a member of the team group, **When** they use the site, **Then** they have writer capabilities; **Given** they are an owner, **Then** they also have manager and switch capabilities.
2. **Given** an owner's team membership or ownership is removed, **When** their next page is loaded, **Then** team posting, editing, and switching options reflect the updated membership.
3. **Given** a team manager is signed in as themselves, **When** they choose to switch to the team, **Then** the team account is active, a clear persistent indicator identifies that state, and a switch-back action is available on web and in the mobile app.
4. **Given** a manager is switched into the team, **When** they work with team messages or preferences or connect the mobile app to the team, **Then** those actions apply to the team account and team notifications can reach the manager's phone; switching back restores their personal account.
5. **Given** a writer who is not an owner, **When** they inspect account switching options, **Then** they cannot switch into the team account.
6. **Given** a team manager or staff member changes the team's categories or review setting, **When** the change is saved, **Then** the updated setting governs subsequent team activity.

---

### User Story 5 - See team activity and shared notifications (Priority: P2)

Team members can keep up with notifications sent to the team, and people who can see the team's member list can see who handled its posts. Managers can review team membership, settings, and recent attributed posts from the team page.

**Why this priority**: Shared visibility helps the team respond promptly and coordinate work without revealing individual contributors to the wider community.

**Independent Test**: Generate a notification for a team account, view and mark it read as a team member, and inspect team post attribution as an eligible member and as an ordinary community visitor.

**Acceptance Scenarios**:

1. **Given** a person is a writer or manager, **When** they open their notification menu, **Then** they can view the team's notifications and unread count; marking a team notification read changes its read state for the team.
2. **Given** a team group has an incoming email configured, **When** the team account receives an email notification, **Then** it is sent to that incoming email address.
3. **Given** a viewer can see the team's group members, **When** they view a team post or the team's recent posts, **Then** the post's writer is identified; viewers who cannot see the group members do not see writer attribution.
4. **Given** a visitor opens the team's group page, **When** they view the Team area, **Then** they see its team categories, review setting, and recent team posts only to the extent permitted by the group's existing visibility rules.
5. **Given** an external consumer receives notice of a team post or edit, **When** that consumer is permitted to see the team's group members, **Then** the writer is identified; otherwise writer attribution is omitted.
6. **Given** a staff member reviews account activity, **When** an account is converted or reverted or its review setting is changed, **Then** the corresponding event is recorded; membership and owner changes remain visible in the group's activity history.

### Edge Cases

- A site's team-account limit has been reached, or the feature is disabled: the administrator cannot create an additional team account, and existing account configuration is not silently discarded.
- A group member loses membership or ownership while using the site: subsequent page loads remove capabilities no longer granted by the group.
- A team post is moved out of a configured team category after publication: authorized team members can still edit it as the team.
- A writer is removed while one of their posts is awaiting review: the queued post remains available to authorized reviewers, and its recorded writer remains available to eligible viewers.
- A team has no current owners: staff and site administrators retain the ability to restore a manager through the existing group management process.
- A former team member follows a stale link or submits an action after removal: the action is refused because their current group role no longer grants team access.
- A team account is reverted while it has published or queued content: the content remains associated with the same account identity, and queued content continues to follow the site's review process.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be controlled by a site-level enablement setting and a configurable maximum number of team accounts per site; the default maximum is ten.
- **FR-002**: A site administrator MUST be able to convert an existing account by associating it with one team group and selecting the categories where the team identity is offered in the composer.
- **FR-003**: Conversion MUST preserve the account's identifier, username, name, avatar, title, flair, badges, trust level, staff status, group memberships, and existing posts.
- **FR-004**: Conversion MUST remove sign-in credentials and second factors from the team account, replace its email with the team's configured incoming email or a no-reply address, and invalidate its existing sessions. The team account MUST NOT be able to sign in directly by password, email link, social login, or the site's identity provider.
- **FR-005**: Each team account MUST be associated with exactly one team group, and each team group MUST back no more than one team account.
- **FR-006**: A site administrator MUST be able to revert a team account to a normal account. Reversion MUST leave it without a password and allow recovery through a password reset sent to a new email address.
- **FR-007**: Team membership and roles MUST be determined by the associated group's existing membership: members are writers and owners are managers. There MUST NOT be a separate membership list to maintain.
- **FR-008**: Existing group membership and visibility settings and membership features MUST continue to work for a team group, including adding members, membership requests, join/leave rules, and automatic membership by email domain.
- **FR-009**: Changes to group membership and ownership MUST change team capabilities accordingly. Removed members MUST lose team posting, editing, and switching access by their next page load.
- **FR-010**: Writers and managers MUST be offered the team identity in the composer in configured team categories. The picker MUST NOT be offered in other categories, while authorized team members MUST still be able to edit team posts if those posts are later moved to another category.
- **FR-011**: A team post MUST be authored and counted as the team account, with notifications and applicable posting permissions, rate limits, and slow-mode behavior evaluated as the team account.
- **FR-012**: Writers and managers MUST be able to edit any post authored by their team, subject to the team's ordinary edit time limits, grace period, and locked-post rules.
- **FR-013**: When review before publish is enabled, new topics and replies submitted as the team by writers MUST be held for review by team managers and staff; managers MUST be able to approve or reject them.
- **FR-014**: New content submitted as the team by a manager MUST publish directly even when review before publish is enabled. Edits to already published team posts MUST NOT be queued for review.
- **FR-015**: An approved queued post MUST be published as the team account when approved. Small edits within the site's editing grace period MUST continue to follow the site's normal revision behavior.
- **FR-016**: Team managers MUST be able to change team categories and the review-before-publish setting, with staff also able to make those changes.
- **FR-017**: Team managers MUST be able to switch into and back from the team account on web and in the mobile app. While switched, the interface MUST clearly identify the active team account and provide a way to switch back.
- **FR-018**: A switched team session MUST follow the site's ordinary session lifetime and persistence behavior. Team account session history MUST identify the manager who initiated the switch.
- **FR-019**: While switched into the team, managers MUST be able to handle the team's personal messages, connect the mobile app to the team, and change its preferences, avatar, and notification settings.
- **FR-020**: Writers and managers MUST be able to view the team's notifications from their own notification menu. The menu MUST include the team's unread count, and reading a team notification MUST update its read state for the team.
- **FR-021**: Team notification emails MUST be sent to the team's incoming email address when one is configured.
- **FR-022**: Each team post MUST retain its writer attribution. That attribution MUST be visible to people who can see the associated team's group members and hidden from other viewers.
- **FR-023**: The team's group page MUST provide a Team area showing team members, categories, review setting, and recent attributed team posts, subject to the group's existing visibility rules.
- **FR-024**: External consumers receiving notice of team posts and edits MUST receive writer attribution only when entitled to see the associated group's members.
- **FR-025**: The system MUST record staff-visible audit events for team account conversions, reversions, and review-setting changes. Existing group activity records MUST continue to show member and owner changes.

### Key Entities *(include if feature involves data)*

- **Team account**: An existing user account converted to represent a shared community identity, retaining its public identity and content while direct sign-in is disabled.
- **Team group**: The existing group whose members are writers and owners are managers; membership settings determine who can act for the team.
- **Team categories**: The categories in which eligible team members are offered the team identity in the composer.
- **Team post**: A topic or reply authored publicly by a team account and privately associated with the person who created or edited it.
- **Review decision**: The approval or rejection of a new writer-created team post before it becomes public.
- **Switched session**: A manager's active session as the team account, linked in account session history to the manager who initiated it.
- **Team notification**: A notification received by the team account, visible to current writers and managers with shared read state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of converted team accounts retain their pre-conversion public identity and post history, and cannot be accessed using their former direct sign-in credentials.
- **SC-002**: 100% of newly submitted writer posts for teams with review enabled remain unavailable to the public until approved; manager posts and edits to published team posts follow the direct-publish behavior specified above.
- **SC-003**: 100% of team posts record a writer, with attribution visible to eligible team members and staff and hidden from viewers without permission to see group members.
- **SC-004**: At least 60% of beta sites report that they have stopped sharing a password for at least one community account by 2027-07-01.
- **SC-005**: Support tickets about shared community accounts decrease by at least 50% after general availability, compared with the 2026 baseline of 186 tickets over a comparable period.
- **SC-006**: At least 90% of representative team writers and managers successfully complete their role-appropriate primary tasks of posting, editing, reviewing (where enabled), and switching accounts using their own login.

## Assumptions

- The approved PRD defines the feature's scope and takes precedence over its listed post-GA follow-ups. Team chat, group-as-author without a user account, per-writer permissions, and changes to impersonation or anonymous mode are out of scope.
- The site-level feature setting controls availability of team-account features. Existing team configuration and content are retained if the setting is later disabled.
- The account being converted is an existing user; conversion does not create a replacement identity or merge accounts.
- A group owner is a manager even if group membership is represented separately; group ownership is the source of the manager role.
- If the last group owner is removed, staff or a site administrator can restore an owner using existing group management capabilities.
- Removing membership or ownership takes effect for new actions and on the person's next page load; no separate staffing synchronization is required.
- If a team has no incoming email address, its notification email destination uses the configured no-reply address described in the PRD.
- The composer remembers a person's most recently selected author choice per topic, following the design partners' stated preference; users can change the choice at any time.
- There is no per-team cap on the number of writers in this release. The site-wide maximum counts team accounts, not team members.
- The Team area does not add approval-latency-per-manager reporting in this release.
- During beta, the feature is disabled by default; at general availability, it is enabled by default as stated in the PRD.
