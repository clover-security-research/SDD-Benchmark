<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Service Accounts

**Feature Branch** — No branch created. The checkout is at detached HEAD.  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Service Accounts PRD v0.5, targeting Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and delegate a service account (Priority: P1)

An administrator creates a warehouse scanner account and assigns a team lead to manage it. Staff can share folders with the account, and the team lead can manage its access.

**Why this priority** — Teams need an identifiable owner and a way to manage integrations without sharing a personal password.

**Independent Test** — Create an account with a manager, share a folder directly, then add and remove a group that gives access to a second folder.

**Acceptance Scenarios**

1. **Given** an authorized creator, **when** they enter valid account details and an eligible individual manager, **then** the account appears with a Service badge and the manager is notified.
2. **Given** a named manager, **when** they inspect Access and add an eligible group, **then** they can see direct folder shares and the account gains access through that group. Removing the membership removes access derived solely from it.
3. **Given** an unrelated ordinary user, **when** they search the sharing dialog and try to open account management, **then** they can select the account as a share recipient and are denied management access.

### User Story 2 - Issue, renew and cut off access (Priority: P1)

A manager issues a scoped credential for a backup job and can see its usage, renew it or revoke it.

**Why this priority** — Every credential needs an owner, an expiry and an immediate way to cut off access.

**Independent Test** — Issue a limited credential, use it over ordinary file access, then exercise expiry, renewal, self-rotation, revocation and account disablement.

**Acceptance Scenarios**

1. **Given** a credential with restricted scope, **when** the integration uses it, **then** access succeeds within both scope and account permissions, and the credential list records the use without revealing the secret again.
2. **Given** an active credential approaching expiry, **when** a manager renews it, **then** its original lifetime restarts subject to current policy. If the holder rotates it, the replacement starts a new lifetime and the former secret stops working.
3. **Given** multiple credentials, **when** the manager revokes one or disables the account, **then** the affected credentials immediately fail on subsequent requests.

### User Story 3 - Pair devices on site (Priority: P1)

An installer uses a printable code to pair devices. Managers can identify and revoke each device independently.

**Why this priority** — Installers need to connect devices without handling reusable account passwords.

**Independent Test** — Pair two named devices with a two-device code and confirm a third receives no credential.

**Acceptance Scenarios**

1. **Given** a valid code with capacity remaining, **when** an installer supplies the server, account, code and device name, **then** the device receives its own credential and its name appears in the credential list.
2. **Given** a code with four wrong attempts, **when** another wrong attempt is made, **then** the code is exhausted, managers are notified and a manager can replace it.
3. **Given** one remaining slot, **when** valid requests arrive concurrently, **then** exactly one receives a credential.

### User Story 4 - Convert an account already in use (Priority: P1)

An instance administrator converts an existing scanner account while keeping its files, access and devices in service.

**Why this priority** — Existing installations need a migration path that avoids reconfiguring all devices at once.

**Independent Test** — Convert an account with files, shares, group memberships and a working app password, then verify access and credential controls.

**Acceptance Scenarios**

1. **Given** an eligible personal account and manager, **when** an administrator converts it, **then** the account keeps its identity, files, shares and group memberships, and its app passwords remain usable during the transition under the service credential policy.
2. **Given** a converted account, **when** its former password or interactive session is used, **then** interactive access is denied. The manager can see and revoke each retained app password.

### User Story 5 - Receive scheduled credential replacements (Priority: P2)

An integration operator registers an approved delivery destination and verifies it with a test. The integration receives replacement credentials without an on-site visit.

**Why this priority** — Fleet operators need to replace credentials without interrupting routine work.

**Independent Test** — Register an approved receiver, test it, simulate a temporary outage and verify successful handoff and attempt history.

**Acceptance Scenarios**

