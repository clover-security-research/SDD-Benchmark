<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Feature Specification: Service Accounts

**Feature Branch**: Detached checkout at `f8338cb584e`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Service Accounts PRD v0.5, 8 December 2026, targeting Nextcloud 36

Replace shared passwords with individually identifiable credentials for devices and jobs. Give each team responsibility for its integrations while keeping instance administrators in control of access and retirement.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assign ownership and folder access (Priority: P1)

A delegated administrator creates Warehouse scanners and assigns Tomasz, who connects the account to Hall 3 folders from personal settings.

**Why this priority**: Teams need an accountable owner and access to their work before connecting devices.

**Independent Test**: Use a delegated administrator, two team leads and a group with a shared folder.

**Acceptance Scenarios**:

1. **Given** an eligible lead, **When** the administrator creates the account, **Then** the lead receives a management notification and can see direct shares and groups.
2. **Given** a permitted group, **When** the lead adds then removes membership, **Then** group-only access appears then disappears and direct shares remain.
3. **Given** an unrelated lead, **When** they search for the account, **Then** they can share a folder with it but cannot manage it.

### User Story 2 - Control a job's credentials (Priority: P1)

A manager issues a read-only backup token and can identify and stop that job independently.

**Why this priority**: A single compromised credential must be removable without interrupting other jobs.

**Independent Test**: Give two jobs separate tokens and exercise reading, writing, renewal and revocation.

**Acceptance Scenarios**:

1. **Given** a read-only token, **When** the job reads and attempts to change a shared file, **Then** only reading succeeds and the manager can see usage without retrieving the secret.
2. **Given** an expiry warning, **When** the manager renews, **Then** a full lifetime starts immediately. **When** the manager revokes, **Then** the next request fails while the second job continues.
3. **Given** a working token, **When** anyone attempts interactive login, device login approval or password recovery as the service account, **Then** all three fail.

### User Story 3 - Pair a floor of devices (Priority: P1)

An installer uses a printed code days after setup without handling a long-lived password.

**Why this priority**: Pairing makes individual device credentials practical for the first beta.

**Independent Test**: Connect three named devices concurrently with a two-device code from one site.

**Acceptance Scenarios**:

1. **Given** the server address, account name and valid code, **When** three devices compete for two places, **Then** exactly two receive distinct listed credentials and the third receives none.
2. **Given** four incorrect attempts, **When** a fifth fails, **Then** managers receive an alert and only a replacement code can pair another device.

### User Story 4 - Migrate and retire an integration (Priority: P1)

An instance administrator converts a scanner account without visiting each copier and can later retire the fleet.

**Why this priority**: Existing installations need continuity and an immediate stop control.

**Independent Test**: Convert a test account with files, shares, groups and two app passwords through each supported entry point on separate fixtures.

**Acceptance Scenarios**:

1. **Given** a valid manager, **When** conversion completes, **Then** files and access remain intact, both devices still work, both credentials are listed and the old password fails.
2. **Given** the last manager leaves, **When** their account is deleted, **Then** both administrator roles receive notice and can appoint a replacement.
3. **Given** a paired fleet, **When** a manager disables the account, **Then** all devices immediately lose access. **When** an instance administrator deletes it, **Then** its credentials, codes and delivery history disappear.

### User Story 5 - Rotate credentials at a hub (Priority: P2)

An integrator registers a scanner hub, tests delivery and monitors scheduled replacements.

**Why this priority**: Automated replacement reduces fleet maintenance after initial setup.

**Independent Test**: Use a hub that first fails, then accepts delivery, and a second run with a day-long outage.

**Acceptance Scenarios**:

1. **Given** a due token, **When** delivery fails temporarily, **Then** the old credential continues within its validity period and retries are visible. **When** the hub accepts, **Then** only the replacement works.
2. **Given** continued failure for 24 hours, **When** retries end, **Then** managers receive a failure notice and can inspect the attempts.
3. **Given** a job rotating its own token, **When** rotation succeeds, **Then** the job receives a fresh lifetime with unchanged scope and the prior secret stops working.

### User Story 6 - Receive and reprint a scan (Priority: P2)

A doctor identifies herself at a ward copier, scans into Referrals and confirms arrival from a thumbnail.

**Why this priority**: Direct delivery removes manual sorting and gives the recipient immediate confirmation.

**Independent Test**: Use two recipients, one restricted group and a folder containing six files.

**Acceptance Scenarios**:

1. **Given** an eligible doctor, **When** she uses her username or badge, **Then** the scan appears in her chosen folder, the copier shows the latest five files and Print again returns the chosen file.
2. **Given** an excluded person or a file outside the selected folder, **When** the copier requests access, **Then** no unauthorized content or metadata is returned.
3. **Given** no folder preference, **When** the first scan arrives, **Then** the person sees it in the newly created Scans folder with the copier credited in Activity.

