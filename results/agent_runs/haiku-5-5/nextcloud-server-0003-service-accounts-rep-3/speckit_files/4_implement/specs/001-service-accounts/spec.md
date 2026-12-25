# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Service Accounts (Draft v0.5, Nextcloud 36)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account with named managers (Priority: P1)

An administrator, or a person the administrator delegated the Service accounts settings to, creates an account that is not a person (for example `warehouse-scanners`). They give it a name, a display name, a description, and at least one manager who is an ordinary user. The account has no password. It appears in the Accounts list with a visible *Service* marker, and the managers are notified that they now look after it.

**Why this priority**: Every other capability depends on a service account existing with a clear owner. It is the foundation of the feature and the main answer to "nobody owns these accounts".

**Independent Test**: As an administrator, create a service account with one manager. Confirm it appears in the Accounts list with the *Service* marker and a filter that shows only service accounts, that the manager received a notification, and that no password can be set or used to sign in.

**Acceptance Scenarios**:

1. **Given** an administrator on the Accounts settings page, **When** they create an account with name, display name, description and one manager user, **Then** the account exists, is marked as a service account, and the manager receives a notification.
2. **Given** a member of a delegated service-account admin group, **When** they create a service account, **Then** it is created; a member of that group without admin rights cannot change instance-wide policies.
3. **Given** a service account exists, **When** anyone tries to sign in with its name and any password through the login page, **Then** the sign-in is refused.
4. **Given** a service account creation form, **When** the submitter leaves out all managers, **Then** creation is refused and the form asks for at least one user manager.

---

### User Story 2 - Manage the account's folder access through groups (Priority: P1)

A manager of a service account adds it to the groups that hold the folders the team uses, using the same group picker as the sharing dialog. Every folder already shared with those groups becomes reachable by the service account, without asking each folder owner to share again. Managers can also remove those memberships. Administrators can do the same from the Accounts list.

**Why this priority**: The team lead's ability to give access without a ticket to IT is the main reason the feature exists (Corvin Logistics). Without it, the account has no useful folder access.

**Independent Test**: As a manager, add a service account to a group that already has a shared folder. Confirm the service account can see and use that folder, then remove the group and confirm access is lost.

**Acceptance Scenarios**:

1. **Given** a manager of a service account and a group that has a folder shared with it, **When** the manager adds the service account to that group, **Then** the service account can access the folder with its tokens.
2. **Given** a service account that is a member of a group, **When** a manager removes it from the group, **Then** access granted only through that group is lost.
3. **Given** a user who is not a manager or administrator of the service account, **When** they try to change its group memberships, **Then** the change is refused.
4. **Given** the group picker, **When** a manager opens it, **Then** it lists the same groups that the instance allows for sharing.

---

### User Story 3 - Issue, renew, revoke and review tokens (Priority: P1)

A manager issues a named token for the service account, chooses what it can reach using the existing token-scope picker (default: everything the account can reach), and an expiry up to the instance maximum. The token value is shown once. The account page lists every credential of the account, with name, scope, who created it, when it was created, when it expires, when it was last used, and from which IP address. A manager can renew a token (new lifetime starting now) or revoke it immediately. A manager or administrator can disable the whole account, which stops every token at once.

**Why this priority**: Tokens are the only credentials a service account has (no passwords). Visibility and the ability to cut access are the core security promise of the feature.

**Independent Test**: Issue two tokens for an account, use one of them to sign in to file access, then revoke it and confirm the next request with it fails. Disable the account and confirm the other token also fails.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they issue a token named "CI export job" with the default scope and an expiry within the instance maximum, **Then** the token value is displayed once and the token appears in the account's list with all required fields.
2. **Given** a token that is about to be used, **When** it is revoked, **Then** every later request using it is refused.
3. **Given** a token that was issued with an expiry, **When** its expiry passes, **Then** requests with it are refused until a manager renews it.
4. **Given** a token that is nearly expired, **When** a manager renews it, **Then** its expiry becomes now plus the token's lifetime.
5. **Given** an account with several tokens, **When** a manager disables the account, **Then** all of its tokens are refused, and re-enabling the account does not restore revoked tokens.
6. **Given** a token request with an expiry beyond the instance maximum, **When** the manager submits it, **Then** the expiry is capped at the maximum or the request is refused with a clear message.
7. **Given** a token expiring in 7 days, **When** the reminder time is reached, **Then** each manager of the account receives a notification and an email asking whether to renew.

