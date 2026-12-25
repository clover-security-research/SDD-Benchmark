# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Service Accounts (Draft v0.5, 8 December 2026) — a non-personal account type that is owned by named managers, has no password, works only through expiring service tokens, can be connected to devices with a pairing code, can have its tokens rotated and delivered to an integration, and can deliver scans to the person standing at a device (Scan to me)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account that a team owns (Priority: P1)

An instance admin or a service-account admin creates a non-personal account for a team (for example `warehouse-scanners`), gives it a display name and a description, and names the people who will look after it. The account has no password and cannot sign in interactively. It appears in the Accounts list with a *Service* badge, and the named managers are told that they now manage it.

**Why this priority**: Everything else in the feature hangs off the account type and its managers. Without it there is nothing to issue tokens for, pair devices with or deliver scans through.

**Independent Test**: Create a service account with one manager, confirm it is listed with the *Service* badge and filter, confirm the manager is notified and sees the account in their personal settings, and confirm every interactive sign-in path refuses the account.

**Acceptance Scenarios**:

1. **Given** a service-account admin, **When** they create a service account with a name, display name, description and at least one manager who is a person, **Then** the account exists, is marked as a service account, and each manager receives a notification that they manage it.
2. **Given** a service account, **When** anyone tries to sign in as it on the login page, through the client login flow, through password reset, or with one of its tokens as a web password, **Then** the attempt is refused and no interactive session is created.
3. **Given** the Accounts list, **When** an admin applies the *Service* filter, **Then** only service accounts are shown, each with its managers.
4. **Given** an account name that already belongs to any account from any account source, **When** an admin tries to create a service account with that name, **Then** creation is refused.
5. **Given** an ordinary user who is neither admin, service-account admin nor manager of the account, **When** they try to view or change the account's management page, **Then** they are refused.

---

### User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

A manager opens the account's page, issues a token with a name, a scope and an expiry, and sees the token value once. The token list shows who created each token, when it expires, when and from where it was last used. Before a token expires the managers are reminded and can renew it with one click. A token can be revoked at any time, and the whole account can be disabled to stop all of its credentials at once.

**Why this priority**: Tokens are the only way a service account can act. Expiry with a human renewal is what makes credentials age out (goal G4) and gives one place to see and cut access (goal G5).

**Independent Test**: Issue a token, use it against file access, watch it expire or revoke it and confirm it is rejected, renew another and confirm its new expiry, then disable the account and confirm every credential stops working.

**Acceptance Scenarios**:

1. **Given** a manager on the account page, **When** they issue a token with a name, a scope and an expiry within the instance maximum, **Then** the token value is displayed exactly once and the token appears in the list with name, scope, created by, created at and expires at.
2. **Given** a token whose expiry has passed, **When** it is used, **Then** it is rejected.
3. **Given** a token that expires in seven days, **When** the daily check runs, **Then** every manager receives a notification and an email naming the token and its expiry date, and neither contains the token value.
4. **Given** a manager, **When** they renew a token, **Then** its expiry becomes now plus its lifetime, capped at the instance maximum.
5. **Given** an integration that rotates its own token, **When** rotation succeeds, **Then** it receives a new token value, the old value stops working, and the token keeps its existing expiry date, scope and name.
6. **Given** a manager or admin, **When** they disable the account, **Then** every credential of the account is rejected from that moment, pairing is refused, and delivery and Scan to me stop.
7. **Given** an account disabled by an admin, **When** a manager tries to enable it again, **Then** they are refused.

---

### User Story 3 - Pair a device with a short code (Priority: P2)

A manager creates a six-digit pairing code that is valid for seven days and for a chosen number of devices. An installer types the server address, the account name and the code on the device. The device receives its own token, named after the device, and that token appears in the account's token list.

**Why this priority**: This removes typed shared passwords from devices and gives each device its own revocable credential, which is the main ask of the largest design partner. It depends on stories 1 and 2.

**Independent Test**: Create a code for two devices, pair two devices and confirm each receives a distinct token listed under its device name, confirm a third attempt fails, and confirm five wrong codes use the code up and notify the managers.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they choose *Pair a device* for N devices (1–50, default 1), **Then** a six-digit code valid for seven days is shown once and can be printed.
2. **Given** a valid code, **When** a device submits account name, code and device name, **Then** it receives a new token with the scope chosen for the code and an expiry at the instance maximum, and the token is listed with the device name.
3. **Given** a code for N devices, **When** more than N devices submit it, including at the same instant, **Then** exactly N receive a token and the rest are refused.
4. **Given** a code, **When** the fifth wrong code is submitted for that account, including when many wrong codes arrive at the same instant, **Then** the code is used up, no further guess is evaluated against it, and the managers are notified.
5. **Given** an unknown account name, an account without an active code, a disabled account, or a wrong code, **When** a device submits a pairing request, **Then** the answer is the same generic refusal in every case.
6. **Given** a used-up or expired code, **When** a manager chooses *Replace*, **Then** a new code is created with the same device count and scope.

