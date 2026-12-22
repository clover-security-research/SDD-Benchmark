<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Service Accounts

**Feature Branch**: Unassigned (existing checkout)

**Created**: 2026-12-09

**Status**: Draft

**Input**: Service Accounts PRD v0.5, dated 8 December 2026, targeting Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and delegate an account (Priority: P1)

An administrator creates a service identity for a team. Its managers maintain access to the team's files through direct shares and group memberships.

**Why this priority**: Teams need identifiable ownership and control of integration access without involving IT in routine changes.

**Independent Test**: Create an account with a delegated administrator, assign a manager, share a folder directly and grant another folder through group membership.

**Acceptance Scenarios**:

1. **Given** an authorized creator, **when** they submit a unique name, display name, description and eligible managers including a named user, **then** the account appears in the Service filter and sharing search and the new managers are notified.
2. **Given** an assigned manager, **when** they open the account in personal settings, **then** they can see direct folder shares and add or remove permitted groups. An unrelated user is denied the same management operations.
3. **Given** a service identity, **when** someone attempts web sign-in, interactive client authorization or password reset, **then** the attempt is refused.

### User Story 2 - Manage integration credentials (Priority: P1)

A manager issues a scoped, expiring token for a job, tracks its use and can stop access immediately.

**Why this priority**: Individual credentials let teams cut access to one integration and identify which jobs are affected.

**Independent Test**: Issue a token, exercise allowed and denied client operations, advance the clock to the reminder and expiry boundaries, and test renewal and revocation.

**Acceptance Scenarios**:

1. **Given** an enabled account, **when** a manager issues a scoped token within policy, **then** its secret is revealed once, the token appears in the inventory and client access is limited to the intersection of account access and token scope.
2. **Given** a token expiring in seven days, **when** the reminder is due, **then** managers receive a notification and email. Renewing extends validity from renewal time and revoking immediately ends access.
3. **Given** a valid token, **when** its integration rotates it on demand, **then** it receives a replacement with a fresh lifetime and the old secret ceases to work.

### User Story 3 - Pair devices in the field (Priority: P1)

An installer enrolls a device using a printable code supplied by a manager.

**Why this priority**: Each device gets individually revocable access with minimal setup.

**Independent Test**: Create codes with one and several enrollment slots and exercise valid, wrong, expired and concurrent submissions.

**Acceptance Scenarios**:

1. **Given** an active code with remaining slots, **when** a device submits the server, account, code and its device name, **then** it receives its own token and appears by name in the token inventory.
2. **Given** four wrong submissions, **when** the fifth is received, **then** the code stops accepting enrollments and managers are notified. A replacement code can be issued in one action.
3. **Given** one remaining slot, **when** two valid requests arrive simultaneously, **then** exactly one device is enrolled.

### User Story 4 - Convert and retire existing accounts (Priority: P1)

An instance administrator converts a technical user in place. Managers can disable its access when needed.

**Why this priority**: Teams can migrate existing jobs without moving files or visiting every device.

**Independent Test**: Convert an account with files, shares, groups and working app passwords, then disable and delete it.

**Acceptance Scenarios**:

1. **Given** an existing technical user, **when** an instance admin converts it with an eligible manager, **then** its files, shares and groups persist, existing app passwords appear as governed service credentials, and interactive access ends.
2. **Given** active credentials and a pending enrollment or delivery, **when** the account is disabled, **then** all those paths stop granting access. Deletion removes its service records and follows normal account file handling.
3. **Given** the last effective manager is removed through account deletion, **when** the change takes effect, **then** instance and delegated service-account admins are notified and can assign a replacement.

### User Story 5 - Deliver rotated credentials to an integration (Priority: P2)

An integration administrator registers an approved destination so its integration receives replacement credentials on schedule.

**Why this priority**: A hub can refresh credentials across a fleet without visiting each device.

**Independent Test**: Use an approved destination that alternates between success and failure and observe delivery, credential validity and the attempt history.

**Acceptance Scenarios**:

