# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Account Move: export and import a Cal.diy or Cal.com account to another instance, including user setup, bookings, schedules, apps, and admin bulk onboarding."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export an account (Priority: P1)

A signed-in user prepares to leave an instance by creating an export of their own account. When it is ready, they can download the bundle or copy a link to use on the destination instance. They can delete the export, and an export that is no longer needed expires automatically.

**Why this priority**: Export is the starting point for every move and lets users transfer their account without rebuilding it manually.

**Independent Test**: Create an export for a user with profile settings, schedules, event types, apps, and bookings; verify the bundle contains that user's data and can be downloaded or fetched with its link.

**Acceptance Scenarios**:

1. **Given** a signed-in user with account data, **When** they request an export, **Then** they can download a bundle containing their profile, schedules, event types, connected apps, hosted bookings, and webhook subscriptions.
2. **Given** an export is ready, **When** the user opens its link without signing in within seven days, **Then** the bundle is available; **When** the user opens it after seven days or deletes the export, **Then** it is no longer available.
3. **Given** the user already has an active export, **When** they create another, **Then** the new export replaces the previous active export.
4. **Given** the user requests an export, **When** it is ready, **Then** the user is notified and can see download and copy-link actions.

---

### User Story 2 - Import into an existing account (Priority: P1)

A signed-in user on the destination instance uploads a move bundle or enters its link. They review what will be created, updated, or renamed, confirm the import, and receive a report. Existing booking links and connected apps continue to work after the move.

**Why this priority**: This is the primary way for existing users to move independently between instances while retaining their working setup and booking history.

**Independent Test**: Import a bundle into an existing account and verify the profile, schedules, event types, apps, and bookings are reflected on the destination, with no attendee notifications or duplicate records after a repeat import.

**Acceptance Scenarios**:

1. **Given** a signed-in user and a valid bundle file or bundle link, **When** they request a preview, **Then** the preview summarizes the data to be created or updated and identifies conflicts before confirmation.
2. **Given** the user confirms the preview, **When** the import completes, **Then** the target account reflects the bundle's profile settings except that its existing email is retained, and the report shows outcomes and warnings for each data category.
3. **Given** a booking in the bundle has a UID already present on the destination, **When** the import runs, **Then** that booking is updated in place; **When** the UID is new, **Then** the booking is created with that UID and belongs to the destination user.
4. **Given** an imported booking has existing attendee links, **When** attendees open its booking, rescheduling, or cancellation link after a move to the same public domain, **Then** the link opens the corresponding booking.
5. **Given** a confirmed import is repeated, **When** it runs again, **Then** it updates matching records without creating duplicate bookings or event types.
6. **Given** bookings are imported, **When** the import runs, **Then** it sends no attendee email, SMS, or webhook notification and creates no new calendar event.
7. **Given** a bundle contains connected apps and images, **When** import succeeds, **Then** connections and selected calendars are available on the destination and images are stored there rather than depending on the source instance.
8. **Given** a bundle link points to a self-hosted source reachable only on a private network or through a redirect, **When** the user imports it, **Then** the destination can retrieve the bundle without requiring the source to be publicly exposed.

---

### User Story 3 - Create an account by importing (Priority: P2)

A person who does not yet have an account on the destination instance starts sign-up with a bundle file or link and chooses a password. Their account is created from the exported profile and the remaining data is imported so they can begin using their account immediately.

**Why this priority**: This removes repeated account setup and avoids making a mover wait for another email confirmation after completing that step on the source instance.

**Independent Test**: With sign-up enabled and no matching account on the destination, create an account from a bundle and verify its profile and imported data, password setup, and immediate sign-in readiness.

**Acceptance Scenarios**:

1. **Given** sign-up is open and no destination account has the bundle's email, **When** the person imports the bundle and chooses a password, **Then** an account is created with the bundle's profile and import proceeds.
2. **Given** the bundle records that its email was verified on the source instance, **When** the account is created, **Then** the person can use it without waiting for another email confirmation.
3. **Given** an account with the bundle's email already exists on the destination, **When** the person attempts sign-up by import, **Then** they are directed to sign in and import into that account.
4. **Given** the account and import are ready, **When** sign-up by import completes, **Then** the person lands on their bookings page.

---

### User Story 4 - Onboard accounts as an administrator (Priority: P2)

An instance administrator imports multiple bundles to onboard a group. Each account is created from its bundle, including the source account's admin and locked status, and each new user receives instructions to set a password. Administrators can review import reports and rerun imports.

**Why this priority**: Group onboarding supports organizations merging instances or moving users on different schedules without copying an entire database.

**Independent Test**: As an administrator, import multiple bundles and verify one destination account and report per bundle, source account roles and locked states, and password setup messages for new users.

**Acceptance Scenarios**:

1. **Given** an instance administrator has multiple bundles or bundle links, **When** they submit them for import, **Then** each bundle creates an account from its profile and imports the account's data.
2. **Given** a source account was an instance administrator or was locked, **When** its bundle is imported by an administrator, **Then** the destination account has the corresponding role or locked state.
3. **Given** an account is created through admin import, **When** it is ready, **Then** its new user receives instructions to set a password.
4. **Given** an administrator views account imports, **When** they open an import report or rerun an import, **Then** they can review its source, status, step outcomes, and warnings and safely retry it.

---

### User Story 5 - Import from Cal.com (Priority: P3)

A signed-in user provides a Cal.com API key and the Cal.com service address, using the default address or entering a self-hosted address. Their account data is converted into the same preview and import experience as a move bundle. The user reconnects apps that cannot be transferred from Cal.com.

**Why this priority**: This supports migration from Cal.com while reusing the account import experience, but is a separate source path from Cal.diy bundle transfers.

**Independent Test**: Provide a valid Cal.com API key and account address, import the supported account data, verify the key is not retained, and confirm the report identifies apps that need reconnecting.

**Acceptance Scenarios**:

1. **Given** a signed-in user has supplied a valid Cal.com API key, **When** they start an import, **Then** profile, schedules, event types, and bookings are read from the selected Cal.com service and presented for import.
2. **Given** Cal.com apps are unavailable through the source service, **When** the import report is shown, **Then** it identifies that the user must reconnect those apps.
3. **Given** the import has completed or failed, **When** the request ends, **Then** the Cal.com API key is not retained for future use.

### Edge Cases

- An uploaded bundle exceeds the 200 MB limit, is invalid, or has an unsupported format version.
- A bundle link has expired, was deleted, redirects to an authentication page, returns an error, or cannot be reached.
- A user attempts to import a bundle containing another user's event types or bookings; only data belonging to the intended exported account is eligible for export.
- An event type slug is already used by the target account and should update that event type; a slug conflicts with another target account and must be adjusted to a unique value and identified in the preview.
- The bundle contains only a subset of event types or bookings because the user removed unwanted entries before import.
- A booking or event type already exists and the import is retried after a later step failed.
- An image cannot be fetched or stored, or an app connection cannot be restored; the report identifies the affected item and allows a retry where possible.
- A webhook subscription is imported; it remains disabled until the destination user explicitly enables it.
- Sign-up by import is attempted while sign-up is closed, or the bundle email already belongs to a destination account.
- A username from the source is already in use on the destination; the new account receives an available username and the outcome is reported.
- The destination instance uses a different public domain; source booking links are not guaranteed to work there.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A signed-in user MUST be able to create, download, and delete an export of their own account.
- **FR-002**: An export MUST include the exporting user's profile settings, schedules and availability, event types and their settings, connected apps and calendar selections, hosted bookings with attendee answers and references, and webhook subscriptions.
- **FR-003**: An export MUST exclude the user's password, two-factor secret, backup codes, and data belonging to other users, including their event types, bookings, and booking answers.
- **FR-004**: An export MUST be available through a link that requires no source-instance sign-in, remains valid for seven days, and can be used repeatedly until it expires or is deleted.
- **FR-005**: The system MUST automatically remove expired exports and MUST permit a user to have only one active export at a time; creating a replacement MUST invalidate the prior export.
- **FR-006**: The system MUST make an uploaded bundle of up to 200 MB or a bundle link available as an import source. The instance MUST allow its administrator to configure a different maximum bundle size.
- **FR-007**: Before confirmation, the system MUST show the user a preview of the account data to be created or updated and any conflicts that will change the result.
- **FR-008**: A user importing into their existing account MUST retain their destination email address. Other profile settings in the bundle MUST be applied so the destination profile reflects the source profile.
- **FR-009**: For account creation through sign-up or administrator import, the system MUST use the bundle profile, assign an available username if the source username is taken, and create an account without copying source passwords or authentication secrets.
- **FR-010**: Sign-up by import MUST be available only while sign-up is open. If the bundle email already belongs to an account on the destination, the person MUST be directed to sign in and use import into an existing account.
- **FR-011**: The system MUST support import by a signed-in user into their own account, account creation by sign-up import, administrator import of multiple accounts, and import from Cal.com through a common user-facing import process.
- **FR-012**: Event types MUST be matched to the destination user's event types by slug. A matching event type MUST be updated; a new event type MUST be created. A conflicting slug that cannot be matched to that user MUST be made unique, and the change MUST appear in the preview and report.
- **FR-013**: Bookings MUST retain their source UID. A matching UID MUST update the destination booking; a new UID MUST create a booking. Imported bookings MUST belong to the destination user and use the destination event type corresponding to the imported event type.
- **FR-014**: Repeating an import MUST update matching records without duplicating bookings or event types. A failed or interrupted import MUST provide a report that identifies completed and incomplete data categories so the user can retry it.
- **FR-015**: Imported apps MUST retain their connection, selected calendars, and destination calendar where supported, so that users do not need to reconnect each app individually.
- **FR-016**: Imported images MUST be stored on the destination instance so they do not depend on the source instance remaining available.
- **FR-017**: Importing bookings MUST NOT send attendee email, SMS, or webhook notifications, or create new calendar events. Existing calendar event references MUST be retained where available.
- **FR-018**: Imported webhook subscriptions MUST be disabled until enabled by the destination user.
- **FR-019**: Import reports MUST show created, updated, and skipped counts and warnings for each data category. When a remote download fails, the report MUST include the response status and a short excerpt of the returned content to help diagnose the failure.
- **FR-020**: The user who started an import MUST be able to rerun it. An instance administrator MUST be able to review all imports on that instance and rerun any of them.
- **FR-021**: Administrator import MUST be restricted to instance administrators. Imported accounts MUST preserve the source account's administrator role and locked status, and new users MUST receive instructions to set a password.
- **FR-022**: Sign-up by import MUST create an account ready for use without another email confirmation when the source profile records that its email was already verified.
- **FR-023**: Cal.com import MUST let the user enter a Cal.com service address, defaulting to the public Cal.com service, and MUST convert available profile, schedule, event type, and booking data into the import preview.
- **FR-024**: A Cal.com API key MUST be used only for the duration of the import and MUST NOT be retained. Cal.com import reports MUST identify apps that the user needs to reconnect.
- **FR-025**: The instance MUST provide a feature setting that allows administrators to enable or disable Account Move.
- **FR-026**: Imports MUST support source booking history covering upcoming, unconfirmed, recurring, past, and cancelled bookings from the most recent 24 months.
- **FR-027**: Imported event type translations MUST be preserved when they are present in the bundle.
- **FR-028**: The system MUST support retrieving bundle links from self-hosted source instances reachable on a private network, including following up to five redirects to the source's canonical address.

