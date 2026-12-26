<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Service Accounts

**Feature Branch**: Detached checkout

**Created**: 2026-12-25

**Status**: Draft for Nextcloud 36

**Input**: Service Accounts PRD v0.5, 8 December 2026. Teams need to own the credentials used by their devices and integrations, identify which one was used, and retire it without disrupting the others.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hand a warehouse account to its team (Priority: P1)

A delegated administrator creates Warehouse scanners and names Tomasz as manager. Tomasz opens his notification, finds the account in Personal settings, and gives it access to the Hall 3 folders.

**Why this priority**: A named owner and visible access replace an undocumented shared password.

**Independent Test**: Use a delegated administrator, a warehouse lead, a folder owner and an unrelated user to provision and share with one account.

**Acceptance Scenarios**

1. **Given** an eligible warehouse lead, **when** the administrator creates the account with that lead, **then** the lead receives a management notification and the account appears under the Service filter.
2. **Given** a direct folder share and a permitted warehouse group, **when** the lead opens Access and adds the group, **then** the direct share and membership are visible and group-shared folders become accessible. Removing the group withdraws access derived solely from it.
3. **Given** an unrelated user, **when** they search the sharing dialog, **then** they can find and share with Warehouse scanners. An attempt to manage its credentials is refused.

### User Story 2 - Migrate and control a backup credential (Priority: P1)

An administrator converts the existing backup account. Its manager can identify the nightly job, limit its access, renew it before expiry and stop it immediately.

**Why this priority**: Customers can retire shared passwords while keeping existing jobs running.

**Independent Test**: Convert a fixture with a file, a share and a working app password. Exercise the old job, issue a scoped credential and try each sign-in method.

**Acceptance Scenarios**

1. **Given** an existing backup job, **when** its account is converted, **then** the job still reaches its files, its credential is listed, and interactive sign-in and password recovery are refused.
2. **Given** a read-only token, **when** the job reads and then tries to write a covered file, **then** only the read succeeds. The manager can see the last use and revoke that job alone.
3. **Given** multiple working credentials, **when** the manager disables the account, **then** every subsequent authenticated request using any of them is rejected.

### User Story 3 - Pair a floor of devices (Priority: P1)

A lead prints a setup sheet. Days later an installer types the server address, account name and short code on each device. The lead can identify and revoke one device by name.

**Why this priority**: Installation can proceed without giving technicians a reusable account credential.

**Independent Test**: Issue a two-device code and pair three named devices from the same site.

**Acceptance Scenarios**

1. **Given** two remaining places, **when** three devices submit the correct code concurrently, **then** exactly two receive distinct listed tokens and the third receives none.
2. **Given** an active code, **when** the fifth wrong attempt arrives, **then** managers receive a notice, even the correct code stops working, and a manager can issue a replacement in one action.

### User Story 4 - Keep a scanner hub connected (Priority: P2)

An integrator registers the hub to receive replacement credentials. The manager can test delivery and diagnose a missed handover.

**Why this priority**: A fleet can change credentials without a technician visiting every copier.

**Independent Test**: Exercise a delivery destination that fails temporarily and then acknowledges a replacement.

**Acceptance Scenarios**

1. **Given** a due token and a temporary outage, **when** delivery fails and later succeeds, **then** the hub receives the replacement, the manager sees both attempts and the previous credential stops working on acknowledgement.
2. **Given** continuous failures, **when** 24 hours elapse, **then** retries stop and managers receive a failure notification.

### User Story 5 - Deliver and reprint a ward scan (Priority: P2)

Dr. Aydin chooses Referrals as her Scans folder. At an enabled copier she identifies herself, scans a letter, checks its thumbnail and requests another print.

**Why this priority**: Direct delivery removes manual sorting and lets the person verify receipt before leaving.

**Independent Test**: Use two people with different folders, one group-restricted copier and six files with different modification times.

**Acceptance Scenarios**

1. **Given** an eligible person, **when** she delivers a scan, **then** it appears in her chosen folder, Activity identifies the copier account, and the copier shows her five newest files with previews.
2. **Given** a current scan session, **when** she chooses Print again, **then** the requesting device receives the selected file. A request for a file outside her Scans folder is refused.
3. **Given** a person outside the allowed group, **when** the device requests upload, list, preview or reprint for that person, **then** each request is refused.

### Edge Cases

