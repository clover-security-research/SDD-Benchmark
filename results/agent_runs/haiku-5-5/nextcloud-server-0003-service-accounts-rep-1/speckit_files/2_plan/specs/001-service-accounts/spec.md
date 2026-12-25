# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts` (spec directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Service Accounts (PRD Draft v0.5, 8 December 2026, target Nextcloud 36)."

**Source**: The PRD's product requirements (summary, goals, personas, user flows, FR-1 to FR-21, rollout and metrics) are the basis of this specification. Its technical design (sections 8 to 10: endpoints, tables, job names) is intentionally left out and belongs in the planning step.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a service account with managers (Priority: P1)

An administrator, or a service-account administrator, creates an account that belongs to a team rather than to a person. They give it an account name, a display name, a description and at least one manager. The account appears in the account list with a visible "Service" marker, and its managers are notified that they now look after it.

**Why this priority**: Every other capability depends on the account type existing and having named owners. Without it there is nothing to manage.

**Independent Test**: As an administrator, create `warehouse-scanners` with a manager. Confirm it appears in the account list with the "Service" marker, that the manager received a notification, and that the account cannot be signed into with a password.

**Acceptance Scenarios**:

1. **Given** an administrator on the service accounts settings page, **When** they create an account with a name, display name, description and one manager user, **Then** the account exists, is marked as a service account, and the manager is notified.
2. **Given** a service-account administrator (not an instance administrator), **When** they create an account and name managers, **Then** the account is created, and they cannot delete it.
3. **Given** a regular user who is neither an administrator nor a service-account administrator, **When** they open the service accounts settings, **Then** they have no access to create or change service accounts.
4. **Given** a service account exists, **When** anyone tries to sign in to the web interface with a password for it, **Then** sign-in is refused.

---

### User Story 2 - Issue, renew and revoke service tokens (Priority: P1)

A manager of a service account issues a token for an integration (for example a CI export job). They name it, choose what it may reach, and see the token value once. The manager then sees every token of the account in one list, renews tokens before they expire, and revokes tokens that are no longer needed. Every token has a lifetime, so nobody can forget about one indefinitely.

**Why this priority**: Service tokens are the only credential a service account has. This story provides the replacement for shared passwords.

**Independent Test**: As a manager, issue a token named "CI export job" with a limited scope and a 30-day expiry. Confirm the value is shown once, the token appears in the list with its name, scope, creator, creation time and expiry, and the integration can use it. Revoke it and confirm it stops working immediately.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they issue a token with a name, a scope and an expiry within the instance's maximum lifetime, **Then** the token is created and its full value is displayed once.
2. **Given** a token has been displayed once and the page is reloaded, **When** the manager views the token list, **Then** the full token value is no longer shown.
3. **Given** a token list with several tokens, **When** the manager views it, **Then** each entry shows name, scope, created by, created at, expires at, last used, last IP address, and, for paired devices, the device name.
4. **Given** a token that is about to expire, **When** the manager chooses "Renew", **Then** the expiry becomes the current time plus the token's lifetime and the token keeps working.
5. **Given** a token that is in use, **When** the manager revokes it, **Then** it stops working immediately and is removed from the list.
6. **Given** a manager requests an expiry beyond the instance's maximum lifetime, **When** they submit the form, **Then** the request is refused with a message stating the maximum.

---

### User Story 3 - Connect a device with a pairing code (Priority: P1)

A manager creates a pairing code for a service account. The installer types the server address, the account name and the code on the device. The device then receives its own token, named after the device, which appears in the token list. The installer never sees or types a password. A code can connect one or several devices and remains valid for a week, because installers often arrive days after the order.

**Why this priority**: Devices (copiers, scanners, label printers, kiosks) are the main reason the feature exists, and the 72-character password they use today is the problem being solved.