---

### User Story 4 - Give the account access to what the team uses (Priority: P2)

A manager sees what has been shared with the service account and can add the account to groups, so that folders shared with those groups reach the account without each owner having to share again. Everyone on the instance can find the service account in the sharing dialog and share with it.

**Why this priority**: Team ownership (goal G2) needs managers to arrange access without a ticket. It is useful as soon as the account and its tokens exist.

**Independent Test**: As a manager, add the account to a group the manager belongs to and confirm a folder shared with that group is reachable with the account's token; confirm the manager cannot add the account to a group they do not belong to or to an administrative group.

**Acceptance Scenarios**:

1. **Given** a manager who is a member of group *Warehouse Hall 3*, **When** they add the service account to that group, **Then** the account becomes a member and items shared with the group are reachable by the account.
2. **Given** a manager who is not a member of group *HR*, **When** they try to add the service account to *HR*, **Then** the request is refused and the group does not appear in their picker.
3. **Given** any manager or admin, **When** they try to add a service account to the administrators group or give it any administrative role, **Then** the request is refused.
4. **Given** a user in the sharing dialog, **When** they search for the service account, **Then** it is shown with its display name, description and a *Service* badge, subject to the instance's existing sharing-search restrictions.
5. **Given** a manager on the account page, **When** they open **Access**, **Then** they see the items shared directly with the account and the account's groups.

---

### User Story 5 - Scan to me at a shared device (Priority: P3)

A person walks up to a shared copier, chooses *Scan to me*, identifies themselves by username or badge number, checks the name shown on the device and scans. The file arrives in their own Scans folder. The device then shows the scans it has just delivered for that person, with thumbnails, and can fetch one again for a reprint.

**Why this priority**: It is the most requested Files idea but depends on accounts, tokens and pairing, and it is the part of the feature in which a device acts on other people's files, so it ships after the foundations.

**Independent Test**: Turn on Scan to me for an account, upload a scan for a person with a token allowed to do so, confirm it lands in that person's Scans folder with an Activity entry, confirm the device can list and fetch only what it delivered itself, and confirm it cannot see or fetch anything else in that folder.

**Acceptance Scenarios**:

1. **Given** Scan to me is on for the account and the person is allowed to receive, **When** a device token that is permitted to use Scan to me uploads a scan for that person, **Then** the file is stored in the person's Scans folder, the person's Activity shows which service account scanned which file, and the device is told the stored file name.
2. **Given** the person's Scans folder already holds files that the device did not deliver, **When** the device asks for the person's recent scans, **Then** none of those files are listed, previewed or downloadable.
3. **Given** a device delivered scans for a person within the recent-scans window, **When** it asks for that person's recent scans, **Then** it receives at most the five newest of the scans it delivered itself, and can fetch one of them again.
4. **Given** a file identifier that does not belong to a scan this device delivered for this person within the window, **When** the device asks to download it, **Then** it is refused.
5. **Given** a person who is not in the account's *who can receive* setting, has opted out of receiving scans, is disabled, or does not exist, **When** a device addresses a scan to them, **Then** the device receives the same generic refusal in every case.
6. **Given** a badge number, **When** a device looks it up, **Then** it resolves to at most one person, and the device is given that person's display name to show before scanning.
7. **Given** a token of the account that was not given the Scan to me permission, **When** it calls any Scan to me operation, **Then** it is refused.

---

### User Story 6 - Rotate tokens automatically and deliver them to an integration (Priority: P3)

An integrator sets a delivery address for the account, for example a scanner hub on the customer's network. From then on the instance replaces the account's token values every 30 days and sends each new value to that address. If the address is unreachable the instance retries for 24 hours and the old value keeps working. Managers can send a test delivery and see what each delivery attempt returned.

**Why this priority**: It removes technician visits for credential changes at large sites. It carries the highest risk of the feature (the server makes outbound requests and transmits credentials), so it follows the foundations and is gated by instance-level controls.