---

### User Story 4 - Connect a device with a pairing code (Priority: P1)

A manager creates a pairing code for a service account. Nextcloud shows a 6-digit code valid for 7 days, for a chosen number of devices (1 to 50, default 1). The installer types the server address, the account name and the code on the device, and optionally a device name. The device receives its own token, named after the device, which appears in the account's token list. The installer never sees a password.

**Why this priority**: Copiers, scanners and handhelds are the largest group of design partners and the main reason to avoid shared passwords. A code that works days after it was created is a core requirement.

**Independent Test**: Create a pairing code for two devices. Pair one device with it and confirm it receives a token named after the device. Pair a second device and confirm the code is then used up for further attempts.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they create a pairing code for one device, **Then** a 6-digit code is shown that is valid for 7 days.
2. **Given** a valid unused code, **When** a device submits the account name, the code and a device name, **Then** the device receives a token with the account's default scope and the maximum lifetime, named after the device, and the token appears in the account's list with the device name.
3. **Given** a code created for N devices, **When** N devices have paired with it, **Then** further pairing attempts with that code are refused.
4. **Given** a valid code, **When** 5 wrong codes have been submitted against it, **Then** the code is used up, any further attempt with it is refused even if it is correct, and each manager is notified.
5. **Given** a used-up or expired code, **When** a manager selects "replace code", **Then** a new code is issued in one step.
6. **Given** a pairing attempt from an address where many other devices of the same site have just paired, **When** a device submits a wrong code, **Then** other devices from the same address are not blocked by this attempt.
7. **Given** several devices submitting the same valid code at the same moment, **When** the code allows N devices, **Then** no more than N devices are paired with it.

---

### User Story 5 - Rotate tokens automatically and deliver them to an integration (Priority: P2)

A manager or the integration sets a delivery address for the account. From then on, Nextcloud rotates every token of the account every 30 days and sends each new token to that address. The integration (for example a scanner hub) passes the token on to the devices that use it. Until a new token has been delivered, the previous token keeps working. Delivery is retried for 24 hours on failure. Managers can send a test delivery and can see a log of every delivery attempt with its time, address, HTTP status, duration and the start of the response.

**Why this priority**: Automatic rotation removes the need for a technician to visit each device (Rheinfeld Kliniken, 140 copiers). It is important but depends on tokens and pairing existing first.

**Independent Test**: Set a delivery address pointing at a test receiver, trigger a rotation, and confirm the receiver gets the new token, the old token keeps working until delivery succeeds, and the delivery log shows the attempt.

**Acceptance Scenarios**:

1. **Given** a service account with a delivery address, **When** 30 days have passed since its last rotation, **Then** every token of the account is replaced with a new one, which starts a new lifetime, and each new token is sent to the delivery address.
2. **Given** the delivery address does not answer successfully, **When** delivery fails, **Then** Nextcloud retries with increasing waits for 24 hours, and the previous token stays valid until a delivery succeeds.
3. **Given** a delivery that has been failing for 24 hours, **When** the time limit is reached, **Then** the managers are notified and the previous token is not kept valid beyond its original expiry.
4. **Given** the delivery address answers with any 2xx status, **When** delivery completes, **Then** the delivery counts as successful.
5. **Given** the delivery address answers with a redirect, **When** delivery is attempted, **Then** redirects are followed up to 3 times before failing.
6. **Given** a manager, **When** they select "send test delivery", **Then** a sample payload is sent immediately and the result appears in the delivery log.
7. **Given** an integration holding a valid token, **When** it sets the delivery address with that token, **Then** the address is saved, and a manager sees that it was set by an integration.
8. **Given** an integration, **When** it rotates its own token, **Then** it receives a new token with a new lifetime, and the old token stops working.

