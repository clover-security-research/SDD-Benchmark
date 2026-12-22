<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: No feature branch configured. The checkout is at detached HEAD.

**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Access Requests for Files and Folders PRD, draft v0.6, targeting Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a file link (Priority: P1)

A signed-in colleague opens an existing file or folder link and requests the access needed to work on it.

**Why this priority**: The existing link becomes the starting point for resolving the access problem.

**Independent Test**: Open an eligible link as a local user without access, submit a request and inspect its pending state.

**Acceptance Scenarios**

1. **Given** an eligible link and no item access, **when** a colleague opens it, **then** the page offers a request form with View, Edit and Edit & share and an optional message.
2. **Given** a pending request, **when** the same requester submits another for the same item, **then** only the latest is actionable.

### User Story 2 - Decide from Files, notifications or email (Priority: P1)

An authorized decider sees who is asking, chooses the appropriate level and can decide from a phone.

**Why this priority**: Existing sharing authority can resolve the request without opening the Sharing tab.

**Independent Test**: Send a local request, answer it from each decision surface in separate runs and verify the resulting share and history.

**Acceptance Scenarios**

1. **Given** a pending Edit & share request, **when** a decider approves Edit from Files, **then** the requester gets Edit access and a decision notification.
2. **Given** two notified deciders, **when** one declines from email and the other later approves from a notification, **then** the decline stands, the other notification is dismissed and the later action identifies who answered.
3. **Given** an email decision link, **when** an automated mail scanner opens it, **then** the request remains pending until an authorized decider explicitly confirms an action.

### User Story 3 - Request more access on an existing share (Priority: P2)

A viewer asks for Edit or Edit & share from their existing share entry.

**Why this priority**: A colleague can continue working from the same share after approval.

**Independent Test**: Request Edit from a View share and verify the share identity and resulting permissions after approval.

**Acceptance Scenarios**

1. **Given** a View share, **when** Edit is requested and approved, **then** the existing share provides Edit and the requester has no additional share from the request.

### User Story 4 - Request access as an external visitor (Priority: P2)

A visitor follows the request link from the sign-in page, submits a name and email address or Federated Cloud ID, and follows the request by email.

**Why this priority**: External collaborators can use the same link as local colleagues.

**Independent Test**: Request access as each external requester type and approve each request on an instance where that sharing type is enabled.

**Acceptance Scenarios**

1. **Given** an eligible link and email sharing enabled, **when** a visitor submits their name and email address in the single form, **then** they see confirmation and receive a status link by email. Approval delivers an ordinary email share.
2. **Given** federation is enabled and the peer is permitted by the instance, **when** a federated requester submits their name and Cloud ID and receives approval, **then** they receive a federated share.

### User Story 5 - Automatically approve routine View requests (Priority: P3)

A folder decider defines a rule for a local group or email domain so eligible visitors can get View access during the request flow.

**Why this priority**: Routine requests can be resolved without involving a decider each time.

**Independent Test**: Create a folder rule and submit eligible and ineligible requests for the folder and a descendant.

**Acceptance Scenarios**

1. **Given** a domain rule and a verified matching requester, **when** they request View for a descendant, **then** they receive the share link in the same tab and by email, and the decision is attributed to the rule creator.
2. **Given** a matching group member requesting Edit, **when** they submit, **then** the request enters the manual decision flow.

### User Story 6 - Follow or withdraw a request (Priority: P2)

A requester can see what they submitted, track the outcome and withdraw while the request is pending.

**Why this priority**: Requesters can follow their progress independently, including without an account.

**Independent Test**: Open the confirmation link in a signed-out browser, inspect a pending request, then withdraw it and verify the decider's notification disappears.

**Acceptance Scenarios**

1. **Given** a valid requester status link, **when** the requester opens it, **then** they see the state, requested level, notified deciders' display names, and their name, avatar and message as presented to deciders.
2. **Given** a pending request, **when** its requester withdraws it or its deadline passes, **then** it becomes non-actionable and decider notifications are dismissed. Expiry also triggers a requester notification.

### Edge Cases

