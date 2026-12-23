# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: 001-access-requests

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Access Requests for Files and Folders” (Draft v0.6, 1 December 2026)

## User Scenarios & Testing

### User Story 1 - Request access from an item link (Priority: P1)

A person who opens a file or folder link without access can identify the item and send an access request from that page. A local user can request access to an item they cannot open. The request card shows the item name and type, owner name and avatar, its location within the owner's files, size, last-modified date, and a thumbnail when available. The requester selects View, Edit, or Edit & share and may add a message.

**Why this priority**: This removes the existing dead end and is the central user value of the feature.

**Independent Test**: Open a valid item link as a local user who lacks access, submit a request, and verify a pending confirmation appears and the eligible deciders are notified.

**Acceptance Scenarios**:

1. **Given** a local user opens a valid file link without access, **When** the page loads, **Then** it shows the request card and the available access levels instead of a not-found message.
2. **Given** a user has confirmed the item and selected a level, **When** they submit a request with or without a message, **Then** the request is recorded as pending, the user is told that it was sent, and no access is granted by the request itself.
3. **Given** an item ID refers to an item that no longer exists or is in the trash, **When** the user opens the request entry point, **Then** the page says that the item no longer exists.
4. **Given** a user already has access to an item, **When** they open that item's sharing details, **Then** they can request a higher access level from their existing share.

---

### User Story 2 - Decide and grant access (Priority: P1)

People who can share the item receive a request notification and an email with the requester identity, requested level, and message. A decider can approve at the requested level, approve at a lower level, or decline. Deciders can act from a notification, the Files item details, or the email. The first valid decision takes effect. Approval creates or updates the appropriate ordinary share, and the requester is notified.

**Why this priority**: Requests only solve the dead end when people with sharing authority can make a clear, timely decision.

**Independent Test**: Submit a request, decide it from each supported surface, and verify the request status, resulting access level, and requester notification.

**Acceptance Scenarios**:

1. **Given** an item has a pending request, **When** an eligible decider opens it, **Then** they can see who asked, the requested level, and the request message.
2. **Given** a pending request, **When** a decider approves at the requested or a lower level, **Then** the requester receives the approved level through the ordinary share type for their requester category.
3. **Given** a requester already has a share and asks for more access, **When** the request is approved, **Then** that share is raised to the approved level without creating a duplicate share.
4. **Given** multiple deciders receive a request, **When** one eligible decider makes a decision, **Then** that decision is final, other pending actions are dismissed or shown as already answered, and later decisions do not change the outcome.
5. **Given** a decider has a valid decision link in an email, **When** they choose an action, **Then** they can complete that decision from the email without signing in.
6. **Given** a person had Share permission when the request was created but no longer has it, **When** they try to decide, **Then** the decision is rejected and the request remains pending.
7. **Given** an ordinary sharing policy prevents a requested share, **When** a decider approves, **Then** access is not reported as granted and the requester is told that the share could not be created.
8. **Given** a decider declines a request with an optional note, **When** the decision is completed, **Then** the request is marked declined and the requester is notified.

---

### User Story 3 - Request access as an external or federated person (Priority: P2)

A person without an account on the item owner's instance can follow an item link to a public request page. They provide their name and either an email address or a Federated Cloud ID, choose an access level, and may include a message. The form is a single step. If approved, they receive an email share or a federated share, respectively. A matching automatic rule grants View access immediately.

**Why this priority**: External counsel, students, partners, and staff on other Nextcloud instances need to use the same link-first process.

**Independent Test**: Submit public requests with an email address and with a valid Federated Cloud ID; verify pending handling and each resulting share type after approval.

**Acceptance Scenarios**:

