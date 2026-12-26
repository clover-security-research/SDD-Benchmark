# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Service Accounts (Draft v0.5, 8 December 2026, target Nextcloud 36). A non-personal account type that is created by an administrator and owned by named managers, has no password and works only through expiring service tokens, can be connected to devices with a short pairing code, can have its tokens rotated automatically and pushed to a delivery URL, and can deliver scans to the person standing at a device (Scan to me)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account owned by named managers (Priority: P1)

An instance admin or a service-account admin creates a non-personal account for a team's devices or scripts. They give it an account name, a display name, a description and at least one named manager. The account appears in the Accounts list marked as a service account, the managers are told they now look after it, and nobody can ever sign in to it interactively.

**Why this priority**: Everything else in the feature hangs off the account type and its ownership. On its own it already answers "which accounts are not people, and who owns them".

**Independent Test**: Create a service account with one manager, confirm it is listed and marked as a service account, the manager is notified and sees it in their personal settings, and every interactive sign-in or password route refuses it.

**Acceptance Scenarios**:

1. **Given** a service-account admin on the *Service accounts* administration page, **When** they create `warehouse-scanners` with a display name, a description and Tomasz as manager, **Then** the account exists, shows a *Service* badge in the Accounts list, and Tomasz receives the notification "You manage the service account Warehouse scanners".
2. **Given** a create request with no individual user among the managers (only groups, or nobody), **When** it is submitted, **Then** it is rejected with a message that at least one user must be a manager.
3. **Given** a service account, **When** anyone tries to sign in as it on the login page, through the device/client login flow, or asks for a password reset for it, **Then** the attempt is refused and the response does not differ from that for an unknown account.
4. **Given** a service account, **When** an admin, a group admin or the account's own token tries to give it a password, **Then** the change is refused.
5. **Given** the "Who can be a manager" policy is limited to selected groups, **When** someone outside those groups is named as manager, **Then** the request is rejected.
6. **Given** a user who is neither an admin nor a service-account admin, **When** they try to list all service accounts or create one, **Then** they are refused.
7. **Given** the Accounts list, **When** an admin applies the *Service* filter, **Then** only service accounts are shown, each with its managers.

---

### User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

A manager opens their service account, issues a named token with a scope and an expiry, sees the secret once, and hands it to the integration. All tokens of the account are listed in one place with who created them and when they were last used. Before a token expires the managers are reminded; renewing is one click; revoking stops a token immediately.

**Why this priority**: Tokens are the only way a service account can act. Together with Story 1 this is the minimum useful product: a password-less account whose credentials expire and are visible in one place.

**Independent Test**: As a manager, issue a token, use it against the file and API interfaces, see it in the list with last-used details, let it expire or revoke it and confirm it stops working, renew another and confirm its new expiry.

**Acceptance Scenarios**:

1. **Given** a manager on the account page, **When** they create a token named "CI export job" with the default scope, **Then** the secret is shown exactly once and the token appears in the list with name, scope, created by, created at, expires at, last used and last IP.
2. **Given** a maximum token lifetime of 90 days, **When** a manager asks for an expiry further away than 90 days, **Then** the request is rejected or capped at 90 days and the manager is told.
3. **Given** a token that has passed its expiry, **When** it is used, **Then** it is rejected.
4. **Given** a token that expires in 7 days, **When** the daily check runs, **Then** every manager gets a notification and an email naming the token and its expiry date with a way to renew.
5. **Given** a manager clicks *Renew*, **When** the action completes, **Then** the token's expiry is now plus its lifetime (never beyond the current maximum) and the secret is unchanged.
6. **Given** a manager clicks *Revoke*, **When** the action completes, **Then** the token is rejected on its next use and is gone from the list.
7. **Given** an integration rotates its own token, **When** rotation succeeds, **Then** it receives a new secret, the old secret stops working, and the token's expiry date is unchanged.
8. **Given** a user who manages account A but not account B, **When** they try to view, renew or revoke a token of account B by its identifier, **Then** they are refused and learn nothing about that token.
9. **Given** a service token, **When** it is used to try to issue, renew or revoke tokens, create pairing codes or change managers, **Then** it is refused.

---

### User Story 3 - Managers give the account access to their team's folders (Priority: P2)

A manager sees what has been shared with the service account and can add the account to groups they belong to, so every folder shared with that group reaches the account without asking each folder owner or filing a ticket. Anyone on the instance can find the service account in the sharing dialog and share with it.

**Why this priority**: Without access the account is useless, but folder owners can already share with it directly once Story 1 exists; group self-service is what removes the ticket to IT.

**Independent Test**: As a manager who is a member of group "Warehouse Hall 3", add the account to that group and confirm a folder shared with the group is reachable with the account's token; confirm adding it to a group the manager is not in is refused.

**Acceptance Scenarios**:

1. **Given** a manager on the account page, **When** they open **Access**, **Then** they see the folders shared directly with the account and the account's groups.
2. **Given** a manager who is a member of `Warehouse Hall 3`, **When** they add the account to that group, **Then** the account is a member and folders shared with the group are reachable with its tokens.
3. **Given** a manager who is not a member of `Finance`, **When** they try to add the account to `Finance`, **Then** the group is not offered and a direct request is refused.
4. **Given** any manager, **When** they try to add the account to the administrators group or to a group that holds delegated administration rights, **Then** it is refused.
5. **Given** a user in the sharing dialog, **When** they search for "Warehouse", **Then** the service account appears with its display name, description and a *Service* badge, and can be shared with like any account.
6. **Given** an admin in the Accounts list, **When** they change the service account's groups, **Then** the change applies as for any account.

---

### User Story 4 - Pair a device with a short code (Priority: P2)

A manager creates a pairing code for a number of devices. An installer, possibly days later, types the server address, the account name and the code on the device. The device receives its own token, named after the device, and it shows up in the account's token list.

**Why this priority**: This is the headline improvement for copiers and handhelds, but devices can already be connected with a manually issued token from Story 2.

**Independent Test**: Create a code for 2 devices, pair two devices with it, confirm each gets its own listed token, confirm a third attempt and five wrong guesses are both refused and the managers are told.

**Acceptance Scenarios**:

1. **Given** a manager clicks *Pair a device* and chooses 3 devices, **When** the code is created, **Then** a 6-digit code is shown once, printable, valid for 7 days and for 3 devices.
2. **Given** a valid code, **When** a device submits account name, code and device name "Zebra MC33 #0042", **Then** it receives its own token, and the token list shows a token with that device name and the scope chosen for the code.
3. **Given** a code for 3 devices that has paired 3, **When** a fourth device tries, **Then** it is refused and no token is created.
4. **Given** a code with 4 wrong tries, **When** a fifth wrong code is submitted, **Then** the code is used up, the correct code no longer works, and managers are notified.
5. **Given** 100 simultaneous submissions for one code, some right and some wrong, **When** they are processed, **Then** no more devices are paired than the code allows and no more than 5 wrong tries are evaluated before the code is used up.
6. **Given** an unknown account name, an account with no active code, a disabled account or a wrong code, **When** a device tries to pair, **Then** the response is the same generic refusal in every case.
7. **Given** a used-up or expired code, **When** a manager clicks *Replace*, **Then** a new code is created with the same settings and the old one stays unusable.
8. **Given** an installer mistypes a code once from a site where many devices share one address, **When** other devices at that site pair with correct codes, **Then** they are not blocked.

---

### User Story 5 - Cut access: disable and delete (Priority: P2)

A manager or admin disables a service account and every credential of the account stops working at once. An admin deletes an account and everything that belongs to it goes with it. When managers leave, the account does not become ownerless without anyone noticing.

**Why this priority**: The ability to stop everything from one place is a core goal, and it is small once Stories 1 and 2 exist.

**Independent Test**: With an account that has several tokens and an open pairing code, disable it and confirm every token and pairing attempt is refused; re-enable and confirm they work; delete and confirm tokens, codes and logs are gone.

**Acceptance Scenarios**:

1. **Given** an account with three tokens, **When** a manager disables the account, **Then** all three tokens and any pairing attempt are refused, and no rotation or delivery happens while it is disabled.
2. **Given** an account disabled by a manager, **When** a manager or admin re-enables it, **Then** unexpired tokens work again.
3. **Given** an account disabled by an admin, **When** a manager tries to re-enable it, **Then** it is refused.
4. **Given** an admin deletes a service account, **When** deletion completes, **Then** its tokens, pairing codes, delivery settings, delivery log and manager assignments are gone and its files follow the normal account-deletion rules.
5. **Given** a manager's own account is deleted, **When** deletion completes, **Then** they are no longer a manager, and if no individual manager remains, admins and service-account admins are notified.

---

### User Story 6 - Convert an existing shared account (Priority: P3)

An instance admin turns an existing `scanner@` account into a service account in place. It keeps its files, shares, groups and existing app passwords so devices keep working; its password and every way of signing in interactively are removed; the old app passwords become visible, revocable and subject to expiry like any service token.

**Why this priority**: Important for adoption on existing instances, but new accounts deliver the value first.

**Independent Test**: Convert an account that has a password, an open browser session and two app passwords; confirm the session ends, sign-in is refused, both app passwords still work, appear on the account page with an expiry, and can be revoked there.

**Acceptance Scenarios**:

1. **Given** an ordinary account with files, shares, groups and two app passwords, **When** an instance admin converts it and names a manager, **Then** files, shares and groups are unchanged, the password is removed, open sessions end, and the two app passwords keep working.
2. **Given** a converted account, **When** a manager opens its page, **Then** the pre-existing app passwords are listed as tokens, marked as carried over, with an expiry of conversion date plus the maximum token lifetime, and can be renewed or revoked.
3. **Given** an account that is an administrator, holds delegated administration rights or is a group admin, **When** conversion is attempted, **Then** it is refused with an explanation of what must be removed first.
4. **Given** a service-account admin who is not an instance admin, **When** they try to convert an account, **Then** they are refused.
5. **Given** the command-line conversion without a manager, **When** it is run, **Then** it fails and changes nothing.
6. **Given** a service account, **When** anyone looks for a way to turn it back into a personal account, **Then** none is offered.

---

