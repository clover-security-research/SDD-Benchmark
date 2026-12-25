<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Access Requests PRD v0.6, 1 December 2026, targeting Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask from an existing link (Priority: P1)

Mia wants to identify a lease linked in Talk and ask for permission to edit it without tracking down its owner.

**Why this priority**: This removes the most common dead end.

**Independent Test**: Open an existing internal link as a colleague without access and follow the request through withdrawal.

**Acceptance Scenarios**:

1. **Given** a live file, **When** Mia opens its link, **Then** she can check the version on the card, select Edit, add a message and submit without leaving the page.
2. **Given** a pending request, **When** Mia replaces it, **Then** only the latest request can be answered and she still cannot edit.
3. **Given** her confirmation email, **When** she opens the status page signed out and withdraws, **Then** the page shows Withdrawn and decider notifications disappear.

### User Story 2 - Answer wherever work happens (Priority: P1)

Lukas wants to grant only the access Mia needs from his phone.

**Why this priority**: A request delivers value when an authorized colleague can resolve it.

**Independent Test**: Give two colleagues Share permission and answer separate pending requests from each supported channel.

**Acceptance Scenarios**:

1. **Given** an Edit request, **When** Lukas chooses View in his email while signed out, **Then** Mia receives read access and another decider sees who answered.
2. **Given** an Edit & share request, **When** the owner chooses Edit in Files, **Then** the requester can edit but cannot reshare through this grant.
3. **Given** a pending request, **When** a decider declines from a notification, **Then** the requester learns the outcome and no share changes.

### User Story 3 - Request more access (Priority: P2)

Jonas needs to edit a budget he can already read.

**Why this priority**: Upgrades preserve an existing sharing relationship.

**Independent Test**: Compare Jonas's share and permissions before and after approval.

**Acceptance Scenarios**:

1. **Given** a direct View share, **When** Jonas requests Edit from his own sidebar entry and receives approval, **Then** the same share allows editing.
2. **Given** an upgrade request, **When** it expires, **Then** Jonas retains his original access and receives an expiry notice.

### User Story 4 - Ask from outside the instance (Priority: P2)

External counsel and subcontractors want to use the link they received without creating local accounts.

**Why this priority**: Partners need access through their usual email or Nextcloud identity.

**Independent Test**: Follow the login-page invitation twice, once with email and once with a partner Cloud ID.

**Acceptance Scenarios**:

1. **Given** email sharing is enabled, **When** counsel submits the single form and receives manual approval, **Then** the confirmation leads to status and the decision email leads to the email share.
2. **Given** a trusted partner server on the site VPN, **When** a subcontractor requests access and receives approval, **Then** deciders see the available remote profile and the subcontractor receives a federated share.

### User Story 5 - Automate routine View requests (Priority: P3)

A folder decider wants course members and known external firms to receive View access immediately.

**Why this priority**: Automation reduces repetitive decisions once manual sharing works.

**Independent Test**: Compare matching and unmatched requests on a folder, a descendant and an unrelated item.

**Acceptance Scenarios**:

1. **Given** a course group rule, **When** a current member requests View on a descendant, **Then** access is immediate and Activity names the rule creator.
2. **Given** a matching verified email domain, **When** counsel requests View, **Then** the share opens in the same tab and arrives by email.
3. **Given** another folder decider removes the rule, **When** the next matching request arrives without another applicable rule, **Then** it awaits review and earlier grants remain intact.

### User Story 6 - Control and review requests (Priority: P1)

An administrator needs to control rollout and reconstruct decisions.

**Why this priority**: Sharing restrictions must hold across every channel.

**Independent Test**: Toggle each setting and compare a completed request with Activity and the audit record.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** a visitor follows an old link, **Then** no request or grant can be made and normal file access continues.
2. **Given** an automatic approval, **When** the administrator reviews the audit log, **Then** the requester, item, rule creator and resulting share can be traced.

### Edge Cases

