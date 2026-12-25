# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Service Accounts PRD (Draft v0.5): a non-personal, passwordless account type owned by named managers, working only through expiring, scoped, listed and revocable service tokens; device pairing with a short code; automatic token rotation pushed to an integration's delivery URL; and 'Scan to me' delivery of scans into the scanning person's own Scans folder."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and own a service account (Priority: P1)

An administrator, or a person the administrator delegated the Service accounts settings section to, creates a non-personal account (account name, display name, description) and names its managers, who are ordinary users. The account appears in the Accounts list with a *Service* badge and can be found in the sharing dialog by display name and description. Each manager is notified. Managers can add the account to groups, so that folders shared with those groups reach it, without asking IT or every folder owner.

**Why this priority**: Everything else hangs off the account type and its ownership. On its own it already removes the "nobody owns this account" problem.

**Independent Test**: Create `warehouse-scanners` with one manager. Confirm the badge and filter in the Accounts list, the sharing-dialog result, the manager's notification, and that the manager can add the account to a permitted group.

**Acceptance Scenarios**:

1. **Given** a service-account admin, **When** they create an account with a name, display name, description and at least one manager user, **Then** the account exists, is marked as a service account, and every named manager receives a notification.
2. **Given** an attempt to create an account with no manager user, **When** submitted, **Then** it is rejected with a clear message.
3. **Given** a service account, **When** anyone tries to sign in to the web interface, use Login Flow v2, or request a password reset for it, **Then** each is refused, and the account has no usable password.
4. **Given** a manager who is not an administrator, **When** they add the account to a group, **Then** the account gains access to everything shared with that group, subject to the group rules in FR-004.
5. **Given** any user, **When** they search in the sharing dialog, **Then** service accounts are found by display name and description and show the *Service* badge.
6. **Given** a user who is not an admin, delegated admin, or manager of the account, **When** they try to view or change its management details, **Then** access is denied.

---

### User Story 2 - Issue, review, renew and revoke service tokens (Priority: P1)

Managers and admins issue named tokens for the account, each with a scope (default: everything the account can reach) and an expiry no longer than the instance maximum. A token is shown once. The account page lists every credential that can act as the account with name, scope, creator, creation time, expiry, last use, last IP and (for paired tokens) device name. Managers renew (new lifetime) or revoke tokens, and can disable the whole account. Seven days before expiry, managers get a notification and an email.

**Why this priority**: Tokens are the only way a service account authenticates, and the single place to see and cut access is a core goal.

**Independent Test**: Issue a token, use it against file access, see it in the list with last-used data, renew it, revoke it and confirm it stops working; disable the account and confirm all tokens stop.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they create a token with a name, scope and expiry within the maximum, **Then** the token secret is displayed exactly once and never retrievable afterwards.
2. **Given** a requested expiry beyond the instance maximum lifetime, **When** submitted, **Then** it is rejected.
3. **Given** a token expiring in 7 days, **When** the reminder point is reached, **Then** each manager receives one notification and one email offering a one-click *Renew*.
4. **Given** an expired token, **When** a client uses it, **Then** authentication fails until a manager renews it.
5. **Given** a disabled account, **When** any of its tokens is used, **Then** it is rejected; re-enabling restores the tokens that have not expired or been revoked.
6. **Given** a revoked token, **When** it is used immediately afterwards, **Then** it is rejected.
7. **Given** a token with a restricted scope, **When** it is used outside that scope, **Then** access is refused.

---

### User Story 3 - Pair a device with a code (Priority: P1)

A manager creates a 6-digit pairing code, valid for 7 days, for 1–50 devices (default 1), and can print it. At the device, the installer enters the server address, the account name, the code and a device name. The device receives its own token, named after the device, which appears in the token list. A code allows 5 wrong tries, after which it is used up and the managers are notified; used-up or expired codes can be replaced in one click.

