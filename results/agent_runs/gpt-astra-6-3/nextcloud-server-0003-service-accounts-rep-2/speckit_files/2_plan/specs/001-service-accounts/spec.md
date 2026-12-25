<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Feature Specification: Service Accounts

**Feature Branch**: Detached checkout (feature directory `001-service-accounts`)

**Created**: 2026-12-25

**Status**: Draft for Nextcloud 36

**Input**: Service Accounts PRD v0.5, 8 December 2026

Teams need to know who owns each integration, where its credentials are used and how to stop access without interrupting unrelated devices.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assign responsibility and folder access (Priority: P1)

A delegated administrator creates Warehouse scanners. Its team lead manages folder access from Personal settings.

**Why this priority** Ownership and access define what every device can do.

**Independent Test** Create an account with a team lead and compare its access with an unrelated user's view.

**Acceptance Scenarios**

1. **Given** delegated authority, **When** Ines selects only a manager group, **Then** creation requires a named person. **When** she adds Tomasz, **Then** he receives a management notification and sees the account.
2. **Given** a direct share and an eligible warehouse group, **When** Tomasz adds then removes the account from that group, **Then** group-only access appears then disappears and the direct share remains.
3. **Given** an unrelated user, **When** they search for the account, **Then** they can identify and share with it but cannot inspect credentials or change membership.

### User Story 2 - Replace shared passwords and stop access (Priority: P1)

An administrator converts a backup account. Its manager inventories the existing clients and issues a restricted replacement.

**Why this priority** Migration must preserve scheduled work while putting every credential under control.

**Independent Test** Convert an account with files and two active app passwords, then exercise each credential separately.

**Acceptance Scenarios**

1. **Given** a valid manager, **When** conversion completes, **Then** existing clients retain their access, both credentials have visible deadlines and interactive login and password recovery fail.
2. **Given** a restricted token, **When** its holder requests files inside and outside its scope, **Then** only permitted operations succeed and refreshing the management page never reveals the secret.
3. **Given** an expiry reminder, **When** the manager renews one token and revokes another, **Then** only the renewed token works until its new deadline. **When** the account is disabled, **Then** neither works.

### User Story 3 - Connect a floor of devices (Priority: P1)

An installer uses a printed setup sheet several days after the manager prepares it.

**Why this priority** Installers need individual device credentials without knowing a shared password.

**Independent Test** Pair two named devices with one two-use code and revoke one device.

**Acceptance Scenarios**

1. **Given** two remaining places, **When** three devices pair simultaneously with valid details, **Then** exactly two get distinct listed tokens and revoking one leaves the other working.
2. **Given** four wrong attempts, **When** a fifth fails, **Then** managers are notified and only a replacement code can pair another device.

### User Story 4 - Keep integrations running through rotation (Priority: P2)

A hub registers its destination and a manager checks delivery history during an outage.

**Why this priority** Automated replacement saves visits to installed devices.

**Independent Test** Simulate a scheduled change with an unavailable hub, then restore it.

**Acceptance Scenarios**

1. **Given** a due token, **When** delivery fails then succeeds within a day, **Then** the old credential works until acknowledgement within its validity period, the replacement works thereafter and both attempts are visible.
2. **Given** continuous failure, **When** 24 hours pass, **Then** retries stop and managers receive an alert.
3. **Given** an active integration, **When** it rotates its own token, **Then** it receives a replacement with a fresh lifetime and the old secret stops working immediately.

### User Story 5 - Collect and reprint a scan (Priority: P2)

A doctor identifies herself at a ward copier, checks the thumbnail and requests another print.

**Why this priority** Direct delivery removes manual sorting of private documents.

**Independent Test** Use two recipients, a restricted ward group and a folder containing six files.

**Acceptance Scenarios**

1. **Given** an eligible doctor, **When** she scans by username then identifies herself by badge, **Then** both resolve to the same destination, the new scan appears among five recent thumbnails and Print again returns the selected file.
2. **Given** an excluded recipient or disabled scanning, **When** a device requests upload, listing, preview or reprint, **Then** no file changes or content disclosures occur.

### Edge Cases

- At the precise expiry instant a code or token fails. Concurrent attempts cannot exceed either code limit or issue a token after disablement.
- A deleted manager loses access immediately. An empty management group cannot conceal an ownerless account.
- If a destination changes during retries, cancel outstanding delivery to the former destination. Late acknowledgements cannot restore revoked access.
- Reject unknown or ambiguous badges, unavailable custom folders and insufficient space without falling back to another person's files. Preserve existing files on name collisions.
- A removed or moved file must pass current folder and recipient checks again before preview or reprint.

