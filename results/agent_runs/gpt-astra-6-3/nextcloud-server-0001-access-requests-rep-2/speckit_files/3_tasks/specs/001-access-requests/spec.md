<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Detached checkout (feature directory `001-access-requests`)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Access Requests PRD v0.6, 1 December 2026, targeting Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask from an existing link (Priority: P1)

Mia opens a colleague’s internal link, checks that she has the intended document and asks to edit it without leaving Files.

**Why this priority** — This gives people a way forward at the most common dead end.

**Independent Test** — Open an unshared file link as Mia, submit a request and inspect both Mia’s status and the owner’s pending list.

**Acceptance Scenarios**

1. **Given** a live item Mia cannot open, **when** she follows its link, **then** she sees the request card and available levels without receiving a share.
2. **Given** Mia asks for Edit with a message, **when** she submits, **then** she sees “Request sent. We'll let you know.” and can withdraw from the pending card.
3. **Given** a pending request, **when** Mia replaces it and then withdraws from the confirmation email’s status page, **then** only the replacement was actionable before withdrawal and neither remains actionable afterwards.

### User Story 2 - Answer from a phone or Files (Priority: P1)

A person who can share the item decides how much access to give and can see whether a colleague already answered.

**Why this priority** — A request delivers value when it leads to a timely, accountable decision.

**Independent Test** — Give two eligible colleagues a pending Edit request. Answer from email on a signed-out phone and try a different answer in Files.

**Acceptance Scenarios**

1. **Given** a pending request, **when** Lukas chooses View from email, **then** Mia receives read access and a notification, and the owner can revoke the resulting share.
2. **Given** Lukas has answered, **when** another decider opens their email action, **then** it says “Already answered by Lukas” and the first result stands.
3. **Given** an unanswered request, **when** a decider declines with a note in Files, **then** the requester receives the note and existing access stays unchanged.

### User Story 3 - Upgrade an existing share (Priority: P2)

Jonas needs to edit a spreadsheet he can already read.

**Why this priority** — An upgrade keeps the owner’s sharing history understandable.

**Independent Test** — Approve an upgrade on a direct View share and compare the share and recipient’s abilities before and after.

**Acceptance Scenarios**

1. **Given** View access, **when** Jonas selects Request edit access under his own share, **then** he can ask for Edit or Edit & share.
2. **Given** an Edit & share request, **when** the owner selects Edit, **then** Jonas can update the spreadsheet, cannot reshare it and still has one share.

### User Story 4 - Request from outside the instance (Priority: P2)

A visitor identifies themselves by email or Federated Cloud ID and follows the outcome without creating a local account.

**Why this priority** — Partners need a usable route from forwarded links.

**Independent Test** — Follow the same link signed out once per identity type, approve each and verify the recipient and share type.

**Acceptance Scenarios**

1. **Given** an internal link redirects to login, **when** a visitor chooses “Don't have an account here? Request access”, **then** the same item appears with a single form.
2. **Given** a valid email request without a matching rule, **when** submitted, **then** the visitor sees confirmation, receives a status link and receives an email share upon approval.
3. **Given** a reachable partner on a site VPN, **when** a federated request is approved, **then** the named remote account receives a federated share and the requester can follow its decision.

### User Story 5 - Automate routine access (Priority: P3)

Folder deciders let known groups and email domains receive View access without waiting.

**Why this priority** — This reduces repeat decisions while keeping a manual path available.

**Independent Test** — Add each rule type, submit matching and unrelated requests on nested items, remove the rules and repeat with fresh requesters.

**Acceptance Scenarios**

1. **Given** a matching local group, **when** a member requests View on a descendant, **then** the item opens immediately and Activity names the rule creator.
2. **Given** a matching email domain and confirmed address ownership, **when** the visitor requests View, **then** the share opens in the same tab and the link also arrives by email.
3. **Given** another decider removes the rule, **when** a new matching visitor applies, **then** the request waits for a decision and prior shares remain intact.

### User Story 6 - Control and review requests (Priority: P2)

