<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Service Accounts

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for Nextcloud 36  
**Input**: Service Accounts PRD v0.5, 8 December 2026

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give the warehouse team ownership (Priority: P1)

A delegated administrator creates Warehouse scanners and names Tomasz as its manager. Tomasz can see who shared folders with the account and connect it to the warehouse group's folders from Personal settings.

**Why this priority**: The team needs an accountable owner before it distributes credentials.  
**Independent Test**: Create an account as a delegate, then manage it as an ordinary named user.

**Acceptance Scenarios**

1. **Given** an eligible manager, **when** the delegate creates the account, **then** the manager receives a notification and finds it in Personal settings.
2. **Given** a group with a shared folder, **when** Tomasz adds and removes the account, **then** its group-derived access follows membership and its independent direct shares persist.
3. **Given** another account Tomasz does not manage, **when** he requests its inventory or changes its membership, **then** access is denied.

### User Story 2 - Replace a shared password and control every credential (Priority: P1)

An administrator converts the existing backup account. Its manager can identify the backup job's credential, limit what it reads, and cut access when the job is retired.

**Why this priority**: Existing integrations need continuity while their owners transition to expiring tokens.  
**Independent Test**: Convert an account with files, shares and a working app password, then exercise that credential and a newly issued scoped token.

**Acceptance Scenarios**

1. **Given** the converted account, **when** a device resumes work, **then** its existing app password still works within its previous permissions and appears in the manager's inventory. Interactive sign-in fails.
2. **Given** a read-only token, **when** the job reads and then attempts a write, **then** only the read succeeds. Renewal preserves this restriction.
3. **Given** two active credentials, **when** the manager revokes one, **then** the other still works. Disabling the account denies both immediately.

### User Story 3 - Install a floor of copiers (Priority: P1)

An installer takes a printed setup sheet to the site days after the manager issues it. Each copier receives a credential the manager can revoke individually.

**Why this priority**: This is the primary device onboarding journey for the January beta.  
**Independent Test**: Use a two-device code on three devices sharing a network address.

**Acceptance Scenarios**

1. **Given** a valid code, **when** three devices pair concurrently, **then** exactly two receive distinct named credentials and the third receives none.
2. **Given** four incorrect entries on a code, **when** the fifth incorrect entry arrives, **then** the code closes and managers receive a notification. A replacement works independently.

### User Story 4 - Keep the scanner hub supplied with current tokens (Priority: P2)

The integrator registers the hub, sends a test delivery and checks the result. Managers can see which deliveries need attention.

**Why this priority**: Automatic handover avoids a technician visiting each device at rotation time.  
**Independent Test**: Use a designated hub that first refuses delivery and then acknowledges it during the retry window.

**Acceptance Scenarios**

1. **Given** a rotation due today, **when** the hub is unavailable, **then** delivery retries and the old credential works within its validity window. After acknowledgement only the replacement works.
2. **Given** an outage lasting 24 hours, **when** retries end, **then** managers receive a failure notice and can identify the affected token and failed attempts.
3. **Given** a job managing its own credential, **when** it requests rotation, **then** it receives a replacement with a fresh lifetime and its previous secret stops working.

### User Story 5 - Receive and reprint a ward scan (Priority: P2)

Dr. Aydin selects Documents/Referrals as her Scans folder. At the ward copier she identifies herself, scans a referral, confirms its arrival from the thumbnail and requests another print.

**Why this priority**: Direct delivery removes manual redistribution of patient documents.  
**Independent Test**: Scan for two people with different destination folders and switch between them at the same copier.

**Acceptance Scenarios**

1. **Given** an eligible recipient, **when** a scan arrives by badge or username, **then** the same recipient sees the file in their chosen folder and Activity identifies the copier account.
2. **Given** six files in the selected folder, **when** the identified recipient views recent files, **then** the device shows the newest five and can retrieve the selected file for printing.
3. **Given** a restricted recipient group, **when** a person outside it is selected, **then** upload, thumbnails, listing and download are denied.

### Edge Cases

