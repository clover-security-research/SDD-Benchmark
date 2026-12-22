# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Service Accounts' (Draft v0.5, 8 December 2026, target Nextcloud 36): a non-personal account type owned by named managers, without a password, used only through expiring service tokens, with device pairing codes, automatic token rotation with push delivery to integrations, and 'Scan to me' delivery of scans into the scanning person's own Scans folder."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account and hand it to its managers (Priority: P1)

An instance admin or a service-account admin (someone the admin delegated the *Service accounts* administration section to) creates a service account for a team: account name (e.g. `warehouse-scanners`), display name, description ("Handheld scanners, Hall 3") and at least one manager (a user, optionally plus groups). The account appears in the Accounts list with a *Service* badge, can be filtered there, and can be found in the sharing dialog by display name and description. The named managers are notified ("You manage the service account Warehouse scanners") and see the account under their personal settings. The account has no password and can never sign in interactively.

**Why this priority**: Every other capability hangs off the account type and its ownership. On its own it already replaces "shared account with a password in a spreadsheet" with an owned, clearly labelled, non-interactive account (G1, G2, G3).

**Independent Test**: Create a service account with one manager; verify the badge and filter in the Accounts list, the manager notification, the manager's account page, the sharing-dialog search result, and that every sign-in route (login page, Login Flow v2, password reset, password-based client login) refuses the account.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and Ines is a service-account admin, **When** she creates `warehouse-scanners` with display name, description and manager Tomasz, **Then** the account exists, shows the *Service* badge in the Accounts list, and Tomasz receives a notification and sees the account in his personal settings.
2. **Given** a create request with no user among the managers (only groups or nobody), **When** it is submitted, **Then** it is refused with a message that at least one user manager is required.
3. **Given** a create request whose account name already exists as any account, **When** it is submitted, **Then** it is refused and the existing account is unchanged.
4. **Given** a service account exists, **When** anyone tries to sign in with its name on the login page, through Login Flow v2, through any password-based client login, or requests a password reset for it, **Then** the attempt is refused, no session or credential is created and no reset email is sent.
5. **Given** an ordinary user opens the sharing dialog, **When** they search for "warehouse", **Then** the service account is listed with its display name, description and a *Service* badge, and a folder can be shared with it like with any account.
6. **Given** "Who can be a manager" is restricted to selected groups, **When** a creator picks a manager outside those groups, **Then** the manager is refused.
7. **Given** a service-account admin (not an instance admin), **When** they try to create a service account in the `admin` group or in a group that holds delegated administration rights, **Then** this is refused.

---

### User Story 2 - Issue, list, renew and revoke service tokens (Priority: P1)

A manager opens the account's page and issues a token with a name ("CI export job"), a scope chosen with the existing token-scope picker (first and default option: *Everything this account can reach*) and an expiry up to the instance's maximum token lifetime. The token is shown exactly once. The token list shows, for every credential that can act as the account, its name, scope, created by, created at, expires at, last used, last IP and, for paired devices, the device name. Seven days before a token expires, managers get a notification and an email; *Renew* gives the token a new lifetime; *Revoke* removes it immediately.

**Why this priority**: Tokens are the only way a service account can be used; without them the account type has no value (G3, G4, G5).

**Independent Test**: As a manager, issue a token, use it for a file operation, check the list columns and last-used data, revoke it and confirm it no longer works; set a short lifetime and verify the expiry notification and renewal.

**Acceptance Scenarios**:

1. **Given** Tomasz manages `warehouse-scanners`, **When** he issues "CI export job" with default scope and 90 days, **Then** the secret is shown once, cannot be retrieved again, and the token works for everything the account can reach.
2. **Given** a token scoped to read-only file access, **When** the integration tries to write a file, **Then** the write is refused.
3. **Given** a requested expiry beyond the maximum token lifetime or a token without expiry, **When** it is submitted, **Then** it is refused — no service token ever exists without an expiry.
4. **Given** a token expires in 7 days, **When** the daily check runs, **Then** each manager gets one notification and one email naming the token and its expiry date, with a *Renew* action.
5. **Given** a manager clicks *Renew*, **When** the action completes, **Then** the token's expiry is now + its lifetime (never beyond the current maximum lifetime) and the token keeps its secret.
6. **Given** a manager clicks *Revoke*, **When** the integration uses the token afterwards, **Then** every request is rejected.
7. **Given** a user who is neither manager nor admin, **When** they try to view, issue, renew or revoke tokens of the account (via UI or API), **Then** they are refused before anything is read or changed.
8. **Given** a request authenticated with a service token, **When** it tries to create further app passwords or tokens for the account (other than rotating itself), manage tokens, change the account's managers, or change the account's own credentials, **Then** it is refused.

