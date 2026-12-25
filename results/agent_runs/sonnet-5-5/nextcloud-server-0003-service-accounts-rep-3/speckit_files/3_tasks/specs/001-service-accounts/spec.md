# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Service Accounts PRD (v0.5): a non-personal, passwordless account type owned by named managers, working only through expiring, scoped, revocable service tokens; with device pairing codes, automatic token rotation and delivery to an integration, and a 'Scan to me' flow that delivers scans into the scanning person's own Scans folder."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and own a service account (Priority: P1)

An administrator (or a person the administrator has delegated the Service accounts section to) creates a non-personal account, gives it a display name and description, and names the people who manage it. Managers, who are ordinary users, can then look after the account without being administrators. The account has no password, can never sign in interactively, and is clearly marked as a service account wherever accounts are listed or searched.

**Why this priority**: Everything else builds on the account type and on ownership by named managers. It alone replaces the "shared password in a spreadsheet nobody owns" problem.

**Independent Test**: Create an account as an administrator, name a manager, then confirm the account shows a Service badge, the manager is notified and sees the account in their personal settings, and every interactive sign-in path refuses the account.

**Acceptance Scenarios**:

1. **Given** a service-account admin, **When** they create `warehouse-scanners` with a display name, description and manager Tomasz, **Then** the account appears in the Accounts list with a Service badge and Tomasz is notified "You manage the service account Warehouse scanners".
2. **Given** a service account exists, **When** anyone attempts to sign in to the web interface, complete a browser-based device login flow, or request a password reset for it, **Then** each attempt is refused and no session is created.
3. **Given** a person types part of the service account's name, display name or description in the sharing dialog, **When** results are shown, **Then** the account is found, shows the Service badge and its description, and a folder can be shared with it like with any account.
4. **Given** an ordinary user who is not a manager of the account, **When** they try to view or change it, **Then** access is denied.
5. **Given** a create request with no individual user as manager (only groups, or none), **When** it is submitted, **Then** it is rejected with a clear message.
6. **Given** the instance policy limits who may be a manager to selected groups, **When** someone outside those groups is named manager, **Then** the request is rejected.

---

### User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

A manager gives the account access to what it needs by adding it to groups (using the same group picker as the sharing dialog) and issues named, scoped tokens with an expiry. Tokens are shown once. The account page lists every credential that can act as the account, with where it is used and when it was last used, and each can be renewed or revoked. Managers are reminded before tokens expire.

**Why this priority**: Tokens are the only credential a service account has; without them the account is useless. Expiry and one-place revocation deliver the security goals.

**Independent Test**: As a manager, add the account to a group, issue a token limited to a scope, use it from a client, see last-used details update, renew it, revoke it, and confirm the client is rejected.

**Acceptance Scenarios**:

1. **Given** a manager on the account page, **When** they add the account to a group they are allowed to share with, **Then** folders shared with that group become reachable by the account; removing the group removes that access.
2. **Given** a manager creating a token, **When** they choose a name, a scope (default "Everything this account can reach") and an expiry within the instance maximum, **Then** the token secret is shown exactly once and the token appears in the list with name, scope, created by, created at, expires at, last used and last IP.
3. **Given** a requested expiry longer than the instance maximum lifetime, **When** the token is created, **Then** the request is rejected.
4. **Given** a token expiring in 7 days, **When** the reminder time is reached, **Then** every manager receives a notification and an email offering renewal; one click on Renew gives the token a new full lifetime.
5. **Given** a token that has expired and was not renewed, **When** a client uses it, **Then** the client is rejected.
6. **Given** a token, **When** a manager revokes it, **Then** it stops working immediately and the revocation is recorded.
7. **Given** a service token, **When** the integration rotates its own token through the standard rotation facility, **Then** it receives a new token and the new token has a fresh full lifetime.
8. **Given** an account that already had app passwords before it became a service account, **When** a manager opens the account page, **Then** those credentials are listed alongside service tokens, flagged as having no managed lifetime, and can be revoked.
9. **Given** a manager or admin, **When** they disable the account, **Then** every token of the account is rejected until the account is enabled again; enabling restores them (unexpired ones only).

---

