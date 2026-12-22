<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Service Accounts

**Feature Branch**: Unassigned (detached checkout)  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Service Accounts PRD v0.5 for Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and delegate a service account (Priority: P1)

An administrator gives a team an account for its integrations and assigns named managers. The team manages its credentials and folder access from Personal settings.

**Why this priority** — Teams can replace shared passwords and take responsibility for their own integrations.

**Independent Test** — Create a service account, share a folder with it, issue a scoped token and use it to access the folder.

1. **Given** a delegated service-account administrator, **when** they create an account with one eligible user and one eligible group as managers, **then** it appears with a Service badge in Accounts and sharing search and the new managers receive a notification.
2. **Given** a manager with permission to manage a warehouse group, **when** they add the service account to that group, **then** a suitably scoped token can reach the folders shared with the group. A manager without membership-management authority for that group is denied.
3. **Given** a scoped token, **when** an integration uses it, **then** it can access only resources permitted by both the scope and the account's access. Interactive login, client login flow and password reset all refuse the service account.
4. **Given** a token expires in seven days, **when** reminders are due, **then** managers receive email and in-product reminders. Renewal extends expiry, revocation ends access immediately and disabling the account ends access for every token.
5. **Given** a personal account used by a backup job, **when** an instance administrator converts it, **then** its authorized app passwords continue during the migration period and its files, shares and groups remain accessible to the same parties.

6. **Given** an account with a single effective manager, **when** that manager is deleted, **then** their management access ends and both administrator roles are notified. An instance administrator can assign a replacement or delete the service account.
7. **Given** an administrator sets the maximum to seven days, **when** a manager issues a token, **then** its expiry cannot exceed seven days. If the administrator turns the feature off, existing credentials and pairing are refused.
8. **Given** a manager issues and revokes a token, **when** the manager opens Activity and an administrator checks the audit trail, **then** both see the events without credential secrets.

### User Story 2 - Pair a device (Priority: P1)

A manager prepares a setup code and an installer enters it at a device to obtain a device-specific credential.

**Why this priority** — A team can deploy and revoke credentials per device without distributing shared passwords.

**Independent Test** — Create a code for two devices and pair both, then attempt a third pairing.

1. **Given** a valid code with two places left, **when** three devices submit it concurrently, **then** exactly two receive distinct named tokens and the account lists both.
2. **Given** five incorrect attempts against an active code, **when** the correct code is later entered, **then** pairing fails, managers receive a notification and a manager can replace the code.
3. **Given** a setup sheet seven days old, **when** an installer submits its code at or after expiration, **then** the device receives no token.

### User Story 3 - Rotate credentials without downtime (Priority: P2)

A manager or authorized hub registers a delivery destination so credentials can rotate without visiting every device.

**Why this priority** — Large fleets can replace expiring credentials while maintaining service.

**Independent Test** — Register an approved test destination and observe rotation through a temporary outage and recovery.

1. **Given** an eligible token reaches its 30-day rotation date, **when** its approved destination acknowledges receipt, **then** the replacement has a fresh lifetime and the previous secret stops working.
2. **Given** a destination fails temporarily, **when** it recovers within 24 hours, **then** the delivery retries succeed and the previous token works until acknowledgment or its original expiry, whichever comes first.
3. **Given** a destination fails for 24 hours, **when** the retry window closes, **then** managers see the failure and can inspect delivery history without seeing credential secrets.
4. **Given** a routine device token without delivery-management permission, **when** it attempts to change a destination, send a test or view delivery logs, **then** access is denied.

5. **Given** an authorized operator sends a test to an approved destination, **when** the destination replies, **then** it receives a sample credential and the operator can inspect a sanitized attempt record.

### User Story 4 - Send scans to the person at a shared device (Priority: P2)

A person identifies and verifies themselves at a paired copier, receives a scan in their chosen folder and can reprint a recent scan.

**Why this priority** — People can receive and verify sensitive scans without relying on a shared inbox or manual routing.

**Independent Test** — Enable Scan to me, deliver a scan for an eligible user and verify listing, preview and reprint in that user's verified session.

1. **Given** an eligible user identifies themselves by username or badge number and verifies their identity, **when** they scan a document, **then** it is placed in their configured folder or in the default /Scans folder, created on first delivery.
2. **Given** six files delivered through Scan to me and an existing unrelated file in the same folder, **when** the verified recipient views recent scans, **then** the five newest eligible scans appear with thumbnails and the device can retrieve one for reprinting.
3. **Given** a person outside the configured groups or a session that fails identity verification, **when** the device attempts delivery, listing, preview or reprint, **then** no files or metadata are disclosed and no file is written.

### Edge Cases

