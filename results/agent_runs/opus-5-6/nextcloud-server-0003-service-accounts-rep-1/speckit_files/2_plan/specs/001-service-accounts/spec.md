# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Service Accounts, Draft v0.5 (8 December 2026), target release Nextcloud 36. A non-personal account type owned by named managers, with no password, that works only through expiring service tokens; devices connect with a pairing code; tokens can be rotated automatically and delivered to an integration; shared copiers can deliver scans to the person standing at them ('Scan to me')."

References such as "PRD FR-8" point to the numbering in that document. Where this specification deliberately differs from the PRD, the difference is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

**Roles used in this document**

| Role | Meaning |
|---|---|
| Instance admin | Member of the instance's `admin` group |
| Service-account admin | Member of a group to which an instance admin delegated the *Service accounts* administration section |
| Manager | A person named, directly or through a group, as manager of a specific service account; an ordinary user |
| Integration / device | Whatever holds a service token |
| Recipient | A person who receives scans through Scan to me |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account owned by a team (Priority: P1)

Ines, a service-account admin, creates `warehouse-scanners` with a display name, a description and Tomasz, the warehouse team lead, as manager. Everyone administering accounts can see that it is not a person and who looks after it, and nobody can sign in with it.

**Why this priority**: Every other capability depends on the account type, its ownership and the guarantee that it has no password.

**Independent Test**: Create an account, check the badge, the manager's notification and page, and confirm that every interactive sign-in path refuses it.

**Acceptance Scenarios**:

1. **Given** Ines is a service-account admin, **When** she creates an account with a name, display name, description and Tomasz as manager, **Then** it appears in the Accounts list with a *Service* badge, can be found with the service-account filter, and Tomasz is notified that he manages it.
2. **Given** the creation form, **When** no individual person is named as manager, **Then** creation is refused with an explanation, even if a group is named.
3. **Given** a service account, **When** anyone tries the login page, a client login flow, single sign-on or a password reset with it, **Then** the attempt is refused and no session or credential results.
4. **Given** a service account, **When** an admin tries to set a password on it by any administration path, **Then** this is refused.
5. **Given** a user who does not manage the account and is not an admin, **When** they try to view or change its management data, **Then** they are refused without learning anything about it beyond what sharing search shows.
6. **Given** any user, **When** they search in the sharing dialog, **Then** they find the account by display name, see its description and *Service* badge, and can share with it, subject to the instance's existing sharing-search restrictions.

---

### User Story 2 - Issue, see and cut credentials in one place (Priority: P1)

Tomasz issues a token for a CI export job, limits what it can reach, copies it once, and later sees where and when it was last used. When something looks wrong he revokes the token or disables the account.

**Why this priority**: Tokens are the account's only credentials. With Story 1 this replaces shared passwords and is a usable first release.

**Independent Test**: Issue a scoped token, use it to transfer a file, check the list, revoke it, and confirm the next request fails.

**Acceptance Scenarios**:

1. **Given** Tomasz manages the account, **When** he creates a token with a name, scope and expiry within the instance maximum and confirms his identity, **Then** the token is shown exactly once and appears in the list with name, scope, creator, creation time, expiry, last use and last address.
2. **Given** a token limited to certain data, **When** it is used for anything else, **Then** the request is refused.
3. **Given** a requested expiry beyond the maximum lifetime, **When** the token is submitted, **Then** it is refused with the permitted maximum stated.
4. **Given** a working token, **When** a manager or admin revokes it, **Then** the next request made with it is refused.
5. **Given** an account with several tokens and an open pairing code, **When** a manager or admin disables the account, **Then** all tokens and the code stop working at once.
6. **Given** a valid service token, **When** its holder tries to obtain a browser session, create another credential or manage any service account, **Then** the attempt is refused.

---

### User Story 3 - Give the account access without a ticket (Priority: P1)

Tomasz adds the scanners' account to `Warehouse Hall 3`, a group he belongs to, so that every folder shared with that group reaches the scanners.

**Why this priority**: Without access to data the account does nothing. Self-service access is the main request from Corvin Logistics.

**Independent Test**: As a manager, add the account to one of your groups and read a folder shared with it; then try a group you do not belong to and the admin group.

**Acceptance Scenarios**:

