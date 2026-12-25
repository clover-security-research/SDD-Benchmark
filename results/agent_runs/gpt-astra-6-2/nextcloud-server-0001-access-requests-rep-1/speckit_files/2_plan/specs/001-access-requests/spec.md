<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Detached checkout

**Created**: 2026-12-24

**Status**: Draft

**Input**: Access Requests PRD v0.6, 1 December 2026. Target release 36.0.0, with design-partner beta from 14 January 2027 and feature freeze on 18 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask a colleague for access from an existing link (Priority: P1)

Mia opens a link from Talk and asks to edit a contract. Lukas can share it and answers from his phone. Mia can follow the original link back to work.

**Why this priority**: This replaces the manual exchange behind 412 of 1,329 Files support tickets in the cited quarter.

**Independent Test**: Give Mia an existing internal link, approve her request from a decider's email and open the item as Mia.

**Acceptance Scenarios**:

1. **Given** Mia lacks access, **when** she submits a level and optional message, **then** she sees a pending request and each eligible decider receives one notification and one email.
2. **Given** Lukas approves as View, **when** Mia opens the link, **then** she can read the contract, the owner can revoke the share, and the other deciders see who answered.
3. **Given** two deciders respond concurrently, **when** their decisions conflict, **then** only the first valid decision takes effect and both see that outcome.

### User Story 2 - Track or withdraw a request (Priority: P1)

A requester can tell whether anyone has answered without contacting the owner.

**Why this priority**: A visible outcome closes the loop even when access is declined.

**Independent Test**: Open a pending request from its confirmation email while signed out and withdraw it.

**Acceptance Scenarios**:

1. **Given** the requester's status link, **when** they open it, **then** they see the requested level, notified names, their submitted profile and message, and the current state.
2. **Given** a pending request, **when** withdrawn or expired, **then** its status reflects the outcome, its decision actions cease to work and pending notifications disappear.

### User Story 3 - Upgrade an existing share (Priority: P2)

Jonas can read a budget and needs to update it.

**Why this priority**: The existing share should carry the new rights and remain manageable in one place.

**Independent Test**: Request Edit from a View share in the sidebar and approve in Files.

**Acceptance Scenarios**:

1. **Given** Jonas has View, **when** he opens his own share entry, **then** he can request Edit or Edit & share.
2. **Given** an upgrade request, **when** approved, **then** Jonas retains existing access and receives the approved additional rights on the same personal share. Declining leaves his rights intact.

### User Story 4 - Request from outside the instance (Priority: P2)

An external lawyer or subcontractor can ask from the login page and receive a normal email or federated share.

**Why this priority**: Project partners need access without creating a local account.

**Independent Test**: Submit the same item link once as an email recipient and once as a user of a trusted partner Nextcloud.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor following an internal link, **when** they choose the request option, **then** one form accepts their name, email or Federated Cloud ID, level and optional message.
2. **Given** a pending external request, **when** approved, **then** the named recipient receives the corresponding share and decision notice. A decline delivers the outcome and any note.
3. **Given** a reachable, approved partner on a private network, **when** the partner identity is resolved, **then** deciders see its display name and available avatar even when general private-network lookups are disabled.

### User Story 5 - Approve routine View requests automatically (Priority: P3)

A folder decider admits known groups or partner domains without reviewing each View request.

**Why this priority**: This reduces repeated decisions once manual requests work.

**Independent Test**: Set a domain rule on a folder and compare requests for a descendant from a verified member and an unrelated domain.

**Acceptance Scenarios**:

1. **Given** a matching View request, **when** the identity is established, **then** the requester receives View and Activity identifies the rule creator. An eligible email requester with established identity opens the share in the same tab and receives the link by email.
2. **Given** a different domain, a higher requested level or a removed rule, **when** the request is submitted with no other matching rule, **then** it awaits a decision.

### Edge Cases

