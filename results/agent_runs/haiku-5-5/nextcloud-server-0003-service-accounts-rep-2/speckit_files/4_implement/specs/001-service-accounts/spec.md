# Feature Specification: Service Accounts

**Feature Branch**: Not created (no `before_specify` hook is configured; the checkout is a detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Service Accounts' (Draft v0.5, Nextcloud 36)"

## Overview

Nextcloud administrators need accounts that are not people: copiers, scanner hubs, backup jobs, CI pipelines and kiosks. Today they are ordinary accounts with shared passwords that nobody owns and nobody dares to change. This feature adds a **service account** type. A service account is created by an administrator, is cared for by named managers, has no password and never signs in interactively. It is used only through **service tokens** that expire, can be scoped, and are listed and revocable in one place. Devices can be connected with a short pairing code. Tokens can be rotated automatically and delivered to the integration that uses them. Devices can deliver scans into the Scans folder of the person standing at them.

Per-requirement traceability to the PRD is given in parentheses, e.g. "(PRD FR-9)".

## Clarifications

### Session 2026-12-24

- Q: The PRD has open questions (§14) that the specification must settle. → A: Resolved as assumptions in the Assumptions section, using the PRD's own design leanings where they exist. No question was left open for a human.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account with named managers (Priority: P1)

An administrator, or a person the administrator delegated the Service accounts settings section to, creates a service account with an account name, a display name, a description and at least one manager. The account appears in the account list with a visible *Service* marker, and each manager is notified that they now look after it. The account has no password.

**Why this priority**: Every other capability depends on a service account existing with a clear owner. It is the core of G1 and G2.

**Independent Test**: Create a service account as a delegated administrator, confirm it is listed as a service account with its managers, confirm the named manager was notified, and confirm no password can be set or used to sign in.

**Acceptance Scenarios**:

1. **Given** a delegated service-account administrator, **When** they create an account with a name, display name, description and one manager user, **Then** the account is created, marked as a service account, and shows the manager in the account list.
2. **Given** a newly created service account, **When** anyone tries to sign in with a password to the web interface, **Then** the sign-in is refused.
3. **Given** a manager is named for a new service account, **When** the account is created, **Then** that manager receives a notification that they manage the account.
4. **Given** a user who is neither an administrator nor a delegated service-account administrator, **When** they try to create a service account, **Then** the request is refused.
5. **Given** an attempt to create a service account with no manager user, **When** it is submitted, **Then** it is rejected with a message that at least one user manager is required.

---

### User Story 2 - Issue, renew, revoke and disable service tokens (Priority: P1)

A manager of a service account issues a token with a name and a scope, and sees the token value exactly once. The token list shows where and when each token is used, when it expires, and who created it. Tokens have a lifetime and expire; before they expire the manager can renew or revoke them. Disabling the account stops every token at once.

**Why this priority**: Tokens are the only credential a service account has (G3) and the main way the lifecycle is controlled (G4, G5).

**Independent Test**: As a manager, issue a token, use it successfully, revoke it and confirm it stops working; disable the account and confirm all of its tokens are rejected.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they create a token with a name, a scope and an expiry within the instance maximum, **Then** the token value is shown once, and the token appears in the list with its name, scope, creator, creation time, expiry, last used time and last IP.
2. **Given** a token that has been used, **When** the manager views the token list, **Then** the last used time and the last IP are shown.
3. **Given** a token whose expiry is near or past, **When** the manager renews it, **Then** its expiry becomes now plus the token's lifetime, and the token keeps working.
4. **Given** a token, **When** the manager revokes it, **Then** requests with that token are refused from that point on.
5. **Given** a service account with several tokens, **When** a manager or administrator disables the account, **Then** every token of that account is refused.
6. **Given** a token request with an expiry greater than the instance maximum lifetime, **When** it is submitted, **Then** the expiry is capped at or rejected above the maximum.
7. **Given** a token that reaches its expiry without renewal, **When** a request uses it, **Then** the request is refused.

---

### User Story 3 - Pair a device with a short code (Priority: P2)

A manager creates a pairing code for a service account. The code is six digits, valid for seven days, and can pair up to a chosen number of devices (1 to 50, default 1). The installer types the server address, the account name and the code on the device. The device receives its own token, named after the device, and that token appears in the manager's token list. A wrong code is counted; after five wrong attempts the code is used up and the managers are notified. A used-up or expired code can be replaced in one action.

**Why this priority**: The pairing code replaces a 72-character password typed into each device (G6) and is the main reason the feature matters to the design partners. It needs User Stories 1 and 2 first.

**Independent Test**: Create a code for one device, pair a device with it using the account name and the code, and confirm the device has a token listed under its device name; then enter five wrong codes and confirm the code is used up and managers are notified.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they create a pairing code for N devices, **Then** a six-digit code valid for seven days is shown, and N must be between 1 and 50 (default 1).
2. **Given** a valid unused code with capacity left, **When** a device submits the account name, the code and a device name, **Then** the device receives a token with the account's default scope and maximum lifetime, and the token is listed with the device name.
3. **Given** a code that has paired all of its allowed devices, **When** another device tries to use it, **Then** it is refused.
4. **Given** a code, **When** five wrong codes are submitted against it, **Then** the code is marked used up and the managers are notified.
5. **Given** several devices in one office submit the same valid code at the same moment, **When** the requests are processed, **Then** no more devices are paired than the code allows, and no device receives a token it was not entitled to.
6. **Given** a used-up or expired code, **When** the manager chooses to replace it, **Then** a new code is issued in one action.
7. **Given** many devices on one public address sending wrong codes, **When** the codes are wrong, **Then** the account-wide code limit applies, and the address is not blocked for the whole site by the general brute-force protection.

---

### User Story 4 - Give a service account access through groups (Priority: P2)

A manager adds the service account to groups using the same group picker as the sharing dialog. Every folder shared with those groups becomes reachable by the account without the folder owners sharing again. Administrators can make the same changes from the account list. Managers can remove groups again.

**Why this priority**: Team-owned access (G2) is what lets a team lead manage folder access without raising a ticket.

**Independent Test**: Share a folder with a group, add the service account to that group as a manager, and confirm the account can read the folder; remove the group and confirm access ends.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they add the service account to a group, **Then** the account gains the access that group has to shared folders.
2. **Given** a manager, **When** they remove the account from a group, **Then** the access granted through that group ends.
3. **Given** a group the instance does not allow sharing with, **When** a manager tries to add it, **Then** it is not offered in the picker and cannot be added.
4. **Given** a manager of a different service account, **When** they try to change this account's groups, **Then** the change is refused.

---

### User Story 5 - Deliver and rotate tokens to an integration (Priority: P2)

An integrator sets a delivery address for a service account. Nextcloud rotates the account's tokens automatically every 30 days and sends each new token to the address. The old token keeps working until the new one is delivered. Failed deliveries are retried for 24 hours. Every delivery attempt is logged with its time, address, response status, duration and the start of the response body. An integration can also set its own delivery address using its token, and can rotate its own token on its own schedule.

**Why this priority**: Automatic rotation removes the need for a technician or administrator to visit each device or server (G4, and the scanner-hub need of Rheinfeld Kliniken). It depends on tokens (User Story 2).

**Independent Test**: Set a delivery address, trigger a rotation, confirm the endpoint receives the new token, confirm the old token still works until delivery succeeds, and confirm the attempt appears in the log.

**Acceptance Scenarios**:

1. **Given** a delivery address is set, **When** a token reaches its 30-day rotation point, **Then** Nextcloud issues a new token that starts a new lifetime and sends it to the address.
2. **Given** the delivery address does not respond successfully, **When** delivery fails, **Then** the attempt is retried with backoff for up to 24 hours, and the previous token keeps working in the meantime.
3. **Given** delivery has failed for 24 hours, **When** the limit is reached, **Then** the managers are notified and the old token keeps working until it expires or is revoked.
4. **Given** the endpoint answers with any 2xx status, **When** delivery is attempted, **Then** it counts as successful.
5. **Given** a manager, **When** they send a test delivery, **Then** a sample payload is sent immediately and its result is logged.
6. **Given** an integration holding a service token, **When** it sets its own delivery address, **Then** the address is saved and the change is recorded in Activity.
7. **Given** an integration, **When** it calls the existing app-password rotation endpoint with its own token, **Then** it receives a new token that starts a new lifetime.
8. **Given** the delivery address is on the customer's own network, **When** delivery is attempted, **Then** it is allowed even though the address is private, provided the instance-wide delivery setting is on.

---

### User Story 6 - Scan to me: deliver scans to the person at the device (Priority: P3)

A person walks up to a shared copier, identifies themselves on the keypad with their username or badge number, and scans. The file lands in their own Scans folder. The device then shows that person's last five scans with thumbnails, and the person can choose one and have it printed again by the device. Each person chooses their Scans folder in their Files settings. Managers decide who may receive scans through the account: everyone on the instance (default) or selected groups.

**Why this priority**: It addresses the most up-voted Files idea (412 votes) and the ward use case, but it depends on tokens, the account model and the badge number field.

**Independent Test**: Enable Scan to me on an account, have a test person identify themselves, upload a file, and confirm it appears in that person's chosen Scans folder and is listed among their last five scans; confirm a person outside the allowed group is refused.

**Acceptance Scenarios**:

1. **Given** Scan to me is on and set to everyone, **When** a device uploads a file for a valid person identified by username, **Then** the file is saved in that person's Scans folder.
2. **Given** a person identified by their badge number in their profile, **When** a device uses that badge number, **Then** the same result applies as for a username.
3. **Given** a person's Scans folder does not exist yet, **When** the first scan arrives, **Then** the default `/Scans` folder is created and the file saved there.
4. **Given** a person has chosen another folder in their own files, **When** a scan arrives, **Then** the file is saved in the chosen folder.
5. **Given** a file name already exists in the folder, **When** a scan arrives, **Then** the new file is saved under a different name and the existing file is kept.
6. **Given** a person, **When** the device requests their last scans, **Then** the five most recent files in their Scans folder are returned with name, size, time and a preview.
7. **Given** a listed scan, **When** the person chooses *Print again*, **Then** the device receives that file.
8. **Given** Scan to me is restricted to a group and the person is not in it, **When** the device sends a scan for them, **Then** the scan is refused and nothing is written.
9. **Given** an unknown username or badge number, **When** the device sends a scan, **Then** the scan is refused and nothing is written.
10. **Given** a scan is written, **When** the person or manager views Activity, **Then** the upload is recorded against the service account.

---

### User Story 7 - Convert an existing shared account in place (Priority: P2)

An administrator converts an existing account, such as `scanner@` or `backup@`, into a service account. The account keeps its files, shares, group memberships and existing app passwords, so devices that use it keep working while the team moves them to paired tokens at its own pace. The account's password is removed. Conversion is available from the account list and from the command line.

**Why this priority**: Most customers already have such accounts, and migration without downtime decides whether the design partners can adopt the feature.

**Independent Test**: Convert an account that has files, a share and an app password; confirm the files, share and app password still work, and that password sign-in is no longer possible.

**Acceptance Scenarios**:

1. **Given** an existing account with files, shares, groups and app passwords, **When** it is converted and a manager is named, **Then** all of those keep working for the existing app passwords and devices.
2. **Given** the conversion is done, **When** someone tries to sign in with the old password, **Then** the sign-in is refused, because the password has been removed.
3. **Given** the account is converted, **When** the conversion completes, **Then** it is recorded in the administrator audit log.

---

### Edge Cases

- A manager is also deleted: they are removed as manager; if no manager remains, administrators and service-account administrators are notified.
- A service account has no manager left through other changes: the account stays usable but administrators and service-account administrators are notified.
- A service account is deleted: its tokens, pairing codes and delivery log are removed; its files follow the normal account-deletion rules.
- A token is used after its account is disabled but before the disable has taken effect in a cache: the token must still be refused on its next use.
- The delivery address is changed while a delivery is being retried: the retry goes to the newest address, and the previous token keeps working until a delivery succeeds.
- A delivery endpoint redirects: redirects are followed up to three times; after that the attempt fails and is logged.
- A delivery endpoint is slow: each attempt times out after 10 seconds and is logged as failed.
- Two rotations or deliveries for the same account overlap: at most one new token is outstanding per account at a time.
- A device sends the same scan twice because of a network retry: each arrival is saved; a duplicate is not silently dropped (name collision handling applies).
- A person's badge number is shared between two profiles: the device must refuse ambiguous identification rather than guess.
- A person's chosen Scans folder is deleted or renamed: the next scan falls back to `/Scans` and creates it if needed.
- A person has no access to their own Scans folder: the scan is refused and the device shows a clear error.
- The instance turns service accounts off: existing tokens are refused; no new tokens, pairings or deliveries are issued.
- Rotation or delivery is turned off instance-wide: no automatic rotation happens; manual tokens keep working until expiry.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts**

- **FR-001**: Administrators and delegated service-account administrators MUST be able to create a service account with an account name, display name, description and one or more managers (users and/or groups, with at least one user). (PRD FR-1)
- **FR-002**: A service account MUST have no password. Password sign-in, the login flow for devices and apps, and the password-reset flow MUST all refuse service accounts. (PRD FR-2)
- **FR-003**: Service accounts MUST be visibly marked as such in the account list, which MUST offer a filter for them. They MUST also appear in sharing search with their display name and description. (PRD FR-3)
- **FR-004**: Managers MUST be able to add and remove the account's group memberships using the group picker of the sharing dialog, which offers only groups the instance allows sharing with. Administrators MUST be able to do the same from the account list. (PRD FR-4)
- **FR-005**: Each manager MUST be notified when they are named for an account and when they are removed.
- **FR-006**: Only administrators and managers of a given account MUST be able to change that account; service-account administrators MUST be able to see all service accounts. Each check MUST happen on the server before the change is made.

**Tokens**

- **FR-007**: Managers and administrators MUST be able to issue a token with a name, a scope (default: everything the account can reach) and an expiry no later than the instance maximum lifetime. (PRD FR-5)
- **FR-008**: The token value MUST be shown only once, at creation. (PRD FR-6)
- **FR-009**: The token list MUST show name, scope, created by, created at, expires at, last used, last IP, and the device name for paired tokens. (PRD FR-6)
- **FR-010**: Renewing a token MUST set its expiry to now plus its lifetime. Revoking a token MUST make it unusable immediately. (PRD FR-7)
- **FR-011**: An integration MUST be able to rotate its own token using the existing app-password rotation. A rotated token MUST start a new lifetime. (PRD FR-8)
- **FR-012**: Each token MUST expire at the end of its lifetime, and managers MUST be notified seven days before expiry. (PRD §6.7, §12)

**Pairing**

- **FR-013**: A manager MUST be able to create a pairing code of six digits, valid for seven days, for 1 to 50 devices (default 1). (PRD FR-9)
- **FR-014**: A device MUST be able to pair by sending the account name, the code and a device name. On success it MUST receive its own token with the account's default scope and maximum lifetime, listed under its device name. (PRD FR-10)
- **FR-015**: A pairing code MUST allow five wrong attempts. After the fifth, it MUST be used up and the managers MUST be notified. (PRD FR-11)
- **FR-016**: A used-up or expired code MUST be replaceable with one action. (PRD FR-11)
- **FR-017**: Concurrent pairing requests for the same code MUST NOT pair more devices than the code allows.
- **FR-018**: Pairing MUST NOT be blocked for a whole network address after a wrong code; the per-code limit of FR-015 is the protection instead. (PRD §8.2)

**Delivery and rotation**

- **FR-019**: A service account MUST have at most one delivery address. Managers MUST be able to set it. An integration MUST be able to set it with its own token. (PRD FR-12)
- **FR-020**: When a delivery address is set, Nextcloud MUST rotate each token of the account every 30 days and send the new token to the address, including its identifier and expiry. (PRD FR-13)
- **FR-021**: Any 2xx response MUST count as a successful delivery. Failed deliveries MUST be retried with backoff for 24 hours, and the previous token MUST keep working until a delivery succeeds. (PRD FR-14)
- **FR-022**: Managers MUST be able to send a test delivery that happens immediately. (PRD FR-14)
- **FR-023**: Every delivery attempt MUST be logged with time, address, response status, duration and the first 4 KB of the response body. (PRD FR-15)
- **FR-024**: Delivery MUST be allowed to reach addresses on the customer's private network, and MUST follow up to three redirects. Each attempt MUST time out after 10 seconds. (PRD §8.3)
- **FR-025**: Managers MUST be notified when delivery has failed for 24 hours. (PRD §12)

**Scan to me**

- **FR-026**: Managers MUST be able to turn Scan to me on or off per account and choose who may receive scans: everyone on the instance (default) or selected groups. (PRD FR-16)
- **FR-027**: With Scan to me on, a token of the account MUST be able to upload a file into a person's Scans folder, list the five most recent files there with previews, and download a listed file for printing again. (PRD FR-17)
- **FR-028**: Each person MUST be able to choose their Scans folder in Files settings, from any folder in their own files. The default `/Scans` MUST be created on the first delivery. (PRD FR-18)
- **FR-029**: A device MUST identify a person by username or by a badge number stored in the person's profile. A new profile field *Badge number* MUST be editable by the person and by administrators, and MUST be private by default. (PRD FR-19)
- **FR-030**: A device MUST NOT be able to identify a person whose badge number matches more than one profile; such a scan MUST be refused.
- **FR-031**: Uploads MUST be recorded in Activity against the service account. (PRD §8.4)
- **FR-032**: The five-scan listing and the download for printing MUST only ever return files in the identified person's Scans folder.

**Lifecycle and administration**

- **FR-033**: Disabling an account MUST reject every token of that account immediately. (PRD FR-20)
- **FR-034**: Deleting a service account MUST delete its tokens, pairing codes and delivery log. Its files MUST follow the normal account-deletion rules. (PRD FR-20)
- **FR-035**: When a manager's own account is deleted, the manager MUST be removed from the account. If no manager is left, administrators and service-account administrators MUST be notified. (PRD FR-21)
- **FR-036**: Administrators MUST have an admin settings section for service accounts with: enable service accounts (on by default for new installs and upgrades); maximum token lifetime (default 90 days, range 7 to 365); who can be a manager (everyone by default, or selected groups); and delivery (on by default, can be turned off instance-wide). (PRD §11)
- **FR-037**: Administrators MUST be able to convert an existing account into a service account in place, from the account list and from the command line. Conversion MUST keep files, shares, group memberships and existing app passwords, and MUST remove the account's password. (PRD §11)
- **FR-038**: The following MUST be recorded in the administrator audit log: account created, deleted, converted or disabled; managers changed; group membership changed; token issued or revoked; pairing succeeded or failed; delivery address changed. (PRD §12)
- **FR-039**: The following MUST be recorded in Activity for the account and its managers: token issued, renewed, revoked or rotated; device paired; pairing code used up; group added or removed; delivery address changed; delivery failed for 24 hours; account disabled. (PRD §12)
- **FR-040**: The feature MUST be usable in every place where a user or account is shown: the account list, the sharing dialog, Personal settings for managers, and the device-facing endpoints. (PRD §6.2)

### Key Entities

- **Service account**: a non-personal account with a name, display name, description, a *Service* marker, a Scan to me setting and a set of managers. It has no password and is used only through tokens.
- **Manager**: a user or group named as responsible for one service account. Managers are ordinary users, not administrators.
- **Service token**: a credential of a service account with a name, scope, creator, creation time, expiry, lifetime, last used time and last IP. It may be linked to the device it was paired with.
- **Pairing code**: a six-digit code for one service account, with an expiry, a device capacity, a count of devices paired, a count of wrong attempts and a state (active, used up, expired, exhausted).
- **Delivery address**: the single URL that receives new tokens for a service account, with who set it (a user or a token).
- **Delivery log entry**: one delivery attempt with time, address, status, duration and a response excerpt.
- **Badge number**: a private profile field that lets a device identify a person.
- **Scans folder preference**: each person's chosen folder for Scan to me deliveries, defaulting to `/Scans`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An administrator or delegated person can create a service account with a manager in under 2 minutes.
- **SC-002**: Every credential that can act as a service account is listed on that account's page with its last-used time and last IP, and can be revoked from there.
- **SC-003**: After an account is disabled, 100% of its tokens are refused on their next use.
- **SC-004**: A device is paired with a pairing code in under 1 minute from the moment the installer starts entering the code.
- **SC-005**: With 20 devices pairing with the same code at the same time, no more devices are paired than the code allows.
- **SC-006**: A pairing code is used up after exactly five wrong attempts, and the managers are notified.
- **SC-007**: A rotated token is delivered to the configured address within 5 minutes of rotation when the address is reachable, and the old token keeps working until that delivery succeeds.
- **SC-008**: 100% of delivery attempts appear in the delivery log with their status and response excerpt.
- **SC-009**: A scan sent by a device for an allowed person appears in that person's Scans folder, and the person can see it among their last five scans on the device.
- **SC-010**: 100% of scans for people outside the allowed group, or for unknown or ambiguous identities, are refused and leave no file behind.
- **SC-011**: An existing shared account converted in place keeps working for all of its existing app passwords and devices, and its password sign-in is refused afterwards.
- **SC-012**: Managers receive their token-expiry notice seven days before each token expires.

## Assumptions

- **Target release and scope**: This specification covers everything in the PRD for Nextcloud 36. Printing, a Files-app "Send to copier" action, per-device icons, converting a service account back into a personal account, federation and OAuth2 client-credentials are out of scope.
- **Open questions from PRD §14 (decided here)**:
  - Q1 *Service badge in sharing search*: shown both in the account list and in sharing-dialog search results, as the PRD design leaning suggests.
  - Q2 *Per-device icons*: not in Nextcloud 36; a single generic icon is used in the token list.
  - Q3 *Print again in Files app*: not in Nextcloud 36; it is available only on the device.
  - Q4 *Localised Scans folder name*: the default stays `/Scans` for all languages in Nextcloud 36, so that devices and integrations never depend on a locale; localisation can follow once the translation team has advised.
- **Identity on devices and privacy**: A device identifies a person by username or badge number only, without a password, as the PRD requires. Anyone who knows a username or holds a badge number can therefore make a device show that person's last five scans and print them. This is accepted because the device is in a shared, supervised location, and the scan list is limited to five files. Managers and administrators are expected to keep Scan to me restricted to groups where the device is not in a controlled area. This is the main residual risk of the feature and is flagged for the security review.
- **Maximum lifetime and rotation**: A token's lifetime is the instance maximum lifetime (default 90 days) unless a shorter one is chosen. Automatic rotation runs every 30 days for accounts with a delivery address; the two lifetimes are independent.
- **Default scope**: The default scope of a new token and of a paired device is "everything this account can reach", using the token-scope picker shipped in Nextcloud 34 without changing how scopes work.
- **Pairing protection**: Pairing is protected per code (five wrong attempts), not per network address, because all devices of a site share one public address.
- **Delivery addresses**: Delivery addresses are typically on the customer's private network, so private addresses are allowed by default when delivery is on. Instances that do not want this can turn delivery off instance-wide.
- **Existing features reused**: Shares, groups, quotas, Files, Activity, notifications, the sharing dialog's group picker, the token-scope picker, the existing app-password rotation endpoint and the administrator audit log are reused unchanged for service accounts.
- **Existing accounts**: Accounts converted into service accounts keep their existing app passwords; those are not replaced automatically.
- **Notifications and email**: The seven-day expiry warning is sent both as a notification and by email, as the PRD requires; users without email get the notification only.
- **Badge number**: The badge number is an identifier, not a secret, and is stored as a private profile field.
- **Language**: Interface and notification text are translatable; only the folder name `/Scans` is fixed.
