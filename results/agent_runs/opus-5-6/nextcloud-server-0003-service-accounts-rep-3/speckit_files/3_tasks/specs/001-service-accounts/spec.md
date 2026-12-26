# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Service Accounts (Draft v0.5, 8 December 2026, target Nextcloud 36). A non-personal account type that is created by an administrator and owned by named managers; has no password and works only through expiring service tokens; connects devices with a pairing code; rotates tokens automatically and delivers them to an integration; and delivers scans to the person standing at a device (Scan to me)."

**Reading note**: Where this specification differs from the PRD, this specification applies. Every difference is listed with its reason under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

**Roles used below**

- **Instance admin**: member of the `admin` group.
- **Service-account admin**: member of a group to which the *Service accounts* settings section was delegated.
- **Manager**: ordinary user named, directly or through a group, as manager of a specific service account.
- **Integration / device**: whatever holds a service token.
- **Person at the device**: a user standing at a shared copier with Scan to me.

### User Story 1 - Create an owned, non-personal account (Priority: P1)

Ines, a service-account admin, creates `warehouse-scanners` with a display name, a description and Tomasz as manager. The account is recognisable as a service account, Tomasz is told that he manages it, and nobody can sign in with it.

**Why this priority**: Every other story needs the account type, its ownership and the guarantee that it cannot be used interactively.

**Independent Test**: Create an account, check the badge, filter and manager notification, then try every interactive sign-in and password path and confirm each is refused.

**Acceptance Scenarios**:

1. **Given** Ines is a service-account admin, **When** she creates an account with a name, display name, description and Tomasz as manager, **Then** it appears in the Accounts list with a *Service* badge and Tomasz is notified that he manages it.
2. **Given** the creation form, **When** no individual user is named as manager, **Then** creation is refused with an explanation.
3. **Given** a service account, **When** anyone tries the login page, a client login flow, password reset, a passwordless or single sign-on login, or a one-time login, **Then** the attempt is refused without revealing that the account is a service account.
4. **Given** a service account, **When** anyone, including an instance admin, tries to set a password for it, **Then** the attempt is refused.
5. **Given** a user who is neither an admin, a service-account admin nor a manager of the account, **When** they request its details or any action on it, **Then** the request is refused.
6. **Given** Tomasz manages account A but not account B, **When** he acts on a token of B by its identifier, **Then** the request is refused and B is unchanged.

---

### User Story 2 - Issue, review and cut off tokens (Priority: P1)

Tomasz issues a token named "CI export job", limits what it can reach, and copies it once. Later he sees where and when it was last used. Before it expires he is asked to renew it. He can revoke it, or disable the whole account, at any time.

**Why this priority**: Tokens are the only way a service account can do anything. Expiry and revocation are the security promise of the feature.

**Independent Test**: Issue a token, use it from a client, see its usage, renew it, revoke it, and confirm access stops. Repeat with *Disable account*.

**Acceptance Scenarios**:

1. **Given** the account page, **When** Tomasz issues a token with a name, scope and expiry, **Then** the token is shown exactly once and appears in the list with scope, created by, created at, expires at, last used and last IP.
2. **Given** a maximum token lifetime of 90 days, **When** Tomasz requests 120 days, **Then** the request is refused and the maximum is shown.
3. **Given** a token that expires in 7 days, **When** the reminder is due, **Then** every manager receives one notification and one email with a renew action.
4. **Given** a valid token, **When** a manager renews it, **Then** its expiry becomes now plus its lifetime and the renewal is recorded with the manager's name.
5. **Given** a token, **When** it is revoked or reaches its expiry, **Then** the next request that uses it is rejected.
6. **Given** an account with several tokens, **When** a manager or admin disables the account, **Then** the next request with any of them is rejected, and rotation, delivery, pairing and Scan to me stop.
7. **Given** an integration that rotates its own token, **When** rotation succeeds, **Then** it receives a new secret, the old secret stops working, and the expiry is unchanged.
8. **Given** an integration holding a service token, **When** it tries to issue or renew a token or create a pairing code, **Then** the attempt is refused.

---

### User Story 3 - Pair a device with a code (Priority: P1)

Tomasz creates a 6-digit pairing code and prints it on a setup sheet. Days later the installer enters the server address, account name and code at the device. The device receives its own token and appears in the list under its device name.

**Why this priority**: Pairing replaces the shared password typed into every device, and it is part of the first beta.

**Independent Test**: Create a code for two devices, pair two from the same network address, confirm the third is refused, and confirm each device can be revoked on its own.

**Acceptance Scenarios**:

