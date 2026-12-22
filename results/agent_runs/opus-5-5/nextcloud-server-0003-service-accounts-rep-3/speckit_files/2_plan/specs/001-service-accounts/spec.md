# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Service Accounts' (Draft v0.5, target Nextcloud 36): a non-personal account type owned by named managers, without password or interactive sign-in, that works only through expiring, scoped service tokens; device pairing with short codes; automatic token rotation pushed to a delivery URL; and 'Scan to me' delivery into a person's own Scans folder."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account owned by named managers (Priority: P1)

An instance admin or a service-account admin (a person in a group to which the admin delegated the *Service accounts* administration section) creates a service account with an account name, display name, description and at least one manager. The account appears in the Accounts list with a *Service* badge, can be found in the sharing dialog, and its managers are notified. The account has no password and can never sign in interactively.

**Why this priority**: Every other capability (tokens, pairing, delivery, Scan to me) hangs off this account type. On its own it already replaces "shared password in a spreadsheet" accounts with an owned, non-interactive account that people can share folders with.

**Independent Test**: Create a service account with one manager; verify it shows the *Service* badge and filter in the Accounts list, appears in sharing search with display name and description, that the manager received a notification, and that sign-in through the login page, Login Flow v2 and password reset are all refused for it.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and Ines is a service-account admin, **When** she creates `warehouse-scanners` with display name "Warehouse scanners", description "Handheld scanners, Hall 3" and manager Tomasz, **Then** the account exists, is marked as a service account, shows a *Service* badge in the Accounts list, and Tomasz receives the notification "You manage the service account Warehouse scanners".
2. **Given** a service account exists, **When** anyone tries to sign in as it on the login page, through Login Flow v2, or requests a password reset for it, **Then** each attempt is refused with the same generic response used for invalid credentials, and no session or token is created.
3. **Given** a service-account admin, **When** they try to create a service account with no user manager (only groups, or nobody), **Then** creation is rejected with a message that at least one user manager is required.
4. **Given** a service-account admin, **When** they look at, edit, disable or delete a personal (non-service) account, **Then** the delegation gives them no rights over it; their privileges apply to service accounts only.
5. **Given** a person searching in the sharing dialog, **When** they type part of a service account's name, **Then** the service account is listed with its display name, description and a *Service* badge, and a folder can be shared with it like with any account.

---

### User Story 2 - Issue, renew and revoke tokens; disable the account (Priority: P1)

A manager opens the service account's page in their personal settings and issues a named token, choosing its scope (default *Everything this account can reach*) and an expiry up to the instance's maximum token lifetime. The token is shown once. All credentials that can act as the account are listed in one place with name, scope, created by, created at, expires at, last used, last IP and device name, and can be renewed or revoked there. Seven days before expiry, managers are reminded. Disabling the account stops every credential at once.

**Why this priority**: Expiring, listed, revocable credentials are the core security promise (G3–G5). Together with Story 1 this is the minimum viable product for scripts, CI jobs and backup integrations.

**Independent Test**: As a manager, issue a token, use it for a file access and an API call, confirm the list shows last used/last IP, renew it, revoke it and confirm it is rejected; issue another and disable the account, confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** Tomasz manages `warehouse-scanners`, **When** he issues a token named "CI export job" with the default scope and a 60-day expiry, **Then** the secret is displayed exactly once, and the token list shows its name, scope, "created by Tomasz", creation time, expiry, and "never used".
2. **Given** the maximum token lifetime is 90 days, **When** a manager requests a token expiring in 120 days, **Then** the request is rejected (or capped, with the cap shown before confirmation) and no token longer than 90 days exists.
3. **Given** a token expires in 7 days, **When** the daily reminder runs, **Then** every manager receives one notification and one email naming the token and its expiry date with a *Renew* action, and receives it only once per expiry date.
4. **Given** a token, **When** a manager clicks *Renew*, **Then** its expiry becomes now + its lifetime (capped at the current maximum), and the action is recorded in Activity and the audit log.
5. **Given** a token, **When** a manager clicks *Revoke*, **Then** the next request using it is rejected, and it disappears from the list.
6. **Given** an account with several tokens, paired devices and a pending rotation, **When** a manager or admin disables the account, **Then** every credential of the account (service tokens, pending rotated secrets, previous secrets, legacy app passwords) is rejected immediately, rotation and delivery stop, and re-enabling restores only credentials that have not expired or been revoked in the meantime.
7. **Given** a service token, **When** it is used to try to create another token or app password, change the account's settings or managers, issue tokens via the manager functions, or obtain a browser session, **Then** the request is refused.
8. **Given** a person who is neither a manager nor an admin/service-account admin, **When** they try to view the account page or perform any manager action, **Then** they are refused and learn nothing about the account beyond what the sharing dialog already shows.