1. **Given** a visitor is not signed in and opens a valid item link, **When** the sign-in page is shown, **Then** it offers a link to request access to that same item.
2. **Given** a visitor opens the public request page, **When** they complete the one-step form with a name and exactly one supported contact identity, **Then** their request is submitted and they receive a confirmation email if it is pending.
3. **Given** an email requester is approved, **When** the decision is completed, **Then** an email share is created and the requester is notified by email.
4. **Given** a federated requester is approved, **When** the decision is completed, **Then** a federated share is created and the requester is notified.
5. **Given** a public request matches an automatic approval rule, **When** it is submitted, **Then** View access is granted immediately, the new share opens for the requester, and its link is also sent by email.
6. **Given** a federated requester belongs to a Nextcloud reachable only through a private network address, **When** they submit a request, **Then** their requester identity can be verified without weakening remote-connection protections for the whole instance.

---

### User Story 4 - Track or withdraw a request (Priority: P2)

A requester can return to a status page from a confirmation email, see whether the request is pending, approved, declined, withdrawn, or expired, review the requested level and the deciders notified, and see how their name, avatar, and message appear to deciders. The requester can withdraw a pending request. Pending requests expire after 30 days and the requester is notified.

**Why this priority**: Requesters need a reliable way to understand what happened without contacting the deciders through another channel.

**Independent Test**: Submit a request, follow its status link while signed out, withdraw it while pending, and verify the status and notification behavior; separately verify expiry.

**Acceptance Scenarios**:

1. **Given** a request has been submitted, **When** the requester follows the confirmation link, **Then** the status page displays the current state, requested level, notified deciders, and the request identity details.
2. **Given** a request is pending, **When** its requester withdraws it, **Then** it becomes withdrawn and its pending decider notifications are dismissed.
3. **Given** a request remains pending until its configured expiry, **When** it expires, **Then** it is marked expired and the requester is notified.

---

### User Story 5 - Automatically approve routine folder requests (Priority: P2)

A person who can decide on a folder can create an automatic View approval rule for local users in groups they belong to or for requesters using email addresses at specified domains. Rules apply to the folder and items inside it. Any decider of the folder can review and remove its rules.

**Why this priority**: Routine requests from known people should not wait for a manual decision while keeping automatic access limited to View.

**Independent Test**: Add each supported rule type to a folder, submit matching and non-matching requests for items within and outside that folder, and verify only matching requests within the folder are automatically granted View access.

**Acceptance Scenarios**:

1. **Given** a decider can decide on a folder, **When** they add a group or email-domain rule, **Then** the rule is listed with that folder's requests.
2. **Given** a request matches a rule on the item or an ancestor folder, **When** the request is submitted, **Then** it is approved automatically at View and the action is attributed to the rule and its creator.
3. **Given** a folder has an automatic rule, **When** any decider of the folder removes it, **Then** future matching requests require a manual decision.

---

### User Story 6 - Configure and review access requests (Priority: P2)

An administrator can control which requester categories and automatic rules are available, set how long requests remain pending, and review an audit trail of request and decision activity. Request activity is also visible to the item owner and deciders.

**Why this priority**: Administrators need to manage the feature alongside existing sharing policies, and owners and deciders need a record of how access was granted.

**Independent Test**: Change each administrator setting, verify its effect on request availability and expiry, then review Activity and the audit log after creating and deciding requests.

**Acceptance Scenarios**:

1. **Given** an administrator disables access requests or a requester category, **When** a person in that category opens or submits a request, **Then** that request flow is unavailable.
2. **Given** the feature settings are at their defaults, **When** the administrator views them, **Then** access requests and automatic rules are enabled, and external requester categories follow their corresponding sharing settings.
3. **Given** an administrator changes request expiry to a value from 1 to 90 days, **When** a request remains pending for that period, **Then** it expires and its requester is notified.
4. **Given** a request is created, decided, withdrawn, expired, or automatically approved, **When** the owner or decider reviews Activity or an administrator reviews the audit log, **Then** the event and its relevant actor, item, outcome level, and resulting share are visible.
5. **Given** public submissions from one IP address exceed 20 in an hour, **When** another submission is attempted during that hour, **Then** it is rejected with a clear retry message.
6. **Given** the item is in a group folder or external storage, **When** someone opens its request entry point, **Then** they are told to ask the folder administrator.
7. **Given** opt-in product measurement is enabled, **When** requests are created and decided, **Then** aggregate request categories, decision time, email decisions, automatic approvals, and item-link not-found rate can be measured.