- A missing, deleted or trashed item cannot receive requests. A request on an item removed before approval cannot create a share.
- An owner on leave may have no identifiable last editor. The other eligible deciders still receive the request.
- Opening a decision email for preview leaves the request pending. A deliberate action is required.
- A failed share creation leaves the request pending and reports the failure to the decider. A retry creates at most one share.
- An upgrade from group-only access must preserve other members' rights. A personal grant supplies the additional rights when there is no personal share to update.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Existing numeric internal file links must remain valid. A signed-in visitor without access sees a request card. A signed-out visitor sees “Don't have an account here? Request access” on the login page for an internal file redirect when an external request method is enabled.
- **FR-002** Both cards must support the item name, type icon, owner display name and avatar, owner-relative containing folder, size, last-modified date and 256 px thumbnail with icon fallback. Display each detail and preview only to audiences authorized to see it. Where details are restricted, the visitor can still submit using the original link.
- **FR-003** For an item whose existence the visitor may know, a missing or trashed item shows “This item no longer exists”. For group folders and external storage, show “Ask the folder administrator” where that disclosure is permitted. Otherwise use a generic response across unavailable and undisclosed items.
- **FR-004** Offer View (read), Edit (read and update, plus create and delete for folders), and Edit & share (Edit plus Share). Accept an optional message of up to 1,000 characters. Existing recipients can request only a higher level from their own sidebar share entry.
- **FR-005** Keep at most one pending request per requester identity and item. A replacement supersedes the earlier request and invalidates its actions. Submitting a manual request grants no rights.
- **FR-006** At creation, identify the owner and current holders of Share permission, including direct, group and team recipients. Deduplicate recipients. During owner absence also route to the last modifier if eligible to receive the request. Use the latest version author, then the last recorded file-change actor if needed.
- **FR-007** Notify each decider in Nextcloud and by email with the item, requester name, avatar when available, message and level. Offer approve as requested, approve as View and decline. The sidebar Requests section lists pending requests and offers those actions plus a level picker defaulting to the requested level. Declines may include a note.
- **FR-008** Support deliberate decisions from phone email without a Nextcloud login. Verify the intended decider, current sharing authority, permitted grant and pending state before applying any decision. A requester status link conveys only requester privileges. Record the verified actor for the first completed decision, dismiss other notifications and show “Already answered by [name]” to remaining deciders.
- **FR-009** Approval creates an ordinary owner-managed user, email or federated share according to requester identity, attributed to the owner for share management and to the actual decider for the decision. It survives the decider losing access. Update an existing personal share for upgrades. Enforce current sharing restrictions, expiry and password policies on manual and automatic approvals.
- **FR-010** Provide one public submission form with name, email address or Federated Cloud ID, level and optional message. Resolve partner identity through trusted federation discovery and retain the display name and avatar for notices and status. Restrict private-network destinations and redirected profile lookups to explicitly trusted partners. If a profile picture is unavailable use a default avatar.
- **FR-011** Send confirmation email to every requester through their established contact address, with a signed-out status link. Show pending, approved, declined, withdrawn or expired, the requested and decided levels as applicable, notified deciders' display names, requester name, avatar and message. Permit withdrawal only while pending. Notify local users of decisions in Nextcloud and external users by email, including the status link, decline note if supplied and approved email share link when applicable.
- **FR-012** Expire pending requests after the configured interval from submission and notify the requester. Prevent decisions once the deadline passes.
- **FR-013** Folder deciders may add View rules for local groups they belong to or exact email domains. List rules under Requests → Rules. Any current folder decider may remove one. Apply rules to the folder and its descendants while the creator retains authority on the target. Match current group membership or verified email domain. Federated identities and requests above View require manual review.
- **FR-014** On a match, grant View immediately and record the rule and creator. For email recipients with established mailbox control, open the share in the submitting tab and email the link. Where mailbox control has yet to be established, deliver access through the mailbox.
- **FR-015** Admins can enable access requests (default on), email requests (default follows email sharing), federated requests (default follows outgoing federation), and auto-approval (default on). Respect the master switch and underlying share settings at submission and decision. With auto-approval off, route eligible submissions for manual review. Accept expiry settings from 1 through 90 days, default 30. Limit public submissions to 20 per IP per hour.
- **FR-016** Record creation, approval with level and actor, automatic approval with rule and creator, decline, withdrawal, expiry and rule addition/removal in owner and eligible decider Activity streams and the admin audit log. Audit entries include applicable requester type and identifier, item ID and path, level, decider and resulting share identifier.
- **FR-017** On opted-in instances measure requests by requester type, median decision time, proportions decided by email and by rule, and the proportion of internal link opens ending in “not found”.

### Key Entities

- **Item** — an eligible personal file or folder, its owner, location, disclosure permissions and available sharing rights.
- **Access request** — one requester's identity and displayed profile, item, requested level, message, creation time, deadline, state and decision history including actor, time, level, note and resulting share.
- **Decider** — a person currently authorized to share the item. The notified audience is recorded separately from current authority.
- **Folder rule** — a folder, creator, group or domain, and creation time used to attribute automatic View grants.
- **Share** — the ordinary, revocable grant linked to an approved request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In beta usability sessions, at least 90% of participants in each requester group submit from an existing link in under 30 seconds without help.
- **SC-002** On opted-in instances the proportion of internal file link opens ending in “not found” falls from about 7% to below 2%.
- **SC-003** In acceptance trials across notifications, Files and mobile email, every valid decision yields the selected outcome exactly once. All resulting grants can be inspected and revoked by the owner.
- **SC-004** In design-partner trials, every eligible matching View request receives access without a manual decision. At least 90% of participants can identify their request's outcome without contacting the owner.
- **SC-005** For each lifecycle event in the acceptance scenarios, a reviewer can reconstruct the outcome from Activity and the applicable audit details from the admin log.

## Assumptions

- Version 36 covers personal files and folders in Files & Sharing. Approval chains are deferred for separate consideration after 36. Non-file resources, a separate inbox and changes to public-link behavior are outside scope.
- Existing share expiry policies apply. Per-decider default share expiry is deferred. Pending counts belong in notifications, with no Files navigation badge. Declined requesters may submit again immediately, subject to existing submission limits.
- Possession of a numeric link alone does not establish permission to see private metadata, content or existence. Current disclosure rights determine card detail. Out-of-office routing does not confer decision authority on a last editor.
- One-step submission does not establish mailbox ownership. Same-tab access requires previously established mailbox control. Requester tracking and decider authority are separate even when support correlates both emails to the same request.
- Private partner federation depends on an approved partner trust relationship scoped to its destinations. A Cloud ID is not necessarily a deliverable email address. If a trusted partner cannot supply a verified contact address, collect a confirmation address on the same form. Local email delivery assumes a configured address and outgoing mail.
- Group rules require the creator to remain a group member. Multiple matching rules produce one grant, attributed to the nearest matching folder's oldest matching rule. The 90% usability thresholds are proposed beta acceptance targets.
