<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Existing checkout (detached HEAD)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Access Requests for Files and Folders, PRD v0.6, 1 December 2026. Target release is Nextcloud 36, with a design-partner beta from 14 January 2027 and feature freeze on 18 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask from a colleague’s link (Priority: P1)

Mia opens an internal file link from Talk. She can ask for the access she needs without finding the owner through another channel.

**Why this priority**: This replaces the most common dead end and delivers a complete local sharing workflow.

**Independent Test**: Give Mia an internal link to an unshared file, submit an Edit request, and have an eligible colleague answer from a notification.

**Acceptance Scenarios**:

1. **Given** Mia has no access, **when** she submits her level and optional note, **then** the card confirms receipt, shows a pending request and offers withdrawal. Her file permissions remain unchanged.
2. **Given** two colleagues can decide, **when** one approves View and the other subsequently chooses Edit, **then** Mia receives View, both notifications close and the second colleague sees who answered.
3. **Given** Mia withdraws before either colleague answers, **when** she returns to her status page, **then** she sees “Withdrawn” and neither colleague can grant access through that request.

### User Story 2 - Upgrade an existing share (Priority: P2)

Jonas can read a budget spreadsheet. He asks for permission to edit from his own share entry.

**Why this priority**: The recipient can continue working with the same share and the owner can maintain it in one place.

**Independent Test**: Start with a direct View share, approve an upgrade, and check both editing and the owner’s share list.

**Acceptance Scenarios**:

1. **Given** Jonas can only view the file, **when** he asks for Edit & share and receives Edit, **then** he can edit using the existing share and cannot reshare.
2. **Given** the owner declines with a note, **when** Jonas checks the outcome, **then** he sees the note and retains View.

### User Story 3 - Request from outside the instance (Priority: P2)

External counsel and subcontractors follow the link below the login form. A project manager can decide from a phone without signing into Files.

**Why this priority**: External collaboration depends on delivering a share the intended recipient can actually use.

**Independent Test**: Submit once as an email recipient and once as a remote Nextcloud user. Decide by email and open each resulting share as its intended recipient.

**Acceptance Scenarios**:

1. **Given** email sharing is enabled, **when** counsel submits a name and email address from the public card, **then** the form confirms receipt and the mailbox receives a private status link.
2. **Given** an eligible decider receives the email, **when** they deliberately approve View, **then** the recipient receives an email share subject to normal password and expiry policies.
3. **Given** a subcontractor supplies a valid Federated Cloud ID on an approved partner server, **when** the owner grants Edit, **then** the subcontractor receives a normal federated share at that level.

### User Story 4 - Automate routine folder requests (Priority: P3)

A folder’s sharers can grant routine View requests for known groups and firms while retaining control over editing.

**Why this priority**: Automation reduces waiting once the manual decision flow is available.

**Independent Test**: Configure a group rule and a domain rule on a folder and submit matching and nonmatching requests for a child file.

**Acceptance Scenarios**:

1. **Given** a matching local group member, **when** they request View, **then** they immediately receive View and Activity identifies the rule creator.
2. **Given** a visitor has demonstrated control of a matching email address, **when** View is automatically granted, **then** the share opens in the same tab and a copy goes to that address.
3. **Given** another decider removes the rule, **when** a new matching request arrives, **then** it awaits a manual decision.

### Edge Cases