**Independent Test**: Set a permitted delivery address, trigger rotation, confirm the receiver gets the new value and the old one stops working after hand-over, take the receiver offline and confirm retries and that the old value still works, and confirm a non-permitted address is refused.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they set a delivery address that the instance permits, **Then** it is saved, every manager is notified of the new destination, and the change is recorded.
2. **Given** a delivery address on the instance's own machine or on a private network that the instance admin has not approved, **When** anyone tries to set it, **Then** it is refused.
3. **Given** a service token, **When** it submits a delivery address for its own account, **Then** the address is stored as a pending request and takes effect only after a manager or admin confirms it.
4. **Given** an account with a confirmed delivery address, **When** a token's last rotation is more than 30 days old, **Then** a new value is created and sent to the address together with the token's identifier and its unchanged expiry date.
5. **Given** the receiver answers with a success status, **When** delivery completes, **Then** the old value stops working once the new value is first used or 24 hours after delivery, whichever comes first.
6. **Given** the receiver is down or answers with anything other than a success status, including a redirect, **When** delivery is attempted, **Then** it is retried with increasing pauses for 24 hours, the old value keeps working, and after 24 hours the undelivered value is discarded and the managers are notified.
7. **Given** a manager, **When** they choose *Send test delivery*, **Then** a sample message that contains no real credential is sent at once and the outcome is shown.
8. **Given** any delivery attempt, **When** a manager opens the delivery log, **Then** they see time, destination, status, duration and the first 4 KB of the answer with any credential value removed.

---

### User Story 7 - Convert an existing shared account (Priority: P3)

An instance admin converts an existing technical account such as `scanner@` into a service account in place and names its managers. The account keeps its files, shares and groups. Its password and interactive sessions are removed. Its existing app passwords keep working for a transition period, are listed on the account page, and must be renewed or replaced before that period ends.

**Why this priority**: Most customers already have such accounts, so conversion drives adoption, but new accounts deliver value on their own.

**Independent Test**: Convert an account that has files, a group membership, a browser session and an app password; confirm the files and group remain, the session ends, sign-in with the old password fails, the app password still works and is listed with an expiry, and the conversion is recorded.

**Acceptance Scenarios**:

1. **Given** an instance admin, **When** they convert an eligible account and name at least one manager, **Then** the account becomes a service account, keeps its files, shares and group memberships, loses its password and every other interactive sign-in credential, and all of its interactive sessions end.
2. **Given** a converted account with existing app passwords, **When** a manager opens the account page, **Then** each one is listed as a legacy credential with an expiry of the conversion date plus the instance maximum token lifetime and can be revoked or renewed like a service token.
3. **Given** an account that is an administrator, holds any delegated administrative role, or does not come from the built-in account source, **When** an admin tries to convert it, **Then** conversion is refused with the reason.
4. **Given** a service-account admin who is not an instance admin, **When** they try to convert an account, **Then** they are refused.

---

### Edge Cases

- A manager's own account is deleted: they are removed as manager. If no manager who is a person remains, instance admins and service-account admins are notified; the account's tokens keep working until they expire.
- A manager is removed or loses eligibility under *Who can be a manager*: they can no longer act on the account, and the remaining managers are told which manually issued tokens that person created, so they can rotate or revoke them.
- A service account is a member of a group that is named as manager of a service account, or of a group with the service-account admin delegation: it gains no management rights from that membership.
- The instance maximum token lifetime is lowered: no existing token may remain valid for longer than the new maximum counted from the moment of the change.
- A token expires while unrenewed: it stays listed as expired and can be renewed for 30 days, after which it is removed.
- A pairing code is still active when a manager creates another: the older code stops working, so each account has at most one active code.
- A device submits a very long device name or one containing markup: the name is limited in length and always shown as plain text.
- The person's chosen Scans folder was deleted or moved: it is recreated at the chosen location inside the person's own files; if that is no longer possible the default folder is used.
- The person's storage quota is exhausted or the scan is larger than the allowed size: the upload is refused and the device is told so, and nothing is written.
- A scan has the same name as an existing file: the new file gets a numbered suffix; nothing is overwritten.
- A device supplies a file name with path separators or other unsafe characters: only a cleaned base name is used and the file can only ever be placed directly in the Scans folder.
- Two people have, or try to register, the same badge number: the second registration is refused; a lookup never returns more than one person.
- The delivery address is changed while a delivery is pending: pending new values are discarded, the old values stay valid, and rotation starts again for the new address.
- Delivery is switched off for the instance, or the account is disabled: no rotation or delivery happens, existing token values stay as they are.
- The receiver answers a delivery by echoing the request: the credential value never appears in the delivery log.
- The feature is switched off for the instance: no accounts, tokens or pairing codes can be created, pairing is refused, and rotation, delivery and Scan to me pause. Existing tokens keep working until they expire or are revoked, and admins can still review, revoke, disable and delete.
- A service account is deleted: its tokens, legacy credentials, pairing codes, manager assignments, delivery address, pending deliveries and delivery log are deleted with it; its files follow the normal account-deletion rules.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts and roles**

