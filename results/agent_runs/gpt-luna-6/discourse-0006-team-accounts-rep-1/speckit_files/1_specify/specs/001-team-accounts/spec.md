# Feature Specification: Team Accounts

**Feature Branch**: `not-created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Team Accounts: post, reply and manage messages as a shared community account."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convert an existing account and post as the team (Priority: P1)

A site admin converts an existing community account into a team account and connects it to a team group. Writers and managers use their own logins to create topics, reply, and edit the team's posts. Community members see the existing team identity and history, while contributors do not need the team's password.

**Why this priority**: This replaces shared credentials and delivers the core value of one recognizable public identity with access through each person's own account.

**Independent Test**: Convert a seeded existing account, add a writer and a manager through the connected group, and verify each can publish as the team in its configured categories while the public post author remains the team account.

**Acceptance Scenarios**:

1. **Given** an admin is converting an existing account and selects an eligible group and team categories, **When** the admin confirms, **Then** the same account retains its identity, history, trust level, badges, group memberships, and staff status, its old sign-in credentials and active sessions are invalidated, and it is associated with the selected group.
2. **Given** a user is a writer or manager of the team's group and is composing in a configured category, **When** they choose the team as author and publish, **Then** the post is authored publicly by the team and governed by the team's permissions and posting limits.
3. **Given** a team account has no configured team categories, **When** a team member opens a composer, **Then** the team author choice is not offered.
4. **Given** a user is not a member or owner of the team's group, **When** they try to post or edit as the team, **Then** the action is denied and the team author choice is unavailable.
5. **Given** a writer or manager is composing in a category configured for a team, **When** they select an author, **Then** they can choose between themselves and the team, and their last choice for that topic is remembered.
6. **Given** the team account can post in a topic but the writer cannot post there as themselves, **When** the writer posts as the team, **Then** the post succeeds under the team's permissions.
7. **Given** a team post has been moved to a category outside the configured team categories, **When** a team writer or manager edits it, **Then** they can still edit it under the team's normal edit rules.
8. **Given** Team Accounts are disabled or the site has reached its configured maximum, **When** an admin attempts conversion, **Then** conversion is unavailable or rejected without partially changing the account.
9. **Given** an authorized external integration acts for a team writer or manager, **When** it creates, edits, or retrieves a team post, **Then** it follows the same permissions, review rules, and attribution visibility as an action on the site.

---

### User Story 2 - Manage membership and team rules (Priority: P1)

Managers staff the team by managing its group membership and ownership. They can set the categories in which team authoring is offered and choose whether writers' new posts require approval. Existing group membership options remain available.

**Why this priority**: Self-service staffing is necessary for the team to operate without ongoing admin involvement, and group membership is the source of who may act for the team.

**Independent Test**: Add and remove a group member and owner, change team categories and review policy, and verify that the available roles and controls follow those changes.

**Acceptance Scenarios**:

1. **Given** a group member is not an owner, **When** they use the team, **Then** they can write and edit as the team but cannot switch into the team's account.
2. **Given** a group owner manages the team, **When** they use the team, **Then** they can write and edit as the team, switch into the team account, and manage the group's membership using the group's existing membership options.
3. **Given** a group member or owner is removed or demoted, **When** they next load the site, **Then** team posting, editing, switching, and team-only information are no longer available to them according to their remaining group role.
4. **Given** a manager or staff member changes team categories or the review policy, **When** the change is saved, **Then** the team page and subsequent authoring actions reflect the new settings.
5. **Given** a group is already connected to a team account, **When** an admin tries to connect it to a second team account, **Then** the change is rejected without changing either team's association.
6. **Given** a conversion, reversion, or review setting change occurs, **When** staff review the site's action history, **Then** the corresponding action and acting staff user are recorded.

---

### User Story 3 - Review team posts before publication (Priority: P1)

A team that requires oversight turns on review before publish. A writer's new topic or reply remains unpublished until a manager or staff member approves it. Managers' own new posts publish directly, and edits to already published team posts remain immediate.

**Why this priority**: Teams with compliance or brand review needs must be able to use the shared identity without releasing unapproved new content.

**Independent Test**: Enable review, submit new content as a writer and as a manager, and verify the writer submission is held for review while the manager submission is published; then approve and reject queued submissions.

**Acceptance Scenarios**:

1. **Given** review before publish is on and a writer submits a new topic or reply as the team, **When** the submission is accepted, **Then** it is visible to the team's managers and staff for review and is not visible as a published post to the community.
2. **Given** a manager or staff member reviews a writer's queued post, **When** they approve it, **Then** it becomes public under the team identity at approval time.
3. **Given** a manager or staff member reviews a writer's queued post, **When** they reject it, **Then** it is not published to the community.
4. **Given** review before publish is on and a manager submits a new topic or reply as the team, **When** they publish, **Then** it is public without entering review.
5. **Given** a team post is already published, **When** a writer or manager edits it, **Then** the edit is applied immediately under the team's normal editing rules and is not placed in review.
6. **Given** a writer's submission is waiting for review and that writer is later removed from the group, **When** a manager or staff member reviews the submission, **Then** the authorized reviewer can still approve or reject it.

---

### User Story 4 - Switch into the team account and handle its inbox (Priority: P2)

A manager temporarily switches from their own account into the team's account to read and answer its personal messages, manage preferences and notifications, or connect the team's account in the mobile app. They can clearly identify the active account and return to their own account.

**Why this priority**: Some account-level work, including personal messages and preferences, belongs to the team account itself and is reserved for managers.

**Independent Test**: As a manager, switch into the team account, perform an account-level task, switch back, and verify the personal and team account contexts and session history are distinct and understandable.

**Acceptance Scenarios**:

1. **Given** a manager is signed in on web or in the DiscourseHub app, **When** they switch to the team account, **Then** they are acting as the team and can perform actions available to that account.
2. **Given** a manager is acting as the team on web, **When** they view any site page, **Then** a persistent indicator identifies the team account and provides a way to switch back.
3. **Given** a manager is acting as the team, **When** they switch back, **Then** they resume their personal account and its permissions.
4. **Given** a writer who is not a group owner tries to switch to the team account, **When** they invoke the switch action, **Then** switching is unavailable or denied.
5. **Given** a manager switches to the team account, **When** the team's session list is reviewed, **Then** it identifies the manager who initiated the switch.
6. **Given** a manager is using a switched session, **When** the site applies its ordinary session lifetime and remembered-session behavior, **Then** the switched session follows those same rules.

---

### User Story 5 - See team activity and attribution (Priority: P2)

Team members see the team's notifications alongside their own, and people permitted to view the team's group members can identify who wrote or last edited a team post. Community members who cannot view the group membership see only the team as author.

**Why this priority**: Shared notifications help the team respond promptly, and restricted attribution gives the team accountability without exposing individual contributors to the public.

**Independent Test**: Generate a team notification and a team post with a writer attribution, then verify notification access and attribution visibility for a team member, an authorized group-list viewer, and an unauthorized community member.

**Acceptance Scenarios**:

1. **Given** a writer or manager opens their notification menu, **When** the team has notifications, **Then** they can view the team's notifications and see the combined unread count.
2. **Given** a team member marks a team notification as read, **When** another team member views that notification, **Then** it is also marked read for the team.
3. **Given** the team group has an incoming email address configured, **When** the team receives an email notification, **Then** it is delivered to that address.
4. **Given** a user can view the team's group members, **When** they view a team-authored post or the team's recent activity, **Then** they can see the contributor's identity.
5. **Given** a user cannot view the team's group members, **When** they view a team-authored post, **Then** they see the team identity without the contributor's identity.
6. **Given** a team writer edits a team post, **When** authorized people view the post's revision history, **Then** the editor is identified in that history.
7. **Given** an authorized user opens the group's Team area, **When** they review team details, **Then** they can see the team's writers and managers, categories, review status, and recent team posts with contributor attribution.

---

### User Story 6 - Revert a team account (Priority: P3)

A site admin can return a team account to a normal account. The account retains its identity and history but cannot sign in until an admin sends a password reset to a new email address.

**Why this priority**: Reversion provides a controlled exit path if a community no longer needs a team account.

**Independent Test**: Revert a team account as an admin and verify that team-only actions stop, account history remains, and the account can regain ordinary access through an admin-directed password reset.

**Acceptance Scenarios**:

1. **Given** an admin reverts a team account, **When** the change completes, **Then** the account is no longer associated with a team group and remains without a password.
2. **Given** a team account is reverted, **When** an admin provides a new email and initiates a password reset, **Then** the account can resume normal sign-in after completing that reset.
3. **Given** a non-admin attempts to convert or revert an account, **When** they submit the action, **Then** the action is denied.

### Edge Cases

- Conversion is rejected when the site has disabled Team Accounts, reached its configured maximum, or the selected group is already connected to another team account.
- A team account that is disabled, suspended, or otherwise unable to act follows the same account restrictions when a member attempts to post or switch to it.
- A team member loses their team permissions as soon as their group membership or ownership no longer grants the relevant role; an already-open page must not authorize a subsequent action using stale membership.
- A writer's new post must remain unpublished while review is enabled, including when it would otherwise be visible immediately or the writer's own account has stronger permissions.
- A team manager's own new post is published directly while review is enabled; an edit to a published post is also not queued.
- If review is disabled while submissions are waiting, those submissions remain unpublished until an authorized reviewer resolves them.
- If the team group's incoming email is not configured, team notifications must not be redirected to an individual writer's personal email.
- If a team post is edited by more than one contributor, attribution and revision history identify the appropriate contributor for each action.
- If switching back cannot complete, the manager must receive a clear recovery path and must not be left with an ambiguous account identity.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Site admins MUST be able to enable or disable Team Accounts for a site and set the maximum number of team accounts.
- **FR-002**: Site admins MUST be able to convert an existing account into a team account by associating it with one existing group and selecting the categories where team authoring is offered.
- **FR-003**: Conversion MUST preserve the account's identifier, username, display identity, avatar, title, flair, badges, trust level, post history, group memberships, and staff status.
- **FR-004**: A team account MUST be associated with exactly one group, and a group MUST be associated with no more than one team account.
- **FR-005**: After conversion, a team account MUST NOT be able to sign in using a password, email sign-in link, social sign-in, or site-wide single sign-on. Conversion MUST remove existing password and second-factor credentials, replace the account email with the team's incoming email if configured or a no-reply address otherwise, and invalidate its existing sessions.
- **FR-006**: A site admin MUST be able to revert a team account to a normal account. Reversion MUST leave it without a password so an admin can set a new email address and initiate a password reset.
- **FR-007**: Team roles MUST derive from the connected group's roles: group members are writers and group owners are managers. No separate team membership list may be required.
- **FR-008**: Existing group membership methods and settings MUST continue to determine team membership, including manual membership changes, requests, self-join or leave settings, and automatic membership rules.
- **FR-009**: Team writers and managers MUST be able to create topics and replies as the team in configured categories. The author choice MUST be offered only to team members and only in those categories; members MUST retain the option to post as themselves.
- **FR-010**: Team posts MUST use the team's public identity, account permissions, post count, notifications, rate limits, and slow-mode limits. Authorization MUST be evaluated using the team's ability to act, not the writer's personal permissions.
- **FR-011**: Team writers and managers MUST be able to edit any team-authored post. The team's normal edit restrictions MUST apply, and team posts MUST remain editable if they are moved outside configured authoring categories.
- **FR-012**: When enabled, the author picker MUST remember each member's most recent author choice for the current topic.
- **FR-013**: Team managers and staff MUST be able to set team categories and enable or disable review before publish.
- **FR-014**: When review before publish is enabled, new topics and replies submitted as the team by a writer MUST remain unpublished and be available to team managers and staff for approval or rejection. New posts submitted by managers MUST publish directly.
- **FR-015**: Approval MUST publish the queued content under the team identity at approval time. Rejection MUST prevent it from being published.
- **FR-016**: Edits to published team posts MUST take effect immediately and MUST NOT enter the new-post review process. Existing normal edit and revision rules MUST apply.
- **FR-017**: Only team managers MUST be able to switch into the team account, on supported web and DiscourseHub experiences. A switched session MUST clearly identify the active team account, allow the manager to switch back, and follow ordinary session lifetime and remembered-session behavior.
- **FR-018**: Team account session history MUST identify the manager who switched into that account.
- **FR-019**: A manager acting as the team MUST be able to use the team's account-level capabilities, including personal messages, preferences, avatar and notification settings, and mobile account access.
- **FR-020**: Team writers and managers MUST be able to view the team's notifications in their own notification experience. Reading a team notification MUST mark it read for the team, and unread team notifications MUST contribute to the displayed unread count.
- **FR-021**: Team notification email MUST be delivered to the team's incoming email address when configured; it MUST NOT be redirected to an individual writer's personal address when no team address is configured.
- **FR-022**: Every team post MUST record its contributing writer. Edits MUST identify the person who made each revision.
- **FR-023**: Contributor attribution MUST be visible only to users who can view the team's group members; all other viewers MUST see the team identity without individual attribution.
- **FR-024**: The team's group page MUST provide a Team area that shows team members and roles, configured categories, review status, and recent team posts with contributor attribution to users permitted to view the group members.
- **FR-025**: External integrations acting for authorized team members MUST create, edit, and retrieve team posts under the same team permissions, review rules, and attribution visibility as users of the site.
- **FR-026**: Site staff MUST be able to audit team account conversions, reversions, and review setting changes. Existing group activity MUST continue to provide the staffing history.
- **FR-027**: Team Accounts MUST support switching and team notification use in the DiscourseHub mobile app. Team chat and group-as-author behavior without a backing user account are outside this feature.

### Key Entities *(include if feature involves data)*

- **Team account**: An existing user account that serves as the public identity for a team and is managed through its connected group.
- **Team group**: The existing group that defines team writers and managers and whose membership settings continue to govern team participation.
- **Team category**: A category selected by a manager or staff member where team members are offered the option to author as the team.
- **Team post**: A topic or reply publicly authored by the team account and subject to that account's permissions and posting rules.
- **Contributor attribution**: The private association between a team post or revision and the individual writer responsible for it.
- **Review decision**: The approval or rejection of a writer's unpublished team submission by a manager or staff member.
- **Switched session**: A manager's session acting as the team account, with a record of the manager who initiated it.
- **Team notification**: A notification received by the team account, visible and readable by its current writers and managers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of successfully converted accounts retain their existing public identity, content history, trust level, badges, group memberships, and staff status.
- **SC-002**: 100% of tested direct sign-in attempts using a team account's former password, email link, social sign-in, or site-wide single sign-on are denied after conversion.
- **SC-003**: 100% of team posts are publicly attributed to the team account, and 100% of attribution views follow the group's member-visibility permissions.
- **SC-004**: With review enabled, 100% of new writer submissions remain unpublished until approval; manager submissions and edits to published team posts follow the specified direct-publish behavior.
- **SC-005**: By 2027-07-01, at least 60% of beta sites report that they have stopped sharing a password for an account converted to a team account.
- **SC-006**: By 2027-07-01, support tickets about shared accounts are reduced by at least 50% compared with the comparable 2026 period.
- **SC-007**: In beta usability checks, at least 90% of team writers and managers can complete their primary authorized tasks—post as the team, find team notifications, or switch accounts when eligible—without administrator assistance.

## Assumptions

- The author picker remembers a user's last selection per topic, following the design team's stated preference.
- Team Account availability is controlled by a site setting, is off during beta, becomes on at general availability, and is subject to the configured per-site account limit.
- Existing group visibility, member-list visibility, join and leave rules, membership requests, and automatic membership rules are preserved during conversion.
- Group owners are managers; other group members are writers. Existing group permissions determine who may add owners or change group membership.
- Staff retain the authority described in the PRD to configure team categories and review settings and to approve or reject queued posts.
- Disabling review does not automatically publish submissions already waiting for review; an authorized reviewer must resolve each one.
- The beta password-sharing and support-ticket outcomes are measured by the product team using surveys and support reporting; their stated date is 2027-07-01.
- No per-team writer cap is introduced beyond existing group and site limits. Teams with large groups are supported.
- The Team area does not include approval latency per manager in this release.
- Team chat and authoring as a group without a backing user account are out of scope.
