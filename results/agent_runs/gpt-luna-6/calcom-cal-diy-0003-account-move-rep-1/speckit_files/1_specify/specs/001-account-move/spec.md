# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Product requirements document: “Account Move — bring your Cal.diy (or Cal.com) account with you”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Move an existing account (Priority: P1)

A Cal.diy user exports their account from the old instance, then imports it into their account on a new instance. They can transfer the export as a file or let the new instance retrieve it through a shareable link. The import preview explains what will be added, updated, or adjusted before the user confirms. Once complete, the user can continue using their profile, schedules, event types, connected apps, and booking history. Existing booking links continue to open the same bookings when the new instance uses the same domain.

**Why this priority**: This is the core move for existing users and addresses the main problem: rebuilding an account by hand and losing continuity for attendees.

**Independent Test**: Export an account with profile settings, schedules, event types, connected apps, and bookings; import it into an existing account on a second instance; verify the imported account and attendee booking links work.

**Acceptance Scenarios**:

1. **Given** a signed-in user with an account to move, **When** they request an export, **Then** they can download a single bundle or copy a link to retrieve it without signing in to the old instance.
2. **Given** a valid bundle and a signed-in target user, **When** they preview and confirm an import, **Then** their account is updated with the bundle's profile settings, schedules, event types, apps, bookings, images, and webhook subscriptions, while their existing email is retained.
3. **Given** an event type in the bundle matches one already owned by the target account, **When** the import is applied, **Then** that event type is updated; a new event type is created, and an identifier already in use elsewhere on the destination is adjusted to a distinct available identifier.
4. **Given** a booking in the bundle has a stable identity that already exists on the target instance, **When** the import is applied, **Then** that booking is updated in place and retains its identity; otherwise it is created with the identity from the bundle.
5. **Given** an import has completed or stopped after some steps, **When** the user runs it again, **Then** the import updates the account without creating duplicate records and reports the outcome of each step.
6. **Given** a booking was imported, **When** its data is applied, **Then** the attendee receives no email or SMS, no webhook is sent, and no new calendar event is created; existing calendar events are associated with the imported booking where their saved references allow it.
7. **Given** a booking was created before a move and the new instance serves the same domain, **When** an attendee opens its existing booking, reschedule, or cancellation link, **Then** the link opens the corresponding booking on the new instance.
8. **Given** a user's export is ready, **When** they use its link within seven days, **Then** it can be retrieved repeatedly; when they delete it or replace it with a newer export, the old link no longer works.
9. **Given** a user selects only some supported sections of a valid bundle, **When** they confirm the import, **Then** only the selected sections are applied.
10. **Given** an import has been started, **When** the user reviews or re-runs it within 30 days, **Then** its source and report remain available to them; after that period, the retained import source is no longer available for re-running.
11. **Given** Account Move is disabled on an instance, **When** a user attempts to start an export or import, **Then** the feature is unavailable on that instance.

---

### User Story 2 - Create an account from a move bundle (Priority: P2)

A person who does not yet have an account on the new instance can sign up using a bundle from Cal.diy or Cal.com. They choose a password and begin using the account created from their profile without waiting for another email-confirmation message. If the bundle's email already belongs to an account on the new instance, they are directed to sign in and import into that account instead.

**Why this priority**: This removes an unnecessary onboarding barrier for movers while reusing the same account-transfer experience.

**Independent Test**: Sign up on an instance with an available account email using a valid bundle; verify the profile is created, the remaining bundle data is imported, and the new user reaches their bookings.

**Acceptance Scenarios**:

1. **Given** sign-up is open and a bundle's email is not already registered on the instance, **When** the person provides the bundle and chooses a password, **Then** an account is created with the bundle's name, email, username when available, time zone, locale, and booking-page settings, and the person can proceed without another email-confirmation step.
2. **Given** the bundle's email already belongs to an account on the instance, **When** the person tries to sign up by import, **Then** they are told to sign in and use import for their existing account.
3. **Given** the new account is created, **When** the remaining import completes, **Then** the person is taken to their bookings and can see the imported account data.
4. **Given** a bundle claims an email is verified but its verification status cannot be trusted, **When** a person signs up by import, **Then** the destination requires its normal email-confirmation step before treating that email as verified.