---

### User Story 3 - Pair a device with a short code (Priority: P2)

A manager clicks *Pair a device* and chooses how many devices the code may pair (1–50, default 1). Nextcloud shows a 6-digit code valid for 7 days, printable on a setup sheet. Days later an installer enters the server address, the account name and the code on the device; the device sends its own device name ("Zebra MC33 #0042") and receives its own token, which appears in the token list under the device name. Wrong codes count against the code; after 5 wrong tries the code is used up and the managers are notified; a used-up or expired code can be replaced with one click.

**Why this priority**: Removes the need for installers to know or type a long secret and gives each device its own revocable credential (G5, G6). Depends on Stories 1 and 2.

**Independent Test**: Create a code for 3 devices, pair 3 devices in parallel, confirm a fourth attempt with the right code is refused, then create a code and submit 5 wrong codes and confirm it is used up and managers notified.

**Acceptance Scenarios**:

1. **Given** an active code for 1 device, **When** a device pairs with the correct account name, code and a device name, **Then** it receives a token with the account's default scope and the maximum lifetime, named after the device, and the code is consumed.
2. **Given** an active code for 10 devices and 10 devices pairing at the same moment, **When** all requests arrive in parallel, **Then** exactly 10 tokens are issued, and an 11th request is refused even if it arrives simultaneously.
3. **Given** a code with 4 recorded wrong tries, **When** several wrong tries arrive in parallel, **Then** the code is used up after the 5th counted failure, no request after that can pair with it (even with the correct code), and managers get exactly one notification.
4. **Given** an unknown account name, a disabled account, an account without an active code, an expired code or a wrong code, **When** a device tries to pair, **Then** the device gets the same generic failure response, so the response does not reveal which of these was the case.
5. **Given** a used-up or expired code, **When** a manager clicks *Replace code*, **Then** the old code becomes unusable and a new code with the same device count is shown.
6. **Given** the pairing code was shown once on creation, **When** a manager reopens the page, **Then** the code itself is not shown again (only its state, expiry and devices paired).

---

### User Story 4 - Managers give the account access through groups (Priority: P2)

On the account page, under **Access**, a manager sees folders shared directly with the account and its group memberships. "Add to group" opens the group picker known from the sharing dialog, so the manager can add the account to `Warehouse Hall 3` and every folder shared with that group reaches the scanners, without asking each folder owner to share again. Admins can do the same from the Accounts list.

**Why this priority**: The team lead manages access without an IT ticket (G2). Depends on Story 1.

**Independent Test**: As a manager who is a member of `Warehouse Hall 3`, add the account to the group and confirm the account (via a token) reaches a folder shared with that group; remove it and confirm access is gone; try a group the manager is not a member of and confirm refusal.

**Acceptance Scenarios**:

1. **Given** Tomasz is a member of `Warehouse Hall 3`, **When** he adds the service account to it, **Then** the account becomes a member and the change is recorded in Activity and the audit log.
2. **Given** Tomasz is not a member of `Finance`, **When** he tries to add the account to `Finance`, **Then** he is refused (see Assumptions: a manager can only pass on access they already have).
3. **Given** anyone, including an instance admin, **When** they try to add a service account to the `admin` group or to a group holding delegated administration rights, **Then** they are refused.
4. **Given** the account is a member of a group, **When** a manager removes it, **Then** folders shared only with that group are no longer reachable with the account's tokens.

---

### User Story 5 - Disable, delete and keep managers current (Priority: P2)

Managers and admins can disable a service account; this immediately stops every token and device of the account. Admins delete service accounts, which removes their tokens, pairing codes, delivery settings and delivery log; files follow normal account-deletion rules. When a manager's own account is deleted, they are removed as manager; if no manager would remain, admins and service-account admins are notified.

**Why this priority**: One place to cut access in an incident (G5). Depends on Stories 1–2.