### Edge Cases

- Reject duplicate account names, missing individual managers and ineligible assignments without partial creation or conversion.
- Count concurrent failures and successes against the same code limits. Expiry, exhaustion and replacement are final even if requests overlap.
- A revoked, expired or disabled credential cannot regain access through delayed delivery, renewal by a device or a queued rotation.
- Reject unknown or ambiguous badge matches. If a chosen folder disappears, is unwritable or lacks space, report failure without redirecting the document elsewhere.
- Recheck recipient, folder and file permissions for previews and reprints after a move, group change or settings change. An empty restricted audience grants nobody access.

## Requirements *(mandatory)*

### Functional Requirements

#### Ownership and access

- **FR-01** Instance administrators control enablement and delivery independently, both on for new installations and upgrades. They set the maximum lifetime to 7–365 days inclusive (default 90) and manager eligibility to everyone or selected groups (default everyone). Reject invalid settings.
- **FR-02** Instance administrators and delegates of the Service accounts settings section can list and inspect all service accounts, create them with unique account name, display name, description and managers, and update assignments. Require at least one named eligible person alongside any manager groups. Notify newly assigned managers of the account by name.
- **FR-03** Give eligible direct managers and current eligible members of manager groups control only over assigned accounts in Personal settings. Instance administrators have the same controls for all accounts. Delegation alone grants no operational, conversion, deletion or instance policy privileges. Enforce permissions before every action.
- **FR-04** Remove deleted managers and withdraw rights when eligibility or membership ends. Notify both administrator roles when no effective manager remains. Keep the account visible for reassignment.
- **FR-05** Mark service accounts with a Service badge and filter in Accounts. Show badge, display name and description in sharing search. Support ordinary sharing, quotas, files and Activity. Show managers direct folder shares and memberships separately.
- **FR-06** Managers can add and remove memberships through the sharing group picker across groups allowed for sharing, subject to membership controls. Administrators can also manage memberships from Accounts. Management alone cannot confer privileged roles or override group restrictions.

#### Credentials and migration

- **FR-07** Service accounts have no password. Refuse web sign-in, Login Flow v2, password setting and reset. Only inventoried service tokens may authenticate existing file and integration clients.
- **FR-08** Managers and instance administrators can issue named tokens using existing scopes, defaulting to Everything this account can reach. Require positive lifetimes within policy. Enforce both current account access and token scope.
- **FR-09** Reveal each secret once to its intended recipient. List every credential with name, scope, creator, creation and expiry times, last use, last IP address and paired device name where applicable. Distinguish never used from unknown historical values.
- **FR-10** Notify managers in the application and by email seven days before expiry with token name, deadline and one-click renewal. Warn immediately for shorter remaining periods. Renewal resets expiry from now by the permitted lifetime. Revocation immediately deletes the credential and invalidates all its versions.
- **FR-11** Integrations can rotate only their own active token through the existing client rotation facility. Return the replacement once, retain identity and scope, and start a new lifetime. Require manager review at least once per lifetime independently of rotation. Show the review deadline, warn as for expiry and suspend use if overdue until human renewal.
- **FR-12** Instance administrators can convert an existing account in place from Accounts or the administrative command line with a manager. Preserve identity, files, shares, memberships and working app passwords. Inventory those credentials with their existing restrictions and bounded expiry. Remove the password and end interactive sessions.
- **FR-13** Managers and instance administrators can disable an account immediately, blocking every token, pairing and pending delivery. Only instance administrators can delete it. Delete tokens, pairing codes, pending deliveries and delivery logs and apply ordinary account deletion rules to files.

#### Pairing

- **FR-14** Managers and instance administrators can produce a printable six-digit code valid for seven days for 1–50 devices, default one. Offer one-click replacement for expired or exhausted codes. Only the newest active code for that account works.
- **FR-15** Accept server address, account name, code and device name without prior device sign-in. Each successful pairing consumes one place and returns a distinct device-named token with default account scope and maximum lifetime. Record the pairing origin.
- **FR-16** Exhaust the code at capacity or on the fifth incorrect attempt and notify managers on exhaustion. Enforce both limits under parallel use without blocking unrelated devices sharing a network address.

#### Delivery

- **FR-17** Managers, instance administrators and integrations using their own authorized token can inspect their account, set its single delivery destination, send an immediate sample without a real credential and read delivery history. Integrations cannot access another account. Identify who changed the destination.
- **FR-18** Support approved internal hubs and up to three permitted gateway redirects, with a ten-second attempt timeout. When delivery is enabled and configured, rotate every active token every 30 days from issue or last rotation. Send its identifier, replacement secret and new expiry to the registered destination.
- **FR-19** Treat any 2xx response as acceptance. Retry failures at increasing intervals for 24 hours. Keep the previous secret valid until acceptance subject to expiry, review and revocation. On acceptance retire it immediately. On final failure alert managers and discard the unaccepted replacement.
- **FR-20** Record every attempt with time, destination, response status or connection failure, duration and first 4 KB of response with secrets redacted. Prevent further sends to removed destinations or when delivery is switched off.