Administrators choose which audiences can ask and review how grants were made.

**Why this priority** — Organizations need to enforce existing sharing restrictions throughout rollout.

**Independent Test** — Disable each option separately, try the corresponding action and compare Activity and audit records for allowed actions.

**Acceptance Scenarios**

1. **Given** public requests are disabled for both audiences, **when** a visitor opens an internal link, **then** login offers no request link and direct public submissions fail.
2. **Given** a one-day lifetime, **when** a request reaches that age, **then** approval becomes unavailable, the requester receives an expiry notice and both histories record expiry once.

### Edge Cases

- Deleted or trashed items show “This item no longer exists” on both cards. Pending decisions cannot grant access to missing items or silently transfer to a new owner.
- Group folders and external storage show “Ask the folder administrator” and accept no requests.
- Missing previews use the type icon. Missing avatars use a neutral image. Missing modification history adds no holiday recipient.
- Concurrent approval, decline, replacement, withdrawal and expiry leave one outcome. Failed share creation leaves the request pending with a retryable error and no approval notice.
- A lost permission, changed group membership or disabled share type takes effect before the next decision. An upgrade cannot reduce existing rights or change other recipients’ access.
- Invalid identifiers and oversized messages produce field errors without sending requests. Unavailable remote profiles cannot substitute a different recipient.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Existing numeric internal file and folder links must work without migration. Signed-in users lacking access see a request card. Authorized users retain normal opening behavior. Only login redirects for internal item links offer the corresponding public card when a public audience is enabled.
- **FR-002** Both cards must identify the item with name, type icon, owner display name and avatar, containing path relative to the owner’s home, size, modification date and 256 px thumbnail, subject to the disclosure assumption below.
- **FR-003** Offer View (read), Edit (read and update, plus create and delete for folders) and Edit & share (Edit plus Share). Accept an optional message of up to 1,000 characters. Submission alone grants no rights.
- **FR-004** Signed-in requests use the current account. The one-step public form requires name, choice of email address or Federated Cloud ID, the corresponding identifier and level. Present remote display name and avatar when available, retaining them for subsequent displays. Support partner servers on private site networks and redirected profile images without relaxing instance-wide network protections.
- **FR-005** Allow one pending request per item and requester identity, distinguished by type. Replacement restarts the lifetime, dismisses old alerts and invalidates old actions. Expire pending requests at the configured age and notify the requester.
- **FR-006** Email every reachable requester a “See your request” link. The shared signed-out status experience must show pending, approved, declined, withdrawn or expired, requested and granted levels, notified deciders’ display names and “Your request as deciders see it” with name, avatar and message. Allow withdrawal only while pending from status or the signed-in card.
- **FR-007** At submission and decision, identify the owner and everyone currently holding Share permission directly or through groups or teams. Deduplicate recipients. During owner absence also notify the latest version author, falling back to the latest file-change actor. Apply the authority assumption below.
- **FR-008** Send each eligible decider a notification and email identifying the item, requester, avatar, message and level. Offer one-action approval as requested, View approval and decline in both, including signed-out mobile email decisions. Omit duplicate View choices. In Files, list pending requests under Requests and default the level picker to the requested level. Allow lower levels and optional decline notes.
- **FR-009** Only a currently authorized decider may answer within their grantable permissions. Keep requester and decider actions separate. Attribute email decisions to the intended decider. Opening a status page or previewing mail cannot decide a request. Honor only the first valid outcome, dismiss outstanding notifications and identify the winner on later decision attempts.
- **FR-010** Create ordinary owner-initiated local user, email or federated shares according to requester type. Preserve owner visibility, editing and revocation in Sharing and independence from later changes to the decider’s access. Enforce current group restrictions, password rules, expiry and all other sharing policies before granting access.
- **FR-011** Offer only higher levels under the requester’s own sidebar share entry. Upgrade the existing direct share in place. Never duplicate it. Decline and withdrawal leave rights unchanged.
- **FR-012** Notify local requesters in Nextcloud and external requesters by email of outcomes, including any decline note, status link and applicable email share link.
- **FR-013** Under folder Requests → Rules, any folder decider may list, add and remove rules. Allow selection of a local group the creator belongs to or exact email domains for accountless visitors. Apply to the folder and current descendants only.
- **FR-014** Immediately grant View for eligible matches, credit the rule and creator, and send no pending alerts. Open approved email shares in the same tab and email the link subject to address ownership and sharing policy. Federated requests require manual decisions.
- **FR-015** In admin Sharing settings, enable Access requests and automation by default. Default email and federation options to their respective outgoing sharing settings and enforce those settings as prerequisites. Accept whole-day lifetimes from 1 to 90, default 30. The master switch disables all new requests, decisions and automation without revoking shares. Limit public submissions across audiences to 20 per IP per rolling hour.
- **FR-016** Record creation, manual and automatic approval, decline, withdrawal, expiry and rule addition/removal in owner and decider Activity and administrator audit history. Identify actor, level and applicable rule creator. Audit must also include requester type and identifier, item ID and path, and resulting share ID where applicable.
- **FR-017** With telemetry consent only, report creation counts by requester type, median time to decision, proportions decided by email and by rule, and the fraction of internal link opens ending in “not found”.