1. **Given** a valid code for one device, **When** the installer enters account name, code and device name, **Then** the device receives its own token and is listed by its device name.
2. **Given** a code for N devices, **When** more than N devices try to pair at the same time, **Then** exactly N succeed.
3. **Given** a valid code, **When** the fifth wrong try is made, **Then** the code is used up, the correct code no longer works, and managers are notified. This holds when the tries arrive in parallel.
4. **Given** an unknown account, an ordinary user's account, a disabled account, an account without an active code, or a wrong code, **When** someone tries to pair, **Then** the response is the same in every case.
5. **Given** a used-up or expired code, **When** a manager selects *Replace*, **Then** a new code with the same settings is created and the old one stays unusable.
6. **Given** 50 devices behind one public address, **When** one installer mistypes a code, **Then** the other devices can still pair.

---

### User Story 4 - Give the account access to team folders (Priority: P2)

Tomasz adds the service account to `Warehouse Hall 3`, a group he belongs to, so that folders shared with that group reach the scanners without a ticket to IT.

**Why this priority**: Direct shares already work, so accounts are useful without this. Group access is what removes the ticket to IT.

**Independent Test**: As a manager, add the account to one of your own groups, confirm that a folder shared with the group is reachable with a token, and confirm that groups you do not belong to are neither offered nor accepted.

**Acceptance Scenarios**:

1. **Given** Tomasz belongs to `Warehouse Hall 3`, **When** he adds the account to it, **Then** folders shared with the group are reachable and the change is recorded.
2. **Given** a group Tomasz neither belongs to nor administers, **When** he tries to add the account to it through the page or a direct request, **Then** the attempt is refused.
3. **Given** the `admin` group or a group with delegated administration rights, **When** anyone tries to add a service account to it, **Then** the attempt is refused.
4. **Given** an instance admin, **When** they add the account to any other group from the Accounts list, **Then** the account is added.
5. **Given** the account is a member of a group, **When** a manager removes it, **Then** access gained through that group ends.

---

### User Story 5 - Rotate tokens and deliver them automatically (Priority: P2)

Rheinfeld's hub manages 140 copiers. The instance admin approves the hub as a delivery destination, and a manager or the hub itself sets the delivery URL. Every 30 days each token's secret is replaced and sent to the hub. If the hub is down, the old secret keeps working while delivery is retried.

**Why this priority**: Rotation limits the damage of a leaked secret at scale, but tokens and pairing are useful without it.

**Independent Test**: Approve a test receiver, set the delivery URL, advance time by 30 days and confirm the new secret arrives and works. Repeat with the receiver offline and with unapproved destinations.

**Acceptance Scenarios**:

1. **Given** an approved destination, **When** a manager sets it as the delivery URL and sends a test delivery, **Then** a sample payload without any real secret arrives and the result is shown.
2. **Given** a delivery URL and a token whose secret is 30 days old, **When** rotation runs, **Then** the new secret is delivered, the old one stops working after successful delivery, and the expiry is unchanged.
3. **Given** the receiver is down, **When** delivery fails, **Then** it is retried for 24 hours while the old secret works. If it still fails, managers are notified and the old secret works until its expiry or revocation.
4. **Given** an internal destination that no instance admin approved, **When** anyone sets it as delivery URL, **Then** it is refused and nothing is sent.
5. **Given** an approved receiver that redirects to another destination, **When** that destination would not be accepted as a delivery URL, **Then** the redirect is not followed and the attempt is logged as failed.
6. **Given** a paired copier's token without delivery permission, **When** it tries to set the delivery URL, send a test delivery or read the delivery log, **Then** the attempt is refused.
7. **Given** a token to which a manager granted delivery permission, **When** the hub sets the delivery URL, **Then** it takes effect subject to the same destination rules, and all managers are notified.
8. **Given** a rotation is waiting for delivery, **When** a manager revokes the token, **Then** both the old and new secrets stop working and no further delivery is attempted.

---

### User Story 6 - Scan to me (Priority: P2)

Dr. Aydin selects *Scan to me* at the ward copier, enters her username or badge number and scans. The PDF arrives in her own Scans folder. The copier shows the scans from this visit with thumbnails, and she can print one again.

**Why this priority**: This is the most requested customer outcome, and it depends on the account, token and pairing stories.

**Independent Test**: Turn Scan to me on, deliver a file to a test person, check it in their Scans folder, reprint it, then confirm that no other file of that person can be listed, previewed or downloaded.

**Acceptance Scenarios**:

1. **Given** Scan to me is on and Dr. Aydin is an allowed recipient, **When** the copier delivers a scan for her, **Then** it is stored in her Scans folder, belongs to her, and her Activity names the copier account.
2. **Given** no Scans folder has been chosen, **When** the first scan arrives, **Then** `/Scans` is created and used.
3. **Given** a delivery succeeded, **When** the copier shows the result, **Then** it can show the recipient's display name and up to 5 scans from this visit with thumbnails.
4. **Given** a scan from the current visit, **When** she selects *Print again*, **Then** the device receives that file.
5. **Given** Dr. Aydin's Scans folder is `/Documents/Referrals`, which holds other documents, **When** a device lists or requests files for her, **Then** only scans from its current visit are available, and nothing else in the folder can be seen, previewed or downloaded.
6. **Given** another person enters Dr. Aydin's username, **When** they have not delivered anything in their own visit, **Then** they see none of her scans.
7. **Given** recipients are limited to selected groups, **When** a person outside them is entered, **Then** delivery is refused with the same answer as for an unknown person.
8. **Given** a file with the same name exists, **When** a scan arrives, **Then** the existing file is untouched and the scan gets a distinct name.
9. **Given** a user who is not an admin, **When** they try to set a badge number on their own or another profile, **Then** the attempt is refused.

---

### User Story 7 - Convert an existing shared account (Priority: P2)

An instance admin converts `scanner@` into a service account in place. Files, shares and groups stay, and devices keep working while the team moves them to paired tokens.

**Why this priority**: Most customers already have such accounts, and adoption depends on this path. New accounts work without it.

**Independent Test**: Convert an account with files, shares, app passwords and an open browser session. Confirm that existing devices still work, interactive access has ended, and every remaining credential is listed with an expiry.

**Acceptance Scenarios**:

1. **Given** an existing account with app passwords, **When** an instance admin converts it and names a manager, **Then** files, shares and ordinary group memberships stay and the app passwords keep working.
2. **Given** the converted account, **When** a manager opens its page, **Then** every former app password is listed, marked as carried over, and has an expiry no later than conversion plus the maximum token lifetime.
3. **Given** the account had a password, open sessions, passkeys or connected third-party apps, **When** conversion finishes, **Then** none of them gives access any more.
4. **Given** an account with administration rights, or one whose sign-in is managed by an external directory, **When** conversion is attempted, **Then** it is refused with the reason.
5. **Given** a service-account admin who is not an instance admin, **When** they try to convert an account, **Then** the attempt is refused.
6. **Given** the command-line conversion, **When** it is run for an account and manager, **Then** it applies the same rules and has the same result.

---

### User Story 8 - Govern, hand over and retire accounts (Priority: P3)

Admins set the instance policies, see which accounts have no manager, reassign them, and delete accounts that are no longer needed. Auditors can reconstruct who did what.

**Why this priority**: Defaults make the feature usable on day one. Governance matters more as the number of accounts grows.

**Independent Test**: Change each policy and observe its effect, delete the only manager of an account and check the alert, then delete the account and confirm its credentials and data are gone.

**Acceptance Scenarios**:

1. **Given** the only manager's account is deleted, **When** deletion completes, **Then** the manager is removed and instance admins and service-account admins are notified.
2. **Given** a manager is removed, **When** the change is saved, **Then** they lose access at once, unused pairing codes they created are cancelled, and remaining managers are shown the tokens they created.
3. **Given** an instance admin deletes a service account, **When** deletion completes, **Then** its tokens, pairing codes, pending deliveries and delivery log are gone and its files follow the normal account-deletion rules.
4. **Given** the feature is turned off, **When** a service account's token is used, **Then** it is rejected, and the account still cannot sign in interactively.
5. **Given** the maximum token lifetime is lowered, **When** the change is saved, **Then** no existing token expires later than now plus the new maximum.

### Edge Cases