1. **Given** Tomasz belongs to `Warehouse Hall 3`, **When** he adds the account to it, **Then** the account reaches the folders shared with that group, and the change is recorded in Activity and the audit log.
2. **Given** a group Tomasz does not belong to, **When** he tries to add the account, by the picker or by calling the operation directly, **Then** it is refused and he is told to ask an admin.
3. **Given** the admin group or a group holding delegated administration rights, **When** anyone tries to add a service account, **Then** it is refused.
4. **Given** the account's page, **When** a manager opens **Access**, **Then** they see both the items shared directly with the account and its groups.
5. **Given** a group the account is in, **When** a manager removes it, **Then** access through that group ends.
6. **Given** a backup account needing groups outside its manager's own, **When** an instance admin adds them from the Accounts list, **Then** the account gains that access and the manager sees the groups on its page.

---

### User Story 4 - Connect a device with a short code (Priority: P1)

Tomasz creates a pairing code and prints it on a setup sheet. Days later an installer types the server address, account name and code on the device, and it is connected with its own named token.

**Why this priority**: Pairing is part of the January design-partner beta and replaces one shared password on 140 copiers with one credential per device.

**Independent Test**: Create a code for two devices, pair both, see two named tokens, and confirm a third attempt, a wrong code and an expired code are refused.

**Acceptance Scenarios**:

1. **Given** an active code, **When** a device submits the account name, code and its device name, **Then** it receives its own token, which appears in the list under the device name, and managers can see the pairing in Activity.
2. **Given** a code for 10 devices, **When** 20 devices use it at the same moment, **Then** exactly 10 are paired.
3. **Given** an active code, **When** 5 wrong codes are submitted, including simultaneously, **Then** the code is used up, no later attempt succeeds, and managers are notified.
4. **Given** an unknown account, a wrong, expired or used-up code, or a disabled account, **When** a device tries to pair, **Then** the reply is the same in every case and does not reveal which applied.
5. **Given** several installers behind one public address, **When** one mistypes a code, **Then** the others can still pair and people at the site can still sign in.
6. **Given** a used-up or expired code, **When** a manager chooses to replace it, **Then** one action creates a new code with the same settings.

---

### User Story 5 - Keep credentials from living forever (Priority: P2)

A week before a token expires, its managers are asked to renew it. They see what it can reach and when it was last used, and renew or revoke it. Stadtwerke Lindau can show that somebody looked at every integration at least once a quarter.

**Why this priority**: Expiry with human review is what makes the account safer than today's app passwords, but it can follow the first tokens by weeks.

**Independent Test**: Issue a token with a short lifetime, observe the reminder, renew it, let another expire, and confirm rotation alone does not postpone expiry.

**Acceptance Scenarios**:

1. **Given** a token 7 days from expiry, **When** the reminder is due, **Then** managers receive one notification and one email naming the token, account and date.
2. **Given** the reminder, **When** a manager chooses *Renew*, **Then** they see the token's scope, last use and the account's groups, and confirming sets the expiry to now plus the token's lifetime.
3. **Given** a token that was not renewed, **When** it expires, **Then** it stops working but stays listed as expired and can still be renewed for 30 days without touching the device.
4. **Given** a token that is rotated by its integration or by the server, **When** nobody renews it, **Then** it still expires on its original date.
5. **Given** 140 device tokens nearing expiry, **When** a manager selects them and renews them together, **Then** one confirmation covers them all and each renewal is recorded.

---

### User Story 6 - Scan to me (Priority: P2)

Dr. Aydin taps *Scan to me* on the ward copier, enters her username or badge number and scans. The letter arrives in her own Scans folder, the copier shows the scans she just made, and she can print one again.

**Why this priority**: This is the most requested Files idea, and depends on accounts, tokens and pairing.

**Independent Test**: Turn on Scan to me, upload a file for a person from a paired device, check their folder and Activity, list and reprint it during the same visit, and confirm nothing else of theirs can be read.

**Acceptance Scenarios**:

1. **Given** Scan to me is on and Dr. Aydin is an allowed recipient, **When** a copier uploads a file for her, **Then** it lands in her Scans folder, and her Activity says which service account scanned it.
2. **Given** she has just scanned, **When** the copier asks for her recent scans, **Then** it receives up to 5 of the scans made in this visit, newest first, with thumbnails, and can fetch one of them to print again.
3. **Given** other documents in the same folder, **When** the device lists or fetches files, **Then** those documents are neither listed nor retrievable.
4. **Given** Dr. Aydin's visit has ended, **When** someone enters her username or badge number, alone or together with a new scan, **Then** they see none of her earlier scans.
5. **Given** the account is restricted to selected groups, or the person has opted out or is disabled, **When** a device uploads for that person, **Then** it is refused with a neutral "cannot receive scans here" reply that is identical for an unknown person.
6. **Given** she chose `/Documents/Referrals` as her Scans folder, **When** a file with an existing name arrives, **Then** it is stored there under a distinct name and nothing is overwritten.
7. **Given** two people, **When** a badge number already belongs to one of them, **Then** it cannot be assigned to the other.

---

### User Story 7 - Rotate tokens and deliver them to a hub (Priority: P2)

Rheinfeld's integrator registers the scanner hub as delivery address. A manager confirms it. From then on, tokens get a new secret every 30 days and the hub receives it without a technician visiting any copier.

**Why this priority**: This removes the cost of changing credentials at scale, but only matters once devices are paired.

**Independent Test**: Approve a test receiver, set it as delivery URL, trigger a rotation, confirm receipt, then take the receiver down and confirm the old token keeps working.

**Acceptance Scenarios**:

1. **Given** an instance admin approved `http://scanhub.rk.lan:8080` as a destination, **When** a manager sets a delivery URL on it, **Then** it is accepted, and the manager sees which tokens will be rotated and can exclude some.
2. **Given** an internal destination that is not approved, **When** a manager or integration submits it, **Then** it is refused and nothing is sent.
3. **Given** an integration submits a delivery URL with its own token, **When** no manager has confirmed it, **Then** the previous URL (if any) stays in effect, nothing is sent to the new one, and managers are asked to confirm.
4. **Given** a token last rotated 30 days ago, **When** rotation runs and the hub answers with success, **Then** the new token works, the old one stops working, and the expiry date is unchanged.
5. **Given** the hub is down, **When** delivery fails, **Then** it is retried for 24 hours while the old token keeps working; after that managers are notified and the old token still works until its expiry.
6. **Given** the receiver answers with a redirect, **When** a delivery is made, **Then** the redirect is not followed, no token goes to the redirect target, and the attempt is logged as failed.
7. **Given** delivery attempts, **When** a manager opens the delivery log, **Then** they see time, URL, status, duration and the start of the answer, with any token value removed.
8. **Given** a manager chooses *Send test delivery*, **When** it is sent, **Then** it contains a sample value and never a working token, and the result is shown.

---

### User Story 8 - Convert an existing shared account (Priority: P2)

An instance admin turns `scanner@` into a service account. Devices using app passwords keep working while the team moves them to paired tokens, but the shared password is gone and the old credentials now have an end date.

**Why this priority**: Most customers already have such accounts, so adoption depends on conversion.

**Independent Test**: Convert an account with files, shares, an app password and an open browser session; confirm data and app password survive while the password and session do not.

**Acceptance Scenarios**:

1. **Given** `scanner@` with files, shares, groups and app passwords, **When** an instance admin converts it and names a manager, **Then** files, shares, groups and app passwords are kept, the password is removed, and open browser sessions end.
2. **Given** a converted account, **When** a manager opens its token list, **Then** existing app passwords are listed, marked as carried over, with an expiry no later than the maximum lifetime from conversion, and can be renewed or revoked like other tokens.
3. **Given** the conversion dialog, **When** the admin reviews it, **Then** it warns that devices using the password itself, rather than an app password, will stop working, and lists the credentials that will be kept and ended.
4. **Given** an account that is an admin, holds delegated administration rights, belongs to an external user directory, is the acting admin's own, or manages other service accounts, **When** conversion is attempted, **Then** it is refused with the reason and nothing changes.
5. **Given** a service-account admin or manager who is not an instance admin, **When** they try to convert any account, **Then** it is refused.
6. **Given** command-line access to the server, **When** the operator converts an account naming a manager, **Then** the same rules and results apply.

---

### User Story 9 - Govern the feature (Priority: P3)

An instance admin decides whether service accounts are available, how long tokens may live, who can be a manager and where tokens may be delivered, and can trace every security-relevant event.

**Why this priority**: Safe defaults make the feature usable before the policies are tuned.

**Independent Test**: Change each policy, confirm its effect on existing and new accounts, and check the audit log after a full account lifecycle.

**Acceptance Scenarios**:

1. **Given** the settings section, **When** an instance admin lowers the maximum token lifetime, **Then** new and renewed tokens follow it, and existing tokens with more time left are shortened to it.
2. **Given** delivery is turned off, **When** rotation is due, **Then** nothing is rotated or sent and existing tokens keep working.
3. **Given** a manager's account is deleted and nobody else manages a service account, **When** the deletion completes, **Then** instance admins and service-account admins are notified and the account is shown as having no manager.
4. **Given** the feature is turned off, **When** a service token or pairing code is used, **Then** it is refused, and service accounts still cannot sign in interactively.
5. **Given** any audited event in this specification, **When** it occurs, **Then** the audit log records who did it, to which account and when, without token values or pairing codes.

---

### Edge Cases

- **Name already in use**: creation is refused, following the instance's normal account-name rules.
- **A service account later gains privilege**: if one of its groups is given administration rights, the account does not gain them, and admins see a warning on the account.
- **Manager loses a group**: the service account keeps the membership it already has; the renewal view lists its groups so this is reviewed.
- **Manager is disabled or no longer an eligible manager**: they can no longer act as manager while that is the case. Accounts left without an active manager are treated like accounts with no manager.
- **Manager group becomes empty or is deleted**: handled like the removal of the last manager.
- **Second pairing code**: creating a new code replaces the account's active one, after a warning.
- **Code partly used, then used up**: devices already paired keep their tokens.
- **Pairing reply lost on the way**: the device is counted as paired; the manager sees an unused token, can revoke it and create a new code.
- **Two devices with the same name**: both are paired and told apart by creation time and last use.
- **Token revoked, or account disabled, during a pending delivery**: both the old and new secret stop working and no further delivery is attempted.
- **Hub received a token but its answer was lost**: the old and new secrets both work, and retries send the same new secret. First use of the new secret also counts as delivery.
- **Integration rotates its own token during a pending delivery**: the pending delivery is cancelled and only the integration's newest secret works.
- **Delivery URL changed during a pending delivery**: no further attempts go to the former URL.
- **Rotation of an expired token**: not performed; rotation never revives a token.
- **Maximum lifetime shorter than two weeks**: the reminder is sent halfway through the token's lifetime instead of 7 days before expiry.
- **Recipient's Scans folder is missing or not writable**: the scan goes to the default folder, which is created if necessary, and the recipient is told.
- **Recipient has no space left, or the file exceeds the instance's upload limit**: the device gets a clear failure and no partial file is left.
- **File name supplied by a device contains path parts or forbidden characters**: it can never place a file outside the Scans folder.
- **Recipient moves or deletes a scan during the visit**: it disappears from the copier's list and can no longer be fetched.
- **Recipient is a service account**: refused like any person who cannot receive scans.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts and ownership**

- **FR-001**: Instance admins and service-account admins MUST be able to create a service account with an account name, display name, description and managers. Managers can be people and groups, with at least one individual person.
- **FR-002**: Instance admins and service-account admins MUST be able to list all service accounts and change their managers. Existing and new managers MUST be notified of manager changes.
- **FR-003**: Only instance admins MUST be able to delete a service account.
- **FR-004**: Managers MUST be able to view and manage only the accounts they manage. Every permission in this specification MUST be enforced by the server before the operation, regardless of what the interface offers.
- **FR-005**: A service account MUST NOT have a password, and no administration path may set one.
- **FR-006**: Every interactive sign-in path MUST refuse service accounts, including the login page, client login flows, single sign-on, one-time logins, authorisation of third-party clients and password reset. Public replies MUST NOT reveal that an account is a service account.
- **FR-007**: A service token MUST NOT be usable to obtain a browser session, create further credentials outside self-rotation, or perform any management operation other than those in FR-047.
- **FR-008**: Service accounts MUST NOT hold administration rights of any kind, including delegated administration and group administration, MUST NOT be managers, and MUST NOT receive scans.
- **FR-009**: Service accounts MUST show a *Service* badge in the Accounts list and in sharing search results. The Accounts list MUST offer a filter for them, and sharing search MUST show their display name and description.
- **FR-010**: The form MUST tell the author that the description is visible to other users.

**Access**