### User Story 3 - Pair a device with a short code (Priority: P2)

A manager generates a six-digit pairing code, valid for seven days and for a chosen number of devices (1 to 50). The installer types the server address, the account name and the code on the device. The device receives its own named token, which appears in the token list. Wrong guesses are limited per code so that devices behind one shared network address are never collectively blocked.

**Why this priority**: Makes onboarding of copiers and handhelds possible without anyone handling long secrets; it is the primary ask of two design partners.

**Independent Test**: Create a code for 3 devices, pair 3 devices in parallel with it, confirm a fourth is refused, confirm each token carries the device name, then verify five wrong guesses use the code up and notify managers.

**Acceptance Scenarios**:

1. **Given** a valid code for N devices, **When** a device submits the account name, the code and a device name, **Then** it receives a new token with the account's default scope and the maximum lifetime, named after the device.
2. **Given** a code for 1 device, **When** two devices submit it simultaneously, **Then** exactly one succeeds.
3. **Given** a code for 50 devices, **When** 50 devices pair in parallel, **Then** all succeed and no more than 50 are ever paired.
4. **Given** a code, **When** five wrong codes are submitted for the account, **Then** the code is used up, managers are notified, and even the correct code is then refused.
5. **Given** a used-up or expired code, **When** a manager chooses Replace, **Then** a new code is created in one step and the old one stays invalid.
6. **Given** many devices at one site sharing one network address, **When** one installer mistypes a code, **Then** other devices at that site can still pair with the correct code.
7. **Given** an unknown account name or a wrong code, **When** a device submits it, **Then** the response does not reveal whether the account exists.

---

### User Story 4 - Scan to me (Priority: P2)

At a shared copier using a service account, a person identifies themselves with their username or badge number and scans. The document lands in that person's own Scans folder, the device can show the person's five most recent scans with thumbnails, and the person can ask for one again so the device can reprint it. Managers decide whether everyone or only selected groups may receive scans. People choose their own Scans folder in Files settings and may store a badge number in their profile.

**Why this priority**: The most requested Files idea (412 votes), and the main value for the hospital partner. It depends on the account type and tokens only.

**Independent Test**: Enable Scan to me on an account, send a file as that account for a person, and confirm it appears in their Scans folder with an activity entry; list and re-fetch it; confirm a person outside the allowed groups is refused.

**Acceptance Scenarios**:

1. **Given** Scan to me is on and a person has no Scans folder yet, **When** a device uploads a scan for their username, **Then** `/Scans` is created and the file stored there, and the person sees "Ward B copiers scanned Referral_2027-01-20.pdf to your Scans folder".
2. **Given** a person who chose `/Documents/Referrals` as their Scans folder, **When** a scan is delivered, **Then** it is stored there.
3. **Given** a file with the same name already exists, **When** a scan with that name arrives, **Then** the new file is stored under a distinct name and nothing is overwritten.
4. **Given** a device that identifies a person by badge number, **When** exactly one profile holds that number, **Then** the scan goes to that person; **When** no profile or more than one profile matches, **Then** the request is refused without saying which.
5. **Given** the account's receivers are limited to selected groups, **When** a scan is addressed to someone outside them, **Then** it is refused and nothing is stored.
6. **Given** Scan to me is off for the account, **When** a device calls any scan operation, **Then** it is refused.
7. **Given** a person with delivered scans, **When** the device asks for their latest scans, **Then** up to five most recent scans delivered by that service account are returned with name, size, time and a thumbnail.
8. **Given** a listed scan, **When** the device asks for it by identifier, **Then** the file content is returned; files not delivered by this account are never listed or returned.
9. **Given** a service token whose scope does not include Scan to me operations, or a token of an account without Scan to me, **When** it calls scan operations, **Then** it is refused.
10. **Given** a person who has not set a badge number, **When** it is edited, **Then** only that person and admins can edit it, it is private by default, and it must be unique across the instance.

---

### User Story 5 - Automatic rotation and delivery of tokens (Priority: P3)

An integrator (or a manager) registers a delivery URL for the account. From then on, tokens of the account are rotated every 30 days and the new token is posted to that URL. If the integration is down, delivery is retried for 24 hours and the old token keeps working until delivery succeeds. Every attempt is logged so integrators can see what their endpoint answered.