- Deleted, trashed and unknown items produce the same response as other unavailable items for visitors without item access. Users already entitled to know the item can see “This item no longer exists.” Group folders and external storage are excluded. Entitled users see “Ask the folder administrator.”
- A decider who loses sharing authority before acting cannot decide. The last modifier can receive an out-of-office alert, with decision rights governed by their current Share permission.
- Simultaneous approval, decline, withdrawal, replacement and expiry resolve to one outcome for the affected request. An approval that cannot grant the share under current policy leaves the request pending until resolved or expired and shows an error to the decider. Eligible public submissions against unavailable targets receive the same generic acknowledgement as submissions awaiting review, with no item-specific details.
- If an upgrade's original share is removed or the approved level is no higher than the current level, the system does not create a new share, lower access or report a successful upgrade.
- Unavailable profile pictures use a default avatar. Unavailable authorized previews use the item type icon. An unavailable remote profile does not prevent manual review of an otherwise eligible submission.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Existing numeric file and folder links MUST support requests for signed-in users without access. The sign-in page for these links MUST offer “Don't have an account here? Request access” when an external request type is enabled. Opening either surface without item access MUST show a generic request card and MUST preserve item confidentiality across valid, missing and excluded IDs, including through previews and submission responses.
- **FR-002**: Where the visitor already has permission to see each field, the confirmation card MUST show the item name, type icon, owner display name and avatar, containing path relative to the owner's files, size, last-modified date and a 256 px thumbnail. Fields beyond the visitor's permissions MUST be omitted.
- **FR-003**: Requesters MUST be able to choose View (read), Edit (read and update for files, plus create and delete for folders), or Edit & share (Edit plus Share). The optional message MUST accept up to 1,000 characters. External submissions MUST include a name and exactly one valid contact identifier for an enabled requester type.
- **FR-004**: Each requester MUST have at most one pending request per item. A new eligible submission MUST supersede the previous pending request, invalidate its actions, dismiss its notifications and start a new expiry period.
- **FR-005**: Users with View access through an eligible individual share MUST be able to request a higher level from their share entry. Approval MUST update that share without creating a second one or reducing existing permissions.
- **FR-006**: The owner and every user who can currently share the item MUST be deciders, including users whose Share permission comes from group or team membership. Recipients MUST be determined on creation and decision authority MUST be checked again before acting. During the owner's active out-of-office period, the last known modifier MUST also receive an alert if they can already see the item. Only current deciders receive actions.
- **FR-007**: Each decider MUST receive an in-product notification and email with the item, requester name and avatar, message and requested level. Notification and email actions MUST support approval at the requested level, approval at View where it is a lower eligible level, and decline. Files MUST list pending requests with an approval-level picker defaulting to the requested level and an optional decline note.
- **FR-008**: Email decisions MUST work without a new sign-in through a recipient-specific authorization and explicit confirmation. Possession of a requester status link MUST confer no decider authority. The first completed decision MUST win, dismiss other decider notifications and show subsequent authorized visitors who answered.
- **FR-009**: Approval MUST grant an ordinary user, email or federated share as appropriate, owned and initiated by the item owner for new shares. The owner's Sharing tab MUST allow normal inspection, editing and revocation. The requester MUST receive approval or decline by notification if local and by email otherwise, including any decline note and the approval link for an email share. Existing sharing, expiry, password and group policies MUST apply to every grant. Approval MUST respect both the level requested and the level the decider can grant.
- **FR-010**: Folder deciders MUST be able to add View rules for a local group they belong to or for an email domain. Rules MUST cover the folder and eligible descendants. Any current folder decider MUST be able to inspect and remove rules under Requests → Rules.
- **FR-011**: Eligible View requests matching an active rule MUST be approved automatically and attributed to the rule and its creator. Domain rules MUST require verified control of the matching mailbox before any share is disclosed. An already verified email visitor MUST open the new share in the same tab and receive its link by email. A visitor verifying by email MUST land on the share after completing verification.
- **FR-012**: Every requester with a deliverable email address MUST receive a confirmation email containing a request-specific status link usable without signing in. Local users without a configured email address MUST be able to follow the request in Files. The page MUST display pending, approved, declined, expired or withdrawn state, requested level, notified deciders' display names and the requester details visible to deciders. It MUST omit item and decider information that the requester is ineligible to see. The requester MUST be able to withdraw a pending request.
- **FR-013**: Pending requests MUST become non-actionable at the configured deadline and the requester MUST be notified of expiry. Withdrawal and expiry MUST dismiss decider notifications.
- **FR-014**: Sharing settings MUST provide a master switch and an auto-approval switch, both on by default, email and federation switches defaulting to their respective sharing settings, and request expiry from 1 to 90 days, defaulting to 30. The relevant switches MUST gate new submissions and grants. Status and withdrawal MUST remain available for existing requests. The public form MUST allow up to 20 submission attempts per source IP per hour and throttle subsequent attempts.
- **FR-015**: Federation MUST use the instance's permitted peers and existing network policy. Remote profiles MAY supply display names and avatars when retrieval is authorized and successful. Decider and status surfaces MUST use the request's saved presentation details.
- **FR-016**: Activity and the administrative audit log MUST record request creation, approvals with level, automatic approvals with rule and creator, declines, withdrawals, expiries and rule additions and removals. Owner and eligible decider activity MUST show the applicable events. Audit records MUST include request type and identifier, file ID and path, requested and decided levels, decider and resulting share identifier where applicable.
- **FR-017**: Opt-in telemetry MUST measure request volume by requester type, median time to decision, share of decisions made through email, auto-approval rate and the rate of file links ending in a not-found dead end.