## Edge Cases

- A requester already has a pending request for the same item; submitting another replaces the pending request.
- The requester asks for a level they already have; only higher-level requests are offered through the existing-share flow.
- A person included in an item's sharing rights through a group or team is a decider when those rights include Share permission.
- A person loses Share permission after a request is created; they cannot decide it afterward.
- The item owner is out of office; the person who last modified the item is also notified as a decider for that request.
- A second decider acts after a decision has already been made; the existing decision remains final.
- The item is deleted or moved to trash before the request page is opened; the page reports that the item no longer exists.
- A public submission exceeds the configured per-IP limit of 20 submissions per hour; it is rejected with a clear retry message.
- A request has no matching automatic rule, or its requester category is disabled by an administrator; it follows the enabled manual flow or is not offered.
- The item's storage is a group folder or external storage; access requests are not available for that item in this release.
- An item's ordinary sharing policy prevents the resulting share; the request is not reported as successfully granted and the requester receives an understandable outcome.

## Requirements

### Functional Requirements

- **FR-001**: A local user who cannot access a valid item opened from an item link MUST be offered a request card instead of a dead-end not-found page.
- **FR-002**: The request card and public request page MUST show the item name and type, owner's display name and avatar, path relative to the owner's files, size, last-modified date, and a 256-pixel thumbnail when available; when no thumbnail is available, they MUST show the item type icon.
- **FR-003**: The login page MUST offer a request-access link for a sign-in redirect to an item link, preserving the same item as the public request target.
- **FR-004**: A request page for an item that does not exist or is in the trash MUST state that the item no longer exists.
- **FR-005**: A requester MUST be able to request View (read), Edit (read, update, create, and delete), or Edit & share (Edit plus sharing) access and optionally provide a message of no more than 1,000 characters. For files, Edit includes read and update.
- **FR-006**: A requester MUST have no more than one pending request per item; a new request for that item MUST replace the existing pending request.
- **FR-007**: Pending requests MUST expire after the configured expiry period, which defaults to 30 days, and requesters MUST be notified of expiry.
- **FR-008**: A user who already has access MUST be able to request a higher level from their existing share; approval MUST raise that share to the approved level.
- **FR-009**: A person without an account MUST provide a name and email address; a federated requester MUST provide a name and Federated Cloud ID.
- **FR-010**: The public request form MUST collect the required identity, requested level, and optional message in one step.
- **FR-011**: Deciders MUST include the item owner and all people whose direct or group-based access to the item includes Share permission; eligibility MUST be checked again when a decision is made.
- **FR-012**: If the owner is out of office when a request is created, the person who last modified the item MUST also receive the request as a decider.
- **FR-013**: Deciders MUST be notified through the instance notification system and email with the requester identity, requested level, and message.
- **FR-014**: A decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note from notifications, the Files item details, or email.
- **FR-015**: An email decision MUST be completable without requiring the decider to sign in.
- **FR-016**: The first valid decision MUST determine the outcome; other deciders MUST be shown that the request has already been answered and their pending notifications dismissed.
- **FR-017**: When approved, a request MUST create or update an ordinary share appropriate to the requester: a user share for a local user, an email share for an email requester, and a federated share for a Federated Cloud ID.
- **FR-018**: Federated request identity verification MUST support reachable Nextcloud instances on private network addresses without requiring administrators to weaken remote-connection protections for the whole instance.
- **FR-019**: Resulting shares MUST follow the instance's existing sharing policies and be visible to the owner among their ordinary shares.
- **FR-020**: Local requesters MUST be notified in the instance; email and federated requesters MUST be notified by email. Email requesters MUST receive the resulting share link when approved.
- **FR-021**: Every requester MUST receive a confirmation email linking to a status page that can be viewed without signing in.
- **FR-022**: The status page MUST show the request state, requested level, notified deciders, and the requester identity details as presented to deciders.
- **FR-023**: A requester MUST be able to withdraw a pending request; withdrawal MUST dismiss pending decider notifications.
- **FR-024**: A decider MUST be able to add folder rules that automatically approve View requests from local users in specified groups they belong to or from email requesters at specified domains.
- **FR-025**: Folder rules MUST apply to items in that folder and its descendants. Matching requests MUST be approved immediately at View, and the action MUST identify the rule and its creator.
- **FR-026**: Any decider of a folder MUST be able to view and remove its automatic approval rules.
- **FR-027**: Public request submissions MUST be limited to 20 submissions per IP address per hour.
- **FR-028**: Administrators MUST be able to enable or disable access requests, requests from people without accounts, requests from other Nextcloud servers, and automatic approval rules. Access requests and automatic approval rules default to enabled; requests from people without accounts and other Nextcloud servers default to enabled when the corresponding sharing feature is enabled.
- **FR-029**: Administrators MUST be able to configure request expiry from 1 to 90 days, with 30 days as the default.
- **FR-030**: Request creation, decisions, withdrawal, expiry, automatic approvals, and rule additions or removals MUST appear in Activity for the owner and deciders and in the administrator audit log, with the responsible person or rule and the outcome level shown where relevant.
- **FR-031**: The administrator audit log MUST identify requester type and identifier, item, requested and granted level where relevant, decider or rule attribution, and resulting share where relevant.
- **FR-032**: Opt-in product metrics MUST measure request counts by requester category, median decision time, decisions made from email, automatic approval share, and the rate of item links that end in a not-found state.
- **FR-033**: Requests MUST NOT be available for items in group folders or external storage in this release; the requester MUST be told to ask the folder administrator.
- **FR-034**: Creating or submitting a request MUST NOT itself grant access to the requested item.