---

### User Story 3 - Onboard accounts as an instance admin (Priority: P2)

An instance admin imports several move bundles to onboard a group. For each bundle, a separate account is created with the person's profile and the applicable instance role and locked status preserved. The admin can review the progress and outcome of each account import. Each new user receives instructions to set a password.

**Why this priority**: Group onboarding is a key need for organizations merging instances and cannot be performed efficiently through individual account setup.

**Independent Test**: As an instance admin, import bundles for multiple users and verify separate accounts, preserved profile and account status, per-account reports, and password setup instructions.

**Acceptance Scenarios**:

1. **Given** an instance admin has multiple valid bundles or bundle links, **When** they submit them for import, **Then** one account is created for each bundle and the admin can see each account's progress and report.
2. **Given** a source account has an instance role or locked status, **When** an admin imports its bundle, **Then** the corresponding status is retained on the created account.
3. **Given** an account is created by admin import, **When** creation is complete, **Then** its user receives a password setup email.
4. **Given** a non-admin attempts to use admin import or view the instance-wide import list, **When** access is requested, **Then** the action is denied.

---

### User Story 4 - Move from Cal.com (Priority: P3)

A Cal.com user can provide a Cal.com API key and instance address to bring supported account data into Cal.diy. The user reviews and confirms the resulting import like any other move. Since connected apps cannot be brought over from Cal.com, the report identifies them for reconnection.

**Why this priority**: This supports migration from the upstream service using the same destination import experience, while the core Cal.diy-to-Cal.diy move remains the primary path.

**Independent Test**: Provide access to a Cal.com account with profile, schedules, event types, and bookings; complete the import and verify supported data is present and unavailable app connections are clearly listed for reconnection.

**Acceptance Scenarios**:

1. **Given** a valid Cal.com API key and instance address, **When** the user starts a Cal.com import, **Then** supported profile, schedule, event type, and booking data is prepared for review and import.
2. **Given** the Cal.com instance address is not supplied, **When** the import starts, **Then** the standard Cal.com address is used; a self-hosted address can be supplied instead.
3. **Given** the Cal.com import has completed, **When** the user reviews its report, **Then** the report lists connected apps that could not be transferred and indicates that they need to be reconnected.
4. **Given** the Cal.com import finishes or fails, **When** the operation ends, **Then** the API key is no longer retained for future use.

### Edge Cases