---

### User Story 6 - Scan to me: deliver scans to the person at the device (Priority: P2)

A manager turns on *Scan to me* for a service account and chooses who may receive scans: everyone on the instance (default) or selected groups. A person at the device identifies themselves on the device keypad with their username or badge number. The device uploads the scan into that person's Scans folder. The device can then show that person's five most recent scans with thumbnails, and the person can choose one to print again on that device. Each person chooses their Scans folder in their Files settings; it defaults to `/Scans`, which is created on the first delivery. The badge number is a profile field, editable by the person and by administrators.

**Why this priority**: This is the top-voted Files request and removes the manual sorting of scans. It depends on tokens and on the account type, so it follows them.

**Independent Test**: Turn on Scan to me for an account, set a person's Scans folder, have a device upload a file for that person by username and by badge number, then list and download it.

**Acceptance Scenarios**:

1. **Given** Scan to me is on with "everyone" as recipients, **When** a device uploads a file for an existing user, **Then** the file is stored in that user's Scans folder and the upload is recorded in Activity for the user and the service account.
2. **Given** a person who changed their Scans folder to `/Documents/Referrals`, **When** a scan is delivered for them, **Then** it lands in that folder.
3. **Given** a person's Scans folder does not exist yet, **When** the first scan is delivered, **Then** the default folder is created and the scan is stored there.
4. **Given** a file name that already exists in the folder, **When** a scan is delivered, **Then** it is stored under a new name and the existing file is not overwritten.
5. **Given** a device identifying a person by badge number, **When** the number matches a profile's badge number, **Then** the scan goes to that person; **When** no profile matches, **Then** the upload is refused with a message the device can show.
6. **Given** Scan to me restricted to groups, **When** a person outside those groups is identified, **Then** the upload is refused.
7. **Given** a device, **When** it asks for the person's five most recent scans, **Then** it receives up to five files with name, size, date and a thumbnail, newest first.
8. **Given** a file listed on the device, **When** it is requested for print again, **Then** the file content is returned to the device; the device does the printing.
9. **Given** a person's badge number in their profile, **When** the person has the Private visibility default, **Then** the number is not visible to other ordinary users.

---

### User Story 7 - Convert an existing shared account in place (Priority: P2)

An administrator converts an existing account (such as `scanner@` or `backup@`) into a service account. The account keeps its files, shares, group memberships and existing app passwords, so devices that already use it keep working. The account's password is removed. The same is possible from the command line. The team then moves the devices to paired tokens at its own pace.

**Why this priority**: Most customers already have such accounts. Without conversion, adoption requires a big-bang migration, which the design partners cannot do during the beta.

**Independent Test**: Take an existing account with a shared folder, a group membership and an app password. Convert it, then confirm the app password still works, the folder and group access remain, and password sign-in is refused.

**Acceptance Scenarios**:

1. **Given** an existing account with files, shares, groups and app passwords, **When** an administrator converts it, **Then** all of those remain usable and the password is removed.
2. **Given** a conversion, **When** it completes, **Then** at least one manager must be named during conversion; the conversion is recorded in the admin audit log.
3. **Given** an administrator, **When** they run the command-line conversion with a manager, **Then** the result matches the web conversion.

---

### Edge Cases