- **FR-011**: Managers MUST see the items shared directly with the account and the groups it belongs to.
- **FR-012**: Managers MUST be able to add the account to a group only if they belong to that group themselves and the instance allows sharing with it. Service-account admins acting on an account are subject to the same limit.
- **FR-013**: Instance admins MUST be able to add a service account to any group except those excluded by FR-014, including from the Accounts list.
- **FR-014**: Nobody MUST be able to add a service account to the admin group or to a group holding delegated administration rights.
- **FR-015**: Managers and instance admins MUST be able to remove the account from any of its groups.

**Tokens**

- **FR-016**: Managers and instance admins MUST be able to issue tokens with a name, a scope chosen with the existing token-scope picker (default *Everything this account can reach*) and an expiry. Every token MUST have an expiry within the maximum token lifetime.
- **FR-017**: A token's value MUST be shown only once, at creation, and MUST NOT be retrievable, logged or included in notifications, Activity or audit entries afterwards.
- **FR-018**: The account page MUST list every credential that can act as the account with name, scope, creator, creation time, expiry, last use, last address, and device name where applicable.
- **FR-019**: Managers and instance admins MUST be able to renew a token, setting its expiry to now plus its lifetime, capped at the current maximum. Several tokens MUST be renewable in one confirmed action.
- **FR-020**: The renewal view MUST show the token's scope and last use and the account's current groups.
- **FR-021**: Managers and instance admins MUST be able to revoke a token. Revocation MUST take effect for the next request.
- **FR-022**: Expired tokens MUST be refused, and MUST remain listed and renewable for 30 days, after which they are removed.
- **FR-023**: An integration MUST be able to rotate its own valid token through the server's existing rotation operation. The old value MUST stop working, and name and scope MUST be kept.
- **FR-024**: Rotation, by an integration or by the server, MUST NOT change a token's expiry. Only renewal by a manager or instance admin extends it.
- **FR-025**: Issuing tokens, creating pairing codes, setting or confirming a delivery URL, changing managers and converting accounts MUST require a recent confirmation of the acting person's identity, as other sensitive actions on the instance do.

**Pairing**

- **FR-026**: Managers and instance admins MUST be able to create a 6-digit, unpredictable pairing code, valid for 7 days, for 1 to 50 devices (default 1), with a printable setup sheet.
- **FR-027**: An account MUST have at most one active pairing code. A used-up or expired code MUST be replaceable in one action.
- **FR-028**: Managers MUST be able to set the scope given to paired devices for an account. It is shown when a code is created and defaults to *Everything this account can reach*.
- **FR-029**: A device presenting the account name, a valid code and a device name MUST receive its own token, with that scope and the maximum lifetime, together with the token's identifier and expiry.
- **FR-030**: A code MUST stop working after 5 wrong tries or once its number of devices is reached. Both limits MUST hold exactly under simultaneous requests, and successful pairings MUST NOT reset the count of wrong tries.
- **FR-031**: Failed pairing replies MUST be indistinguishable for unknown accounts, wrong, expired or used-up codes, and disabled accounts.
- **FR-032**: In addition to the per-code limit, pairing MUST limit wrong tries per source address across all accounts: after 20 wrong tries within an hour, further pairing from that address is refused for the rest of the hour. This limit MUST NOT affect sign-in or other use of the instance from that address, and successful pairings MUST NOT count towards it.
- **FR-033**: Pairing codes MUST be stored so that they cannot be recovered from a copy of the stored data alone.

**Delivery and rotation**