---

### User Story 3 - Managers give the account access through groups (Priority: P2)

A manager adds the service account to groups (and removes it) using the same group picker as the sharing dialog, so every folder shared with those groups reaches the account without asking each folder owner. The account page also shows what has been shared with the account directly.

**Why this priority**: This is what lets the owning team run the account without a ticket to IT (G2), but basic value exists without it because people can share folders with the account directly.

**Independent Test**: As a manager who is a member of `Warehouse Hall 3`, add the service account to that group, verify a folder shared with the group is reachable with the account's token, then remove the membership and verify access ends.

**Acceptance Scenarios**:

1. **Given** Tomasz manages `warehouse-scanners` and is a member of `Warehouse Hall 3`, **When** he adds the account to `Warehouse Hall 3`, **Then** the account becomes a member and folders shared with that group are reachable with the account's tokens.
2. **Given** a manager, **When** they try to add the account to a group they are not a member of, to the `admin` group, or to any group that grants administrative or sub-admin privileges, **Then** the request is refused.
3. **Given** a manager, **When** they open the *Access* section, **Then** they see the folders shared directly with the account and the account's groups, and can remove group memberships.
4. **Given** an instance admin, **When** they manage group memberships of a service account from the Accounts list, **Then** they can add it to any group except the `admin` group.

---

### User Story 4 - Pair a device with a short code (Priority: P2)

A manager clicks *Pair a device* and gets a 6-digit pairing code valid for 7 days, usable for a chosen number of devices (1–50, default 1), which can be printed on a setup sheet. An installer enters the server address, the account name and the code on the device; the device receives its own token named after it, which appears in the token list.

**Why this priority**: Devices are the largest population of today's shared-password accounts (G6), but scripted integrations already work with Story 2 alone.

**Independent Test**: Create a code for 2 devices, pair two devices with different names concurrently, verify both tokens appear with device names, that a third attempt fails, and that 5 wrong codes use the code up and notify managers.

**Acceptance Scenarios**:

1. **Given** a pairing code for 1 device, **When** a device submits the account name, correct code and device name "Zebra MC33 #0042", **Then** it receives a new token with the account's default device scope and the maximum token lifetime, and the token list shows it with that device name.
2. **Given** a code for 10 devices, **When** 15 devices submit the correct code at the same moment, **Then** exactly 10 succeed and 5 are refused; the code is then used up.
3. **Given** a code, **When** 5 wrong codes have been submitted for that account's active code (including when submitted in parallel), **Then** the code is used up, no further guesses are evaluated against it — not even the correct code — and managers are notified.
4. **Given** a used-up or expired code, **When** a manager clicks *Replace code*, **Then** a new code with the same device count and a fresh 7-day validity is created and the old one stops working.
5. **Given** an unknown account name, a personal account, a disabled service account, an account with no active code, or a wrong code, **When** a device tries to pair, **Then** the response is the same generic failure, so an outsider cannot tell which case applied.
6. **Given** a site where all devices reach the server from one public address, **When** one installer mistypes a code, **Then** other installers at the same site can still pair with their own correct codes.

---

### User Story 5 - Automatic rotation pushed to the integration (Priority: P3)