- What happens when the last manager of a service account is deleted from the instance? Admins and service-account admins are notified; the account stays active until they name a new manager.
- What happens when a manager is removed as a user while they are the only manager? The same notification applies, and no action is taken on the account's tokens.
- How does the system handle a token whose lifetime is shortened by a lower instance maximum? Existing tokens keep their expiry until they are next renewed; renewal then applies the new maximum.
- What happens when a service account is disabled while a delivery is pending? The pending delivery is cancelled and no new token is sent.
- What happens when a device submits a pairing code for an account that is disabled, deleted or not a service account? The request is refused with the same generic message used for a wrong code, so the response does not reveal which accounts exist.
- What happens when the same pairing code is used by many devices in parallel? No more devices than the code allows are paired.
- What happens when a delivery URL points at a local network address? It is allowed, because scanner hubs and backup servers normally sit on the customer network.
- What happens when a scan arrives for a person whose Scans folder is inside a folder they can no longer access? The upload is refused and the device receives an error; nothing is written elsewhere.
- What happens when a Scan to me upload is interrupted? No partial file is left visible in the person's Scans folder.
- What happens when a person's badge number is shared by two profiles? Badge numbers must be unique; the second assignment is refused.
- What happens when the instance disables service accounts after some already exist? Existing tokens stop working, and the accounts stay listed and can be re-enabled by an administrator.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts**

- **FR-001**: Administrators and members of a delegated service-account admin group MUST be able to create a service account with an account name, display name, description and one or more managers (ordinary users or groups, with at least one user).
- **FR-002**: A service account MUST NOT have a password, and MUST NOT be able to sign in interactively through the login page, the login flow for apps, or the password-reset flow.
- **FR-003**: Service accounts MUST be visibly marked as service accounts in the Accounts list, which MUST offer a filter for them.
- **FR-004**: Service accounts MUST be findable in the sharing dialog by display name and description, and the sharing dialog MUST show the service marker and description.
- **FR-005**: Managers MUST be able to add and remove the account's group memberships with the sharing dialog's group picker; administrators MUST be able to do the same from the Accounts list.
- **FR-006**: Only administrators, delegated service-account admins and the account's managers MUST be able to view or change a service account's settings, managers, tokens, devices and group memberships. These permission checks MUST run on the server before any change is made.

**Tokens**

- **FR-007**: Managers and administrators MUST be able to issue a token with a name, a scope chosen from the existing token-scope picker (default: everything the account can reach), and an expiry up to the instance's maximum token lifetime.
- **FR-008**: A token's value MUST be shown exactly once, at creation.
- **FR-009**: The token list MUST show for each token: name, scope, who created it, creation time, expiry time, last-used time, last IP address, and the device name for paired tokens.
- **FR-010**: Managers and administrators MUST be able to renew a token, which sets its expiry to now plus its lifetime, and to revoke a token, which MUST take effect immediately.
- **FR-011**: Managers and administrators MUST be able to disable a service account; while disabled, every token of the account MUST be refused. Re-enabling MUST NOT restore revoked tokens.
- **FR-012**: An integration holding a token MUST be able to rotate its own token through the existing app-password rotation. Rotation MUST return a new token that starts a new lifetime, and the old token MUST stop working.
- **FR-013**: Seven days before a token expires, each manager MUST receive a notification and an email.

**Pairing**

- **FR-014**: Managers and administrators MUST be able to create a pairing code of 6 digits, valid for 7 days, for 1 to 50 devices (default 1). A pairing code MUST be stored only in a form that cannot be read back.
- **FR-015**: A device MUST be able to pair by providing the account name, the code and a device name, without an existing session or password. On success it MUST receive its own token with the account's default scope and maximum lifetime, named after the device.
- **FR-016**: A pairing code MUST refuse further attempts after 5 wrong submissions; the code is then used up, and each manager MUST be notified.
- **FR-017**: A used-up or expired pairing code MUST be replaceable by a manager in one step.
- **FR-018**: Pairing MUST NOT be blocked by the instance's IP-based brute-force protection, so that many devices behind one public address can pair at the same time. Protection for pairing MUST come from the per-code limit in FR-016.
- **FR-019**: A pairing code MUST NOT pair more devices than it allows, even when many devices submit it at the same time.
- **FR-020**: Pairing requests for accounts that are disabled, deleted, or not service accounts MUST receive the same generic refusal as a wrong code.

**Delivery and rotation**

