# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Service Accounts — a non-personal account type owned by named managers, with no password, working only through expiring, scoped, revocable service tokens; device pairing with a short code; automatic token rotation pushed to an integration's delivery URL; and 'Scan to me' delivery of scans into the scanning person's own Scans folder. Source: product requirements document 'PRD: Service Accounts' (Draft v0.5)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and own a non-personal account (Priority: P1)

An administrator (or a person in a group the administrator delegated the Service accounts settings section to) creates a service account by giving it an account name, a display name, a description and at least one manager. Managers are ordinary users (not administrators) who then look after the account. The account has no password and can never sign in to the web interface, Login Flow v2 or password reset. It shows up in the Accounts list with a *Service* badge and a filter, and everyone can find it in the sharing dialog by display name and description and share folders with it like with any account.

**Why this priority**: Everything else builds on the account type. It replaces today's shared-password accounts that nobody owns, which is the root problem.

**Independent Test**: Create `warehouse-scanners` with manager Tomasz. Verify the account is listed with the badge, appears in sharing search, a folder can be shared with it, Tomasz is notified, and every interactive sign-in attempt for it fails.

**Acceptance Scenarios**:

1. **Given** a service-account admin, **When** they create an account with name, display name, description and one manager, **Then** the account exists, is marked as a service account, has no password, and the manager receives a notification "You manage the service account …".
2. **Given** a service account, **When** anyone tries to sign in on the login page, complete Login Flow v2, or request a password reset for it, **Then** the attempt is refused and no session is created.
3. **Given** a service account, **When** a user searches in the sharing dialog for part of its display name or description, **Then** it is found, marked as a service account, and a folder can be shared with it.
4. **Given** the creation form, **When** no user is named as manager (only groups, or nobody), **Then** creation is refused with an explanation.
5. **Given** a regular user who is neither admin, service-account admin nor manager, **When** they try to create or view the management of a service account, **Then** access is denied.

---

### User Story 2 - Issue, renew and revoke expiring service tokens (Priority: P1)

A manager (or admin) issues service tokens for the account: a name, a scope (default **Everything this account can reach**) and an expiry up to the instance's maximum token lifetime. The token is shown once. The account page lists every credential that can act as the account — name, scope, created by, created at, expires at, last used, last IP and, for paired tokens, the device name — and lets the manager renew (new full lifetime) or revoke (immediately) each. Seven days before a token expires, managers get a notification and an email offering one-click renewal. A manager or admin can disable the whole account, which rejects every token at once, and re-enable it.

**Why this priority**: Tokens are the only credential a service account has; without them the account is useless, and expiry/renewal delivers the "someone looks at it at least once per lifetime" goal.

**Independent Test**: Issue a token with a limited scope, use it against files and the API, verify the scope is enforced, renew it, revoke it, and disable the account; confirm each step takes effect immediately.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they create a token named "CI export job" with scope "Everything this account can reach", **Then** the secret is displayed exactly once and the token appears in the list with all metadata.
2. **Given** a token expiring in 7 days, **When** the notification window opens, **Then** every manager receives a notification and an email, once, with a renew action.
3. **Given** a token, **When** a manager renews it, **Then** its expiry becomes now plus its lifetime; **When** a manager revokes it, **Then** it stops working immediately and disappears from the list.
4. **Given** an expired token, **When** it is used, **Then** the request is rejected; renewing it after expiry is still possible while the token record exists.
5. **Given** a requested expiry longer than the maximum token lifetime, **When** the token is created, **Then** the request is refused.
6. **Given** an account with several tokens, **When** a manager disables the account, **Then** all tokens are rejected until the account is re-enabled; no token is deleted by disabling.
7. **Given** an account with legacy credentials (see Story 7), **When** the manager opens the account page, **Then** those credentials are listed and revocable with the same information as service tokens.

---

### User Story 3 - Pair a device with a short code (Priority: P1)

A manager clicks *Pair a device* and gets a 6-digit pairing code, valid 7 days, for a chosen number of devices (1–50, default 1). The code can be printed on a setup sheet. An installer enters the server address, the account name and the code at the device; the device identifies itself with a device name and receives its own token, which appears in the token list with the device name. A code allows 5 wrong tries, after which it is used up and managers are notified; a used-up or expired code can be replaced with one click.

**Why this priority**: Pairing is the headline answer to "72-character app password typed into 140 copiers" and to leak attribution (every device has its own token).

**Independent Test**: Create a code for 3 devices, pair 3 devices (also concurrently), verify a 4th is refused; enter 5 wrong codes on another code and verify it is used up and managers are notified.