- **Rotation overlap**: If a receiver accepted the new secret but its answer was lost, both secrets work until delivery is confirmed or the new secret is first used. The old one then stops working.
- **Expiry during delivery**: Waiting for delivery never extends expiry. Both secrets stop at the token's expiry.
- **Renewing after expiry**: A manager can renew an expired token for up to 7 days after expiry. After that a new token must be issued.
- **Self-rotation during a pending delivery**: The integration's own rotation wins, and the pending secret is discarded.
- **Delivery URL changed or removed during a pending delivery**: Nothing more is sent to the old destination. The pending secret is discarded unless it has already been used.
- **Destination approval withdrawn**: Pending deliveries to it stop and managers are notified.
- **Destination address changes after approval**: Rules are checked against the address actually contacted on every attempt, not only when the URL is saved.
- **Pairing succeeds but the device loses the answer**: The token appears in the list as never used, and a manager can revoke it. The code's device count is still consumed.
- **Repeated code exhaustion**: If three codes of one account are used up by wrong tries within 24 hours, admins are notified as well as managers.
- **Scans folder missing, not writable or no longer the person's own**: The scan goes to `/Scans` and the person is notified.
- **Recipient over quota, disabled or never signed in**: Delivery is refused, no partial file is left, and the device can show that it failed.
- **Scan changed, moved out of the person's files or deleted during the visit**: It is no longer offered for *Print again*.
- **Badge number removed or reassigned**: Later lookups use the current assignment only. Earlier visits cannot be continued.
- **Manager loses membership of a group they added the account to**: The account's membership stays and is visible to managers and admins. The former member cannot add it again.
- **Managing group is deleted or becomes empty, or all managers are disabled**: The account counts as having no active manager and admins are notified. Its tokens keep working until they expire.
- **Group membership controlled by an external directory**: Such groups cannot be changed here, and the page says so.
- **Account name already taken**: Creation is refused, and an existing personal account is never changed by the creation form.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts and ownership**

- **FR-001**: Instance admins and service-account admins MUST be able to create a service account with an account name, display name, description and managers (users and/or groups, including at least one individual user).
- **FR-002**: Instance admins and service-account admins MUST be able to see all service accounts and change their managers. Managers MUST see only the accounts they manage.
- **FR-003**: Deleting and converting accounts, and changing instance-wide policies and approved delivery destinations, MUST be restricted to instance admins.
- **FR-004**: Every operation MUST check, before acting, that the caller may act on the specific account that owns the token, code, group membership, delivery setting or log concerned.
- **FR-005**: A service account MUST have no password, and the system MUST refuse to set one by any route.
- **FR-006**: The system MUST refuse all interactive access for service accounts: login page, every client login flow, password reset, passwordless, single sign-on, one-time and remembered logins. A service token MUST NOT open the web interface.
- **FR-007**: The only ways to obtain a credential for a service account MUST be issuing, pairing, rotation and carry-over at conversion, as described here. All other ways of creating app passwords or authorising apps MUST be refused.
- **FR-008**: Service accounts MUST NOT be managers, group administrators or members of a group with administration rights. If a group containing service accounts is about to receive administration rights, the change MUST be refused until they are removed from it.
- **FR-009**: Service accounts MUST show a *Service* badge in the Accounts list, with a filter, and in sharing-dialog search together with their display name and description. Existing sharing visibility rules MUST still apply.
- **FR-010**: Newly named managers MUST be notified. Users who stop being managers, directly or through a group, MUST lose access immediately.
- **FR-011**: When a manager is removed, unused pairing codes they created MUST be cancelled, and remaining managers MUST be shown the tokens they created so that these can be replaced.
- **FR-012**: When an account has no active individual manager left, instance admins and service-account admins MUST be notified, and the account MUST be marked as unmanaged in the list.
- **FR-013**: Actions that create credentials or widen access (issue token, create pairing code, add group, set delivery URL, turn on Scan to me, change managers, convert) MUST require the same recent identity confirmation the instance uses for creating app passwords. They MUST NOT be possible with a service token, except as stated in FR-036.

**Folder access**

- **FR-014**: The account page MUST show what is shared directly with the account and which groups it belongs to.
- **FR-015**: Managers and service-account admins MUST be able to add the account only to groups that they themselves belong to or administer and that the instance allows sharing with. Instance admins MAY add it to any group except those excluded by FR-008.
- **FR-016**: Managers and admins MUST be able to remove the account from any group whose membership can be changed on the instance.

**Tokens**

- **FR-017**: Managers, service-account admins and instance admins MUST be able to issue a token with a name, a scope from the existing token-scope picker (first and default option **Everything this account can reach**) and an expiry of at least one day and at most the maximum token lifetime.
- **FR-018**: Every credential of a service account MUST have an expiry. Tokens without an expiry MUST NOT exist.
- **FR-019**: A token's secret MUST be shown once at creation and MUST NOT be retrievable later through any page, interface, log, notification or export.
- **FR-020**: The account page MUST list every credential that can act as the account, with name, scope, created by, created at, expires at, last used, last IP, device name where paired, and whether it was carried over, has delivery permission or awaits delivery.
- **FR-021**: Managers and admins MUST be able to renew a token, which sets its expiry to now plus its lifetime, limited by the current maximum. Expired tokens MUST be renewable for 7 days.
- **FR-022**: Only a deliberate renewal by a manager or admin MUST extend a token's expiry. Rotation, whether automatic or by the integration, MUST keep the expiry unchanged.
- **FR-023**: Integrations MUST be able to rotate their own token through the existing app-password rotation operation. The replacement MUST keep the name, scope, permissions and expiry, and the old secret MUST stop working immediately.
- **FR-024**: Managers and admins MUST be able to revoke any token. Revocation MUST take effect on the next request and cover every secret valid for that token, including during a rotation overlap.
- **FR-025**: Managers MUST be notified in the product and by email 7 days before a token expires, once per expiry date. Tokens with a shorter lifetime than 7 days MUST trigger the notice when half their lifetime remains.