A manager (or the integration itself, subject to manager approval) sets a delivery URL for the account. From then on, every token of the account gets a new secret every 30 days, which is pushed to the delivery URL. If delivery fails, it is retried for 24 hours while the old secret keeps working. Every attempt is logged with time, URL, status, duration and the first 4 KB of the response. A *Send test delivery* button sends a sample payload.

**Why this priority**: Valuable for large device fleets with a central hub, but depends on Stories 1, 2 and 4 and on admin configuration of allowed destinations.

**Independent Test**: Allow a test endpoint's host in the admin delivery settings, set it as delivery URL, trigger a test delivery and a rotation, verify the endpoint receives the payload, the new secret works, the old secret stops working after the successful delivery, and the log shows each attempt.

**Acceptance Scenarios**:

1. **Given** a delivery URL whose host is on the admin's list of allowed delivery destinations, **When** a token's last rotation is older than 30 days, **Then** a new secret is generated and sent to the URL as a payload containing the token's identifier, the new secret and its expiry; after a 2xx response the new secret works and the previous one stops working.
2. **Given** the delivery endpoint is down, **When** delivery fails, **Then** it is retried with backoff for 24 hours while the previous secret keeps working; if it still fails, the rotation is abandoned (the new secret is discarded, the previous secret stays valid until its normal expiry), managers are notified and the failure appears in Activity.
3. **Given** an automatic rotation or a rotation through the existing app-password rotation capability, **When** it completes, **Then** the token keeps its name, scope, device name and expiry; only a manager's *Renew* extends the expiry.
4. **Given** a manager or token tries to set a delivery URL whose host is not on the allowed-destinations list, or which is not HTTPS while the admin has not allowed plain HTTP for that destination, **When** they save it, **Then** it is rejected with a message explaining why.
5. **Given** an integration sets the delivery URL with its own token, **When** it saves it, **Then** the URL is stored as *pending*, managers are notified to approve it, and no token is delivered to it until a manager approves.
6. **Given** a delivery endpoint answers with a redirect, **When** delivery runs, **Then** at most 3 redirects are followed and each redirect target must itself pass the allowed-destination check; otherwise the attempt fails.
7. **Given** the admin turned delivery off instance-wide, **When** rotation would run, **Then** no rotation or delivery happens and the delivery settings are shown as disabled.

---

### User Story 6 - Scan to me (Priority: P3)

A manager turns on *Scan to me* for a copier's service account and chooses who can receive scans (everyone, default, or selected groups). A person at the copier identifies themselves by username or badge number and scans; the file lands in their own Scans folder (default `/Scans`, created on first delivery, configurable in Files settings). The copier can show the person's last 5 scans from this copier with thumbnails and download one to print it again.

**Why this priority**: The most requested Files idea and a strong design-partner ask, but it depends on all the account and token stories and handles sensitive documents, so it ships last in the beta order.

**Independent Test**: Enable Scan to me on an account, upload a file for person A by username and by badge number, verify it lands in A's Scans folder with Activity "<account> scanned <file> to your Scans folder", list A's last scans, download one, and verify the restrictions in the scenarios below.

**Acceptance Scenarios**:

1. **Given** Scan to me is on for `scan-ward-b` with recipients "everyone", **When** the copier uploads `Referral_2027-01-20.pdf` for Dr. Aydin, **Then** the file is written into her Scans folder (created if missing), a name collision gets a suffix instead of overwriting, the upload counts against her quota, and she sees "Ward B copiers scanned Referral_2027-01-20.pdf to your Scans folder" in Activity.
2. **Given** Dr. Aydin has set her Scans folder to `/Documents/Referrals`, **When** a scan is delivered, **Then** it lands there.
3. **Given** a person identified by `badge:<number>`, **When** exactly one account has that badge number, **Then** the scan goes to that person; **when** no account or more than one account has it, **Then** the request fails with the same generic "recipient not available" response used for unknown usernames and people outside the allowed recipients.
4. **Given** the copier asks for a person's last scans, **When** the list is returned, **Then** it contains at most 5 files, only files that this same service account delivered to that person within the last 24 hours and that are still in their Scans folder, with name, size, modification time and a thumbnail — never other files of that folder.
5. **Given** the copier requests a file for *Print again*, **When** the file is not one this service account delivered to that person within the last 24 hours (for example any other file ID), **Then** the request is refused.
6. **Given** Scan to me is off for the account, or the person is not in the allowed recipient groups, or the token's scope does not allow file access, **When** the copier tries any Scan to me operation, **Then** it is refused.
7. **Given** a device-supplied file name containing path separators, `..` or other characters not allowed in file names, **When** uploading, **Then** the name is sanitised so that the file can only ever be created directly inside the Scans folder.

