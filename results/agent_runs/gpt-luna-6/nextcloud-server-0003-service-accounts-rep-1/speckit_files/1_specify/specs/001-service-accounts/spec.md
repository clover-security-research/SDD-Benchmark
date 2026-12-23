# Feature Specification: Service Accounts

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Add administrator-created service accounts managed by named owners, with expiring and revocable credentials, device pairing, managed credential delivery and rotation, and optional scan-to-person workflows."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Establish a managed service account (Priority: P1)

An administrator creates a non-personal account for an integration, names at least one responsible user, and can identify the account as a service account. A manager can take care of the account without receiving administrator privileges. An existing technical account can be converted while keeping its files and access relationships.

**Why this priority**: Managed ownership and a distinct account type address the core problem of shared, unowned accounts and provide the basis for all other service-account workflows.

**Independent Test**: Create a service account, assign an ordinary user as manager, and confirm the account is identifiable in account and sharing searches while the manager can manage it without administrator access.

**Acceptance Scenarios**:

1. **Given** an authorized administrator and a permitted manager, **When** the administrator creates a service account with a name, display name, description, and manager, **Then** the account is created without a password, the manager is notified, and the account is marked as a service account.
2. **Given** a converted personal account, **When** an administrator converts it to a service account, **Then** its files, shares, group memberships, and existing app-password credentials remain available, its password is removed, and interactive sign-in is refused.
3. **Given** a manager who is not an administrator, **When** they open their managed account, **Then** they can manage its permitted settings and credentials but cannot administer unrelated accounts.
4. **Given** a service account, **When** a user searches for it in account management or a sharing dialog, **Then** the result identifies it as a service account and can be found by its display name or description.
5. **Given** an administrator or delegated service-account administrator, **When** they open service-account management, **Then** they can see all service accounts; a service account cannot be created unless at least one individually named manager satisfies instance policy.
6. **Given** a user who can share a folder, **When** they choose a service account as a share recipient, **Then** the folder can be shared with it like any other account.

---

### User Story 2 - Manage access and service credentials (Priority: P1)

A manager gives the service account access to the groups and folders it needs, issues credentials with a name, scope, and expiry, and can review, renew, or revoke those credentials from the account. Administrators can perform the same management tasks.

**Why this priority**: Integrations need usable access without shared passwords, and the people responsible for them need a direct way to maintain that access.

**Independent Test**: As a manager, add the account to a permitted group, issue a scoped credential, review its details, renew it, and revoke it; verify that revocation stops its use.

**Acceptance Scenarios**:

1. **Given** a manager or administrator, **When** they add or remove a service account from a group using the available group picker, **Then** the account's group access changes accordingly.
2. **Given** a manager, **When** they review the account's access, **Then** they can see folders shared directly with it and its group memberships.
3. **Given** a service account with access to files, **When** its manager issues a credential, **Then** they can name it, choose its access scope (defaulting to everything the account can reach), choose an expiry within instance policy, and see the secret only at creation.
4. **Given** an issued credential, **When** a manager views the credential list, **Then** it shows its name, scope, creator, creation and expiry dates, last use, last IP address, and device name when applicable.
5. **Given** an active credential, **When** its manager renews it, **Then** its expiry is reset to the current time plus its configured lifetime; **when** they revoke it, **then** it can no longer be used.
6. **Given** an integration using its service credential, **When** it rotates that credential through the existing supported rotation flow, **Then** it receives a replacement credential with a new lifetime.
7. **Given** an account with a delivery URL and automatic rotation enabled, **When** a credential reaches its scheduled rotation, **Then** the replacement is delivered and the previous credential remains valid until delivery succeeds.

---

### User Story 3 - Pair a device without sharing a password (Priority: P2)

A manager creates a short-lived pairing code for a defined number of devices. An installer enters the account name and code on a device, which receives an individual credential identified by its device name.

**Why this priority**: Pairing replaces passwords typed into shared devices and lets managers revoke or identify a single device credential.

**Independent Test**: Create a pairing code for one device, pair a device using the correct details, and verify that it receives a credential listed under its device name. Also verify expiry, attempt, and device-count limits.