**Why this priority**: Replaces typing long app passwords on 140 copiers and is the main device-onboarding goal.

**Independent Test**: Create a code for 2 devices; pair two devices; a third attempt fails; mistype a code 5 times and observe the code being used up and managers notified.

**Acceptance Scenarios**:

1. **Given** a valid code with remaining capacity, **When** a device submits account name, code and device name, **Then** it receives a new token with the account's default scope and the maximum lifetime, listed under the device name.
2. **Given** a code whose device count is reached, **When** another device pairs, **Then** it is refused.
3. **Given** a code, **When** 5 wrong codes are submitted for the account, **Then** the code is used up, managers are notified, and even the correct code no longer works.
4. **Given** one code for 50 devices, **When** many devices pair simultaneously, **Then** exactly the allowed number succeeds, no more, and wrong-attempt counts are not lost.
5. **Given** many installers behind one shared public address, **When** one mistypes a code, **Then** other devices on that address are not blocked from pairing with a valid code.
6. **Given** an unknown account name versus a known account with a wrong code, **When** pairing fails, **Then** the responses do not reveal whether the account exists.
7. **Given** an expired code, **When** used, **Then** it fails; a manager can replace it in one click.

---

### User Story 4 - Scan to me (Priority: P2)

Where Scan to me is enabled for the account, a person at a shared copier identifies themselves by username or badge number, scans, and the copier delivers the file into that person's Scans folder. The device can then show that person's last 5 scans with thumbnails and fetch one so it can be printed again. People choose their Scans folder in Files settings (default `/Scans`, created on first delivery) and can store a badge number in their profile. Managers choose who can receive scans: everyone (default) or selected groups. The person is notified through Activity, attributed to the service account.

**Why this priority**: The most requested capability, but it builds on accounts and tokens.

**Independent Test**: Enable Scan to me, upload as `dr.aydin` by username and by badge, see the file in her folder, list the last 5, download one, and verify a person outside the permitted groups is refused.

**Acceptance Scenarios**:

1. **Given** Scan to me is on and the person is permitted, **When** the device uploads a file for them, **Then** it lands in their Scans folder, a name collision gets a suffix instead of overwriting, and they get an Activity entry naming the service account and file.
2. **Given** a first delivery and no Scans folder yet, **When** uploading, **Then** the default folder is created.
3. **Given** a person who chose `/Documents/Referrals`, **When** a scan is delivered, **Then** it goes there.
4. **Given** a badge number, **When** it is submitted instead of a username, **Then** the matching person is resolved; unknown or ambiguous badges are refused with no indication of who holds them.
5. **Given** Scan to me is off, or the person is outside the permitted groups, **When** a device uploads, lists or downloads, **Then** it is refused.
6. **Given** a token of another service account, or a token without Scan to me, **When** it calls the scan operations, **Then** it is refused.
7. **Given** a person's Scans folder also contains files not delivered by scanners, **When** the device lists or downloads, **Then** only files delivered through Scan to me by that account are exposed, and only the 5 newest.
8. **Given** a full quota or an unwritable folder, **When** uploading, **Then** the device gets a clear failure and no partial file remains.

---

### User Story 5 - Automatic rotation and delivery to an integration (Priority: P2)

A manager, or the integration with its own token, registers one delivery URL. Nextcloud then rotates the account's tokens every 30 days and POSTs each new token (token id, token, expiry) to the URL. Any 2xx response is success. Failures are retried with backoff for 24 hours; the previous token keeps working until the new one is delivered. Every attempt is logged (time, URL, status, duration, first 4 KB of the response), and a test delivery can be sent. Managers are notified if delivery fails for 24 hours. Integrations can also rotate their own token on request.

**Why this priority**: Removes manual re-keying for hubs, backup servers and CI stores, but needs tokens first.

**Independent Test**: Register a delivery URL on a test endpoint, force rotation, check the payload, the log entry, and that the old token works until delivery succeeds; make the endpoint fail and verify retries and the final notification.