### Key Entities *(include if feature involves data)*

- **Item** — A file or folder with an existing internal link, owner, sharing context and display details.
- **Access request** — An item, requester identity and presentation, requested level, optional message, timestamps, expiry and current state. A completed request can include an actor, decision level or note and resulting share.
- **Decider** — A current owner or user with Share permission. The request records who received alerts independently of who remains eligible to act.
- **Auto-approval rule** — A folder, creator and matching group or verified email domain. A resulting automatic decision references its rule and creator.
- **Share** — An ordinary user, email or federated grant, or an existing individual grant updated by approval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of participants in a first-use study submit an eligible request in under 30 seconds from opening the request form.
- **SC-002**: Fewer than 2% of measured internal file link opens end at a not-found dead end, down from about 7% in the PRD baseline.
- **SC-003**: At least 90% of participating deciders complete a decision from mobile email on their first attempt without a sign-in prompt.
- **SC-004**: Every eligible approval in the local, email, federation and upgrade acceptance scenarios results in exactly one ordinary grant at the approved level. Every concurrent-decision scenario records a single outcome.
- **SC-005**: Every eligible verified View request in the rule acceptance scenarios receives access within the same request visit without a manual decision.
- **SC-006**: In a public-form test from a single IP within one hour, the first 20 eligible attempts can be submitted and the 21st is throttled.

## Assumptions

- Release scope is files and folders in eligible individual storage on Nextcloud 36. The PRD targets design-partner beta on 14 January 2027, feature freeze on 18 February 2027 and general availability with 36.0.0. Admin approval chains, a new inbox, non-file resources, group folders and external storage are outside this release.
- An internal link identifies the target. Item details and previews require existing permission. The generic form accepts attempts without confirming existence or exposing eligibility. Responses and follow-up for unsuccessful attempts do not reveal protected item data. Requester status can reveal a notified decider's name only where the requester is entitled to see it.
- Email decision authorization is specific to the recipient and request and independent of requester status access. A request reference can support helpdesk correlation. Opening a decision link is read-only until explicit confirmation.
- Private federation peers require instance-authorized configuration. Profile enrichment is optional and follows current federation and network policy. An unverified public profile is presented as requester-supplied information.
- Domain auto-approval relies on mailbox verification. Verification may add a step before the immediate share opening. Group rules apply while the creator retains authority over the rule folder and membership in the rule group. All matching rules grant the same View level, with the oldest eligible rule credited when multiple match.
- Upgrade requests target an individual share the recipient can identify. Shared group or team grants remain unchanged and cannot be upgraded on behalf of one member. Approval levels at or below the requester's existing level are unavailable.
- Local confirmation and expiry use the account's registered email where configured, with in-product status and notifications available to local users when no email is configured. Federated confirmation and status access use the verified contact channel available through the peer. The form asks for an email address for correspondence if the peer has no supported delivery channel.
- A replacement is shown as withdrawn on its old status page. A declined requester may submit again immediately subject to existing throttles. Existing share expiry policy applies without a separate request-specific default. Pending counts are shown through notifications and the item's Requests section, with no Files navigation badge.