**Acceptance Scenarios**:

1. **Given** a manager or administrator, **When** they create a pairing code, **Then** it is six digits, valid for seven days, and permits the selected number of devices from one to fifty (default one).
2. **Given** an unexpired code with remaining device capacity, **When** an installer enters the account name, code, and device name correctly, **Then** the device receives a credential with the account's default scope and maximum permitted lifetime.
3. **Given** a code, **When** five incorrect attempts are made, **Then** the code is invalidated and managers are notified.
4. **Given** a code that is expired, exhausted, or at its device limit, **When** another pairing request is made, **Then** no credential is issued; parallel requests cannot exceed the configured device limit.
5. **Given** a used-up or expired code, **When** a manager replaces it, **Then** a new code can be used under the same pairing limits.

---

### User Story 4 - Deliver and rotate credentials for integrations (Priority: P2)

A manager or an integration configures one destination for replacement credentials. The service account's credentials rotate automatically on schedule, delivery attempts are retried, and managers can inspect delivery results or send a test delivery.

**Why this priority**: Centralized rotation prevents long-lived credentials while avoiding manual updates across devices managed by an integration hub.

**Independent Test**: Configure a destination, trigger a test delivery, and verify its result is visible. Simulate a temporary delivery failure followed by recovery and verify retries occur and the old credential remains usable until successful delivery.

**Acceptance Scenarios**:

1. **Given** delivery is enabled for the instance, **When** a manager or the service account's integration sets a destination, **Then** one destination is saved for that account and can be tested immediately.
2. **Given** a configured destination, **When** a credential is due for automatic rotation, **Then** its replacement is sent with the credential identifier and expiry, and the replacement's lifetime starts at rotation.
3. **Given** a destination returns a successful response, **When** delivery is attempted, **Then** the attempt is recorded as successful.
4. **Given** a destination fails to accept delivery, **When** retries are scheduled, **Then** attempts use backoff for up to 24 hours and the previous credential remains valid until delivery succeeds.
5. **Given** one or more delivery attempts, **When** a manager or authorized integration views the delivery history, **Then** each record includes the time, destination, response status, duration, and no more than the first 4 KB of response content.
6. **Given** instance-wide delivery is disabled, **When** an account or integration attempts to configure or use automatic delivery, **Then** delivery is unavailable.
7. **Given** an integration authenticated as a service account, **When** it views its own account details, delivery settings, or delivery history, **Then** it can access only that account's information and can test or update its own destination.

---

### User Story 5 - Scan into a person's own files (Priority: P2)

A person at a shared device identifies themselves, scans a document through a service account, and receives it in their chosen Scans folder. They can confirm recent scans on the device and retrieve one to print again.

**Why this priority**: This replaces shared scan buckets and manual file movement with a direct, personal delivery flow.

**Independent Test**: Enable Scan to me, permit a test person, and use a device credential to upload a file for that person. Verify the file arrives in the chosen folder and can be listed and retrieved, while an ineligible person cannot access the flow.

**Acceptance Scenarios**:

1. **Given** Scan to me is enabled for a service account, **When** its manager selects who may receive scans, **Then** they can choose everyone on the instance or selected groups.
2. **Given** a permitted person identifies themselves by username or profile badge number, **When** a device submits a scan using the service account, **Then** the file is saved in that person's selected Scans folder and attributed to the service account in activity.
3. **Given** a person has not selected a Scans folder, **When** their first scan is delivered, **Then** a default `/Scans` folder is created and used.
4. **Given** a person has a selected folder in their own files, **When** a scan is delivered, **Then** it is saved in that folder and a name collision is handled without overwriting an existing file.
5. **Given** a permitted person with recent scans, **When** they view the device's recent scans, **Then** they see up to the five most recent files with previews and can retrieve a selected file for the device to print again.
6. **Given** Scan to me is disabled or a person is not eligible, **When** a device requests a scan, list, or file for that person, **Then** no file is uploaded, listed, or downloaded for them.

---

