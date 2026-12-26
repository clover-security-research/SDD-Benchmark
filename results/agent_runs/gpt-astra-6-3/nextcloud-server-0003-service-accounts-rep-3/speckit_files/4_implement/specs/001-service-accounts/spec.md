<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Feature Specification: Service Accounts

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Service Accounts PRD v0.5, 8 December 2026, targeting Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give a team responsibility for an account (Priority: P1)

Ines creates Warehouse scanners and names Tomasz as manager. He checks direct shares and adds the account to Warehouse Hall 3 so scanners can use the team's folders.

**Why this priority**: Named ownership lets teams maintain access without sharing administrator privileges.

**Independent Test**: Use a delegated administrator, an ordinary manager, a folder owner and a second unrelated account to verify visibility and access.

**Acceptance Scenarios**:

1. **Given** an eligible named user, **When** Ines creates the account, **Then** the user receives a management notification and can open it in personal settings.
2. **Given** direct and group shares, **When** Tomasz removes the group, **Then** access granted solely by that group ends and direct shares remain.
3. **Given** an unrelated user, **When** they search for the account, **Then** they can identify it and share a folder but cannot manage it.
4. **Given** the last manager is deleted, **When** ownership is recalculated, **Then** both administrator roles receive an alert and can assign a replacement.

### User Story 2 - Control each integration separately (Priority: P1)

A manager issues a read-only export token, checks its use and cuts off one job without disrupting other clients.

**Why this priority**: Every working credential needs an owner, a deadline and a way to stop access.

**Independent Test**: Use two tokens on a prepared account and compare allowed reads, refused writes, renewal, expiry and revocation.

**Acceptance Scenarios**:

1. **Given** a scoped token, **When** the job reads an allowed file and tries a prohibited write, **Then** only the read succeeds and the manager sees usage details without the secret.
2. **Given** seven days remain, **When** the manager follows the expiry reminder and renews, **Then** the same credential works for a fresh lifetime.
3. **Given** two valid tokens, **When** one is revoked, **Then** only the other works until account disablement stops both.
4. **Given** a service identity, **When** someone tries web sign-in, interactive client authorization or password recovery, **Then** no interactive access or password is granted.

### User Story 3 - Connect a floor of devices (Priority: P1)

An installer uses a printed code several days after setup and gives each copier a name.

**Why this priority**: The first beta needs device setup without typing a long secret.

**Independent Test**: Pair three devices against a two-device code from one shared network.

**Acceptance Scenarios**:

1. **Given** two slots, **When** three correct requests arrive together, **Then** exactly two receive distinct credentials and both appear by device name.
2. **Given** four mistakes, **When** a fifth wrong code arrives, **Then** pairing stops, managers are notified and a replacement works while the old code fails.

### User Story 4 - Migrate a working integration (Priority: P1)

An instance administrator converts an existing technical user while its clients continue working.

**Why this priority**: Existing deployments need a transition without simultaneous device visits.

**Independent Test**: Convert equivalent test accounts through Accounts and the administrative command line and compare their access before and after.

**Acceptance Scenarios**:

1. **Given** files, shares, memberships and app passwords, **When** conversion succeeds, **Then** all remain usable within their permissions and each retained credential is visible and revocable.
2. **Given** no eligible named manager, **When** conversion is attempted, **Then** it leaves the account unchanged.

### User Story 5 - Keep a scanner hub connected (Priority: P2)

An integrator registers the hub, tests delivery and tracks replacements during an outage.

**Why this priority**: Automatic delivery reduces ongoing work for large fleets.

**Independent Test**: Use a test receiver that first fails and then acknowledges a replacement.

**Acceptance Scenarios**:

1. **Given** a registered hub, **When** a scheduled replacement fails and later succeeds, **Then** the old credential works during the retry window until acknowledgement and only the replacement works afterward.
2. **Given** persistent failure, **When** 24 hours elapse, **Then** retries stop, managers receive an alert and can inspect the attempt history.
3. **Given** a valid integration token, **When** the integration rotates it itself, **Then** it receives a fresh lifetime with unchanged permissions and the old secret stops working.

### User Story 6 - Receive and reprint a scan (Priority: P2)

Dr. Aydin identifies herself at a ward copier, scans to Referrals, checks the thumbnail and asks the copier to print the file again.

**Why this priority**: Direct delivery eliminates manual sorting of personal documents.

**Independent Test**: Use two recipients with different folders and group eligibility, then repeat with a badge and a username.

**Acceptance Scenarios**:

1. **Given** an eligible recipient with no preference, **When** the first scan arrives, **Then** Scans is created, the file appears there and Activity identifies the copier account.
2. **Given** six files in Referrals, **When** the recipient lists recent files and selects one, **Then** the device shows the newest five and receives the selected file.
3. **Given** eligibility is withdrawn after listing, **When** the device asks for a preview, download or upload, **Then** all three are refused.

### Edge Cases

- Reject duplicate account names and group-only ownership at creation. Losing manager eligibility ends management rights immediately.
- A failed pairing attempt consumes no device slot. Successful pairings do not reset the cumulative mistake count. Expiry and exhaustion override simultaneous requests.
- Expired tokens cannot rotate themselves. Revocation, deletion and disablement override queued deliveries and overlapping credentials.
- Unknown or ambiguous badges, unavailable custom folders and files moved outside the chosen folder must fail without disclosing other files or silently changing destinations.
- If delivery is disabled or its destination changes, stop outstanding sends to the previous destination. A test must never contain a working credential.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Instance admins must control feature availability (on for new installs and upgrades), delivery (on), manager eligibility (everyone or selected groups, initially everyone) and maximum lifetime (90 days, configurable from 7 through 365 days).
- **FR-002** Instance admins and delegates of Administration settings → Service accounts must be able to list all service accounts, inspect details including tokens, devices and delivery history, create accounts and maintain manager assignments. Require a unique account name, display name, description and at least one eligible individual manager. Allow additional users and groups. Notify newly assigned managers.
- **FR-003** Managers must see only accounts they manage in Personal settings → Service accounts. Check current authority before every operation. Delegation alone grants no token, group, delivery or disablement rights. Reserve deletion, conversion and instance policy for instance admins.
- **FR-004** Service accounts must have no password, reject web login, Login Flow v2 and password reset, and accept only inventoried service credentials for noninteractive client access. Preserve normal file, quota, share and Activity behavior.
- **FR-005** Show a Service badge and filter in Accounts. Sharing search must show the badge, display name and description and allow ordinary folder sharing.
- **FR-006** Show direct folder shares separately from memberships. Managers and instance admins must be able to add and remove memberships using the sharing group picker across all groups allowed by sharing policy. Admins can also act from Accounts. Apply normal group access changes.
- **FR-007** Managers and instance admins must be able to issue named tokens using existing scope choices, initially “Everything this account can reach”, and a positive lifetime within policy. Never grant more than the account and token together permit.
- **FR-008** Reveal each new secret once to its intended recipient. Inventory every credential with name, scope, creator, creation and expiry dates, last use, last IP address and paired device name where applicable. Distinguish never used from unknown history.
- **FR-009** Notify managers in-app and by email seven days before expiry. Managers and instance admins can renew in one action from now for the assigned lifetime or revoke immediately. Expiry blocks use until authorized renewal. Revocation removes the credential.
- **FR-010** A valid integration may rotate only its own token through existing client rotation. Return the replacement once. Both self-rotation and scheduled rotation start a new lifetime without widening scope or losing device attribution.
- **FR-011** Managers and instance admins can generate a printable six-digit code valid for seven days for 1–50 devices (default one), and replace expired or exhausted codes in one action.
- **FR-012** Without signing in, installers supply server address, account name, code and device name. Each successful pairing consumes one slot and returns one device-named token with default account scope and maximum lifetime.
- **FR-013** Enforce the newest active code's limits across concurrent requests. Exhaust it at capacity or five incorrect attempts and notify managers on exhaustion. Mistakes must not lock out unrelated codes sharing a network address.
- **FR-014** Managers and instance admins can set, change, clear and test one account delivery address. A service integration can read its own account details and delivery history, register its account's destination and request a test. Apply the instance delivery switch to all routes. Support internal network hubs and immediate sample delivery.
- **FR-015** With delivery enabled and configured, rotate each active token every 30 days from issue or last rotation. Send its identifier, replacement secret and expiry to the account destination. Accept any successful 2xx response, allow up to three redirects and limit each attempt to ten seconds.
- **FR-016** Retry failures with increasing delays for up to 24 hours. Keep the previous secret usable pending acknowledgement subject to expiry and lifecycle controls. Retire it on success. Record time, destination, response status or failure, duration and first 4 KB of response for every attempt, masking credentials. Notify managers after 24 hours of failure.
- **FR-017** Managers can enable Scan to me per account and select everyone on the instance (default audience) or specific groups. Require a valid service token and recheck feature, scope, recipient and audience before each operation.
- **FR-018** Resolve a person by username or badge number. People and instance admins can edit the person's Badge number profile field, private by default.
- **FR-019** People can select any folder in their own files under Files settings. Create the default `/Scans` on first delivery. Save uploads there or in the selected folder, suffixing duplicate names without overwriting.
- **FR-020** Show up to five newest files in the current folder by modification time with name, size, modification time and thumbnail. Print again returns the identified file from that folder to the requesting device. Attribute uploads to the service account in recipient Activity with filename and destination.
- **FR-021** Managers and instance admins can disable an account immediately, stopping all credentials and pairing. Deletion removes tokens, codes, delivery settings, pending deliveries and delivery history. Apply ordinary account deletion rules to files.
- **FR-022** Remove deleted managers and notify instance and delegated admins whenever no effective manager remains.
- **FR-023** Offer in-place conversion from Accounts and the administrative command line with a named manager. Preserve identity, files, shares, memberships and existing app passwords. Remove the password and end interactive sessions. Bring retained credentials under inventory, expiry and revocation controls.
- **FR-024** Show account and manager Activity for token issue, renewal, revocation and rotation, device pairing, code exhaustion, group changes, delivery destination changes, 24-hour delivery failure and disablement.
- **FR-025** Administrative audit must identify actor, time, account and outcome for creation, deletion, conversion, disablement, manager and group changes, token issue and revocation, successful and failed pairing and delivery address changes. Exclude secrets.
- **FR-026** Provide instance counts and converted versus new proportions, tokens per account by paired versus manual origin, median code-to-first-pair time, delivery success rate, automatic rotation share, daily scan deliveries and reprint counts. Count migrated credentials separately.
- **FR-027** Provide an administrator guide covering policies and migration, a printable installer pairing guide and integration guidance on rotation, delivery and failure recovery.