#### Scan to me

- **FR-21** Managers and instance administrators can enable Scan to me per account for everyone on the instance by default or selected groups. Require an active authorized service token and enforce the audience for every operation.
- **FR-22** Resolve a single local person by username or badge number. People and administrators can edit the person's Badge number profile field, private by default.
- **FR-23** Let each person choose any folder in their own files in Files settings. Create the default `/Scans` on first delivery. Preserve existing files by suffixing colliding names and confirm successful uploads.
- **FR-24** Show the five most recently modified files in that folder, newest first, or all if fewer, with name, size, modification time and thumbnail. Print again returns the selected file from that folder to the requesting device. Attribute deliveries to the service account in the recipient's Activity with file and destination.

#### Accountability and rollout

- **FR-25** Record issuance, renewal, revocation, rotation, pairing, code exhaustion, membership changes, destination changes, 24-hour delivery failures and disablement in account and manager Activity.
- **FR-26** Administrative audit records must identify actor, time, affected account and outcome for creation, conversion, deletion, disablement, manager and membership changes, issuance, revocation, successful and failed pairing and destination changes. Exclude secrets and pairing codes.
- **FR-27** Provide instance-level counts and proportions for new versus converted accounts, tokens per account by origin, paired share, median code creation to first pairing time, delivery success rate, automatic rotation share, daily scan deliveries and reprints.
- **FR-28** Provide an administrator manual covering policy, migration and retirement, a printable installer pairing guide and an integrator guide covering rotation, delivery and failure recovery.

### Key Entities

- **Service account** — Local non-personal identity with status, description, ownership, ordinary access, delivery and scan settings.
- **Manager assignment** — Relationship to a person or group subject to current eligibility.
- **Service token** — Individually revocable credential with origin, scope, lifetime, review deadline, usage and optional device association.
- **Pairing code** — Account-specific invitation with expiry, capacity, successful pairings and failure count.
- **Delivery** — Replacement for one token, its destination, acceptance state and attempt history.
- **Scan recipient** — Local person with optional badge and preferred folder. Delivered documents remain ordinary files.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 pilot managers can identify a device, grant permitted folder access and revoke its credential without administrator help.
- **SC-02** At least 95% of installers connect a prepared device in under one minute from starting entry. In a simultaneous 50-device trial, all 50 receive unique credentials and no extra device succeeds.
- **SC-03** In conversion trials, 100% of previously valid app passwords remain usable and visible immediately after conversion. No interactive sign-in succeeds.
- **SC-04** In every lifecycle trial, the first request after revocation, disablement or a missed review is denied. Revoking one token leaves every unrelated valid token working.
- **SC-05** In a 140-device trial with a reachable hub, all replacements arrive within 24 hours of becoming due without manual intervention or loss of access.
- **SC-06** At least 9 of 10 pilot recipients confirm delivery and reprint unaided. Across 100 test scans, every successful delivery reaches the intended folder without overwriting a file.

## Assumptions

- The explicit rotation rules reset credential expiry. To preserve the separate human oversight goal, issuance or conversion starts a review period equal to the token lifetime. Only a manager or instance administrator renewing it resets that period. Rotation alone cannot postpone review.
- Unspecified lifetimes use the current maximum. Conversion caps remaining validity at that maximum without extending earlier deadlines. Policy reductions apply on subsequent issue, renewal or rotation. Expired tokens cannot authenticate or rotate themselves.
- Feature disablement suspends service operations and authentication while preserving records for administrators. Delivery disablement leaves otherwise valid credentials usable. Failed delivery never extends the old expiry.
- Existing sharing, membership authority, token scopes, notifications, Activity, audit and outbound destination policies remain dependencies. Internal destinations require instance approval. Devices are trusted to identify the person at the keypad. A username or badge alone does not establish identity outside that device workflow.
- For release 36 the badge appears in both lists, device names suffice without custom icons, reprinting starts only on the copier, and the default folder path stays `/Scans` in every language. Interface labels remain translatable.
- Scope excludes federation, ownerless external accounts, OAuth client credentials, changes to scope semantics, printing itself and reverse conversion.
- P1 targets the 14 January 2027 beta, P2 the 4 February expansion and both the 18 February freeze. Pilot thresholds are proposed acceptance targets. Pairing telemetry includes installer scheduling delays, unlike the timed setup trial.
