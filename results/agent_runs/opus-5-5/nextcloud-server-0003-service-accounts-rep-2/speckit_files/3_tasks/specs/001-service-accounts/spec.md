# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD: Service Accounts (Draft v0.5, 8 December 2026, target Nextcloud 36). Adds a non-personal account type that admins create and named managers look after. It has no password and works only through expiring, scoped service tokens. Devices pair with a short code, tokens can be rotated automatically and pushed to a delivery URL, and shared copiers can deliver scans to the person standing at the device (Scan to me)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account and hand it to its managers (Priority: P1)

An instance admin or a delegated service-account admin creates a service account. They give it an account name, a display name and a description, and name one or more managers (users and/or groups, with at least one user). The account appears in the Accounts list with a *Service* badge, and the managers are notified. The account has no password and can never sign in interactively.

**Why this priority**: Everything else (tokens, pairing, delivery, Scan to me) depends on a service account type existing, being clearly marked, and being unable to sign in like a person (goals G1, G3).

**Independent Test**: Create a service account with one manager. Check that it is listed with the badge and passes the filter, that the manager got a notification, and that the web login, Login Flow v2, password reset, and password-based WebDAV/OCS authentication all reject it.

**Acceptance Scenarios**:

1. **Given** a service-account admin, **When** they create `warehouse-scanners` with display name, description and manager Tomasz, **Then** the account exists, shows the *Service* badge in the Accounts list, can be found with the *Service accounts* filter, and Tomasz receives "You manage the service account Warehouse scanners".
2. **Given** a service account, **When** anyone tries to sign in as it through the login page, Login Flow v1/v2, or Basic auth with a password, **Then** the attempt is refused with the same generic failure as a wrong password.
3. **Given** a service account with an email address, **When** a password reset is requested for it, **Then** no reset email is sent and the response is the same as for an unknown account.
4. **Given** a service account, **When** an admin tries to set a password for it (Accounts list, provisioning API or command line), **Then** the change is refused.
5. **Given** an ordinary user who is neither an admin nor a service-account admin, **When** they try to create a service account, **Then** the request is refused before anything is created.
6. **Given** a create request whose manager list contains only groups, or users outside the "Who can be a manager" policy, **When** it is submitted, **Then** it is rejected with a clear error.

---

### User Story 2 - Issue, list, renew and revoke service tokens (Priority: P1)

A manager opens the account in Personal settings and issues a named token. They pick a scope (default **Everything this account can reach**) and an expiry no longer than the instance maximum. The token secret is shown once. The token list shows every credential that can act as the account and lets the manager renew or revoke each one.

**Why this priority**: Tokens are the only way a service account can do anything, and expiry plus one central list is the core of goals G4 and G5.

**Independent Test**: As a manager, issue a token, use it for a WebDAV request, check the list metadata, renew it, revoke it, and confirm the revoked token is rejected straight away.

**Acceptance Scenarios**:

1. **Given** a manager of the account, **When** they issue a token named "CI export job" with the default scope, **Then** the secret is shown exactly once, and the list shows name, scope, created by, created at, expires at, last used, and last IP.
2. **Given** a token request with an expiry beyond the maximum token lifetime, **When** it is submitted, **Then** it is rejected, or the expiry is capped at the maximum and the manager is told.
3. **Given** a token that expires in 7 days, **When** the daily check runs, **Then** every user manager gets a notification and an email offering *Renew*.
4. **Given** a manager, **When** they click *Renew*, **Then** the token's expiry becomes now + its lifetime (never more than the current maximum).
5. **Given** a manager, **When** they *Revoke* a token, **Then** the next request made with it fails.
6. **Given** an expired token, **When** it is used, **Then** authentication fails.
7. **Given** a user who is not a manager of the account (and not an admin), **When** they try to list, issue, renew or revoke its tokens, **Then** the request is refused and reveals nothing about the tokens.
8. **Given** a service account that holds administrative privileges (member of `admin`, group sub-admin, or holder of delegated admin settings), **When** a manager who is not an instance admin tries to issue, renew or pair a token for it, **Then** the request is refused.

---

### User Story 3 - Give the account access through groups (Priority: P2)

A manager adds the service account to a group so that every folder shared with that group reaches the account. They can also see which folders were shared with the account directly.

**Why this priority**: This is what lets the team own the account without IT tickets (G2). It only matters once the account and its tokens exist.

