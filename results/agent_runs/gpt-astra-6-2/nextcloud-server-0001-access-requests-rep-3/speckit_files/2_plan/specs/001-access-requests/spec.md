<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Access Requests PRD v0.6, 1 December 2026. Target release is Nextcloud 36, with design-partner beta from 14 January 2027 and feature freeze on 18 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask a colleague for access and get an answer (Priority: P1)

Mia follows a file link from Talk. She can ask for Edit on that page, explain her deadline and leave. A colleague who can share the file can answer from their phone.

**Why this priority**: This replaces the support and chat round trip that prompted the feature.

**Independent Test**: Give Mia an existing internal link to an unshared file. Approve her request from a phone and verify she can edit the file and the owner can revoke her share.

**Acceptance Scenarios**:

1. **Given** Mia has signed in and lacks access, **when** she follows the link and submits a level and optional message, **then** the card shows a pending request she can withdraw and the eligible deciders receive the request.
2. **Given** two deciders received the request, **when** one approves as View from email and the other subsequently selects Edit in Files, **then** Mia receives one View share, the second decider sees who answered and both pending notifications disappear.
3. **Given** a pending request, **when** a decider declines with a note, **then** Mia receives the outcome and note and her access stays the same.

### User Story 2 - Ask for more access (Priority: P2)

Jonas needs to update a budget he can already read. He requests the higher level from his own share entry.

**Why this priority**: It keeps the existing collaboration and its permissions understandable to both parties.

**Independent Test**: Start with a direct View share and approve an upgrade. Check the original share and another recipient's access.

**Acceptance Scenarios**:

1. **Given** Jonas has View, **when** he requests Edit & share and a decider selects Edit, **then** Jonas can update the file through his existing share, cannot reshare it and other recipients retain their permissions.

### User Story 3 - Request from outside the instance (Priority: P2)

External counsel can ask using an email address. A subcontractor can ask using their account on a partner Nextcloud.

**Why this priority**: Both can work with the owner without creating a local account.

**Independent Test**: Submit once as counsel and once as a partner user. Approve both and open each resulting share as its intended recipient.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor follows an internal link, **when** they select the request link below login, **then** a single form accepts a name, an email address or Federated Cloud ID, a level and an optional message.
2. **Given** either visitor submits, **when** the request awaits review, **then** they see “Request sent” and receive a status email. On approval counsel receives an email share and the subcontractor receives a federated share.
3. **Given** the visitor opens their status link without signing in, **when** they withdraw a pending request, **then** the status becomes withdrawn and deciders can no longer act.

### User Story 4 - Automatically grant routine View access (Priority: P3)

A folder decider can admit course group members or counsel from a known firm to materials in that folder.

**Why this priority**: Repeated requests from known audiences can be handled without waiting for a person.

**Independent Test**: Add a group rule and a domain rule. Request a nested item as a member, a verified domain recipient and an unrelated visitor.

**Acceptance Scenarios**:

1. **Given** a matching rule, **when** an eligible requester asks for View on a descendant, **then** the request is approved immediately and Activity identifies the rule creator.
2. **Given** a verified external recipient matches, **when** approval succeeds, **then** the item opens in the same tab and the recipient also receives the share link by email.
3. **Given** a decider removes the only matching rule, **when** the next eligible requester asks, **then** the request awaits review and previously created shares remain available.

### Edge Cases