- **FR-001**: Instance admins and service-account admins MUST be able to create a service account with an account name, a display name, a description and managers. Managers may be people and groups; at least one must be a person.
- **FR-002**: The system MUST refuse to create a service account whose name matches an existing account from any account source.
- **FR-003**: The role of service-account admin MUST be given by delegating the *Service accounts* administration section to a group, in the same way other administration sections are delegated.
- **FR-004**: Only personal accounts MUST be able to act as manager or service-account admin. A service account MUST never gain management or administrative rights, including through group membership.
- **FR-005**: Every management operation MUST check, before it acts, that the caller is an instance admin, a service-account admin where this specification allows it, or a manager of the specific account concerned. Operations addressed by token identifier MUST check the caller's rights on the account that owns the token.
- **FR-006**: Management operations MUST only be accepted from a person's own authenticated session or credential and MUST NOT be accepted from any service account credential, except the self-service operations in FR-053.
- **FR-007**: Operations that create or extend access (issuing or renewing a token, creating a pairing code, adding a group, setting or confirming a delivery address, changing Scan to me settings, enabling an account, changing managers, converting an account) MUST require the same recent re-confirmation of identity the instance requires for creating an app password.
- **FR-008**: Service-account admins MUST be able to see all service accounts and change their managers. Managers MUST only see and act on the accounts they manage.
- **FR-009**: Only people permitted by the instance setting *Who can be a manager* MUST be accepted as managers. The check MUST be applied both when a manager is named and each time a manager acts.
- **FR-010**: Service accounts MUST appear in the Accounts list with a *Service* badge, their managers and a filter, and in sharing-dialog search with display name, description and a *Service* badge, subject to the instance's existing sharing-search restrictions.
- **FR-011**: Only instance admins MUST be able to delete a service account or convert an existing account.

**No interactive sign-in**

- **FR-012**: A service account MUST have no password, and no operation (profile change, administration, account API, password reset) may set one.
- **FR-013**: The login page, the client login flow, password reset and every other interactive sign-in method MUST refuse service accounts. The refusal on public pages MUST NOT reveal whether the name belongs to a service account.
- **FR-014**: A service account credential MUST NOT be usable to open an interactive web session or to create further credentials for the account. New credentials for a service account can only come from the account page, a pairing code, or rotation of an existing credential.

**Group membership**

- **FR-015**: Managers MUST be able to add the service account only to groups that they are themselves a member of and that the instance allows sharing with, and to remove it from any of its groups. Instance admins MUST be able to add and remove any group from the Accounts list.
- **FR-016**: A service account MUST NOT be a member of the administrators group, a group administrator, or a member of a group that holds a delegated administration section. Attempts by anyone to create such a state MUST be refused.

**Tokens**

- **FR-017**: Managers and admins MUST be able to issue a token with a name, a scope chosen with the existing token-scope picker (first and default option: *Everything this account can reach*), whether it may use Scan to me (default: no), and an expiry of at most the instance maximum token lifetime.
- **FR-018**: A token value MUST be shown only once, to the person who created it, and MUST NOT be retrievable afterwards, nor appear in any notification, email, Activity entry, audit entry or log.
- **FR-019**: The account page MUST list every credential that can act as the account, with name, scope, created by, created at, expires at, last used, last address used from, and the device name for paired tokens. Legacy credentials of converted accounts MUST be included and marked.
- **FR-020**: Every credential of a service account MUST have an expiry, and an expired credential MUST be rejected.
- **FR-021**: *Renew* MUST set the expiry to now plus the token's lifetime, capped at the instance maximum, and MUST only be possible as a deliberate action by a manager or admin. Opening a link from a notification or email MUST NOT renew by itself.
- **FR-022**: *Revoke* MUST make a credential unusable immediately and remove it.
- **FR-023**: An integration MUST be able to rotate its own token through the existing app-password rotation operation. Rotation MUST return a new value, invalidate the old one, and keep the token's name, scope, permissions and expiry date unchanged.
- **FR-024**: Neither self-rotation nor automatic rotation may extend a credential's expiry. Only renewal by a manager or admin extends it.
- **FR-025**: Managers MUST receive a notification and an email seven days before a credential expires, with a link to the account page.
- **FR-026**: When the instance maximum token lifetime is lowered, the system MUST shorten existing expiries so that none lies further in the future than the new maximum.

**Pairing**