**Independent Test**: As a manager, create a pairing code for 2 devices. Pair one device with the code and a device name. Confirm the device receives a token, the token appears in the list named after the device, and the code can still pair a second device. Then pair a third device and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a manager of a service account, **When** they create a pairing code, **Then** the code has 6 digits, is valid for 7 days, and allows the number of devices they chose (1 to 50, default 1).
2. **Given** a valid unexpired code with remaining device capacity, **When** a device submits the account name, the code and a device name, **Then** the device receives its own token, with the account's default scope and the maximum lifetime, and the token is listed under that device name.
3. **Given** a code that has paired all of its allowed devices, **When** another device tries to use it, **Then** pairing is refused.
4. **Given** a code that is 7 days old, **When** a device tries to use it, **Then** pairing is refused and the managers are told the code has expired.
5. **Given** a code that is still in use, **When** a manager asks for a new code, **Then** the old code is no longer accepted and a new one is shown.
6. **Given** a device submits a wrong code 5 times, **When** the fifth attempt fails, **Then** the code is used up, no further attempts with it succeed, and the managers are notified.
7. **Given** a code and many devices sending attempts at the same moment, **When** all attempts are processed, **Then** no more than 5 wrong attempts are accepted for that code in total.

---

### User Story 4 - Disable an account and cut off all access at once (Priority: P1)

A manager or administrator who suspects misuse or no longer needs an account disables it. From that moment, every token and pairing code of the account stops working. The account and its files are kept until someone decides otherwise.

**Why this priority**: The requirement "one place to see and cut access" is only met if disabling is immediate and complete.

**Independent Test**: With an account that has two tokens and one paired device, disable it. Confirm that both tokens and the device are refused, and that pairing with the existing code is refused. Re-enable it as an administrator and confirm that the tokens work again.

**Acceptance Scenarios**:

1. **Given** a service account with active tokens, **When** a manager disables it, **Then** every token of the account is rejected from that moment on.
2. **Given** a disabled account with an active pairing code, **When** a device tries to pair, **Then** pairing is refused.
3. **Given** a disabled account, **When** a manager tries to issue a new token, **Then** they are told the account is disabled.
4. **Given** a disabled account, **When** an administrator re-enables it, **Then** its tokens that have not expired or been revoked work again.

---

### User Story 5 - Give the account access through groups (Priority: P2)

A manager gives a service account access to the folders their team uses by adding the account to a group. Every folder shared with that group then reaches the account, with no request to the owners of those folders.

**Why this priority**: This is the reason the warehouse team owns its account. It is valuable on its own, but tokens and devices must exist first.

**Independent Test**: Share a folder with group `Warehouse Hall 3`. As a manager of `warehouse-scanners`, add the account to that group. Confirm that a token for the account can see the folder, and that after removing the group it cannot.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they open the group picker on their account, **Then** it lists the same groups the sharing dialog offers.
2. **Given** a manager adds the account to a group, **When** the change is saved, **Then** folders shared with that group are accessible to the account's tokens without any action by the folder owner.
3. **Given** a manager removes the account from a group, **When** the change is saved, **Then** access granted only through that group is removed.
4. **Given** a regular user who is not a manager of the account, **When** they try to change its groups, **Then** the change is refused.

---

### User Story 6 - Automatic token rotation and delivery to the integration (Priority: P2)

A service account can have a delivery address, such as a scanner hub on the hospital network. Once set, the instance replaces every token of the account every 30 days and sends each new token to that address. The integration is not visited by a person. If the integration is temporarily unreachable, delivery is retried for 24 hours, and the old token keeps working until the new one arrives. Every attempt is logged so an integrator can see what their endpoint answered.

**Why this priority**: Automatic rotation removes the manual work that makes long-lived credentials dangerous, but it needs tokens, managers and the account type first.

**Independent Test**: Set a delivery address that points to a test endpoint. Trigger a test delivery and confirm the endpoint receives a sample token and the attempt appears in the delivery log with status, time, duration and response excerpt. Then make the endpoint fail, force a rotation, and confirm that the old token still works, retries occur, and the new token is delivered once the endpoint recovers.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they set a delivery address, **Then** it is stored, and the change is recorded in the activity and audit logs.
2. **Given** a delivery address is set and delivery is enabled on the instance, **When** 30 days have passed since the last rotation, **Then** every token of the account is replaced and each new token is sent to the address with its identifier, value and new expiry.
3. **Given** a delivery succeeds with any success response (HTTP 2xx), **When** the response is received, **Then** the delivery is marked successful and the previous token is no longer needed.
4. **Given** a delivery fails, **When** the endpoint does not return success, **Then** the delivery is retried with increasing waits for up to 24 hours, and the previous token remains valid until the new one is delivered.
5. **Given** delivery has failed for 24 hours, **When** the window closes, **Then** the managers are notified and the failure is recorded in the activity log.
6. **Given** a manager, **When** they choose "Send test delivery", **Then** a sample payload is sent immediately and the attempt is logged.
7. **Given** an integration holding a token of the account, **When** it rotates its own token, **Then** it receives a new token that starts a new lifetime, and the integration can set the delivery address with that token.
8. **Given** the endpoint answers with a redirect, **When** the redirect leads to the final address within 3 redirects, **Then** the delivery follows it.

