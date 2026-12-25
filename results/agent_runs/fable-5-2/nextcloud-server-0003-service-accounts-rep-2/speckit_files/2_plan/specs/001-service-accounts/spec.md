# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Service Accounts (Draft v0.5, last updated 8 December 2026, target Nextcloud 36). A non-personal account type that is created by an administrator and owned by named managers, has no password and works only through expiring, scopable, revocable service tokens, can be connected to devices with a short pairing code, can have its tokens rotated automatically and pushed to the integration that uses them, and can deliver scans to the person standing at the device (\"Scan to me\")."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account owned by a team (Priority: P1)

An instance admin or a service-account admin (someone the admin delegated the *Service accounts* settings section to) creates a non-personal account with an account name, display name, description and at least one named manager. The account is clearly marked as a service account wherever accounts are listed, has no password, and can never sign in interactively. The named managers are told that they now look after it.

**Why this priority**: Everything else builds on the account type. On its own it already replaces "ordinary account with a shared password in a spreadsheet" with an account that has a known owner and cannot be signed in to.

**Independent Test**: Create a service account with one manager; confirm it shows with a *Service* badge and filter in the Accounts list, that the manager is notified, and that every interactive sign-in route refuses it.

**Acceptance Scenarios**:

1. **Given** a service-account admin on the *Service accounts* settings page, **When** they enter account name `warehouse-scanners`, a display name, a description and pick Tomasz as manager, **Then** the account is created, appears in the Accounts list with a *Service* badge, and Tomasz receives "You manage the service account Warehouse scanners".
2. **Given** a service account, **When** anyone tries to sign in as it on the login page, through a client login flow, with a passwordless method, or requests a password reset for it, **Then** the attempt is refused with the same generic response an unknown account would get.
3. **Given** the create form, **When** no individual user is named as manager, or a named manager is not allowed by the *Who can be a manager* policy, **Then** creation is refused with a clear message.
4. **Given** an ordinary user who is neither admin, service-account admin nor manager, **When** they try to list, view or create service accounts through any route, **Then** they are refused.
5. **Given** any user in the sharing dialog, **When** they search for the service account, **Then** it is found with its display name, description and *Service* badge and can be shared with like any account, subject to the instance's existing sharing-search restrictions.

---

### User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

A manager opens *Personal settings → Service accounts*, picks an account they manage, and issues a token with a name, a scope and an expiry. The token is shown once. The token list shows who created each token, when it expires, and when and from where it was last used. Managers renew a token with one click before it expires, revoke it immediately, or disable the whole account to stop every credential at once.

**Why this priority**: Tokens are the only way a service account can do anything; without them the account is inert. Expiry plus renewal is how the customer makes sure someone looks at each integration at least once per lifetime.

**Independent Test**: As a manager, issue a token, use it from a file-sync client, watch last-used update, renew it, revoke it, and confirm the client is cut off; then disable the account and confirm all remaining tokens are rejected.

**Acceptance Scenarios**:

1. **Given** a manager on the account page, **When** they issue a token named "CI export job" with the default scope, **Then** the token is displayed exactly once and the list shows name, scope, created by, created at, expires at, last used and last address.
2. **Given** the maximum token lifetime is 90 days, **When** a manager requests an expiry beyond 90 days, **Then** the request is refused or capped at 90 days.
3. **Given** a token that expires in 7 days, **When** the daily check runs, **Then** every manager receives a notification and an email naming the token and its expiry date, with a *Renew* action; neither contains the token.
4. **Given** a token, **When** a manager clicks *Renew*, **Then** its expiry becomes now plus its lifetime (never more than the current maximum).
5. **Given** a token, **When** a manager clicks *Revoke*, **Then** it stops working immediately, including any earlier secret kept alive for a pending delivery.
6. **Given** a token past its expiry, **When** it is used, **Then** it is rejected, however often it was rotated in the meantime.
7. **Given** a user who manages account A but not account B, **When** they try to view, renew or revoke a token of account B by guessing its identifier, **Then** they are refused and nothing about the token is revealed.
8. **Given** an account with several tokens, **When** a manager or admin disables the account, **Then** every credential of the account is rejected, open pairing codes stop working, and rotation, delivery and Scan to me stop.
9. **Given** a service token, **When** it is used to manage service accounts (issue tokens, create pairing codes, change groups or managers), **Then** it is refused; only signed-in people can do these things.