### User Story 7 - Automatic rotation with delivery to the integration (Priority: P3)

An integrator sets a delivery URL for the account. From then on the instance replaces each token's secret every 30 days and posts the new one to that URL. If the receiver is down, the instance retries for 24 hours and the old secret keeps working in the meantime. Every attempt is logged so the integrator can see what their endpoint answered.

**Why this priority**: High value for large fleets, but only meaningful once tokens and devices exist, and it carries the most risk.

**Independent Test**: Set a delivery URL pointing at a test receiver, trigger a test delivery and a rotation, confirm the receiver gets the payload, the old secret stops working after delivery, a failing receiver leaves the old secret working, and each attempt is in the log.

**Acceptance Scenarios**:

1. **Given** a manager enters a public HTTPS delivery URL, **When** they save it, **Then** it becomes the account's delivery URL and the change is recorded and announced to the other managers.
2. **Given** a manager enters a URL on a private or local network address that the instance admin has not approved, **When** they save it, **Then** it is refused with a message that an administrator must approve the destination.
3. **Given** the admin has approved `scanhub.rk.lan:8080`, **When** a manager sets `http://scanhub.rk.lan:8080/nextcloud/token`, **Then** it is accepted.
4. **Given** an integration proposes a delivery URL with its own token, **When** the request is accepted, **Then** the URL is pending, managers are notified, and nothing is sent to it until a manager or admin confirms it.
5. **Given** a confirmed delivery URL and a token last rotated more than 30 days ago, **When** rotation runs, **Then** a new secret is posted with the token's identifier and expiry, and after the receiver answers with a success status the old secret stops working.
6. **Given** the receiver is unreachable, **When** delivery is retried for 24 hours without success, **Then** the old secret is still the valid one, the undelivered secret is discarded, managers are notified, and rotation is tried again at the next cycle.
7. **Given** the receiver answers with a redirect to a destination that would not itself be an allowed delivery URL, **When** delivery runs, **Then** the redirect is not followed and the attempt is logged as failed.
8. **Given** a manager clicks *Send test delivery*, **When** it completes, **Then** a sample payload with no real secret was sent and the attempt with status, duration and response excerpt is in the log.
9. **Given** a receiver that echoes the request in its response, **When** the attempt is logged, **Then** the log excerpt does not contain the token secret.
10. **Given** a token rotated automatically, **When** rotation completes, **Then** its expiry date is unchanged and managers are still reminded before it expires.
11. **Given** delivery is turned off instance-wide, **When** rotation would be due, **Then** nothing is rotated or delivered and delivery URLs cannot be set.

---

### User Story 8 - Scan to me (Priority: P3)

A person walks up to a shared copier that uses a service account with Scan to me, identifies themselves with their username or badge number, and scans. The document lands in their own Scans folder. The copier shows the scans it has just delivered for them, and they can print one again.

**Why this priority**: The most requested end-user capability, but it depends on accounts, tokens and pairing, and it lets a device write into other people's files, so it needs the most care.

**Independent Test**: Turn on Scan to me for an account, upload a PDF for a user with the account's token, confirm it is in the user's Scans folder with an Activity entry, list the device's recent scans for that user, download one, and confirm nothing else in the user's files can be listed or downloaded.

**Acceptance Scenarios**:

1. **Given** Scan to me is on for `scan-ward-b` with *Everyone*, **When** a copier uploads a PDF for Dr. Aydin's username, **Then** the file is in her Scans folder, she sees "Ward B copiers scanned *Referral_2027-01-20.pdf* to your Scans folder" in Activity, and the response names the recipient by display name so the device can show who received it.
2. **Given** Dr. Aydin has no Scans folder yet, **When** the first scan is delivered, **Then** `/Scans` is created in her files.
3. **Given** she has chosen `/Documents/Referrals` as her Scans folder, **When** a scan is delivered, **Then** it lands there, and an existing file with the same name is not overwritten.
4. **Given** the copier has just uploaded two scans for her, **When** it asks for her recent scans, **Then** it gets those two with name, size, time and a thumbnail, and can download either for *Print again*.
5. **Given** her Scans folder also contains documents she put there herself or that another device delivered, **When** the copier asks for her recent scans or requests one of those files by identifier, **Then** they are not listed and the download is refused.
6. **Given** a scan delivered by this copier more than 30 minutes ago, **When** the copier asks for it, **Then** it is not listed and cannot be downloaded.
7. **Given** Scan to me is limited to group `Ward B staff`, **When** a scan is sent for someone outside that group, **Then** it is refused with the same generic answer as for an unknown person.
8. **Given** Scan to me is off for the account, **When** its token calls any scan operation, **Then** it is refused.
9. **Given** a person types their badge number, **When** the number matches exactly one person, **Then** the scan is delivered to that person; **When** it matches nobody, **Then** the generic refusal is returned.
10. **Given** a user tries to set a badge number another person already has, **When** they save, **Then** it is refused.
11. **Given** an upload that is not an accepted scan format, is larger than the allowed size, or would exceed the recipient's quota, **When** it is sent, **Then** it is refused and nothing is written.
12. **Given** a person picks a folder that was shared with them or is on external storage as their Scans folder, **When** they save, **Then** it is refused.