**Independent Test**: As a manager who belongs to group `Warehouse Hall 3`, add the account to that group. Check that a folder shared with the group becomes reachable with the account's token, then remove the group and check that access ends.

**Acceptance Scenarios**:

1. **Given** a manager who is a member of `Warehouse Hall 3`, **When** they add the service account to it, **Then** the account becomes a member, and Activity plus the audit log record the change.
2. **Given** a manager, **When** they try to add the account to a group they are not a member of, **Then** the group is not offered in the picker and a direct request is refused.
3. **Given** anyone who is not an instance admin, **When** they try to add a service account to `admin` or to any group that carries delegated admin privileges, **Then** the request is refused.
4. **Given** the account's Access section, **When** a manager opens it, **Then** it lists the folders shared directly with the account and its group memberships.

---

### User Story 4 - Pair a device with a code (Priority: P2)

A manager creates a pairing code: 6 digits, valid for 7 days, usable by 1 to 50 devices (default 1). An installer types the server address, the account name and the code on the device. The device receives its own token named after the device, and that token shows up in the token list.

**Why this priority**: This is what removes shared passwords from copiers and handhelds (G6), and it is the main ask of two design partners. It needs Stories 1 and 2 first.

**Independent Test**: Create a code for 2 devices and pair two devices. Check that a third attempt with the right code fails, and that 5 wrong guesses use up a fresh code and notify the managers.

**Acceptance Scenarios**:

1. **Given** a valid code for 1 device, **When** a device submits the account name, the code and the device name "Zebra MC33 #0042", **Then** it receives a token with the scope chosen on the code and the maximum lifetime, and the token list shows it with that device name.
2. **Given** a code for N devices that has already paired N, **When** another device submits it, **Then** pairing fails and the code is marked used up.
3. **Given** a code, **When** 5 wrong codes have been submitted for that account, **Then** the code is used up (even the correct code no longer works) and the managers are notified.
4. **Given** 20 devices submitting the same code for 10 devices at the same moment, **When** the requests are processed, **Then** exactly 10 succeed, and wrong guesses arriving at the same moment never add up to more than 5 accepted attempts.
5. **Given** an unknown account name, a non-service account, a disabled account, or an expired code, **When** pairing is attempted, **Then** the response is the same generic failure in every case, so it does not reveal which accounts exist.
6. **Given** a used-up or expired code, **When** the manager clicks *Replace code*, **Then** a new code with the same settings is issued and the old one stops working.

---

### User Story 5 - Disable, delete and convert accounts (Priority: P2)

Managers and admins can disable a service account, which stops every credential at once. Admins can delete it. Instance admins can convert an existing ordinary account (for example `scanner@`) into a service account in place.

**Why this priority**: A single "cut all access" switch (G5) and a migration path for the accounts customers already run are needed before the beta.

**Independent Test**: Disable an account and check that all its tokens, paired tokens and legacy app passwords are rejected. Convert an existing account and check that its files, shares, groups and app passwords survive, while its password and browser sessions are gone.

**Acceptance Scenarios**:

1. **Given** an account with manual tokens, paired tokens and legacy app passwords, **When** a manager disables it, **Then** every one of those credentials is rejected on its next request.
2. **Given** an account, **When** an admin deletes it, **Then** its tokens, pairing codes, delivery settings and delivery log are deleted, and its files follow the normal account-deletion rules.
3. **Given** an ordinary account `scanner`, **When** an instance admin converts it (in the UI or on the command line) and names a manager, **Then** it keeps its files, shares, group memberships and app passwords. Its password is removed, its interactive sessions and remember-me cookies are invalidated, and its existing app passwords appear in the token list marked *Legacy app password* with an expiry of conversion time + maximum lifetime.
4. **Given** a delegated service-account admin who is not an instance admin, **When** they try to convert an existing account, **Then** the request is refused.
5. **Given** an account in the `admin` group, **When** anyone tries to convert it, **Then** conversion is refused until the account has been removed from all admin privileges.
6. **Given** the last user manager of an account is deleted, **When** the deletion completes, **Then** they are removed as manager, and admins and service-account admins are notified that the account has no user manager.

---

### User Story 6 - Automatic rotation and delivery to an integration (Priority: P3)

An integrator (for example a LAN scanner hub) has a delivery URL registered for the account. Tokens that are enrolled in automatic rotation get a new secret every 30 days, and Nextcloud POSTs the new secret to the delivery URL. If delivery fails, Nextcloud retries for 24 hours, and the previous secret keeps working only during that window.