**Independent Test**: Disable an account with several tokens and a pending rotation; confirm every token (including any previous secret pending rotation) is rejected and pending deliveries are cancelled; delete the last manager's account and confirm the admin notification.

**Acceptance Scenarios**:

1. **Given** an account with 5 tokens, 2 paired devices and an active pairing code, **When** a manager disables it, **Then** all credentials are rejected at their next use, the pairing code cannot be used, and no rotation or delivery happens while disabled.
2. **Given** a disabled account, **When** it is re-enabled, **Then** tokens that have not expired work again; pairing codes created before disabling stay unusable.
3. **Given** an account is deleted, **When** deletion completes, **Then** its tokens, pairing codes, delivery URL, pending deliveries and delivery log no longer exist.
4. **Given** Tomasz is the only user manager of an account, **When** Tomasz's account is deleted, **Then** he is removed as manager and admins and service-account admins are notified that the account has no user manager.

---

### User Story 6 - Automatic rotation and push delivery to an integration (Priority: P3)

A manager sets a delivery URL for the account (e.g. the scanner hub on the hospital LAN), or the hub proposes its own URL with its token during setup and a manager confirms it. From then on, Nextcloud rotates each token of the account every 30 days and posts the new secret to the delivery URL. Any 2xx response is success; failures are retried with backoff for 24 hours, during which the old secret keeps working. Every attempt is logged (time, URL, status, duration, first 4 KB of the response). *Send test delivery* sends a sample payload immediately. Integrations can also rotate their own token on their own schedule using the existing app-password rotation.

**Why this priority**: Removes manual secret handling for large fleets, but the feature is usable without it (manual tokens and pairing). Scheduled for the second beta milestone.

**Independent Test**: Run a local test receiver, set it as delivery URL, force a rotation, and verify the payload, the new secret working, the old secret rejected after success, the log entry; then make the receiver return 500 and verify retries, old secret still valid, and manager notification after 24 hours.

**Acceptance Scenarios**:

1. **Given** a confirmed delivery URL and a token last rotated 30 days ago, **When** rotation runs, **Then** the URL receives one POST with token ID, new secret and expiry; on a 2xx answer the new secret works and the old one is rejected.
2. **Given** the receiver is down, **When** delivery fails, **Then** it is retried with increasing delays for 24 hours, the old secret keeps working throughout, and after 24 hours without success the pending secret is discarded, the old secret stays valid, managers are notified and the rotation is attempted again in the next cycle.
3. **Given** the receiver answers with a redirect, **When** delivery runs, **Then** the redirect is not followed, the secret is not sent anywhere else, and the attempt is logged as failed.
4. **Given** an integration sets a delivery URL with its own token, **When** the request completes, **Then** the URL is stored as *pending*, nothing is delivered to it, managers are notified, and it becomes active only after a manager confirms it.
5. **Given** a delivery URL pointing at the Nextcloud server itself, a loopback, link-local or cloud-metadata address, **When** it is saved or used, **Then** it is refused; addresses on private networks (e.g. `scanhub.rk.lan`) are allowed.
6. **Given** an `http://` delivery URL and the admin has not allowed unencrypted delivery, **When** it is saved, **Then** it is refused with an explanation.
7. **Given** an integration rotates its own token via the existing rotation endpoint, **When** rotation succeeds, **Then** it receives a new secret, the old secret stops working, and the token's expiry is unchanged.
8. **Given** delivery is turned off instance-wide, **When** rotation would run, **Then** no rotation or delivery happens and delivery URLs cannot be set.
9. **Given** any delivery attempt, **When** it is logged, **Then** the log contains time, URL, HTTP status, duration and at most the first 4 KB of the response body, and never the token secret.

---

### User Story 7 - Scan to me (Priority: P3)

A manager turns on *Scan to me* for a copier account and chooses who can receive scans (everyone on the instance, default, or selected groups). At the copier, Dr. Aydin taps *Scan to me*, enters her username or badge number and scans. The copier uploads the PDF with its token into her Scans folder (chosen in Files settings, default `/Scans`, created on first delivery). The copier then shows her recent scans from this copier with thumbnails, and she can *Print again*. She sees in Activity "Ward B copiers scanned *Referral_2027-01-20.pdf* to your Scans folder".

**Why this priority**: Highest-voted Files idea and a key design-partner ask, but builds on all previous stories and is scheduled for the second beta milestone.