- **FR-027**: Managers and admins MUST be able to create a pairing code: six digits, generated unpredictably, valid for seven days, for N devices (1–50, default 1), with the scope and Scan to me permission the resulting tokens will have (default: the account's default scope, Scan to me off unless the account has it turned on and the manager selects it).
- **FR-028**: The code MUST be shown once on creation in a printable form and MUST NOT be retrievable afterwards. Managers MUST be able to cancel an active code. An account MUST have at most one active code.
- **FR-029**: A device MUST be able to pair without prior authentication by submitting account name, code and device name, and on success MUST receive a new token named after the device, with the code's scope and an expiry at the instance maximum.
- **FR-030**: A code MUST accept at most five wrong submissions in total and at most N successful pairings. Both limits MUST hold exactly when any number of requests arrive at the same time: a sixth guess is never evaluated and an (N+1)th token is never issued.
- **FR-031**: After the fifth wrong submission the code MUST be used up and the managers notified. A used-up or expired code MUST be replaceable with one action.
- **FR-032**: The pairing operation MUST give one identical refusal, with no observable difference in content, for an unknown account, an account that is not a service account, a disabled account, a missing, expired or used-up code, and a wrong code.
- **FR-033**: Failed pairing attempts MUST additionally be subject to the instance's standard slowing-down of repeated failed attempts from the same origin. Successful pairings MUST NOT count towards it, and instance admins MUST be able to exempt their own site networks with the instance's existing exemption list.
- **FR-034**: Pairing MUST be refused while the account is disabled or the feature is switched off.
- **FR-035**: The device name MUST be limited to 64 characters and treated as plain text wherever it is shown.

**Delivery and rotation**

- **FR-036**: A service account MUST be able to have one delivery address. Managers and admins set it on the account page.
- **FR-037**: A service token MUST be able to submit a delivery address for its own account. A submitted address MUST stay pending and unused until a manager or admin confirms it. Managers MUST be notified of each pending request, and a new request replaces an earlier pending one.
- **FR-038**: A delivery address MUST be accepted only if (a) it uses an encrypted connection to a publicly reachable host and passes the instance's standard protections for outbound requests, or (b) its scheme, host and port match an entry on a list of approved delivery destinations kept by the instance admin. Addresses on the instance's own machine or on private or otherwise non-public networks MUST be refused unless approved under (b). Unencrypted addresses are only possible under (b).
- **FR-039**: The check in FR-038 MUST be applied when an address is set or confirmed and again at every delivery attempt, against the host actually contacted.
- **FR-040**: Delivery MUST NOT follow redirects. A redirect answer is a failed attempt and is logged as such.
- **FR-041**: While an account has a confirmed delivery address and delivery is on for the instance, the system MUST replace the value of each of the account's service tokens every 30 days and send the token identifier, the new value and the token's expiry date to the address. Managers MUST be able to exclude individual tokens. Legacy credentials are not rotated.
- **FR-042**: Delivery MUST count as successful on any success status. Failures MUST be retried with increasing pauses for 24 hours. Each attempt MUST give up after 10 seconds.
- **FR-043**: Until a new value is delivered, the previous value MUST stay valid. After successful delivery the previous value MUST stop working when the new value is first used or 24 hours after delivery, whichever comes first. At no time may more than two values be valid for one token.
- **FR-044**: If delivery has not succeeded after 24 hours, the undelivered value MUST be discarded and made unusable, the previous value MUST stay valid until the token's expiry, and the managers MUST be notified.
- **FR-045**: A new value awaiting delivery MUST be protected at rest and erased as soon as it is delivered or discarded.
- **FR-046**: *Send test delivery* MUST send a sample message immediately to the confirmed address. The sample MUST NOT contain any real credential. Test deliveries MUST be limited to a small number per account per hour.
- **FR-047**: Every delivery attempt MUST be logged with time, destination, status, duration and at most the first 4 KB of the answer. Any credential value in the answer MUST be removed before it is stored. Answer excerpts MUST be visible to managers and admins only. Log entries MUST be removed after 30 days.
- **FR-048**: Every manager MUST be notified whenever the delivery address of an account is set, confirmed, changed or removed.
- **FR-049**: Changing or removing the delivery address MUST discard pending deliveries for the old address.

**Self-service for integrations**

- **FR-050**: A service token MUST be able to read, for its own account only: the account name, display name and description, its own token's name, scope, permissions and expiry, whether a delivery address is confirmed or pending, and the delivery log without answer excerpts.
- **FR-051**: A service token MUST NOT be able to read other tokens' details, managers, pairing codes or answer excerpts, and MUST NOT be able to change anything about its account except submitting a delivery address request (FR-037) and triggering a test delivery to the confirmed address (FR-046).
- **FR-052**: Self-service operations MUST be refused for any credential that is not a service account credential.
- **FR-053**: The self-service operations in FR-050 and FR-051 are the only management-related operations a service account credential may call.

**Scan to me**

- **FR-054**: Managers MUST be able to turn Scan to me on and off per service account (default off) and choose who can receive scans: everyone on the instance (default) or selected groups.
- **FR-055**: Scan to me operations MUST only be accepted from a token of that account that carries the Scan to me permission, while Scan to me is on for the account.
- **FR-056**: Recipients MUST be enabled personal accounts. Service accounts, disabled accounts and people who opted out MUST NOT receive scans.
- **FR-057**: Every person MUST be able to opt out of receiving scans in their Files settings.
- **FR-058**: A device MUST be able to identify the recipient by username or by badge number. A successful lookup MUST return only the recipient's display name, so the device can show it for confirmation.
- **FR-059**: Lookups and uploads for a person who does not exist, is not allowed to receive, or opted out MUST be answered with one identical generic refusal. Repeated failed lookups by one token MUST be slowed down, and the managers MUST be notified when a token passes 20 failed lookups in an hour.
- **FR-060**: Upload MUST add a new file in the recipient's Scans folder and MUST NOT overwrite, move, rename or delete anything. Name collisions get a numbered suffix. File names supplied by the device MUST be reduced to a safe base name.
- **FR-061**: Uploads MUST be limited to document and image file types commonly produced by scanners (PDF, TIFF, JPEG, PNG), verified from the content, to a maximum size set by the instance admin (default 100 MB), and MUST count against and respect the recipient's storage quota.
- **FR-062**: A device MUST be able to list recent scans and download one for *Print again* only for files that the same token itself delivered to that person through Scan to me within the last 30 minutes, at most the five newest. No other content of the Scans folder or of the person's files may be listed, previewed or downloaded through Scan to me, whatever identifier is supplied.
- **FR-063**: Each person MUST be able to choose their Scans folder in Files settings. Only a folder in the person's own storage may be chosen, not a folder shared to them by someone else or one on connected external storage. The default `/Scans` is created on first delivery. The settings page MUST point out when the chosen folder is shared with others.
- **FR-064**: The Scans folder location MUST be validated when it is set and again at each delivery; a delivery MUST never be written outside the recipient's own storage.
- **FR-065**: A new profile field *Badge number* MUST exist. Its value MUST be unique across the instance, visible only to the person and to admins, never shared with other users, other servers or public directories, and its visibility MUST NOT be changeable.
- **FR-066**: The badge number MUST be editable by admins. Editing by the person themself MUST be controlled by an instance setting that is off by default.
- **FR-067**: Each delivered scan MUST create an Activity entry for the recipient naming the service account and the file, and the file MUST be attributed to the service account as its author in Activity.

**Lifecycle**

- **FR-068**: *Disable account* MUST be available to managers and admins and MUST immediately cause every credential of the account, including legacy credentials, to be rejected, pairing to be refused, and rotation, delivery and Scan to me to stop.
- **FR-069**: An account disabled by a manager MAY be enabled again by a manager or admin. An account disabled by an admin MUST only be enabled again by an admin.
- **FR-070**: Deleting a service account MUST delete its credentials, pairing codes, manager assignments, delivery address, pending deliveries and delivery log. Its files follow the normal account-deletion rules.
- **FR-071**: When a manager's account is deleted, the manager MUST be removed from every service account. When an account is left without a manager who is a person, instance admins and service-account admins MUST be notified.
- **FR-072**: When a manager is removed from an account for any reason, the remaining managers MUST be notified with the list of manually issued tokens that person created.

**Conversion**

- **FR-073**: Instance admins MUST be able to convert an existing account into a service account in place, from the Accounts list and from the command line, naming at least one manager who is a person, after an explicit confirmation that states that the managers gain control of the account and everything it can reach.
- **FR-074**: Conversion MUST be refused for accounts that are in the administrators group, hold any group-administrator or delegated administration role, are the acting admin's own account, or do not come from the built-in account source.
- **FR-075**: Conversion MUST keep files, shares and group memberships, MUST remove the password and every other interactive sign-in credential, and MUST end all of the account's interactive sessions.
- **FR-076**: Existing app passwords of a converted account MUST keep working, MUST be listed as legacy credentials, and MUST receive an expiry of the conversion date plus the instance maximum token lifetime. They can be renewed and revoked like service tokens.

**Instance settings**

- **FR-077**: The *Service accounts* administration section MUST offer: enable service accounts (default on); maximum token lifetime (default 90 days, range 7–365); who can be a manager (everyone by default, or selected groups); delivery on or off (default on); the list of approved delivery destinations (empty by default); the maximum scan size; and whether people may edit their own badge number (default off).
- **FR-078**: The approved delivery destinations, the enable switch and the delivery switch MUST only be changeable by instance admins, not by service-account admins.

**Activity, notifications and audit**

- **FR-079**: Activity for the service account and its managers MUST record: token issued, renewed, revoked, rotated and expired; device paired; pairing code created, cancelled and used up; group added and removed; delivery address requested, confirmed, changed and removed; delivery failed for 24 hours; Scan to me settings changed; account disabled and enabled.
- **FR-080**: The audit log MUST record, with the acting person or credential: account created, deleted, converted, disabled and enabled; managers changed; group membership changed; token issued, renewed, revoked and rotated; pairing code created, pairing success and failure; delivery address requested, confirmed, changed and removed; Scan to me settings changed; instance settings of this feature changed.
- **FR-081**: Managers MUST be notified of: becoming a manager, token expiry in seven days, used-up pairing codes, pending delivery address requests, delivery address changes, failed deliveries, repeated failed Scan to me lookups, and removal of another manager.

### Key Entities

- **Service account**: A non-personal account with name, display name, description, enabled state (and who disabled it), and Scan to me settings. Behaves like any account for files, shares, groups and quota, but has no password and no interactive sign-in.
- **Manager assignment**: Links a service account to a person or a group that looks after it.
- **Service token**: A credential of a service account with name, scope, Scan to me permission, lifetime, expiry, creator, optional device name, the pairing code it came from, last use, last rotation, and whether it takes part in automatic rotation. A legacy credential is an app password that existed before conversion.
- **Pairing code**: A short-lived secret for one service account with creator, expiry, permitted number of devices, number already paired, number of wrong submissions, scope and permission for resulting tokens, and state (active, used up, expired, cancelled).
- **Delivery address**: The single confirmed destination of an account for new token values, who set it and when; optionally one pending request submitted by a token.
- **Pending delivery**: A new token value waiting to be handed over, with its retry state.
- **Delivery log entry**: One delivery attempt with time, destination, token, status, duration and a cleaned excerpt of the answer.
- **Approved delivery destination**: An instance-admin entry (scheme, host, port) that permits delivery to a non-public or unencrypted destination.
- **Scan delivery record**: Which token delivered which file to which person and when; the only basis for recent scans and *Print again*.
- **Scans folder preference and opt-out**: Per person, where scans are stored and whether the person accepts scans.
- **Badge number**: A unique, non-shared profile value of a person used to identify them at a device.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can create a service account with one manager in under two minutes, and the manager can issue a first working token in under one minute.
- **SC-002**: An installer who has the code can connect a device in under one minute, without knowing any password.
- **SC-003**: 100% of interactive sign-in attempts for service accounts are refused, across every sign-in method the instance offers.
- **SC-004**: No credential of a service account remains usable for longer than the instance maximum token lifetime without a manager or admin having renewed it.
- **SC-005**: After *Disable account* or *Revoke*, the affected credentials are rejected on their next use, in every case.
- **SC-006**: In tests with 100 simultaneous pairing requests for one code, never more than the permitted number of devices is paired and never more than five wrong codes are evaluated.
- **SC-007**: A manager is never able to give a service account access to anything the manager could not already reach themself, verified for group membership, token scope and Scan to me.
- **SC-008**: A Scan to me device never obtains the name, preview or content of a file that it did not deliver itself, verified against folders that hold other documents.
- **SC-009**: A scan addressed to a permitted person appears in their Scans folder within 10 seconds of the upload finishing, with an Activity entry.
- **SC-010**: At least 95% of automatic rotations are delivered on the first attempt at design-partner sites, and a receiver outage of up to 24 hours causes no integration to lose access.
- **SC-011**: No delivery is ever sent to a destination that is neither public nor approved by the instance admin, verified with addresses that redirect or resolve to non-public hosts.
- **SC-012**: For every credential of a service account, an admin can tell within 30 seconds who created it, what it can reach, where it was last used from and when it expires.
- **SC-013**: Support tickets about integrations broken by a changed or lost shared password fall by half among customers that convert their technical accounts, within two releases.
- **SC-014**: No token value or pairing code is found in any notification, email, Activity entry, audit entry, delivery log or server log during testing.

## Assumptions

**Decisions that differ from the PRD** (each resolves a conflict between a PRD statement and the PRD's own goals, or closes a gap that would let one role act beyond its intended reach; product and engineering owners should confirm them in review):

- **Rotation does not start a new lifetime** (PRD FR-8, FR-13). If any holder of a token could extend it indefinitely by rotating, goal G4 and the quarterly re-confirmation described in PRD §11 would never happen, and a copied token could be kept alive forever. Rotation changes the secret; only a manager's or admin's renewal moves the expiry. Integrations keep working unattended for the whole lifetime, and managers are reminded seven days before expiry.
- **Managers can only add the account to groups they belong to, and never to administrative groups** (PRD FR-4 allowed every group the instance allows sharing with). Otherwise an ordinary user who manages one service account could add it to any group, issue a token and read everything shared with that group, or make the account an administrator. The PRD's own example (the team lead adds the account to his team's group) still works.
- **Pairing is also covered by the instance's standard slowing-down of failed attempts** (PRD §8.2 excluded it). The per-code limit stays as specified. The standard protection delays repeated failures rather than blocking a site after one typo, successful pairings do not count, and sites can be exempted with the existing exemption list. Without it, anyone on the internet could use up every pairing code on an instance at no cost. The per-code limits are required to hold exactly under simultaneous requests.
- **Pairing answers do not reveal why they failed**, so the endpoint cannot be used to find out which service accounts exist or have a code open.
- **Delivery to non-public addresses needs an instance-admin approved destination** (PRD §8.3 allowed any local address). Managers are ordinary users and tokens sit on devices; letting either point the server at arbitrary internal addresses and read back 4 KB of the answer would open the customer's internal network to them. Hubs on the LAN remain supported: the admin approves the hub once.
- **Delivery does not follow redirects** (PRD §8.3 followed up to three). A redirect could lead to a destination that was never checked, and a login gateway answering with a page would be recorded as a successful hand-over although the hub never received the token.
- **A delivery address submitted by a token needs confirmation by a manager** (PRD FR-12 let it take effect directly). Otherwise the holder of any single token, including a narrowly scoped or stolen one, could redirect every future token of the account to an address of their choice. Self-registration by the hub still works with one click by a manager.
- **Tokens see a reduced view through self-service** (PRD §8.5 gave them the managers' operations): no other tokens' details, no managers, no answer excerpts.
- **Answer excerpts in the delivery log have credential values removed and are kept for 30 days.**
- **The previous token value stays valid for up to 24 hours after a successful delivery**, or until the new value is first used, so that a hub has time to hand the new value to the device. The PRD ended validity at delivery.
- **Recent scans and *Print again* only cover what the same device token delivered in the last 30 minutes** (PRD FR-17 listed the five newest files of the folder). People at a device are identified by a username or badge number that others may know, and the Scans folder can be any folder such as `/Documents/Referrals`. Listing the folder would let anyone at a copier, or anyone holding a device token, see and print another person's latest documents. The device already handled the files it scanned itself, so showing those back gives the "it arrived, print it again" experience without exposing anything else. A longer history would need the person to prove who they are at the device (for example a personal PIN) and is left for a follow-up.
- **Scan to me is a permission of individual tokens and is off by default per account**, so a token issued for another purpose (for example a CI job) cannot write into people's folders.
- **Scans are limited to common scanner file types and a maximum size, and people can opt out**, because the default audience is everyone on the instance.
- **The Scans folder must be in the person's own storage**; folders received from others and external storage are excluded so that a device cannot write into places with other owners or other access rules.
- **Badge numbers are unique, private and by default only editable by admins** (PRD FR-19 let the person edit it). If people could freely set the value, someone could register a colleague's badge number and receive that colleague's scans. Admins can allow self-editing where badges are not managed centrally; uniqueness is enforced in both cases, and the device shows the recipient's name before scanning.
- **Conversion is reserved for instance admins and refused for administrative accounts** (the PRD did not say who may convert). Conversion hands control of an existing account and everything it can reach to the named managers, so a delegated role must not be able to do it.
- **Legacy app passwords of converted accounts receive an expiry** (the PRD kept them as they were). They continue to work during a transition period of one maximum token lifetime and are listed on the account page, which keeps goals G4 and G5 true for converted accounts.
- **An account disabled by an admin can only be enabled by an admin**, so that an admin's response to an incident cannot be undone by a manager.

**PRD open questions, resolved:**

- The *Service* badge is shown in both the Accounts list and sharing-dialog search results, so people know they are sharing with a non-personal account looked after by others.
- A per-device icon set in the token list is out of scope for this release.
- *Print again* from the person's Files app ("Send to copier") is out of scope for this release.
- The default Scans folder name is `/Scans` and is not localised in this release; each person can choose another folder.

**Other assumptions:**

- Token scopes work as shipped in Nextcloud 34 and are not changed. The account's "default scope" is *Everything this account can reach*.
- Service accounts are created in the instance's built-in account source; accounts from external directories cannot be service accounts.
- Service-account admins can create accounts and change managers but cannot delete or convert accounts or change the instance-level switches and the approved destination list.
- When the feature is switched off, existing tokens keep working until they expire or are revoked, to avoid an accidental outage of every integration; admins can disable individual accounts.
- Expired tokens remain renewable for 30 days and are then removed.
- A manager group must not be the only manager; at least one named person is required at creation, and admins are notified when none remains.
- The description of a service account is visible to everyone who can find the account in sharing search and must not contain confidential information; the form says so.
- The metrics in PRD §13 are collected only as aggregate counts through the instance's existing opt-in usage reporting, without account names, device names or addresses.
- Federation, OAuth2 client credentials, printing itself, and converting a service account back to a personal account are out of scope, as in the PRD.
- Documentation (admin manual, installer guide for pairing, integrator page for delivery and rotation) is delivered alongside the feature and is not specified here.
- The feature is large and touches authentication, sharing, files, profile and settings. It is expected to be planned and delivered in several independently reviewable parts following the story priorities above.