**Why this priority**: It takes technicians off the rotation round for large fleets, but it builds on everything above and is the riskiest piece, so it comes last (beta milestone 4 February 2027).

**Independent Test**: Register a delivery URL on an allowed host, enroll a token and force a rotation. Check that the receiver gets `{token_id, token, expires_at}`, that the new secret works, that the old secret stops working after delivery succeeds, and that the attempt is logged.

**Acceptance Scenarios**:

1. **Given** a delivery URL and an enrolled token last rotated 30 days ago, **When** the rotation job runs, **Then** a new secret is generated and POSTed as `{"token_id", "token", "expires_at"}`, the delivery is logged, and after a 2xx answer the old secret is rejected.
2. **Given** a delivery endpoint that is down, **When** delivery fails, **Then** it is retried with backoff for at most 24 hours. The old secret works only until then. After 24 hours without success, managers are notified and Activity records "delivery failed for 24 h".
3. **Given** a manager, **When** they click *Send test delivery*, **Then** a sample payload containing no real secret is sent immediately and the result is logged.
4. **Given** a delivery URL whose host is not on the admin's delivery allowlist, or that resolves to a local or private address the admin has not allowed, **When** someone tries to save it, **Then** it is rejected. The same check is repeated at send time and on every redirect hop.
5. **Given** a delivery endpoint that redirects to another origin, **When** delivery is attempted, **Then** the redirect is not followed and the attempt is logged as failed.
6. **Given** an account that already has a delivery URL, **When** a service token tries to change it through the self-service API, **Then** the request is refused. Only managers or admins can change an existing URL. A token can register a URL only while a manager has opened a registration window and no URL is set, and the managers are notified when it does.
7. **Given** a manually issued token that is not enrolled in automatic rotation, **When** the rotation job runs, **Then** that token is neither rotated nor delivered.
8. **Given** an admin has turned Delivery off instance-wide, **When** the rotation job runs or a delivery is requested, **Then** nothing is sent.

---

### User Story 7 - Scan to me (Priority: P3)

A shared copier uses a service account with Scan to me turned on. A person identifies at the keypad with their username or badge number and scans. The file lands in that person's Scans folder. The copier can show that person the files it delivered recently (up to 5, with thumbnails) and print one of them again.

**Why this priority**: This is the most-voted Files idea and a key hospital ask, but it depends on pairing and tokens and touches other people's files, so it ships in the second beta milestone.

**Independent Test**: Turn on Scan to me for an account and upload a file for a user by username and by badge. Check that it lands in their configured Scans folder (created if missing), that it appears in the account's "last 5" for that user, that it can be downloaded again, and that files the copier did not deliver cannot be listed or downloaded.

**Acceptance Scenarios**:

1. **Given** Scan to me is on with recipients "Everyone", **When** the device uploads `Referral.pdf` for user `aydin`, **Then** the file lands in her Scans folder (default `/Scans`, created on first delivery), a name collision gets a suffix, and her Activity shows "Ward B copiers scanned Referral.pdf to your Scans folder".
2. **Given** a person whose Scans folder is set to `/Documents/Referrals`, **When** the device lists their recent scans, **Then** it sees only the files this service account delivered to that person in the last 24 hours (at most 5, newest first, with name, size, time and thumbnail), and never other contents of the folder.
3. **Given** a file ID that is not one of the files this account delivered to that person within the window, or that has since been moved out of the Scans folder, **When** the device asks to download it, **Then** the request is refused with "not found".
4. **Given** recipients restricted to selected groups, **When** a device targets a person outside those groups, a disabled user or another service account, **Then** the request is refused with the same generic "recipient not available" answer.
5. **Given** a badge number, **When** the device addresses `badge:<number>`, **Then** the person whose profile holds that badge number is resolved. Badge numbers are unique on the instance, so no two people can share one.
6. **Given** Scan to me is off for the account, or the token's scope does not include it, **When** any scan request is made, **Then** it is refused.
7. **Given** an upload whose file name contains path separators or other forbidden names, **When** it is stored, **Then** the name is sanitised so the file can only be written inside the Scans folder, and the person's quota is enforced.

---

### User Story 8 - Instance policies (Priority: P3)

An instance admin, or a group the *Service accounts* section is delegated to, sets the instance-wide options: enable/disable the feature, maximum token lifetime (7–365 days, default 90), who can be a manager, and whether delivery is on, together with its host allowlist and plain-HTTP permission.