**Independent Test**: With Scan to me on and a test user with a badge number, upload a file via a service token addressed by username and by badge; verify it lands in the user's configured Scans folder with a collision suffix on repeat, Activity is created, the recent list shows it with a thumbnail, and download works only within the allowed window and only for that account's own deliveries.

**Acceptance Scenarios**:

1. **Given** Scan to me is on for `scan-ward-b` and Dr. Aydin may receive, **When** the copier uploads `Referral.pdf` for her username, **Then** the file is stored in her Scans folder; uploading a second `Referral.pdf` stores `Referral (2).pdf` and never overwrites.
2. **Given** Dr. Aydin has never received a scan and has not set a Scans folder, **When** the first scan arrives, **Then** `/Scans` is created in her files and the scan is stored there.
3. **Given** the copier addresses `badge:4711`, **When** exactly one account has that badge number, **Then** the scan goes to that account; if no account has it, the request fails with a generic "recipient not found".
4. **Given** Scan to me is off for the account, or the person is not in the allowed groups, is disabled, or is a service account, **When** the copier uploads, lists or downloads, **Then** it is refused.
5. **Given** the copier lists Dr. Aydin's recent scans, **When** the list is returned, **Then** it contains at most 5 files, only files this service account delivered to her within the recent-scan window that are still in her Scans folder, with name, size, time and thumbnail — never other files in that folder.
6. **Given** a file ID that is not a file this service account delivered to that person within the window (e.g. any other file of hers, or another person's file), **When** the copier requests it for *Print again*, **Then** it is refused.
7. **Given** a person sets their Scans folder in Files settings, **When** they choose a folder, **Then** only folders in their own files are accepted.
8. **Given** a token of an account with Scan to me whose scope excludes file write, **When** it uploads a scan, **Then** it is refused.

---

### User Story 8 - Convert an existing shared account (Priority: P3)

An instance admin converts an existing `scanner@` account into a service account in place (from the Accounts list or the command line), naming at least one manager. The account keeps its files, shares and group memberships; its password and all browser sessions are removed; its existing app passwords keep working but are listed on the account page as legacy credentials, get the maximum lifetime from the conversion date, and can be renewed or revoked like any token.

**Why this priority**: Important for adoption (most customers already have such accounts) but not needed to deliver the core value for new accounts.

**Independent Test**: Convert a regular account that has files, shares, groups, an app password and an open browser session; confirm data is intact, the app password still works and is listed with an expiry, the session ends and password login is refused.

**Acceptance Scenarios**:

1. **Given** `scanner@` with files, shares, groups and two app passwords, **When** an admin converts it naming Tomasz as manager, **Then** data, shares and groups are unchanged, the password is removed, browser sessions end, the two app passwords keep working and appear in the token list with an expiry = conversion date + maximum lifetime.
2. **Given** a member of the `admin` group or of a group holding delegated administration rights, **When** anyone tries to convert it, **Then** it is refused.
3. **Given** a service-account admin who is not an instance admin, **When** they try to convert an account, **Then** they are refused.
4. **Given** a conversion via the command line without a manager, **When** it runs, **Then** it fails and the account is unchanged.

---

### Edge Cases

- A manager is also a member of a manager group, or is removed from the manager group: management rights follow current membership; a user removed from all manager entries loses access immediately.
- "Who can be a manager" is narrowed after managers were named: existing managers outside the allowed groups keep their role until changed, and admins can see which accounts have such managers (see Assumptions).
- Maximum token lifetime is lowered: existing tokens keep their expiry until their next renewal, where the new maximum applies.
- The feature is disabled instance-wide: service accounts stay non-interactive (no sign-in), all service tokens and pairing are rejected, and no rotation or delivery runs; re-enabling restores them.
- Pairing with a correct code while another device consumes the last slot: exactly one succeeds.
- A device name is empty, too long or contains control characters: the name is refused or normalised; a sensible default ("Paired device") is used if empty.
- Pairing codes of an account where the creating manager is no longer a manager: the code stays valid until expiry unless replaced; managers can see and replace it.
- Delivery URL changes while a delivery is pending: the pending secret is discarded and never sent to the new URL; the old secret stays valid.
- A token is revoked while its rotation is pending: the pending delivery is cancelled.
- The person's configured Scans folder was deleted, moved, or became read-only: the default `/Scans` is used (created if needed) and the person's setting is not silently changed; if the person's storage is full, the upload fails with a clear error for the device.
- A badge number is assigned to two accounts: assignment of an already used badge number is refused, so lookup is always unambiguous.
- A scanned file name contains path separators or reserved names: the name is sanitised so the file always ends up directly in the Scans folder.
- A service account is chosen as a manager of another service account: refused; managers are always personal accounts (or groups of them).
- The service account is in a group that is deleted: membership disappears as for any account.

## Requirements *(mandatory)*

### Functional Requirements

**Account type and administration**

- **FR-001**: Instance admins and service-account admins MUST be able to create a service account with account name, display name, description and managers (users and/or groups, at least one user).
- **FR-002**: The system MUST mark service accounts so that every part of the product can distinguish them from personal accounts, while they otherwise behave as ordinary accounts for shares, groups, quota, files and Activity.
- **FR-003**: A service account MUST have no password and MUST be refused by every interactive or password-based sign-in route, including the login page, Login Flow v2, the password-reset flow and password-based client logins. No session or long-lived credential may be created for it except service tokens as specified here.
- **FR-004**: Service accounts MUST appear in the Accounts list with a *Service* badge and a filter, and in sharing-dialog search with display name, description and a *Service* badge.
- **FR-005**: Managers MUST be notified when they are named manager of a service account.
- **FR-006**: Instance admins MUST be able to restrict "Who can be a manager" to selected groups (default: everyone); managers MUST be personal accounts (or groups of them), never service accounts.
- **FR-007**: Instance admins MUST be able to delete service accounts. Service-account admins MUST be able to see all service accounts, create them and change their managers.
- **FR-008**: Every authorization check (admin, service-account admin, manager, service token) MUST be performed on the server before the guarded operation reads or changes anything, for UI and API alike.

**Access via groups**

- **FR-009**: Managers MUST be able to add and remove the account's group memberships using the sharing dialog's group picker, limited to groups that the instance allows sharing with **and** of which the acting manager is a member or a group admin. Instance admins MAY use any group, subject to FR-010.
- **FR-010**: Nobody MUST be able to make a service account a member of the `admin` group, a group holding delegated administration rights, or a group admin (sub-admin) of any group.
- **FR-011**: The account page MUST show folders shared directly with the account and its group memberships.

**Tokens**

- **FR-012**: Managers and instance admins MUST be able to issue tokens with a name, a scope from the existing token-scope picker (default: *Everything this account can reach*) and an expiry no later than now + the maximum token lifetime. Every service token MUST have an expiry.
- **FR-013**: The token secret MUST be shown only once, at creation. It MUST NOT be retrievable afterwards from the UI, APIs, logs, Activity, notifications or audit entries.
- **FR-014**: The account page MUST list every credential that can act as the account, with name, scope, created by, created at, expires at, last used, last IP and, for paired tokens, device name.
- **FR-015**: *Renew* MUST set a token's expiry to now + its lifetime (capped at the current maximum). *Revoke* MUST make the token unusable immediately.
- **FR-016**: Managers MUST receive a notification and an email 7 days before a token expires, once per token and expiry date.
- **FR-017**: Integrations MUST be able to rotate their own token with the existing app-password rotation. Rotation (self-initiated or automatic) MUST replace the secret and MUST NOT extend the token's expiry; only a human *Renew* extends it.
- **FR-018**: Requests authenticated with a service token MUST NOT be able to create additional credentials for the account (other than rotating the calling token), manage other tokens, change the account's managers, groups or Scan-to-me settings, or confirm a delivery URL.

**Pairing**

- **FR-019**: Managers and instance admins MUST be able to create a pairing code: 6 random digits, valid 7 days, usable for N devices (1–50, default 1). The code MUST be shown once and stored only in a form that does not allow recovering it.
- **FR-020**: Devices MUST be able to pair without a session by sending account name, code and device name. On success the device receives a new token with the account's default scope and the maximum lifetime, named after the device.
- **FR-021**: A code MUST allow at most 5 wrong tries in total, also under parallel requests; then it is used up, cannot pair any further device even with the correct code, and managers are notified once. A code MUST NOT pair more devices than its N, also under parallel requests.
- **FR-022**: Pairing failures MUST return one generic response for unknown accounts, disabled accounts, accounts without an active code, expired or used-up codes and wrong codes.
- **FR-023**: A used-up or expired code MUST be replaceable with one click; replacing invalidates the previous code.
- **FR-024**: Pairing MUST NOT be subject to the instance's per-address brute-force throttling (a whole site shares one address); the per-code limit in FR-021 is the protection. Every success and failure MUST be audit-logged with the source address.

**Delivery and rotation**

- **FR-025**: A service account MUST have at most one delivery URL. Managers and instance admins set it directly. An integration MAY propose a URL with its own token; a proposed URL MUST stay inactive until a manager or admin confirms it, and managers MUST be notified of the proposal.
- **FR-026**: Delivery URLs MUST use `https`, unless the instance admin allows unencrypted delivery. They MUST NOT point to the Nextcloud server itself or to loopback, link-local or cloud-metadata addresses; private-network addresses are allowed. This MUST be checked when the URL is saved and again for the address actually connected to at delivery time.
- **FR-027**: With an active delivery URL and delivery enabled instance-wide, the system MUST rotate every token of the account once every 30 days and POST `token_id`, `token` and `expires_at` to the URL.
- **FR-028**: Delivery MUST count as successful on any 2xx response; redirects MUST NOT be followed and count as failure; each attempt MUST time out after 10 seconds.
- **FR-029**: Failed deliveries MUST be retried with backoff for 24 hours. Until success the previous secret stays valid. After 24 hours without success the pending secret MUST be discarded, the previous secret stays valid, and managers are notified. A pending secret MUST be stored encrypted and deleted as soon as delivery succeeds or is abandoned.
- **FR-030**: Changing or removing the delivery URL, revoking a token, disabling or deleting the account MUST cancel pending deliveries for the affected tokens; a pending secret MUST never be sent to a URL other than the one active when it was created.
- **FR-031**: *Send test delivery* MUST send a sample payload (containing no real secret) immediately to the active or proposed URL and show the result.
- **FR-032**: Every delivery attempt MUST be logged with time, URL, HTTP status, duration and at most the first 4 KB of the response body, never with the secret. The log is visible to managers, admins and the account's own tokens.
- **FR-033**: Instance admins MUST be able to turn delivery off instance-wide.

**Self-service for integrations**

- **FR-034**: A service token MUST be able to read its own account's details (without other tokens' secrets), propose a delivery URL (FR-025), trigger a test delivery and read the delivery log, limited to its own account.