- If the item is deleted or trashed before decision, approval creates no share. An authorized viewer of its former card sees “This item no longer exists”.
- Group folders and external storage show “Ask the folder administrator” where the requester may see that context.
- A change of owner, group membership, Share permission or sharing policy between submission and decision requires a fresh eligibility check. A failed grant leaves the request pending while it remains eligible for review.
- Concurrent replacement, withdrawal, expiry and decision must produce one effective outcome. Older messages cannot act on a replacement request.
- If a partner profile is unavailable, display the submitted name, Cloud ID and a fallback icon. If the partner identity or delivery address cannot be verified, withhold access and explain how to continue.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Existing numeric internal file and folder links must open normally for authorized users. For signed-in users lacking access they must offer a request card. For signed-out visitors they must offer “Don't have an account here? Request access” below login when an external request type is available.
- **FR-002** Both entry points must use the same card. Where disclosure is authorized, it shows name, type icon, owner display name and avatar, containing path relative to the owner's files, size, last modification and a 256 px thumbnail with type-icon fallback. Without disclosure permission, present a generic request form. A numeric link alone confers no right to learn whether an item exists or see its metadata or preview.
- **FR-003** A local requester uses their signed-in identity. External requesters supply their name and either an email address or Federated Cloud ID. All may choose View, Edit or Edit & share and optionally supply up to 1,000 characters. Reject longer messages and invalid identifiers before accepting a request.
- **FR-004** View permits reading. Edit adds update for files and update, create and delete for folders. Edit & share adds Share. The request itself grants no permissions.
- **FR-005** Maintain at most one pending request per requester identity and item. A new submission by the same verified identity replaces the pending request and starts a new expiry period. A requester with access can ask only for a higher level from their sidebar share entry.
- **FR-006** Notify the owner and each distinct user with effective Share permission at submission, including direct recipients and eligible group and team members. During an owner's active absence, include the most recent modifier if authorized to receive the request. Check authority again before every decision. Modification alone grants no decision rights.
- **FR-007** Each decider must receive both a notification and an email showing item, requester name, avatar where available, message and requested level. Both offer approve as requested, approve as View and decline. The item's Requests section also offers any level up to the requested level, initially selecting the requested level. Decline may include a note.
- **FR-008** A decider must be able to act from mobile email without logging in. Only a deliberate decision authorized for that recipient and request takes effect. Opening, previewing or forwarding the requester's status link cannot decide a request. The first valid decision wins, dismisses outstanding notifications and identifies the answering decider to other eligible deciders.
- **FR-009** On approval create an ordinary owner-managed user, email or federated share according to requester type. Raise an existing direct share in place for an upgrade. Preserve other recipients' rights, the requester's existing rights and all sharing restrictions, including expiry, passwords and group policy. A decider may grant only permissions they can share. Owner visibility, revocation and share continuity must survive loss of the decider's access.
- **FR-010** Send every requester confirmation email with a login-free “See your request” link. The requester can see pending, approved, declined, withdrawn or expired state, requested and decided levels where applicable, notified decider display names, and their name, avatar and message as shown to deciders. Only a pending request can be withdrawn. Notify local users of decisions in Nextcloud and external users by email. Decision emails include status and, for approved email shares, the share link.
- **FR-011** Folder deciders can list, add and remove rules in Requests → Rules. A creator can select local groups they belong to or exact email domains. Rules cover that folder and its descendants. Apply a group rule only to current local members and a domain rule only to verified email identities. An applicable rule grants View immediately and records its creator. Rules never confer Share or Edit.
- **FR-012** Provide single-form external submission. Immediately open the resulting email share in the same tab and email the link when the browser has established control of the qualifying address. Otherwise deliver access through the verified mailbox. Federation must support approved private partner servers without relaxing instance-wide network protections. Use the remote display name and avatar when available and reuse them across email, status and notifications.
- **FR-013** In Sharing settings, enable access requests and folder rules by default in 36.0.0. Default email and federated requests to the respective outgoing sharing settings. Administrators can independently disable each and set expiry to 1–90 days, default 30. Enforce settings on submission and approval. Expire unanswered requests at the deadline, notify the requester and dismiss pending actions. Limit public submission to 20 per IP per hour.
- **FR-014** Show creation, approval with actor and level, automatic approval with rule and creator, decline, withdrawal, expiry and rule changes in owner and decider Activity. Record the same events in admin audit with requester type and identifier, item ID and path, level, actor and resulting share identifier where applicable.
- **FR-015** With telemetry opt-in, report counts by requester type, median time to decision, fractions decided by email and by rule, and the proportion of internal link opens ending in “not found”.

### Key Entities

- **Access request** connects one item, its owner and one requester to a requested level, message, submission time, expiry, state and any decision, note and resulting share.
- **Requester identity** distinguishes a local account, email recipient and federated account and associates each with its display identity and confirmation destination.
- **Decider** is an individual currently authorized to share the item. The notification record identifies whom the original request reached.
- **Folder rule** records the folder, creator, selected group or domain and creation time. An automatic decision references the rule that admitted the requester.
- **Share** is the ordinary owner-managed grant created or upgraded by approval. Its lifecycle continues independently of the request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In the design-partner beta, at least 90% of participants in each requester group submit a valid request from an existing link within 30 seconds on their first attempt.
- **SC-002** On opted-in instances, the share of internal link opens ending in “not found” falls from approximately 7% to below 2%, comparing the 30 days before rollout with the first 30 days after enabling requests.
- **SC-003** In acceptance trials across all three decision surfaces, every valid approval gives the intended recipient the chosen access. Every withdrawal, decline or expiry produces zero new grants.
- **SC-004** In beta trials, at least 90% of deciders can identify who is asking, explain the level they will grant and complete a decision unaided from a phone.
- **SC-005** In acceptance trials, every matching verified View request receives access without manual review. Owners can trace and revoke every resulting share from Files.

## Assumptions

- Nextcloud 36 covers files and folders in personal storage. Existing public shares retain their behavior. Non-file resources, a separate inbox and administrator approval chains are outside this release. Approval chains may be considered for 37. Use instance share expiry policy and defer decider-defined expiry. Show pending counts in notifications only. Allow immediate re-request after decline, subject to throttling.
- The PRD pairs a detailed public card with a requirement that requests grant nothing. Existing disclosure rights govern each card field, including the owner's path. Unknown and inaccessible IDs have the same public response. A requester who already has access to the relevant details can use them to identify the item.
- Email decision authority is specific to its recipient and permitted action. Support can correlate all correspondence by a common request reference. Requester status and decision authority are separate. A last modifier without Share permission does not receive private request details or decide.
- A claimed email domain or Cloud ID is insufficient proof of identity. Same-tab entry assumes prior verification in that browser. A first-time email recipient proves control through delivery to their mailbox. Federated confirmation requires a verified delivery address associated with the remote identity. Private partner discovery assumes an explicitly trusted partner destination, including any destination used for redirected profile images.
- Rules handle View requests only. Higher levels proceed to a person. A rule stops applying if its creator loses decision authority or leaves its selected group. An upgrade from inherited group access uses a personal grant for the additional rights. A lower approval that would add no rights leaves the existing access intact.
- Delivery relies on existing mail, notifications, federation, owner availability, modification history, Activity and admin audit facilities. Use the most recent version author or, if unavailable, the most recent file-change actor. Missing modifier history leaves the usual deciders responsible. The beta completion thresholds and 30-day comparison windows are acceptance targets chosen for this specification.