**Why this priority**: Removes manual re-keying of 140 copiers, but the account type works without it.

**Independent Test**: Register a URL pointing at a test receiver, force the rotation time, and confirm a payload with token id, token and expiry arrives, the log records it, and a failing receiver causes retries and a final failure notification after 24 hours.

**Acceptance Scenarios**:

1. **Given** a delivery URL and a token last rotated more than 30 days ago, **When** the rotation check runs, **Then** the token is replaced, its lifetime restarts, and a payload with token id, token and expiry is posted to the URL.
2. **Given** a delivery answered with any 2xx status, **When** it completes, **Then** delivery is successful and the previous secret stops working.
3. **Given** the endpoint is down or answers non-2xx, **When** delivery fails, **Then** it is retried with increasing delay for up to 24 hours, the old token keeps working meanwhile, and after 24 hours managers are notified and the failure recorded.
4. **Given** any delivery attempt including tests, **When** it finishes, **Then** a log entry records time, URL, HTTP status, duration and at most the first 4 KB of the response, visible to managers, admins and the integration itself.
5. **Given** a manager clicks Send test delivery, **When** it runs, **Then** a clearly marked sample payload (no real token) is sent immediately and logged.
6. **Given** an endpoint that redirects, **When** delivering, **Then** up to three redirects are followed and further redirects count as failure; each attempt times out after 10 seconds.
7. **Given** no delivery URL is registered yet, **When** an integration sets one with its own token, **Then** it is accepted, managers are notified and the change recorded; **When** a URL already exists, **Then** only a manager or admin can change it.
8. **Given** delivery is turned off instance-wide, **When** the rotation check runs, **Then** nothing is rotated or sent, and tokens simply expire normally.

---

### User Story 6 - Convert existing accounts and govern the feature (Priority: P3)

An administrator converts an existing account such as `scanner@` into a service account in place, naming a manager, either from the Accounts list or the command line. Files, shares, group memberships and existing app passwords remain, so devices keep working while the team migrates. Administrators also set instance policy: whether the feature is on, the maximum token lifetime (default 90 days, 7–365), who can be a manager, and whether delivery is allowed.

**Why this priority**: Adoption path for the existing installed base and the governance controls required by security-minded customers.

**Independent Test**: Convert an account with an app password, confirm the password is removed, the app password still works, the account is manageable; change the policies and confirm they apply.

**Acceptance Scenarios**:

1. **Given** an ordinary account with files, shares, groups and app passwords, **When** an admin converts it naming a manager, **Then** all of these are retained, the password is removed, and the account becomes a service account.
2. **Given** a converted account, **When** anyone tries to convert it back, **Then** no such option exists.
3. **Given** the feature is turned off, **When** anyone uses service-account features, **Then** management and pairing are unavailable, and existing service tokens are not silently changed. Interactive sign-in stays refused.
4. **Given** the maximum lifetime is lowered, **When** new tokens or renewals are made, **Then** they respect the new limit; existing tokens keep their expiry until renewed.
5. **Given** a service-account admin who is not an instance admin, **When** they open the section, **Then** they can create and see all service accounts but cannot change instance policies.

---

### User Story 7 - Lifecycle, activity and audit (Priority: P3)

Changes and uses of a service account are visible: managers and the account see activity for token, pairing, group, delivery and disable events; people see scans delivered to them; administrators get an audit trail. Account deletion and manager departure are handled safely.

**Why this priority**: Required for accountability, but builds on the other stories.

**Independent Test**: Perform each event, verify the activity, notification and audit entries; delete a manager and a service account and check the results.

**Acceptance Scenarios**:

1. **Given** the events listed in Requirements FR-032 to FR-034, **When** each occurs, **Then** the matching activity, notification and audit entries exist and contain no token secrets or pairing codes.
2. **Given** a manager's account is deleted, **When** deletion completes, **Then** they are removed as manager; **When** no manager remains, **Then** admins and service-account admins are notified.
3. **Given** a service account is deleted, **When** deletion completes, **Then** its tokens, pairing codes and delivery log are gone, its files follow normal account-deletion rules, and its tokens no longer work.