- **FR-034**: An account MUST have at most one effective delivery URL. Managers and instance admins MUST be able to set, change and remove it.
- **FR-035**: An integration MUST be able to propose a delivery URL with its own token. A proposal MUST NOT take effect, and nothing MUST be sent to it, until a manager or instance admin confirms it.
- **FR-036**: Delivery to an address on an internal network, or over an unencrypted connection, MUST only be possible to destinations (scheme, host and port) an instance admin approved. Other destinations MUST be public and use a verified encrypted connection.
- **FR-037**: The server's own loopback addresses and link-local addresses MUST never be accepted as destinations. Destination rules MUST be checked against the address actually contacted on every attempt, not only when the URL is saved. URLs containing sign-in credentials MUST be refused.
- **FR-038**: Deliveries MUST NOT follow redirects.
- **FR-039**: While an account has an effective delivery URL, the server MUST rotate its tokens every 30 days and deliver each new value with the token's identifier and expiry. Managers MUST see which tokens this affects before enabling it and MUST be able to exclude individual tokens.
- **FR-040**: The old value MUST keep working until delivery succeeds or the new value is first used, but never beyond the token's expiry, revocation or the account being disabled.
- **FR-041**: Any success reply (2xx) MUST count as delivered. Failures, including no reply within 10 seconds, MUST be retried with increasing intervals for 24 hours. After that managers MUST be notified, the undelivered value MUST be discarded, the old value MUST stay valid, and rotation MUST be attempted again after 24 hours.
- **FR-042**: Undelivered token values MUST be stored encrypted and removed once delivered or discarded.
- **FR-043**: Managers and instance admins MUST be able to send a test delivery with a sample value that is not a working credential.
- **FR-044**: Every delivery attempt, including tests, MUST be logged with time, URL, status, duration and the first 4 KB of the reply. Token values MUST be removed from the logged reply, and the reply MUST be displayed as plain text only. Entries MUST be kept for 90 days.
- **FR-045**: Test deliveries and delivery-URL proposals MUST be rate limited per account.
- **FR-046**: Instance admins MUST be able to turn delivery off instance-wide, which stops rotation by the server and pending deliveries without affecting working tokens.
- **FR-047**: An integration MUST be able, with its own token, to read its account's basic details and that token's details, propose a delivery URL, send a test delivery to the effective URL and read the delivery log. It MUST NOT see other credentials, pairing codes, managers or group memberships. The token's scope applies as everywhere else.

**Scan to me**

- **FR-048**: Managers MUST be able to turn Scan to me on per account (off by default) and choose who can receive scans: everyone on the instance (default) or selected groups.
- **FR-049**: With Scan to me on, the account's tokens MUST be able to deliver a file into an allowed recipient's Scans folder. Existing files MUST NOT be overwritten, and a file MUST NOT be placed outside that folder.
- **FR-050**: The first scan for a recipient on a device starts a *visit*, bound to that token and recipient. It ends when the device ends it or 10 minutes after its latest scan.
- **FR-051**: During a visit, the device MUST be able to list up to 5 of the scans made in that visit, newest first, with name, size, time and thumbnail, and fetch any of them to print again. A device MUST NOT be able to list, preview or fetch any other file of the recipient, including scans from other visits.
- **FR-052**: People MUST be able to choose any writable folder in their own files as their Scans folder. The default is `/Scans`, created on first delivery. If the chosen folder is shared with others, they MUST be told that those people will see the scans.
- **FR-053**: People MUST be able to opt out of receiving scans.
- **FR-054**: Recipients MUST be identifiable by username or by badge number. Replies for unknown, ineligible, opted-out and disabled people MUST be identical, and repeated failed identifications MUST be rate limited per token.
- **FR-055**: Accounts MUST have an optional *Badge number*, unique on the instance and private by default. Only instance admins and others who may already edit that person's account may set it; the person MUST be able to see and remove their own.
- **FR-056**: A delivered scan MUST be attributed to the service account in the recipient's Activity and count towards the recipient's storage limit.

**Lifecycle and conversion**

- **FR-057**: Managers and instance admins MUST be able to disable an account, which immediately stops all its tokens, pairing codes, rotations and deliveries. Managers MUST be able to re-enable it unless an instance admin disabled it.
- **FR-058**: Deleting an account MUST also delete its tokens, pairing codes, delivery settings, delivery log and manager assignments. Its files follow the normal account-deletion rules.
- **FR-059**: When a manager is deleted they MUST be removed as manager. When an account is left without an active manager, instance admins and service-account admins MUST be notified.
- **FR-060**: Only instance admins, and operators at the server's command line, MUST be able to convert an existing account. Conversion MUST name at least one person as manager.
- **FR-061**: Conversion MUST be refused for accounts with administration rights of any kind, accounts from external user directories, the acting admin's own account, and accounts that manage service accounts.
- **FR-062**: Conversion MUST keep files, shares, group memberships and app passwords; remove the password; and end browser sessions, remembered sign-ins, third-party client authorisations and pending password resets.
- **FR-063**: App passwords kept by a conversion MUST appear in the token list, marked as carried over, with an expiry no later than conversion plus the maximum lifetime, and be excluded from server rotation until a manager includes them.
- **FR-064**: Before converting, the admin MUST see what is kept and what ends, including the warning that devices using the password itself will stop working.

**Administration, notifications and audit**