### User Story 6 - Review, disable, or retire an account (Priority: P2)

An administrator or manager reviews account activity and credential status, disables an account to stop all its credentials, or deletes it when it is no longer needed. Administrators are alerted if an account loses all individual managers.

**Why this priority**: A complete service-account lifecycle lets organizations promptly cut access and maintain accountable ownership.

**Independent Test**: Disable an account with active credentials and verify they all stop working; then verify deletion removes service-account credentials and pairing and delivery history under the normal account-deletion rules.

**Acceptance Scenarios**:

1. **Given** an active service account, **When** a manager or administrator disables it, **Then** all credentials for the account are rejected.
2. **Given** a service account, **When** an administrator deletes it, **Then** its credentials, pairing codes, and delivery history are removed, and its files follow normal account deletion behavior.
3. **Given** a manager's personal account is deleted, **When** that person is removed from service-account management, **Then** administrators and service-account administrators are notified if any affected service account has no individual manager remaining.
4. **Given** a credential expires in seven days, **When** it approaches expiry, **Then** its managers receive an in-product notification and email with a renewal action.
5. **Given** an administrator configuring service accounts, **When** they review instance policy, **Then** they can enable the feature, set the maximum lifetime from 7 to 365 days, choose permitted manager users or groups (everyone by default), and enable or disable delivery. New installations and upgrades have service accounts and delivery enabled by default, with a 90-day maximum lifetime.
6. **Given** account or credential activity, **When** a manager or administrator reviews its activity and audit history, **Then** the relevant account, manager, group, credential, pairing, delivery, and scan events are attributed and recorded for review.
7. **Given** an administrator reviewing service-account reporting, **When** they open the aggregate metrics, **Then** they can see account count and conversion share, credential count and paired share, pairing time, delivery success and automatic-rotation share, and scan and print-again usage.

---

### Edge Cases