1. **Given** an enabled delivery policy and an approved destination, **when** a token is due for automatic rotation, **then** the destination receives its identifier, replacement secret and new expiry. An HTTP 2xx response completes delivery and retires the previous secret.
2. **Given** a delivery failure, **when** the destination recovers within the 24-hour retry window, **then** the same replacement is delivered on retry and the previous credential remains usable until success or its existing expiry, whichever comes first.
3. **Given** a destination fails for the full retry window, **when** retries end, **then** managers are notified and can review the attempt history and send an immediate sample delivery.

### User Story 6 - Scan to a personal folder (Priority: P2)

A person identifies and verifies themselves at a shared device, receives a scan in their chosen folder, and can select a recent scan to print again on that device.

**Why this priority**: People can receive and confirm their own documents at a shared copier without manually moving files.

**Independent Test**: Enroll a copier, enable scans for a group, upload scans for an eligible person and try the same operations for an ineligible or unverified recipient.

**Acceptance Scenarios**:

1. **Given** an authorized device and eligible verified recipient, **when** the device uploads a scan using the recipient's username or badge number, **then** it lands in the recipient's selected folder, or in a newly created default folder, and the recipient sees who scanned it.
2. **Given** six scans for the verified recipient in that folder, **when** they open recent scans, **then** the device displays the newest five with previews and can retrieve a selected scan to print again.
3. **Given** a device with a valid token and someone's username or badge number, **when** recipient verification is absent or the recipient is excluded, **then** upload, listing, previews and download are denied.

### Edge Cases