**Scan to me**

- **FR-035**: Managers MUST be able to turn *Scan to me* on per service account and set who can receive scans: everyone on the instance (default) or selected groups.
- **FR-036**: With Scan to me on, the account's tokens (with a scope that allows file writing) MUST be able to upload a file into an eligible person's Scans folder. Uploads MUST never overwrite; colliding names get a numbered suffix; file names are sanitised so the file always lands directly in the Scans folder.
- **FR-037**: The account's tokens MUST be able to list at most the 5 most recent files that **this service account** delivered to the person within the recent-scan window (15 minutes) and that are still in the Scans folder, with name, size, modification time and thumbnail, and download one of those files for *Print again*. No other file of the person may be listed, previewed or downloaded.
- **FR-038**: The device MUST identify the person by username or by badge number (`badge:<number>`). Disabled accounts and service accounts are never eligible recipients. Unknown or ineligible recipients MUST get a generic refusal.
- **FR-039**: People MUST be able to choose their Scans folder in Files settings among folders in their own files; default `/Scans`, created on first delivery. If the chosen folder is missing or not writable, `/Scans` is used.
- **FR-040**: The profile MUST gain a *Badge number* field, private by default, set by admins (including via user provisioning), visible to the person. Badge numbers MUST be unique on the instance.
- **FR-041**: A scan delivery MUST create an Activity entry for the person ("Ward B copiers scanned *file* to your Scans folder") and attribute the write to the service account.

