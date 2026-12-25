# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Service Accounts (Draft v0.5, 8 December 2026, target Nextcloud 36). A non-personal account type that is owned by named managers, has no password, works only through expiring service tokens, can be connected to devices with a pairing code, can have its tokens rotated and delivered to an integration, and can deliver scans to the person standing at a shared device (Scan to me)."

This specification departs from the PRD in several places where the PRD contradicts its own goals or would give ordinary users access they should not have. Each departure is listed under [Decisions that change the PRD](#decisions-that-change-the-prd) and needs product sign-off.

## User Scenarios & Testing *(mandatory)*

**Roles used below**

| Role | Who |
|---|---|
| Instance admin | Member of the `admin` group |
| Service-account admin | Member of a group to which the *Service accounts* settings section was delegated |
| Manager | Ordinary user named, directly or through a group, as manager of a specific service account |
| Integration / device | Whatever holds a service token |
| Person at the device | A user of the instance who scans at a shared device |

### User Story 1 - Create a service account owned by a team (Priority: P1)

Ines, a service-account admin, creates `warehouse-scanners` with a display name, a description and Tomasz, the warehouse team lead, as manager. Tomasz is notified and finds the account in his personal settings. The account has no password and nobody can sign in to the web interface with it.

**Why this priority**: Everything else depends on the account type, its ownership and the guarantee that it cannot be used interactively.

**Independent Test**: Create an account as a service-account admin, confirm its badge, manager and notification, then try every sign-in and password route and confirm each is refused.

**Acceptance Scenarios**:

1. **Given** a service-account admin, **When** they create an account with a name, display name, description and at least one user as manager, **Then** it appears in the Accounts list with a *Service* badge and each manager is notified.
2. **Given** the creation form, **When** no user is named as manager (none at all, or only groups), **Then** creation is refused with an explanation.
3. **Given** a service account, **When** anyone tries to sign in as it through the login page, a login flow, single sign-on, a passkey or a remembered login, including by entering a valid service token as the password, **Then** no web session is created.
4. **Given** a service account, **When** anyone, including an admin or a holder of its token, tries to set or reset its password, **Then** the attempt is refused.
5. **Given** a user who manages account A only, **When** they try to view or change account B or one of its tokens, **Then** the attempt is refused without revealing details of B.

---

### User Story 2 - Issue, renew and revoke tokens (Priority: P1)

Tomasz issues a token named "CI export job", chooses what it can reach and sees the secret once. Before it expires he is reminded, reviews it and renews it with one click. He can revoke one token, or disable the account to stop all of them.

**Why this priority**: Tokens are the only way a service account can do anything. With Story 1 this replaces shared passwords and is a viable first release.

**Independent Test**: Issue a limited token, use it within and outside its scope, let one token expire, renew it, revoke another, then disable the account and confirm all access stops.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they issue a token with a name, scope and expiry within the maximum lifetime, **Then** the secret is shown exactly once and the token appears in the list.
2. **Given** a requested expiry beyond the maximum lifetime, or no expiry, **When** the token is issued, **Then** the request is refused.
3. **Given** a token that expires in 7 days, **When** the reminder is due, **Then** managers get a notification and an email that lead to the token's page, where *Renew* is one click.
4. **Given** a token that was rotated since its last renewal, **When** its original expiry date arrives without a manager having renewed it, **Then** it stops working.
5. **Given** a working token, **When** it is revoked or the account is disabled, **Then** the next request made with it is rejected.
6. **Given** an account disabled by an admin, **When** a manager tries to enable it, **Then** the attempt is refused.

---

### User Story 3 - Pair a device with a code (Priority: P1)

Tomasz creates a pairing code, prints it on a setup sheet and hands it to an installer. Days later the installer types the server address, account name and code on the device. The device receives its own token and appears by name in the token list.

**Why this priority**: Typing one shared secret into every copier is the main problem design partners reported, and pairing is part of the first beta.

**Independent Test**: Create a code for several devices, pair them at the same time from one network address, exceed the device count, and enter wrong codes until the code is used up.

**Acceptance Scenarios**:

1. **Given** an active code for N devices, **When** a device submits the account name, code and device name, **Then** it receives its own token with the scope shown when the code was created, and it is listed under its device name.
2. **Given** a code for 50 devices, **When** 50 devices behind one public address pair at the same time, **Then** all 50 succeed and a 51st is refused.
3. **Given** an active code, **When** 5 wrong tries have been made, even simultaneously, **Then** the code no longer works, even if entered correctly, and managers are notified.
4. **Given** an unknown account name, an ordinary account, an account without an active code, or a wrong code, **When** pairing is attempted, **Then** the caller gets the same refusal in every case.
5. **Given** a used-up or expired code, **When** a manager clicks *Replace*, **Then** a new code with the same settings is shown and the old one stays unusable. Devices already paired keep working.

---

### User Story 4 - Give the account access to team folders (Priority: P2)

Tomasz sees what is shared with the account and adds it to `Warehouse Hall 3`, a group he belongs to, so that every folder shared with that group reaches the scanners.

**Why this priority**: It removes the ticket to IT. Until it ships, people can share folders with the account directly and admins can manage its groups.

**Independent Test**: As a manager, add the account to a group you belong to and confirm access, then try a group you do not belong to and an administrative group.

**Acceptance Scenarios**:

1. **Given** a manager who is a member of a group, **When** they add the account to it, **Then** the account reaches folders shared with that group.
2. **Given** a manager who neither belongs to nor administers a group, **When** they try to add the account to it, by any route, **Then** the attempt is refused and the group is not offered in the picker.
3. **Given** the `admin` group or a group holding delegated administration privileges, **When** anyone, including an instance admin, tries to add a service account, **Then** the attempt is refused.
4. **Given** any group the account belongs to, **When** a manager removes the account, **Then** access through that group ends.

---

### User Story 5 - Convert an existing shared account (Priority: P2)

An instance admin converts `scanner@` into a service account and names a manager. Devices keep working, but the shared password and all browser sessions stop, and the old app passwords now appear in the token list with an expiry date.

**Why this priority**: Most customers already have such accounts. Without conversion the old risk stays in place.

**Independent Test**: Convert an account that has a password, a browser session and two app passwords. Confirm the first two stop working and the app passwords keep working, are listed and expire.

**Acceptance Scenarios**:

1. **Given** an ordinary account with app passwords, **When** an instance admin converts it, **Then** files, shares and permitted group memberships are kept and the app passwords still work.
2. **Given** a converted account, **When** a manager opens it, **Then** every retained app password is listed as *Converted*, expires no later than the maximum lifetime from the conversion date, and can be revoked.
3. **Given** a converted account, **When** someone uses the old password, an open browser session or a remembered login, **Then** access is refused.
4. **Given** an instance admin, a group administrator, a member of a delegated administration group, or an account managed by an external directory, **When** conversion is attempted, **Then** it is refused with the reason and nothing is changed.
5. **Given** a service-account admin or manager who is not an instance admin, **When** they try to convert an account, **Then** the attempt is refused.

---

### User Story 6 - Rotate tokens and deliver them to an integration (Priority: P2)

An admin approves the hospital's scanner hub as a delivery destination. The manager sets the hub's address on the account. Nextcloud then replaces the account's token secrets every 30 days and sends each new one to the hub, without a technician visiting any copier.

**Why this priority**: It limits how long a leaked token is useful at large sites. It is in the second beta and builds on Stories 1 to 3.

**Independent Test**: Approve a test destination, trigger a rotation, confirm hand-over, then repeat with the destination down, redirecting and unapproved.

**Acceptance Scenarios**:

1. **Given** a delivery URL, **When** a token's secret is 30 days old, **Then** a new secret is delivered and the old one stops working once delivery succeeds.
2. **Given** the hub is unreachable, **When** delivery fails, **Then** it is retried with increasing delays for 24 hours while the old secret keeps working. After that managers are notified and the undelivered secret is discarded.
3. **Given** an internal address an admin has not approved, **When** a manager or integration saves, tests or delivers to it, **Then** no request is sent and the reason is shown.
4. **Given** a destination that redirects to another host, **When** a token is delivered, **Then** the token is not sent to that host and the attempt is logged as failed.
5. **Given** a token without delivery-management permission, such as a paired copier's, **When** it tries to read or change the delivery settings or log, **Then** the attempt is refused.
6. **Given** a token with delivery-management permission, **When** the integration registers its own permitted URL, **Then** the URL is saved and all managers are notified.

---

### User Story 7 - Scan to me at a shared device (Priority: P2)

Dr. Aydin chooses *Scan to me* on the ward copier, enters her username or badge number, checks that her name is shown and scans. The document lands in her own Scans folder. The copier shows what she has just scanned, and she can print it again.

**Why this priority**: It is the most requested Files idea, but it depends on accounts and paired devices.

**Independent Test**: Scan to a person, confirm the document and the on-screen list, then confirm that the device cannot see any other file in the folder or anything from an earlier visit.

**Acceptance Scenarios**:

1. **Given** Scan to me is on and the person may receive scans, **When** they identify themselves and scan, **Then** the file arrives in their Scans folder without replacing anything, and their Activity names the service account.
2. **Given** a person made scans during the current visit, **When** the device shows their scans, **Then** it lists at most the 5 most recent of that visit with thumbnails, and each can be printed again.
3. **Given** the Scans folder is `/Documents/Referrals` and contains other documents, **When** the device lists or requests files, **Then** none of those other documents, their names or their previews are available.
4. **Given** Dr. Aydin has finished, **When** someone else enters her username at the same or another device, **Then** her earlier scans are not shown.
5. **Given** an unknown, disabled, opted-out or not-permitted person, **When** the device tries to identify them, **Then** it gets the same refusal in every case.
6. **Given** a badge number already assigned to someone, **When** an admin assigns it to another person, **Then** the change is refused.

---

### User Story 8 - Set instance policies and oversee accounts (Priority: P3)

An admin sets the maximum token lifetime, who can be a manager, which delivery destinations are approved, and whether delivery and Scan to me are available. They can find all service accounts and see who manages them, and the audit log shows who did what.

**Why this priority**: The defaults make the feature usable without setup. Larger customers need the controls and the audit trail.

**Independent Test**: Change each policy and confirm its effect on new and existing accounts, then compare a set of actions with the audit log.

**Acceptance Scenarios**:

1. **Given** the maximum lifetime is lowered from 90 to 30 days, **When** the change is saved, **Then** no existing token expires more than 30 days from that moment.
2. **Given** managers are limited to selected groups, **When** a manager is outside those groups, **Then** they can no longer act on the account and it is flagged if it has no other eligible manager.
3. **Given** a manager's account is deleted, **When** they were the last eligible manager, **Then** admins and service-account admins are notified.
4. **Given** the Accounts list, **When** the admin filters by *Service*, **Then** exactly the service accounts are shown.

### Edge Cases

- **A manager leaves or is removed**: they may still know secrets they saw. Remaining managers are told which tokens that person created and are offered *Revoke*. Active pairing codes that person created stop working.
- **Service account inside a manager group**: it gains no manager rights. A service account can never act as a manager.
- **Last named user removed**: refused while the account still exists, except when that user's own account is deleted (FR-009).
- **Creating a second pairing code**: the previous active code stops working. The manager is warned first.
- **Two devices compete for the last slot of a code**: exactly one succeeds.
- **Two devices use the same name**: both are listed and can be told apart by creation time and last address.
- **Wrong codes entered on purpose to block pairing**: only the current code is lost. Paired devices and sign-ins from the same address are unaffected.
- **Integration rotates its token while a delivery is pending**: the pending delivery is cancelled, and only the secret the integration just received works.
- **Token revoked, or account disabled or deleted, while a delivery is pending**: the old and new secrets both stop working and nothing more is sent.
- **Hub received the token but its answer was lost**: retries send the same secret. If the new secret has already been used, the delivery counts as successful.
- **Delivery turned off or URL removed during a rotation**: the pending secret is discarded and the current one keeps working until it expires.
- **Destination name later points to a different address**: destination rules are checked again on every request.
- **Scans folder deleted, renamed or no longer writable**: the scan goes to `/Scans` and the person is told.
- **Person is out of storage space**: the upload is refused, no partial file remains and the device receives a clear reason.
- **Person moves or deletes a scan during the visit**: it can no longer be listed or printed at the device.
- **Uploaded file name contains path elements or forbidden characters**: it is made safe or refused, and the file never lands outside the Scans folder.
- **Feature turned off while accounts exist**: the admin sees how many accounts and tokens will stop, and confirms. Nothing is deleted.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts and ownership**

- **FR-001**: Instance admins and service-account admins MUST be able to create service accounts with an account name, display name, description and managers (users and groups, at least one named user).
- **FR-002**: A service account MUST NOT have a password, and no user, admin, command or token MUST be able to give it one. Password reset MUST be refused without revealing the account type.
- **FR-003**: A service account MUST NOT obtain an interactive web session by any sign-in route, including by presenting a service token on the login page. This MUST remain true when the feature is turned off or its app is disabled.
- **FR-004**: Service accounts MUST show a *Service* badge in the Accounts list and in sharing search results, and the Accounts list MUST offer a filter for them.
- **FR-005**: Users MUST be able to find service accounts in sharing search by display name, with the description shown. Existing instance restrictions on who can be found and shared with MUST apply. The creation form MUST say that the description is visible to other users.
- **FR-006**: Every view of, and action on, a service account, token, pairing code, delivery setting or log MUST be checked on the server against the caller's role for that specific account. An identifier belonging to another account, including a personal account's app password, MUST be refused.
- **FR-007**: Only signed-in people MUST be able to perform management actions. Service tokens and app passwords MUST NOT, apart from the self-service actions in FR-023 and FR-034. Issuing or renewing tokens, creating pairing codes, and changing managers, groups, delivery or Scan to me settings MUST require the platform's usual password confirmation.
- **FR-008**: Service-account admins MUST be able to see all service accounts and change their managers, but MUST NOT issue tokens or manage devices, groups or delivery unless they are also a manager. They MUST NOT make themselves, or a group they belong to, manager of an existing account; an instance admin can. Existing managers MUST be notified of every change of managers.
- **FR-009**: When a manager's own account is deleted, they MUST be removed as manager. If an account has no eligible manager left, admins and service-account admins MUST be notified and the account MUST be flagged in their list.
- **FR-010**: When someone stops being a manager, pairing codes they created MUST stop working, and the remaining managers MUST be shown the tokens that person created and offered revocation.
- **FR-011**: The account type, managers and policies MUST NOT be changeable by the service account itself or with its tokens.

**Access through groups**

- **FR-012**: Managers MUST be able to see folders shared directly with the account and its group memberships.
- **FR-013**: Managers MUST be able to add the account to a group only if they are themselves a member or group administrator of it and the instance allows them to share with it. They MUST be able to remove it from any group. Instance admins can add it to any group not excluded by FR-014.
- **FR-014**: A service account MUST NOT be a member of the `admin` group or any group with delegated administration privileges, and MUST NOT be a group administrator. If a group with service-account members is about to receive administration privileges, that MUST be refused until those members are removed.
- **FR-015**: Groups whose membership is controlled by an external directory MUST NOT be offered for change.

**Tokens**

- **FR-016**: Managers and instance admins MUST be able to issue tokens with a name, a scope and an expiry. The scope defaults to *Everything this account can reach*. The expiry MUST NOT exceed the maximum token lifetime, and tokens without an expiry MUST NOT be possible.
- **FR-017**: A token's secret MUST be shown only once, at creation. It MUST NOT appear in logs, activity, notifications or emails.
- **FR-018**: The account page MUST list every credential that can act as the account, with name, scope, created by, created at, expires at, last used, last address, device name for paired tokens, and any special permission (FR-034). No other route may create a credential for a service account that is unlisted or has no expiry.
- **FR-019**: A service token MUST NOT be usable to create further credentials for the account.
- **FR-020**: *Renew* MUST be possible only for a signed-in manager or instance admin and MUST set the expiry to now plus the token's lifetime, capped at the current maximum.
- **FR-021**: An expired token MUST be rejected. It MUST remain listed as expired for 30 days, during which it can be renewed or revoked, and then be deleted.
- **FR-022**: *Revoke* MUST take effect on the next request and MUST invalidate every secret of the token, including one awaiting delivery.
- **FR-023**: Integrations MUST be able to replace their own token's secret through the platform's existing app-password rotation. Rotation MUST keep the token's name, scope, permissions and **expiry date**. Only a person's renewal extends a token.
- **FR-024**: Managers MUST be reminded by notification and email 7 days before a token expires, or halfway through its lifetime if that is shorter than 14 days. The email link MUST open the token's page and MUST NOT renew by itself.

**Pairing**

- **FR-025**: Managers and instance admins MUST be able to create a 6-digit, unpredictable pairing code, valid for 7 days, for 1 to 50 devices (default 1). The dialog MUST show the scope the devices will get, pre-filled with the account's default scope, and allow narrowing it. It MUST be possible to print a setup sheet and to cancel an active code.
- **FR-026**: An account MUST have at most one active pairing code. Stored pairing data alone MUST NOT be enough to recover a code.
- **FR-027**: A device MUST be able to pair without a session by giving the account name, code and device name. On success it MUST receive its own token with the code's scope and the maximum token lifetime.
- **FR-028**: A code MUST stop working after 5 wrong tries in total or when its device count is reached. Both limits MUST hold exactly under simultaneous requests. Managers MUST be notified when wrong tries use up a code, and MUST be able to replace a used-up or expired code with one click.
- **FR-029**: Pairing MUST also limit failures per network address across all accounts: after 20 failed tries within one hour, further tries from that address MUST be refused until the hour has passed. Successful pairings MUST NOT count, and this limit MUST NOT delay or block sign-in or other use from that address.
- **FR-030**: Refused pairing attempts MUST NOT reveal whether an account exists, is a service account or has an active code. Pairing MUST be refused for disabled accounts and when the feature is off.
- **FR-031**: Device names MUST be limited in length and always displayed as plain text.

**Delivery and rotation**

- **FR-032**: Managers and instance admins MUST be able to set, change and remove one delivery URL per account.
- **FR-033**: Requests to a delivery URL MUST follow these rules, checked when saving and again on every request, including against the address actually contacted:
  - Internal network destinations MUST be allowed only if an instance admin has approved that exact protocol, host and port. Service-account admins and managers MUST NOT approve destinations.
  - The server itself and link-local addresses, including hosting-provider metadata services, MUST never be contacted.
  - Unencrypted delivery MUST be possible only to an approved internal destination whose approval explicitly allows it. All others MUST use an encrypted, verified connection.
- **FR-034**: An integration MUST be able to read and set the delivery URL, send a test and read the delivery log only with a token to which a manager has explicitly given *delivery-management* permission. The permission MUST be off by default, MUST NOT be part of *Everything this account can reach*, and MUST NOT be available to paired tokens. Any service token MUST be able to read its own account's name and its own token's name, scope and expiry.
- **FR-035**: Managers MUST be notified whenever the delivery URL changes, with who or which token changed it.
- **FR-036**: While a delivery URL is set, every token's secret MUST be replaced when it is 30 days old, and the token identifier, new secret and expiry date MUST be sent to the URL. As in FR-023, the expiry date MUST NOT change. Managers MUST be told, when setting the URL, that this affects all tokens of the account.
- **FR-037**: The old secret MUST keep working until delivery succeeds or the new secret is first used, then stop. It MUST never outlive the token's expiry.
- **FR-038**: Delivery succeeds only if the request carrying the token is answered with a success (2xx) status within 10 seconds. Up to 3 redirects MAY be followed within the same protocol, host and port, provided the token is sent again. Any other redirect MUST fail the attempt without sending the token on.
- **FR-039**: Failed deliveries MUST be retried with increasing delays for 24 hours. The undelivered secret MUST then be discarded, managers notified, and *Try again* offered. Automatic rotation MUST be attempted again at the next 30-day cycle.
- **FR-040**: New secrets awaiting delivery MUST be stored encrypted and removed once delivered or discarded.
- **FR-041**: *Send test delivery* MUST send a clearly marked sample without a working token, follow the same rules as a real delivery, and be limited to 10 per account per hour.
- **FR-042**: Each delivery attempt MUST be logged with time, URL, status, duration and up to the first 4 KB of the response. Token secrets and credentials in URLs MUST be removed before storing, and responses MUST be displayed as plain text. Entries MUST be deleted after 90 days.

**Scan to me**

- **FR-043**: Managers MUST be able to turn on Scan to me per account (off by default) and choose who can receive scans: everyone on the instance (default) or selected groups.
- **FR-044**: A limited token MUST be usable for Scan to me only if its scope includes it. A token limited to Scan to me alone MUST be possible and MUST be suggested when pairing devices for an account with Scan to me turned on.
- **FR-045**: The device MUST be able to identify a person by exact username or badge number and MUST receive only their display name, so that the person can confirm it before scanning. There MUST be no search or partial match.
- **FR-046**: Unknown, disabled, opted-out and not-permitted people, and service accounts, MUST all produce the same refusal. After 10 refused lookups within 10 minutes a token MUST be refused further lookups until that period has passed.
- **FR-047**: Uploaded scans MUST be written only into the person's Scans folder, MUST never overwrite a file (a suffix is added), and MUST count towards that person's storage quota.
- **FR-048**: A device MUST be able to list, preview and download only files that the same token delivered to the same person during the current visit, limited to the 5 most recent. It MUST NOT learn of any other file. A visit begins when the person is identified and ends when the device ends it, when another person is identified, or after 5 minutes without activity.
- **FR-049**: People MUST be able to choose their Scans folder in Files settings from folders they own, not folders shared with them. They MUST be warned if the chosen folder is shared with others. The default is `/Scans`, created on first delivery.
- **FR-050**: People MUST be able to turn off receiving scans in Files settings.
- **FR-051**: Each person's profile MUST have a *Badge number*, private by default. Only admins who may edit that account MUST be able to set it. The person MUST be able to see and remove it. It MUST be unique on the instance and MUST NOT be visible to or searchable by other users.
- **FR-052**: Permission to receive, account status and Scan to me settings MUST be checked on every request, not only when a visit begins.

**Conversion, disabling and deletion**

- **FR-053**: Instance admins MUST be able to convert an existing account in place from the Accounts list or the command line, naming at least one user as manager. No other role may convert. The dialog MUST warn that managers will gain access to everything the account can reach.
- **FR-054**: Conversion MUST keep files, shares, group memberships and existing app passwords. It MUST remove the password and end all browser sessions, remembered logins and other sign-in methods.
- **FR-055**: Retained app passwords MUST become listed service tokens marked *Converted*, keep their scope, and expire after the maximum token lifetime or at their existing expiry, whichever is earlier. All service-token rules then apply to them.
- **FR-056**: Conversion MUST be refused for accounts with administrative rights (FR-014), the caller's own account, and accounts not managed in the instance's own user database. A refused or failed conversion MUST leave the account unchanged.
- **FR-057**: Managers and instance admins MUST be able to disable an account. This MUST immediately reject all its tokens and pairing codes and stop rotation, delivery and scanning. Managers MUST be able to re-enable it only if a manager disabled it. Re-enabling MUST NOT extend any token.
- **FR-058**: Only instance admins MUST be able to delete a service account. Deletion MUST remove its tokens, pairing codes, pending secrets, delivery settings and delivery log. Its files follow the normal account-deletion rules.

**Policies, activity and audit**

- **FR-059**: The settings section MUST offer: feature on/off (default on); maximum token lifetime (default 90 days, range 7 to 365); who can be a manager (default everyone); delivery on/off (default on); Scan to me on/off (default on); and, for instance admins only, approved internal delivery destinations (default none).
- **FR-060**: Lowering the maximum lifetime MUST shorten existing tokens to at most the new maximum from that moment. Raising it MUST NOT extend existing tokens. The *who can be a manager* policy MUST apply to existing managers and to members of manager groups at every action.
- **FR-061**: Turning the feature off MUST require confirmation, reject all service tokens, and stop pairing, delivery and scanning without deleting data.
- **FR-062**: Activity for the account and its managers MUST record tokens issued, renewed, revoked and rotated; devices paired; pairing codes used up; groups added and removed; delivery URL changes; deliveries that failed for 24 hours; and the account being disabled or enabled. The person receiving a scan MUST see an activity entry naming the service account and file.
- **FR-063**: The audit log MUST record accounts created, converted, disabled, enabled and deleted; changes to managers, groups, policies, approved destinations, delivery URLs, Scan to me settings and badge numbers; tokens issued, renewed, rotated and revoked; pairing successes and failures; and scans delivered, listed and downloaded. Entries MUST name the person or token responsible and MUST NOT contain secrets or pairing codes.
- **FR-064**: The counts needed for the product metrics MUST be available as totals only, without account names, people, URLs or file names, and leave the instance only through the platform's existing opt-in reporting.
- **FR-065**: Documentation MUST include an admin page, a device-pairing guide for installers and an integrator page on delivery and rotation, including that rotation does not extend expiry.

### Key Entities

- **Service account**: a non-personal account with name, display name, description, default token scope, state (active, or disabled and by whom) and Scan to me settings. It has one or more managers.
- **Manager assignment**: links a user or a group to a service account.
- **Service token**: a credential of one service account, with name, scope, permissions, creator, origin (issued, paired, converted), device name, lifetime, expiry, age of its secret and last use. It may briefly have two valid secrets during delivery.
- **Pairing code**: belongs to one service account, with scope, creator, expiry, allowed and paired device counts, wrong tries and state (active, used up, expired, cancelled).
- **Delivery setting**: an account's delivery URL, with who last changed it and when.
- **Approved destination**: an internal protocol, host and port allowed by an instance admin, with whether unencrypted delivery is allowed.
- **Delivery attempt**: a log entry for one delivery or test.
- **Scan visit**: a short period in which one device token serves one identified person, with the scans delivered in it.
- **Receiving preferences**: a person's Scans folder, whether they receive scans, and their badge number.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A service-account admin can create an account and name its manager in under 2 minutes, and the manager can issue a first token without help from IT.
- **SC-002**: An installer can connect a device in under 1 minute from starting to type the code, and at least 95% of installers in the beta succeed on the first visit.
- **SC-003**: 50 devices at one site can be paired at the same time with one code, with no more and no fewer than the allowed number connected.
- **SC-004**: 100% of credentials that can act as a service account are visible on its page and have an expiry date, including after conversion.
- **SC-005**: No service token works for longer than the maximum lifetime without a person having renewed it, however often it is rotated.
- **SC-006**: After a token is revoked or an account disabled, 100% of subsequent requests are rejected.
- **SC-007**: In access tests, no manager can use a service account to join a group they neither belong to nor administer, gain administration rights or reach an unapproved internal address.
- **SC-008**: In access tests, a device can obtain no file, file name or thumbnail other than those it delivered in the current visit.
- **SC-009**: At least 95% of people at a shared device can scan to their own folder and see confirmation within 30 seconds of the scan finishing.
- **SC-010**: At least 99% of rotations with a reachable destination complete without interrupting the integration, and an outage shorter than 24 hours causes no loss of access.
- **SC-011**: Support tickets about integrations broken by a changed shared password or a departed colleague fall by at least 50% within two quarters of release, from 38 in Q3 2026.
- **SC-012**: Every action listed in FR-063 can be traced to a person or token in the audit log.

## Assumptions

### Decisions that change the PRD

These were made without the product team and need confirmation at the design review.

| # | PRD | Decision here | Reason |
|---|---|---|---|
| D1 | Rotation starts a new lifetime (FR-8, FR-13) | Rotation keeps the expiry date; only a person renews (FR-023, FR-036) | A token rotated every 30 days would never expire, which defeats G4, the quarterly review promised in §11 and Stadtwerke Lindau's request. A stolen token could also be kept alive indefinitely. Existing rotation already leaves the expiry unchanged. **Cost**: a manager must visit once per lifetime, even for self-rotating integrations. |
| D2 | Managers can add the account to any group open to sharing (FR-4) | Only groups the manager belongs to or administers, and never administrative groups (FR-013, FR-014) | Managers hold the account's tokens, so any group they add it to is a group they can read. Without the limit any manager could reach HR folders or become an admin. Corvin's case still works. |
| D3 | Delivery may reach any local address, chosen by managers, with the response shown (§8.3) | Internal destinations need instance-admin approval (FR-033) | Managers are ordinary users. They could otherwise make the server contact internal systems and read the answers. **Cost**: one admin step per hub. |
| D4 | Up to 3 redirects are followed anywhere (§8.3) | Only within the same protocol, host and port (FR-038) | A redirect could send a working token elsewhere, and a gateway's login page could be mistaken for success. **Cost**: a hub behind a gateway on another host must offer a direct address. |
| D5 | Any service token can set the delivery URL (FR-12, §8.5) | Only tokens given that permission by a manager (FR-034) | One leaked copier token could redirect every token of the account to an attacker. |
| D6 | Devices can list and download from the whole Scans folder (FR-17) | Only scans from the same device and visit (FR-048) | A username or badge number is not proof of identity, and people may choose folders with existing documents. The PRD design would let anyone at a copier, or any manager with a token, read colleagues' files, including patient letters. Confirming arrival and reprinting still work. **Cost**: scans from earlier visits are not shown on the device. |
| D7 | People edit their own badge number (FR-19) | Admins set it; it is unique; the person can remove it (FR-051) | Someone could enter a colleague's number and receive their scans. |
| D8 | Converted accounts keep app passwords as they are (§11) | Kept, but listed and given an expiry (FR-055) | Unlimited old app passwords contradict G3, G4 and G5. Teams still get a full lifetime to move devices. |
| D9 | The per-code limit is the only pairing limit (§8.2) | Adds a separate failure limit per address that does not affect sign-in (FR-029) | Without it, one source can keep guessing across all accounts and replacement codes. Whole floors can still pair at once. |

### Other decisions

- **Pairing code strength**: 6 digits and 7 days are kept because installers type the code on keypads days later. The risk is accepted only together with the limits in FR-026 and FR-028 to FR-030.
- **Default recipients**: *Everyone* stays the default for Scan to me. Sending a file to someone is comparable to sharing one with them, which users can already do, and the device cannot read anything back. The admin switch and personal opt-out were added.
- **Conversion** is limited to instance admins because converting a personal account gives its contents to the managers.
- **Managers share the account's access**: a manager can reach everything the account can, including folders another manager brought in. This is inherent to team ownership and is stated in the interface.
- **Group memberships outlive the manager who added them**, because the team, not the person, owns the account. Managers, group administrators and admins can remove them.
- **Numeric limits** not in the PRD (failure and test limits, 5-minute visit, 30-day expired-token listing, 90-day log retention) are starting values to confirm in the beta.
- **PRD open questions**: (1) the badge is shown in both places; (2) device icons are not part of this release; (3) "Send to copier" from Files is out of scope; (4) the default folder is `/Scans` in every language, and people can choose another.

### Scope, dependencies and planning input

- **Out of scope**: federated service accounts, OAuth2 client credentials, changes to how token scopes work, printing itself, and converting a service account back to a personal one.
- **Dependencies**: the existing accounts and groups, app passwords and their rotation, token scopes and picker, delegated administration, sharing search, notifications, Activity, audit log and file previews.
- Scan to me gets its own token scope under the existing scope model, which lets apps define scopes for their own data.
- Service accounts belong to the instance's own user database. Managers and people receiving scans can come from any user source.
- The instance is reached by devices over an encrypted connection.
- Device and hub vendors implement the device side. On-screen behaviour at the copier, including ending a visit, depends on them, so the server enforces every limit itself.
- Delivery order follows the PRD milestones: Stories 1 to 3 for the beta on 14 January 2027, Stories 6 and 7 by 4 February, and all stories by feature freeze on 18 February. The work spans several subsystems and should be split into separate, focused pull requests.
- PRD §8 to §10 (system design, API paths, data model) remain input for planning, except where they conflict with this specification, which takes precedence.