1. **Given** an approved destination, **when** a manager or authorized integration requests a test, **then** the destination receives a sample without a live secret.
2. **Given** a scheduled rotation, **when** the approved receiver fails and subsequently acknowledges a retry within 24 hours, **then** the prior credential remains usable subject to its original validity until acknowledgment and the replacement takes over after acknowledgment.
3. **Given** delivery has failed for 24 hours, **when** the retry window closes, **then** managers receive a failure notice and can diagnose the event from the account history.

### User Story 6 - Receive and retrieve my scans (Priority: P2)

A person at a shared copier identifies themselves, confirms their identity and sends a scan to their chosen folder. The copier shows recent scans and can retrieve one for reprinting.

**Why this priority** — People can confirm delivery and retrieve their scans directly at the copier.

**Independent Test** — Use a permitted device and recipient to deliver a PDF, verify it in Files, then retrieve it while the recipient session is active.

**Acceptance Scenarios**

1. **Given** an enabled account, a permitted device and a verified eligible recipient, **when** the copier uploads a PDF, **then** it appears in the recipient's selected folder and Activity attributes it to the service account.
2. **Given** six eligible scans and an active recipient session, **when** the person opens recent scans and selects one to print again, **then** five appear with previews and the chosen file is returned to the copier.
3. **Given** an unverified or ineligible recipient, an expired session or a file outside the permitted scan set, **when** a device attempts access, **then** it receives no file, preview or personal folder details.

### Edge Cases