- A bundle is malformed, uses an unsupported format version, exceeds the 200 MB limit, or contains only a subset of supported sections; reject invalid bundles with an actionable explanation and allow valid subsets to import.
- A bundle link is expired, deleted, inaccessible, leads to a sign-in page, or returns an error; report the failed source and useful error details without applying unavailable data.
- A bundle link or image cannot be reached; report the failed item and useful error details so the user can retry.
- An exported bundle contains profile images, banners, or event-type images whose old instance becomes unavailable; copy reachable images to the new instance and report any image that could not be copied.
- A target account already has a matching event type or booking; update it according to the matching rules rather than creating a duplicate.
- The same username is already in use during sign-up or admin import; create the account with an available username and report the adjustment.
- An imported application connection cannot be restored on the target instance; report it so the user knows the app needs attention.
- A repeated import encounters data created or changed since the prior run; update matching records from the latest bundle without duplicating records.
- An imported webhook subscription is created disabled so it cannot send unexpected requests before the target account owner reviews it.
- An imported booking is historical, cancelled, unconfirmed, recurring, or has attendee answers and references; preserve its supported state and details without triggering attendee communications or new calendar events.
- An existing export is still active when the user requests another; replace the previous active export. An export link works repeatedly for seven days unless the export is deleted.
- A bundle's email is already registered when someone attempts sign-up by import; do not create a duplicate account and direct the person to sign in.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A signed-in user MUST be able to request, download, and delete an export of their own account.
- **FR-002**: An export MUST contain only the exporting user's profile, schedules, event types and their settings, connected apps, hosted bookings, and webhook subscriptions, plus the information needed to identify the bundle and its contents. It MUST exclude passwords, two-factor secrets, backup codes, and other users' data.
- **FR-003**: An export MUST include upcoming, unconfirmed, recurring, past, and cancelled bookings shown in the user's bookings history, including up to 24 months of past bookings, attendee details, booking answers, references, and original booking identifiers.
- **FR-004**: An export MUST be available as a downloadable bundle and as a link that can be opened without signing in to the source instance. The link MUST expire after seven days, support repeated use before expiration, and stop working when the export is deleted.
- **FR-005**: A user MUST have no more than one active export at a time; creating a new export MUST replace the prior active export. Exports MUST be removed automatically after seven days.
- **FR-006**: An import MUST accept a bundle as an uploaded file up to 200 MB or as a link that the destination instance retrieves. The size limit MUST be configurable by the destination instance.
- **FR-007**: Before confirmation, the importer MUST show a preview of the data to be created or updated and any conflicts or adjustments, including event-type naming conflicts.
- **FR-008**: A signed-in user MUST be able to import a bundle into their own existing account. The import MUST retain that account's existing email and apply the other supported profile settings from the bundle.
- **FR-009**: An import MUST preserve the supported profile, schedule, event type, availability, app connection, selected calendar, destination calendar, and booking-page information from the bundle.
- **FR-010**: The importer MUST update event types already owned by the target account when their identifiers match, create new event types, and resolve an identifier collision with an unrelated event type on the destination by choosing a distinct available identifier.
- **FR-011**: The importer MUST match bookings by their stable identity, update a matching booking or create a new one, retain that identity, associate it with the target user and the corresponding imported event type, and preserve its supported status, times, attendees, answers, and references.
- **FR-012**: Re-running an import MUST update matching imported data without creating duplicates and MUST be available to the user who started the import. A partial failure MUST leave a report of completed, failed, and skipped work so the user can retry.
- **FR-013**: The importer MUST copy supported profile photos, booking-page banners, and event-type images to the destination instance so imported records do not depend on image URLs hosted by the source instance.
- **FR-014**: Importing bookings MUST NOT send attendee email or SMS, trigger webhooks, or create new calendar events. Existing calendar events MUST be associated with imported bookings through their saved references when possible.
- **FR-015**: Imported webhook subscriptions MUST be created disabled.
- **FR-016**: A person MUST be able to create a new account during sign-up from a bundle when sign-up is open, choose a password, and have the supported identity and booking-page profile settings created from the bundle.
- **FR-017**: Sign-up by import MUST skip a second email-confirmation step only when the bundle provides trustworthy evidence that the source email was confirmed; a user-editable claim alone MUST NOT be treated as proof. If the bundle does not provide trustworthy evidence, the destination MUST use its normal email-confirmation step. If the email already exists on the destination instance, the person MUST be directed to sign in and import into that account.
- **FR-018**: An instance admin MUST be able to submit multiple bundles or bundle links for import, creating one account per bundle and reviewing progress and a report for each account.
- **FR-019**: Admin import MUST preserve the source account's supported instance role and locked status. Each account created this way MUST receive an email to set a password.
- **FR-020**: Only instance admins MUST be able to perform admin imports or view and re-run the instance-wide import list. A user MUST be able to view and re-run their own imports.
- **FR-021**: A user MUST be able to start an import from Cal.com by providing an API key and a Cal.com instance address. When no address is provided, the standard Cal.com address MUST be used.
- **FR-022**: The Cal.com import MUST bring over supported profile, schedule, event type, and booking information. Its report MUST identify app connections that require the user to reconnect them.
- **FR-023**: A Cal.com API key MUST be used only for the duration of the import and MUST NOT be retained.
- **FR-024**: Import reports MUST show created, updated, skipped, and failed outcomes by import step, warnings, and useful details for failures retrieving a bundle, image, or Cal.com data.
- **FR-025**: The import experience MUST accept a valid subset of supported bundle sections so users can omit records they do not want to move.
- **FR-026**: The feature MUST be available only when enabled by the destination instance, and sign-up by import MUST also require that sign-up is open.
- **FR-027**: Uploaded bundles and import sources MUST remain available for re-running an import for 30 days. Re-run access MUST follow the user's or admin's permissions for that import.
- **FR-028**: Account Move MUST support one-time export and import only; it MUST NOT imply or provide ongoing synchronization between instances.