**Acceptance Scenarios**:

1. **Given** a delivery URL and a token last rotated more than 30 days ago, **When** rotation runs, **Then** a new secret is generated, the new payload is sent, and the delivery is logged.
2. **Given** the endpoint is down, **When** delivery is attempted, **Then** it is retried with backoff for 24 hours, the old token keeps working, and after 24 hours managers are notified and an Activity entry is recorded.
3. **Given** a 2xx response, **When** received, **Then** the delivery is successful, the old secret stops working, and the pending secret is no longer kept.
4. **Given** delivery is turned off instance-wide, **When** rotation would occur, **Then** nothing is sent and no tokens rotate automatically.
5. **Given** an integration, **When** it uses its own token to read its account details, change the delivery URL, send a test delivery or read the delivery log, **Then** it can do so for its own account only.
6. **Given** a redirect response, **When** delivering, **Then** at most 3 redirects are followed, and each hop is checked against the destination rules (FR-024).

---

### User Story 6 - Administer policy and convert existing accounts (Priority: P2)

Admins turn the feature on, set the maximum token lifetime (default 90 days, 7–365), choose who may be a manager (everyone or selected groups), and turn delivery on or off. They can convert an existing account (UI or command line, naming a manager) into a service account in place: files, shares, group memberships and existing app passwords are kept, the password is removed, and the existing app passwords become visible and manageable alongside new tokens.

**Why this priority**: Required for adoption by customers that already have `scanner@` and `backup@` accounts, but depends on the account and token model.

**Independent Test**: Convert an account with an app password and a share; confirm the app password still works, is listed, the password login fails, and the files and shares are intact.

**Acceptance Scenarios**:

1. **Given** an existing personal account, **When** converted with a manager named, **Then** it becomes a service account with data, shares, groups and app passwords intact, the password is removed, and any web sessions are ended.
2. **Given** a conversion without a manager, **When** attempted, **Then** it is refused.
3. **Given** converted accounts carry app passwords with no expiry, **When** listed, **Then** they are shown marked as legacy and receive an expiry no later than the maximum lifetime from the time of conversion.
4. **Given** the maximum lifetime is lowered, **When** existing tokens exceed it, **Then** their expiry is capped to the new maximum measured from their last confirmation.
5. **Given** the manager policy limits managers to selected groups, **When** someone outside them is named manager, **Then** it is refused.

---

### User Story 7 - Lifecycle, audit and notifications (Priority: P3)

Deleting a service account removes its tokens, pairing codes and delivery log (its files follow normal account-deletion rules). When a manager's account is deleted they are removed as manager, and if none remains, admins and service-account admins are notified. Activity, notifications and the audit log record the events listed in FR-029 to FR-031.

**Why this priority**: Needed for safe operation and compliance but not for the first working slice.

**Independent Test**: Delete the sole manager and verify the notification; perform each audited action and check the audit log.

**Acceptance Scenarios**:

1. **Given** the only manager is deleted, **When** deletion completes, **Then** admins and service-account admins are notified of an unmanaged account.
2. **Given** a service account is deleted, **When** deletion completes, **Then** no token, pairing code or delivery log entry for it remains and its credentials fail.
3. **Given** audited actions (listed in FR-031), **When** they occur, **Then** the audit log records who, what and when.

---

### Edge Cases