- A deleted or trashed item cannot be requested or approved. A requester entitled to know the item existed sees “This item no longer exists”. Other callers see the same generic response for missing and undisclosed items.
- Group folders and external storage are excluded. Show “Ask the folder administrator” where the requester may see that information.
- A replaced request’s old actions cannot affect its replacement. Concurrent withdrawal, expiry and decisions produce exactly one terminal outcome. A failed share operation must never be reported as approval.
- Losing sharing authority, deleting an item or disabling a share type while a request is pending prevents a subsequent grant. A failed remote profile lookup supplies no evidence of identity and confers no permissions.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Existing numeric internal links must open the item for authorized users and offer the local request card to signed-in users lacking access. For signed-out visitors, the login page for such a link must offer “Don’t have an account here? Request access” for the same item when a public requester type is enabled.
- **FR-002** Both cards must support the item name, type icon, owner display name and avatar, owner-relative folder path, size, last-modified date and a 256 px thumbnail with type-icon fallback. Display only details the visitor is authorized to see, including when a preview is opened separately. A generic card must still allow a request from the link without confirming an undisclosed item exists.
- **FR-003** Offer View (read), Edit (read and update for files, also create and delete for folders), and Edit & share (Edit plus Share). Accept an optional message of up to 1,000 characters. Reject longer messages before submission.
- **FR-004** Local requests must use the signed-in identity. The single public form must accept a name, either an email address or a Federated Cloud ID, level and optional message. Treat supplied names as self-reported. Verify recipient identity before exposing any private status, share or content to the visitor.
- **FR-005** Each requester may have one pending request per item. A subsequent submission from the same verified requester replaces it. Confirm receipt and email each requester a link to the common status page, usable without a local login.
- **FR-006** Show pending, approved, declined, withdrawn or expired status, level requested, notified deciders’ display names, and the name, avatar and message as presented to deciders. Show decided level or decline note when applicable. Allow the requester to withdraw while pending and dismiss all outstanding decision notifications.
- **FR-007** Notify the requester when a pending request expires. Default expiry is 30 days from submission. Once the configured interval elapses, decisions must no longer grant access.
- **FR-008** A recipient with a direct share can request levels above current access from their sidebar entry. Approval must raise only that recipient’s existing share, without duplicates, permission loss or changes to other recipients.
- **FR-009** Notify the owner and each distinct person currently entitled to share, including direct recipients and eligible group and team members. Recheck authority over the item and granted level at decision time. During the owner’s active absence, include the most recent modifier when eligible, using version authorship then change activity if available.
- **FR-010** Each decider must receive an in-app notification and email showing the item, requester name and avatar (or fallback), message and level. Offer approve as requested, approve as View and decline. The Files sidebar Requests section must list pending requests, offer the same actions, and allow any eligible level up to the requested level, initially selecting the requested level. Decline may include a note.
- **FR-011** Email must support a deliberate mobile decision without local login. Opening or previewing a message or link alone must leave the request pending. Decision authority must be specific to its recipient, request and allowed action. A requester’s status link must confer no decision authority. Attribute the outcome to the authorized decider.
- **FR-012** The first valid decision must determine the outcome. Dismiss remaining notifications and identify the answering decider to other eligible deciders following stale email actions. Notify local requesters in-app and external requesters by email. Send the decision email with a status link and, for email approval, the share link.
- **FR-013** Create an ordinary owner-managed user, email or federated share according to recipient type. The owner can inspect, edit and revoke it in Sharing. Preserve instance sharing restrictions, enforced expiry and password policies. The deciding person’s subsequent loss of access alone must not invalidate the share.
- **FR-014** Folder deciders may add inherited rules for View requests from verified local members of groups the creator belongs to, or verified email recipients at an exact specified domain. Show rules in Requests → Rules. Any current folder decider may remove them. Evaluate current membership, folder ancestry and creator authority at grant time.
- **FR-015** A matching View request must receive View immediately upon identity verification. Record automatic approval and the rule creator. Email the share link to email recipients and open it in the same tab if the visitor has verified that mailbox. Higher-level requests remain pending for a manual decision.
- **FR-016** Federated requests must support partner instances, including administrator-designated private VPN partners, without requiring instance-wide private network access. Display remote profile names and avatars from approved destinations when available. Apply the same destination restrictions to redirected profile images. Missing avatars use a fallback.
- **FR-017** Sharing administrators must be able to disable all requests, email requests, federated requests or automatic approvals, and set expiry to 1–90 days inclusive. Master and automatic approval default on. Email and federation default on only with their corresponding sharing capability and always require that capability. Enforce a public submission limit of 20 per IP per hour.
- **FR-018** Record creation, manual and automatic approval, decline, withdrawal, expiry, and rule addition/removal in owner and authorized decider Activity and the admin audit log. Identify actor, automatic rule and creator where applicable. Audit entries must include applicable requester type and identifier, item ID and path, requested/granted levels, decider and resulting share identifier.
- **FR-019** Opt-in reporting must measure request counts by requester type, median time to decision, proportion of decisions made by email, proportion of requests approved automatically and the percentage of internal link opens ending in “not found”.

### Key Entities

- **Item** — A file or folder with a stable internal link, owner, location, sharing permissions and permitted card details.
- **Access request** — One requester’s identity and displayed profile, item, desired level, message, submission time, status, decision time and outcome. An approval refers to its resulting or upgraded share.
- **Decider** — A person with current sharing authority. The notified recipients at creation remain part of the request history even if authority subsequently changes.
- **Folder rule** — A folder, creator, creation time and eligible group or domain. An automatic decision identifies its matching rule.
- **Share** — The owner-managed grant identifying the recipient, item and approved permissions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In design-partner testing, at least 90% of participants in each requester group submit from an eligible link in under 30 seconds without assistance. Measure submission separately from mailbox verification or decision time.
- **SC-002** On opted-in instances, fewer than 2% of internal file-link opens end in “not found” after rollout, against the PRD baseline of approximately 7%. Compare equal 30-day windows before and after enablement.
- **SC-003** In acceptance testing, all three decision surfaces yield the chosen outcome. Every approved requester type receives a usable share at the approved level. Each upgrade leaves exactly one direct share and each competing decision produces exactly one outcome.
- **SC-004** In partner testing, at least 90% of deciders correctly identify who is requesting which level and complete their intended decision on a phone without assistance.
- **SC-005** For every lifecycle and rule event in the acceptance scenarios, an administrator can trace the item and outcome, including the responsible decider or rule for every approval.

## Assumptions

- Release 36 covers ordinary files and folders in Files & Sharing. Public-link behavior, non-file resources, a separate inbox and multi-step or administrative approvals are outside scope. Administration chains and decider-defined share expiry are deferred. Existing share expiry policy applies. Pending counts appear in notifications only. A declined requester can submit again immediately under the normal limits.
- The numeric link identifies the requested item but does not authorize disclosure of private metadata, thumbnails or existence. The full identification card requires prior permission for the details displayed. This narrows the PRD’s proposed pre-access preview.
- A typed email address alone cannot qualify a browser for a domain-based grant. The form remains one step. A visitor without prior mailbox verification follows an emailed verification link before opening the share. A private status link is scoped to one requester’s status and withdrawal. Support can correlate communications by a common request reference.
- The last modifier’s role during absence depends on current sharing permission. Group-wide access cannot be raised on behalf of one member. If the recipient has only inherited access, an approved upgrade uses an individual share.
- Private federation partners require a destination approved by the administrator. Federated confirmation and decision mail require a verified contact mailbox supplied by the partner or separately verified by the requester. A Cloud ID alone is not a mailbox.
- Availability of mail, notifications, ordinary sharing, remote identity information, absence information, Activity and audit recording depends on the corresponding instance capabilities. Missing optional profile or absence information does not prevent ordinary local review.
- The 90% usability thresholds and 30-day comparison windows are beta evaluation assumptions. Production measurement is opt-in.
