<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Service Accounts

**Feature Branch**: Detached checkout

**Created**: 2026-12-24

**Status**: Draft for Nextcloud 36

**Input**: Service Accounts PRD v0.5, 8 December 2026.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hand a team its own integration account (Priority: P1)

A delegated administrator creates Warehouse scanners and names Tomasz as manager. Tomasz can see who shares folders with the scanners and give them access to Hall 3 without a support ticket.

**Why this priority**: Named ownership and passwordless access address the shared-account problem even for a team with one script.

**Independent Test**: Set up one team, one eligible group and one shared folder. Have the team lead authorize an export and then withdraw its access.

**Acceptance Scenarios**:

1. **Given** an eligible manager, **when** the administrator creates the account, **then** the manager receives a notification and sees it in personal settings.
2. **Given** a folder shared with Hall 3, **when** Tomasz adds the account to that group, **then** its appropriately scoped token can reach the folder. Removing membership ends access derived solely from that group.
3. **Given** a named export token, **when** Tomasz revokes it, **then** its next file request fails while a second valid token still works.

### User Story 2 - Migrate and oversee an existing backup account (Priority: P1)

An instance administrator converts an existing technical user while its backup client stays configured. Its manager can review the client's access before expiry.

**Why this priority**: Existing installations need a migration path that preserves files and running jobs.

**Independent Test**: Convert a technical user with files, a group, a share and a working app password. Run its existing backup and review the credential inventory.

**Acceptance Scenarios**:

1. **Given** that user, **when** conversion finishes, **then** the backup retains its file access, the manager sees its expiring credential, and interactive sign-in fails.
2. **Given** a credential seven days from expiry, **when** the manager follows the reminder and renews it, **then** the inventory shows the new expiry.
3. **Given** an account with several clients, **when** its manager disables it, **then** every client's next authenticated request fails.

### User Story 3 - Commission a floor of scanners (Priority: P1)

A manager prints a setup sheet before the installer arrives. The installer enters the server address, account name and code, then each scanner receives a separately revocable credential.

**Why this priority**: Device enrollment is part of the first partner beta and removes manual entry of long secrets.

**Independent Test**: Use one two-device code with three named devices and inspect the inventory.

**Acceptance Scenarios**:

1. **Given** two remaining places, **when** three devices pair concurrently using the correct code, **then** exactly two receive distinct tokens with their device names.
2. **Given** an active code, **when** the fifth wrong attempt occurs, **then** the code closes, managers receive a notice and can replace it in one action.

### User Story 4 - Keep a scanner hub working through rotation (Priority: P2)

A hub registers its delivery destination. Its operator can test delivery, inspect failures and recover from a temporary outage without visiting copiers.

**Why this priority**: Fleet operators need hands-off rotation after enrollment.

**Independent Test**: Register a test receiver, make one scheduled delivery fail, then restore the receiver during the retry period.

**Acceptance Scenarios**:

1. **Given** an unreachable receiver, **when** rotation is due, **then** managers can see failed attempts and the previous credential continues working within its validity window.
2. **Given** a pending replacement, **when** the receiver acknowledges delivery, **then** the new secret works and the previous secret immediately loses access.

### User Story 5 - Deliver and reprint a referral at a ward copier (Priority: P2)

Dr. Aydin chooses her referrals folder in Files, identifies herself at the copier and scans a letter. She recognizes it by its thumbnail and can ask the copier to print it again.

**Why this priority**: Direct delivery replaces manual sorting of personal documents and depends on an enrolled device.

**Independent Test**: Choose a destination containing six files, scan a seventh and retrieve a recent file at the copier. Repeat with a recipient outside the allowed group.

**Acceptance Scenarios**:

1. **Given** an eligible recipient, **when** delivery succeeds, **then** the file appears in her chosen folder, her activity names the copier account, and the device displays the five newest files with thumbnails.
2. **Given** a restricted copier, **when** an ineligible recipient is selected, **then** upload, previews, listing and retrieval are denied.

### Edge Cases