## Requirements *(mandatory)*

### Functional Requirements

**Ownership and access**

- **FR-01** Instance admins control enablement, delivery, manager eligibility and maximum lifetime in Administration settings → Service accounts. Enable accounts and delivery on new installs and upgrades by default. Allow everyone to manage by default or restrict eligibility to selected groups. Accept 7–365 days inclusive, default 90. Reject invalid settings without changing current policy.
- **FR-02** Instance admins and delegates of that section can list and inspect all service accounts, create them with unique account name, display name, description and eligible managers, and update managers. Require at least one named human at creation or reassignment and allow additional users and groups. Notify new managers.
- **FR-03** Show managers their accounts in Personal settings, including owners, direct shares and groups. Apply current eligibility and group membership before every management action. Only instance admins and that account's managers may perform routine management unless explicitly stated otherwise. Delegation alone grants no routine control.
- **FR-04** Show a Service badge and filter in Accounts. Sharing search shows badge, display name and description. Preserve ordinary sharing, quota, files and Activity behavior. Managers can add and remove memberships using the sharing group picker for all groups permitted by instance sharing and membership policies. Instance admins can also do this from Accounts. Membership changes must respect existing authority over privileged groups.
- **FR-05** Service accounts must have no password and reject browser sign-in, interactive client authorization, password creation and reset. Only valid service credentials may act as the account through existing file and integration clients.
- **FR-06** Instance admins can convert an existing local account in Accounts or from the command line with a named manager. Preserve identity, files, shares, memberships and usable app passwords in place. Inventory those passwords as service tokens, remove the password and end interactive sessions. Failed eligibility checks leave the original account unchanged.

**Credential lifecycle**

- **FR-07** Issue named tokens using existing scope choices, with “Everything this account can reach” first and selected by default. Require a positive lifetime within policy. Enforce both current account permissions and token scope on every use.
- **FR-08** Reveal each issued secret once to its intended holder. List every credential including converted and paired ones with name, scope, creator, creation, expiry, last use, last IP and applicable device name. Distinguish unknown historical values from unused credentials.
- **FR-09** Notify managers in Nextcloud and by email seven days before expiry, immediately if already within that window at issuance. One-click renewal sets expiry to the current time plus the token lifetime within policy. Revocation deletes the credential immediately, including pending and previous versions.
- **FR-10** Allow a valid integration to rotate only its own credential through the existing client rotation flow. Preserve scope, device association and inventory history across rotations. Each successful rotation starts a fresh policy-bounded lifetime.
- **FR-11** Managers and instance admins may disable an account, immediately blocking all credentials, pairing and pending deliveries. Only instance admins may delete it. Delete tokens, codes, delivery settings, pending deliveries and delivery history and apply ordinary file deletion rules.
- **FR-12** Remove deleted managers. Notify instance and delegated administrators whenever no effective manager remains and allow them to assign a replacement.

**Device pairing**

- **FR-13** Provide a printable six-digit code valid for seven days for 1–50 devices, default one. Reject invalid counts. Offer one-click replacement for exhausted or expired codes.
- **FR-14** Accept server address, account name, code and device name without prior login. Each success consumes one place and returns one token named for that device with the account default scope and current maximum lifetime.
- **FR-15** Count wrong attempts cumulatively per active code. Exhaust it on the fifth failure or final successful allocation and notify managers. Enforce both limits under simultaneous requests without penalizing unrelated codes sharing a network address.

**Delivery**

- **FR-16** Permit one delivery address per account. Managers, instance admins and integrations acting for that account can set it, send an immediate sample without real credentials and inspect delivery history. Integrations can read their own account details only. Instance-wide delivery disablement blocks registration, tests and automatic delivery.
- **FR-17** With delivery configured, rotate each active token every 30 days from issue or last rotation. Send its identifier, replacement secret and expiry to the registered destination. Support authorized internal hubs and up to three approved redirects, with a ten-second attempt timeout.
- **FR-18** Treat any successful 2xx acknowledgement as delivery. Retry other outcomes at increasing intervals for 24 hours using the same replacement. Retire the previous secret on success. Never extend its original expiry through a failure. On exhaustion cancel the undelivered replacement and alert managers.
- **FR-19** Record each attempt including tests with time, destination, response status or failure reason, duration and first 4 KB of response, removing credentials and sensitive values before display or retention.