### Key Entities *(include if feature involves data)*

- **Move bundle**: A portable archive of one user's profile and related account data, with a format version, source instance, export time, and per-category counts.
- **Account export**: A user's generated bundle, its availability status, size, creation and expiration times, and access link state.
- **Account import**: A single import attempt, its source, destination account when applicable, initiating user, status, report, and retained source for retries.
- **Imported account data**: The profile, schedules, event types, apps, bookings, images, and webhook subscriptions applied to a destination account.
- **Import report**: Per-category counts, warnings, conflicts, and completion state that explain the result and support a safe retry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can move an account to another instance, including confirming the import, in under 10 minutes without assistance from an instance administrator.
- **SC-002**: At least 90% of successfully moved users do not need to reconnect an app during the 14 days after their move.
- **SC-003**: When a move preserves the public domain, attendees can use pre-move booking, rescheduling, and cancellation links after import, with zero post-move "booking not found" results attributable to the move.
- **SC-004**: Repeating an import produces no duplicate event types or bookings for matching source records, including after an interrupted import.
- **SC-005**: Every exported bundle contains only the exporting user's data, and every confirmed import produces a report with outcomes for all data categories.
- **SC-006**: An administrator can onboard at least 31 accounts from separate bundles in one group import, with source account roles and locked states represented in the destination accounts.
- **SC-007**: A person whose source email was already verified can complete sign-up by import without waiting for a second email confirmation.

## Assumptions

- A bundle is sensitive account data. Anyone possessing a valid bundle file or unexpired bundle link can use it to import that data; users should treat both as confidential.
- Moving an account does not deactivate or modify the source account. Users decide when to stop using or delete it.
- Historical attendee links are expected to keep working when the destination serves the same public domain and preserves booking UIDs. A domain change is outside that guarantee.
- Bookings included in a bundle cover the user's bookings list, including upcoming, unconfirmed, recurring, past, and cancelled bookings up to 24 months back.
- Profile email is retained for import into an existing account. For account creation, a source-verified email is trusted as already verified; no second confirmation is required.
- When a source username is unavailable on the destination, the destination assigns an available username and reports the change.
- Webhook subscriptions are included for continuity but remain disabled after import to prevent unexpected deliveries from the destination.
- Event type translations are included when available, resolving the product question in favor of preserving them.
- The Cal.com API does not provide app connections; users reconnect those apps after importing from Cal.com.
- Bundles may contain a user-selected subset of their exported event types or bookings, and the importer accepts that subset.
- The 200 MB default import limit is configurable by the destination instance administrator.
- An import report and its retained source are available for reruns for 30 days; export bundles and their links expire after seven days.
- Importing does not send attendee communications or create duplicate calendar events, even when bookings are updated.