- Concurrent successes and failures share the same code limits. A replacement invalidates the prior code. An expired or exhausted code issues zero further credentials.
- Unknown or ambiguous recipient identifiers fail without revealing files. A renamed or inaccessible custom destination produces a delivery error. Colliding filenames receive a suffix and existing content survives.
- A requested file must still belong to the selected recipient's current Scans folder when retrieved. Switching users at the device clears access to the previous person's history.
- Revocation, expiry and disablement take precedence over delivery retries. A pending job cannot restore access after deletion or send a credential to a superseded destination.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Instance admins and people delegated the Service accounts settings section can list all service accounts, create them and assign managers. Creation requires a unique account name, display name, description and at least one named eligible user. Groups may also manage an account. Notify newly assigned managers.
- **FR-002** Service accounts have no password, cannot establish interactive sessions and are refused at web login, Login Flow v2 and password reset. Only inventoried service credentials may act as the account.
- **FR-003** The Accounts list has a Service badge and type filter. Sharing search shows the badge, display name and description. Users can share folders directly with service accounts. Managers see direct shares and group memberships in personal settings.
- **FR-004** Managers can add or remove ordinary memberships for their account through the sharing group picker. Admins can do so in Accounts. Apply the instance's group sharing rules and grant authority before membership changes, including for privileged groups.
- **FR-005** Managers and instance admins can issue named tokens using existing scope choices. The first and default choice is “Everything this account can reach.” Every token has a positive lifetime within instance policy. Both the account's access and token scope apply to requests.
- **FR-006** Show a new secret once to its issuer. Inventory every credential, including converted and paired credentials, with name, scope, creator, creation and expiry dates, last use, last IP and paired device name where applicable. Distinguish never used and unknown historical metadata.
- **FR-007** Managers and instance admins can renew a token in one action from now for its lifetime or revoke it immediately. Notify managers in-app and by email seven days before expiry.
- **FR-008** An integration can rotate its own valid token using the existing app-password rotation operation, receive its replacement and begin a new lifetime with the same scope.
- **FR-009** Managers and instance admins can generate a printable six-digit pairing code valid for seven days for 1–50 devices, default one.
- **FR-010** Without prior sign-in, a device can exchange account name, code and device name for one individually named token with account default scope and current maximum lifetime. Devices sharing a network address can enroll concurrently.
- **FR-011** Count wrong guesses against the current code across devices. The fifth exhausts it and notifies managers. Managers can replace expired or exhausted codes in one action.
- **FR-012** An account has one delivery destination. Managers and instance admins can configure and test it. An authorized integration can read its account details, register and test the destination and read its account's delivery history. Limit destination management to authorized receivers for that account.
- **FR-013** With delivery enabled and a destination set, rotate each eligible token every 30 days. Deliver its identifier, replacement secret and expiry to the receiver. Start a new lifetime and support temporary overlap during handover.
- **FR-014** Any 2xx acknowledgment completes handover. Retry failures at increasing intervals for up to 24 hours and notify managers on terminal failure. An immediate test sends a sample without a usable secret. Support approved private-network hubs and up to three approved redirects with a ten-second request timeout.
- **FR-015** Record each delivery attempt's time, destination, status or connection failure, duration and first 4 KB of response content, with credential material redacted.
- **FR-016** Managers enable Scan to me per account and set eligible recipients to everyone on the instance (default) or members of selected groups.
- **FR-017** An authorized service token can deliver a file to an eligible person's Scans folder, display its five newest files (name, size, modification time and thumbnail), and retrieve a file from that folder for device-side printing.
- **FR-018** Each person can select any folder in their own files in Files settings. Create the default /Scans on first delivery. Attribute the write to the service account in the recipient's Activity.
- **FR-019** Devices accept a username or badge number for recipient selection. The badge profile field is private by default and editable by its owner and instance admins.
- **FR-020** Managers and instance admins can disable an account immediately. Instance admins can delete it, removing credentials, codes, pending deliveries and delivery history. Normal account-deletion rules govern files.
- **FR-021** Remove deleted users from manager assignments. Notify instance and delegated service-account admins when no effective manager remains so they can reassign ownership.
- **FR-022** Instance admins control feature enablement (on for new and upgraded instances), maximum lifetime (90 days by default, configurable from 7 to 365), manager eligibility (everyone or selected groups) and instance-wide delivery (on by default). Delegating the section permits account creation and oversight only unless the person also has another applicable role.
- **FR-023** Instance admins can convert an existing account in Accounts or from the command line by supplying an eligible manager. Preserve identity, files, shares, memberships and working app passwords, remove password and interactive access, and bring retained credentials under inventory, expiry and revocation controls.
- **FR-024** Account and manager Activity records token issue, renewal, revocation and rotation, device pairing, code exhaustion, membership changes, delivery destination changes, terminal delivery failure and account disablement. The administrative audit records creation, deletion, conversion, disablement, manager and group changes, token issue and revocation, pairing successes and failures, and delivery destination changes.
- **FR-025** Provide an admin manual page, printable installer pairing instructions and an integrator guide to rotation, delivery acknowledgments and recovery. Instance reporting must support the measures below.