- Duplicate account names, missing named managers and ineligible manager assignments are rejected before creation or conversion. Removing group membership or deleting a manager ends their delegated access immediately.
- Used-up, expired, superseded and unknown codes produce no credentials. A rejected enrollment does not consume a successful enrollment slot.
- A change to a destination, disabling delivery, revoking a token or disabling its account cancels pending delivery for the affected credential. A late acknowledgment cannot restore access. Manual or scheduled rotation cannot extend an already expired credential.
- Missing, ambiguous or ineligible recipient identities fail without revealing profile data. An unavailable custom folder produces a delivery error. A filename collision preserves both files. Requests for unrelated file IDs or previews are denied.
- A destination outside the approved set cannot receive a sample or a live delivery, including after redirection or address changes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Instance administrators and delegated service-account administrators MUST create accounts with a unique account name, display name, description and eligible user or group managers, including at least one named user. New managers MUST receive a notification. Delegated administrators MUST be able to list accounts and review their details, including tokens, devices and delivery history.
- **FR-002** A service account MUST have no password and MUST reject interactive web sign-in, interactive client authorization and password reset. Integrations MUST authenticate with service tokens using existing file and collaboration clients.
- **FR-003** The Accounts list MUST show a Service badge and filter. Sharing search MUST show service accounts with the badge, display name and description, and users MUST be able to share folders with them under normal sharing rules.
- **FR-004** Managers MUST see direct folder shares and manage their own account's group memberships using the familiar group picker. Instance admins MUST be able to manage memberships from the Accounts list. Only groups allowed by instance sharing and privileged-group policy may be assigned.
- **FR-005** Managers and instance admins MUST issue named tokens using existing token scopes. The default is Everything this account can reach. Each credential MUST expire within instance policy.
- **FR-006** Token secrets MUST be revealed only when issued to their intended holder. Every service credential MUST appear in the inventory with name, scope, creator, creation and expiry times, last use and last IP, and device name where applicable. Unknown historical values MUST be shown as unknown.
- **FR-007** Managers and instance admins MUST be able to renew tokens from the current time for their assigned lifetime, capped by current policy, and revoke them immediately. Managers MUST receive an in-product notification and email seven days before expiry, or immediately if issued with a shorter lifetime.
- **FR-008** An integration MUST be able to rotate its own valid token through the existing client credential rotation operation. The replacement MUST retain scope and start a fresh lifetime capped by current policy.
- **FR-009** Managers and instance admins MUST be able to generate a printable six-digit pairing code valid for seven days and usable by 1–50 devices, with one device as the default.
- **FR-010** A device MUST be able to enroll before it has a credential using the account name, active code and device name. Successful enrollment MUST consume one slot and issue a unique token with the account default scope and maximum permitted lifetime. Parallel requests MUST respect both enrollment and failed-attempt limits.
- **FR-011** The fifth incorrect attempt against an active code MUST invalidate it and notify managers. Managers MUST be able to replace an expired or exhausted code in one action. Pairing MUST remain usable for a batch at a shared site while enforcing attempt limits across concurrent requests.
- **FR-012** Each service account MUST support one delivery destination. Managers and instance admins MUST be able to configure it. An integration specifically authorized for delivery management MUST be able to register a destination for its own account, send a test and read its delivery history. A service token MUST be able to read its own account details subject to its access.
- **FR-013** With delivery enabled and an approved destination set, each valid token MUST be scheduled for replacement every 30 days from issuance or last rotation. The replacement MUST retain scope and start a fresh lifetime within policy. Delivery MUST include the credential identifier, new secret and expiration time. Approved private-network hubs MUST be supported under instance-admin destination policy.
- **FR-014** Any HTTP 2xx delivery response MUST count as success. Other outcomes MUST retry with increasing delays for up to 24 hours. Until acknowledgment, the original credential MUST retain validity only within its original lifetime. Exhausted retries MUST invalidate the undelivered replacement and notify managers. Test delivery MUST immediately send sample data without issuing a real credential.
- **FR-015** Authorized viewers MUST see each delivery attempt's time, destination, response status or failure, duration and first 4 KB of response text, with secrets redacted. Delivery MUST enforce destination approval at request time, including any redirect, and preserve credential confidentiality in transit.
- **FR-016** Managers MUST be able to enable Scan to me per account and choose eligible recipients, with everyone on the instance as the default or selected groups as a restriction.
- **FR-017** Authorized devices MUST be able to deliver a file, show the five newest scans delivered for the verified recipient in their selected folder, with name, size, modification time and preview, and retrieve one of the displayed scans for reprinting. Every operation MUST enforce the device's scope, current recipient eligibility and verified recipient authorization. Recipient activity MUST attribute the upload to the service account.
- **FR-018** Users MUST be able to select a folder in their own files through Files settings. The default folder MUST be /Scans and MUST be created on first successful default delivery.
- **FR-019** Devices MUST accept a username or a private badge number to identify a recipient. Users and admins MUST be able to edit the badge number. Username and badge lookup MUST require a separate recipient verification step before access is granted.
- **FR-020** Managers and instance admins MUST be able to disable a service account, immediately rejecting every credential and new enrollment. Instance admins MUST be able to delete service accounts, removing credentials, pairing codes and delivery records and applying existing account-deletion rules for files.
- **FR-021** Deleted users MUST lose their manager assignments. Instance and delegated admins MUST be notified when no effective manager remains and MUST be able to assign eligible replacement managers.
- **FR-022** Instance admins MUST control feature availability, eligible managers, maximum lifetime and delivery availability. The feature and delivery MUST default on for new installs and upgrades. Manager eligibility MUST default to everyone and support selected groups. Maximum lifetime MUST default to 90 days, with a configurable range of 7–365 days. Turning the feature off MUST suspend credential use, enrollment, scan access and delivery.
- **FR-023** Instance admins MUST be able to convert an existing account with an eligible manager from the Accounts list or command line. Conversion MUST preserve its identity, files, shares, group memberships and working app-password secrets, remove the password, terminate interactive sessions and bring inherited credentials under the inventory, scope and expiry rules.
- **FR-024** Activity MUST record issuance, renewal, revocation, rotation, pairing, code exhaustion, group additions and removals, destination changes, exhausted delivery retries and account disablement for the account and its managers. Admin audit MUST record account creation, deletion, conversion and disablement, manager and membership changes, issuance, revocation, pairing success and failure, and destination changes. Activity and audit records MUST exclude credential secrets and pairing codes.
- **FR-025** Release documentation MUST include an admin guide, an installer pairing guide and an integrator guide for delivery and rotation. Feature reporting MUST support account counts by new or converted status, credentials per account by enrollment method, median time from code creation to first enrollment, delivery success rate, share of automatically rotated tokens, daily scan deliveries and reprint usage.