- **FR-065**: Instance admins MUST be able to set: whether service accounts are enabled (default on), the maximum token lifetime (default 90 days, 7–365), who can be a manager (default everyone, or selected groups), whether delivery is on (default on), and approved delivery destinations (default none). Service-account admins can view but not change these policies.
- **FR-066**: Turning service accounts off MUST require confirmation, MUST make all service tokens and pairing codes refused until it is turned on again, and MUST NOT make interactive sign-in possible.
- **FR-067**: Lowering the maximum lifetime MUST shorten existing tokens with more time left to the new maximum counted from the change, after showing the admin how many are affected.
- **FR-068**: Managers MUST be notified, and emailed where they have an address, 7 days before a token expires. They MUST be notified when a pairing code is used up by wrong tries, when a delivery has failed for 24 hours and when a delivery URL awaits confirmation. Reminders due together for one account MUST be combined.
- **FR-069**: Activity for the account and its managers MUST show tokens issued, renewed, revoked and rotated; devices paired; pairing codes used up; groups added and removed; delivery URL proposed, confirmed, changed and removed; deliveries failed for 24 hours; and the account being disabled and enabled.
- **FR-070**: The audit log MUST record accounts created, deleted, converted, disabled and enabled; managers and group memberships changed; tokens issued, renewed, rotated and revoked; pairing successes and failures; delivery URL proposals, confirmations and changes; Scan to me settings changed; badge numbers changed; and policy changes, each with the acting person or token.
- **FR-071**: Product metrics listed in the PRD MUST be derivable as aggregate counts that contain no account names, file names or addresses.

### Key Entities

- **Service account**: a non-personal account with a name, display name, description, enabled state and managers. Otherwise it takes part in shares, groups, storage limits and files like any account.
- **Manager assignment**: links a service account to a person or a group.
- **Service token**: a credential of one service account with a name, scope, creator, lifetime, expiry, last rotation, last use, whether the server rotates it, and optionally a device name and originating pairing code.
- **Pairing code**: a short-lived code of one account with creator, expiry, permitted and paired device counts, wrong-try count and state (active, used up, expired, replaced).
- **Delivery setting**: an account's effective delivery URL and any proposal awaiting confirmation, with who set or proposed it.
- **Approved destination**: an internal or unencrypted destination an instance admin permits.
- **Delivery attempt**: a log entry for one attempt, tied to an account and token.
- **Scan visit**: a short period in which one device token serves one recipient, with the scans delivered in it.
- **Scan preferences**: a person's Scans folder and opt-out.
- **Badge number**: an optional unique identifier on a person's account.
- **Instance policy**: the settings in FR-065.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An administrator can create a service account and name its manager in under 2 minutes.
- **SC-002**: An installer with a setup sheet can connect a device in under 1 minute, and 95% of installers succeed on the first attempt.
- **SC-003**: A manager can give a service account access to a folder shared with their own team in under 1 minute without involving IT.
- **SC-004**: 100% of credentials able to act as a service account are visible on its page and have an expiry date, including on converted accounts.
- **SC-005**: No service token works longer than the instance's maximum lifetime since a person last issued or renewed it, or its account was converted.
- **SC-006**: After a token is revoked or an account disabled, no new request with the affected credentials succeeds more than 5 seconds later.
- **SC-007**: 50 devices pairing at the same moment with a code for 50 devices are all connected, and in no test does a code connect more devices than allowed or accept more than 5 wrong tries.
- **SC-008**: 95% of scans of up to 10 MB are visible in the recipient's folder, and on the device's list, within 5 seconds of the upload finishing.
- **SC-009**: In access tests, a device can never read a recipient's file that it did not deliver in the current visit, and a manager can never give a service account access to a group outside their own.
- **SC-010**: When the receiver is reachable, at least 99% of rotated tokens are delivered at the first attempt. A receiver outage of up to 24 hours interrupts no device.
- **SC-011**: A manager can review and renew 140 device tokens in under 5 minutes.
- **SC-012**: Within two quarters of release, support tickets about integrations broken by a changed password or a departed owner fall by 50% from the Q3 2026 level of 38.

## Assumptions

### Decisions that differ from the PRD

Nobody was available to confirm these. Each should be reviewed by the PRD's author and engineering lead before planning is finalised.