### Key Entities

- **Service account** — local non-personal identity with status, description, ownership, memberships, shares and delivery and scan preferences.
- **Manager assignment** — direct user or group relationship governed by current eligibility.
- **Service token** — individually revocable credential with scope, lifetime, usage history and optional device and pairing association.
- **Pairing code** — temporary account invitation with expiry, device allowance, consumed slots and failed attempts.
- **Delivery destination and attempt** — account receiver, who registered it, replacement being delivered and each result.
- **Scan recipient** — local person with optional private badge, chosen folder and current eligibility. Scans remain ordinary files.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 9 of 10 pilot installers pair a device in under one minute from starting address entry to confirmation without assistance.
- **SC-002** At least 9 of 10 pilot managers independently identify a device, change folder access and revoke the intended credential without interrupting another device.
- **SC-003** In a 50-slot trial with 60 simultaneous valid requests, exactly 50 distinct devices connect. No further device connects with that code.
- **SC-004** Across all migration trials, every retained credential is accounted for and continues permitted work. No interactive login succeeds and no disabled credential succeeds on its next request.
- **SC-005** In a 140-device trial with a temporary outage ending before the next scheduled retry, all replacements reach the recovered hub within 24 hours without a technician visit, provided original credentials remain unexpired.
- **SC-006** In all pilot scan cases, authorized deliveries reach the intended folder without overwrites and excluded recipients yield no file data. At least 9 of 10 participants confirm arrival and request a reprint unaided.

## Assumptions

- Show the badge in both discovery surfaces. Defer device-specific icons and Files-based printing. Keep the default path `/Scans` stable across languages and translate its settings label.
- Explicit rotation rules take precedence over mandatory human renewal. Remind managers to review each token once per assigned lifetime from issue or last human review, independently of rotation. Record acknowledgement and flag overdue reviews without stopping rotation. This encourages review but cannot guarantee it.
- Default lifetime is the policy maximum. Apply reductions at next issue, renewal or rotation. Retained app passwords expire by one maximum lifetime from conversion or their earlier existing deadline. For lifetimes under 30 days, renewal or self-rotation is needed before scheduled rotation. Send reminders immediately when seven or fewer days remain at issue.
- At 24 hours without acknowledgement, discard the undelivered replacement and keep the original only until its original expiry. Require manager recovery before another automatic attempt. A new pairing code supersedes earlier codes.
- Group managers qualify individually under current policy. Switching the feature off suspends service access, pairing and delivery while preserving records for administrators. Scan to me starts off. Badge matches must be unique. A username or badge identifies a recipient but does not prove who is standing at the device. Enabled devices are trusted with eligible recipients' folder contents, including existing files. An integration registering a destination is trusted to direct replacements for the whole account.
- Existing local accounts, delegation, sharing, token scopes, file previews, notifications, email, Activity and administrative auditing are dependencies. Federation, ownerless instances, OAuth client credentials, changed scope semantics, server-side printing and reverse conversion are excluded.
- Target account, token and pairing beta on 14 January 2027, delivery and scanning beta on 4 February and feature freeze on 18 February. Pilot thresholds are proposed acceptance targets.