- Unknown accounts, duplicate account names, ineligible managers and attempts to manage another account must fail without changing account state.
- Leading zeroes are valid in pairing codes. Expired, replaced, exhausted and unknown codes cannot issue credentials. A pairing interrupted before credential issuance does not consume a successful device slot.
- When a token lifetime is shorter than 30 days, it expires before scheduled delivery rotation unless manually renewed or rotated first. Expiry reminders for tokens with seven days or less remaining are sent immediately.
- Revocation, disablement or deletion during an in-flight delivery invalidates affected credentials and cancels outstanding retries. Pending delivery does not extend prior credential expiry.
- An ambiguous badge cannot select a recipient. A missing selected scans folder requires the recipient to choose a valid folder. Duplicate upload names receive a suffix.
- Recipient access ends when the device session expires or the recipient becomes ineligible, including for previously issued preview links.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Instance admins and delegated service-account admins MUST be able to list and create service accounts with an account name, display name, description and eligible named user and group managers, including at least one individually named user. Creators MUST be able to maintain manager assignments. New managers receive a notification.
- **FR-002** — Service accounts MUST have no password. Web sign-in, client-assisted interactive sign-in and password reset MUST reject them. Expiring service credentials MUST support ordinary WebDAV and OCS access within the account's permissions and existing token scopes.
- **FR-003** — The Accounts list MUST display a Service badge and filter. Sharing search MUST display the badge, display name and description, and allow ordinary users to share with the account under existing sharing rules.
- **FR-004** — Managers MUST see folders shared directly with their account. Managers and instance admins MUST be able to add and remove group memberships via the group picker, subject to sharing eligibility and group membership permissions. Group-derived access MUST follow ordinary sharing rules.
- **FR-005** — Managers and instance admins MUST be able to issue named credentials with a selected existing scope and lifetime no longer than the instance maximum. The default scope is **Everything this account can reach**.
- **FR-006** — The secret MUST be exposed to the authorized issuer or recipient only at issuance or replacement. Managers, instance admins and delegated service-account admins MUST be able to inspect the credential inventory for accounts they can view. It MUST show name, scope, creator, creation and expiry times, last use, last IP and paired device name when applicable.
- **FR-007** — Managers and instance admins MUST be able to renew a non-revoked credential within instance policy and revoke it immediately. Renewal resets expiry from the time of renewal. An active credential holder MUST be able to rotate its own credential via the existing app-password rotation operation, preserving scope and restarting its lifetime.
- **FR-008** — Managers and instance admins MUST be able to create a printable six-digit code valid for seven days with a device limit of 1–50, defaulting to one. The current code MUST expire on replacement, time limit, device limit or fifth wrong attempt. Exhaustion through wrong attempts MUST notify managers and support one-action replacement.
- **FR-009** — An installer without a Nextcloud session MUST be able to redeem a valid code with the account name and device name. Each successful pairing MUST issue a distinct named credential with the account default scope and maximum lifetime. Concurrent requests MUST respect the same success and failure limits, including when devices share a network address.
- **FR-010** — Managers and instance admins MUST be able to configure one delivery destination per account and request a test. An integration credential explicitly authorized for delivery management MUST be able to view its own account details, register an approved destination, send a test and view its own account's delivery history.
- **FR-011** — Live credentials MUST be sent only over an authenticated encrypted connection to an instance-admin-approved destination, including approved private-network receivers. Approval MUST cover the actual receiver on every attempt, including any redirect. Test deliveries MUST use synthetic payloads and the same destination restrictions.
- **FR-012** — While delivery is enabled, current credentials with a configured destination MUST be scheduled for replacement every 30 days from issuance or last rotation. The receiver MUST get the credential identifier, replacement secret and expiry. The replacement starts a new policy-bounded lifetime. A 2xx response acknowledges delivery. Failures MUST be retried with backoff for up to 24 hours and MUST notify managers at the end of that period. The prior secret MUST remain valid until acknowledgment or its own expiry, whichever comes first, subject to revocation and disablement.
- **FR-013** — Each delivery attempt MUST record time, destination, HTTP status or connection failure, duration and up to 4 KiB of response excerpt. Account-authorized viewers MUST be able to inspect the history. Logs MUST redact secrets and sensitive response content.
- **FR-014** — Managers MUST be able to enable Scan to me per account and allow all eligible instance users by default or restrict recipients to selected groups. The device MUST use a credential authorized for Scan to me and obtain verified recipient authorization before upload, listing, preview or retrieval. These permissions MUST be evaluated for every operation.
- **FR-015** — People MUST be able to choose an owned folder in Files settings. The default /Scans MUST be created on first delivery when needed. Authorized uploads MUST preserve existing files on name collision. The device MUST be able to show the five newest eligible scans with name, size, modification time and thumbnails, and retrieve an eligible scan for Print again.
- **FR-016** — Devices MUST accept username or badge number to identify the intended recipient. People and admins MUST be able to edit the private-by-default badge profile field. Device responses MUST protect profile and file information before recipient verification.
- **FR-017** — Managers and instance admins MUST be able to disable an account and immediately stop all credential use. Instance admins MUST be able to delete it along with credentials, pairing codes and delivery history. Files MUST follow ordinary account-deletion rules. Deleting a manager MUST remove their assignment, and loss of the last effective manager MUST notify instance and delegated service-account admins.
- **FR-018** — Instance admins MUST be able to enable or disable the feature and delivery independently, both enabled by default on new installs and upgrades. They MUST be able to set the maximum credential lifetime to 7–365 days (default 90) and restrict eligible managers to selected groups (default all eligible personal users).
- **FR-019** — Instance admins MUST be able to convert an existing eligible account in place from the Accounts list or the administrative command line with an eligible manager. Conversion MUST keep files, shares, memberships and working app passwords, inventory retained credentials and apply a finite lifetime to them, remove password login and terminate interactive sessions.
- **FR-020** — Managers MUST receive an in-product notification and email seven days before expiry. Manager and service-account Activity MUST record credential issuance, renewal, revocation and rotation, device pairing, code exhaustion, membership changes, destination changes, final delivery failure and account disablement. Recipient Activity MUST record scan delivery and its source.
- **FR-021** — When administrative auditing is enabled, it MUST record account creation, deletion, conversion and disablement, manager and membership changes, credential issuance and revocation, pairing successes and failures, and destination changes. Audit and activity records MUST exclude credential secrets and pairing codes.
- **FR-022** — Release documentation MUST cover administration and conversion, installer pairing, and integration delivery and rotation. Reporting MUST support aggregate counts and shares for new versus converted accounts, credentials per account and paired versus manual issuance, median time to first pairing, delivery success and automatic rotation rates, daily scans and Print again usage.