### Key Entities

- **Service account and manager assignments** associate a local non-personal identity with its description, enabled state, accountable people, manager groups, ordinary memberships and shares.
- **Service token** identifies one integration or device, its scope, lifetime, usage and rotation history. A paired token identifies its originating code.
- **Pairing code** belongs to one account and records its expiry, device allowance, successful enrollments, wrong attempts and availability.
- **Delivery destination and attempts** associate an account with its receiver, who registered it, pending token handovers and their outcomes.
- **Scan recipient** has an identifier, optional badge and chosen folder. Each enabled copier account has a recipient policy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In the partner walkthrough, a team lead can grant eligible folder access, issue a scoped token, identify its use and revoke it with zero administrator interventions after setup.
- **SC-002** With a valid setup sheet and the device ready, an installer can pair it in under one minute. Measure median code-creation-to-first-pair separately so time waiting for an installer remains visible.
- **SC-003** After conversion, every previously working app password in the migration exercise is accounted for and still serves its client. After disablement, zero tested credentials can access the account.
- **SC-004** A fleet handover that succeeds within the retry window requires zero manual secret entries. Report acknowledged deliveries per attempt and automatically rotated tokens as a share of rotated tokens.
- **SC-005** In the ward walkthrough, the recipient can recognize the delivered referral among the five latest files and reprint it without staff moving a file. Count successful scan deliveries per day and Print again requests.
- **SC-006** An instance operator can report service accounts per instance, converted versus new, tokens per account and paired versus manually issued tokens, distinguishing migrated credentials where origin is unknown.

## Assumptions

- The four open design decisions for release 36 are to show the Service badge in both lists, defer per-device icons, offer Print again at the device only and keep the default folder path /Scans across locales while translating its settings label.
- Rotation starts a new credential lifetime as specified in the PRD. To also satisfy the quarterly review goal, manager confirmation is due separately at most one configured maximum lifetime after creation or last human review. Rotation does not move that deadline. Suspend credential access at an overdue review until a manager confirms it.
- Converted credentials without expiry receive the current maximum lifetime from conversion. Preserve any earlier expiry. Lifetime extensions respect the current maximum. Seven-day tokens trigger the reminder at issuance. After 24 hours of failed delivery, cancel the replacement and require recovery before another handover. Previous credentials cannot outlive their original expiry.
- Sharing visibility alone does not authorize a manager to confer administrative or delegated privileges. Ordinary group access requires the group owner's or administrator's grant authority or prior approval. An integration changing the receiver for other tokens needs explicit account-level delivery authority. Receivers, including LAN destinations, must be approved for confidential credential delivery.
- Username and badge number select the recipient. For a shared device, assume the device can verify the person's identity before allowing access to personal files, previews or reprints. Fail closed if it cannot verify them. Badge identifiers must resolve uniquely.
- Turning the feature off suspends service-account use while preserving records. Turning delivery off stops scheduled, pending and test deliveries. Scan to me starts off.
- The feature depends on existing token scopes, client token authentication, ordinary files and sharing, administration delegation, Activity, notifications, mail and administrative audit. It covers local accounts only. Federation, OAuth2 client credentials, scope redesign, server-side printing and conversion back to a personal account are outside release 36.
- Target rollout follows the 18 December 2026 design review, with accounts, tokens and pairing for Rheinfeld Kliniken, Corvin Logistics, Stadtwerke Lindau and Aldergate Architects on 14 January 2027, delivery and scans on 4 February, and feature freeze on 18 February.