- **FR-021**: A service account MUST be able to have one delivery address, set by a manager, an administrator, or an integration holding one of the account's tokens.
- **FR-022**: When a delivery address is set, Nextcloud MUST rotate every token of the account every 30 days and send each new token, with its identifier and expiry, to that address. Each rotated token starts a new lifetime.
- **FR-023**: Delivery MUST count as successful on any 2xx response. Redirects MUST be followed up to 3 times. Failed deliveries MUST be retried with increasing waits for 24 hours.
- **FR-024**: Until a new token has been delivered successfully, the previous token MUST remain valid. After 24 hours of failed delivery, the managers MUST be notified, and the previous token MUST NOT remain valid beyond its original expiry.
- **FR-025**: Managers MUST be able to send a test delivery, which MUST send a sample payload immediately and MUST NOT rotate any token.
- **FR-026**: Every delivery attempt MUST be logged with time, address, HTTP status, duration and the first 4 KB of the response body, and the log MUST be visible to managers and to the integration.
- **FR-027**: Delivery to an address on the local network MUST be allowed.
- **FR-028**: Changes to the delivery address MUST be recorded in the account's activity and in the admin audit log, with whether a person or an integration made the change.

**Scan to me**

- **FR-029**: Managers MUST be able to turn Scan to me on or off for each service account, and to choose who may receive scans: everyone on the instance (default) or selected groups.
- **FR-030**: With Scan to me on, a service account's tokens MUST be able to upload a file into a person's Scans folder, list that person's five most recent files with name, size, date and a preview, and download one of those files by its identifier.
- **FR-031**: A person's Scans folder MUST be chosen by that person in their Files settings, may be any folder in their own files, and defaults to `/Scans`, which MUST be created at the first delivery.
- **FR-032**: When a file name already exists in the target folder, the delivered file MUST be stored under a new name, and the existing file MUST NOT be overwritten.
- **FR-033**: A device MUST identify a person by username or by the badge number in the person's profile. Badge numbers MUST be unique across the instance.
- **FR-034**: A new profile field, Badge number, MUST be editable by the person and by administrators, and its default visibility MUST be Private.
- **FR-035**: A scan delivered to a person MUST be recorded in the person's activity and in the service account's activity, naming the service account.
- **FR-036**: An upload that does not complete MUST NOT leave a partial file visible in the person's Scans folder.
- **FR-037**: Scan to me MUST refuse uploads for people outside the account's allowed recipients, and for accounts where it is off.

**Lifecycle**

- **FR-038**: Deleting a service account MUST delete its tokens, pairing codes and delivery log. Its files MUST follow the normal account-deletion rules.
- **FR-039**: When a manager's own account is deleted, that person MUST be removed as manager. If an account would have no manager left, administrators and delegated service-account admins MUST be notified.
- **FR-040**: Administrators MUST be able to convert an existing account into a service account, keeping its files, shares, group memberships and existing app passwords, and removing its password. Conversion MUST be possible from the Accounts list and from the command line, and MUST require at least one manager.

**Settings and rollout**

- **FR-041**: Administrators MUST be able to turn the feature on or off instance-wide; it MUST be on for new installations and for upgrades.
- **FR-042**: Administrators MUST be able to set the maximum token lifetime, between 7 and 365 days, default 90 days.
- **FR-043**: Administrators MUST be able to limit who can be a manager, to everyone (default) or selected groups.
- **FR-044**: Administrators MUST be able to turn delivery off instance-wide. When delivery is off, no token is rotated or sent.
- **FR-045**: The following MUST be recorded in the admin audit log: account created, deleted, converted or disabled; managers changed; group membership changed; token issued or revoked; pairing succeeded or failed; delivery address changed.
- **FR-046**: Managers MUST receive activity entries for token issued, renewed, revoked or rotated; device paired; pairing code used up; group added or removed; delivery address changed; delivery failing for 24 hours; account disabled.
- **FR-047**: The service-account admin settings section MUST be delegable to groups in the same way as other administration sections.

### Key Entities