---

### User Story 3 - Give the account access to the team's folders (Priority: P2)

A manager sees, under **Access**, the folders shared directly with the account and its group memberships. They add the account to one of their own team's groups so everything shared with that group reaches the account, without asking each folder owner to share again and without a ticket to IT.

**Why this priority**: A token is only useful once the account can reach something. Direct sharing already works with Story 1; group membership removes the per-folder effort for teams.

**Independent Test**: As a manager who belongs to `Warehouse Hall 3`, add the account to that group and confirm a token of the account can reach a folder shared with the group; confirm the manager cannot add the account to a group they do not belong to.

**Acceptance Scenarios**:

1. **Given** a manager who is a member of `Warehouse Hall 3`, **When** they add the account to that group, **Then** folders shared with the group become reachable by the account's tokens and the change appears in Activity and the audit log.
2. **Given** a manager who is not a member of `Finance`, **When** they try to add the account to `Finance`, **Then** the group is not offered in the picker and a direct request is refused.
3. **Given** any manager or admin, **When** they try to add a service account to the administrators group or give it any administrative role, **Then** it is refused.
4. **Given** an instance admin in the Accounts list, **When** they add or remove a service account's membership of any non-administrative group, **Then** the change is applied.
5. **Given** a manager, **When** they remove the account from a group, **Then** the account's tokens lose access to what was shared with that group.

---

### User Story 4 - Pair a device with a short code (Priority: P2)

A manager clicks *Pair a device* and gets a 6-digit code valid for 7 days for a chosen number of devices. An installer, who never learns a password, types the server address, the account name and the code on the device. The device receives its own token named after the device, and it appears in the token list.

**Why this priority**: Devices with keypads are the largest group of shared accounts today, and a per-device token is what makes a leak traceable and revocable. It depends on Stories 1 and 2.

**Independent Test**: Create a code for 2 devices, pair two simulated devices, confirm each got its own named token, confirm a third device is refused, and confirm five wrong codes use the code up and notify the managers.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they create a pairing code for 3 devices, **Then** a 6-digit code is shown once (and can be printed on a setup sheet), valid 7 days.
2. **Given** a valid code, **When** a device submits account name, code and device name, **Then** it receives its own token, the token appears in the list with the device name, and the managers are told a device was paired.
3. **Given** a code for 3 devices, **When** 10 devices submit the correct code at the same moment, **Then** exactly 3 receive tokens.
4. **Given** a code, **When** wrong codes are submitted, however many arrive in parallel, **Then** at most 5 wrong tries are ever evaluated; after the fifth the code is used up, the correct code no longer works, and managers are notified.
5. **Given** an unknown account name, an account with no active code, a disabled account, or a wrong code, **When** a device tries to pair, **Then** the answer is the same in each case and does not reveal which applied.
6. **Given** a used-up or expired code, **When** a manager clicks *Replace*, **Then** a new code is issued and the old one stays unusable.
7. **Given** somebody sending pairing attempts at many accounts or codes, **When** the volume exceeds normal installer behaviour, **Then** attempts are slowed or refused, while a few mistyped codes from a site sharing one network address do not block that site's other devices.

---

### User Story 5 - Convert an existing shared account (Priority: P3)

An instance admin converts an existing `scanner@`-style account into a service account in place, naming its managers. The account keeps its files, shares, group memberships and existing app passwords so devices keep working, but its password and every other way of signing in are removed, and its old credentials become visible and time-limited.

**Why this priority**: This is the migration path for the accounts customers already have; it is not needed for new accounts.

**Independent Test**: Convert a local account that has a password, an open browser session and two app passwords; confirm the session ends, sign-in is refused, the app passwords still work and appear on the account page as legacy credentials with an expiry.

**Acceptance Scenarios**:

1. **Given** an existing local account, **When** an instance admin converts it (from the Accounts list or the command line) and names a manager, **Then** it becomes a service account that keeps its files, shares and group memberships, and the manager is notified.
2. **Given** the converted account, **When** conversion completes, **Then** its password, open browser sessions, remembered logins, two-factor and passwordless sign-in methods are gone.
3. **Given** the converted account had app passwords, **When** a manager opens the account page, **Then** each appears as a *legacy credential* with last-used details, can be revoked, and has been given an expiry no later than the maximum token lifetime from the day of conversion.
4. **Given** an account that is an administrator, holds any delegated administrative role, is the admin performing the conversion, or is not a local account, **When** conversion is attempted, **Then** it is refused with the reason.
5. **Given** a service-account admin (not an instance admin), **When** they try to convert an account, **Then** it is refused.

---

### User Story 6 - Automatic rotation with delivery to the integration (Priority: P3)

A manager sets a delivery destination for the account (for example a scanner hub on the customer's network). From then on every token of the account is rotated every 30 days and the new secret is sent to the destination. If the destination is down, sending is retried for 24 hours and the old secret keeps working meanwhile. Every attempt is logged so integrators can see what their endpoint answered.

**Why this priority**: Removes technician visits for fleets of devices, but only matters to customers with a central hub and needs Stories 1 and 2 first.

**Independent Test**: Set an approved delivery destination, send a test delivery, force a rotation, confirm the endpoint received the new secret, the old one stopped working after delivery, and the log shows the attempt.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they enter a delivery destination on the public internet using an encrypted connection, **Then** it is saved, shown on the account page with who set it, and managers are notified of the change.
2. **Given** a manager, **When** they enter a destination on a private, loopback or otherwise internal address that the instance admin has not approved, **Then** it is refused and no request is ever sent to it.
3. **Given** an instance admin has approved `scanhub.rk.lan` as a delivery destination, **When** a manager sets a destination on that host, **Then** it is accepted.
4. **Given** an integration using its own token, **When** it registers a delivery destination, **Then** the destination is recorded as *pending*, managers are notified, and no token is sent there until a manager or admin approves it.
5. **Given** a delivery destination is active, **When** a token's last rotation is more than 30 days ago, **Then** a new secret is generated and sent with the token's identifier and expiry date; the token's expiry date does not change.
6. **Given** a rotation whose delivery keeps failing, **When** 24 hours of retries have passed, **Then** the undelivered secret is discarded, the old secret remains valid until the token's own expiry, and managers are notified.
7. **Given** a delivery succeeded, **When** the old secret is used, **Then** it is rejected.
8. **Given** a destination that answers with a redirect to a different host, **When** delivery is attempted, **Then** the token is not sent to the other host and the attempt is logged as failed.
9. **Given** a manager clicks *Send test delivery*, **Then** a sample message that contains no real token is sent immediately and the result appears in the log.
10. **Given** delivery attempts were made, **When** a manager views the delivery log, **Then** each shows time, destination, response status, duration and up to the first 4 KB of the response with any token value removed.

---

### User Story 7 - Scan to me (Priority: P3)

At a shared copier that uses a service account with *Scan to me* turned on, a person identifies themselves with their username or badge number, sees their name on the screen, and scans. The document lands in their own Scans folder. The copier then shows the scans it just delivered for them so they can see it arrived and print one again.

**Why this priority**: The most-requested Files idea, but it is the part with the greatest reach into other people's files and depends on Stories 1, 2 and usually 4.

**Independent Test**: Turn on Scan to me for an account, upload a PDF for a person with a device token, confirm it appears in that person's Scans folder with an Activity entry, that the device can list and re-download it shortly afterwards, and that the device cannot reach anything else in the person's files.

**Acceptance Scenarios**:

1. **Given** Scan to me is on and Dr. Aydin may receive scans, **When** the copier submits a PDF for her username, **Then** the file is stored in her Scans folder (created if missing), she sees "Ward B copiers scanned *Referral_2027-01-20.pdf* to your Scans folder" in Activity, and the copier is told her display name.
2. **Given** a file of the same name exists, **When** a scan is delivered, **Then** the new file gets a suffix and nothing is overwritten.
3. **Given** a person has pointed their Scans folder at `/Documents/Referrals`, which also holds other documents, **When** the copier asks for that person's recent scans, **Then** it receives at most the 5 newest files that this same device delivered within the recent-scans window, and none of the other documents.
4. **Given** a file identifier for a document the device did not deliver itself, or delivered longer ago than the recent-scans window, **When** the device requests it for *Print again*, **Then** it is refused.
5. **Given** Scan to me is off for the account, the person is outside the account's *who can receive* setting, has opted out, is disabled, is a service account, or does not exist, **When** the device submits a scan, **Then** it is refused with the same answer in each case.
6. **Given** a badge number that belongs to exactly one person, **When** the device submits `badge:<number>`, **Then** the scan is delivered to that person; no two people can hold the same badge number.
7. **Given** the person's storage is full, or the file is too large or not an allowed document type, **When** the device submits it, **Then** it is refused with a reason the device can show.
8. **Given** a person in Files settings, **When** they choose a Scans folder, **Then** only folders inside their own files in which they may create files are accepted.

---

### Edge Cases

- A manager's own account is deleted: they are removed as manager. If no manager is left, instance admins and service-account admins are notified; tokens keep working until they expire, and only admins can act on the account until a manager is named.
- A manager stops being eligible (disabled, removed from the managing group, or no longer covered by *Who can be a manager*): they lose all management abilities at once; tokens they created keep working and still show who created them.
- The service account is deleted: its tokens, legacy credentials, pairing codes, delivery destination, undelivered secrets, delivery log and manager assignments are removed, so a later account with the same name inherits nothing. Its files follow normal account-deletion rules.
- The admin lowers the maximum token lifetime: existing expiry dates stay; renewals and new tokens use the new maximum.
- A token expires without renewal: it is rejected, stays listed as expired for 30 days so it can be renewed, then is removed.
- The feature is turned off instance-wide: service accounts stay but their credentials, pairing, delivery and Scan to me stop working until it is turned on again; the admin is warned before confirming.
- Somebody who knows an account name deliberately burns a pairing code with five wrong tries: managers are notified and replace it; repeated attempts are throttled (Story 4, scenario 7).
- A device name or account description contains markup or very long text: it is length-limited and always shown as plain text.
- A delivery endpoint echoes the received token in its response: the token is removed before the response excerpt is stored.
- The delivery destination is changed or removed while a delivery is pending: the pending secret is discarded and never sent to the new destination without a fresh rotation.
- A person's chosen Scans folder was deleted, moved, or is no longer writable: the scan goes to the default Scans folder and the person is told.
- A scan's file name contains path separators or reserved names: it is reduced to a safe file name inside the Scans folder.
- A service account is named as recipient of a scan, as a manager, or tries to receive a badge number: refused.
- Accounts provided by an external directory: they cannot be created as or converted into service accounts.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts and roles**

- **FR-001**: Instance admins and service-account admins MUST be able to create a service account with account name, display name, description and managers (individual users and/or groups, including at least one individual user).
- **FR-002**: Service accounts MUST be recognisable as such in the Accounts list (badge and filter) and in sharing-dialog search results (display name, description, badge); sharing search MUST keep honouring the instance's existing search restrictions.
- **FR-003**: A service account MUST have no password and MUST be refused on every interactive sign-in route: login page, client login flows, password reset, passwordless and remembered logins, and any single-sign-on mapping to the same account name. Refusals MUST NOT reveal that the account exists or is a service account.
- **FR-004**: A service token MUST NOT be usable to open a web session, to create further credentials for the account, or to perform any service-account management action.
- **FR-005**: A service account MUST NOT be an administrator, hold any delegated administrative role, be a manager of a service account, or be a Scan-to-me recipient.
- **FR-006**: Only instance admins and service-account admins may create service accounts, change their managers, or see all service accounts. Only instance admins may delete or convert them and set instance policies.
- **FR-007**: Managers MUST be existing, enabled, personal accounts that satisfy the *Who can be a manager* policy. Members of a managing group are managers for as long as they are members.
- **FR-008**: Managers MUST be able to see and look after only the accounts they manage. Every management action MUST be checked on the server, before it is carried out, against the acting person's current role for the specific account that owns the affected token, code, destination or setting.
- **FR-009**: Actions that create or widen access (issue or renew a token, create a pairing code, change groups, set or approve a delivery destination, change Scan to me, change managers, convert, re-enable) MUST require a signed-in person who has recently re-confirmed their identity.
- **FR-010**: Managers MUST be notified when they become or stop being a manager, and existing managers MUST be notified when the manager list changes.

**Access**

- **FR-011**: The account page MUST show what is shared directly with the account and its group memberships.
- **FR-012**: Managers MUST be able to add the account to, and remove it from, groups that the manager is a member of and that the instance allows sharing with. Instance admins MUST be able to do so for any non-administrative group.

**Tokens**

- **FR-013**: Managers and instance admins MUST be able to issue tokens with a name, a scope (using the existing token scopes, default *Everything this account can reach*) and an expiry no later than the maximum token lifetime.
- **FR-014**: A token's secret MUST be shown only once, at creation, and MUST NOT be retrievable afterwards or appear in notifications, emails, Activity, logs or audit records.
- **FR-015**: The token list MUST show name, scope, created by, created at, expires at, last used, last address, and the device name for paired tokens.
- **FR-016**: *Renew* MUST set a token's expiry to now plus its lifetime, capped by the current maximum; *Revoke* MUST make the token and any earlier secret of it unusable immediately.
- **FR-017**: Every service credential MUST have an expiry, and an expired credential MUST be rejected. Only a renewal by a manager or admin may move an expiry later.
- **FR-018**: An integration MUST be able to rotate its own token and receive a new secret. Rotation, whether requested by the integration or automatic, MUST keep the token's scope and expiry unchanged.
- **FR-019**: Managers MUST receive a notification and an email 7 days before a token expires, with a one-click *Renew*.

**Pairing**

- **FR-020**: Managers and instance admins MUST be able to create a pairing code: 6 unpredictable digits, valid 7 days, for 1–50 devices (default 1), with the scope paired devices will receive (default: the account's default scope). The code is shown once. An account has at most one active code; creating a new one retires the previous one.
- **FR-021**: A device MUST be able to pair without signing in by presenting account name, code and device name, and on success receive its own token with the code's scope and the maximum lifetime.
- **FR-022**: A code MUST stop working after 5 wrong tries, after its device count is reached, after it expires, or when the account is disabled. These limits MUST hold exactly under any number of simultaneous requests.
- **FR-023**: Pairing answers MUST NOT distinguish between unknown account, no active code, disabled account and wrong code.
- **FR-024**: Pairing attempts MUST be throttled per account and across the instance in addition to the per-code limit, in a way that does not lock out a whole site sharing one network address after a few mistyped codes.
- **FR-025**: Managers MUST be notified when a device is paired and when a code is used up, and MUST be able to replace a used-up or expired code with one click.

**Delivery and rotation**

- **FR-026**: A service account MUST have at most one delivery destination. Managers and instance admins set it on the account page.
- **FR-027**: A delivery destination MUST use an encrypted connection and MUST NOT point to a private, loopback, link-local or otherwise internal address, unless its host is on a list of approved delivery hosts maintained by instance admins. For approved hosts the admin MAY also allow unencrypted connections.
- **FR-028**: Destination rules MUST be enforced when the destination is saved and again at every sending attempt, against the address actually contacted. Redirects MUST only be followed (at most 3) to the same host; otherwise the attempt fails.
- **FR-029**: An integration MAY register a delivery destination with its own token; it MUST stay pending, and receive nothing, until a manager or instance admin approves it. Managers MUST be notified of every pending registration and every change of destination.
- **FR-030**: While a destination is active, the system MUST rotate each of the account's tokens every 30 days and send the token identifier, new secret and expiry date to the destination. The account page MUST make clear that all of the account's tokens are sent there.
- **FR-031**: Delivery MUST count as successful on any success response. Failures MUST be retried with increasing pauses for 24 hours; each attempt MUST give up after 10 seconds.
- **FR-032**: The previous secret MUST keep working until delivery succeeds and MUST stop working once it has. If delivery has not succeeded after 24 hours, the new secret MUST be discarded and managers notified. A previous secret MUST never outlive the token's expiry, revocation or the account being disabled.
- **FR-033**: Undelivered secrets MUST be stored protected and removed after delivery, abandonment, revocation or a change of destination.
- **FR-034**: *Send test delivery* MUST send a sample message without any real secret, only to the active destination, and MUST be rate-limited.
- **FR-035**: Every delivery attempt MUST be logged with time, destination, response status, duration and at most the first 4 KB of the response body, with token values removed. The response excerpt MUST be visible only to the account's managers and instance admins.
- **FR-036**: Instance admins MUST be able to turn delivery off for the whole instance.

**Self-service for integrations**

- **FR-037**: With its own token an integration MUST be able to read its own account's name and its own token's details, register a delivery destination (FR-029), trigger a test delivery (FR-034) and read the delivery log's time, status and duration. It MUST NOT see other tokens, managers' personal details or response excerpts, and MUST NOT reach any other account.

**Scan to me**

- **FR-038**: Managers MUST be able to turn Scan to me on or off per service account and choose who can receive scans: everyone on the instance (default) or selected groups. Instance admins MUST be able to turn Scan to me off or restrict it to groups for the whole instance.
- **FR-039**: Every person MUST be able to opt out of receiving scans.
- **FR-040**: Only tokens whose scope includes Scan to me may use it; a token restricted to other scopes MUST NOT gain it.
- **FR-041**: A device MUST identify the recipient by username or by badge number, and MUST receive back only the recipient's display name. Unknown, ineligible and opted-out recipients MUST get the same refusal. Recipient lookups MUST be rate-limited per token.
- **FR-042**: A scan MUST be stored in the recipient's Scans folder under a safe file name, never overwrite an existing file, respect the recipient's storage quota and permissions on that folder, and be limited to an admin-configurable maximum size and to common scan document types.
- **FR-043**: A device MUST be able to list, with thumbnails, and download for *Print again* only scans that the same device token delivered to that recipient within the recent-scans window (at most 5). It MUST NOT be able to list, read, change or delete anything else in a person's files.
- **FR-044**: People MUST be able to choose their Scans folder in Files settings from folders inside their own files where they may create files; the choice MUST be re-checked at each delivery, with fallback to the default folder `/Scans`, which is created on first delivery.
- **FR-045**: Each delivered scan MUST appear in the recipient's Activity, attributed to the service account.
- **FR-046**: Profiles MUST gain a *Badge number* field that is private by default, never published outside the instance, not searchable in user search, and unique across the instance. Admins can set it; people can set their own only if the instance admin allows it.

**Lifecycle and conversion**

- **FR-047**: Managers and instance admins MUST be able to disable a service account, which rejects every credential of it and stops pairing, rotation, delivery and Scan to me. An account disabled by an admin can only be re-enabled by an admin.
- **FR-048**: Deleting a service account MUST remove its tokens, legacy credentials, pairing codes, delivery destination, undelivered secrets, delivery log and manager assignments.
- **FR-049**: When a manager's account is deleted they MUST be removed as manager; if no manager remains, instance admins and service-account admins MUST be notified.
- **FR-050**: Instance admins MUST be able to convert an existing local, non-administrative account into a service account from the Accounts list and the command line, naming at least one manager, after a confirmation that states the managers will gain access to everything the account can reach.
- **FR-051**: Conversion MUST keep files, shares, group memberships and existing app passwords, and MUST remove the password, open sessions, remembered logins and all other sign-in methods.
- **FR-052**: After conversion, existing app passwords MUST be listed on the account page as legacy credentials with last-used details, be revocable, receive an expiry no later than the maximum token lifetime from conversion, and trigger the same expiry notifications as tokens.

**Policies**

- **FR-053**: A delegable *Service accounts* administration section MUST offer: enable service accounts (default on), maximum token lifetime (default 90 days, 7–365), who can be a manager (default everyone), delivery on/off (default on), approved delivery hosts (default none), Scan to me availability, and whether people may edit their own badge number (default off).

**Activity, notifications and audit**

- **FR-054**: Activity for the service account and its managers MUST record: token issued, renewed, revoked, rotated; device paired; pairing code used up; group added or removed; delivery destination registered, approved or changed; delivery abandoned after 24 hours; Scan to me settings changed; account disabled or re-enabled.
- **FR-055**: The audit log MUST record, with the acting person or token: account created, deleted, converted, disabled, re-enabled; managers changed; group membership changed; token issued, renewed, revoked; pairing success and failure; delivery destination registered, approved or changed; Scan to me settings changed; refused management attempts.
- **FR-056**: No Activity entry, notification, email, log or audit record may contain a token secret, a pairing code or a delivery message body.

### Key Entities

- **Service account**: A non-personal account with account name, display name, description, enabled state and the marker that it is a service account. Owns files and receives shares like any account; has no password.
- **Manager assignment**: Links a service account to a user or group that looks after it.
- **Service token**: A credential of a service account with name, scope, creator, creation and expiry dates, lifetime, last use, optional device name and the pairing code it came from, and time of last rotation. Legacy credentials of converted accounts are shown alongside.
- **Pairing code**: A short-lived code for a service account with creator, expiry, scope, device allowance, devices paired so far, wrong tries and state (active, used up, expired, replaced).
- **Delivery destination**: Where an account's rotated secrets are sent, with who set it, when, and whether it is active or pending approval.
- **Delivery attempt**: A log record of one sending attempt: time, destination, token, status, duration, response excerpt.
- **Approved delivery host**: An admin-maintained entry permitting delivery to an internal host, optionally without encryption.
- **Scan-to-me setting**: Per service account: on/off and who can receive. Per person: Scans folder and opt-out.
- **Scan delivery**: Record that a given device token delivered a given file to a given person at a given time; the basis for "recent scans" and *Print again*.
- **Badge number**: A unique, private profile value identifying a person at a device.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can create a service account with a manager in under 2 minutes, and the manager can issue a first working token in under 1 minute, without help from IT.
- **SC-002**: An installer with a setup sheet connects a device in under 1 minute without knowing any password.
- **SC-003**: 100% of interactive sign-in attempts for service accounts are refused, on every sign-in route.
- **SC-004**: 100% of credentials able to act as a service account are listed on its page with last-use details and can be revoked there; disabling an account cuts off all of them within 1 minute.
- **SC-005**: No service credential remains usable beyond the maximum token lifetime without a manager or admin having renewed it.
- **SC-006**: Across any number of simultaneous pairing attempts, a code never yields more tokens than its device allowance and never accepts a correct code after its fifth wrong try.
- **SC-007**: A manager can never give a service account access that the manager does not have a right to grant: in testing, 0 attempts to add administrative roles or non-member groups succeed.
- **SC-008**: In testing, 0 delivery requests reach an internal address that an admin has not approved, including via redirects or name changes after saving.
- **SC-009**: At least 95% of automatic rotations are delivered within 24 hours on instances with a reachable destination, with no interruption for the device.
- **SC-010**: A scan appears in the recipient's own Scans folder within 30 seconds of the device submitting it, and a device can never retrieve a file it did not itself deliver within the recent-scans window.
- **SC-011**: Within two releases, support tickets about integrations broken by shared-password changes or staff departures fall by at least 50% from the Q3 2026 baseline of 38 per quarter.
- **SC-012**: At design partners, at least half of the accounts previously identified as shared or technical are service accounts within 6 months of upgrade.

## Assumptions

### Decisions that differ from the PRD

Each of these replaces a PRD statement that, as written, would let one persona gain access the PRD's own goals say they should not have. They are the items most worth reviewing with the PRD authors.

- **Rotation does not extend a token's life (PRD FR-8, FR-13).** The PRD says rotation "starts a new lifetime". That contradicts goal G4 and §11 ("a manager has to renew it … someone looks at every integration at least once a quarter"): a token rotated every 30 days, by itself or by the system, would never expire, and a stolen token could keep itself alive indefinitely. Here only renewal by a manager or admin moves the expiry (FR-017, FR-018).
- **Managers add the account only to their own groups (PRD FR-4).** "All groups the instance allows sharing with" would let any manager put the account into any group, including administrators, issue a token and read everything shared with that group. Managers are limited to groups they belong to; admins handle others; service accounts can never be administrators (FR-005, FR-012).
- **Internal delivery destinations need admin approval; redirects stay on the same host (PRD §8.3).** Allowing any manager or token holder to make the server call arbitrary internal addresses, follow redirects and show the response would let ordinary users read internal services through the server. Customers' LAN hubs remain supported through the admin's approved-host list, which may also permit unencrypted connections for those hosts (FR-027, FR-028).
- **A destination registered by a token needs approval (PRD FR-12, §8.5).** Otherwise one leaked device token could redirect every future token of the account to an attacker (FR-029).
- **Response excerpts are scrubbed and shown only to managers and admins (PRD FR-15, §8.5).** Tokens see time, status and duration (FR-035, FR-037).
- **Pairing is throttled beyond the per-code limit and answers uniformly (PRD §8.2).** The per-code limit alone allows unlimited guessing across accounts and replacement codes, and lets the endpoint confirm which account names exist. The PRD's concern about sites sharing one address is kept as a constraint on the throttling (FR-023, FR-024).
- **Recent scans and *Print again* cover only what the same device just delivered (PRD FR-17, §8.4).** A username or badge number typed on a keypad does not prove who is standing there, and people may point their Scans folder at a folder full of other documents. Listing "the 5 newest files in the folder" would let anyone at a copier see and print a colleague's documents (FR-043). Verifying the person at the device (PIN or badge tap) is a recommended follow-up.
- **Badge numbers are unique and admin-set by default (PRD FR-19).** If people could freely set their own, someone could claim a colleague's number and receive their scans (FR-046).
- **Conversion is limited to instance admins and non-administrative local accounts, and legacy app passwords get an expiry (PRD §11).** Otherwise a delegated admin could take over any person's account by converting it, a converted administrator would become a token-only admin run by an ordinary manager, and never-expiring unlisted credentials would contradict goals G3–G5 (FR-050–FR-052).
- **People can opt out of Scan to me, and admins can restrict it (PRD FR-16).** With "everyone" as default, any manager could otherwise let a device write into any person's files with no way for that person to decline (FR-038, FR-039).

### Other assumptions

- The recent-scans window is 15 minutes after delivery.
- Scans are limited to PDF, JPEG, PNG and TIFF, and to 100 MB by default.
- Expired tokens stay listed and renewable for 30 days. Delivery-log entries are kept for 90 days.
- Managers cannot change the manager list; only admins and service-account admins can.
- Service-account admins can create accounts, name managers, see all accounts and disable them, but manage tokens, pairing, delivery and Scan to me only for accounts they are a manager of. Instance admins can do everything.
- Turning the feature off stops service credentials from working rather than leaving them active.
- Service accounts exist only as local accounts of the instance; accounts from external directories are not supported.
- Token scopes work exactly as they do today; this feature only uses them.
- PRD open questions are resolved as: the *Service* badge is shown in both the Accounts list and sharing search; per-device icons are deferred; "Send to copier" from the Files app is out of scope; the default Scans folder is named `Scans` in all languages for this release.
- Out of scope, as in the PRD: federation, the OAuth2 client-credentials flow, printing itself, and converting a service account back into a personal account.
- Usage figures (accounts per instance, paired vs manual tokens, time to first pairing, delivery success, scans per day) can be derived from the records this feature keeps; no new telemetry channel is assumed.
- Documentation (admin manual, installer pairing guide, integrator page) is delivered alongside the feature but specified separately.