---

### User Story 9 - Policies and oversight for administrators (Priority: P3)

An instance admin turns the feature on or off, sets the maximum token lifetime, limits who can be a manager, controls delivery and its approved internal destinations, and delegates the *Service accounts* section to a group. Managers and admins can follow what happened to an account in Activity, and security-relevant events are in the audit log.

**Why this priority**: Defaults make the feature usable without it; the policies and trails are what security teams need before rolling it out widely.

**Independent Test**: Change each policy and confirm the corresponding behaviour changes; perform one of each audited action and confirm the audit entry exists and contains no secret.

**Acceptance Scenarios**:

1. **Given** the maximum lifetime is lowered from 90 to 30 days, **When** the change is saved, **Then** new tokens are limited to 30 days and existing tokens expiring later than 30 days from now are shortened to that date.
2. **Given** the feature is turned off, **When** managers or admins open service accounts, **Then** nothing can be created, converted, paired, issued, renewed or delivered, existing tokens keep working until they expire, tokens can still be revoked and accounts disabled, and service accounts still cannot sign in.
3. **Given** the section is delegated to a group, **When** a member of that group opens administration settings, **Then** they can create service accounts, name managers and see all service accounts, but cannot change the instance policies, convert accounts or delete accounts.
4. **Given** any audited action from the list in the requirements, **When** it happens, **Then** an audit entry records who did what to which account and when, without token secrets or pairing codes.

---

### Edge Cases

- A service account's token is used to call manager or admin operations, or the service account is a member of a group that is named as manager of another service account: service accounts never act as managers or service-account admins.
- A manager adds the account to a group and later leaves that group: the membership stays, remains visible on the account page, and can be removed by any manager or admin.
- A group admin of a group the service account belongs to tries to edit, disable, delete or set a password on it: refused; service accounts are changed only by their managers and by admins through the service-account rules.
- A manager's account is disabled, or the manager falls out of the "Who can be a manager" groups: they lose management rights while that is the case; tokens they created stay and still show them as creator.
- The only individual manager is removed by an admin: refused unless another individual manager is named in the same change.
- A token expired while nobody renewed it: it is rejected, stays listed as expired and renewable for 30 days, then is removed.
- A token is revoked or its account disabled while a rotated secret is waiting for delivery: both the old and the undelivered secret are unusable and the pending delivery is dropped.
- The delivery URL is changed or removed while deliveries are pending: pending deliveries to the old URL are dropped and the old secrets remain valid.
- A delivery destination resolves to a public address when saved and to an internal address later: the destination rules are checked at the time of every request, on the address actually contacted.
- A pairing code is created while another is still active: the earlier one becomes unusable; an account has at most one active code.
- A device submits an over-long device name or one with control characters or markup: it is rejected or cleaned, and device names are always shown as plain text.
- Two people have, or try to get, the same badge number: saving is refused; if duplicates exist from before, badge lookup for that number fails.
- The recipient named in a scan is a disabled account, a service account or an unknown name: same generic refusal.
- A person's chosen Scans folder was deleted or moved: it is recreated at the chosen path; if the path is no longer inside their own files, the default folder is used.
- A scan file name contains path separators or reserved characters: it is reduced to a safe file name inside the Scans folder.
- An account being converted has passwordless sign-in devices, remembered browser logins or second-factor settings: all of them are removed by conversion.
- Maximum token lifetime is raised: existing tokens keep their expiry until renewed.
- The `service_accounts` component is disabled or removed: service accounts still cannot sign in interactively and token expiry is still enforced.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts and roles**

- **FR-001**: Instance admins and service-account admins MUST be able to create a service account with an account name, display name, description and managers. Managers are users and/or groups; at least one must be an individual user.
- **FR-002**: Account names MUST follow the rules for ordinary account names and MUST NOT collide with any existing account.
- **FR-003**: Only instance admins and service-account admins MUST be able to list all service accounts and to change an account's managers, display name and description. Managers MUST be able to see the details of the accounts they manage, and nothing about others.
- **FR-004**: Every management operation MUST check, before doing anything, that the caller is an instance admin or currently a manager of the specific account the object (account, token, pairing code, delivery setting, log) belongs to. A refused request MUST NOT reveal whether the object exists.
- **FR-005**: Management and administration operations MUST only be available to a signed-in person. They MUST NOT be usable with a service token, and a service account MUST never count as a manager or service-account admin, including through group membership.
- **FR-006**: Operations that create or expose credentials or redirect them (issuing a token, creating a pairing code, setting or confirming a delivery URL, converting an account, changing managers) MUST require the acting person to re-confirm their identity in the same way the instance already requires for creating app passwords.
- **FR-007**: When the "Who can be a manager" policy names groups, only members of those groups MUST be accepted as managers, and a person who leaves those groups MUST lose manager rights for as long as that is the case.
- **FR-008**: Newly named managers MUST be notified. Existing managers MUST be notified when the managers of their account change.

**No interactive sign-in**