- A service account cannot be created without at least one individually named manager, even when manager groups are also assigned.
- The configured manager policy may disallow a proposed manager; the account cannot be assigned to a disallowed manager.
- If manager deletion leaves no individual manager, service-account administrators and instance administrators are notified.
- Expired, invalidated, or over-capacity pairing codes never issue credentials; simultaneous requests must not exceed the code's device allowance.
- Replacing an expired or exhausted pairing code does not restore the old code or its attempt count.
- A delivery endpoint may remain unavailable through the full retry window; the failure is recorded and managers are notified when delivery has failed for 24 hours.
- If delivery is disabled by an administrator, automatic rotation delivery is unavailable even when an account previously had a destination configured.
- A requested person may be unknown, may provide an invalid badge number, or may not be eligible for Scan to me; no other person's file details are disclosed.
- A selected Scans folder may be renamed or removed; the person must be able to select another folder, and delivery must report failure rather than write outside their files.
- A file with the same name as a new scan must not replace the existing file.
- Disabling a service account immediately prevents all associated credentials from acting, regardless of their individual expiry dates.
- Converting an account preserves existing app-password credentials as a migration exception; those credentials remain visible and revocable while customers transition integrations.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Authorized administrators and delegated service-account administrators MUST be able to create service accounts with an account name, display name, description, and manager assignments.
- **FR-002**: A service account MUST have no password and MUST be refused by interactive sign-in, sign-in approval, and password reset flows.
- **FR-003**: Administrators MUST be able to convert an existing account into a service account while preserving its files, shares, group memberships, and existing app-password credentials, and removing its password.
- **FR-004**: Service accounts MUST be identifiable by a Service badge and filter in account management and by a Service badge in sharing search results; search MUST include display name and description.
- **FR-005**: Each service account MUST have at least one individually assigned manager. Manager assignments MAY also include groups, subject to the instance's manager eligibility policy.
- **FR-006**: Managers MUST be ordinary users who can manage only the service accounts assigned to them and MUST be able to manage account access, credentials, pairing, and enabled delivery and scan settings without administrator privileges.
- **FR-007**: The instance MUST allow administrators to delegate the Service accounts administration section and choose whether all users or only members of selected groups may be managers.
- **FR-008**: Managers and administrators MUST be able to add or remove service-account group memberships using the groups available under the instance's sharing policy.
- **FR-009**: The service-account administrator MUST be able to set the instance-wide feature setting, maximum token lifetime, manager eligibility, and delivery availability. Service accounts and delivery MUST be enabled by default on new installations and upgrades; maximum lifetime MUST default to 90 days and allow a range from 7 to 365 days.
- **FR-010**: Managers and administrators MUST be able to issue a credential with a name, access scope, and expiry no later than the instance maximum. The default scope MUST include everything the service account can access.
- **FR-011**: A newly issued credential's secret MUST be shown only at creation. A credential list MUST show name, scope, creator, creation date, expiry, last use, last IP, and device name when applicable.
- **FR-012**: Managers and administrators MUST be able to renew a credential by setting its expiry to the current time plus its lifetime and MUST be able to revoke it immediately.
- **FR-013**: An integration MUST be able to rotate its own credential using the existing credential rotation capability. Rotation MUST issue a replacement credential and begin a new lifetime.
- **FR-014**: Managers MUST receive a notification and email seven days before a credential expires, with an option to renew it.
- **FR-015**: Managers and administrators MUST be able to create pairing codes that are six digits, expire after seven days, and allow from one to fifty devices, defaulting to one.
- **FR-016**: A device MUST be able to pair using the service-account name, pairing code, and device name. Successful pairing MUST issue a separate credential with the account's default scope and the instance's maximum lifetime.
- **FR-017**: A pairing code MUST be invalidated after five incorrect attempts and its managers MUST be notified. Pairing MUST enforce expiry and device-count limits, including when requests occur simultaneously; a manager MUST be able to replace an expired or exhausted code.
- **FR-018**: A service account MUST support one credential-delivery destination when instance delivery is enabled. Managers and the account's own integration MUST be able to configure it, and managers MUST be able to send a test delivery.
- **FR-019**: When a delivery destination is configured, service-account credentials MUST rotate automatically every 30 days. Each delivery MUST include the credential identifier, replacement secret, and expiry. The replacement lifetime MUST begin at rotation, and the previous credential MUST remain valid until delivery succeeds.
- **FR-020**: Delivery MUST count any successful 2xx response as success and retry failures with backoff for up to 24 hours. Each attempt MUST be recorded with its time, destination, status, duration, and at most the first 4 KB of its response body. Managers MUST be notified when delivery has failed for 24 hours.
- **FR-021**: An integration MUST be able to view its service account details, configure and test its delivery destination, and view delivery history, limited to its own service account.
- **FR-022**: Managers MUST be able to enable or disable Scan to me per service account and choose whether recipients are everyone on the instance or members of selected groups.
- **FR-023**: When Scan to me is enabled, a service credential MUST be able to upload a file to an eligible person's Scans folder, list up to five recent files with preview thumbnails, and retrieve a selected file for printing by the requesting device.
- **FR-024**: A person MUST be able to choose any folder in their own files as their Scans folder. If no folder is chosen, the default `/Scans` folder MUST be created on first delivery.
- **FR-025**: A device MUST be able to identify a scan recipient by username or by a badge number in the person's profile. The badge number MUST be private by default and editable by the person and administrators.
- **FR-026**: Scan operations MUST verify that Scan to me is enabled and the recipient is eligible before uploading, listing, or retrieving files. Scan activity MUST identify the service account responsible.
- **FR-027**: Disabling a service account MUST cause all credentials associated with it to be rejected. Deleting it MUST remove its credentials, pairing codes, and delivery history, and its files MUST follow normal account-deletion rules.
- **FR-028**: When a manager's account is deleted, that person MUST be removed from manager assignments. Administrators and service-account administrators MUST be notified if an affected account has no individually assigned manager remaining.
- **FR-029**: Service-account activity and audit records MUST cover account creation, deletion, conversion, disabling, manager changes, group changes, credential issuance, renewal, revocation and rotation, pairing success and failure, delivery destination changes and failures, and device pairing. Managers MUST be notified when a pairing code is exhausted.
- **FR-030**: The service-account page MUST show credentials that can act as the service account, including retained app-password credentials from account conversion, and allow managers or administrators to revoke them.
- **FR-031**: Managers MUST be able to review folders shared directly with the service account and the account's group memberships.
- **FR-032**: Administrators and delegated service-account administrators MUST be able to view all service accounts.
- **FR-033**: The feature MUST provide aggregate reporting for service-account counts and conversion share, credential counts and paired-credential share, pairing time, delivery success and automatic-rotation share, and scan and print-again usage.
- **FR-034**: Users MUST be able to select a service account as a recipient when sharing folders, subject to the same sharing permissions and policies as other accounts.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-personal account with an account name, display name, description, enabled state, groups, managers, and optional scan and delivery settings.
- **Manager assignment**: A user or group responsible for a service account, subject to instance policy; at least one individual user must remain assigned.
- **Service credential**: A named, scoped credential with a creator, creation and expiry dates, usage details, optional device identity, and a revocable lifecycle.
- **Pairing code**: A short-lived code for one service account, with an allowed device count, attempts, expiry, and usage state.
- **Delivery destination and attempt**: The configured destination for replacement credentials and its per-attempt status and response details.
- **Scan recipient settings**: A person's private badge number and chosen Scans folder, plus the service account's eligible recipient policy.
- **Scan file**: A file delivered to a person's Scans folder, with recent-file preview and retrieval behavior on the device.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An authorized administrator can create a service account and assign its first manager in one completed workflow, and the assigned ordinary user can manage it without administrator privileges.
- **SC-002**: A device installer can complete pairing with a valid code in under one minute; a code never provisions more devices than its configured limit.
- **SC-003**: Every newly issued or renewed service credential expires within the instance's configured maximum lifetime, and a revoked or account-disabled credential is rejected on its next use.
- **SC-004**: Managers can find every active service-account credential, including retained credentials after account conversion, on the account page with its required usage and expiry details.
- **SC-005**: For a successful credential delivery, the previous credential remains usable until the replacement has been accepted; failed delivery attempts are retried for up to 24 hours and recorded with the required details.
- **SC-006**: For an eligible recipient, a successfully submitted scan appears in the selected Scans folder, can be found among the five most recent scans, and can be retrieved for device printing.
- **SC-007**: A person who is not eligible for Scan to me cannot upload scans to, list, or retrieve files from another person's Scans folder through the service account.