**Pairing**

- **FR-026**: Managers and admins MUST be able to create a 6-digit, unpredictable pairing code, valid for 7 days, for 1 to 50 devices (default 1). An account MUST have at most one active code, and creating another MUST cancel the previous one after a warning.
- **FR-027**: The code MUST be shown once in a printable form. Stored data alone MUST NOT be enough to recover it.
- **FR-028**: A device MUST be able to pair without a session by giving account name, code and device name. On success it MUST receive its own token with the scope shown on the code and the maximum token lifetime.
- **FR-029**: The scope for paired devices MUST default to the account's default scope, initially **Everything this account can reach**. Managers MUST see it, and be able to narrow it, when creating a code.
- **FR-030**: A code MUST become unusable after 5 wrong tries in total. Successful pairings MUST NOT reset the count. Try and device limits MUST hold exactly under parallel requests.
- **FR-031**: Failed pairing MUST give the same answer, without a distinguishable delay, whether the account is unknown, not a service account, disabled or without an active code, or the code is wrong.
- **FR-032**: Pairing MUST NOT trigger the instance-wide address blocking that would lock out a site. It MUST instead have its own limit on failed tries per source address, set so that a floor of 50 devices with occasional typing errors can still pair, and reaching it MUST NOT affect sign-in or other use from that address.
- **FR-033**: Managers MUST be notified when a code is used up by wrong tries, and MUST be able to replace a used-up or expired code in one step.

**Delivery and rotation**

- **FR-034**: An account MUST have at most one delivery URL. Managers and admins MUST be able to set, change, remove and test it.
- **FR-035**: A token MUST carry delivery permission only if a manager or admin granted it explicitly for that token. It MUST be off by default and unavailable for devices as part of pairing. The choice MUST explain that its holder can receive all of the account's tokens.
- **FR-036**: Integrations MUST be able to read their account's name, display name, description and their own token's details with any service token. Setting the delivery URL, sending a test delivery and reading the delivery log MUST require delivery permission. Integrations MUST NOT be able to see other tokens or managers.
- **FR-037**: Every change of delivery URL MUST notify all managers, naming who or which token made it and the new destination.
- **FR-038**: Deliveries to internal network addresses MUST be possible only to destinations (host and port) that an instance admin approved. Addresses of the server itself, link-local addresses and cloud metadata addresses MUST always be refused, even if approved by name.
- **FR-039**: Delivery MUST use an encrypted connection with a valid certificate, unless an instance admin explicitly approved that destination for unencrypted delivery after a warning.
- **FR-040**: Destination rules MUST be checked on saving, on every attempt including tests and retries, against the address actually contacted, and on every redirect. At most 3 redirects MUST be followed, and a secret MUST only be sent to a destination that would itself be accepted as a delivery URL.
- **FR-041**: While a delivery URL is set, the system MUST rotate each token every 30 days and deliver the token identifier, new secret and expiry. Carried-over app passwords MUST be excluded, because the devices using them are not managed by the receiver.
- **FR-042**: Before a delivery URL is saved, the page MUST state which tokens will be rotated, so that a manager notices integrations that do not receive their token from this receiver.
- **FR-043**: Any success answer MUST count as delivered. An attempt MUST time out after 10 seconds. Failures MUST be retried with increasing intervals for 24 hours, and then managers MUST be notified and offered a manual retry.
- **FR-044**: The old secret MUST keep working until delivery is confirmed or the new secret is first used, and never beyond the token's expiry. If delivery is given up, an unused new secret MUST be discarded.
- **FR-045**: A secret awaiting delivery MUST be stored encrypted and removed as soon as it is delivered or discarded.
- **FR-046**: Test deliveries MUST contain sample data only and be limited in frequency per account.
- **FR-047**: Every attempt MUST be logged with time, destination, result, duration and at most the first 4 KB of the response. Any token secret or credentials in the logged address or response MUST be removed. Responses MUST be displayed as plain text only, and entries MUST be deleted after 30 days.
- **FR-048**: Instance admins MUST be able to turn delivery off for the whole instance, which MUST stop rotation and pending deliveries without breaking the secrets in use.