---

### Edge Cases

- A manager named through a group loses group membership: their manager rights end.
- Two codes exist for one account: only the newest active code is checked; creating a replacement invalidates older ones.
- A code is used on the last permitted device while a wrong guess arrives: counters stay consistent.
- Rotation happens while a device is using the old token: old secret works until delivery succeeds or the 24-hour window ends, then is invalidated.
- Delivery payload to a hub contains a secret over plain HTTP: allowed for private networks, but managers see a warning when the URL is not HTTPS.
- A token's maximum lifetime is 7 days: the reminder time is already passed at creation; the reminder is sent once at creation-plus-grace rather than immediately flooding.
- A badge number or username resembling another person's identifier: usernames take precedence only when explicitly addressed as username; badges are addressed with the `badge:` prefix.
- A person's chosen Scans folder is deleted, is a file, or is on read-only storage: the delivery is refused with an error the device can show, and nothing is lost silently.
- Very large uploads, or files exceeding the person's quota: refused with a clear error; no partial file remains.
- Account names that collide with existing users or groups: rejected.
- A service account is shared in a way that grants it re-sharing rights: governed by normal sharing rules.
- Unknown person at a copier: response indistinguishable from "not allowed" to avoid user enumeration.
- Interactive sign-in attempts through any other route (app password used as a web login, basic-auth session creation): refused.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts**

- **FR-001**: Instance admins and service-account admins MUST be able to create a service account with account name, display name, description and managers (users and/or groups, at least one individual user).
- **FR-002**: A service account MUST have no password; the login page, browser-based device login flows and password reset MUST refuse it, and no interactive web session can be created for it by any means.
- **FR-003**: Service accounts MUST show a Service badge and be filterable in the Accounts list, and MUST be findable in sharing search by display name and description, with the badge shown.
- **FR-004**: Managers MUST be able to add and remove the account's group memberships using the same group choices the sharing dialog allows; admins MUST be able to do the same from the Accounts list.
- **FR-005**: Account name uniqueness against existing users and groups MUST be enforced.
- **FR-006**: Managers MUST be notified when they are named as a manager.
- **FR-007**: Administrators MUST be able to convert an existing account in place (Accounts list or command line, naming at least one manager), retaining files, shares, group memberships and existing app passwords and removing the password. Conversion back is out of scope.

**Tokens**

- **FR-008**: Managers and admins MUST be able to issue tokens with name, scope (default "Everything this account can reach", using the existing token scope choices unchanged) and expiry up to the instance maximum lifetime.
- **FR-009**: A token secret MUST be displayed only once, at creation. The token list MUST show name, scope, created by, created at, expires at, last used, last IP and, for paired tokens, the device name.
- **FR-010**: Renew MUST set expiry to now plus the token's lifetime (not exceeding the current maximum); Revoke MUST remove the token immediately.
- **FR-011**: A token rotated by its holder through the standard rotation facility MUST receive a fresh full lifetime.
- **FR-012**: Every credential able to act as the service account (service tokens and any pre-existing app passwords) MUST be listed on the account page with last use, and be revocable there.
- **FR-013**: Managers MUST receive a notification and an email 7 days before a token expires, with one-click renewal.
- **FR-014**: Managers and admins MUST be able to disable and re-enable an account; while disabled every token is rejected.

**Pairing**

- **FR-015**: Managers and admins MUST be able to create a pairing code of 6 digits, valid 7 days, for 1–50 devices (default 1).
- **FR-016**: A device MUST be able to pair without a session by supplying account name, code and device name, and receive a token named after the device, with the account's default scope and the maximum lifetime.
- **FR-017**: A code MUST allow at most 5 wrong attempts, after which it is used up and managers are notified; a used-up or expired code MUST be replaceable in one step, and replacing invalidates earlier codes.
- **FR-018**: Pairing MUST NOT be blocked by network-address-based protection shared across devices; the per-code limit replaces it. Pairing MUST be correct under many simultaneous requests: never more devices than permitted, counters never lost.
- **FR-019**: Pairing responses MUST NOT reveal whether an account exists; codes MUST be stored only in non-reversible form and shown to managers only at creation.
- **FR-020**: Pairing attempts MUST additionally be rate limited per account (not per network address) so that guessing cannot be used to lock out legitimate pairing indefinitely without alerting managers.