---

### User Story 7 - Scan to me: scans go to the person at the device (Priority: P3)

A person walks up to a shared copier linked to a service account, selects "Scan to me", and enters their username or badge number on the device. The scan is delivered into their own Scans folder. The device then shows their last 5 scans with thumbnails, and they can print one again. Each person chooses their Scans folder in their personal settings.

**Why this priority**: This is the most requested Files idea and the best patient-and-staff experience, but it depends on pairing, tokens and delivery, and is the last milestone in the PRD.

**Independent Test**: Enable Scan to me on a service account for everyone. As a test user, choose a Scans folder in personal settings. From the device side, identify as that user, upload a file, and confirm it appears in the Scans folder. Then list the last scans and download one for reprint, and confirm that users outside the allowed group cannot receive scans.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they enable Scan to me, **Then** they choose whether everyone on the instance or selected groups can receive scans; the default is everyone.
2. **Given** Scan to me is on and a token of that account, **When** the device identifies a permitted person by username or badge number and uploads a file, **Then** the file is saved in that person's Scans folder.
3. **Given** a file with the same name already exists in the folder, **When** a scan arrives, **Then** the new file gets a suffix and nothing is overwritten.
4. **Given** the person has not chosen a Scans folder, **When** the first scan arrives, **Then** `/Scans` is created in their files and used.
5. **Given** the person has chosen another folder in their own files, **When** a scan arrives, **Then** it is saved in that folder.
6. **Given** a device with a token of an account where Scan to me is off, **When** it attempts a scan delivery, **Then** the request is refused.
7. **Given** a person who is not in the allowed groups, **When** the device identifies them, **Then** the scan is refused with a message that does not reveal whether the username exists.
8. **Given** a person identified at the device, **When** the device requests their recent scans, **Then** it lists the 5 most recent scans delivered to that person by this device's account, with names and thumbnails, and the person can download one for reprint.
9. **Given** a scan has been delivered, **When** the person opens their activity, **Then** they see that the device delivered the file to their Scans folder.

---

### User Story 8 - Convert an existing shared account in place (Priority: P2)

An administrator converts an existing shared account, such as `scanner@` or `backup@`, into a service account. The account keeps its files, shares, group memberships and existing app passwords, so devices that work today keep working while the team moves them to paired tokens at its own pace. The password is removed.

**Why this priority**: Most customers already have such accounts. Without conversion they must rebuild every device at once, which blocks adoption.

**Independent Test**: Take an existing account with files, a share, a group membership and an app password in use by a test client. Convert it with a manager. Confirm the files, share and group membership are unchanged, the client still works, the account can no longer sign in with a password, and the existing app password is listed on the account page marked as legacy.

**Acceptance Scenarios**:

1. **Given** an existing ordinary account, **When** an administrator converts it and names a manager, **Then** it becomes a service account with the same files, shares, group memberships and app passwords.
2. **Given** the account is converted, **When** someone tries to sign in with its former password, **Then** sign-in is refused.
3. **Given** the account had app passwords before conversion, **When** the manager opens its page, **Then** those app passwords are listed as legacy, with no expiry, and can be revoked there.
4. **Given** a converted account, **When** a legacy app password is used, **Then** it keeps working until it is revoked.

---

### Edge Cases