---

### User Story 7 - Convert an existing shared account (Priority: P3)

An instance admin converts an existing account like `scanner@` into a service account in place, naming at least one manager, from the Accounts list or the command line. It keeps its files, shares and groups; its password is removed, its browser sessions end, and its existing app passwords keep working as listed *legacy credentials* that age out.

**Why this priority**: Most customers have such accounts today; conversion is the migration path, but new accounts already deliver the feature's value.

**Independent Test**: Convert an account with files, shares, group memberships, one browser session and one app password; verify files/shares/groups remain, the session ends, password sign-in fails, and the app password still works, is listed as legacy with an expiry, and can be revoked.

**Acceptance Scenarios**:

1. **Given** an ordinary account `scanner` with an app password used by a copier, **When** an admin converts it with manager Tomasz, **Then** the password is removed, interactive sessions are ended, the app password still works and is listed as a legacy credential with an expiry of conversion time + the maximum token lifetime.
2. **Given** a service-account admin (not instance admin), **When** they try to convert an existing account, **Then** the action is not available to them.
3. **Given** an account that is in the `admin` group, is a group sub-admin, holds delegated admin privileges, or is the acting admin themselves, **When** an admin tries to convert it, **Then** conversion is refused with a reason.

---

### Edge Cases

- **Last manager deleted**: when a manager's own account is deleted, they are removed as manager; if no user manager remains, instance admins and service-account admins are notified, and the service account keeps working until someone acts.
- **Manager group membership changes**: a person who was manager only through a group loses manager rights as soon as they leave that group.
- **"Who can be a manager" restricted after the fact**: existing managers outside the allowed groups keep the role but are flagged on the account page; they cannot be newly added.
- **Service account as manager**: a service account can never be a manager of any service account.
- **Maximum lifetime lowered**: existing tokens keep their expiry; their next renewal is capped at the new maximum.
- **Token expired before anyone renewed it**: it is rejected; *Renew* is still offered on the list for 7 days after expiry, after which it is removed.
- **Rotation of a token that is revoked or expires during the 24-hour retry window**: the pending delivery is cancelled and nothing is delivered.
- **Delivery URL changed while a delivery is pending**: pending deliveries to the old URL are cancelled; no secret is ever sent to a URL other than the one that was approved when the rotation started.
- **Test delivery**: contains a sample payload with no real secret, and is limited to a few per minute per account.
- **Parallel pairing**: counters for wrong tries and paired devices never exceed their limits under concurrent requests.
- **Pairing code denial of service**: anyone knowing the account name can use a code up with 5 wrong guesses; managers are notified and can replace the code in one click.
- **Scans folder deleted, moved, inside an incoming share, or not writable**: delivery falls back to `/Scans` in the person's own files and the person is told in Activity.
- **Recipient over quota or disabled**: upload is refused with the generic "recipient not available" response; the copier shows a failure.
- **Feature disabled instance-wide**: existing service accounts stay non-interactive (no sign-in), but token issuance, pairing, rotation, delivery and Scan to me stop; existing tokens keep working until expiry so integrations do not break silently.
- **Deleting a service account**: deletes its tokens, legacy credentials, pairing codes, pending deliveries and delivery log; files follow normal account-deletion rules.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts and roles**