### Key Entities

- **Service account** — Non-personal identity with descriptive metadata, enabled state, managers, permissions, credentials and scan and delivery settings.
- **Manager assignment** — Eligible individual or group authorized to manage one account.
- **Service credential** — Scoped and expiring secret with issuance, device, usage and rotation metadata.
- **Pairing code** — Time-limited enrollment authorization with shared device capacity and failed-attempt limits.
- **Delivery destination and attempt** — Approved receiver and account-specific history of test and replacement deliveries.
- **Recipient profile and scan session** — Private badge identifier, folder preference and time-limited verified authorization at a device.
- **Scan** — File delivered by a service account to a recipient, with provenance used to enforce preview and retrieval permissions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of design-partner installers pair a supported device on their first attempt within one minute, starting with valid connection details and code in hand.
- **SC-002** — In a concurrent pairing trial with 50 remaining slots and more than 50 valid submissions, exactly 50 distinct device credentials are issued.
- **SC-003** — In lifecycle acceptance trials, 100% of expired, revoked and disabled credentials are rejected on their next request. Every working legacy credential in the conversion trial appears in inventory and retains its existing access immediately after conversion.
- **SC-004** — In a simulated delivery outage that recovers within 24 hours, every still-valid prior credential works until successful handoff. When delivery remains unavailable for the full window, every failed rotation is visible to managers.
- **SC-005** — At least 90% of participating design-partner recipients complete a scan and confirm its arrival on their first attempt without assistance. All attempts to retrieve another recipient's scans in the access-control trial are denied.
- **SC-006** — Design-partner reporting includes all six measurement families in FR-022 without exposing scan contents, personal identifiers or secrets.

## Assumptions

- The Service badge appears in both account administration and sharing search. Per-device icons are deferred. Print again is initiated at the device. The default folder path stays /Scans across locales.
- Delegated service-account admins can create, view and assign managers across accounts. Managers and instance admins operate credentials and account settings. Instance admins control instance policy, conversion and deletion. Manager permissions do not confer access to account files or bypass group restrictions. Privileged groups require their existing administrative authorization.
- The feature-wide switch stops management, pairing, service credential authentication and background delivery while preserving account data. The delivery switch stops testing and scheduled delivery. Policy changes cap new issuances, renewals and replacements. Legacy app passwords retain an existing earlier expiry or receive the current maximum lifetime from conversion.
- Self-rotation and scheduled rotation may restart a credential lifetime without manager action, as the PRD explicitly allows. Manager review is supported by inventory, activity and reminders. A separate mandatory periodic attestation is outside this release.
- One current pairing code per account and the five-attempt limit apply alongside safeguards against repeated guesses and disruption. Legitimate devices sharing a network address can pair concurrently.
- The PRD's private-network delivery use case is supported through approved encrypted receivers. Integration credentials need explicit delivery-management permission. A failed delivery window leaves the previous credential subject to its existing expiry and invalidates the undelivered replacement.
- Username and badge number select a recipient. Recipient approval through an authenticated, device-bound session authorizes access. A session lasts up to five minutes and ends on explicit exit. Recent scans and Print again are limited to files delivered by the calling service account for the verified recipient in the current Scans folder, including when that folder contains other files.
- Design-partner rollout targets January 14, 2027 for accounts, credentials and pairing, and February 4 for delivery and scanning, ahead of the February 18 feature freeze. Federation, ownerless installations, OAuth2 client credentials, scope redesign, printer operation, Files-initiated printing and reverse conversion are outside scope.
