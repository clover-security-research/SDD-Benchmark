# Feature Specification: Access Requests

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Access Requests for Files and Folders, based on the supplied PRD (Draft v0.6, 1 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from an item link (Priority: P1)

A person who opens a link to an item they cannot access can identify the item and ask an eligible person to share it. This replaces the dead end that currently sends people to another channel to ask for access.

**Why this priority**: This is the central user problem and supports the PRD goal of making an existing item link a direct path to requesting access.

**Independent Test**: Open a valid item link as a logged-in user without access, inspect the item information, submit a request for a chosen level, and confirm that the requester sees a pending state and eligible deciders are notified.

**Acceptance Scenarios**:

1. **Given** an existing item that the logged-in requester cannot access, **When** they open its link, **Then** they see the item's name, type, owner's name and avatar, location within the owner's files, size, last-modified date, and a preview or type icon.
2. **Given** the item card, **When** the requester selects View, Edit, or Edit & share, optionally enters a message of up to 1,000 characters, and submits, **Then** the request is pending, the requester sees confirmation, and eligible deciders receive the request details.
3. **Given** a pending request, **When** its requester withdraws it, **Then** it is marked withdrawn and the deciders' pending notices are dismissed.
4. **Given** an item that no longer exists or is in the trash, **When** a person opens its request entry point, **Then** they see that the item no longer exists and cannot submit a request.
5. **Given** an item in a group folder or external storage, **When** a person tries to request access, **Then** they are told to ask the folder administrator.

---

### User Story 2 - Decide a request (Priority: P1)

People who can share an item can review a request and approve the requested access, approve a lower level, or decline it. They can act from the Files app, a Nextcloud notification, or an email.

**Why this priority**: Requests only solve the access problem when the people already responsible for sharing can make a timely decision through familiar channels.

**Independent Test**: Create a pending request, have an eligible decider choose each available decision path, and confirm that the first valid decision takes effect and is visible to the requester.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** an eligible decider reviews it, **Then** they can see the requester's identity and message, the requested level, and the item, and can approve at the requested level, approve at a lower level, or decline with an optional note.
2. **Given** multiple eligible deciders, **When** one makes a valid decision, **Then** that decision is final, other pending notices are dismissed, and later attempts report that the request has already been answered.
3. **Given** a decider link received by email, **When** its recipient selects an action, **Then** the action can be completed without signing in, provided that recipient is still eligible and the request is still pending.
4. **Given** that a proposed decider no longer has permission to share the item when deciding, **When** they attempt an action, **Then** the action is rejected and no share is created or changed.
5. **Given** the owner is currently out of office, **When** a request is created, **Then** the person who last modified the item is also notified as a decider.
6. **Given** an approved request, **When** access is granted, **Then** the result is a normal share for the requester type, uses the approved level, and follows the instance's existing sharing rules. The requester is notified through an appropriate channel.

---

### User Story 3 - Request access without an instance account (Priority: P2)

A visitor who received an item link can submit a request using an email address or a Federated Cloud ID, see the request status later, and receive the corresponding kind of share if approved.

**Why this priority**: External counsel, students, and partner organizations need a path that does not require a local account, while federated users need to retain their identity across Nextcloud instances.

**Independent Test**: Open an item link while signed out, follow the request option, submit as an email requester and as a federated requester, then verify the status, decider information, outcome, and resulting access for each type.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor opening an item link, **When** the sign-in page is shown for that item, **Then** it offers a request-access path to the same item's request form.
2. **Given** a visitor on the public request form, **When** they provide their name and either an email address or Federated Cloud ID, choose a level, and submit, **Then** they receive a confirmation and a private link to the request status page.
3. **Given** an approved request from an email requester, **When** access is granted, **Then** the requester receives an email share and a message with its link.
4. **Given** an approved request from a federated requester, **When** access is granted, **Then** the requester receives a federated share and a notification appropriate to that share.
5. **Given** a pending request, **When** the requester opens the status page using its private link, **Then** they see the current status, requested level, the names of notified deciders, and the identity and message presented to deciders; they can withdraw the request while it is pending.
6. **Given** an eligible automatic rule matches a public request, **When** the visitor submits, **Then** a View share is created immediately, the visitor is taken to the item, and the share link is also emailed.
7. **Given** a federated requester whose Nextcloud server is reachable through an organization-controlled private network, **When** they submit their Federated Cloud ID, **Then** their request can be resolved without requiring the instance administrator to weaken general protections for remote servers.

---

### User Story 4 - Request a higher level on an existing share (Priority: P2)

A person who already has access can request a higher level directly from their existing share entry. Approval raises that share's level without creating a duplicate share.

**Why this priority**: People who can already see an item need a straightforward way to request editing or sharing rights instead of making a separate request from a link they can already open.

**Independent Test**: Give a user View access, submit an Edit request from the existing share entry, approve it, and verify the existing share now has Edit permission and there is no duplicate share.

**Acceptance Scenarios**:

1. **Given** a user with a share below the level they need, **When** they request a higher level from that share, **Then** they can request only a higher level and optionally provide a message.
2. **Given** an eligible decider approves the upgrade, **When** the decision takes effect, **Then** the existing share is raised to the approved level and the requester is notified.
3. **Given** the requester has no share that can be upgraded, **When** they request access, **Then** the ordinary new-share request flow is used.

---

### User Story 5 - Set automatic approval and review request history (Priority: P3)

A person who can share a folder can define rules to approve routine View requests from local group members or email addresses at named domains. Owners and deciders can later review request activity and manage those rules.

**Why this priority**: Automatic approval removes avoidable waiting for known requesters, while visible history and controls preserve accountability and owner control.

**Independent Test**: Add each supported rule type to a folder, submit matching and non-matching requests for items in that folder, and verify automatic approval, ordinary decision handling, rule removal, and recorded activity.

**Acceptance Scenarios**:

1. **Given** a folder the user can share and automatic rules are enabled, **When** the user adds a rule for a local group or an email domain, **Then** the rule applies to the folder and its contents and is visible to other deciders of that folder.
2. **Given** an incoming View request matches a rule, **When** it is submitted, **Then** it is approved at View and recorded as an automatic approval that identifies the rule and its creator.
3. **Given** a rule on a folder, **When** any decider of that folder removes it, **Then** later matching requests require a manual decision.
4. **Given** a request, decision, withdrawal, expiry, or rule change, **When** it occurs, **Then** the event appears in the relevant activity history and the administrator audit record.

### Edge Cases

- A requester may have only one pending request per item. Submitting another request for the same item replaces the existing pending request with the newly selected level and message.
- Pending requests expire after 30 days by default. The requester is notified when a request expires; the administrator may configure expiry from 1 to 90 days.
- If an item's identifier does not resolve because the item was deleted or moved to the trash, neither the request card nor public request page reveals stale item details or accepts a request.
- If a request is already decided, withdrawn, or expired, a later decision or withdrawal attempt does not alter its state or create a share.
- If a requester's approved level is lower than requested, only the approved level is granted and reported.
- If the item owner loses access or the eligible deciders change after request creation, only people eligible to share the item at decision time may decide it.
- Requests from people without accounts or from other Nextcloud servers can be independently disabled by the administrator; the master access-request setting disables all request flows.
- Public submissions are limited to 20 per hour per IP address. Attempts over the limit receive a clear retry-later response and do not create requests.
- If preview information is unavailable, the card uses the item's type icon. The preview is limited to 256 pixels.
- For files, Edit grants read and update access; for folders, Edit grants read, update, create, and delete access. Edit & share adds the ability to share.
- If a matching automatic rule is unavailable or does not match, the request follows the ordinary manual decision flow.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A logged-in person without access who opens a valid item link MUST be offered a request card instead of a not-found dead end. Existing item links MUST continue to identify the same item as a request entry point without requiring a replacement link. The card MUST show the item's name and type, owner's display name and avatar, location within the owner's files, size, last-modified date, and a preview no larger than 256 pixels or a type icon when no preview is available.
- **FR-002**: When a signed-out visitor follows an item link to sign in, the sign-in page MUST provide a request-access path for the same item.
- **FR-003**: The public request page MUST show the same item information as the logged-in request card and MUST accept a name, either an email address or Federated Cloud ID, an access level, and an optional message in one submission.
- **FR-004**: A request MUST NOT grant access by itself. The item card and form MUST be available only to a person who has the item's link or request link; the configured request controls determine which requester types may submit.
- **FR-005**: The supported access levels MUST be View, Edit, and Edit & share. Edit MUST allow reading and updating a file, and reading, updating, creating, and deleting within a folder. Edit & share MUST add the ability to share.
- **FR-006**: A requester MUST have at most one pending request per item. A new request by the same requester for that item MUST replace the pending request and its requested level and message.
- **FR-007**: Pending requests MUST expire after 30 days by default, notify the requester on expiry, and allow an administrator to configure an expiry from 1 to 90 days.
- **FR-008**: A person who already has a share MUST be able to request a higher access level from the share entry. Approval MUST raise the existing share to the approved level without creating a duplicate share.
- **FR-009**: Deciders MUST include the item owner and every person with permission to share the item, including people receiving that permission through a group or team share. If the owner is out of office, the person who last modified the item MUST also be notified.
- **FR-010**: Eligible deciders MUST be able to see pending requests in the item's request section and approve at the requested level, approve at any lower level, or decline with an optional note. An approval action from an email or notification MUST approve at the requested level unless a lower level is explicitly selected.
- **FR-011**: Only the first valid decision MUST take effect. Decider eligibility MUST be checked again when a decision is submitted; a person who no longer has permission to share MUST not be able to decide.
- **FR-012**: Deciders MUST be able to act from the item view, a Nextcloud notification, or an email. Email actions MUST work without requiring a sign-in, while still enforcing current eligibility and pending status.
- **FR-013**: Approval MUST create or update an ordinary share for the requester type: a local user share, an email share for an email requester, or a federated share for a Federated Cloud ID. Existing sharing restrictions and policies MUST apply, and the requester MUST be notified of the outcome.
- **FR-014**: An email requester MUST provide a name and email address; a federated requester MUST provide a name and Federated Cloud ID. Deciders MUST be shown the requester's name, identity, and message; for a federated requester, available identity and avatar information MUST be shown.
- **FR-015**: Each request MUST have a private status link that works without signing in. The status view MUST show pending, approved, declined, withdrawn, or expired state; requested level; notified deciders' display names; and the requester identity and message shown to deciders. The requester MUST be able to withdraw a pending request from this view.
- **FR-016**: When a request is submitted, the requester MUST receive confirmation and deciders MUST receive a notice containing the requester's name, requested level, message, and item. The requester MUST receive an appropriate notification or email when a decision is made.
- **FR-017**: Deciders MUST be able to create folder rules that automatically approve View requests from local members of selected groups or from email addresses at selected domains. Rules MUST apply to the folder and its contents, be visible to the folder's deciders, and be removable by any such decider.
- **FR-018**: A matching automatic rule MUST create a View share immediately, record the rule and its creator in activity, and, for email requesters, open the resulting item for the requester and send the share link by email.
- **FR-019**: Administrators MUST be able to enable or disable all access requests, separately enable requests from email and federated requesters, enable or disable automatic rules, and configure request expiry. By default, access requests and automatic rules are enabled; email and federated requests follow their corresponding existing sharing settings.
- **FR-020**: Public request submissions MUST be limited to 20 per hour per IP address.
- **FR-021**: Opening a link for a deleted or trashed item MUST show that the item no longer exists and MUST NOT permit a request. Requests for items in group folders or external storage are out of scope and MUST direct the requester to the folder administrator.
- **FR-022**: Request creation, decisions, automatic approvals, withdrawal, expiry, and rule changes MUST be visible in relevant activity history and the administrator audit record, including requester type and identifier, item, access level, decider where applicable, and resulting share where applicable.
- **FR-023**: The feature MUST provide opt-in aggregate usage measures for request volume by requester type, time to decision, email decision share, automatic approval share, and the rate of item links ending in the not-found state.
- **FR-024**: Federated requester identity lookup MUST support other Nextcloud servers reachable through an organization-controlled private network without requiring the administrator to weaken general protections for remote servers.

### Key Entities *(include if feature involves data)*

- **Access request**: A person's request for a specific access level to an item, including requester identity and type, message, current state, timestamps, decision, and any resulting share.
- **Decider**: The item owner or a person with permission to share it who is eligible to act on a pending request.
- **Automatic approval rule**: A folder-level condition for automatically granting View access to a matching local group member or email domain.
- **Share**: The ordinary access grant created or raised when a request is approved, subject to existing sharing policies.
- **Request status link**: A private link that lets the requester see and withdraw their request without signing in.
- **Request activity record**: A user-visible and administrator-visible record of request and rule events for accountability.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person who has the item link can submit a request in under 30 seconds in usability testing.
- **SC-002**: Fewer than 2% of valid `/f/` link opens by people without access end on the not-found state after rollout, compared with the PRD baseline of approximately 7%.
- **SC-003**: In acceptance testing, every pending request reaches exactly one terminal outcome: approved, declined, withdrawn, or expired; no second decision changes that outcome.
- **SC-004**: In acceptance testing, every approved request grants the selected approved level through the correct share type, and an approved access upgrade changes the existing share without adding another share.
- **SC-005**: In acceptance testing, each request, decision, expiry, withdrawal, and rule change can be found in activity history and the administrator audit record.
- **SC-006**: At least 90% of usability-test participants can correctly identify the item from the request card before submitting a request.

## Assumptions

- A person who has an item link may see the limited item details specified for the request card, even if they do not yet have access to the item contents. A request alone never grants access.
- “One pending request per item” is scoped to the same requester identity and item. A replacement supersedes the previous pending request and uses the most recently submitted level and message.
- The first valid decision is final; decline notes are visible to the requester through the status view and decision message.
- Private request links act as bearer links. Anyone with such a link may view the associated request status, so the link must be difficult to guess and treated as private.
- Email requesters receive email shares and federated requesters receive federated shares only when the corresponding request type is enabled and existing instance sharing policy permits the resulting share.
- The administrator's 1–90 day expiry setting changes the default 30-day expiry for newly pending requests.
- Automatic rules only grant View access, even when a request asks for a higher level. Unmatched requests continue through manual review.
- The release scope excludes administrator approval chains, non-file resources, group-folder items, and external storage items.
- The PRD does not define a separate cool-down after a declined request; a declined requester may submit another request immediately, subject to the one-pending-request rule.
- The feature uses item views, notifications, and email for request review; it does not add a separate request inbox or a Files navigation badge.
- Shares created from requests use existing share expiry behavior; this feature does not set a special default expiry for external requesters.
- The PRD's feature controls and outcomes are intended for the Nextcloud 36 release, with the master access-request setting on by default.