**Scan to me**

- **FR-049**: Managers MUST be able to turn Scan to me on per account (default off) and choose recipients: everyone on the instance (default) or selected groups. Service accounts and disabled users MUST never be recipients.
- **FR-050**: Scan to me MUST require a token whose scope includes reading and writing files, on an enabled account with the option on. These conditions and the recipient rule MUST be checked on every request.
- **FR-051**: A device MUST be able to deliver a file to a recipient's Scans folder. The file MUST belong to the recipient and count towards their quota. File names MUST NOT be able to change the target folder, existing files MUST never be overwritten, and the normal upload rules of the instance MUST apply.
- **FR-052**: A device MUST be able to list, preview and download only scans that the same token delivered to the same person in the current visit, at most the 5 most recent. A visit MUST begin with the first delivery after a person is entered and end 15 minutes after its last delivery or when the device ends it.
- **FR-053**: No request by a service token MUST reveal any other content of the recipient's files through Scan to me, including file names, counts, folder location or whether a file exists.
- **FR-054**: People MUST be able to choose their Scans folder in Files settings from folders they own (not folders received from others). If the chosen folder is shared with others, the page MUST say that they will see the scans. The default `/Scans` MUST be created on first delivery.
- **FR-055**: Devices MUST be able to identify a person by username or badge number. Unknown, ambiguous and not-allowed persons MUST give the same answer, and failed lookups MUST be limited per token to prevent guessing.
- **FR-056**: After a successful delivery the device MUST receive the recipient's display name, and no other profile data, so that a mistyped name is noticed.
- **FR-057**: The *Badge number* profile field MUST be unique on the instance and editable only by those who may edit accounts as administrators. The person MUST be able to see and remove their own. It MUST always be private, and MUST NOT be searchable or shown to other users.
- **FR-058**: Each delivery MUST appear in the recipient's Activity, naming the service account and file.

**Lifecycle and conversion**

- **FR-059**: Managers and admins MUST be able to disable and re-enable an account. An account disabled by an instance admin MUST only be re-enabled by an instance admin. Disabling MUST stop every credential, pairing, rotation, delivery and scan from the next request, and cancel active pairing codes.
- **FR-060**: Deleting a service account MUST remove its tokens, pairing codes, manager assignments, delivery settings, pending secrets and delivery log. Its files MUST follow the normal account-deletion rules.
- **FR-061**: Instance admins MUST be able to convert an existing local account in the Accounts list or on the command line, naming at least one individual manager. Files, shares, ordinary group memberships and app passwords MUST be kept.
- **FR-062**: Conversion MUST remove the password and any stored copy of it, end all sessions, and remove passkeys, second factors, remembered logins and third-party app authorisations.
- **FR-063**: Conversion MUST give each carried-over app password an expiry of conversion time plus the maximum token lifetime, or keep an earlier one. Carried-over app passwords MUST be listed, renewable and revocable like other tokens.
- **FR-064**: Conversion MUST be refused for accounts with administration rights of any kind, accounts from external directories, the admin's own account and accounts that are already service accounts. It MUST require confirmation that managers will gain access to all of the account's files, and it MUST either complete fully or change nothing.

**Policies, records and notifications**

- **FR-065**: Administration settings MUST offer: enable service accounts (default on), maximum token lifetime (default 90 days, 7 to 365), who can be a manager (everyone by default, or selected groups), delivery (default on) and approved delivery destinations (empty by default). Service-account admins MUST be able to see these policies but not change them.
- **FR-066**: Turning the feature off or disabling its app MUST reject all service tokens and MUST NOT turn service accounts back into accounts that can sign in.
- **FR-067**: Lowering the maximum token lifetime MUST shorten existing expiries to at most now plus the new maximum, after a warning that shows how many tokens are affected. Narrowing who can be a manager MUST remove access from managers who no longer qualify, applying FR-012.
- **FR-068**: Activity for the account and its managers MUST record: token issued, renewed, revoked and rotated; device paired; pairing code used up; group added or removed; delivery URL changed; delivery failed for 24 hours; Scan to me settings changed; account disabled and enabled.
- **FR-069**: The audit log MUST record who did what, when and from where for: account created, deleted, converted, disabled and enabled; managers changed; groups changed; token issued, renewed, rotated, revoked and its delivery permission changed; pairing success and failure; delivery URL and approved destinations changed; policies changed; Scan to me settings, deliveries and downloads; badge number changes.
- **FR-070**: Activity, notifications, emails, audit and server logs MUST NOT contain token secrets or pairing codes. Audit entries for failed badge lookups MUST NOT contain the number entered.
- **FR-071**: Instance admins MUST be able to see the counts needed for the product metrics: service accounts (new and converted), tokens (paired, issued, carried over, automatically rotated), time from pairing code to first device, delivery success rate, and scan deliveries and reprints. The counts MUST NOT identify people and MUST NOT be sent outside the instance by this feature.
- **FR-072**: Everything offered on the pages for accounts, groups, tokens, pairing and delivery MUST also be available to authorised API clients under the same rules. Administrator, installer and integrator documentation MUST accompany the release.