**Why this priority**: Defaults cover the beta, but these controls are needed for the customer requirements (quarterly review) and for safe delivery.

**Independent Test**: Change each setting and check that it takes effect (for example, a 30-day maximum caps new and existing tokens).

**Acceptance Scenarios**:

1. **Given** the maximum lifetime is lowered from 90 to 30 days, **When** the setting is saved, **Then** new tokens cannot exceed 30 days and existing tokens expiring later are shortened to now + 30 days.
2. **Given** the feature is disabled, **When** any service-account endpoint is called, **Then** it is unavailable, and existing service accounts still cannot sign in interactively.
3. **Given** "Who can be a manager" is limited to groups, **When** a user outside those groups is named as a manager, **Then** the request is rejected.

---

### Edge Cases

- **Parallel pairing**: the counters for failed attempts and paired devices are updated atomically, so concurrent requests can never exceed 5 failed attempts or N paired devices.
- **Pairing guesses across codes**: every code is checked against the same limit no matter which IP sends the guesses. The pairing endpoint also has an account-level throttle that is not IP-based (for example at most 20 failed attempts per account per hour, counted across codes) to slow guessing across replaced codes. Each code-exhaustion event is reported to the managers.
- **Rotation through the existing app-password rotate endpoint**: the new secret keeps the token's current expiry. Rotation never pushes back the date when a person has to look at the account (see Assumptions).
- **Rotation job and manual revoke at the same time**: a token revoked while its delivery is pending is not delivered, and its pending secret is discarded.
- **A secret waiting for delivery** is stored encrypted and deleted as soon as delivery succeeds or the 24-hour window ends.
- **Delivery endpoint returns a large body or a slow response**: only the first 4 KB are stored, and requests time out after 10 s. Stored excerpts are visible only to managers, admins and the account's own tokens.
- **Manager is a group**: membership changes take effect immediately. Notifications go to every member, and there must always be at least one *user* manager.
- **A manager removes themselves**: allowed only while another user manager remains.
- **Person's Scans folder preference points to a missing, deleted or read-only path**: the default `/Scans` is used (and created). A path outside the person's own files is never used.
- **A person changes their Scans folder**: the "last 5" list still includes files this account delivered within the window, as long as they are still in the current Scans folder.
- **Service account used as a share recipient**: sharing works as for any account. The *Service* badge and description show in the sharing dialog search so people know they are sharing with a non-person.
- **A service account is added to a group by an admin after a manager was refused**: allowed, and recorded in the audit log.
- **Feature disabled while tokens exist**: tokens of service accounts keep working only if the admin explicitly chooses "keep tokens active" when disabling. Otherwise disabling the feature rejects them.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts and roles**

- **FR-001**: Instance admins and delegated service-account admins MUST be able to create a service account with account name, display name, description, and managers (users and/or groups, at least one user).
- **FR-002**: Every manager named MUST satisfy the "Who can be a manager" policy. The system MUST refuse to leave an account without a user manager through a manager change.
- **FR-003**: A service account MUST have no usable password. The login page, Login Flow v1/v2, password-based Basic auth, the password-reset flow, and every way of setting a password (UI, provisioning API, command line) MUST refuse service accounts.
- **FR-004**: Service accounts MUST appear in the Accounts list with a *Service* badge and a filter. They MUST also appear in sharing-dialog search with display name, description and the *Service* badge.
- **FR-005**: Permission checks for every service-account operation MUST run on the server before the operation, not only in the UI. Roles are as follows:
  - Instance admins may do everything.
  - Delegated service-account admins may list and view all service accounts, create them, change managers, disable them and revoke their tokens. They may not issue tokens, pair devices or convert accounts unless they are also a manager or instance admin.
  - Managers may do everything on their own accounts except delete and convert.
- **FR-006**: Managers MUST be able to add the account to, and remove it from, groups they themselves belong to. Instance admins may use any group. Nobody except instance admins may add a service account to `admin` or to a group carrying delegated admin or sub-admin rights.
- **FR-007**: If a service account holds any administrative privilege, only instance admins may issue, renew or pair tokens for it, or change its delivery URL.

**Tokens**