- **FR-001**: Instance admins and service-account admins MUST be able to create service accounts with account name, display name, description and managers (users and/or groups, at least one user).
- **FR-002**: Service-account admin privileges MUST apply only to service accounts: viewing all service accounts, creating them and naming their managers. They MUST NOT grant any rights over personal accounts.
- **FR-003**: Only instance admins MUST be able to delete service accounts, set instance policies, and convert existing accounts.
- **FR-004**: A service account MUST have no password. The login page, Login Flow v2, password reset and any other interactive sign-in path MUST refuse service accounts with the generic invalid-credentials response.
- **FR-005**: Service accounts MUST be shown with a *Service* badge and be filterable in the Accounts list, and MUST appear in sharing-dialog search with display name, description and *Service* badge.
- **FR-006**: Managers MUST be personal accounts (directly or through a manager group) and, if the admin restricted "Who can be a manager", members of the allowed groups.
- **FR-007**: Managers and admins MUST be able to disable and re-enable a service account. Disabling MUST immediately reject every credential of the account and stop rotation, delivery and Scan to me.
- **FR-008**: Managers MUST be able to add the account to, and remove it from, groups the instance allows sharing with **and** of which the manager is a member. Instance admins MAY add it to any group. Nobody MUST be able to add a service account to the `admin` group, make it a group sub-admin, or grant it delegated admin privileges through this feature.
- **FR-009**: Managers MUST see on the account page the folders shared directly with the account and its group memberships.

**Tokens and credentials**

- **FR-010**: Managers and admins MUST be able to issue a token with a name, a scope (token-scope picker, default *Everything this account can reach*) and an expiry no later than now + the maximum token lifetime.
- **FR-011**: Every service token MUST have an expiry; expired tokens MUST be rejected.
- **FR-012**: The token secret MUST be shown only once at creation and MUST NOT be retrievable afterwards by anyone.
- **FR-013**: The account page MUST list every credential that can act as the account — service tokens, paired-device tokens and legacy app passwords — with name, scope, created by, created at, expires at, last used, last IP and device name where applicable, and each MUST be revocable there.
- **FR-014**: *Renew* MUST set the expiry to now + the token's lifetime, capped at the current maximum. *Revoke* MUST make the token unusable immediately.
- **FR-015**: Rotation of a service token, whether by the integration through the existing app-password rotation capability or automatically (FR-030), MUST replace the secret while preserving the token's name, scope, device name and expiry. Rotation MUST NOT extend the expiry; only a manager's or admin's *Renew* does.
- **FR-016**: Managers MUST be notified in-app and by email 7 days before a token expires, once per expiry date.
- **FR-017**: A service token MUST NOT be usable to create further tokens or app passwords, to obtain an interactive session, to change account settings, managers, groups or Scan to me options, or to call manager/admin functions. Its only self-management abilities are those in FR-028 and the rotation in FR-015.

**Pairing**

- **FR-018**: Managers MUST be able to create a pairing code of 6 digits, valid for 7 days, for N devices (1–50, default 1), and to print it on a setup sheet. Only one code per account is active at a time; creating a new one replaces the old one.
- **FR-019**: A device MUST be able to pair without a session by submitting account name, code and device name. On success it MUST receive a new token with the account's default device scope (set by managers, default *Everything this account can reach*) and the maximum token lifetime, named after the device.
- **FR-020**: Each code MUST allow at most 5 wrong tries; on the 5th it MUST be marked used up, no further submissions (including the correct code) MUST be accepted, and managers MUST be notified. This limit MUST hold under concurrent requests.
- **FR-021**: The number of devices paired with one code MUST never exceed its device count, including under concurrent requests.
- **FR-022**: Pairing MUST respond identically for unknown accounts, personal accounts, disabled accounts, accounts without an active code, used-up or expired codes, and wrong codes.
- **FR-023**: Pairing MUST NOT be throttled per source address, so that one mistyped code does not block a whole site; the per-code limit (FR-020) is the guard against guessing.
- **FR-024**: Pairing codes MUST be stored so that they cannot be read back from storage; a used-up or expired code MUST be replaceable in one click.

**Delivery and rotation**