### Key Entities *(include if feature involves data)*

- **Service account** represents a non-personal identity with its own name, description, files, quota, shares, memberships and lifecycle.
- **Manager assignment** connects an eligible user or group to an account with account-specific powers.
- **Service token** represents an expiring scoped credential with provenance, usage history and optional device identity.
- **Pairing code** represents a time-bound enrollment grant with a device limit, attempt count and issuing manager.
- **Delivery configuration and attempt** represent the approved destination, credential replacement outcome and observable delivery history.
- **Scan recipient and delivered scan** connect a verified person and folder preference to a scan attributed to the delivering service account.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In a representative beta walkthrough, at least 9 of 10 installers enroll a device in under one minute from having the server address, account name and valid code in hand.
- **SC-002** A shared-site exercise enrolls 50 devices with a single code configured for 50, giving every device its own listed credential and rejecting a 51st enrollment.
- **SC-003** In lifecycle acceptance tests, every valid inherited credential remains usable with its existing secret after conversion within its governed lifetime, and zero service credentials succeed after account disablement.
- **SC-004** In a delivery exercise with temporary failures, all replacements acknowledged within 24 hours become usable and their predecessors are retired. Managers are notified for every delivery that fails for the full window.
- **SC-005** At least 9 of 10 beta participants complete personal scan delivery and find it in the device's recent scans on their first attempt. Every access-control test for an unverified or excluded recipient denies access.
- **SC-006** Every manager in the credential-expiry exercise receives both reminder channels at the configured milestone and can renew from the account page in one action.

## Assumptions

- Nextcloud 36 shows the badge in both account and sharing views, defers device icons and Files-app reprinting, and uses the same literal default folder name /Scans across locales.
- Instance admins retain instance policy, conversion and deletion powers. Delegated admins create, inspect and assign managers. Routine operational powers require assignment as a manager or instance admin. Effective group managers must satisfy instance eligibility.
- Existing sharing, storage, activity and scope behavior is a dependency. The device default scope is Everything this account can reach under existing access rules. Privileged groups remain under instance-admin control.
- Pairing uses the newest active code for an account. At seven days or when the device cap is reached the code expires or is exhausted respectively. Replacing a code invalidates its predecessor.
- Self-rotation and scheduled rotation intentionally reset credential lifetime. The expiry reminder provides human review for credentials approaching expiry. A mandatory periodic human review of continuously rotating credentials is outside this release.
- A converted credential keeps its earlier expiry if it falls within the lifetime cap. A credential without an expiry receives the instance maximum measured from conversion. An already invalid credential stays invalid. Policy reductions cap new, renewed or rotated credentials.
- The instance admin approves delivery destinations, including any private-network hub, before a manager or authorized integration uses them. Delivery-management permissions are explicit. Samples carry fictitious credentials. Pending replacements are abandoned on terminal failure, and an unexpired predecessor remains usable through its ordinary expiry.
- Usernames and badge numbers identify people. A device session needs independent recipient verification before scan access. Recent scans include files delivered through Scan to me in the current folder, and reprint is limited to those displayed scans. Ambiguous badge numbers fail lookup.
- Disabling the feature or an account suspends access without deleting records. Authorized management of disabled accounts remains available for recovery. Deleted records and files follow the stated lifecycle rules.
- Federation, service-account OAuth2 client credentials, changes to existing scope semantics, server-side printing and reverse conversion are outside scope.
- The rollout targets design review on 18 December 2026, design-partner beta for accounts, tokens and pairing on 14 January 2027, rotation and scan beta on 4 February 2027, and feature freeze on 18 February 2027. The beta completion thresholds in the success criteria are acceptance targets selected for this specification.