### Key Entities

- **Item** — A file or folder with a stable internal identifier, owner, location and current sharing rights.
- **Request** — One requester’s identity and presentation, item and original owner, desired level, message, submission time, deadline, state and notified people.
- **Decision** — The outcome, time, responsible person or rule, optional note, granted level and resulting or upgraded share.
- **Folder rule** — A folder, creator, creation time and selected group or email domain.
- **Share** — The ordinary, independently revocable grant held by the approved recipient.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 90% of participants in each requester audience submit unaided within 30 seconds of opening an eligible link in partner testing.
- **SC-002** Internal link opens ending in “not found” fall from about 7% to below 2% on opted-in instances during the first full release month.
- **SC-003** At least 90% of partner deciders complete a mobile email decision in one action without signing in. At least 90% of requesters report that they could identify the intended item and understand the outcome.
- **SC-004** Across acceptance trials, every successful approval produces the correct recipient, share type and level. Concurrent answers produce zero duplicate grants and zero contradictory outcomes.
- **SC-005** All eligible matching View requests receive access during submission without human intervention. No unmatched trial receives automatic access.

## Assumptions

- Nextcloud 36 covers Files and Sharing, login, notifications, mail, Activity and audit. Partner beta targets 14 January 2027 and general availability follows 36.0.0. Existing public links and unrelated resources remain unchanged. No separate inbox or approval chain is included.
- Use notifications alone for counts. Allow immediate reapplication after decline subject to throttling. Defer custom share lifetimes and administrative approval chains. Existing share expiry policies continue to apply.
- Treat card details and previews as separately authorized disclosures. Where the owner or instance has not allowed disclosure, show a generic request card with a type fallback and omit protected details. A numeric identifier alone conveys no permission to view content.
- The holiday recipient can decide only with current sharing authority. A rule creator must retain sharing authority on the target and membership in the selected group. Only View requests qualify for automation. Higher requests await manual review. Match domains case-insensitively without implicit subdomains. Credit the nearest matching folder, then the earliest matching rule.
- An email address entered on a form does not establish ownership. For unverified addresses, deliver access through the mailbox before opening the share. Immediate same-tab access applies where ownership is already established. Private federation depends on trusted partner destinations, including any redirected destinations.
- Use a verified contact supplied by the remote service for federated mail. A Cloud ID alone is not a mailbox. Where no deliverable contact exists, provide status at submission and use available account notifications. Failed mail delivery does not reverse an outcome.
- Upgrade requests target individual shares. Shared group or team permissions cannot be raised for one person through this flow. A lower approval must still improve current access.
- Partner test thresholds and the release-month measurement window are proposed acceptance targets. Request age runs from the latest submission using the lifetime then in effect.