- **FR-025**: Instance admins MUST be able to maintain a list of allowed delivery destinations (host names and/or address ranges). Delivery MUST only be made to destinations on that list; any address not on it — including local, private, loopback and link-local addresses — MUST be refused. The list is empty by default.
- **FR-026**: Delivery URLs MUST use HTTPS, unless the admin explicitly allowed plain HTTP for that allowed destination.
- **FR-027**: A service account MUST have at most one delivery URL. Managers MUST be able to set, change and remove it on the account page.
- **FR-028**: An integration MUST be able, with its own token, to read its account's details (name, display name, description, its own token's expiry), propose a delivery URL, send a test delivery and read the delivery log. A token-proposed delivery URL MUST stay pending until a manager approves it; managers MUST be notified.
- **FR-029**: Redirects from delivery endpoints MUST be followed at most 3 times, and each redirect target MUST pass FR-025 and FR-026.
- **FR-030**: While an approved delivery URL is set and delivery is enabled instance-wide, every token of the account MUST get a new secret when its last rotation is older than 30 days, and the new secret MUST be posted to the delivery URL with the token's identifier, the new secret and its expiry.
- **FR-031**: Delivery MUST succeed on any 2xx response, with a 10-second timeout per attempt. Failures MUST be retried with backoff for 24 hours. Until delivery succeeds the previous secret MUST keep working; after success the previous secret MUST stop working; if the retry window ends without success, the new secret MUST be discarded, the previous secret kept until its normal expiry, and managers notified.
- **FR-032**: A pending new secret MUST be stored encrypted and deleted as soon as delivery succeeds or is abandoned.
- **FR-033**: *Send test delivery* MUST send a sample payload containing no real secret, immediately, and MUST be limited in frequency per account.
- **FR-034**: Every delivery attempt (including tests) MUST be logged with time, URL, HTTP status, duration and the first 4 KB of the response body, visible to managers, admins and the account's own tokens.
- **FR-035**: Changing or removing the delivery URL MUST cancel any pending deliveries to the previous URL.

**Scan to me**

- **FR-036**: Managers MUST be able to turn *Scan to me* on or off per account and choose who can receive scans: *Everyone on the instance* (default) or selected groups.
- **FR-037**: With Scan to me on, a token of the account whose scope allows file access MUST be able to upload a file into an allowed recipient's Scans folder. Name collisions MUST get a suffix; the file name MUST be sanitised so the file is created directly in the Scans folder; the recipient's quota applies.
- **FR-038**: The same token MUST be able to list, for a recipient, at most the 5 most recent files that this service account delivered to that recipient within the last 24 hours and that are still in the Scans folder, with name, size, modification time and thumbnail; and download any of those files for *Print again*. It MUST NOT be able to list, preview or download any other file.
- **FR-039**: People MUST be able to choose their Scans folder in Files settings among folders in their own storage that they can write to (not the root of their files and not inside an incoming share). Default is `/Scans`, created on first delivery. If the chosen folder is unusable, delivery MUST fall back to `/Scans` and tell the person.
- **FR-040**: Recipients MUST be identified by username or by badge number. Badge number lookup MUST require an exact, unique match.
- **FR-041**: A new profile field *Badge number* MUST be editable by the person and by admins, with *Private* visibility by default, and MUST NOT be shown to other users or devices; it is only used to resolve the recipient.
- **FR-042**: Scan to me MUST return the same generic "recipient not available" response for unknown usernames, unknown or ambiguous badge numbers, people outside the allowed recipients, and disabled or over-quota recipients.
- **FR-043**: Delivered scans MUST appear in the recipient's Activity attributed to the service account's display name.

**Conversion**

- **FR-044**: Instance admins MUST be able to convert an existing account into a service account in place, from the Accounts list and the command line, naming at least one manager. Files, shares and group memberships MUST be kept; the password MUST be removed; interactive sessions MUST be ended.
- **FR-045**: Existing app passwords of a converted account MUST keep working, be listed as *legacy credentials* (FR-013), and receive an expiry of conversion time + the maximum token lifetime.
- **FR-046**: Conversion MUST be refused for members of the `admin` group, group sub-admins, holders of delegated admin privileges, and the acting admin's own account.

