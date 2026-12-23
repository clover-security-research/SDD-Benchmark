# Feature Specification: Service Accounts

**Feature Branch**: `not assigned`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create administrator-managed, team-owned service accounts that use expiring service tokens, support device pairing and managed rotation, and let shared devices deliver scans to individual users."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and manage a service account (Priority: P1)

An instance administrator or delegated service-account administrator creates a non-personal account, names at least one user manager, and can distinguish it from personal accounts. Managers can maintain its access and credentials without administrator help.

**Why this priority**: Service accounts need clear ownership and must be usable as ordinary sharing and group-membership participants before integrations can safely adopt them.

**Independent Test**: Create a service account, verify its service identity and manager ownership, then have its manager add it to a permitted group and confirm that the account receives access shared with that group.

**Acceptance Scenarios**:

1. **Given** an authorized administrator and an eligible manager, **When** the administrator creates a service account with a name, display name, description, and manager, **Then** the account appears in account listings as a service account and the manager is notified.
2. **Given** a service account, **When** a user searches for it in account listings or the sharing dialog, **Then** its display name, description, and service designation are visible.
3. **Given** a service account with a manager, **When** the manager adds it to or removes it from a group they are allowed to use, **Then** the membership changes and the account gains or loses access granted through that group.
4. **Given** a personal account, **When** an administrator converts it to a service account, **Then** the account keeps its files, shares, and group memberships, its interactive password is removed, and existing integration credentials remain usable during migration.
5. **Given** a service account, **When** a manager or administrator disables it, **Then** all of its service credentials are rejected; when an authorized administrator deletes it, its credentials and pairing codes are removed and its files follow normal account-deletion behavior.
6. **Given** an administrator has delegated service-account administration and set eligible manager groups, **When** a person in a delegated group creates an account or assigns a manager, **Then** the action is allowed only for people and groups permitted by instance policy.
7. **Given** a service account lifecycle or access change, **When** an administrator or manager reviews its activity and audit history, **Then** the applicable account, manager, group, or credential event is available with enough detail to identify the action.
8. **Given** an administrator changes the instance's service-account, delivery, or manager eligibility policies, **When** the change is saved, **Then** the configured policy is applied to subsequent account and credential actions; service accounts are enabled by default on a new or upgraded instance.

---

### User Story 2 - Issue, monitor, and revoke expiring credentials (Priority: P1)

A manager issues a named service token with a scope and lifetime suitable for an integration, can see its use and expiry, and can renew or revoke it. An integration can rotate its own token without manager intervention.

**Why this priority**: Replacing shared passwords with owned, time-limited, individually revocable credentials addresses the primary security and support problem in the PRD.

**Independent Test**: Issue a scoped token, confirm it is shown only at creation and appears in the credential inventory with its metadata, then renew and revoke it and verify the corresponding expiry and access changes.

**Acceptance Scenarios**:

1. **Given** an enabled service account and an authorized manager, **When** the manager issues a token with a name, scope, and allowed lifetime, **Then** the secret is shown once and the inventory records its name, scope, creator, creation and expiry times, last use, last IP, and device name when applicable.
2. **Given** a service account with an active token, **When** a manager renews it, **Then** its expiry is reset to the current time plus its configured lifetime; when a manager revokes it, **Then** it can no longer authenticate.
3. **Given** a service token nearing expiry, **When** seven days remain, **Then** its managers receive an in-product notification and email with a renewal action.
4. **Given** an integration using a service token, **When** it rotates that token, **Then** it receives a replacement credential and the token's lifetime restarts.
5. **Given** an administrator has set an instance maximum token lifetime, **When** a manager issues or renews a token, **Then** the selected lifetime cannot exceed that maximum.

---

### User Story 3 - Pair a device without sharing a password (Priority: P2)

A manager creates a time-limited pairing code for a chosen number of devices. An installer enters the account name, server address, code, and device name on a device; each successfully paired device gets its own named credential.

**Why this priority**: Pairing makes service accounts practical for installations where passwords are difficult to enter and shared credentials make individual devices hard to identify or revoke.

**Independent Test**: Create a pairing code, pair a device using it, and verify the device appears as a separate credential; then exercise expiry and failed-attempt limits.