- Concurrent correct and incorrect pairing attempts respect both limits. Expired, exhausted and superseded codes never issue a credential.
- Expiry, revocation, disablement and deletion override any pending delivery grace period. A late delivery acknowledgement cannot reactivate a credential.
- A duplicate scan filename receives a suffix and preserves both documents. An unavailable custom folder or exhausted quota produces a visible failure without silently delivering elsewhere.
- An unknown or ambiguous badge and a deleted recipient yield no files or personal details. Removing the last eligible manager alerts administrators and leaves the account available for reassignment.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Observable requirement |
| --- | --- |
| FR-001 | Instance admins and delegated Service accounts admins can list all service accounts, inspect details, create an account with a unique account name, display name, description and managers, and assign managers. Creation requires at least one eligible named user and may also include groups. Newly assigned managers receive a notification. |
| FR-002 | A service account has no password and authenticates only with listed service credentials. Web login, interactive client authorization (Login Flow v2) and password reset refuse it. Existing interactive sessions end on conversion. |
| FR-003 | Accounts shows a Service badge and filter. Sharing search shows display name, description and Service badge. Users can share folders with the account under ordinary sharing rules. |
| FR-004 | Personal settings lists the accounts a person manages, including through manager groups. Access shows direct folder shares and groups. Managers and instance admins can add and remove eligible memberships using the sharing group picker, including from Accounts for admins. Membership changes respect existing authority to grant access and cannot confer administrative privileges. |
| FR-005 | Managers and instance admins can issue a named token using existing token scopes, defaulting to Everything this account can reach. Effective access requires both account permission and token scope. Each token has a positive lifetime within instance policy. |
| FR-006 | Show the secret once on issue. List every credential with name, scope, creator, creation and expiry times, last use, last IP and paired device name where applicable. Distinguish unused credentials and unavailable historical metadata. |
| FR-007 | Managers and instance admins can renew in one action from now for the token lifetime within current policy, or revoke immediately. Managers receive email and an in-product reminder seven days before expiry. |
| FR-008 | A valid integration can use the existing app-password rotation operation to replace only its own token and start a new lifetime without changing scope. Human review is tracked separately from secret replacement. |
| FR-009 | Managers and instance admins can print a six-digit code valid for seven days, for 1–50 devices inclusive, default one. |
| FR-010 | A device without a user session supplies server address, account name, code and device name. Each successful pairing consumes one place and issues a distinct device-named token at the account default scope and instance maximum lifetime. Parallel installers behind one site address can use the remaining places. |
| FR-011 | Count wrong attempts against the active code across devices. Exhaust it at five failures and notify managers. Managers can replace exhausted or expired codes in one action. |
| FR-012 | Each account has one delivery destination. Managers and instance admins can configure and test it. An authorized integration can inspect its own account, register its destination, send a test and inspect its delivery history. Destinations receiving credentials require administrator-approved trust, including customer LAN hubs and any redirect destination. |
| FR-013 | With delivery enabled and configured, automatically replace each current token every 30 days. Send its identifier, new secret and expiry to the destination. Start a fresh lifetime within policy and preserve scope. Keep the old credential usable during handover subject to the limits under Edge Cases. |
| FR-014 | Any successful response in the 2xx range acknowledges delivery. On failure retry with increasing intervals for up to 24 hours. A manual test sends an immediate sample without a live credential. Allow up to three approved redirects and a ten-second request timeout. |
| FR-015 | Each attempt records time, destination, response status or connection failure, elapsed time and up to the first 4 KB of response text, with credentials redacted. Account managers, authorized administrators and authorized integrations can diagnose failures from these records. |
| FR-016 | Managers can enable Scan to me per account and select all instance users (default audience) or specified groups. Disabling it blocks every scan operation. |
| FR-017 | An enabled, authorized device can upload for an eligible recipient, list that folder’s five newest files by modification time with name, size, time and thumbnail, and retrieve a selected file for printing. Every operation checks the current recipient, folder and applicable permissions before access. |
| FR-018 | People can choose any folder in their own files in Files settings. First successful delivery creates the default /Scans if needed. |
| FR-019 | Devices accept a username or badge number to identify the recipient. Badge number is a private-by-default profile field editable by its owner and instance admins. Viewing or retrieving personal files requires confirmation by the identified person. |
| FR-020 | Managers and instance admins can disable an account immediately. Only instance admins can delete it. Deletion removes credentials, codes, pending deliveries and delivery history. Files follow standard account-deletion rules. |
| FR-021 | Removing a manager’s user account removes that assignment. If nobody remains to manage the service account, notify instance admins and delegated admins. |
| FR-022 | Instance admins control feature availability (on for new installs and upgrades), maximum lifetime (90 days by default, configurable from 7 through 365), manager eligibility (everyone or selected groups) and instance-wide delivery (on by default). When delivery is off, automatic, integration-initiated and test deliveries cannot send credentials or samples. |
| FR-023 | Instance admins can convert an existing account in place from Accounts or the administrative command line with a named manager. Preserve identity, files, shares, memberships and working app passwords. Inventory those credentials and apply expiry and revocation controls at conversion. |
| FR-024 | Account and manager Activity records token issue, renewal, revocation and rotation, device pairing, exhausted codes, group changes, destination changes, 24-hour delivery failure and disablement. Notify managers of exhausted codes and failed handovers. Recipient Activity identifies the delivered file and scanning account. |
| FR-025 | Administrative audit records account creation, conversion, disablement and deletion, manager and membership changes, token issue and revocation, pairing successes and failures, and destination changes. Records identify the account and actor where known and exclude secrets. |
| FR-026 | Provide an admin manual page, printable installer pairing instructions and an integrator guide covering registration, rotation, acknowledgement and failed handovers. |
| FR-027 | Report per-instance account counts and converted share, tokens per account and paired share, median creation-to-first-pair interval, delivery success rate, automatically rotated share, daily scan deliveries and reprint usage. |