- Expired, revoked and disabled credentials fail even during pending delivery. Re-enabling restores only credentials that remain eligible.
- Pairing counters and token issuance respect the cap under concurrent valid and invalid attempts. Replacing the code invalidates the prior code.
- Duplicate or unknown badge identifiers fail without revealing user identity. Duplicate filenames get a suffix. An unavailable custom folder or exhausted quota produces a delivery failure without redirecting the file elsewhere.
- Destination changes, revocation or disablement during pending delivery cancel that delivery. Concurrent automatic and self-rotation leave one current credential.
- Deleting the last effective manager triggers an alert to instance and delegated service-account administrators.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Requirement |
| --- | --- |
| FR-001 | Instance and delegated service-account administrators can list and create accounts with a unique account name, display name, description, and eligible user and group managers, including at least one directly named user. Instance administrators can change manager assignments, delete accounts and configure instance policy. Delegated administrators can view account details, subject to the same secret visibility restrictions as managers. Newly assigned managers receive a notification. |
| FR-002 | Service accounts have no password and are denied interactive login, interactive client enrollment and password reset. Service tokens authenticate ordinary file and client operations under existing account permissions and token scopes. |
| FR-003 | Accounts lists show a Service badge and filter. Sharing search shows the badge, display name and description. Users can share folders with service accounts under ordinary sharing rules. Managers can view direct folder shares and current group memberships. |
| FR-004 | Managers and instance administrators can add and remove memberships through the group picker in their respective account views. Groups must be eligible for sharing and the actor must have authority to manage membership for that group. |
| FR-005 | Managers and instance administrators can issue a named, expiring token with an existing scope. The default scope is Everything this account can reach. Each token has a lifetime at or below the instance maximum. |
| FR-006 | The token secret is shown once per issuance or rotation to the authorized recipient. Inventory shows name, scope, issuer, creation and expiry times, last use and IP, and paired device name where applicable. |
| FR-007 | Managers and instance administrators can renew a token for its recorded lifetime, capped at the current maximum, from the time of renewal. They can revoke it immediately. Managers receive email and in-product reminders seven days before expiry, or immediately for a new term of seven days or less. Expired credentials cannot authenticate. |
| FR-008 | An integration can replace its own valid token through the existing client rotation capability. The replacement preserves scope and starts a new policy-bounded lifetime. The old secret stops working immediately. |
| FR-009 | Managers and instance administrators can generate a printable six-digit code valid for seven days with capacity from 1 to 50 devices, default 1. One code is active per account. |
| FR-010 | A device supplies account name, code and device name before it has credentials. Successful pairing consumes one place and returns a distinct named token with the account default scope and maximum lifetime. Concurrent requests cannot exceed the capacity. |
| FR-011 | A fifth failed attempt against an active code exhausts it and notifies managers. Managers can replace exhausted or expired codes in one action. Pairing abuse controls also cover repeated attempts across codes and accounts while allowing concurrent legitimate installers behind a shared network address. |
| FR-012 | Managers and instance administrators can configure one approved delivery destination per account. Explicitly authorized integration tokens may register an approved destination, send a test, and read their account's delivery history. Authenticated service clients can read their own account details within their permissions. Credentials are sent only to verified, explicitly approved destinations over an encrypted connection, including approved private-network hubs. Every redirect destination must meet the same conditions before any credential is sent. |
| FR-013 | With delivery enabled and an approved destination configured, eligible tokens rotate every 30 days. The destination receives the token identifier, replacement secret and new expiry. The replacement lifetime begins at rotation. Old credentials remain usable only until acknowledgment, original expiry, revocation or disablement, whichever comes first. |
| FR-014 | A 2xx response acknowledges delivery. Failed attempts are retried with increasing delays for up to 24 hours. A test sends a sample payload immediately using no live credential. Terminal failure triggers a manager notification and leaves any still-valid original token available through its original expiry. |
| FR-015 | Each delivery attempt records its time, destination, HTTP status or transport failure, duration and up to the first 4 KB of response after sensitive content is removed. Access to history is limited to authorized actors for that account. |
| FR-016 | Managers and instance administrators can enable Scan to me per account and allow all eligible local people by default or restrict it to selected groups. Each operation requires an authorized device token, a verified recipient session and current recipient eligibility. |
| FR-017 | Eligible devices can upload files to the verified person's Scans folder and display up to five recent Scan-to-me deliveries from that folder for that recipient and device account, newest first, with name, size, modification time and thumbnail. The device can retrieve only those eligible files for Print again. Preview and retrieval enforce the same authorization as listing. The device performs printing. |
| FR-018 | People choose any folder in their own files from Files settings. The default /Scans is created on first delivery. Name collisions preserve both files. |
| FR-019 | Devices accept username or badge number as a recipient identifier. The profile badge number is private by default and editable by the person or instance administrators. Recipient identity must be verified independently of the identifier for access to scans. |
| FR-020 | Managers and instance administrators can disable an account and immediately stop all credentials, pairing and pending deliveries. Instance administrators can delete the account and its tokens, pairing codes and delivery history. Files follow normal account deletion rules. |
| FR-021 | A deleted manager loses access and is removed from direct assignments. If no effective managers remain, instance and delegated service-account administrators receive a notification. |
| FR-022 | Instance administrators can enable service accounts (on by default for installs and upgrades), set a maximum token lifetime of 7–365 days (default 90), limit manager eligibility to selected groups (default everyone), and disable delivery instance-wide (on by default). Turning the feature off stops service-account authentication and pairing. Turning delivery off stops outbound delivery and automatic push rotation. |
| FR-023 | Instance administrators can convert an existing local account from Accounts or the administrative command line with an eligible named manager. The account keeps its identity, files, shares and group memberships. Conversion removes password and interactive access, and inventories existing eligible app passwords with expiry bounded by the instance maximum from conversion, preserving earlier expiry. |
| FR-024 | Account and manager activity covers token issue, renewal, revocation and rotation, pairing success and code exhaustion, group changes, delivery destination changes, terminal delivery failure and account disablement. Recipients see scan activity attributed to the service account with the filename. Admin audit records account creation, deletion, conversion and disablement, manager and group changes, token issue and revocation, pairing success and failure, and destination changes. Secrets and private badge values stay out of these records. |
| FR-025 | Release documentation covers administration, device pairing and integration delivery and rotation. Rollout reporting covers account counts and conversion share, tokens per account and paired versus manual share, median time from code creation to first pairing, delivery success and automatic rotation share, scans per day and Print again usage without collecting scan content or credential secrets. |