**Delivery and rotation**

- **FR-021**: An account MUST support at most one delivery URL, settable by managers and admins, and by the integration with its own token only while no URL is set.
- **FR-022**: When a delivery URL is set and delivery is enabled, every token of the account MUST be rotated every 30 days with a fresh lifetime, and the new token delivered as a JSON payload containing token id, token and expiry.
- **FR-023**: Delivery MUST succeed on any 2xx answer, follow up to 3 redirects, time out after 10 seconds, and retry with increasing delay for 24 hours on failure; the previous token MUST keep working until delivery succeeds or the 24 hours end.
- **FR-024**: Managers MUST be able to send a test delivery containing a sample payload without a real token.
- **FR-025**: Every attempt MUST be logged (time, URL, status, duration, first 4 KB of response); the log MUST be readable by managers, admins and the calling integration only, and be removed with the account.
- **FR-026**: Delivery destinations on private networks MUST be permitted; the delivery URL MUST be an http or https address, and managers MUST be warned when it is not https. Every change of URL MUST notify managers.
- **FR-027**: Pending token secrets awaiting delivery MUST be stored encrypted and discarded once delivered or expired.
- **FR-028**: An integration MUST be able, with its own token, to read its account's details, set its delivery URL (FR-021), trigger a test delivery and read its delivery log, and nothing about other accounts.

**Scan to me**

- **FR-029**: Managers MUST be able to turn Scan to me on per account and choose who can receive scans: everyone (default) or selected groups.
- **FR-030**: With Scan to me, the account's tokens MUST be able to (a) store a file in a person's Scans folder, never overwriting existing files, (b) list the 5 most recent scans delivered by that account with thumbnails, (c) retrieve a listed scan by identifier. All three operations MUST check Scan to me is on, that the person is an allowed receiver, and that the token's scope permits them, before acting.
- **FR-031**: People MUST be able to choose any folder in their own files as their Scans folder (default `/Scans`, created on first delivery); the default name is not translated. The device MUST identify a person by username or by `badge:<number>`; the badge number is a new profile field, private by default, editable by the person and admins, and unique across the instance. Unknown persons, ambiguous badges and non-receivers MUST receive the same refusal.

**Activity, notifications, audit**

- **FR-032**: Activity MUST be recorded for managers and the account for: token issued/renewed/revoked/rotated, device paired, pairing code used up, group added/removed, delivery URL changed, delivery failed for 24 hours, account disabled/enabled. Each scan delivered MUST show in the receiving person's activity attributed to the service account's display name.
- **FR-033**: Managers MUST be notified of token expiry (7 days ahead), used-up pairing codes and failed deliveries.
- **FR-034**: The audit log MUST record account created/deleted/converted/disabled, managers changed, group membership changed, token issued/revoked, pairing success and failure, delivery URL changed. No log, activity or notification may contain token secrets or pairing codes.

**Lifecycle and policy**

- **FR-035**: Deleting a service account MUST delete its tokens, pairing codes and delivery log; files follow normal account deletion.
- **FR-036**: When a manager's account is deleted they MUST be removed as manager; if none remain, admins and service-account admins MUST be notified.
- **FR-037**: Admin settings (delegable to a group) MUST provide: enable service accounts (default on), maximum token lifetime (default 90 days, 7–365), who can be a manager (everyone by default, or selected groups), and delivery on/off (default on). Instance policy changes MUST be restricted to instance admins.
- **FR-038**: All management operations MUST check the caller's permission (admin, service-account admin, manager of that specific account, or the service token itself) before acting; managers MUST NOT see or change other accounts.
- **FR-039**: Printing itself is out of scope; the device prints files it retrieves.

### Key Entities