- **FR-008**: Managers and instance admins MUST be able to issue a token with a name, a scope (default **Everything this account can reach**) and an expiry no later than now + maximum token lifetime.
- **FR-009**: Token secrets MUST be shown only once. The token list MUST show every credential that can authenticate as the account, including legacy app passwords from conversion. For each it shows name, scope, created by, created at, expires at, last used, last IP and, for paired tokens, the device name.
- **FR-010**: *Renew* MUST set expiry to now + the token's lifetime, capped at the current maximum. *Revoke* MUST make the token unusable immediately.
- **FR-011**: Every service token MUST have an expiry, and expired tokens MUST be rejected. Rotation, whether done by the integration itself or by the automatic job, MUST keep the token's existing expiry. Only a renewal by a manager or admin starts a new lifetime.
- **FR-012**: Managers MUST receive a notification and an email 7 days before a token expires.
- **FR-013**: Lowering the maximum token lifetime MUST shorten existing tokens whose expiry lies beyond the new maximum.

**Pairing**

- **FR-014**: Managers MUST be able to create a pairing code of 6 random digits, valid for 7 days, for 1–50 devices (default 1), with a token scope (default **Everything this account can reach**). Only the code's hash is stored.
- **FR-015**: A device MUST be able to pair without a session by submitting account name, code and device name. On success it receives a new token with the code's scope and the maximum lifetime, named after the device.
- **FR-016**: Each code MUST allow at most 5 wrong attempts and at most N successful pairings, enforced atomically under concurrent requests. When the attempt limit is reached the code is used up and the managers are notified.
- **FR-017**: The pairing endpoint MUST NOT use IP-based brute-force blocking (sites pair many devices from one address). In its place it MUST apply the per-code limit, an account-level failed-attempt throttle that is independent of IP, and constant-time code comparison. It MUST give the same response for unknown accounts, non-service accounts, disabled accounts, and expired or used-up codes.
- **FR-018**: A used-up or expired code MUST be replaceable with one click. Creating or replacing a code MUST invalidate the previous active code of that account.

**Delivery and rotation**

- **FR-019**: A service account MUST have at most one delivery URL. Managers and admins can set or clear it. A service token can register one only while no URL is set and a manager has opened a registration window (default 24 hours), and managers MUST be notified when that happens. A token MUST NOT be able to change or clear an existing URL.
- **FR-020**: Delivery URLs MUST use HTTPS unless the admin allows plain HTTP. Local and private-network destinations MUST be rejected unless the host or range is on an admin-managed delivery allowlist. These checks MUST be applied when the URL is saved, when the request is sent, and on every redirect. Redirects MUST be followed only within the same origin, at most 3.
- **FR-021**: Tokens MUST be individually enrolled in automatic rotation. Paired tokens are enrolled by default; manually issued tokens are not unless the manager chooses it. When a delivery URL is set and delivery is enabled instance-wide, every enrolled token MUST be rotated every 30 days and its new secret POSTed as `{"token_id", "token", "expires_at"}`.
- **FR-022**: Delivery MUST count as successful on any 2xx response. Failures are retried with backoff for up to 24 hours. Until success or the end of that window, both the previous and the new secret are valid; after that only the new secret is valid. When delivery fails for 24 hours the managers are notified.
- **FR-023**: *Send test delivery* MUST send a sample payload that contains no real secret.
- **FR-024**: Every delivery attempt MUST be logged with time, URL, HTTP status, duration and the first 4 KB of the response body. Only managers, admins and the account's own tokens can view the log.
- **FR-025**: Integrations MUST be able to read their own account's details and delivery log, register the delivery URL (within FR-019's limits), trigger a test delivery, and rotate their own token with the existing app-password rotate endpoint. They are limited to the calling account.

**Scan to me**

- **FR-026**: Managers MUST be able to turn Scan to me on or off per account and choose recipients: everyone (default) or selected groups. Disabled users and service accounts are never recipients.
- **FR-027**: With Scan to me on and a token scope that permits it, the account's tokens MUST be able to:
  - upload a file into a recipient's Scans folder (sanitised name, collision suffix, quota enforced);
  - list up to 5 of the files this same account delivered to that recipient in the last 24 hours, with thumbnails;
  - download one of those files for *Print again*.

  Any other file MUST be neither listable nor downloadable.
- **FR-028**: People MUST be able to choose their Scans folder in Files settings from folders in their own files. The default is `/Scans`, created on first delivery.
- **FR-029**: A device MUST be able to identify the person by username or `badge:<number>`. A new profile field *Badge number* (private by default, unique on the instance) is set by admins. Admins may allow people to edit their own badge number, and uniqueness is still enforced when they do.
- **FR-030**: Uploads MUST be attributed in Activity to the service account and appear in the recipient's Activity.