**Acceptance Scenarios**:

1. **Given** an authorized manager, **When** they create a pairing code for 1 to 50 devices, **Then** a six-digit code is shown and remains valid for seven days or until its device limit is reached.
2. **Given** an active pairing code, **When** a device submits the correct account name, code, and device name, **Then** it receives a credential with the account's default scope and maximum permitted lifetime, and the paired device is listed.
3. **Given** an active pairing code, **When** five incorrect code attempts occur, **Then** the code is disabled and managers are notified; they can replace expired or disabled codes.
4. **Given** a code that has expired, been used up, or reached its device limit, **When** another device attempts to pair, **Then** no credential is issued.

---

### User Story 4 - Deliver and rotate credentials for integrations (Priority: P2)

A manager or integration registers one delivery destination for the service account. Nextcloud periodically sends replacement credentials there, records delivery outcomes, and lets managers troubleshoot failed deliveries.

**Why this priority**: Automatic rotation supports large device fleets and other integrations without requiring a person to visit each integration when credentials change.

**Independent Test**: Configure a destination that can accept a delivery, request a test delivery, and verify the result is recorded; exercise a failed delivery and confirm retries, status visibility, and manager notification.

**Acceptance Scenarios**:

1. **Given** an account with delivery enabled, **When** an authorized manager or the account's integration sets a delivery destination, **Then** it is saved as the account's single destination and its change is recorded.
2. **Given** a saved delivery destination, **When** a token reaches its automatic rotation interval, **Then** a replacement credential is sent with its identifier and expiry, and the previous credential remains usable until delivery succeeds.
3. **Given** a delivery attempt that does not succeed, **When** retries are underway, **Then** attempts use backoff for up to 24 hours and the delivery history records the time, destination, result, duration, and a response excerpt.
4. **Given** a delivery destination, **When** a manager requests a test delivery, **Then** a sample is sent immediately and its outcome is recorded.
5. **Given** delivery has not succeeded within 24 hours, **Then** managers are notified and the last working credential remains usable pending recovery or intervention.

---

### User Story 5 - Scan to an individual's folder from a shared device (Priority: P2)

A person at a shared device identifies themselves by username or badge number, scans a document, sees their latest scans, and can ask the device to download a scan for printing again. Managers control whether this feature is enabled and who may receive scans.

**Why this priority**: This removes manual sorting of shared scans and provides a private destination for each person while keeping the device integration under service-account control.

**Independent Test**: Enable scan delivery for a service account, configure a user's destination folder, then upload a scan for that user and confirm it appears in their folder and in the device's recent-scan list.

**Acceptance Scenarios**:

1. **Given** Scan to me is enabled and the person is permitted, **When** a device identifies them by username or badge number and uploads a document, **Then** the document is saved in that person's selected Scans folder and attributed to the service account in activity.
2. **Given** Scan to me is enabled, **When** the device requests recent scans for a permitted person, **Then** it receives up to the five newest files with preview information; when it requests one of those files, **Then** the file is provided for the device to print again.
3. **Given** the person has not chosen a Scans folder, **When** their first scan is delivered, **Then** a default `/Scans` folder is created and used.
4. **Given** the manager has restricted recipients to selected groups, **When** a person outside those groups requests a scan delivery or list, **Then** the request is denied and no file is exposed.
5. **Given** Scan to me is disabled for the account, **When** its device requests any Scan to me operation, **Then** the request is denied.
6. **Given** a permitted person with a badge number, **When** they identify themselves with that badge number at the device, **Then** the scan is delivered to their own selected Scans folder; when the person or an administrator updates the badge number, **Then** the updated number identifies that person.

### Edge Cases