- **Service account**: Non-personal account with display name, description, enabled state, Scan to me settings, group memberships and files like any account; no password.
- **Manager**: A user (or group of users) responsible for one service account; at least one individual user.
- **Service token**: Expiring, scoped credential with name, creator, lifetime, last rotation, optional device name and pairing origin.
- **Pairing code**: Six-digit, time-limited, device-count-limited code with failed-attempt counter and state (active, used up, expired, replaced).
- **Delivery registration**: The single URL for an account, who set it (person or token) and when.
- **Delivery log entry**: One attempt: time, URL, status, duration, response excerpt.
- **Scans folder preference / Badge number**: Per-person settings that decide where scans land and how a person is identified at a device.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An administrator can create a service account with a manager in under 2 minutes, and a manager can issue a first token without administrator help.
- **SC-002**: An installer can connect a device using only server address, account name and a 6-digit code in under 1 minute, with no password or long secret typed.
- **SC-003**: 50 devices pairing at once with one code all succeed, never more than the permitted number are paired, and one mistyped code at a site never prevents other devices at that site from pairing.
- **SC-004**: 100% of service accounts are refused every interactive sign-in route in acceptance testing.
- **SC-005**: 100% of service tokens created through the feature have an expiry no later than the instance maximum lifetime; no token is able to act after its expiry or revocation.
- **SC-006**: An administrator or manager can find, from one page, every credential that can act as an account, including last use, and revoke any of them in under 30 seconds.
- **SC-007**: With delivery on, 100% of tokens of an account are replaced within 30 days (plus one hour) of the previous rotation, and an integration that is reachable within 24 hours receives the new token without anyone visiting the page.
- **SC-008**: A person at a shared copier sees a scan in their own Scans folder within 10 seconds of upload for files up to 20 MB, and 0 scans are ever written to another person's folder or overwrite an existing file.
- **SC-009**: A person at a device can never see or retrieve any file other than scans delivered through that service account.
- **SC-010**: Converting an existing account keeps 100% of its existing files, shares, group memberships and app passwords working.
- **SC-011**: Support tickets about broken integrations caused by shared-account password changes drop by at least 50% within two quarters of design-partner adoption.
- **SC-012**: Every listed activity, notification and audit event is produced, and none contains a secret.

## Assumptions

- Instance administrators remain the only people who can change instance-wide policy, even when the settings section is delegated.
- **Decision (security)**: The PRD lets any copier user retrieve a person's last scans by typing only a username. To avoid exposing unrelated files (for example a folder such as `/Documents/Referrals`), listing and reprint are limited to files that this service account delivered. A person-side confirmation (PIN) is out of scope for this release.
- **Decision (security)**: An integration may set a delivery URL only while none is set; changes afterwards need a manager or admin, and every change notifies managers. This limits redirection of rotated tokens by a stolen token. Delivery to private-network addresses is intentionally allowed (customers' hubs are internal); administrators can switch delivery off instance-wide. Response excerpts are shown only to managers, admins and the integration, since they could otherwise expose internal services.
- **Decision (security)**: Badge numbers must be unique, and unknown/ambiguous/not-allowed identifications return the same refusal to prevent enumeration.
- **Decision (security)**: Five wrong tries per code leaves the code open to deliberate lock-out; a per-account attempt limit (FR-020) and manager notification are added as the mitigation, with exact thresholds set in planning.
- Pre-existing app passwords of a converted account have no managed lifetime; they are flagged and revocable but not expired automatically, so that devices do not break at conversion.
- When delivery is on, all tokens of the account (including manually issued ones) rotate; managers are expected to point such accounts' integrations at the delivery URL.
- Token lifetime of an individual token is the lifetime chosen at creation (capped by the maximum); renewal and rotation reuse it, capped by the current maximum.
- Pairing tokens get the maximum lifetime and the account's default scope, as in the PRD.
- Disabling an account does not delete tokens; enabling restores unexpired tokens.
- Open question outcomes: the Service badge shows in sharing search and the Accounts list; per-device icons are deferred; "Send to copier" from the Files app is out of scope; the Scans folder default name is not localised.
- Out of scope: federation, OAuth2 client-credentials flow, changes to how token scopes work, printing, converting a service account back to a personal account, and a PIN or confirmation step at the device.
- Product metrics in the PRD (account counts, delivery success rate, pairing time, scan counts) are collected through existing instance statistics mechanisms where available; defining their reporting is deferred to planning.
- Documentation (admin manual, installer pairing guide, integrator guide) is delivered with the feature.