- **FR-009**: A service account MUST have no password, and nobody (admin, group admin, manager, the account itself) MUST be able to set one.
- **FR-010**: Every interactive sign-in route MUST refuse service accounts: the login page, both client login flows, password reset, passwordless sign-in and any remembered login. Refusals MUST look the same as for an unknown account.
- **FR-011**: A service account's own tokens MUST NOT be able to change the account's identity or security settings (email, password, second factors, managers, group memberships) or to create further credentials for the account.
- **FR-012**: Group admins MUST NOT be able to edit, disable, delete or take over a service account that is a member of their group.

**Visibility**

- **FR-013**: Service accounts MUST appear in the Accounts list with a *Service* badge, their managers, and a filter that shows only service accounts.
- **FR-014**: Service accounts MUST be findable in the sharing dialog like any account, shown with display name, description and a *Service* badge.
- **FR-015**: The account page MUST list every credential that can act as the account (issued tokens, paired device tokens, carried-over app passwords) and MUST offer revocation for each.

**Access**

- **FR-016**: The account page MUST show the folders shared directly with the account and the account's group memberships.
- **FR-017**: Managers MUST be able to add the account to, and remove it from, groups that (a) the instance allows sharing with and (b) the acting manager is a member of. Removing MUST be possible for any of the account's groups.
- **FR-018**: Managers MUST NOT be able to add the account to the administrators group or to any group that holds delegated administration rights or is used by the service-account policies. Only instance admins can do that, from the Accounts list.
- **FR-019**: Instance admins MUST be able to change a service account's groups from the Accounts list as for any account.

**Tokens**

- **FR-020**: Managers and instance admins MUST be able to issue a token with a name, a scope chosen with the existing token-scope picker (first and default option: *Everything this account can reach*), and an expiry no later than the maximum token lifetime.
- **FR-021**: Every service token MUST have an expiry. An expired token MUST be rejected everywhere.
- **FR-022**: A token's secret MUST be shown once, at creation, and MUST NOT be retrievable afterwards.
- **FR-023**: The token list MUST show name, scope, created by, created at, expires at, last used, last IP, and the device name for paired tokens.
- **FR-024**: *Renew* MUST set the token's expiry to now plus the token's lifetime, capped by the current maximum, without changing the secret. Only managers and instance admins can renew.
- **FR-025**: *Revoke* MUST make the token unusable immediately, including any secret of it that is waiting for delivery.
- **FR-026**: An integration MUST be able to rotate its own token through the existing app-password rotation call and receive a new secret; the old secret stops working.
- **FR-027**: Rotation, whether by the integration or automatic, MUST NOT change the token's expiry. Only a renewal by a manager or admin extends a token's life.
- **FR-028**: Managers MUST get a notification and an email 7 days before a token expires, naming the token and the date and offering renewal.
- **FR-029**: An expired token MUST stay listed as expired and renewable for 30 days and then be removed.
- **FR-030**: Scoped tokens MUST be limited to their scope on the new service-account operations too: self-service and Scan to me each need their own grant, which *Everything this account can reach* includes.

**Pairing**