**Lifecycle, policies and records**

- **FR-047**: Deleting a service account MUST delete its tokens, legacy credentials, pairing codes, pending deliveries and delivery log; files follow normal account-deletion rules.
- **FR-048**: When a manager's own account is deleted, they MUST be removed as manager; if no user manager remains, admins and service-account admins MUST be notified.
- **FR-049**: Instance admins MUST be able to set: *Enable service accounts* (default on), *Maximum token lifetime* (default 90 days, 7–365), *Who can be a manager* (everyone by default, or selected groups), *Delivery* (on by default) with its allowed destinations (FR-025/026). The section MUST be delegable.
- **FR-050**: Activity for the service account and its managers MUST record: token issued, renewed, revoked, rotated; device paired; pairing code used up; group added/removed; delivery URL changed, proposed, approved; delivery failed for 24 h; account disabled/enabled.
- **FR-051**: Notifications MUST be sent to managers on token expiry (7 days before), used-up pairing codes, pending delivery URLs and failed deliveries; and to new managers when they are named.
- **FR-052**: The audit log MUST record: account created, deleted, converted, disabled/enabled; managers changed; group membership changed; token issued, renewed, revoked; pairing success and failure (with source address); delivery URL proposed, approved, changed; Scan to me settings changed.

### Key Entities *(include if feature involves data)*

- **Service account**: an account marked as non-personal; has account name, display name, description, enabled state, default device scope, Scan to me settings (on/off, allowed recipient groups). No password.
- **Manager assignment**: links a service account to a manager user or manager group.
- **Service token**: a credential of a service account; name, scope, created by, created at, expires at, lifetime, last used, last IP, device name, originating pairing code, last rotation time, optional previous secret valid during a pending delivery.
- **Legacy credential**: a pre-existing app password of a converted account, with an expiry assigned at conversion.
- **Pairing code**: belongs to a service account; protected code value, created by, expires at, device count, devices paired, wrong tries, state (active, used up, expired, replaced).
- **Delivery target**: the account's single delivery URL with state (pending, approved), who set it (user or token), when.
- **Pending delivery**: a rotated secret awaiting delivery, stored encrypted, with retry state and deadline.
- **Delivery log entry**: time, URL, token, HTTP status, duration, response excerpt (≤ 4 KB).
- **Scan record**: which service account delivered which file to which recipient and when; used to bound *last scans* and *Print again*.
- **Person preferences**: Scans folder; Badge number profile field (private).
- **Instance policy**: feature enabled, maximum token lifetime, allowed manager groups, delivery enabled, allowed delivery destinations and plain-HTTP exceptions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A service-account admin can create a service account with a manager in under 2 minutes, and a manager can issue a working token in under 1 minute.
- **SC-002**: An installer can connect a device using a pairing code in under 1 minute from entering the code.
- **SC-003**: 100% of service tokens have an expiry no later than the configured maximum lifetime after their last renewal, and no service account can sign in interactively through any path.
- **SC-004**: A disable or revoke action takes effect for the very next request made with an affected credential.
- **SC-005**: With 50 devices pairing simultaneously against one code, the number of successful pairings never exceeds the code's device count, and no more than 5 wrong guesses are ever evaluated against one code.
- **SC-006**: A manager can name, for every credential of their account, where it is used (name or device) and when it was last used, from a single page — closing the "which device uses this account" gap behind 11 of the 38 Q3 2026 tickets.
- **SC-007**: When the delivery endpoint is reachable, at least 99% of automatic rotations are delivered successfully on the first or a retried attempt within 24 hours, without any integration losing access.
- **SC-008**: A scanned document reaches the right person's Scans folder and is shown on the device within 10 seconds of the scan finishing in normal conditions.
- **SC-009**: In beta, each design partner (Rheinfeld, Corvin, Stadtwerke Lindau, Aldergate) replaces at least one shared-password account with a service account, and support tickets about broken integrations after a shared password change trend to zero for converted accounts.
- **SC-010**: A token holder of a Scan-to-me-enabled account cannot obtain any file of a person other than the files that same account delivered to that person in the last 24 hours (verified by security testing).