### Key Entities

- **Access request**: A request by a local, email, or federated person for a specific access level on an item, including identity, optional message, lifecycle state, decision, and any resulting share.
- **Decider**: A person allowed to act on a request because they own the item, have Share permission, or are included under the stated out-of-office rule.
- **Automatic approval rule**: A folder-level rule that matches a specified local group or email domain and grants View access to matching requests.
- **Share**: The ordinary access grant created or upgraded when a request is approved.
- **Request status**: The request's current state: pending, approved, declined, withdrawn, or expired.

## Success Criteria

### Measurable Outcomes

- **SC-001**: A local user can submit a request from opening an item link in under 30 seconds in a usability test.
- **SC-002**: A person without an account can submit a request in one form step without signing in.
- **SC-003**: At least 90% of test participants can identify the item they are requesting from the request card before submitting.
- **SC-004**: At least 90% of valid requests receive a requester-visible outcome: a decision or expiry status, with notifications delivered to the requester category.
- **SC-005**: The share of item-link opens ending in a not-found state falls from the stated baseline of approximately 7% to below 2% after rollout.
- **SC-006**: Every test request and resulting decision, withdrawal, expiry, or automatic approval can be found in the relevant Activity stream and administrator audit log.
- **SC-007**: A decider can make a valid approve or decline decision from an email on a phone without signing in.

## Assumptions

- The feature is enabled by default in the target release; administrators retain control through the described settings.
- Declined requesters may submit a new request immediately; no cooldown is introduced for this release.
- An email-domain rule matches the domain portion of an email address without regard to letter case; a local group rule matches current group membership when the request is submitted.
- Existing sharing policies, including any expiry, password, and group restrictions, continue to govern shares created from requests.
- The request card is the only item information disclosed before access is granted; it includes the explicitly requested details and thumbnail but does not permit opening or browsing the item.
- A public request that does not qualify for automatic approval remains pending until a decider acts or the request expires.
- No navigation badge or separate request inbox is introduced; requests are surfaced through notifications, email, and item details.
- Multi-step administrator approval and non-file resources remain outside this feature.