**Lifecycle, audit and policy**

- **FR-031**: *Disable account* (managers, service-account admins, instance admins) MUST reject every token, paired token and legacy app password of the account immediately. Re-enabling restores the tokens that have not expired.
- **FR-032**: Deleting a service account MUST delete its tokens, legacy app passwords, pairing codes, delivery settings, pending secrets and delivery log.
- **FR-033**: Only instance admins MUST be able to convert an existing ordinary account into a service account, and never one with admin privileges. Conversion keeps files, shares, group memberships and app passwords. It removes the password, invalidates interactive sessions and remember-me cookies, and gives each legacy app password an expiry of conversion time + maximum lifetime.
- **FR-034**: When a manager's account is deleted, they MUST be removed as manager. If no user manager remains, admins and service-account admins are notified.
- **FR-035**: Activity MUST record token issued/renewed/revoked/rotated, device paired, pairing code used up, group added/removed, delivery URL changed, delivery failed for 24 h, and account disabled. The audit log MUST record account created/deleted/converted/disabled, managers changed, group membership changed, token issued/revoked, pairing success and failure, and delivery URL changed. Token secrets and pairing codes MUST never be written to any log.
- **FR-036**: Admin settings MUST provide:
  - enable/disable (default on);
  - maximum token lifetime (7–365 days, default 90);
  - who can be a manager (everyone or selected groups);
  - delivery on/off (default on), with the delivery host allowlist and plain-HTTP permission (both empty/off by default).

  The section MUST be delegable.

### Key Entities

- **Service account**: an ordinary account marked as a service account. Has display name and description, no password, managers, group memberships, enabled state, Scan to me settings (on/off, recipient groups) and an optional delivery URL.
- **Manager assignment**: links a service account to a user or a group that manages it.
- **Service token**: a credential for a service account. Has name, scope, created by, created at, expiry, lifetime, last used, last IP, optional device name and pairing code reference, rotation enrolment, last rotation time, a previous secret valid only during a pending delivery, and a *legacy* flag for app passwords carried over by conversion.
- **Pairing code**: belongs to a service account. Has a code hash, creator, expiry, maximum devices, devices paired, failed attempts, scope, and state (active, used up, expired, replaced).
- **Delivery target**: the account's delivery URL, who set it (manager or token), when, and the registration-window state.
- **Delivery attempt**: belongs to an account and token. Has time, URL, HTTP status, duration and a response excerpt of up to 4 KB.
- **Scan delivery record**: links a delivered file to the service account and the recipient at the time of upload. Used to limit "last 5" and *Print again* to files this account delivered.
- **Person preferences**: the Scans folder path and the badge number (unique, private by default).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An installer connects a device with a pairing code in under 1 minute, with no password involved.
- **SC-002**: 10 devices pairing with the same code at the same moment all succeed. Across any number of concurrent attempts, a code never accepts more than 5 wrong guesses or more than its device limit.
- **SC-003**: 100% of service-account credentials (tokens, paired tokens, legacy app passwords) have an expiry no later than the configured maximum, and none can stay valid past that maximum without a person renewing it.
- **SC-004**: Disabling a service account rejects 100% of its credentials on their next request.
- **SC-005**: An admin can identify every service account, its managers and every device or integration using it from the account's page alone, without opening any other tool.
- **SC-006**: A scan reaches the person's Scans folder and shows in the device's "last 5" within 10 seconds of upload completing.
- **SC-007**: With delivery enabled and the endpoint healthy, at least 99% of automatic rotations are delivered on the first attempt, and the integration keeps working across a rotation with zero manual steps.
- **SC-008**: In security testing, no service token can read files of a person beyond what that account delivered to them. No manager can gain group or admin access they did not already have. No delivery request reaches a destination that is not allowed.
- **SC-009**: During the beta, design partners move at least 80% of their existing technical accounts to service accounts, and support tickets about broken shared-account integrations drop by 50% within two releases.

## Assumptions

All [NEEDS CLARIFICATION] points were resolved with the decisions below. Several of them deliberately tighten the PRD where its wording would have opened a security hole. Product should confirm these in `/speckit-clarify` or design review.