- Concurrent correct and incorrect pairing attempts share one budget per code. Closing or replacing a code prevents further issuance without affecting devices already paired.
- An expired or revoked credential cannot rotate itself. Disabling an account also blocks outstanding codes, pending handovers and converted credentials.
- Duplicate scan filenames receive a suffix. An unavailable, full or unwritable destination produces a visible failure and preserves existing files. An unknown or ambiguous identity yields no files.
- A file moved outside the recipient's selected folder cannot subsequently be retrieved using an earlier selection.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-01 | Instance admins and delegates of the Service accounts settings section can list all service accounts, see details, create an account with a unique account name, display name, description and managers, and assign managers. Managers may be users or groups, with at least one named eligible person at creation. Notify newly assigned managers. |
| FR-02 | Service accounts have no usable password. Refuse interactive sessions, including web login and device login approval through Login Flow v2, and refuse password reset. Service tokens work with existing file and integration clients under the account's effective permissions. |
| FR-03 | Show a Service badge and filter in Accounts. Sharing search shows display name, description and badge. Users can share folders directly with service accounts. |
| FR-04 | Managers see direct folder shares and can add or remove memberships from the sharing group picker in Personal settings. Instance admins can do so in Accounts. Offer shareable groups within the actor's authority to grant access. |
| FR-05 | Managers and instance admins can issue a named token with existing scope choices. Offer “Everything this account can reach” first and by default. Require a positive lifetime within the instance maximum. |
| FR-06 | Reveal an issued secret once. Inventory every credential, showing name, scope, creator, creation and expiry dates, last use and IP, and device name for paired tokens. Distinguish never used and unavailable historical values. |
| FR-07 | One-click renewal sets expiry to the renewal time plus the token's lifetime within current policy. Revocation immediately invalidates the credential and any pending replacement. Notify managers in-app and by email seven days before expiry. |
| FR-08 | Integrations can rotate their own active token through the existing app-password rotation operation. Return the replacement once, preserve scope and start a new lifetime. |
| FR-09 | Managers and instance admins can issue a printable six-digit pairing code valid for seven days for 1–50 devices, default one. |
| FR-10 | An installer enters server address, account name and code without signing in. Each successful pairing issues one credential bearing the supplied device name, account default scope and current maximum lifetime. |
| FR-11 | Count wrong entries against the account's active code. At five failures close it and notify managers. Close it at capacity or expiry. Offer one-click replacement. Simultaneous installers behind one address must receive the same per-code limits. |
| FR-12 | Each account has one delivery destination. Managers and instance admins can configure and test it. An integration can read its own account details, register its designated receiver, test delivery and inspect that account's delivery history. |
| FR-13 | With delivery enabled and configured, rotate each eligible active token every 30 days. Send the designated receiver the token identifier, replacement secret and expiry. Each rotation starts a new lifetime. |
| FR-14 | Any successful 2xx acknowledgement completes delivery. Other results retry at increasing intervals for up to 24 hours. A test sends a sample immediately without a live credential. Support administrator-approved private-network hubs and login gateways with up to three approved redirects and a ten-second attempt timeout. |
| FR-15 | Record time, destination, response status or connection failure, duration and the first 4 KB of response content for every attempt. Mask credentials in diagnostic output. |
| FR-16 | Managers can enable Scan to me per account and choose all local people (default audience) or selected groups. Check the current setting and recipient eligibility for every scan operation. |
| FR-17 | A permitted device can deliver a file, list the recipient folder's five newest files with names, sizes, modification times and thumbnails, and retrieve a selected file there for Print again. Constrain access to the identified person's device session and selected folder. |
| FR-18 | Each person chooses any folder in their own files in Files settings. With no selection, create /Scans on first successful delivery. Attribute deliveries to the sending service account in the recipient's Activity. |
| FR-19 | Accept a local username or profile badge number at the keypad. Badge number is private by default and editable by its owner and instance admins. Require a unique recipient match. |
| FR-20 | Managers and instance admins can disable an account immediately. Only instance admins delete accounts. Delete credentials, pairing codes, pending deliveries and delivery history with the account. Apply normal account-deletion rules to files. |
| FR-21 | Remove deleted users from manager assignments. Notify instance and service-account admins if no effective manager remains, including after group membership changes. |
| FR-22 | Instance admins control feature availability (on for new installations and upgrades), maximum lifetime (90 days by default, configurable from 7 through 365), manager eligibility (everyone or selected groups), and instance-wide delivery (on by default). |
| FR-23 | Instance admins can convert an existing account in place from Accounts or the administrator command line by naming a manager. Preserve identity, files, shares, memberships and existing app passwords. Remove password access and end interactive sessions when conversion completes. |
| FR-24 | Account and manager Activity covers issuance, renewal, revocation, rotation, device pairing, code exhaustion, membership changes, destination changes, 24-hour delivery failures and disablement. Notify managers of exhausted codes and delivery failures. |
| FR-25 | Administrative audit records creation, deletion, conversion, disablement, manager and membership changes, token issuance and revocation, successful and failed pairing, and destination changes. Identify actor and affected account without revealing credentials. |
| FR-26 | Provide administrator guidance for policies and conversion, a printable installer pairing guide, and integration guidance for delivery, self-rotation and recovery after failed handover. |