### Key Entities *(include if feature involves data)*

- **Move bundle**: A portable archive representing one person's account, with a format version, source information, profile, schedules, event types, apps, bookings, and webhook subscriptions. It may contain any valid subset of those records.
- **Account export**: A user's generated move bundle, its availability and expiration, and the access link used to retrieve it.
- **Account import**: An attempt to apply a move bundle to an existing or new account, including its source, status, per-step outcomes, warnings, and re-run availability.
- **Imported account**: The destination user's identity, booking-page settings, supported role and locked status, and the account data associated with that user.
- **Booking**: A hosted appointment with its stable link identity, status, times, attendees, answers, event type association, and calendar references.
- **Connected app**: An account's configured calendar, conferencing, or payment connection and its associated selections and destination calendar.
- **Webhook subscription**: A user's configured event notifications, which are inactive after import until enabled by the destination account owner.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of users completing a supported move can finish export, import, and access their imported account in under 10 minutes.
- **SC-002**: For moves where the destination serves the same domain, 100% of tested pre-move booking, reschedule, and cancellation links open the corresponding imported booking.
- **SC-003**: At least 90% of app connections that are eligible to transfer continue working after import without the user reconnecting them; Cal.com imports are excluded because their app connections cannot be transferred.
- **SC-004**: Re-running an import after completion or partial failure creates no duplicate event types or bookings for records that have matching identifiers.
- **SC-005**: 100% of bookings imported by the feature generate no attendee email or SMS, webhook delivery, or new calendar event as a result of the import.
- **SC-006**: At least 95% of users who begin sign-up by import with a valid bundle that provides trustworthy evidence of a previously confirmed email can access their newly created account without waiting for a new email-confirmation message.
- **SC-007**: An instance admin can submit and review imports for 31 accounts in one admin workflow without switching to individual account creation flows.

## Assumptions

- Event-type translations, when present in the source account, are part of the supported account settings and should move with their event types.
- Self-service email-confirmation bypass requires trustworthy evidence from the source; if a bundle cannot establish that its verification status is authentic, the destination uses its normal confirmation step.
- Webhook subscriptions are imported disabled in all cases; an account owner must review and enable them on the destination instance.
- A banner on the old booking page that redirects attendees to a different domain is outside this release. Booking-link continuity is required when the destination serves the same domain.
- The product supports one-time moves, not ongoing synchronization; users are responsible for choosing when to export and import the latest state.
- This release supports moves from Cal.diy and Cal.com. Importing from Calendly, SavvyCal, or Google appointment schedules is out of scope.
- The listed account data is limited to the user's own profile, schedules, event types, installed apps, hosted bookings, and webhook subscriptions. API keys, OAuth clients, and webhook delivery history are not transferred.
- The destination instance must permit the requested way in: the feature must be enabled, sign-up must be open for self-service account creation, and admin import requires an instance admin.
- Imported app connections can be restored only when their supported connection details are available in the bundle and compatible with the destination instance; the import report identifies connections that need user action.
- Importing a bundle link is authorized by possession of the link. Users should treat bundle files and links as sensitive because they contain personal and account connection information.
- The Cal.com source account and any supplied self-hosted Cal.com address are reachable during conversion. Cal.com app connections are unavailable for transfer and require reconnection.
- A successful same-domain move assumes the destination instance is configured to serve that domain and the imported bookings retain their original identifiers.