**Lifecycle and conversion**

- **FR-042**: Managers and admins MUST be able to disable a service account; this MUST reject every credential of the account (including any previous secret pending rotation), block pairing and stop rotation and delivery.
- **FR-043**: Deleting a service account MUST delete its tokens, pairing codes, delivery settings, pending deliveries and delivery log; files follow normal account-deletion rules.
- **FR-044**: When a manager's account is deleted, they MUST be removed as manager; if no user manager remains, admins and service-account admins MUST be notified.
- **FR-045**: Instance admins MUST be able to convert an existing personal account into a service account in place (UI and command line), naming at least one manager. Files, shares and group memberships are kept; the password and all browser sessions are removed; existing app passwords keep working, are listed as legacy credentials with an expiry of conversion date + maximum lifetime, and can be renewed or revoked. Members of the `admin` group or of groups holding delegated administration rights MUST NOT be convertible.

**Settings, activity, notifications, audit**

- **FR-046**: *Administration settings → Service accounts* MUST be delegable and offer: enable service accounts (default on), maximum token lifetime (default 90 days, range 7–365), who can be a manager, delivery on/off (default on) and allow unencrypted delivery URLs (default off). Only instance admins may change these settings; service-account admins use the section to manage accounts.
- **FR-047**: Activity for the service account and its managers MUST record: token issued/renewed/revoked/rotated, device paired, pairing code used up, group added/removed, delivery URL proposed/confirmed/changed, delivery failed for 24 h, account disabled/enabled.
- **FR-048**: Managers MUST be notified on token expiry (7 days before), used-up pairing codes, proposed delivery URLs and deliveries failed for 24 hours.
- **FR-049**: The admin audit log MUST record: account created/deleted/converted/disabled/enabled, managers changed, group membership changed, token issued/renewed/revoked, pairing success and failure, delivery URL proposed/confirmed/changed — each with the acting user or token and never with a secret.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-personal account (account name, display name, description, enabled state, default token scope, Scan-to-me on/off and receiver groups). Owns files, shares and group memberships like any account.
- **Manager entry**: Links a service account to a user or a group whose members manage it. At least one user entry per account.
- **Service token**: A credential acting as the service account: name, scope, created by, created at, expires at, lifetime, last used, last IP, device name and originating pairing code (if paired), last rotation, and a previous secret while a rotation is pending.
- **Pairing code**: A 6-digit, non-recoverable code for one account: created by, expires at, max devices, devices paired, failed attempts, state (active, exhausted, used up, expired, replaced).
- **Delivery target**: The account's single delivery URL with state (proposed/active), who set it (user or token) and when.
- **Pending delivery**: A rotated secret waiting to be delivered (encrypted), its target URL, attempts and deadline.
- **Delivery log entry**: Time, token, URL, HTTP status, duration and response excerpt (≤ 4 KB).
- **Scans folder preference**: Per person, the folder where scans are delivered (default `/Scans`).
- **Badge number**: Per person, unique profile field used to identify them at devices.
- **Scan delivery record**: Which service account delivered which file to which person and when, used to limit the recent list and *Print again*.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An installer can connect a device using a pairing code in under 1 minute from entering the server address to the device working.
- **SC-002**: A manager can issue a token, add the account to a group, or pair a device in under 2 minutes without contacting an admin.
- **SC-003**: 100% of service tokens have an expiry no later than the configured maximum lifetime, and no service token stays usable past its expiry without a human renewal.
- **SC-004**: Disabling a service account stops 100% of its credentials at their next use.
- **SC-005**: 100% of credentials that can act as a service account are listed on its page with last-used information; in a support case an admin can identify which device or integration used the account in under 5 minutes.
- **SC-006**: A pairing code is never guessed with more than 5 wrong tries, and never pairs more devices than allowed, under 50 parallel requests.
- **SC-007**: With a working receiver, ≥ 99% of automatic rotations are delivered on the first attempt, and no integration loses access because of a failed delivery within the 24-hour retry window.
- **SC-008**: A person at a shared copier finds a "Scan to me" scan in their own Scans folder within 10 seconds of the scan finishing, and can see it in the device's recent list.
- **SC-009**: Within one quarter after release, support tickets about broken integrations after shared-account password changes drop by at least 50% for instances using service accounts.
- **SC-010**: At least 3 of the 4 design partners run their primary use case on service accounts during the beta.