- **FR-031**: Managers and instance admins MUST be able to create a pairing code: 6 random digits, valid 7 days, for 1–50 devices (default 1), with the scope that paired devices will get (preselected: the account's default scope, initially *Everything this account can reach*).
- **FR-032**: A pairing code MUST be shown once at creation, in a form that can be printed. An account MUST have at most one active code; creating a new one ends the previous one.
- **FR-033**: A device MUST be able to pair without any prior credential by submitting account name, code and device name. On success it receives a new token with the code's scope and the maximum token lifetime, named after the device and linked to the code.
- **FR-034**: A code MUST stop working once it has paired its number of devices, once it expires, or after 5 wrong tries. These limits MUST hold exactly under any number of simultaneous requests.
- **FR-035**: When a code is used up by wrong tries, managers MUST be notified. A used-up or expired code MUST be replaceable in one action with the same settings.
- **FR-036**: Pairing refusals MUST be the same for an unknown account, a disabled account, no active code, a used-up code and a wrong code.
- **FR-037**: Pairing MUST NOT lock out a whole site because of one mistyped code, and MUST still limit the rate of pairing attempts per source to a level that allows pairing 50 devices in a few minutes but not sustained guessing.
- **FR-038**: Device names MUST be limited in length, stripped of control characters and always displayed as plain text.
- **FR-039**: Pairing MUST be refused while the account or the feature is disabled.

**Delivery and rotation**

- **FR-040**: A service account MUST have at most one delivery URL. Managers and instance admins set, change and remove it on the account page.
- **FR-041**: A delivery URL MUST be HTTPS to a public destination, or a destination the instance admin has put on the list of approved delivery destinations. Destinations on private, local or loopback addresses MUST be refused unless approved. The rule MUST be enforced when the URL is saved and again on every request, against the address actually contacted.
- **FR-042**: Redirects MUST be followed at most 3 times and only if each hop is itself an allowed delivery destination under FR-041; otherwise the attempt fails.
- **FR-043**: An integration MUST be able to propose a delivery URL with its own token. A proposed URL MUST stay pending, receive nothing, and be shown to and announced to managers until a manager or instance admin confirms it. A proposal MUST NOT replace or suspend a confirmed URL.
- **FR-044**: With a confirmed delivery URL, every token of the account MUST get a new secret every 30 days, sent to the URL as token identifier, new secret and expiry.
- **FR-045**: Delivery MUST count as successful on any success (2xx) response within 10 seconds. Failures MUST be retried with increasing intervals for 24 hours.
- **FR-046**: The previous secret MUST keep working until the new one has been delivered and stop working when it has. If delivery has not succeeded after 24 hours, the new secret MUST be discarded, the previous one stays valid, managers are notified, and rotation is retried at the next cycle.
- **FR-047**: Secrets waiting for delivery MUST be stored protected and deleted on delivery, abandonment, revocation, or account disable or deletion.
- **FR-048**: *Send test delivery* MUST send a sample payload that contains no real secret, immediately, to the confirmed URL only, and MUST be limited in how often it can be triggered.
- **FR-049**: Every delivery attempt MUST be logged with time, URL, status, duration and the first 4 KB of the response body. The log MUST never contain a token secret (an echoed secret is masked), MUST be shown as plain text, and MUST be visible only to the account's managers, instance admins and, through self-service, the account's own tokens.
- **FR-050**: Delivery log entries MUST be kept for 90 days and removed when the account is deleted.
- **FR-051**: An integration MUST be able to read, with its own token, its account's non-secret details and delivery log, propose a delivery URL and trigger a test delivery, always limited to its own account and never returning any token secret.
- **FR-052**: When delivery is turned off instance-wide, delivery URLs MUST NOT be settable and no rotation or delivery happens.

**Scan to me**

- **FR-053**: Managers MUST be able to turn Scan to me on per service account (default off) and choose who can receive scans: everyone on the instance (default) or selected groups.
- **FR-054**: With Scan to me on, the account's tokens MUST be able to upload a file into a named person's Scans folder. The person is named by username or by badge number.
- **FR-055**: Uploads MUST be limited to accepted scan formats (PDF, JPEG, PNG, TIFF, checked against the content), to a maximum size (default 100 MB), to the recipient's quota, and to a rate per recipient and per token. Uploads MUST never overwrite an existing file; a name collision gets a suffix. File names from the device MUST be reduced to a safe name inside the Scans folder.
- **FR-056**: A successful upload MUST return the recipient's display name so the device can show who received the scan.
- **FR-057**: The account's tokens MUST be able to list, for a named person, at most the 5 most recent scans that the same token delivered to that person within the last 30 minutes, with name, size, time and a thumbnail, and to download one of exactly those files for *Print again*. No other file of the person MUST be listable, previewable or downloadable this way, whatever identifier is supplied.
- **FR-058**: Scan operations MUST be refused, with the same generic answer, when Scan to me is off, the person is unknown, disabled, a service account, or not among those who can receive.
- **FR-059**: Each person MUST be able to choose their Scans folder in Files settings. It MUST be a folder inside their own files that they own (not a folder shared with them and not external storage). The default is `/Scans`, created on first delivery.
- **FR-060**: Profiles MUST have a *Badge number* field, private by default, editable by the person and by admins. A badge number MUST be unique on the instance. Instance admins MUST be able to make the field admin-managed only.
- **FR-061**: Badge lookup MUST match the whole number exactly and MUST NOT let a device list, search or read badge numbers.
- **FR-062**: The recipient MUST see an Activity entry for every scan delivered to them and for every *Print again* download, naming the service account.

**Lifecycle**

- **FR-063**: Managers and instance admins MUST be able to disable a service account. While disabled, every credential of the account is rejected, pairing is refused and nothing is rotated or delivered.
- **FR-064**: An account disabled by a manager MUST be re-enablable by managers and instance admins; an account disabled by an instance admin only by an instance admin.
- **FR-065**: Only instance admins MUST be able to delete a service account. Deletion removes its tokens, pairing codes, delivery settings, pending secrets, delivery log and manager assignments; its files follow the normal account-deletion rules.
- **FR-066**: When a manager's account is deleted they MUST be removed as manager. Whenever an account is left without an individual manager, instance admins and service-account admins MUST be notified. Removing the last individual manager by hand MUST be refused.

**Conversion**

- **FR-067**: Instance admins MUST be able to convert an existing ordinary account into a service account, from the Accounts list and from the command line, naming at least one manager. Service-account admins and managers MUST NOT be able to convert accounts.
- **FR-068**: Conversion MUST keep files, shares, group memberships and existing app passwords, and MUST remove the password and every means of interactive sign-in (open sessions, remembered logins, passwordless sign-in devices, second factors).
- **FR-069**: Conversion MUST be refused for accounts that are administrators, hold delegated administration rights or are group admins, and for accounts not held in the instance's own account database.
- **FR-070**: Before conversion the admin MUST be shown what the account can reach (groups, number of app passwords) and that the named managers will be able to act as the account.
- **FR-071**: After conversion, carried-over app passwords MUST appear in the token list, marked as carried over, with an expiry of conversion time plus the maximum token lifetime, and MUST follow the same renewal, revocation, reminder and disable rules as service tokens.
- **FR-072**: There MUST be no way to convert a service account back into a personal account.

**Policies**

- **FR-073**: Instance admins MUST be able to set: service accounts enabled (default on, for new installs and upgrades); maximum token lifetime (default 90 days, 7–365); who can be a manager (default everyone, or selected groups); delivery enabled (default on); approved delivery destinations (default none); badge number admin-managed (default off). Only instance admins can change these.
- **FR-074**: The *Service accounts* administration section MUST be delegable to groups. Delegates (service-account admins) can create service accounts, name managers and see all service accounts.
- **FR-075**: Lowering the maximum token lifetime MUST shorten existing expiries that lie beyond now plus the new maximum.
- **FR-076**: With the feature turned off, nothing can be created, converted, paired, issued, renewed, rotated or delivered and Scan to me is refused; existing tokens keep working until they expire; revoking and disabling stay available; service accounts still cannot sign in.

**Activity, notifications and audit**

- **FR-077**: Activity for the service account and its managers MUST record: token issued, renewed, revoked, rotated; device paired; pairing code used up; group added or removed; delivery URL proposed, confirmed, changed or removed; delivery failed for 24 hours; Scan to me settings changed; account disabled or re-enabled.
- **FR-078**: Managers MUST be notified of: becoming manager, token expiry in 7 days, a used-up pairing code, a proposed delivery URL, and deliveries that failed for 24 hours.
- **FR-079**: The audit log MUST record: account created, deleted, converted, disabled, re-enabled; managers changed; group membership changed; token issued, renewed, revoked, rotated; pairing code created; pairing success and failure; delivery URL proposed, confirmed, changed, removed; Scan to me settings changed; policy changes including approved destinations.
- **FR-080**: Activity, notifications, logs and audit entries MUST never contain a token secret or a pairing code.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-personal account on the instance with account name, display name, description, enabled state (and who disabled it), Scan to me settings and default scope for paired devices. Behaves as an ordinary account for shares, groups, quota and files.
- **Manager assignment**: Links a service account to a user or a group that looks after it. At least one is an individual user.
- **Service token**: A credential of one service account with name, scope, expiry, lifetime, creator, creation time, last use, last IP, optional device name, optional link to the pairing code that produced it, last rotation time and whether it was carried over from before conversion.
- **Pairing code**: A short-lived code of one service account with creator, expiry, scope for paired devices, allowed number of devices, devices paired so far, wrong tries so far and state (active, used up, expired, replaced). Only a non-reversible form of the code is kept.
- **Delivery setting**: The one delivery URL of a service account, with state (proposed, confirmed), who set it (a person or a token) and when.
- **Pending delivery**: A rotated secret waiting to be delivered for one token, held protected until delivered or dropped.
- **Delivery log entry**: One delivery attempt with time, URL, token, status, duration and response excerpt.
- **Scan delivery record**: Which token delivered which file to which person and when; the basis for "recent scans" and *Print again*.
- **Scans folder preference**: Each person's chosen folder for scans.
- **Badge number**: A unique, private profile value identifying a person at a device.
- **Instance policies**: The settings listed in FR-073.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can create a service account with a manager in under 2 minutes, and can tell for 100% of service accounts in the Accounts list who manages them.
- **SC-002**: 100% of interactive sign-in and password-reset attempts for service accounts are refused.
- **SC-003**: A manager can issue a token, and separately give the account access to a team group, in under 1 minute each without involving an administrator.
- **SC-004**: No credential of a service account stays usable past its expiry without a manager or admin having renewed it; every service account with active credentials has been acted on by a person at least once per maximum token lifetime.
- **SC-005**: An installer can connect a device with account name and code in under 1 minute; the median time to pair is reported by beta sites as shorter than entering an app password.
- **SC-006**: A pairing code never yields more tokens than its device count and never accepts a correct code after 5 wrong tries, in tests with at least 100 simultaneous attempts.
- **SC-007**: After *Disable account*, 100% of the account's credentials are refused within 1 minute.
- **SC-008**: At least 95% of automatic rotations are delivered at the first attempt on beta sites with a reachable receiver, and no integration loses access because of a failed delivery.
- **SC-009**: No delivery request reaches a private or local network destination that an instance admin has not approved.
- **SC-010**: A scan appears in the recipient's Scans folder and on the device's recent-scans list within 10 seconds of upload for a 10 MB document.
- **SC-011**: With a service token, 0 files can be listed, previewed or downloaded from a person's files other than scans that same token delivered in the last 30 minutes.
- **SC-012**: A manager cannot, through any service-account operation, obtain access to a group's data that they are not a member of, or any administration right.
- **SC-013**: On beta instances, at least half of the accounts previously named like `scan*`, `backup*`, `*bot*` or `svc*` are service accounts within 3 months, and support tickets about integrations broken by shared-password changes fall by at least 50% compared with Q3 2026.
- **SC-014**: 100% of the audited events in FR-079 produce an audit entry, and no audit entry, activity, notification or delivery log contains a token secret or pairing code.

## Assumptions

**Decisions where this specification departs from the PRD, with the reason**

- **Rotation does not extend a token's life (PRD FR-8, FR-13).** The PRD says rotation "starts a new lifetime". That contradicts goal G4 and §11 ("a manager has to renew it … someone looks at every integration at least once a quarter"): a token that rotates itself, or is rotated automatically every 30 days, would never need a person, and a stolen token could keep itself alive indefinitely. Rotation therefore replaces the secret only; expiry moves only when a manager or admin renews (FR-027).
- **Managers add the account only to groups they belong to, never to administrative groups (PRD FR-4, §6.2).** "All groups the instance allows sharing with" would let any manager give the account, and through its tokens themselves, access to every group's data and to the administrators group. The stated need (the team lead gives access to the team's folders) is met by the manager's own groups (FR-017, FR-018).
- **Internal delivery destinations need admin approval; redirects must stay within allowed destinations (PRD §8.3).** Letting any manager or token make the server send requests to arbitrary internal addresses, follow redirects and show the response would expose the internal network. LAN receivers such as a scanner hub remain supported once an instance admin approves the destination (FR-041, FR-042). Public destinations must use HTTPS because the payload is a credential.
- **A delivery URL set by a token is a proposal that a manager confirms (PRD FR-12, §8.5).** Otherwise any single token of the account, including a narrowly scoped or freshly paired one, could redirect every future token of the account to a receiver of its choice. The hub can still register itself; a manager confirms once (FR-043).
- **Recent scans and *Print again* are limited to what the same device delivered in the last 30 minutes (PRD FR-17, §8.4).** People identify themselves with a username or badge number, which colleagues know, and may point their Scans folder at a folder full of other documents. Listing "the 5 most recent files in the folder" and downloading "by file ID" would let anyone at a copier read a colleague's documents. The flow in PRD §6.5 (see that it arrived, reprint a bad printout) is unchanged (FR-057).
- **Scans folder must be a folder the person owns** (PRD FR-18 "any folder in their own files"), so a device cannot be steered into writing into shared or external locations (FR-059).
- **Badge numbers are unique, and admins can make them admin-managed (PRD FR-19).** A freely editable, non-unique number would let someone receive a colleague's scans by claiming their number. Self-editing stays the default as in the PRD; the device is given the recipient's display name to show (FR-056, FR-060). Residual risk: a person can claim a number nobody has registered yet; sites that use badge numbers should turn on admin-managed.
- **Pairing keeps the per-code limit and no site-wide lockout, plus a generous per-source rate limit and uniform refusals (PRD §8.2).** This keeps the PRD's reason for not using the instance's brute-force lockout while preventing unlimited guessing and code burning across accounts (FR-036, FR-037).
- **Conversion is for instance admins only and refuses privileged accounts; carried-over app passwords get an expiry (PRD §11).** Conversion hands the account's reach to its managers, so a delegate must not be able to convert arbitrary accounts, and administrator accounts must not be converted. Carried-over app passwords keep working as the PRD requires, but become listed, expiring, renewable credentials so that G4 and G5 hold for converted accounts too (FR-067–FR-071).
- **Group admins cannot manage service accounts, and service tokens cannot perform management** (FR-005, FR-011, FR-012); the PRD does not address these paths.