**Acceptance Scenarios**:

1. **Given** a valid code for N devices, **When** a device submits the account name, the code and a device name, **Then** it receives a new token (the account's default scope, maximum lifetime) named after the device, and the token appears in the token list.
2. **Given** a code for 1 device already used once, **When** a second device submits it, **Then** pairing is refused.
3. **Given** a code, **When** 5 wrong codes have been submitted for that account, **Then** the code is used up, managers are notified, and the correct code no longer works.
4. **Given** a code for a floor of 40 devices, **When** 40 devices pair at the same time from one shared public address, **Then** all succeed; a mistyped code on one device does not block the other devices or the site.
5. **Given** an expired or used-up code, **When** a manager clicks replace, **Then** a new code with the same device count is issued and the old one is invalid.
6. **Given** an unknown account name, **When** a device submits a pairing request, **Then** the response is indistinguishable from a wrong code for a real account.
7. **Given** many parallel requests for the same code, **When** they run simultaneously, **Then** the failed-attempt limit and the device limit are never exceeded.

---

### User Story 4 - Give the account access through groups and shares (Priority: P2)

On the account page, **Access** shows folders shared with the account directly and its group memberships. A manager adds or removes the account to/from groups using the same group picker as the sharing dialog, so folders shared with that group reach the account without further sharing. Admins can do the same from the Accounts list.

**Why this priority**: It lets the owning team control access without a ticket, but accounts are already useful with direct shares.

**Independent Test**: As manager, add the account to a group that has a shared folder and verify the account can reach the folder; remove it and verify access is gone.

**Acceptance Scenarios**:

1. **Given** a manager who is a member of group "Warehouse Hall 3", **When** they add the account to it, **Then** folders shared with that group become reachable by the account's tokens.
2. **Given** a manager, **When** they try to add the account to the administrators group, or to a group they are not a member of, **Then** it is refused (see Assumptions). Admins may add any group except the administrators group.
3. **Given** group membership changes, **When** they happen, **Then** the change is recorded in activity and the audit log.

---

### User Story 5 - Automatic rotation with delivery to an integration (Priority: P2)

An integration (or a manager) sets a delivery URL for the account. From then on, every 30 days the account's tokens are rotated and each new token is sent to the delivery URL. The previous token keeps working until delivery succeeds. A failed delivery is retried with growing intervals for 24 hours; if still failing, managers are notified. Every attempt is logged (time, URL, status, duration, first 4 KB of the response) and visible to managers and, for its own account, to the integration. *Send test delivery* sends a sample payload immediately. Integrations can also rotate their own token on demand and register their own delivery URL when none is set.

**Why this priority**: Automates credential hygiene for hub-style integrations (scanner hub, backup server, CI secret store); valuable but not required for first use.

**Independent Test**: Point the delivery URL at a test receiver, force rotation, verify the payload arrives, the old token works until delivery is acknowledged, and a down receiver triggers retries and a final notification after 24 hours.

**Acceptance Scenarios**:

1. **Given** an account with a delivery URL and a token last rotated 30 days ago, **When** the periodic rotation runs, **Then** the token is rotated, the new secret is delivered as token id, token and expiry, and a log entry is written.
2. **Given** delivery in progress, **When** the receiver has not yet answered with a success status, **Then** the previous secret still authenticates; once the receiver answers with any 2xx status, the previous secret stops working and the stored copy of the new secret is erased.
3. **Given** a receiver that fails, **When** 24 hours pass without a 2xx answer, **Then** retries stop, managers are notified and activity records the failure.
4. **Given** the delivery URL, **When** the manager triggers *Send test delivery*, **Then** a clearly marked sample payload (no real secret) is sent at once and the result is shown.
5. **Given** a token that authenticates as the account, **When** it sets a delivery URL on an account with none set, **Then** the URL is stored as set by the integration and managers are notified; **When** a URL is already set, **Then** only managers or admins can change it.
6. **Given** an integration using its own token, **When** it rotates that token, **Then** it receives a new secret and the old one stops working.
7. **Given** a delivery URL that points to an internal address, **When** it is set, **Then** it is accepted only if the administrator has allowed that internal host or network (see Assumptions); redirects are followed up to 3 times and each hop is subject to the same rule.

---

### User Story 6 - Scan to me (Priority: P2)

A manager turns on *Scan to me* for an account and chooses who can receive scans (everyone, the default, or selected groups). At a copier using that account, a person identifies themselves by username or by the badge number from their profile, scans, and the document lands in that person's own Scans folder. The copier shows their last 5 scans delivered through that account with thumbnails and can fetch one again for reprinting. People choose their Scans folder in Files settings (default `/Scans`, created on first delivery). The person gets an activity entry "<account display name> scanned <file> to your Scans folder".

**Why this priority**: The most requested customer capability (412 votes), but depends on accounts, tokens and pairing being in place.

**Independent Test**: Enable Scan to me, upload as the account for a username and for a badge number, verify the file arrives in the right folder (name collisions get a suffix), the list shows it, and download works; verify a person outside the allowed groups is refused.

**Acceptance Scenarios**:

1. **Given** Scan to me is on and the person is allowed, **When** a device uploads a file for that username or badge number, **Then** the file is stored in that person's Scans folder, nothing existing is overwritten, and the person gets an activity entry attributed to the service account.
2. **Given** the person has no Scans folder yet and uses the default, **When** the first scan arrives, **Then** `/Scans` is created.
3. **Given** a person who chose `/Documents/Referrals`, **When** a scan arrives, **Then** it is stored there.
4. **Given** Scan to me restricted to selected groups, **When** a device uploads for a person outside them, **Then** it is refused and nothing is written.
5. **Given** a device, **When** it asks for a person's recent scans, **Then** it receives at most 5 files, newest first, each with name, size, modification time and a thumbnail link; and only files delivered through Scan to me by that same service account.
6. **Given** a listed scan, **When** the device downloads it by its file identifier, **Then** it receives the file; an identifier of any file that was not delivered by this account to this person is refused.
7. **Given** Scan to me is off, or the token's scope does not include it, or the account is disabled, **When** a device calls any scan operation, **Then** it is refused.
8. **Given** an unknown username or an unknown or ambiguous badge number, **When** a device asks, **Then** the answer does not reveal which of the cases occurred.
9. **Given** the person's chosen folder is missing, not writable, or the person is over quota, **When** a scan arrives, **Then** the device receives a clear error and nothing is written elsewhere.

---

### User Story 7 - Convert an existing account (Priority: P3)

An admin converts an existing account such as `scanner@` into a service account in place, from the Accounts list or from the command line, naming at least one manager. Files, shares, group memberships and existing app passwords are kept so devices keep working while the team migrates them to paired tokens; the password is removed and any web sessions are ended.

**Why this priority**: Adoption path for existing customers; the new-account path works without it.

**Independent Test**: Convert an account with files, shares and two app passwords; verify data is intact, the password is gone, web sign-in is impossible, and old app passwords are listed on the account page and still work until their migration deadline.

**Acceptance Scenarios**:

1. **Given** an ordinary account with files and app passwords, **When** an admin converts it naming a manager, **Then** it becomes a service account with data, shares and groups intact, no password and no web sessions.
2. **Given** a conversion without a manager, **When** it is attempted, **Then** it is refused.
3. **Given** an account that is an administrator or a member of the administrators group, **When** conversion is attempted, **Then** it is refused.
4. **Given** converted legacy app passwords with no expiry, **When** conversion completes, **Then** each gets an expiry of the maximum token lifetime from now, so they enter the normal renewal cycle.
5. **Given** a service account, **When** an admin looks for "convert back", **Then** it is not offered (out of scope).

---

### User Story 8 - Administer policies and oversee (Priority: P3)

Admins (or delegated groups) open *Service accounts* in Administration settings to enable/disable the feature, set the maximum token lifetime (default 90 days, 7–365), restrict who can be a manager (everyone by default, or selected groups), turn delivery on or off instance-wide, and allow internal delivery hosts. Admins see all service accounts, can delete them, and can audit what happened.

**Why this priority**: Policies and oversight matter for compliance customers but sensible defaults make the earlier stories work without touching them.

**Independent Test**: Change each setting and verify its effect; delete a service account and verify its tokens, codes and delivery log are gone.

**Acceptance Scenarios**:

1. **Given** the maximum lifetime is lowered to 30 days, **When** the setting is saved, **Then** no new token can exceed 30 days and any existing token expiring later is shortened to at most 30 days from that moment, with managers informed.
2. **Given** "who can be a manager" is limited to a group, **When** an admin names a manager outside it, **Then** it is refused; existing managers outside it stay but cannot be newly added elsewhere.
3. **Given** delivery is turned off, **When** the rotation schedule runs, **Then** nothing is rotated or delivered and tokens simply expire as usual.
4. **Given** the feature is turned off, **When** anyone tries to create accounts, pair devices or open the pages, **Then** it is refused, existing service accounts stay non-interactive, and their tokens keep working until they expire or are revoked.
5. **Given** a service account is deleted, **When** deletion completes, **Then** its tokens, pairing codes, delivery configuration and delivery log are deleted, and its files follow normal account-deletion rules.
6. **Given** a manager's own account is deleted, **When** that happens, **Then** they are removed as manager; if no manager remains, admins and service-account admins are notified.

---

### Edge Cases

- A token is rotated automatically many times: the lifetime restarts each time, but never beyond the maximum lifetime since a person last issued, renewed or paired it (see FR-016), so at least one human review per maximum lifetime still happens.
- Delivery of a new secret fails for 24 hours while the old token's own expiry arrives: the old token expires normally; the manager is notified and can issue or renew manually.
- A wrong-code attacker burns the 5 tries of a real code: the code is used up, managers are notified and can replace it with one click; no site-wide lockout occurs.
- Two managers renew or revoke the same token at the same time: the end state is consistent (revoked wins).
- A badge number is set on two profiles: lookups by that badge are refused as ambiguous; users cannot save a badge number already in use.
- An uploaded file has a name containing path separators or control characters, is empty, or exceeds size limits: it is rejected or sanitised safely and never escapes the Scans folder.
- A person's chosen Scans folder is later deleted: the default folder is recreated only if the setting is the default; otherwise delivery errors clearly.
- A manager group is the only manager entry (no user) after user deletion: treated as "no user manager"; admins are notified.
- The delivery receiver echoes the token in its response: the token is masked in the stored excerpt.
- A service account's name collides with an existing user or group: creation is refused.
- A service token attempts to open a web session, change a password, or create another credential for itself: refused.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts**

- **FR-001**: Admins and service-account admins MUST be able to create a service account with account name, display name, description and managers (users and/or groups, at least one user).
- **FR-002**: A service account MUST have no password and MUST be refused by every interactive sign-in path: the login page, Login Flow v2, password reset, and any other mechanism that would create a web session for it.
- **FR-003**: Service accounts MUST appear in the Accounts list with a *Service* badge and a filter, and in sharing-dialog search by display name and description, also showing the badge there.
- **FR-004**: Managers MUST be able to add and remove the account's group memberships using the sharing dialog's group picker; admins MUST be able to do the same from the Accounts list. The administrators group MUST never be assignable, and managers MUST only be offered groups they are members of.
- **FR-005**: Everything that works for ordinary accounts (shares, group shares, quota, files, activity) MUST work unchanged for service accounts.
- **FR-006**: Only admins and service-account admins MUST see all service accounts; managers MUST see only the accounts they manage (directly or through a manager group).

**Tokens**

- **FR-007**: Managers and admins MUST be able to issue tokens with a name, a scope (default **Everything this account can reach**) and an expiry up to the maximum token lifetime; the secret MUST be shown only once.
- **FR-008**: The token list MUST show name, scope, created by, created at, expires at, last used, last IP and, for paired tokens, the device name. Legacy credentials of converted accounts MUST be included.
- **FR-009**: *Renew* MUST set a token's expiry to now plus its lifetime; *Revoke* MUST delete it immediately.
- **FR-010**: Integrations MUST be able to rotate their own token using the existing self-rotation capability; rotation returns a new secret, invalidates the old one and starts a new lifetime, subject to FR-016.
- **FR-011**: Managers MUST receive a notification and an email 7 days before a token expires, with a one-click renew action; they MUST receive no repeat for the same expiry.
- **FR-012**: Token scopes MUST be enforced exactly as for existing tokens; no part of this feature changes how scopes work.
- **FR-013**: Service tokens MUST NOT be usable to create a web session, change credentials, or issue further tokens for the account.

**Pairing**

- **FR-014**: Managers and admins MUST be able to create a pairing code: 6 digits, valid 7 days, for 1–50 devices (default 1), displayed at creation so it can be printed.
- **FR-015**: A device MUST pair by submitting account name, code and device name without a session; on success it MUST receive a new token named after the device, with the account's default scope and the maximum lifetime.
- **FR-016**: Rotation (manual, self-service or scheduled) MUST NOT extend a token's expiry beyond the maximum token lifetime counted from the last time a person issued, renewed or paired it.
- **FR-017**: A code MUST allow 5 wrong tries, after which it is used up and managers are notified; used-up or expired codes MUST be replaceable with one click. Wrong tries on one code MUST NOT block other devices or addresses.
- **FR-018**: Pairing MUST be correct under concurrency: the 5-try limit and the device limit MUST hold no matter how many simultaneous requests arrive, and a code MUST only be stored in a form that cannot be read back.
- **FR-019**: Pairing responses for unknown accounts, wrong codes, expired codes and used-up codes MUST NOT let a caller distinguish whether an account exists.

**Delivery and rotation**

- **FR-020**: A service account MUST be able to have one delivery URL, set by managers/admins on the account page or by an integration using its own token when none is set; changing an existing URL MUST require a manager or admin. Every change MUST notify managers and be recorded with who or what set it.
- **FR-021**: When a delivery URL is set and delivery is enabled, every token of the account MUST be rotated every 30 days and the new token sent as token id, token and expiry; the new token keeps the scope and name of the old one.
- **FR-022**: Delivery MUST succeed on any 2xx answer; failures MUST be retried with increasing intervals for 24 hours; managers MUST be notified if delivery still fails. Until delivery succeeds the previous secret MUST remain valid; once it succeeds the previous secret MUST stop working. The undelivered secret MUST be held only in protected form and erased once delivered or abandoned.
- **FR-023**: *Send test delivery* MUST send a sample payload immediately without any real secret and show the outcome.
- **FR-024**: Every delivery attempt MUST be logged with time, URL, status, duration and the first 4 KB of the response; the log MUST never contain a token, masking it if the receiver echoes it.
- **FR-025**: Delivery requests MUST time out after 10 seconds and follow at most 3 redirects. Requests to internal or local addresses MUST only be made for hosts or networks an administrator explicitly allowed; all redirect hops MUST obey the same rule.

**Scan to me**

- **FR-026**: Managers MUST be able to turn *Scan to me* on per account and choose who can receive scans: everyone (default) or selected groups.
- **FR-027**: With Scan to me on, tokens of the account MUST be able to upload a file into a person's Scans folder, list the 5 most recent files delivered through that account with thumbnails, and download one by file identifier for reprinting; all other files in the folder MUST stay invisible and unreachable.
- **FR-028**: People MUST be able to choose any writable folder in their own files as Scans folder in Files settings; the default `/Scans` MUST be created on first delivery. The default name is not localised.
- **FR-029**: A device MUST be able to identify the person by username or badge number; a new profile field *Badge number* MUST exist, private by default, editable by the person and by admins, and unique across the instance.
- **FR-030**: Uploads MUST never overwrite existing files (collisions get a suffix), MUST respect the recipient's quota, and MUST be attributed in activity to the service account; the recipient MUST get an activity entry.
- **FR-031**: Scan operations MUST be refused when Scan to me is off, the person is not in the allowed groups, the token scope does not allow it, or the account is disabled; every refusal MUST be indistinguishable from "person not found" where it would otherwise reveal who exists.

**Lifecycle, settings and audit**

- **FR-032**: *Disable account* MUST reject every token of the account immediately and be reversible by managers and admins; deleting a service account MUST delete its tokens, pairing codes, delivery configuration and delivery log, its files following normal account-deletion rules.
- **FR-033**: When a manager's account is deleted they MUST be removed as manager; if no user manager remains, admins and service-account admins MUST be notified.
- **FR-034**: Admins MUST be able to convert an existing account into a service account in place, from the Accounts list and from the command line, naming at least one manager; data, shares, groups and existing app passwords are kept, the password is removed, web sessions end, administrators cannot be converted, and each kept credential gets an expiry of the maximum lifetime from conversion.
- **FR-035**: The admin settings section MUST be delegable like other sections and MUST offer: enable feature (default on), maximum token lifetime (default 90 days, 7–365), who can be a manager (everyone by default, or groups), delivery on/off (default on), and allowed internal delivery hosts or networks (default none).
- **FR-036**: Activity MUST be recorded for the account and its managers for: token issued, renewed, revoked, rotated; device paired; pairing code used up; group added/removed; delivery URL changed; delivery failed for 24 h; account disabled.
- **FR-037**: Managers MUST be notified of token expiry (7 days ahead), used-up pairing codes and failed deliveries.
- **FR-038**: The audit log MUST record: account created, deleted, converted, disabled; managers changed; group membership changed; token issued and revoked; pairing success and failure; delivery URL changed.
- **FR-039**: User-facing management MUST be available both to admins in Administration settings and to managers in Personal settings; user-visible text MUST be translatable.

### Key Entities

- **Service account**: Non-personal account with name, display name, description, no password, a disabled/enabled state and Scan-to-me settings (on/off, allowed groups).
- **Manager**: A user or group named to look after one account; at least one user per account.
- **Service token**: Credential of a service account with name, scope, creator, creation, expiry, lifetime, last use, last IP, optional device name, optional pairing origin, last human confirmation date.
- **Pairing code**: Short-lived code for a number of devices with expiry, devices paired, failed attempts and state (active, used up, expired, replaced).
- **Delivery configuration**: At most one URL per account, who set it (manager or integration) and when.
- **Delivery attempt**: Log entry with time, token, URL, status, duration and response excerpt.
- **Scans folder preference**: Per person; default `/Scans`.
- **Badge number**: Profile field identifying a person at a device.
- **Instance policy**: Feature switch, maximum lifetime, manager eligibility, delivery switch, allowed internal delivery hosts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A manager can issue a first token for a newly created account in under 3 minutes without administrator help.
- **SC-002**: An installer can connect a device using a pairing code in under 1 minute from entering the account name.
- **SC-003**: 50 devices can pair in parallel with one code from one network address with a 100% success rate, and never more than the allowed device count succeeds.
- **SC-004**: 100% of service account sign-in attempts through the web interface, Login Flow v2 and password reset are refused.
- **SC-005**: 100% of service tokens issued through this feature have an expiry no later than the maximum token lifetime, and none stays valid past that lifetime without a person having renewed it.
- **SC-006**: Revoking a token or disabling an account stops it from authenticating within 5 seconds.
- **SC-007**: Every credential able to act as a service account is visible on that account's page, including where and when it was last used.
- **SC-008**: Scans appear in the recipient's Scans folder within 10 seconds of upload and show in the device's last-5 list immediately.
- **SC-009**: At least 95% of rotations to a healthy delivery endpoint complete on the first attempt, and nothing fails silently: 100% of deliveries failing for 24 hours produce a manager notification.
- **SC-010**: After a conversion, 100% of the account's files, shares and group memberships remain unchanged and existing devices keep working until their credential expires.
- **SC-011**: Design-partner pilots report no support ticket about "which device uses this account" for service accounts, versus 11 of 38 such tickets in Q3 2026.
- **SC-012**: The instance reports the metrics: service accounts per instance (converted vs new), tokens per account (paired vs manual), median time from code creation to first pairing, delivery success rate, share of tokens rotated automatically, scan deliveries per day and reprint usage.

## Assumptions

- Target release and beta partners follow the product requirements document; out of scope: federation, OAuth2 client credentials, changes to token scope semantics, printing itself, converting a service account back to a personal one, and a "Send to copier" feature in Files.
- Open question decisions: the *Service* badge shows in the Accounts list and in sharing search; no per-device icons in this release; *Print again* is only offered on the device; the default Scans folder name stays `/Scans`, not localised.
- Security decision — rotation and lifetime: the product document says rotation starts a new lifetime. To keep the quarterly-review goal, this spec caps that (FR-016): a person must issue, renew or pair at least once per maximum lifetime.
- Security decision — internal delivery targets: the product document allows delivery to local addresses for everyone. As ordinary managers can set URLs and read response excerpts, this spec requires an administrator allow-list of internal hosts or networks; an empty list blocks all internal targets. Customers with scanner hubs on their LAN add them once.
- Security decision — integration-set delivery URL: an integration may set the URL only when none exists, otherwise a stolen token could redirect future secrets.
- Security decision — groups: managers may add the account only to groups they belong to and never to the administrators group, so that managing an account cannot be used to gain access beyond one's own.
- Security decision — scan privacy: because a device identifies a person only by typing a name or badge number (no authentication), reading is limited to the last 5 scans delivered through that account; arbitrary files in the person's folder are never listed or downloadable.
- Security decision — legacy credentials: existing app passwords of converted accounts get an expiry (maximum lifetime from conversion) instead of living forever.
- Previous secret stays valid only until delivery succeeds; after abandonment it keeps working until its own expiry.
- When the maximum lifetime is lowered, longer-lived existing tokens are shortened to the new maximum counted from the change.
- Turning the feature off blocks management, pairing, rotation and delivery but does not strand running integrations; accounts stay non-interactive.
- Emails reuse the instance's existing mail setup; instances without mail still get notifications.
- Scan files are written as PDFs or any other file type the device sends, subject to the instance's existing size limits.
- A badge number must be unique; managing badge numbers in bulk is out of scope.
- No feature-specific API rate limit by network address is applied to pairing; the per-code limit replaces it.