## Assumptions

Decisions made without stakeholder input (nobody was available to answer questions). Several deliberately tighten the PRD where its wording would weaken security; these are flagged **(deviation from PRD)** and should be reviewed with Product and Security.

- **Rotation does not extend expiry (deviation from PRD FR-8/FR-13).** The PRD lets every rotation start a new lifetime. That would let an integration (or a stolen token) keep itself alive forever without anyone looking at the account, contradicting G4 and the "looked at at least once a quarter" ask. Rotation replaces the secret only; *Renew* by a manager extends the lifetime, and managers are reminded 7 days ahead.
- **Group access is limited to the manager's own groups (deviation from PRD FR-4).** The PRD allows any group the instance allows sharing with. A manager could then add the account to a group they don't belong to and read that group's data with a token they issue themselves. Managers may only add groups they are a member or group admin of; instance admins may use any group. No one can put a service account into `admin` or a group with delegated administration rights, or make it a group admin.
- **Delivery URLs set by a token need manager confirmation (deviation from PRD FR-12).** Automatic rotation sends every token of the account to the delivery URL. If a token, possibly narrowly scoped or leaked from a device, could set the URL, it could collect all of the account's secrets. A token can still propose its URL during setup; it becomes active once a manager confirms it.
- **Delivery redirects are not followed (deviation from PRD §8.3).** Following a redirect would send the secret to a host nobody configured. Login gateways should let the delivery path through.
- **Delivery destinations.** Private-network addresses stay allowed, as the PRD requires for LAN hubs. The Nextcloud server itself, loopback, link-local and cloud-metadata addresses are always refused, and the check also covers the address actually connected to. Delivery requires `https` by default; admins can allow `http` for LAN hubs such as the Rheinfeld example (`http://scanhub.rk.lan:8080/...`).
- **When delivery never succeeds.** After the 24-hour retry window the pending secret is discarded and the old secret stays valid (still bounded by its expiry). The rotation is tried again in the next cycle.
- **Scan to me reading is limited (deviation from PRD FR-17).** A username or badge number typed on a shared keypad is not authentication, and copier tokens sit on shared devices and hubs. Letting a token list and download anything in a person's Scans folder (which may point at `/Documents/Referrals`) would expose medical documents to anyone at the copier. The recent list and *Print again* cover only files this service account delivered to that person in the last 15 minutes, which covers "see that it arrived and reprint a bad printout".
- **Badge numbers are set by admins and unique (deviation from PRD FR-19).** If people could edit their own badge number, someone could take a colleague's number and receive their scans. Admins (or user provisioning/directory sync) set badge numbers; the person can see theirs.
- **Conversion is admin-only and safeguarded.** Converting an account hands its data and credentials to managers, so only instance admins may convert, never admin or delegated-admin accounts. Existing app passwords are kept as the PRD asks, but they are listed, get the maximum lifetime from the conversion date, and can be renewed or revoked like any token, so G4/G5 also hold for converted accounts.
- **Pairing protection.** Per-address brute-force throttling is skipped as the PRD requests. The per-code limit is enforced atomically, so parallel requests can't get more than 5 tries or more than N pairings. All failures look the same, so account names and code state can't be probed. A code exhausted by someone guessing on purpose is a nuisance, not a breach: managers are notified and replace it with one click.
- **Service tokens can't escalate.** A service token cannot mint further credentials, manage tokens, managers, groups or Scan-to-me settings, or confirm delivery URLs. Those actions are for managers and admins.
- **Token expiry beyond maximum** is refused in the UI/API rather than silently capped.
- **Service-account admins** (delegated) create accounts, change managers and see all service accounts. Deleting accounts, converting accounts and changing instance settings are for instance admins only, matching the persona table in the PRD.
- **Default token scope for pairing** is an account-level setting managed by managers, defaulting to *Everything this account can reach*.
- **The *Service* badge appears in both the Accounts list and the sharing dialog** (PRD open question 1, design leaning "both"). People sharing data with a service account should know it is not a person.
- **Out of scope for this release:** per-device icon sets (open question 2), *Send to copier* from the Files app (open question 3), federation, OAuth2 client credentials, changes to how token scopes work, converting a service account back into a personal account.
- **Default Scans folder name** is `/Scans`, not localised (open question 4); people can choose any folder.
- **Manager policy narrowing** does not remove existing managers automatically; it applies to new assignments.
- **Dependencies:** the existing token-scope mechanism and picker, the existing app-password rotation, delegated administration settings, the profile/account property system, Activity, notifications, admin audit logging, background jobs and the outgoing HTTP client with local-address protection.
- **Success criteria SC-009/SC-010** are measured by Product through support ticket tagging and the design-partner beta; the other criteria are verifiable in testing.