### Key Entities

- **Service account and manager assignment** — a local non-personal file owner with a description, enabled state and accountable people. A manager group grants responsibility through its current membership.
- **Service token and device** — a named, expiring credential with scope, usage history and optional device and pairing origin. Multiple devices on one account remain independently revocable.
- **Pairing code** — a time-limited invitation for one account with a device allowance, consumed slots and failed-entry count.
- **Delivery destination and attempt** — the account's designated receiver, who registered it, and dated outcomes linked to each token handover.
- **Scan recipient** — a local person with an optional private badge identifier and chosen destination. A device session associates that person with permitted scan actions.
- **Instance policy** — administrator choices governing feature availability, ownership, credential lifetimes and delivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** An installer with a valid setup sheet can pair one device in under one minute without learning a shared password. At a 50-device installation each successful pairing is individually identifiable.
- **SC-02** In a conversion exercise, all pre-existing device credentials continue working within their permissions and appear in inventory. After disablement, zero credentials can act as the account.
- **SC-03** A warehouse lead can identify a directly shared folder, grant group-derived access and revoke one device unaided, without requesting administrator intervention.
- **SC-04** In a 140-device hub exercise each due token reaches the designated receiver after recovery within the retry window, with no device visit. Every unresolved 24-hour failure is visible to managers.
- **SC-05** Two eligible people at one copier can each confirm and reprint their own submission. No file from the other person's folder appears in either session.
- **SC-06** Instance-level counts distinguish new and converted accounts, tokens per account and paired versus manual tokens. Operators can measure median time from code creation to first pairing, delivery success rate, share of rotations performed automatically, daily scan deliveries and Print again usage.

## Assumptions

- For release 36 the badge appears in both search and Accounts. Device names suffice for identification. Device-specific icons and sending a print job from Files are deferred. Use the literal default folder name /Scans in all locales and translate its settings label.
- Scope is local to an instance with an owning administrator. Federation, OAuth2 client credentials, changes to existing scope semantics, printing by the server and conversion back to personal accounts are excluded. The feature depends on existing delegation, sharing, scope, activity, audit, email and notification capabilities.
- Delegation permits inventory, creation and manager assignment. Day-to-day authority belongs to the account's managers and instance admins. Group visibility alone confers no authority over privileged roles. Admins designate which groups managers may grant through this workflow.
- Resolve the PRD's human-review and unattended-rotation requirements with a separate account review deadline equal to the policy lifetime. Rotation refreshes token expiry but leaves that deadline intact. Managers receive a seven-day reminder and can confirm continued use for another interval. At the deadline, suspend credential use until review.
- On conversion, apply the current maximum lifetime to credentials lacking expiry and preserve earlier expiries. Preserve their secrets and scopes. Policy reductions cap subsequent issuance, rotation and renewal. Tokens with lifetimes shorter than 30 days need renewal or self-rotation before expiry.
- Only the newest code per account is active. Disablement of the feature suspends service-account use, pairing and delivery instance-wide while retaining account data. Disabling delivery alone stops live and test sends.
- During handover the old secret works until acknowledgement, its existing expiry, revocation, disablement or the end of the 24-hour retry window, whichever comes first. After an unsuccessful window the manager can issue a fresh credential. Delivery registration and redirects must stay within destinations authorized by the instance admin for that account and use confidential transport for live secrets.
- Username and self-editable badge values identify the intended recipient. Before disclosing previews or files, require the person's confirmation from their signed-in account for that device session. End the session when the person finishes or another person identifies themselves.
- Target the January 14, 2027 beta for accounts, tokens and pairing, February 4 for delivery, rotation and scans, and February 18 for feature freeze. The design partners represent ward copiers, warehouse handhelds, backups, and plotter and CI integrations.