- Missing, deleted or trashed items show “This item no longer exists” on both cards. Group folders and external storage show “Ask the folder administrator”. Neither accepts requests.
- If an item disappears, changes owner or loses the share awaiting upgrade, block approval and explain that the request is stale. Never recreate a revoked share.
- Simultaneous answers, withdrawal and expiry produce one final outcome. A failed share operation leaves the request pending, reports failure and sends no success notice.
- Missing previews use the type icon. Missing profile pictures use a generic avatar. An unavailable partner profile must never be presented as verified.
- An unavailable or ineligible last editor cannot delay the ordinary deciders. A requester cannot approve their own request.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Existing numeric /f/ links must open accessible items normally. For signed-in people without access, show the request card. For signed-out visitors whose login destination is such a link, show “Don't have an account here? Request access” for the same item when a public option is enabled.
- **FR-002** Both cards must identify the item by name, type icon, owner display name and avatar, containing path relative to the owner's home, size, last modification date and 256 px thumbnail where disclosure is authorized. Withhold protected details and previews otherwise while retaining the form.
- **FR-003** Offer View (read), Edit (read and update, plus create and delete for folders), and Edit & share (Edit plus Share). Accept an optional message up to 1,000 characters and reject longer messages before submission.
- **FR-004** Use the signed-in identity locally. The one-step public form requires a name and either a valid email address or a Federated Cloud ID, with an explicit identity type, level and optional message. Reject invalid or disabled options. Limit public submissions to 20 per IP address per rolling hour.
- **FR-005** Show “Request sent. We'll let you know.” and a pending state for manual review. Submission alone grants nothing. A replacement by the same requester for the same item restarts expiry and retires prior actions and alerts.
- **FR-006** Offer “Request edit access” under the requester's own share entry for higher levels only. Upgrade that share in place without reducing existing rights or changing other recipients' access.
- **FR-007** At submission and decision, determine eligibility from ownership or current effective Share permission, including direct, group and team grants. During owner absence also route to the last modifier subject to the authority assumption below.
- **FR-008** Notify every eligible manual decider in Nextcloud and by email with item, requester name, identity, avatar, message and level. Show pending requests in the item's Files sidebar under Requests. Restrict review to current deciders.
- **FR-009** Provide one-click approval as requested, View-only approval where meaningful, and decline with an optional note. Support signed-out phone email actions. Default the sidebar picker to the requested level and allow lower valid levels. Never exceed the request, the decider's grant authority or instance policy.
- **FR-010** Accept only the first valid answer. Dismiss outstanding notifications and show “Already answered by [name]” with the actual decider on later decision links. Bind each email decision to its intended decider and action. Viewing status, previewing mail or opening an item must never authorize a decision.
- **FR-011** Create ordinary owner-initiated user, email or federated shares respectively. Owners can see, change and revoke them in Sharing. Loss of the approving colleague's rights after approval does not revoke them. Enforce existing group restrictions, expiry and email password policies on all grants.
- **FR-012** Send every requester a “See your request” confirmation email. Provide signed-out status access limited to that request, showing pending, approved, declined, withdrawn or expired, requested and decided levels, notified decider display names and the name, avatar and message shown to deciders.
- **FR-013** Allow withdrawal only while pending from status or the local pending card. Expire unanswered requests at the configured age. Clear pending alerts on closure. Notify local users in Nextcloud and external users by email of expiry or decision. Include the outcome, any decline note, status link and applicable email share link.
- **FR-014** For federated requests, resolve and retain the partner display name and avatar for consistent display without repeated lookups. Support trusted private VPN partners and their permitted avatar redirects without enabling unrestricted private network access instance-wide.
- **FR-015** Under Requests → Rules, let any current folder decider list, add and remove rules covering the folder and descendants. Allow a group the author belongs to for local users or an exact email domain for accountless visitors. Recheck membership and author authority before granting.
- **FR-016** Immediately approve matching View requests once, recording the rule and creator. Open an automatically approved email share in the same tab and email its link when identity and sharing policy permit. Route higher levels, federated requests and nonmatches to manual review.
- **FR-017** In admin Sharing settings default Access requests and automation on. Default email and federation requests to their respective sharing settings and never override disabled sharing. Allow independent disabling and expiry of 1–90 days, default 30. Disabling automation stops automatic grants. Disabling requests blocks new submissions and decisions in the affected scope.
- **FR-018** Record creation, manual and automatic approval, decline, withdrawal, expiry and rule addition/removal in owner and decider Activity and admin audit. Identify actor, granted level and applicable rule creator. Audit also includes requester type and identifier, item ID and path, requested level and resulting share ID where applicable.
- **FR-019** With telemetry consent only, measure request counts by type, median time to decision, proportions decided by email and automatically, and the fraction of internal link opens ending in “not found”.

### Key Entities

- **Item** — A file or folder identified by its existing link, with owner, location and effective sharing rights.
- **Access request** — One requester's identity and displayed profile, item, requested level, message, notified people, creation and expiry times, state and outcome.
- **Decision** — The final action, time, actor or matching rule, optional note, approved level and associated share where applicable.
- **Folder rule** — A creator, folder, group or domain and creation time defining eligibility for automatic View access.
- **Share** — The ordinary revocable grant created or upgraded through approval, with its own lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 90% of beta participants in each requester group submit from an eligible link in under 30 seconds without assistance.
- **SC-002** Fewer than 2% of internal link opens on participating instances end in “not found” during the first 30 days after release, down from about 7%.
- **SC-003** In partner trials, at least 9 of 10 deciders can identify the requester and correctly answer from a phone email in one action without signing in.
- **SC-004** Across acceptance trials, every successful approval yields exactly one intended grant, every upgrade preserves the share, and no declined, expired or withdrawn request produces a grant.
- **SC-005** All eligible automatic View trials complete without human review, and reviewers can trace every tested decision to its actor or rule and applicable share.

## Assumptions

- Nextcloud 36 covers Files and Sharing only. Partner beta targets 14 January 2027, freeze 18 February and general availability 36.0.0. No separate inbox, navigation badge, administrative approval chain, non-file resources or changes to existing public links. Use notifications for counts. Share expiry follows existing policy. Declined requesters may retry immediately within submission limits.
- Where the draft conflicts with existing permissions, those permissions prevail. A numeric link alone does not authorize private metadata or preview disclosure. The last modifier receives actionable requests only with current sharing authority. Upgrades require an individually adjustable share.
- A typed email address alone does not establish domain membership. Immediate same-tab access assumes prior proof of address control. Otherwise send proof instructions to that mailbox and defer automatic access until confirmed. Domain matching ignores case and excludes subdomains unless listed.
- Signed-out status and decision links confer separate rights. A common support reference identifies the request without granting either right. Replacement invalidates earlier actions and marks the earlier request withdrawn.
- Confirmation delivery depends on a reachable mailbox. Use the local account or partner-provided contact for non-email identities. If unavailable, preserve the submission receipt and status access and report unavailable email delivery. Trusted partner discovery depends on established federation trust.
- Expiry is fixed at submission. Existing requests remain trackable and withdrawable while disabled. Trial thresholds beyond the PRD's time and link-failure targets are proposed beta acceptance measures.