### Key Entities

- **Service account**: A non-personal account with name, display name, description, state (enabled, disabled and by whom), origin (new or converted), default scope for paired devices and Scan to me settings. Has managers, tokens, at most one active pairing code and at most one delivery URL.
- **Manager assignment**: Links a user or group to one service account.
- **Service token**: A credential of one service account. Has a name, scope, lifetime, expiry, creator, last use, origin (issued, paired, carried over), optional device name, delivery permission and last rotation time. May briefly have two valid secrets during delivery.
- **Pairing code**: A short-lived code of one service account. Has an expiry, scope, device limit, devices paired, wrong tries, creator and state (active, completed, used up, expired, cancelled).
- **Delivery setting**: The destination for an account's rotated tokens, who set it and when.
- **Approved destination**: An internal or unencrypted host and port that an instance admin allows for delivery.
- **Delivery attempt**: The log entry of one attempt, with destination, result, duration and response excerpt.
- **Scan visit**: A short period in which one device delivers scans to one person. It defines which scans the device may show again.
- **Scans folder preference**: The folder a person chose for scans.
- **Badge number**: A private, unique, administrator-assigned identifier in a person's profile.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can create a service account and name its manager in under 2 minutes, and a manager can issue a first token in under 1 minute.
- **SC-002**: An installer with a setup sheet can connect a device in under 1 minute, with at least 95% of devices paired on the first visit.
- **SC-003**: 50 devices at one site can be paired with one code within 10 minutes, including up to 4 mistyped codes, without any of them being blocked.
- **SC-004**: 100% of credentials that can act as a service account are visible on its page and have an expiry within the instance maximum.
- **SC-005**: No token stays usable longer than the maximum token lifetime without a recorded renewal by a person, including tokens that rotate automatically.
- **SC-006**: After revoking a token or disabling an account, 100% of requests that start afterwards with the affected credentials are rejected.
- **SC-007**: In access tests, no manager reaches a group's content that they could not reach themselves by adding the service account to a group, and no service account gains administration rights.
- **SC-008**: In access tests, a device or a stolen device token obtains zero files, names or previews of a person's content other than scans it delivered itself in the current visit.
- **SC-009**: No delivery reaches an internal destination that an instance admin did not approve, including through redirects or changed addresses.
- **SC-010**: At least 99% of scheduled rotations with an available receiver are delivered within 2 hours, and a receiver outage of up to 24 hours causes no interruption for devices whose tokens have not expired.
- **SC-011**: 95% of scans of up to 20 MB are visible in the recipient's Scans folder and on the device within 10 seconds after upload completes.
- **SC-012**: Devices using a converted account experience no interruption at conversion.
- **SC-013**: Managers complete at least 90% of day-to-day tasks (tokens, devices, access to their team's groups) without a ticket to IT during the beta.
- **SC-014**: Within two quarters after release, support tickets about broken integrations caused by shared accounts fall by 50% from 38 per quarter on instances that use the feature.

## Assumptions

### Decisions that change the PRD

These replace a PRD statement because it conflicts with a goal of the PRD or would give someone access they should not have. They should be confirmed with the PRD's author, but planning can proceed on them.

| # | PRD statement | Decision here | Reason |
|---|---|---|---|
| D1 | FR-8, FR-13, §8.3: rotation starts a new lifetime | Rotation replaces the secret and keeps the expiry. Only a person's renewal extends it (FR-022). | With 30-day rotation and 90-day lifetime, a token would never reach its expiry and nobody would ever look at it. That contradicts G4, §11 and Stadtwerke Lindau's quarterly review. It would also let a stolen token extend itself forever. The cost is one renewal click per token per lifetime. |
| D2 | FR-4: managers can add the account to any group that can be shared with | Only groups the manager belongs to or administers, never groups with administration rights (FR-008, FR-015). | A manager controls the account's tokens. Adding it to any group would let an ordinary user read that group's files, or become an administrator. The PRD's own example, a team lead adding their team's group, still works. |
| D3 | FR-12, §8.5: any token can set the delivery URL and read the log | Needs delivery permission granted per token by a manager (FR-035, FR-036). | Delivery sends all of the account's tokens to that address. One stolen copier token could otherwise collect the credentials of every device, and keep doing so after it is revoked. |
| D4 | §8.3: any internal address is allowed, redirects are followed, responses are shown | Internal and unencrypted destinations need admin approval, redirects follow the same rules, and responses are cleaned (FR-038 to FR-040, FR-047). | Managers are ordinary users. They could otherwise make the server contact internal systems and read the answers. Rheinfeld's `http://` hub works after one approval. |
| D5 | FR-17: list the 5 newest files in the Scans folder and download files from it | Only scans delivered by the same token in the current visit (FR-052, FR-053). | A username or badge number identifies a person but does not prove who they are. Anyone at a copier could read a colleague's referral letters, and the chosen folder may hold unrelated documents. Checking arrival and reprinting a bad printout still work. |
| D6 | FR-19: the person can edit their badge number | Assigned by administrators and unique. The person can view and remove it (FR-057). | Someone could enter a colleague's number and receive their scans. |
| D7 | §11: converted app passwords are kept as they are | They are kept, with an expiry (FR-063). | Permanent credentials would contradict G3 and G4. |
| D8 | §8.2: the per-code limit replaces all protection by address | The per-code limit stays, plus a separate limit that affects only pairing (FR-032). | The per-code limit alone lets one source try codes across all accounts and use up their codes. The separate limit does not block a site. |
| D9 | §11 offers conversion in the Accounts list without saying who may do it, and makes the settings section delegable | Conversion and policy changes are for instance admins only (FR-003, FR-061, FR-065). | Converting a person's account hands all of their files to the named manager. |

### Other decisions

- **PRD open question 1**: the *Service* badge shows in both the Accounts list and sharing search, so that people know they are sharing with a non-personal account.
- **PRD open question 2**: per-device icons are out of scope for 36.
- **PRD open question 3**: *Print again* from the Files app is out of scope for 36.
- **PRD open question 4**: the default folder is `/Scans` in every language, so that devices, documentation and support refer to one name. People can choose another folder.
- **History at the device**: showing scans from earlier visits would need proof of identity, such as a PIN. It is a possible follow-up. Earlier scans are always available in Files.
- **15-minute visit**: chosen to cover scanning a stack and one reprint. Someone using the same device within that time could see the visit if the device does not end it, so the integrator documentation must tell devices to end the visit when the person leaves or a new person is entered.
- **Managers can read what the account can reach**: this follows from issuing tokens. The *Service* badge and description tell people this before they share a folder.
- **Service-account admins** can name themselves as managers. This is accepted as part of the delegated role, and it is audited.
- **Pairing guesses**: a 6-digit code with 5 tries leaves at most a 5 in 1,000,000 chance per code. This is acceptable with the limits in FR-030 to FR-033.
- **OAuth2**: integrations that use OAuth2 continue with ordinary accounts. Service accounts cannot authorise OAuth2 apps, because that needs interactive sign-in.
- **Federation, a client-credentials flow, changes to token scopes, printing itself, and converting back to a personal account** are out of scope, as in the PRD.

### Dependencies and constraints

- Token scopes, app-password rotation, delegated administration, sharing rules, notifications, Activity and the audit log are reused as they exist. This feature adds no new token scopes, and delivery permission is a property of a service token, not a scope.
- The token-scope picker currently has no read-only option for files. A "read everything" backup account therefore depends on read-only shares for write protection, and the administrator documentation must say so.
- The existing rotation needs the current secret, which the server does not keep. Automatic rotation without it, and a period in which two secrets work, therefore need changes to core token handling. Planning must settle this first, without storing the secrets in use.
- Expired tokens are kept for 7 days by default today, which matches the renewal window in FR-021. Instances that shorten this retention shorten the window too.
- Reading and previewing files with service tokens and Scan to me is not supported on instances that use per-user encryption keys, because these need the person's password. The feature must say so clearly there instead of failing silently.
- Rotation, reminders and retries need the instance's regular background jobs to run.
- PRD sections 8 to 10 (system design, API paths, data model) are input for planning, except where the decisions above change them. The PRD's API list has no operations for deleting, disabling, converting, changing managers, removing a delivery URL, approving destinations or ending a visit, and planning must add them.
- The project constitution is still an unfilled template, so only the repository's contributor guidelines were applied.
- The beta milestones suggest the delivery order: User Stories 1 to 3 by 14 January 2027, and User Stories 5 and 6 by 4 February 2027. User Stories 4 and 7 have no date in the PRD. They are assumed to be due by feature freeze on 18 February 2027, and preferably in the first beta for Corvin Logistics.