## Assumptions

- **Scope of the feature**: built as a new bundled app plus small core changes; service accounts are ordinary users marked as service accounts, so shares, groups, quota, files and Activity work unchanged. Federation, OAuth2 client credentials, changes to token scopes, printing, and converting a service account back to a personal account are out of scope (PRD §4).
- **Rotation does not extend lifetime (deviation from PRD FR-8/FR-13)**: the PRD says rotation "starts a new lifetime". That would let any token holder keep a token alive forever and defeat G4 and the admin's maximum-lifetime setting, whose PRD text says "a manager has to renew it". Decision: rotation changes only the secret; only *Renew* extends expiry. Managers get the 7-day reminder.
- **Delivery destinations (deviation from PRD §8.3)**: the PRD allows deliveries to any local address and follows redirects freely. Because managers are ordinary users and integrations can set the URL, that would let them make the server send requests (and read 4 KB of responses) anywhere on the internal network, and send token secrets in clear text. Decision: an admin-maintained allowlist of destinations, HTTPS by default with an admin opt-in for plain HTTP per destination, redirects re-checked at every hop. Admins add their hub's host (e.g. `scanhub.rk.lan`) once.
- **Token-proposed delivery URLs need manager approval (refines PRD FR-12)**: otherwise any token of the account, however narrowly scoped, could redirect delivery and harvest every other token's new secret. The hub can still register itself during setup; a manager confirms with one click.
- **Old secret after failed delivery**: the PRD keeps the previous secret valid "until the new one is delivered". Decision: the previous secret stays valid during the 24 h retry window and, if delivery fails, the rotation is abandoned so the previous secret is simply the token's secret until normal expiry — never longer.
- **Group additions by managers (refines PRD FR-4)**: limited to groups the manager belongs to, and never the `admin` group or groups granting admin/sub-admin rights. Otherwise a manager could gain access to any group's folders, or admin rights, by issuing themselves a token for the account.
- **Scan to me listing and Print again (refines PRD FR-17)**: limited to files the same service account delivered to that person within the last 24 hours. Without this, anyone at a copier who types a colleague's username could view and print documents from their folder (for example medical referrals in `/Documents/Referrals`). Upload stays open to all allowed recipients, since recipients are not authenticated at the device.
- **Scans folder**: must be inside the person's own storage, writable, and not the root folder or inside an incoming share; default `/Scans` is not localised in this release, so integrations and docs can rely on a stable path (PRD open question 4).
- **Conversion**: limited to instance admins and to accounts without admin, sub-admin or delegated admin rights, so a service-account admin cannot take over a colleague's account by converting it and naming themselves manager. Converted accounts' existing app passwords keep working but get an expiry, so they also age out (G4).
- **Pairing**: the code is 6 digits and is protected by the per-code limit of 5 wrong tries, as the PRD specifies, instead of the instance's per-address brute-force protection. Responses do not reveal whether an account exists. Codes are stored hashed. One active code per account at a time.
- **Default device scope**: "the account's default scope" in PRD FR-10 is read as a per-account setting chosen by managers, default *Everything this account can reach*.
- **Deletion rights**: following the PRD persona table, only instance admins delete service accounts; service-account admins create them and name managers.
- **Managers can disable and re-enable** their account (PRD §6.7 gives disable; re-enable is the natural counterpart).
- **Open question 1** (badge in sharing search): resolved as *both* the Accounts list and sharing search, following the design leaning.
- **Open question 2** (per-device icons): deferred to a later release.
- **Open question 3** (*Print again* from the Files app): out of scope for this release.
- **Expiry reminders** are sent once per expiry date; expired tokens stay visible with *Renew* for 7 days before being removed from the list.
- **Feature disabled instance-wide**: existing tokens keep working until expiry; management, pairing, rotation, delivery and Scan to me stop.
- **Dependencies**: existing token scopes (Nextcloud 34), the existing app-password authentication and rotation capabilities, administration delegation, Activity, notifications, email, admin_audit, previews, and background jobs.