- A pairing code is guessed against a known account name: the 5-attempt limit applies across all callers, not per address; an attacker can use up a code (denial of service against installers) but gains no more than 5 guesses per code; managers are notified and replace the code.
- Two codes for the same account: only the newest active code is accepted; creating a new code supersedes the older one.
- A token is used simultaneously with a rotation in progress: both old and new secrets work until delivery succeeds.
- Delivery URL changes while a delivery is pending: the pending secret is sent only to the URL that was in force when rotation began, or is discarded and re-rotated; it is never sent to an unvetted destination.
- A rotated secret is pending and the old token reaches its expiry: the old token expires normally and managers are notified of the failed delivery.
- A person has two matching badge numbers, or enters someone else's badge: ambiguous matches are refused; badge numbers must be unique.
- Disabling a manager's personal account or removing them from the manager group: they lose manager rights at once.
- A service account is added to a group a manager is not allowed to use: refused.
- The Scans folder preference points at a missing, deleted or not-owned folder: fall back to a clear error rather than writing elsewhere.
- Uploads: very large files, duplicate names, zero-byte files, and concurrent uploads of the same name must not overwrite or corrupt.
- Delivery target answers with a huge body: only the first 4 KB is stored.
- Instance has the feature turned off: existing service accounts' tokens stop working and management pages are hidden; data is kept for re-enabling.
- A service token tries to create further credentials (for example new app passwords) for the account: refused, because every credential must be listed and manageable.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts**

- **FR-001**: Admins and service-account admins MUST be able to create a service account with an account name, display name, description and managers (users and/or groups, with at least one user).
- **FR-002**: A service account MUST have no password and MUST be refused at the web login page, in Login Flow v2 and in password reset.
- **FR-003**: Service accounts MUST appear in the Accounts list with a *Service* badge and a filter, and in sharing-dialog search with display name, description and the *Service* badge.
- **FR-004**: Managers MUST be able to add and remove the account's group memberships using the same group picker as the sharing dialog, but only for groups that the manager is themselves a member of (or administers) and that the instance allows sharing with. Admins MUST be able to manage any group memberships from the Accounts list.
- **FR-005**: Managers MUST be notified when named as manager. Only admins, service-account admins and the account's managers may view or change its management details.

**Tokens**

- **FR-006**: Managers and admins MUST be able to issue tokens with a name, a scope (default: everything the account can reach) and an expiry not beyond the instance maximum lifetime.
- **FR-007**: A token secret MUST be shown once at creation. The token list MUST show name, scope, creator, creation time, expiry, last use, last IP and device name for paired tokens.
- **FR-008**: *Renew* MUST set a token's expiry to now plus its lifetime and *Revoke* MUST immediately invalidate it.
- **FR-009**: Integrations MUST be able to rotate their own token using the existing token-rotation capability. The new token MUST be listed and inherit the metadata of the old one.
- **FR-010**: Rotation, whether requested by the integration or automatic, MUST NOT extend the time by which a manager must confirm the token. A manager's explicit renewal is the only action that starts a new review period, so that someone looks at each integration at least once per maximum lifetime.
- **FR-011**: Every credential that can act as the service account MUST be listed on the account page and revocable there, including credentials existing before conversion. A service token MUST NOT be able to create credentials that are not listed.
- **FR-012**: Disabling the account MUST reject all of its credentials at once; managers and admins can disable and re-enable it.

**Pairing**

- **FR-013**: Managers and admins MUST be able to create a pairing code of 6 digits, valid 7 days, for 1–50 devices (default 1). Codes MUST be stored only in non-reversible form, shown once to the manager, and a new code supersedes the previous active one.
- **FR-014**: A device MUST be able to pair without a session by supplying account name, code and device name, and receive a new token with the account's default scope and the maximum lifetime.
- **FR-015**: A code MUST allow 5 wrong tries in total across all callers, after which it is used up and managers are notified. A used-up or expired code MUST be replaceable in one click.
- **FR-016**: Pairing MUST NOT be subject to blocking by caller address, because many devices share one address; the per-code limit replaces it. The device count and wrong-attempt count MUST stay exact under many simultaneous requests.
- **FR-017**: Pairing failures MUST NOT reveal whether the account name exists or whether a code was used up, expired or wrong.

**Delivery and rotation**

