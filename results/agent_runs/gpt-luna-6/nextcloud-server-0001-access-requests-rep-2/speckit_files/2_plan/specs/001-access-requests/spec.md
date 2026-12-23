# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Not created for this specification-only step

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Access Requests for Files and Folders” (Draft v0.6, 1 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from an item link (Priority: P1)

A person who follows a link to a file or folder they cannot access can identify the item and request the level of access they need from that same journey. The item details help them avoid requesting the wrong document.

**Why this priority**: This removes the current dead end that prompts people to ask for access through another channel.

**Independent Test**: Open a valid item link as a local user without access, inspect the item card, submit a request, and confirm that the requester sees a pending state and can withdraw it.

**Acceptance Scenarios**:

1. **Given** a signed-in user opens a valid file or folder link without access, **When** the link is opened, **Then** the user sees a request card with the item's name and type, owner's name and avatar, containing folder, size, last-modified date, and a thumbnail or type icon.
2. **Given** the request card is shown, **When** the user selects View, Edit, or Edit & share, optionally adds a message, and submits, **Then** a pending request is recorded and the user sees confirmation.
3. **Given** a request is pending, **When** its requester withdraws it, **Then** it is marked withdrawn and notified deciders no longer see it as pending.
4. **Given** an item ID does not identify an existing item, **When** the link or public request page is opened, **Then** the user sees that the item no longer exists.
5. **Given** an item is in a group folder or external storage that is not supported in this release, **When** a request journey is opened, **Then** the user is told to ask the folder administrator.

---

### User Story 2 - Decide on a request and grant access (Priority: P1)

People who can share an item receive a request and can approve it at the requested level, approve a lower level, or decline it. The requester is told the outcome and receives the resulting ordinary share when approved.

**Why this priority**: Requests only solve the access problem when the right people can make and communicate a decision quickly.

**Independent Test**: Submit a request, decide it as an eligible decider from a notification, email, or the item's Requests section, and confirm the decision, resulting access, and requester notification.

**Acceptance Scenarios**:

1. **Given** a request is submitted, **When** deciders are determined, **Then** the item owner and users with Share permission are notified; if the owner is out of office, the item’s last modifier is also notified.
2. **Given** a notified person remains an eligible decider, **When** they approve at the requested or a lower level, **Then** the requester receives access at that level and is notified.
3. **Given** a notified person remains an eligible decider, **When** they decline and optionally add a note, **Then** the request is declined and the requester is notified.
4. **Given** a decider receives an email decision link, **When** they select an action, **Then** they can make that decision without signing in, provided they are still eligible to decide.
5. **Given** two deciders act on the same pending request, **When** one decision is recorded first, **Then** it is the only effective decision and other deciders are shown that it has already been answered.
6. **Given** a person was notified but has since lost Share permission, **When** they try to decide, **Then** their action is rejected and the request remains available to current deciders.

---

### User Story 3 - Request more access to an existing share (Priority: P2)

A person who can already view an item can ask for more access from their share entry. Approval upgrades the existing share instead of creating a duplicate.

**Why this priority**: People who already have a link should be able to request the additional permissions they need without starting a separate conversation.

**Independent Test**: As a recipient with View access, request Edit access, approve it, and confirm the existing share now grants the approved level.

**Acceptance Scenarios**:

1. **Given** a user has a share with less than the needed access, **When** they request a higher level from that share, **Then** they can request only a level above their current permissions.
2. **Given** an upgrade request is approved, **When** the decision is applied, **Then** the existing share is raised to the approved level and no second share is created.

---

### User Story 4 - Request access as an external person (Priority: P2)

A person without an account on the instance, or a person using another Nextcloud, can use a public request form. Approval grants the corresponding kind of share, and the requester can follow the request without an account on the instance.

**Why this priority**: External counsel, students, partners, and federated collaborators need a direct path from a link to access.

**Independent Test**: Submit one request with an email address and one with a Federated Cloud ID, decide each, and verify the requester receives the matching share and can view request status through the confirmation link.

**Acceptance Scenarios**:

1. **Given** a visitor opens an item link and is not signed in, **When** the link leads to sign-in, **Then** the page offers a request-access link for that same item.
2. **Given** a visitor opens the public request form, **When** they enter their name, either a valid email address or a valid Federated Cloud ID, a requested level, and an optional message, **Then** the same item card and a one-step request form are shown and the request is submitted.
3. **Given** an email requester is approved, **When** the decision is applied, **Then** they receive an email share and an email with the outcome and share link.
4. **Given** a federated requester is approved, **When** the decision is applied, **Then** they receive a federated share and an email with the outcome.
5. **Given** a public request matches an active auto-approve rule, **When** it is submitted, **Then** View access is granted immediately, the requester is taken to the new share, and the share link is also emailed.
6. **Given** the public form is submitted more than 20 times from one source address in an hour, **When** another submission is attempted in that hour, **Then** it is rate-limited.

---

### User Story 5 - Automatically approve routine folder requests (Priority: P3)

A decider can let known local groups or people at specified email domains receive View access to a folder automatically. Any decider of that folder can review or remove its rules.

**Why this priority**: Routine requests from known groups should not wait for a person to respond.

**Independent Test**: Add a group rule and a domain rule to a folder, submit matching and non-matching View requests for items in the folder and its descendants, and confirm only matching requests are automatically approved.

**Acceptance Scenarios**:

1. **Given** a decider can share a folder and automatic approvals are enabled, **When** they add a local group or email-domain rule, **Then** the rule applies to the folder and everything inside it.
2. **Given** a request matches an active rule, **When** it is submitted, **Then** it is automatically approved at View and the activity identifies the rule and its creator.
3. **Given** a request does not match a rule, **When** it is submitted, **Then** it follows the normal decision process.
4. **Given** a user can decide on the folder, **When** they view or remove a rule, **Then** the current rules are visible and the removal takes effect for later requests.

---

### User Story 6 - Follow request status and review activity (Priority: P2)

A requester can check a request's status and withdraw it while pending. Owners and deciders can review the history of requests and decisions afterwards.

**Why this priority**: Requesters need a clear outcome, and organizations need a reliable record of access decisions.

**Independent Test**: Follow a confirmation link as an unauthenticated requester, check the displayed request and status, withdraw while pending, and verify the event appears in activity and the administrative audit record.

**Acceptance Scenarios**:

1. **Given** a request is submitted, **When** its requester opens the confirmation link in the confirmation email, **Then** the status page works without signing in and shows its state, requested level, notified deciders, requester name, avatar when available, and message.
2. **Given** a request is pending, **When** the requester withdraws it from the status page, **Then** it becomes withdrawn and deciders' pending notifications are dismissed.
3. **Given** a request remains pending for 30 days, **When** it expires, **Then** it is marked expired and the requester is notified.
4. **Given** a request, decision, withdrawal, expiration, or rule change occurs, **When** an owner or administrator reviews the relevant record, **Then** the event and its key details are available in activity or the administrative audit log.

---

### Edge Cases

- If a pending request is replaced by another request from the same requester for the same item, only the newer request remains pending and its requested level and message are used for later decisions.
- If a public request contains an invalid email address or Federated Cloud ID, it is not submitted and the requester is told what to correct.
- If the item is deleted or moved to trash before the request is completed, the request cannot grant access and the requester sees that the item no longer exists.
- If an item has no available preview, the request card uses its type icon.
- If the owner is out of office but no last modifier can be identified, the owner and other eligible deciders can still decide the request.
- If an auto-approve rule matches an email requester, the immediate share follows the instance's normal sharing policies, including configured email-share requirements.
- If a request is already approved, declined, withdrawn, or expired, later decision attempts cannot change its state.
- If a feature-specific public request option is disabled by an administrator, the corresponding public request route is not offered.
- If the master access-requests setting is disabled, users cannot create or decide requests and public request pages do not accept submissions.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST have an administrator-controlled master setting that is enabled by default. Administrators MUST be able to control requests from people without an account, requests from other Nextcloud servers, automatic approval rules, and the request expiry period. The expiry period MUST be configurable from 1 to 90 days and default to 30 days; external request options MUST default consistently with the corresponding existing sharing settings.
- **FR-002**: When a signed-in user opens a valid file or folder link without access, the system MUST offer a request card addressed to the same item as the link.
- **FR-003**: The logged-in request card and public request form MUST show the same item details: the item's name and type, owner's display name and avatar, path within the owner's files, size, last-modified date, and a 256-pixel thumbnail or the item's type icon when no preview is available.
- **FR-004**: If the link refers to an item that does not exist or is in trash, the system MUST tell the visitor that the item no longer exists.
- **FR-005**: If the sign-in redirect is for a file or folder link and requests from people without an account are enabled, the sign-in page MUST offer a public request-access link for that same item.
- **FR-006**: Requesters MUST be able to ask for View, Edit, or Edit & share access and include an optional message of no more than 1,000 characters. Edit on a file MUST allow reading and updating the file; Edit & share MUST also permit sharing.
- **FR-007**: A requester MUST have at most one pending request per item. Submitting another request for the same item MUST replace the requester's pending request.
- **FR-008**: Pending requests MUST expire after the configured period, defaulting to 30 days, and the requester MUST be notified of expiration.
- **FR-009**: A person who already has access MUST be able to request a higher permission level from their existing share. Approval MUST raise that share to the approved level without creating a duplicate share.
- **FR-010**: A public requester without an account MUST provide a name and valid email address. A federated requester MUST provide a name and valid Federated Cloud ID. Invalid contact details MUST be rejected with a correction message. The public form MUST submit in one step.
- **FR-011**: The system MUST notify the item owner and each user with Share permission, directly or through a group or team share, when a request is created. If the owner is actively out of office, the item's last modifier MUST also be notified when identifiable. Notifications MUST show the requester, requested level, and optional message.
- **FR-012**: The set of people allowed to decide MUST be checked when each decision is made. A person who is no longer eligible MUST NOT decide, and the first valid decision MUST determine the request's outcome.
- **FR-013**: An eligible decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note. A request MUST NOT be approved above the requested level. The default approval action MUST use the requested level.
- **FR-014**: Deciders MUST be able to act from the item's request view, a notification, or an email action link. Email action links MUST allow a decision without signing in and MUST only work for an eligible decider and an actionable request.
- **FR-015**: An approval MUST create the ordinary share type appropriate to the requester: a user share for a local account, an email share for an email requester, or a federated share for a federated requester. Shares MUST follow the instance's normal sharing policies and remain visible and revocable through ordinary sharing controls.
- **FR-016**: The requester MUST be notified of the decision. Local requesters MUST receive an in-product notification; email and federated requesters MUST receive email. Approved external requesters MUST receive the resulting share link.
- **FR-017**: A decider MUST be able to add folder rules for automatically approving View requests from local groups they belong to or email addresses at specified domains. Rules MUST apply to the folder and its descendants, MUST be removable by any decider for the folder, and MUST be attributed to their creator in activity.
- **FR-018**: A request matching an active automatic approval rule MUST be granted View access immediately. A matching public email requester MUST be taken to the resulting share and also receive its link by email.
- **FR-019**: Each requester MUST receive a confirmation email with a link to a status page that works without signing in. The page MUST show whether the request is pending, approved, declined, withdrawn, or expired; the requested level; notified deciders; and the requester's identity and message as presented to deciders. The requester MUST be able to withdraw a pending request from this page.
- **FR-020**: The system MUST record request creation, decisions, automatic approvals, withdrawal, expiration, and rule changes in activity and the administrative audit log, including the requester type, item, requested or granted level, and responsible decider or rule creator where applicable.
- **FR-021**: Public request submissions MUST be limited to 20 per source address per hour.
- **FR-022**: Requests for items in group folders or external storage MUST be out of scope for this release, and the request journey MUST direct people to ask the folder administrator.

### Key Entities *(include if feature involves data)*

- **Access request**: A request by a local, email, or federated requester for a specified permission level on one item, with an optional message, lifecycle state, and decision outcome.
- **Requester**: The person seeking access, represented by a local account, an email address, or a Federated Cloud ID, with a name and available profile details.
- **Decider**: The item owner or another person who currently has permission to share the item and can make a decision on its request.
- **Automatic approval rule**: A decider-created folder rule matching a local group or email domain and granting View access to matching requests within that folder tree.
- **Resulting share**: The ordinary item share created or upgraded after approval, subject to the instance's existing sharing policies.
- **Request activity record**: A user-visible or administrative record of a request, decision, rule change, expiration, or withdrawal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of usability-test participants can identify the linked item and submit an access request in under 30 seconds.
- **SC-002**: At least 90% of invited deciders can complete an approve or decline action from a notification, the item request view, or an email in under 30 seconds.
- **SC-003**: The share of `/f/` link opens ending in a “file not found” dead end falls from approximately 7% to below 2% after rollout.
- **SC-004**: 100% of completed requests have a visible final state, and all request, decision, automatic approval, withdrawal, expiration, and rule-change events are represented in the administrative audit record.
- **SC-005**: 100% of requests matching an active automatic approval rule receive View access without waiting for a manual decision.
- **SC-006**: In usability testing, at least 90% of external requesters can complete the single-step request form without help and can return to the same status page using the confirmation email.
- **SC-007**: At least 90% of usability-test participants report that the request form makes clear which item and access level they are asking about before they submit.

## Assumptions

- The default configuration enables access requests. Requests from people without an account and from other Nextcloud servers follow the defaults of the corresponding existing sharing settings; automatic approval is enabled by default.
- Existing share-expiry, email-share password, and group-sharing policies apply to shares created through requests. Deciders do not set a separate default expiry for request-created shares in this release.
- Requests are surfaced in notifications, email, and the item's Requests area. A request-count badge in the Files navigation is not included.
- Declined requesters may submit a new request immediately; the one-pending-request limit applies only while a request is pending.
- Administrative approval chains are not included. The first valid decision by an eligible decider is final.
- Request-card details and the requested thumbnail are shown to people who possess the item link so they can confirm the item. This display does not grant access to the full file or folder contents.
- When an item is deleted or trashed while a request is pending, the request cannot result in a share and is presented as unavailable to the requester.
- The public form applies a limit of 20 submissions per source address per hour. Existing abuse protections and sharing policies continue to apply.
- Automatic approval rules grant View only, including when the requester asked for a higher level; any higher access requires a separate manual decision.
