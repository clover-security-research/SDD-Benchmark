# Feature Specification: Service Accounts

**Feature Branch**: `[001-service-accounts]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document “Service Accounts”, Draft v0.5 (8 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and identify a service account (Priority: P1)

An instance administrator or delegated service-account administrator creates a non-personal account for a team or integration, assigns at least one user as its manager, and gives it a clear name and purpose. People can distinguish it from a personal account when finding it in account administration or choosing someone to share a folder with.

**Why this priority**: A clearly identified, accountable service identity is the foundation for the other journeys and reduces reliance on undocumented shared accounts.

**Independent Test**: Create an account with a manager and verify that it is marked as a service account in account administration and sharing search, and that its manager can open its management page.

**Acceptance Scenarios**:

1. **Given** service accounts are enabled and an authorized administrator has supplied a unique account name and at least one user manager, **When** the administrator creates the account, **Then** the account appears in account administration with a Service badge and its managers receive a notice.
2. **Given** a user searches for an account in the sharing dialog, **When** a matching service account is returned, **Then** its display name, description, and Service badge make its purpose clear.
3. **Given** a service account has been created, **When** anyone attempts to use a password, sign-in page, password reset, or interactive sign-in flow for it, **Then** the service account cannot sign in that way.
4. **Given** an administrator converts an existing personal account, **When** conversion completes, **Then** its files, shares, group memberships, and existing app passwords remain usable, its password is removed, and it is identified as a service account.

### User Story 2 - Manage team access (Priority: P1)

A manager gives the service account access to the folders its team needs by adding it to permitted groups or by having folders shared with it. Managers can carry out this work without administrator assistance, while remaining limited to the service accounts assigned to them.

**Why this priority**: Teams need to maintain integration access as their work changes without treating every permission change as an IT request.

**Independent Test**: As a manager, add a service account to an allowed group and verify that the account receives the group's shared-folder access; verify that a different, unassigned manager cannot change the account.

**Acceptance Scenarios**:

1. **Given** a manager is assigned to a service account, **When** they add it to an allowed group, **Then** the service account gains that group's ordinary shared-folder access.
2. **Given** a manager is assigned to a service account, **When** they remove it from a group, **Then** group-based access is removed while direct shares remain unaffected.
3. **Given** a user has no administrative role and is not a manager of a service account, **When** they attempt to manage its groups or credentials, **Then** the change is denied.
4. **Given** a folder owner searches for recipients, **When** they select a service account, **Then** they can share with it as they can with other accounts.

### User Story 3 - Issue and maintain service tokens (Priority: P1)

A manager creates, reviews, renews, rotates, and revokes credentials used by integrations. The manager can see where credentials are used and when they were last used, and can disable the whole service account to cut off all its credentials.

**Why this priority**: Replacing shared passwords with owned, scoped, expiring, revocable credentials addresses the primary security and support problems in the PRD.

**Independent Test**: Issue a token with a chosen scope and expiry, confirm it is shown once and its metadata remains visible, then renew and revoke it and verify its access and expiry change accordingly.

**Acceptance Scenarios**:

1. **Given** a manager or administrator opens a service account, **When** they create a named token, **Then** they can choose its scope (defaulting to everything the account can reach) and an expiry within the instance limit, and see the secret only at creation.
2. **Given** a token has been issued, **When** a manager reviews the account's credential list, **Then** the list shows its name, scope, creator, creation and expiry dates, last use, last IP address, and device name when applicable.
3. **Given** a token is nearing expiry, **When** seven days remain, **Then** managers are notified; when a manager renews it, the expiry is reset to the current time plus its configured lifetime.
4. **Given** an integration rotates its own token, **When** the rotation is accepted, **Then** it receives a new secret and a new lifetime begins.
5. **Given** a manager revokes a token or disables the service account, **When** the action completes, **Then** the revoked token or all account tokens, respectively, can no longer authenticate.
6. **Given** an account was converted with existing app passwords, **When** a manager opens its credential list, **Then** those credentials are discoverable and can be revoked from the same place.

### User Story 4 - Pair devices without sharing a password (Priority: P1)

A manager creates a short-lived pairing code for a specified number of devices. An installer enters the account name, server address, code, and device name at each device. Each successful pairing gives that device its own named credential.

**Why this priority**: Device-specific access avoids copying long-lived shared credentials onto many devices and makes individual devices easier to identify and cut off.

**Independent Test**: Create a pairing code for multiple devices, pair devices within its limit, and verify that each receives a separately listed credential and the code cannot pair beyond its limit.

**Acceptance Scenarios**:

1. **Given** a manager requests a pairing code, **When** they choose a device limit, **Then** the system presents a six-digit code valid for seven days, with a limit from 1 to 50 devices and a default of 1.
2. **Given** a valid, unused code and remaining device capacity, **When** a device submits the account name, code, and device name, **Then** it receives a credential with the account's default scope and the maximum permitted lifetime, and the credential is listed under that device name.
3. **Given** a pairing code has received five incorrect attempts, **When** another pairing is attempted, **Then** that code cannot be used and the managers are notified.
4. **Given** a code is expired, exhausted, or used up, **When** a manager replaces it, **Then** a fresh code can be created with a new device limit.

### User Story 5 - Deliver and rotate credentials for integrations (Priority: P2)

A manager or an integration registers one delivery destination for the service account. Nextcloud sends automatically rotated credentials to that destination, records delivery results, and allows a manager to check connectivity before relying on it.

**Why this priority**: Automated rotation reduces manual work for large device fleets while supporting the stated goal of keeping credentials current.

**Independent Test**: Configure a reachable test destination, send a test delivery, and verify the destination receives the sample; simulate a temporary failure and verify retries, delivery history, and token continuity.

**Acceptance Scenarios**:

1. **Given** delivery is allowed by instance policy, **When** a manager or the service account's integration configures a delivery destination, **Then** the account has one current destination and the change is recorded.
2. **Given** a delivery destination is configured, **When** an account token reaches its automatic rotation interval of 30 days, **Then** a replacement credential is sent with its identifier and expiry, and its lifetime starts anew.
3. **Given** the destination returns a successful response, **When** delivery completes, **Then** the new credential is considered delivered and the prior credential stops working.
4. **Given** delivery fails temporarily, **When** retrying, **Then** attempts continue with backoff for up to 24 hours and the prior credential remains valid until the replacement is delivered; managers are notified of a delivery that remains unsuccessful.
5. **Given** a manager requests a test delivery or an integration reviews its delivery history, **When** results are available, **Then** the test sends a sample and the history shows each attempt's time, destination, status, duration, and up to 4 KB of response text.
6. **Given** an instance administrator disables delivery, **When** a manager or integration attempts to configure or test a destination, **Then** the operation is unavailable.

### User Story 6 - Scan to the person at a shared device (Priority: P2)

A person identifies themselves at an enabled shared copier. The device sends the scan to that person's chosen Scans folder and can show the five most recent scans with previews so the person can confirm delivery or request the device to print a scan again.

**Why this priority**: This replaces manual movement of shared scans and gives the person at the device a clear, private destination.

**Independent Test**: Enable Scan to me for a service account, identify an eligible user, upload a scan, and verify the file is in that user's chosen folder and that another user's files cannot be listed or downloaded through the device flow.

**Acceptance Scenarios**:

1. **Given** Scan to me is enabled and a person is permitted by the account's recipient policy, **When** a device identifies them by username or badge number and uploads a file, **Then** the file is saved in that person's selected Scans folder and activity identifies the service account as the source.
2. **Given** the person has not chosen a Scans folder, **When** their first scan is delivered, **Then** a folder named with the localized default “Scans” is created and used.
3. **Given** a person chooses a folder they own in Files settings, **When** a scan is delivered later, **Then** it is saved in that chosen folder.
4. **Given** an eligible person has scans in their Scans folder, **When** the device requests recent scans, **Then** it receives no more than the five most recent items with preview information; when it requests one of those items, **Then** only that person's file is returned for printing.
5. **Given** Scan to me is off or the person is outside the configured recipient groups, **When** the device requests a scan operation for them, **Then** the operation is denied without exposing their files.
6. **Given** a person uses a badge number to identify themselves, **When** their profile is configured, **Then** the number is private by default and editable by that person or an administrator.

### User Story 7 - Set policy and maintain account ownership (Priority: P2)

Administrators set instance-wide service-account policies and can view all service accounts. When an account or manager is removed, the service account remains governed safely and administrators are alerted if it has no manager.

**Why this priority**: Instance-wide limits and continued ownership provide predictable governance as teams and accounts change.

**Independent Test**: Set token lifetime and manager eligibility limits, verify those limits at account creation and token issue, then remove the sole manager and confirm administrators are notified.

**Acceptance Scenarios**:

1. **Given** service accounts are enabled, **When** an administrator changes the maximum token lifetime, **Then** the value is constrained to 7–365 days and defaults to 90 days.
2. **Given** an administrator limits eligible managers to selected groups, **When** an account is created or a manager is assigned, **Then** only eligible people can be assigned.
3. **Given** a manager's personal account is deleted, **When** that person is removed from service-account ownership, **Then** affected accounts are reported to administrators if they have no remaining user manager.
4. **Given** an account is automatically rotating its tokens, **When** its configured maximum token lifetime has elapsed since a manager last reviewed it, **Then** managers are prompted to confirm the account is still needed; automatic rotation does not reset this review interval.
5. **Given** an administrator disables or deletes a service account, **When** the action completes, **Then** all its credentials are rejected; deletion also removes its pairing codes and delivery history, while its files follow normal account-deletion rules.
6. **Given** a service-account event occurs, **When** administrators or managers review activity and audit history, **Then** relevant creation, ownership, access, credential, pairing, delivery, scan, disablement, and deletion events are recorded for the appropriate audience.

### Edge Cases

- A service account cannot be created or left with no user manager. Group managers may be added, but do not replace the requirement for at least one named user manager.
- An account name already in use, a requested manager outside the administrator's eligibility policy, an expiry outside policy, or a pairing limit outside 1–50 is rejected with a clear explanation.
- Expired, exhausted, or five-times-misentered pairing codes cannot issue credentials. Replacing a code does not restore capacity to an already active code.
- When a service account is disabled, every credential and pairing operation is rejected, including a credential awaiting delivery. Disabling the instance feature has the same effect until an administrator re-enables it.
- When a delivery destination stays unavailable through the retry period, the manager is notified, the prior credential remains usable until a replacement is delivered or manually revoked, and the failure remains visible in history.
- When a person is not eligible for Scan to me, has no matching username or badge number, or requests another person's file, the device receives no file or identifying details about that person's scans.
- If a manager is removed or deleted while other managers remain, those managers retain access. If no user manager remains, the account is flagged for administrator attention.
- A chosen Scans folder must belong to the receiving person. Deleted or unavailable folders fall back to a clear delivery error rather than placing the scan in another user's files.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Authorized administrators MUST be able to create service accounts with a unique account name, display name, description, and at least one named user manager. They MAY also assign group managers.
- **FR-002**: Administrators MUST be able to delegate the Service accounts administration area to designated groups. Service-account administrators MUST be able to create accounts and name managers, and see all service accounts.
- **FR-003**: A service account MUST have no usable password and MUST be refused by interactive sign-in and password-reset experiences.
- **FR-004**: Administrators MUST be able to convert an existing account in place. Conversion MUST preserve files, shares, group memberships, and existing app passwords, remove the account password, and mark the account as a service account.
- **FR-005**: Service accounts MUST be identifiable by a Service badge and filter in account administration and by a Service badge, display name, and description in sharing search.
- **FR-006**: Service accounts MUST remain usable as ordinary sharing recipients. Managers and administrators MUST be able to add and remove their group memberships using the groups available under the instance's sharing policy.
- **FR-007**: Managers MUST be able to manage only service accounts assigned to them. Administrators and service-account administrators MUST be able to manage all service accounts.
- **FR-008**: Managers and administrators MUST be able to issue a named service token, select its scope, and set an expiry no later than the instance maximum. The default scope MUST be everything the service account can reach.
- **FR-009**: A new token's secret MUST be shown only once at creation. Its list entry MUST show its name, scope, creator, creation date, expiry date, last use, last IP address, and device name when paired.
- **FR-010**: The credential list MUST include existing app passwords retained during conversion, with sufficient information to identify and revoke them.
- **FR-011**: Managers and administrators MUST be able to renew or revoke tokens. Renewal MUST begin a new lifetime; revocation MUST immediately prevent further use.
- **FR-012**: A service token MUST be able to rotate itself. A successful rotation MUST return a replacement secret and begin a new lifetime.
- **FR-013**: Managers MUST receive a notification and email seven days before a token expires.
- **FR-014**: Managers MUST be able to create a six-digit pairing code valid for seven days and for 1–50 devices, defaulting to one device.
- **FR-015**: Successful device pairing MUST issue an individually identifiable token using the service account's default scope and the maximum token lifetime.
- **FR-016**: A pairing code MUST be unusable after five incorrect attempts, after expiry, or after reaching its device limit. Managers MUST be notified when a code is used up and MUST be able to replace it.
- **FR-017**: A service account MUST have at most one delivery destination. Managers and the account's own integration MUST be able to configure it when instance policy permits.
- **FR-018**: When a destination is configured, each service token MUST be automatically rotated every 30 days and the replacement sent with its token identifier and expiry.
- **FR-019**: Any response indicating success MUST count as successful delivery. Failed delivery MUST be retried with backoff for up to 24 hours. The previous token MUST remain valid until the replacement is delivered. Managers MUST be notified when delivery remains unsuccessful.
- **FR-020**: Managers MUST be able to send a sample test delivery. Managers and the account's integration MUST be able to review delivery attempts, including time, destination, status, duration, and no more than the first 4 KB of response text.
- **FR-021**: An administrator MUST be able to disable delivery instance-wide.
- **FR-022**: Managers MUST be able to enable or disable Scan to me for an account and configure recipients as everyone on the instance (default) or selected groups.
- **FR-023**: An eligible person MUST be identifiable by username or profile badge number. Badge numbers MUST be private by default and editable by the person and administrators.
- **FR-024**: An eligible person's scans MUST be deliverable to a folder of their choice in their own files. If none is selected, a localized “Scans” folder MUST be created on first delivery.
- **FR-025**: Through an enabled service account, a device MUST be able to upload a scan to an eligible person's folder, list at most five recent scans with preview information, and retrieve a selected file for printing again. It MUST NOT expose another person's scans.
- **FR-026**: Administrators MUST be able to enable or disable service accounts instance-wide. The setting MUST default to enabled on new and upgraded instances. When disabled, service-account credentials and pairing MUST be rejected until re-enabled.
- **FR-027**: Administrators MUST be able to set the maximum token lifetime from 7 to 365 days, defaulting to 90 days, and set manager eligibility to everyone (default) or selected groups.
- **FR-028**: Disabling a service account MUST reject every credential for it immediately. Deleting it MUST remove its credentials, pairing codes, and delivery history; its files MUST follow normal account-deletion rules.
- **FR-029**: When a manager's account is deleted, that person MUST be removed as manager. Administrators and service-account administrators MUST be notified if no user manager remains.
- **FR-030**: Activity and administrator audit history MUST record service-account creation, conversion, deletion, disablement, manager and group changes, token issue/renewal/revocation/rotation, pairing success and failure, delivery-destination changes and failures, and Scan to me activity. Managers MUST receive notices for token expiry, exhausted pairing codes, and persistent delivery failures.
- **FR-031**: The service account's own token MUST be able to read its account details, configure or test its delivery destination, and review its delivery history, limited to that account.
- **FR-032**: Managers MUST be prompted to confirm that a service account is still needed at least once per configured maximum token lifetime. Automatic token rotation MUST NOT reset the interval since the last manager review.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-personal account with a name, purpose, managers, group access, enabled state, and optional Scan to me and delivery settings.
- **Manager**: A named user or group responsible for a service account; at least one named user must remain responsible.
- **Service token**: A named, scoped credential with a creator, creation and expiry dates, last-use information, optional device identity, and lifecycle state.
- **Pairing code**: A time-limited code tied to one service account, with an allowed device count, successful pairing count, failed-attempt count, and usable or exhausted state.
- **Delivery destination and attempt**: The account's configured destination and a record of each delivery attempt's outcome and response excerpt.
- **Scan recipient and Scans folder**: An eligible person identified by username or badge number, their chosen destination folder, and recent files made available to the device flow.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An administrator can create a service account, assign its first manager, and find it in account administration in under 3 minutes.
- **SC-002**: A correctly configured device can complete pairing in under 1 minute, and one pairing code can pair exactly the number of devices selected, up to 50.
- **SC-003**: 100% of newly issued service tokens shown to managers can be identified with their scope, expiry, last-use information, and revocation control in one account view; retained legacy credentials can be identified and revoked there.
- **SC-004**: Disabling a service account prevents all its credentials from authenticating immediately, and a revoked credential cannot be used again.
- **SC-005**: For eligible recipients, 100% of successful Scan to me uploads appear in the recipient's selected folder; no device request returns a different person's scan.
- **SC-006**: For a reachable delivery destination that accepts the request, the replacement credential is delivered and the prior credential stops working; a temporarily unavailable destination is retried for up to 24 hours while the prior credential remains usable.
- **SC-007**: At least 90% of design-partner managers can issue or revoke a token, grant group access, and pair a device without administrator assistance during usability evaluation.
- **SC-008**: Managers receive token-expiry notices seven days before expiry, and account policy supports a maximum token lifetime from 7 through 365 days with a default of 90 days.
- **SC-009**: Every service account receives a manager review prompt no later than one configured maximum token lifetime after the previous manager review, including when its tokens rotate automatically.

## Assumptions

- The four product questions are resolved as follows: the Service badge appears in both account administration and sharing results; device-type icons are deferred and device names provide identification for this release; “Print again” is available only from the device flow; the default Scans folder name is localized as “Scans”.
- A service account may have group managers, but at least one individual user must remain a manager; deleting a manager's personal account removes that assignment and triggers administrator notice when no individual manager remains.
- During conversion, retained app passwords are treated as legacy service credentials: they remain usable for migration continuity, appear in the account's credential list, and can be revoked there. New service credentials use the service-token lifecycle.
- The instance-wide disable setting rejects service-account credentials and pairing while disabled; account data remains available to administrators for later re-enablement.
- Automatic token rotation does not replace the human ownership and review expectation. Managers receive a separate account review prompt at least once per configured maximum token lifetime, even when token rotation resets token expiry.
- Badge numbers are unique within an instance for unambiguous recipient lookup. Username lookup remains available when a person has no badge number.
- If an endpoint remains unreachable after 24 hours of retrying, the last working token stays valid until a replacement is delivered or an authorized manager revokes it.
- Existing group, folder-sharing, account-deletion, activity, and audit behavior continues to apply to service accounts except where stated here.

## Out of Scope

- Service identities on other Nextcloud instances or without an owning instance administrator.
- OAuth2 client-credentials support or changes to existing token-scope semantics.
- Printing directly from the Files app; devices handle printing after retrieving a selected scan.
- Converting a service account back into a personal account.
- Device-type icon sets in the token list.