- **Service account**: A non-personal account. Has an account name, display name, description, a state (active or disabled), Scan to me settings, a delivery address (optional) and a flag marking it as a service account. Behaves like an ordinary account for files, sharing and groups.
- **Manager**: A user (or a group of users) named as responsible for one service account. Receives notifications and can manage that account's tokens, devices, groups and settings.
- **Service token**: A credential that lets a device or integration act as a service account. Has a name, scope, lifetime and expiry, creator, creation and last-used times, last IP, and optionally the device it was paired to. Its value is shown once.
- **Pairing code**: A short-lived 6-digit code that lets a set number of devices obtain their own tokens. Has an expiry, a device limit, a count of devices paired, a count of wrong attempts, and a state (active, used up, expired, or fully used).
- **Delivery address**: The URL to which new tokens are sent for a service account, with who set it and when.
- **Delivery log entry**: One attempt to deliver a token: time, address, HTTP status, duration and the start of the response.
- **Scans folder**: A folder chosen by each person, into which scans are delivered for them.
- **Badge number**: A unique number in a person's profile, used by devices to identify that person.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An administrator can create a service account with a manager in under 2 minutes.
- **SC-002**: A manager can connect a device using a pairing code in under 1 minute from the moment the installer starts entering the code.
- **SC-003**: 100% of attempts to sign in to a service account with a password, through the login page or the app login flow, are refused.
- **SC-004**: After a manager revokes a token or disables the account, 100% of later requests with the affected tokens are refused.
- **SC-005**: A pairing code allowing N devices never pairs more than N devices, even under 50 simultaneous submissions.
- **SC-006**: Within one hour of the 30-day rotation becoming due, 99% of tokens for accounts with a reachable delivery address have been delivered to it.
- **SC-007**: A person who scans at a device sees the scan in their chosen Scans folder within 30 seconds of the device finishing the upload.
- **SC-008**: Every delivery attempt, token issue, revocation and pairing event can be found in the account's list or log without an administrator's help.
- **SC-009**: 90% of service accounts converted from existing accounts keep all their existing devices working without any change on the device side on the day of conversion.
- **SC-010**: At least 90% of design-partner pilot managers complete "create token" and "pair a device" without assistance in their first session.

## Assumptions

- The product requirements document is the source of truth for scope. Its system design, API and data model sections (sections 8 to 10) are implementation guidance and are deliberately left out of this specification; they belong to the planning step.
- Token scopes shipped in Nextcloud 34 are used as they are, with "Everything this account can reach" as the default scope. Changing scope semantics is out of scope.
- The existing app-password rotation behaviour is extended, not replaced: rotation by an integration starts a new lifetime, as described in FR-012.
- Open question 1 (Service badge in sharing search): the badge is shown both in the sharing dialog search results and in the Accounts list, following the design leaning in the PRD.
- Open question 2 (per-device icon set in the token list): not part of this release. Tokens show the device name only.
- Open question 3 (*Print again* in the Files app, "Send to copier"): out of scope for this release. *Print again* is available only on the device.
- Open question 4 (localised default Scans folder name): the default folder name stays `/Scans` in this release. Localisation is left to a follow-up after translation review.
- A service account is a user account; federation and OAuth2 client-credentials are out of scope, as stated in the PRD non-goals.
- Converting a service account back into a personal account is out of scope.
- Delivery addresses are typically on the customer's own network; the instance administrator is trusted to set the instance-wide delivery policy (FR-044).
- Scan to me defaults to everyone on the instance, because copiers serve whole buildings; administrators who need narrower access use the group option (FR-029).
- Pairing codes are kept only in a non-readable form (FR-014). The per-code attempt limit (5) combined with 6 digits and a 7-day validity is accepted as the protection for pairing, because IP-based blocking would affect whole sites (FR-018).
- The 24-hour delivery window and 30-day rotation interval are fixed values in this release; only the maximum token lifetime and the feature switches are configurable.
- Design-partner beta customers (Rheinfeld Kliniken, Corvin Logistics, Stadtwerke Lindau, Aldergate Architects) are used for validation from 14 January 2027; the feature freeze is 18 February 2027.
- Existing user, group, sharing, quota, file and activity behaviour is reused unchanged for service accounts.