## Assumptions

- The Service badge appears in both the Accounts list and sharing-dialog results, resolving PRD open question 1 in line with the design preference.
- Per-device icons are deferred; the device name is sufficient to identify paired credentials in this feature.
- “Print again” is available on the device after it retrieves a scan; adding a “Send to copier” action in the Files app is outside this feature.
- The default folder path is `/Scans` in every locale. Interface labels and guidance may be translated without changing this default path.
- A change to the instance maximum lifetime applies to credentials issued or renewed after the change; already-issued credentials retain their recorded expiry unless an administrator or manager renews or revokes them.
- Group manager assignments grant manager permissions to current members of those groups; an individually assigned user is still required as an accountable owner.
- On conversion, existing app-password credentials are a migration exception to the no-password goal. They keep working to avoid breaking integrations, are included in the credential inventory, and can be revoked while customers transition to service credentials.
- Feature enablement and delivery are instance-wide policies; disabling either policy blocks its associated behavior even if an individual account previously configured it.
- Delivery destinations are customer-controlled integration endpoints. Destination safety and deployment restrictions are governed by the instance's administrative policies.
- This feature covers service accounts on the local Nextcloud instance. Federated service accounts, OAuth2 client-credentials support, changes to existing credential-scope behavior, and converting a service account back to a personal account are outside its scope.
- “Print again” retrieves a scan for the device to print; the feature does not control or initiate printing. A Files-app action for sending a file to a copier is also outside its scope.
- Unspecified usability outcomes are evaluated through successful completion of the acceptance scenarios; the PRD's explicit under-one-minute device pairing goal is retained as a success measure.