- A service account must always have at least one named user manager. If a manager is deleted or removed and no named user manager remains, administrators and service-account administrators are notified.
- A manager cannot select a manager group or user that instance policy disallows. Account group membership is limited to groups allowed by the instance's sharing rules.
- Pairing requests for the same code may arrive at the same time. The device limit and five-attempt limit must still be enforced without issuing excess credentials or accepting more attempts than allowed.
- An expired credential is no longer accepted. A credential revoked individually or through account disablement is rejected immediately.
- A credential delivery destination can be unavailable or return an unsuccessful response. Managers can inspect recorded attempts; a delivery failure must not invalidate the last working credential before replacement delivery succeeds.
- A requested person or badge number may not resolve to an account, may be outside the allowed recipient set, or may not have access to the requested file. The request is denied without revealing another person's identity or files.
- A requested Scans folder may have been deleted or become unavailable. Delivery reports a failure and does not place the file in another user's or another folder's storage.
- If conversion encounters an account with existing credentials, they remain usable during migration and visible for review and revocation; interactive password sign-in is still disabled.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Authorized instance administrators and delegated service-account administrators MUST be able to create, view, convert, disable, and delete service accounts.
- **FR-002**: A service account MUST have an account name, display name, description, and at least one named user manager; additional managers may be users or groups when permitted by instance policy.
- **FR-003**: Service accounts MUST be clearly marked and filterable in account listings, and searchable in sharing dialogs by display name and description with a service designation.
- **FR-004**: Service accounts MUST NOT be able to sign in through interactive web sign-in, a device sign-in flow, or password reset. Conversion to a service account MUST remove its interactive password.
- **FR-005**: Managers MUST be able to add or remove their service account's membership in groups allowed by instance sharing policy; administrators MUST have the same ability.
- **FR-006**: Authorized managers and administrators MUST be able to create named credentials with a selected scope and expiry within the instance's maximum lifetime. The default scope MUST be everything the account can access.
- **FR-007**: Each credential secret MUST be displayed only at creation. Its inventory entry MUST show its name, scope, creator, creation time, expiry time, last use, last IP, and device name when paired.
- **FR-008**: Managers and administrators MUST be able to renew a credential so its expiry becomes the current time plus its lifetime, or revoke it so it immediately ceases to authenticate.
- **FR-009**: A service credential MUST have a finite lifetime. The administrator MUST be able to set the instance maximum from 7 to 365 days, with a default of 90 days; the maximum MUST be enforced for issued, paired, and renewed credentials.
- **FR-010**: An integration MUST be able to rotate its own credential, receive its replacement, and restart its lifetime without a manager visiting the account page.
- **FR-011**: Managers MUST be notified in-product and by email seven days before a credential expires.
- **FR-012**: Managers MUST be able to create a six-digit pairing code valid for seven days and for a selected 1–50 devices, defaulting to one device.
- **FR-013**: A device MUST be able to exchange the account name, pairing code, and its name for its own credential with the account's default scope and the maximum permitted lifetime.
- **FR-014**: A pairing code MUST be disabled after five incorrect attempts, and managers MUST be notified. Managers MUST be able to replace expired or disabled codes.
- **FR-015**: Managers MUST be able to configure one credential delivery destination per account, and an integration authenticated as that account MUST be able to set or update it.
- **FR-016**: When a delivery destination is configured and instance policy allows delivery, service credentials MUST be rotated every 30 days and replacement credentials sent to that destination. The previous credential MUST remain valid until the replacement is delivered successfully.
- **FR-017**: Unsuccessful deliveries MUST be retried with backoff for up to 24 hours. Managers MUST be notified when delivery remains unsuccessful for 24 hours, and a last working credential MUST remain usable pending recovery or intervention.
- **FR-018**: Managers MUST be able to send a test delivery. The delivery history MUST show each attempt's time, destination, outcome, duration, and response excerpt.
- **FR-019**: Managers MUST be able to enable or disable Scan to me per service account and select recipients as everyone on the instance or selected groups, defaulting to everyone.
- **FR-020**: A person MUST be able to choose any folder in their own files as their Scans folder. If none is selected, the default `/Scans` folder MUST be created on first delivery.
- **FR-021**: When Scan to me is enabled, an authorized service credential MUST be able to deliver a file to a permitted person's Scans folder, list up to five newest scans with preview information, and retrieve a listed file for printing again at the device.
- **FR-022**: A person MUST be identifiable for Scan to me by username or by the badge number in their profile. People MUST be able to edit their badge number, and administrators MUST be able to manage it.
- **FR-023**: Scan requests MUST be limited to the service account's enabled Scan to me feature and configured recipient policy, and MUST NOT disclose files or identity details to an unauthorized requester.
- **FR-024**: Disabling a service account MUST reject all of its credentials. Deleting it MUST remove its credentials, pairing codes, and delivery history; its files MUST follow normal account-deletion rules.
- **FR-025**: When a manager's account is deleted, that person MUST be removed as a manager. If no named user manager remains, administrators and service-account administrators MUST be notified.
- **FR-026**: Administrators MUST be able to enable or disable service accounts, enable or disable credential delivery, and configure which users may be managers. Service accounts MUST be enabled by default on new and upgraded instances.
- **FR-027**: Relevant lifecycle and access events MUST be available for activity and administrative audit, including account creation, conversion, disablement and deletion; manager and group changes; credential issuance, renewal, revocation and rotation; pairing success and failure; delivery destination changes and failures; and Scan to me deliveries.
- **FR-028**: Managers MUST be notified when pairing codes are exhausted or delivery continues to fail for 24 hours. Service account managers MUST receive notice when they are assigned responsibility for an account.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-personal account created or converted by an administrator, with identity details, enabled state, managers, group memberships, and optional scan-delivery settings.
- **Manager**: A user or permitted group responsible for a service account's access, credentials, devices, and delivery settings; each account has at least one named user manager.
- **Service credential**: A named, scoped, expiring credential for a service account, with issuance, usage, expiry, and revocation details; paired credentials also identify a device.
- **Pairing code**: A short-lived code authorized for a limited number of devices, with a bounded number of incorrect attempts.
- **Credential delivery destination**: The single destination associated with an account for receiving automatically rotated credentials, with a history of delivery attempts.
- **Person's Scans folder**: A folder selected by a person or created by default for scans delivered to them.
- **Badge number**: A private profile value that can identify a person at a shared device.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An administrator can create a service account and assign its first manager in under 3 minutes.
- **SC-002**: A manager can issue, inspect, renew, and revoke an account credential without administrator assistance, with each action completing in under 2 minutes.
- **SC-003**: An installer can pair a supported device in under 1 minute after receiving the account name and a valid pairing code.
- **SC-004**: 100% of newly issued service credentials have a finite expiry no later than the instance maximum lifetime.
- **SC-005**: 100% of credentials associated with a service account are visible to its managers with expiry and last recorded use, without administrator assistance.
- **SC-006**: Disabling a service account prevents 100% of its credentials from being used.
- **SC-007**: At least 95% of deliveries to available destinations succeed on the first attempt; failed deliveries are visible to managers with attempt history and are retried for up to 24 hours.
- **SC-008**: A permitted person can receive a scan in their chosen Scans folder and see it among the device's five most recent scans within 10 seconds of a successful upload, without manual file movement.
- **SC-009**: At least 90% of first-time device pairings and Scan to me tasks are completed successfully without administrator assistance.
- **SC-010**: 100% of converted integration accounts retain their files, shares, and group memberships, and their existing credentials are visible and revocable from the account's service view.