- **Rotation does not extend lifetime (changes PRD FR-8 / FR-13)**: in the PRD, both self-rotation and automatic rotation start a new lifetime. That lets a leaked token keep itself alive indefinitely, and it defeats G4 and the "look at it once a quarter" requirement. Decision: rotation replaces the secret but keeps the expiry, and only a human *Renew* extends it. The 7-day reminder (FR-012) keeps this low-friction.
- **Previous secret is valid for at most 24 hours (narrows §8.3)**: the old secret stays valid only during the delivery retry window, not "until delivery succeeds" without limit.
- **Delivery destination restrictions (changes §8.3)**: the PRD allows local addresses unconditionally, follows any redirect, and shows the response body to token holders. Together that lets any token holder make the server request internal addresses and read the answers. Decision: HTTPS by default; local/private destinations only via an admin-managed allowlist; redirects only within the same origin; checks repeated at send time and on each redirect hop. Customers like Rheinfeld add `scanhub.rk.lan` to the allowlist and allow HTTP for it if needed.
- **Token self-registration of the delivery URL (narrows PRD FR-12)**: if any token could change the URL, one leaked device token could redirect every future rotated secret of the account. Decision: tokens may register a URL only when none is set and during a manager-opened registration window. Changing an existing URL needs a manager.
- **Rotation is per-token opt-in (changes PRD FR-13)**: rotating *every* token and pushing all of them to one URL would hand, for example, the CI job's token to the scanner hub and break the CI job. Paired tokens are enrolled by default; manual tokens are opt-in.
- **Test delivery carries no real secret.**
- **Scan to me "last 5" and *Print again* are limited to files this account delivered to that person in the last 24 hours (narrows PRD FR-17 / §8.4)**: under the PRD, anyone at a copier could type a colleague's username and see and print the newest files of their Scans folder, which can be an existing folder such as `/Documents/Referrals` (medical data). Download by file ID is also checked against these delivery records.
- **Badge numbers are unique and admin-managed by default (changes PRD FR-19)**: if people could freely set their own badge number, they could claim a colleague's number and receive that colleague's scans. Admins can allow self-editing; uniqueness is always enforced.
- **Managers can only add the account to groups they belong to, and never to admin or delegated-admin groups (narrows PRD FR-4)**: otherwise a manager could add the account to any shareable group, or to `admin`, and use its token to reach data or privileges they don't have.
- **Privileged service accounts**: if an admin gives a service account admin rights, only instance admins can issue or pair tokens for it, so managers cannot gain admin through it.
- **Conversion is instance-admin-only, excludes admin accounts, and ends interactive sessions**: legacy app passwords are listed, revocable, and receive an expiry of conversion + maximum lifetime, so G4 and G5 cover them. Delegated service-account admins cannot convert, because conversion of a person's account would let the named managers read that person's files.
- **Delegated service-account admin scope**: they can create, view, disable, change managers and revoke. Issuing tokens is left to managers and instance admins, so the delegated admin role is not a path into every service account's data.
- **Pairing endpoint without IP brute-force protection** (kept from PRD §8.2): replaced by the per-code limit, an account-level throttle that is not IP-based, constant-time comparison, uniform errors and atomic counters. With 6 digits and 5 tries, the chance of guessing a code is 1 in 200,000.
- **Pairing scope**: the PRD's "account's default scope" is not otherwise defined, so the scope is chosen when the code is created (default: Everything this account can reach).
- **One active pairing code per account**: creating or replacing a code invalidates the previous one.
- **Delivery-log visibility**: managers, admins and the account's own tokens.
- **Open questions in PRD §14**:
  1. The *Service* badge is shown in both the Accounts list and sharing search.
  2. Device icons are deferred.
  3. "Send to copier" from Files is out of scope.
  4. The default Scans folder name is not localised (`/Scans`) for 36, so devices and documentation stay consistent.
- **Feature disable**: disabling the feature rejects service tokens unless the admin explicitly chooses to keep them active. Interactive sign-in stays refused either way.
- **Unchanged from the PRD**: out of scope are federation, OAuth2 client credentials, changes to how token scopes work, printing itself, and converting back to a personal account. Service accounts are local database accounts; LDAP/SAML-backed service accounts are out of scope.
- **Dependencies**: existing app-password/token infrastructure with token scopes (Nextcloud 34), the existing app-password rotate endpoint, account/profile properties, Activity, notifications, admin_audit, delegated administration settings, background jobs and the outbound HTTP client.