- **FR-018**: A service account MUST be able to have one delivery URL, settable by managers and admins and by the integration itself with its own token.
- **FR-019**: If a delivery URL is set and delivery is enabled, every token of the account MUST be rotated every 30 days and the new token MUST be sent to the URL with token id, token and expiry. The previous secret MUST remain valid until delivery succeeds or the previous token expires, and then be invalidated.
- **FR-020**: Delivery MUST succeed on any 2xx response, retry with backoff for 24 hours on failure, and support a *Send test delivery* with a sample payload.
- **FR-021**: Every attempt MUST be logged with time, URL, HTTP status, duration and the first 4 KB of the response, visible to managers, admins and the integration for its own account.
- **FR-022**: Pending secrets MUST be stored encrypted and removed once delivered or abandoned.
- **FR-023**: Delivery MUST use a 10 second timeout and follow at most 3 redirects.
- **FR-024**: Because delivery URLs are normally on private networks, delivery to private addresses MUST be allowed, but only to destinations the instance administrator has approved (an admin-managed allow list of hosts or address ranges, empty by default for private addresses; public destinations are allowed). Every redirect hop MUST be checked against the same rules. Setting a URL outside these rules MUST be rejected.
- **FR-025**: When the delivery URL is changed by the integration's own token, managers MUST be notified and the change MUST be recorded in audit.

**Scan to me**

- **FR-026**: Managers MUST be able to turn Scan to me on per service account and choose who can receive scans: everyone (default) or selected groups. People MUST be able to opt out of receiving scans.
- **FR-027**: With Scan to me, the account's tokens MUST be able to upload a file into a person's Scans folder, list the 5 newest files delivered by that account with thumbnails, and download one for printing again. Listing and download MUST be limited to files delivered by Scan to me from that account, and the permission check MUST run before any file operation.
- **FR-028**: People MUST be able to choose their Scans folder in Files settings from folders in their own storage that they can write to; the default `/Scans` is created on first delivery. Name collisions MUST get a suffix.
- **FR-029**: The device MUST be able to identify a person by username or by badge number. Badge number is a new profile field, private by default, editable by the person and by admins, and unique among accounts. Unknown, ambiguous or not-permitted people MUST get the same refusal.

**Lifecycle, activity, audit**

- **FR-030**: Deleting a service account MUST delete its tokens, pairing codes and delivery log; files follow normal account deletion. Deleting a manager removes them as manager, and if none is left, admins and service-account admins MUST be notified.
- **FR-031**: Activity MUST record, for the account and managers: token issued, renewed, revoked or rotated; device paired; pairing code used up; group added or removed; delivery URL changed; delivery failed for 24 hours; account disabled. The person MUST see an Activity entry per delivered scan, attributed to the service account. Managers MUST be notified of token expiry (7 days before, plus email), used-up pairing codes and failed deliveries.
- **FR-032**: The audit log MUST record account created, deleted, converted and disabled; managers changed; group membership changed; token issued and revoked; pairing success and failure; delivery URL changed.

**Admin policy and conversion**

- **FR-033**: Admins MUST be able to enable or disable the feature (on by default), set the maximum token lifetime (default 90 days, range 7–365), restrict who can be a manager (everyone by default, or selected groups), and turn delivery on or off instance-wide. The settings section MUST be delegable.
- **FR-034**: Admins MUST be able to convert an existing account in place, from the Accounts list and from the command line with a named manager, keeping files, shares, groups and existing app passwords, removing the password and ending web sessions. Conversion back is out of scope.

### Key Entities