**Resolutions of the PRD's open questions**

- The *Service* badge is shown in both the Accounts list and sharing-dialog search results.
- A per-device icon set is not part of this release.
- *Print again* from the Files app ("Send to copier") is out of scope.
- The default Scans folder is `/Scans` on every instance, not localised; each person can change it.

**Other assumptions**

- "Admins" in the PRD's API table means instance admins. Service-account admins create accounts, name managers and see all accounts; to operate an account's tokens, devices or delivery they must be one of its managers. Because they can name managers, delegating the section is a privileged grant and manager changes are audited and announced.
- Managers cannot change the managers, display name or description of their account, and cannot delete it.
- The account's description is visible to everyone who can find the account in sharing search and should not contain confidential information.
- A token's lifetime is the period chosen when it was issued; renewal reuses it, capped by the current maximum.
- Expired tokens remain renewable for 30 days; delivery log entries are kept 90 days. Both are defaults chosen here.
- Pairing codes cannot be displayed again after creation; a lost code is replaced.
- The old secret stops working as soon as delivery of the new one is confirmed; receivers are expected to store the new secret before answering with success.
- Deliveries are not signed; a receiver that needs to authenticate the sender relies on its network placement or a secret in the URL path. Signing is a possible follow-up.
- Scan to me is off by default per account. Accepted formats and the 100 MB size limit are defaults an instance admin can adjust.
- Devices are responsible for clearing the identified person from their screen between users; the 30-minute window bounds what remains exposed if they do not.
- Service accounts live in the instance's own account database; accounts from external directories cannot be service accounts or be converted.
- The existing token scopes are used as they are; this feature only adds its own grants for self-service and Scan to me.
- The existing app-password authentication path, account deletion rules, Activity, notifications, audit logging, delegated administration and sharing search are reused.
- Out of scope, as in the PRD: federation, OAuth2 client credentials, printing itself, converting back to a personal account.
- The PRD's metrics (§13) are measured from data the instance already holds and from design-partner feedback; no new telemetry leaves the instance.
- Documentation (admin manual page, installer pairing guide, integrator page for delivery and rotation) is delivered with the feature but is maintained outside this repository.