### Key Entities *(include if feature involves data)*

- **Service account and manager assignment** — A local non-personal identity owns files, receives shares and has group memberships. Its named users and manager groups carry stewardship independently of file access.
- **Service token and device** — One credential represents one integration or paired device. Its inventory entry connects effective scope, lifetime and use history to the account.
- **Pairing code** — An account invitation with an expiry, device allowance, consumed places and failed-attempt count.
- **Destination and delivery attempt** — The account’s registered receiver and the outcome of each test or credential handover.
- **Scan recipient** — A person identified by username or private badge, with a chosen folder and access governed by the scanning account’s audience.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In beta acceptance testing, a warehouse lead can find their account, identify its direct shares and manage a permitted group without administrator assistance.
- **SC-002** — An installer with a setup sheet can pair a device in under one minute from first entry to confirmation. Measure installer time separately from the days a printed code may await installation.
- **SC-003** — In a migration trial, every previously working app password remains usable within its permissions and appears in inventory. After disablement, zero credentials succeed, including those awaiting replacement.
- **SC-004** — Across a 140-device fleet trial, every acknowledged handover retires its old credential; every handover still failing after 24 hours is visible to managers.
- **SC-005** — In the ward trial, each participant can identify their delivered document from its preview and request a reprint unaided. No participant receives another person’s files.
- **SC-006** — For a backup account with a 90-day review interval, automatic and self-rotation preserve continuity within the interval and cannot extend unattended access past the review deadline.

## Assumptions

- To reconcile unattended rotation with quarterly review, each token has a separate manager-review deadline, initially one approved lifetime from issue. Human renewal resets both clocks. Rotation refreshes the secret lifetime only. Access ends at the earlier deadline, with reminders based on that date.
- Conversion caps remaining legacy credential life at the instance maximum and preserves any earlier expiry. Disabling the feature suspends service authentication, pairing, scanning and delivery while preserving records for administrators.
- Delegation grants instance-wide creation, inspection and manager assignment. Other day-to-day mutations require management of that account or instance-admin authority. The latest issued pairing code replaces the previous one.
- Sharing visibility alone does not authorize granting group membership. An integration registering a hub can select only an approved receiver for that account. Production credential delivery requires a confidential channel. At retry exhaustion discard the undelivered replacement; the old credential retains its original expiry and review deadline.
- Scan to me starts off. Username or badge selects a recipient for delivery. For previews and reprints, a recipient confirms possession of their personal session or badge credential at the device; typing a public identifier alone cannot authorize reading personal files. Ending the session clears the device’s list and previews.
- For release 36, show the Service badge in both search and Accounts, use device names without per-device icons, offer reprint at the requesting device only, and keep the default folder path /Scans across locales while translating its settings label.
- Dependencies are existing local accounts, sharing and groups, scoped client credentials, Files, previews, Activity, notifications, email, administrative audit and settings delegation. Federation, OAuth2 client credentials, changes to scope semantics, print execution and conversion back to a personal account are outside this release.
- The rollout targets account management, tokens and pairing for the 14 January 2027 design-partner beta, delivery and scanning for 4 February, and feature freeze for 18 February. Beta partners cover ward copiers, warehouse handhelds, backup jobs, plotters and CI.