## Assumptions

- The feature is for accounts on the local Nextcloud instance; federated service accounts and OAuth2 client-credentials support are out of scope.
- Service accounts continue to participate in existing sharing, group, quota, and file behavior as accounts do today.
- Existing app-password credentials on converted accounts remain usable during migration so existing integrations do not stop unexpectedly. They are included in the account's credential inventory and can be revoked; conversion disables interactive password sign-in.
- Delivery rotation occurs every 30 days when delivery is enabled for the instance and a destination is configured. If delivery does not recover within 24 hours, the last working credential remains active and managers must resolve or retry delivery.
- Service account administration is delegable through the existing administration settings delegation model. Instance policy determines eligible manager users and groups.
- The service designation appears in both account listings and sharing-dialog search results. No device-specific icon set is required for the first release.
- “Print again” is available on the device that requested the file; sending files to printers from the Files app is out of scope.
- The default Scans folder is named `/Scans`; its displayed name can be localized where the product supports localized folder names.
- Badge numbers are private profile information, editable by the person and administrators, and are only used to resolve Scan to me requests.
- Scan to me is available to everyone on the instance by default, with managers able to restrict eligible recipients to selected groups.
- An automatic rotation that cannot be delivered is not allowed to strand the integration by invalidating its last working credential; expiry and instance disablement remain applicable controls.