- **Service account**: non-personal account with display name, description, enabled/disabled state, Scan to me settings, group memberships and an optional delivery URL.
- **Manager**: a user or group named as responsible for one service account; at least one user required.
- **Service token**: expiring, scoped credential with name, creator, device name, pairing reference, lifetime, review (confirmation) date, last rotation and possible pending previous secret.
- **Pairing code**: short code with account, creator, expiry, device capacity and count, wrong-attempt count and state.
- **Delivery configuration and log**: delivery URL, who set it (user or token), pending encrypted secret and one record per attempt.
- **Person's scan settings**: Scans folder choice, opt-out and badge number.
- **Instance policy**: feature switch, maximum lifetime, manager restriction, delivery switch and approved delivery destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A manager can pair a device with a code in under 1 minute from showing the code to the device holding a working credential.
- **SC-002**: 100% of credentials able to act as a service account are visible and revocable on one page; a disabled account has 0 working credentials within 1 minute.
- **SC-003**: No service account can sign in with a password in any interactive path (0 successful attempts in testing).
- **SC-004**: No token remains valid beyond the maximum lifetime without an explicit manager renewal, including tokens that rotate automatically.
- **SC-005**: A person at a shared copier sees their scan in their Scans folder within 30 seconds of the device finishing the upload, and sees their last 5 scans on the device.
- **SC-006**: 50 devices pairing at once with one code produce exactly 50 tokens, and 51 attempts produce exactly 1 refusal.
- **SC-007**: When an integration endpoint is down for 24 hours, 100% of affected managers are notified and no integration loses access before its old token's own expiry.
- **SC-008**: Within 6 months of release, support tickets on broken integrations after shared-password changes fall by at least 50% on participating instances.
- **SC-009**: Design-partner instances convert their existing technical accounts without loss of files, shares or working devices.

## Assumptions

- This is Nextcloud server's bundled-app model; delegation uses the existing Administration privileges mechanism and token scopes from Nextcloud 34 are used unchanged.
- **Decision (group escalation)**: The PRD lets managers add the account to any shareable group, which would let a manager reach data they cannot themselves see. This spec limits managers to groups they belong to or administer; admins are unrestricted.
- **Decision (review vs rotation)**: The PRD says rotation starts a new lifetime. That would let auto-rotating tokens never be reviewed, contradicting the "looked at once per lifetime" goal. This spec keeps token rotation, but only a manager's explicit renewal resets the review deadline. Integrations that rotate automatically still need a manager to renew each maximum lifetime.
- **Decision (delivery destinations)**: The PRD allows delivery to any local address and shows response bodies to managers, which would let a manager probe internal services. This spec requires an admin-approved allow list for private destinations, re-checked on redirects. Plain HTTP is allowed on approved internal destinations, since the token travels in the clear on the customer network; the UI warns about it.
- **Decision (scan privacy)**: The PRD identifies people by username or badge only, so anyone at a copier could read another person's scans. This spec limits listing and download to files delivered through Scan to me and lets people opt out. A per-person PIN is not included and is a recommended follow-up for clinical environments.
- **Decision (pairing)**: The 6-digit code and 5-try limit are kept as in the PRD; the residual risk is a denial of service on codes, mitigated by manager notification and one-click replacement. Only the newest active code per account is valid.
- **Decision (rotation grace)**: If delivery never succeeds, the previous secret stays valid only until its own expiry.
- **Decision (legacy tokens)**: Existing app passwords of converted accounts are listed as legacy and get an expiry at most the maximum lifetime after conversion.
- **Open questions resolved**: (1) The *Service* badge also shows in sharing-dialog search. (2) Per-device icons are deferred. (3) *Print again* in the Files app is out of scope. (4) The default folder name `/Scans` is not localised in this release.
- Out of scope: federation, OAuth2 client credentials, changes to token scope semantics, printing itself, and converting a service account back to a personal one.
- Service accounts have no email address; email reminders go to managers. A manager group counts as managers for notifications, but at least one named user is always required.
- Uploads are subject to the person's normal quota and the instance's usual upload size limits; any file type is accepted.
- Usage metrics from the PRD (accounts per instance, share converted, tokens per account, paired share, time to first pairing, delivery success rate, scans per day, print-again usage) are collected as aggregate counts without personal data; the PRD's design-partner beta schedule drives rollout and is not a requirement here.
- Documentation (admin page, installer pairing guide, integrator guide) is delivered with the feature.