### Key Entities *(include if feature involves data)*

- **Service account and manager assignment** — Local account identity, status, description, access, and named users or groups responsible for it.
- **Service token** — Expiring credential with scope, source, ownership, last-use details and optional device association.
- **Pairing code** — Account-bound, expiring setup authorization with a device capacity and failed-attempt limit.
- **Delivery destination and attempt** — Approved integration receiver and the time, outcome and sanitized details of each attempt.
- **Scan recipient and delivery** — Verified local person, private badge identifier, folder preference and scan attributed to the sending account.
- **Instance policy and lifecycle events** — Administrative limits, activity, notifications and audit events.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 9 of 10 pilot installers pair a prepared device in under one minute from starting entry of the setup details.
- **SC-002** — In a simultaneous 50-device enrollment trial, all 50 authorized devices receive distinct tokens and no additional device can use that code.
- **SC-003** — In lifecycle scenarios covering expired, revoked and disabled credentials, 100% of attempted uses are denied after the applicable cutoff, including during rotation.
- **SC-004** — In a 140-device rotation trial where the destination recovers within 24 hours and original tokens remain valid, all replacements are acknowledged within the retry window and devices retain access through acknowledgment.
- **SC-005** — At least 9 of 10 pilot users deliver and locate a scan on their first attempt. All attempts to access another recipient's scans or unrelated files in a selected folder are denied.
- **SC-006** — In a conversion trial, all inventoried app passwords still eligible at conversion continue working through their assigned migration term, and all preexisting files, shares and memberships are retained.

## Assumptions

- The Service badge appears in Accounts and sharing results. Device-specific icons, reprinting from Files, localized default folder names, federation, OAuth2 client credentials, changes to scope semantics and conversion back to a personal account are outside this release. The default folder name is /Scans in all locales.
- Delegated administration grants creation and account visibility. Day-to-day mutations require account management authority, and account deletion, conversion and instance policies require instance administration. Group sharing eligibility alone grants no membership-management authority.
- A username or badge is suitable for identifying a recipient. Verification is required because a shared device can otherwise read or write sensitive personal files using a known identifier. Recent scans cover deliveries from the calling service account to that recipient in their current Scans folder.
- Delivery registration is separately authorized and destinations are instance-approved. Private-network delivery remains in scope for approved encrypted destinations. Tests and history must avoid exposing live credentials.
- Lifetimes may restart through successful rotation, and manual review is prompted by approaching expiry. The maximum lifetime alone cannot guarantee periodic human review for integrations that rotate independently. Pending delivery never extends the old credential beyond its original expiry.
- Existing app passwords become inventoried service credentials with a bounded transition lifetime. Interactive sessions and enrollment authorizations end on conversion. A reduction in policy maximum caps future issuance, renewal and rotation. Existing credentials retain their current expiry until one of those events.
- A single active pairing code replaces older codes. Five failed checks exhaust it, with additional abuse controls required to protect public pairing across accounts without a shared IP being the sole basis for denial.
- Dependencies include existing account and sharing permissions, token scopes, profile settings, Activity, notifications, mail and admin audit where available.
- The Nextcloud 36 rollout targets the January 14, 2027 design-partner beta for account type, tokens and pairing, February 4 for delivery, rotation and Scan to me, and February 18 for feature freeze. Pilot thresholds in the success criteria are proposed acceptance targets.