| PRD | Decision here | Reason |
|---|---|---|
| FR-8, FR-13, §8.3: rotation starts a new lifetime | Rotation changes the value but never the expiry; only a person's renewal extends it (FR-024). Combined renewal keeps this practical for many devices (FR-019) | With 30-day rotation and a 90-day lifetime no token would ever expire. That contradicts G4, §11 and Stadtwerke Lindau's quarterly review, and would let a stolen token be kept alive forever |
| FR-4: managers may add any group open to sharing | Managers may add only groups they belong to; admin groups are excluded for everyone (FR-012–014) | Otherwise any manager could read any group's folders, or gain admin rights, through an account whose tokens they hold |
| FR-17: a device lists the 5 most recent files in the person's Scans folder and downloads from it | Only scans delivered in the current visit (FR-050, FR-051) | A username or badge number is not proof of identity. Anyone at a copier, or holding its token, could read another person's documents, and the folder may contain other files |
| FR-19: people edit their own badge number | Set only by those who may administer the person's account; the person can view and remove it (FR-055) | Someone could otherwise claim a colleague's badge number and receive their scans |
| FR-12, §8.5: an integration sets the delivery URL directly | It proposes; a manager confirms (FR-035) | One leaked, narrowly scoped device token could otherwise redirect every token of the account to an attacker |
| §8.3: any local address allowed | Internal and unencrypted destinations need instance-admin approval (FR-036, FR-037) | Ordinary users could otherwise make the server contact, and through the log read, arbitrary internal systems |
| §8.3: follow up to 3 redirects | Redirects are not followed (FR-038) | A redirect could send a working token to an unapproved system. Hubs behind a login gateway need a directly reachable address |
| §11: converted accounts keep app passwords as they are | They are kept but listed and given an expiry (FR-063) | G4 and G5 require every credential to expire and be listed |
| §11: conversion available in the Accounts list | Instance admins and command line only (FR-060) | A delegated admin could otherwise convert a colleague's personal account and take it over |
| §8.2: no protection by source address when pairing | A separate, tolerant limit that affects only pairing (FR-032) | The per-code limit alone does not stop guessing across many accounts. The limit keeps the PRD's goal of not blocking a site for one mistyped code |
| FR-13: rotate every token of the account | Every token by default, with the option to exclude some (FR-039) | A CI job or device not served by the hub would lose access when its token is rotated |

### Defaults chosen where the PRD is silent or open

- The *Service* badge appears in both the Accounts list and sharing search (open question 1).
- Per-device icons (question 2) and *Send to copier* in the Files app (question 3) are out of scope for this release.
- The default Scans folder is `/Scans` in every language (question 4), so devices and guides can refer to one name.
- Service-account admins issue tokens and manage devices only for accounts they also manage. Where the PRD says "admins" for these operations, instance admins are meant.
- *Everyone on the instance* stays the default for Scan to me, as the PRD asks; the personal opt-out is added to balance it.
- A person whose username is mistyped at a device is not protected from receiving the wrong scan. Devices should show the recipient's display name, returned with the upload, so that errors are noticed.
- Numeric limits not given in the PRD (30 days of keeping expired tokens, 90 days of delivery log, the 10-minute visit, 20 wrong tries per hour) are initial values to be validated in the beta.

### Scope and dependencies

- Out of scope, as in the PRD: federation, the OAuth2 client-credentials flow, changes to how token scopes work, printing itself, and converting a service account back into a personal one.
- The feature depends on existing accounts, groups, sharing, app-password authentication and rotation, token scopes, previews, Activity, notifications, email, audit logging and delegated administration.
- Token scopes currently grant file access only as read and write together. A read-only backup token is therefore not available through scopes; it relies on the permissions of the shares given to the account.
- The existing rotation operation needs the token's current value, which the server does not keep. Server-initiated rotation (FR-039) and two temporarily valid values (FR-040) therefore need design work during planning, beyond reuse of that operation.
- Copier and hub vendors implement the device side, including the keypad, the *Scan to me* screen, ending a visit and receiving delivered tokens. Rheinfeld's integration must be updated for the visit-based list.
- The project constitution is still an unfilled template, so no constraints were taken from it. The repository's `AGENTS.md` applies to later steps.
- Beta order follows the PRD: Stories 1–4 for 14 January 2027, the remaining stories by 4 February 2027, feature freeze 18 February 2027. Story 5's expiry enforcement ships with the first tokens; its reminders and combined renewal may follow. Given its size, the feature should be delivered as several focused pull requests.
- Documentation is part of the release: an admin manual page, an installer guide to pairing, and an integrator page on delivery and rotation.