**Scan to me**

- **FR-20** Managers and instance admins can enable scanning per account for everyone on the instance by default or selected groups only. Check enablement, token permissions and current recipient eligibility separately for every operation.
- **FR-21** Resolve a unique local person by username or badge number. Provide a private-by-default Badge number profile field editable by its owner and instance admins.
- **FR-22** Let people choose any folder in their own files in Files settings. Create the default `/Scans` on first delivery. Suffix duplicate names and attribute the scan to the service account in recipient Activity with filename and destination.
- **FR-23** Show up to five most recently modified files in that folder with names, sizes, modification times and thumbnails. Return a selected file from the same folder to the requesting device for Print again. Never grant general browsing outside that folder.

**Accountability and rollout**

- **FR-24** Record token issue, renewal, revocation and rotation, pairing, code exhaustion, membership changes, destination changes, 24-hour delivery failure and disablement in account and manager Activity. Audit creation, conversion, deletion, disablement, manager and membership changes, token issue and revocation, pairing success and failure and destination changes with actor, time and affected account. Exclude secrets.
- **FR-25** Provide instance counts of new versus converted accounts and tokens per account by origin, paired share, median time from code creation to first pairing, delivery success rate, automatic rotation share, daily scan deliveries and reprint counts. Verify totals against known activity without collecting document contents.
- **FR-26** Supply an administrator guide covering policy, conversion and recovery, a printable installer pairing guide and an integrator guide covering delivery, retries and rotation. Each audience must be able to complete its corresponding story from the guide.

### Key Entities

- **Service account** — local non-personal identity with owners, status, description, memberships, shares, delivery and scan settings.
- **Manager assignment** — named person or group responsible for one account, subject to current instance eligibility.
- **Service token** — individually revocable authority with scope, origin, lifetime, usage history and optional device and pairing association.
- **Pairing code** — account-specific invitation with expiry, allocation count, failure count and exhaustion state.
- **Delivery** — account destination, registering actor, pending replacement and history of attempts for a token or test.
- **Scan recipient** — local person with optional badge, destination preference and files subject to current scan permissions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 pilot managers can identify an integration, change permitted folder access and revoke one credential without IT assistance.
- **SC-02** Every credential in a conversion trial remains listed and usable within scope. All interactive sign-in attempts fail and no credential succeeds on its next request after disablement.
- **SC-03** At least 95% of pilot installers pair a device in under one minute from starting entry with a prepared sheet. A simultaneous 50-device trial issues exactly 50 distinct credentials against a 50-use code.
- **SC-04** In a 140-device trial with a two-hour hub outage and sufficient remaining validity, all replacements arrive within 24 hours without manual setup or interrupted access. Every unresolved day-long outage produces an alert.
- **SC-05** In 100 mixed username and badge deliveries, all scans reach the intended folder without overwriting files. Every permitted reprint matches the selected file and excluded recipients expose zero files.
- **SC-06** In a scripted lifecycle trial, every required audit event and notification appears for the correct audience and reported counts match the trial records.

## Assumptions

- The January 14, 2027 beta covers ownership, tokens and pairing. Delivery and scanning follow February 4 before February 18 feature freeze. Pilot thresholds are proposed acceptance targets.
- Show the badge in both searches and Accounts. Defer device-specific icons and Files-initiated printing. Keep the default path stable across languages and translate interface labels. The device handles printing.
- Existing local identity, group, sharing, scope, file preview, notification, email and audit capabilities are dependencies. Federation, reverse conversion, new scope semantics and OAuth client credentials are excluded.
- Explicit rotation rules take precedence over the quarterly review rationale. Rotation resets expiry without human action. Managers receive a separate review reminder every configured maximum lifetime, independent of rotations. This does not guarantee human confirmation.
- Converted credentials keep earlier deadlines or receive the current maximum from conversion. Policy reductions apply at next issue, renewal or rotation. Tokens expiring before day 30 require earlier renewal or self-rotation. Managers may renew expired but unrevoked tokens.
- Only the newest code remains active. Pairing uses the unrestricted account scope by default. Feature disablement suspends service access without deleting records or permitting interactive sign-in.
- Internal delivery destinations must be trusted by the instance and protect secrets in transit. A badge or username identifies the recipient. The shared device must verify the person before displaying private content and clear the session between users. Recent files include pre-existing files in the selected folder, so explain this exposure when selecting it.