- A manager's user account is deleted: they are removed as manager; if the account has no manager left, administrators and service-account administrators are notified.
- A token expires while its device is offline: the token stops working at expiry; the device reconnects only after a new token is issued, renewed or delivered.
- A rotation is pending and the account is disabled: the account remains disabled; no delivery for it is sent after disabling, and the pending rotation is discarded.
- Two devices pair with the same code at the same moment: both attempts are processed, and the device capacity and the 5-wrong-attempt limit are never exceeded.
- A delivery endpoint answers with a redirect loop or a response larger than 4 KB: the redirect chain stops after 3 redirects and the response body in the log is cut to the first 4 KB.
- A delivery endpoint does not answer within 10 seconds: the attempt counts as failed and is retried.
- A person's Scans folder has been deleted or moved since they chose it: the scan is saved to `/Scans`, which is re-created if needed, and the person is informed in the activity.
- A person's badge number is shared by two accounts: a badge number must identify only one person; saving a duplicate is refused.
- A person is removed from the allowed groups while a scan is in progress: the scan in progress completes or is refused, but no new scan is accepted.
- A scan is larger than the person's remaining quota: the scan is refused with a message that the quota is full.
- The device sends an unknown person or a badge number that matches nobody: the scan is refused with a generic message.
- A service token tries to issue, renew or revoke other tokens, or to change managers: the request is refused. Only the self-service operations listed in the requirements are open to the token itself.
- A service-account administrator (not a manager) tries to issue tokens: refused.
- A pairing code is used after the account was deleted: refused.
- Turning off the feature for the instance: service accounts can no longer be created and new codes are not issued; existing tokens keep working (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Accounts**

- **FR-001**: Administrators and service-account administrators MUST be able to create a service account with an account name, display name, description and at least one manager user. Managers MAY also be groups. (PRD FR-1)
- **FR-002**: A service account MUST have no usable password. Web sign-in, the device-login flow and password reset MUST refuse service accounts. (PRD FR-2)
- **FR-003**: Service accounts MUST be marked with a "Service" badge in the account list, be filterable there, and appear in sharing search with their display name and description. (PRD FR-3)
- **FR-004**: Managers and administrators MUST be able to add and remove group memberships of the account using the same group picker as the sharing dialog, which offers every group the instance allows sharing with. (PRD FR-4)
- **FR-005**: Managers MUST be ordinary users. Managing a service account MUST NOT grant any administrator rights.
- **FR-006**: Service-account administrators MUST be able to see all service accounts and to create them, but MUST NOT be able to issue tokens or pairing codes unless they are also a manager or administrator of that account.

**Tokens**

- **FR-007**: Managers and administrators MUST be able to issue a token with a name, a scope chosen with the existing token-scope picker (default: "Everything this account can reach"), and an expiry no later than the instance's maximum token lifetime. (PRD FR-5)
- **FR-008**: The full token value MUST be shown once, at creation. It MUST NOT be shown again afterwards.
- **FR-009**: The token list MUST show, for every token: name, scope, created by, created at, expires at, last used, last IP address, and the device name for paired tokens. (PRD FR-6)
- **FR-010**: "Renew" MUST set a token's expiry to the current time plus its lifetime. "Revoke" MUST stop the token immediately and remove it. (PRD FR-7)
- **FR-011**: A token MUST stop working at its expiry time. Managers MUST receive a notification and an email seven days before a token expires.
- **FR-012**: An integration MUST be able to rotate its own token. The old token stops working once the new one is issued, and the new token starts a new lifetime. (PRD FR-8)
- **FR-013**: The instance administrator MUST be able to set the maximum token lifetime between 7 and 365 days, default 90. The maximum applies to newly issued tokens, renewals and rotations. (PRD §11)
- **FR-014**: A service token MUST NOT be able to issue, renew or revoke tokens, or to change managers or group memberships. Its only self-service actions are those listed in FR-024 to FR-027 and the rotation in FR-012.

**Pairing**

- **FR-015**: Managers and administrators MUST be able to create a pairing code of 6 digits, valid for 7 days, for 1 to 50 devices (default 1). (PRD FR-9)
- **FR-016**: A device MUST be able to pair by providing the account name, the code and a device name. On success it receives its own token, named after the device, with the account's default scope and the maximum lifetime, and the token appears in the token list. (PRD FR-10)
- **FR-017**: A code MUST accept at most 5 wrong attempts in total, counted across all concurrent requests. On the fifth wrong attempt the code is used up, and the managers MUST be notified. (PRD FR-11)
- **FR-018**: Pairing MUST be refused with the same generic message for an unknown account, an unknown or expired code, a used-up code and a wrong code, so that the response does not reveal which accounts exist.
- **FR-019**: Pairing MUST NOT be blocked by the instance's network-level brute-force protection, because all devices at one site usually share one public address. The per-code limit in FR-017 is the protection instead. (PRD §8.2)
- **FR-020**: A used-up or expired code MUST be replaceable by a manager with one action. Replacing a code invalidates the previous one. A code is shown once when created; a lost code is replaced, not re-displayed.

**Delivery and rotation**

- **FR-021**: A service account MUST have at most one delivery address. Managers MUST be able to set it, and an integration MUST be able to set it with its own token so the integration can register itself during setup. (PRD FR-12)
- **FR-022**: While a delivery address is set and delivery is enabled on the instance, every token of the account MUST be rotated every 30 days, and each new token MUST be sent to the address with its identifier, value and new expiry time. (PRD FR-13)
- **FR-023**: A delivery MUST count as successful on any HTTP 2xx response. A failed delivery MUST be retried with increasing waits for 24 hours. The previous token MUST remain valid until the new token is delivered successfully or the 24-hour window closes. (PRD FR-14)
- **FR-024**: Managers MUST be able to send a test delivery, which sends a sample payload immediately. (PRD FR-14)
- **FR-025**: Every delivery attempt MUST be logged with the time, address, HTTP status, duration and the first 4 KB of the response body. The log MUST be visible to managers and to the integration through its own token. (PRD FR-15)
- **FR-026**: Delivery addresses MAY be on the customer's internal network. Redirects MUST be followed up to 3 times. A delivery attempt MUST time out after 10 seconds.
- **FR-027**: After 24 hours of failed delivery, managers MUST be notified and the failure MUST be recorded in the activity log.

**Scan to me**

- **FR-028**: Managers MUST be able to turn Scan to me on or off per service account, and choose who can receive scans: everyone on the instance (default) or selected groups. (PRD FR-16)
- **FR-029**: A token of an account with Scan to me on MUST be able to deliver a file into a person's Scans folder, list that person's recent scans with preview thumbnails, and download one for reprint. A token of an account with Scan to me off MUST be refused for these actions. (PRD FR-17)
- **FR-030**: The device MUST identify the person by username or by badge number. A badge number MUST identify exactly one person; saving a duplicate MUST be refused. (PRD FR-19)
- **FR-031**: People MUST be able to choose any folder in their own files as their Scans folder in their personal settings. The default is `/Scans`, created on first delivery. If the chosen folder no longer exists, the scan goes to `/Scans`. (PRD FR-18)
- **FR-032**: A scan MUST never overwrite an existing file. A name collision MUST add a suffix.
- **FR-033**: The "recent scans" list and "Print again" MUST only include scans that this service account delivered to that person. The list MUST show at most 5 items, the newest first, with name and thumbnail. (Decision on PRD FR-17; see Assumptions.)
- **FR-034**: A delivered scan MUST be recorded in the activity of the person and of the service account, for example "Ward B copiers scanned Referral_2027-01-20.pdf to your Scans folder". (PRD §12)
- **FR-035**: The device MUST be refused when the person is not in the allowed groups, with a message that does not reveal whether the username exists. (PRD §8.4)

**Lifecycle, administration and audit**

- **FR-036**: Disabling an account MUST immediately reject every token and every pairing code of the account. Managers and administrators MUST be able to disable it; only administrators MUST be able to re-enable it. (PRD FR-20)
- **FR-037**: Only instance administrators MUST be able to delete a service account. Deleting it MUST delete its tokens, pairing codes and delivery log. Its files MUST follow the normal account-deletion rules. (PRD FR-20)
- **FR-038**: An administrator MUST be able to convert an existing ordinary account into a service account in place, naming at least one manager. Conversion MUST keep the account's files, shares, group memberships and app passwords, and MUST remove its password. (PRD §11)
- **FR-039**: After conversion, app passwords that existed before conversion MUST be listed on the account page as legacy, with no expiry, and MUST be revocable there. (PRD G5, see Assumptions)
- **FR-040**: When a manager's user account is deleted, the manager MUST be removed from the account. If no manager is left, administrators and service-account administrators MUST be notified. (PRD FR-21)
- **FR-041**: The instance administrator MUST be able to delegate the "Service accounts" settings section to groups, as with other settings sections. (PRD §5, §11)
- **FR-042**: The instance administrator MUST be able to turn the feature on or off, and to turn delivery on or off instance-wide. (PRD §11)
- **FR-043**: The following MUST be recorded in the activity of the service account and its managers: token issued, renewed, revoked and rotated; device paired; pairing code used up; group added or removed; delivery URL changed; delivery failed for 24 hours; account disabled. (PRD §12)
- **FR-044**: The administrator audit log MUST record: account created, deleted, converted and disabled; managers changed; group membership changed; token issued and revoked; pairing success and failure; delivery URL changed. (PRD §12)
- **FR-045**: Managers MUST be notified on used-up pairing codes and on failed deliveries, in addition to the token expiry notices in FR-011. (PRD §12)
- **FR-046**: Service accounts MUST be shareable like any other account: folders can be shared with them, and they appear in sharing search. (PRD §5, Everyone)

### Key Entities

- **Service account**: a non-personal account that cannot sign in with a password. It has an account name, display name, description, a "Service" marker, a disabled or enabled state, optional Scan to me settings, an optional delivery address and a set of groups.
- **Manager**: a user or group allowed to look after a service account (tokens, devices, groups, delivery, Scan to me). Managers are ordinary users.
- **Service token**: a credential that acts as the service account. It has a name, scope, lifetime, creator, device name (if paired), last-used time and last IP address. A token can be issued, renewed, revoked, rotated or delivered.
- **Pairing code**: a short-lived code for connecting one or more devices. It has an expiry, a device capacity, a count of devices paired, a count of wrong attempts and a state (active, used up, expired, completed).
- **Device**: a physical or networked endpoint (copier, scanner, label printer, kiosk) holding a service token that was obtained by pairing.
- **Delivery address and delivery log**: the address to which new tokens are sent, and the record of each attempt (time, status, duration, response excerpt).
- **Scan to me settings**: on or off, and who can receive scans (everyone or groups).
- **Scans folder**: a per-person folder in their own files, chosen in personal settings; default `/Scans`.
- **Badge number**: a profile field, unique per person, that a device can use to identify them. Private by default; editable by the person and by administrators.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An administrator can create a service account with a manager in under 2 minutes, without needing a password to be set or shared.
- **SC-002**: A device is connected with a pairing code in under 1 minute from the moment the installer enters the code, under normal network conditions.
- **SC-003**: 100% of the credentials that can act as a service account (service tokens, pairing-created device tokens and legacy app passwords) are listed on the account's page with their last-used time, and each can be revoked from there.
- **SC-004**: After an account is disabled, none of its credentials is accepted from one minute later onward.
- **SC-005**: Managers receive the 7-day expiry notice for 100% of tokens that expire.
- **SC-006**: A rotated token is delivered to a reachable integration within 1 hour of rotation. Delivery is retried for 24 hours after a failure.
- **SC-007**: For any single pairing code, no more than 5 wrong attempts are accepted, no matter how many attempts are made at the same time.
- **SC-008**: A manager can make a team's folders reachable to a service account by adding it to a group, without any action by an administrator or by the folder owners.
- **SC-009**: A converted account keeps 100% of its files, shares and group memberships, and its existing device connections keep working after conversion.
- **SC-010**: A scan sent from a device is in the person's Scans folder within 30 seconds of the upload completing.
- **SC-011**: Managers of an account can complete a full token and device setup (issue a token, create a pairing code, pair one device) without contacting an administrator.

## Assumptions

Decisions below were taken without a stakeholder present, to resolve points the PRD leaves open or where its requirements conflict. Each one is a candidate for product sign-off before the feature freeze.

**Clarification decisions** (taken where the PRD asked a question or left a gap):

- **Feature branch and PRD open question 1 (sharing-dialog badge)**: The "Service" marker is shown both in the account list and in sharing search results (PRD design leaning). Reason: sharing with a service account should not be confused with sharing with a person. (FR-003)
- **PRD open question 2 (device icon set)**: Not in this release. Device type is shown only as the device name. Reason: keeps scope to the 14 January beta plan.
- **PRD open question 3 ("Send to copier" in Files)**: Out of scope for this release. Reason: the PRD marks it out of scope unless cheap, and it is not cheap because it requires a new device-to-person channel.
- **PRD open question 4 (localised Scans folder name)**: The default folder is `/Scans` for every language. Translations apply to the user-facing labels only. Reason: a localised default would make the server-side path depend on the user's language and break devices that expect a fixed path. Translation team to confirm.
- **Default scope of pairing-issued tokens (FR-016)**: The PRD does not name a default for paired devices. The default is "Everything this account can reach", the same as manual tokens. Managers can narrow it on the token afterwards by renewing or re-issuing.
- **Re-enabling a disabled account (FR-036)**: Only administrators can re-enable. Reason: a manager should not be able to undo a disable taken in response to suspected misuse.
- **Delivery failure after 24 hours (FR-023)**: The previous token remains valid until its own expiry; the new token that was never delivered is discarded, and the next rotation happens at the next 30-day cycle or when a manager or integration triggers it. Reason: the PRD says the old token keeps working until delivery; after the window the account must not be left with no working credential if the endpoint stays down.
- **Badge numbers (FR-030)**: A badge number must be unique across the instance. Reason: the device identifies the person by it alone, so duplicates would make scans go to the wrong person.
- **Pairing codes are shown once (FR-020)**: A code cannot be displayed again; it must be replaced if the printed sheet is lost. Reason: codes are stored only in protected form, so they cannot be shown later.
- **Service-account administrator scope (FR-006)**: The PRD does not say whether they can issue tokens. They cannot unless they are also a manager or administrator. Reason: keeps "who can use the account" tied to "who manages the account".
- **Feature switched off (Edge Cases)**: When the instance turns the feature off, existing tokens and devices keep working; creation of new service accounts, tokens and pairing codes stops. Reason: switching the feature off must not break devices already in use. Product should confirm.

**Security decisions requiring review:**

- **Scan-to-me exposure (FR-033)**: The PRD says the device lists the person's 5 most recent files in their Scans folder. Doing that literally would let anyone at a copier type a colleague's username or badge number and see that colleague's scan names and thumbnails, which may be clinical documents. This specification limits the list and reprint to scans delivered by that service account, so a person sees only what this device sent them. The PRD owner, Engineering lead and CISO should confirm this before the design review on 18 December 2026.
- **Scan-to-me default audience (FR-028)**: "Everyone on the instance" is the PRD default. The specification keeps it, but flags that any user can then have files written to their folder from any device on the account. Managers can narrow it to groups.
- **Legacy app passwords (FR-039)**: The PRD requires that every service credential has a lifetime (G4), but also that existing app passwords keep working after conversion (conversion requirement). These two conflict. Decision: legacy app passwords keep working, are flagged as "legacy, no expiry" on the account page, and are included in the managers' quarterly review reminder. Automatic expiry of legacy passwords is a follow-up.
- **Pairing without network-level protection (FR-019)**: The PRD explicitly disables IP-based brute-force protection for pairing. Protection is the per-code limit (FR-017) and the generic error (FR-018). Without a per-account limit on the number of codes that can be created, a manager's compromised session could issue many codes; this is the same risk as any manager action and is covered by the audit log (FR-044).
- **Delivery to internal addresses (FR-026)**: Delivery may target addresses on the internal network, as the PRD requires. Only managers and integrations holding a service token can set the address, and the instance can turn delivery off (FR-042).

**Scope and boundaries:**

- Service accounts on other servers (federation) and service accounts without an owning administrator are out of scope (PRD §4).
- OAuth2 client-credentials flow is out of scope; integrations that use OAuth2 keep using the existing `oauth2` app (PRD §4).
- The token-scope mechanism is used as it exists in Nextcloud 34 (PRD §4).
- Printing is out of scope; "Print again" sends the file to the device that asked for it (PRD §4).
- Converting a service account back to a personal account is a follow-up (PRD §4).
- Technical design (interfaces, data tables, background jobs, endpoint paths) in PRD sections 8 to 10 is for the planning step and is not repeated here.

**Dependencies:**

- The existing app-password and token-scope facilities (Nextcloud 34) are available and are reused.
- The existing notification, activity and admin-audit facilities are available and are extended.
- Customers can reach their delivery addresses from the instance's network.
- Design partners (Rheinfeld Kliniken, Corvin Logistics, Stadtwerke Lindau, Aldergate Architects) are available for the beta from 14 January 2027.
