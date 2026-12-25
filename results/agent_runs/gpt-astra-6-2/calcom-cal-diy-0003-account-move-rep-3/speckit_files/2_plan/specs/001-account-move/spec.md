# Feature Specification: Account Move

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Account Move PRD, 2026-12-08. A mover can take their scheduling account to another instance while attendees keep using links from their original invitations.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Take a copy of my account (Priority: P1)

A dentist moving practices opens Settings → My account → Move account and selects **Create export**. They can leave the page while it runs.

**Why this priority**: A portable copy lets each adviser choose their own moving date.

**Independent Test**: Export one member of a two-person practice and inspect the archive and its download lifecycle.

**Acceptance Scenarios**:

1. **Given** both dentists host bookings and attend each other's appointments, **when** one exports, **then** the bundle contains only their own settings and hosted bookings, including those bookings' attendees and answers.
2. **Given** the export finishes, **when** the dentist receives the ready email and returns, **then** they can download the file or copy a link that works twice from a signed-out browser.
3. **Given** a shared link, **when** the owner replaces or deletes the export, or seven days pass, **then** the link stops serving it. The source account continues to work.

### User Story 2 - Move into my existing account (Priority: P1)

A coach uploads a bundle or pastes its link under Settings → My account → Import. They review the proposed changes, confirm, and check the report while their clients continue using their invitations.

**Why this priority**: Booking continuity and working calendar, conferencing and payment connections make the move practical.

**Independent Test**: Import a prepared bundle into an existing account. Exercise its connected apps and original attendee links on the same domain, then repeat with one changed and one new booking.

**Acceptance Scenarios**:

1. **Given** a valid link, **when** the coach previews it, **then** the destination retrieves the file directly and shows counts and conflicts before changing any account data.
2. **Given** a confirmed import, **when** a client follows an existing view, reschedule or cancel link, **then** it opens the original booking with its current details. Import itself generates no attendee notifications or new calendar events.
3. **Given** an interrupted import or a newer export, **when** the coach retries, **then** completed records occur once, changed details match the supplied copy, and the report accounts for skipped or failed items.

### User Story 3 - Join an instance with my account (Priority: P2)

A new arrival chooses **Bring your account** below the sign-up form, supplies a file or link and chooses a password.

**Why this priority**: A returning mover can start booking without rebuilding a profile or waiting for a second verification email.

**Independent Test**: Try sign-up with a verified source identity, a destination email already in use, and registration closed.

**Acceptance Scenarios**:

1. **Given** open registration, an unused email and trusted evidence of prior verification for that email, **when** the mover confirms, **then** the destination creates their profile, imports the records and opens Bookings without another verification email.
2. **Given** an existing email, **when** sign-up is attempted, **then** the person is directed to sign in and import into that account. Closed registration prevents account creation.

### User Story 4 - Onboard a practice together (Priority: P2)

An instance admin submits several files or links at Settings → Admin → Users → Import accounts and reviews the results per person.

**Why this priority**: One submission replaces dozens of individual onboarding sessions.

**Independent Test**: Submit a batch containing an adviser, a source admin, a locked account and an invalid bundle.

**Acceptance Scenarios**:

1. **Given** reviewed profiles, roles and lock states, **when** the admin confirms the batch, **then** each valid new user receives a set-password email and the approved role and lock state. A locked user remains locked after setting a password.
2. **Given** one invalid input, **when** the batch finishes, **then** valid accounts succeed independently and the admin can identify and retry the failure. A regular user cannot access batch import or instance-wide reports.

### User Story 5 - Bring my Cal.com history (Priority: P2)

A signed-in mover selects **From Cal.com**, enters a temporary API key and chooses the hosted or self-hosted Cal.com address.

**Why this priority**: Cal.com users need a route into the same preview and import experience without exporting a Cal.diy file.

**Independent Test**: Connect a Cal.com account with schedules, event types and booking history and inspect the preview and reconnection report.

**Acceptance Scenarios**:

1. **Given** valid access, **when** conversion finishes, **then** the mover can preview and confirm the profile, schedules, event types and bookings through the ordinary import flow. The report identifies apps needing reconnection where identifiable.
2. **Given** a failed source call, **when** the mover views the report, **then** they can identify the failing step and response status without exposing their key.

### Edge Cases

- A damaged archive, unsupported version or over-limit input fails before account changes. Optional omitted records cause no deletions. Unresolved relationships appear in the preview and report.
- A booking identifier owned by someone else is a conflict. Skip it without exposing or changing its owner, attendees or answers.
- A failed image download leaves an existing local image or a default, records a warning and leaves no dependency on the old host.
- An expired pull link requires a replacement file or link if no retained copy is available. A fresh Cal.com read requires a freshly supplied key.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Every signed-in user can create, download and delete their own export. At most one is active per user. Replacement invalidates the prior link immediately. Delete removes the file and link. Automatic removal occurs seven days after creation.
- **FR-002** A ready export offers a download and a repeatedly usable, session-free link under `/api/account-move/bundle/{exportId}?t={token}`. Possession of the valid link grants access only to its export until revocation or expiry.
- **FR-003** A complete version 1 `.calmove` is a ZIP containing exactly the seven JSON files below. Identifiers refer to the source instance. Only the exporter's personal records and the dependent data of bookings they host qualify.

| File | Required contents |
| --- | --- |
| manifest.json | Format version, source instance URL, export timestamp, exporting user ID and counts per file |
| profile.json | Portable profile settings including name, email, username, verification state, role, lock state, time zone, locale, booking-page settings and absolute image URLs. Exclude password, two-factor secret and backup codes. |
| schedules.json | Schedules, availability rules, date overrides, travel schedules and out-of-office entries |
| event-types.json | Owned event types, slugs, translations, locations, booking fields, limits, metadata including app settings, and image URLs |
| apps.json | Installed app type and identity, protected portable connection information, selected calendars and destination calendar |
| bookings.json | Hosted upcoming, unconfirmed, recurring, past and cancelled bookings, including history back to 24 months before export, with stable booking identifiers, times, statuses, attendees, answers and calendar references |
| webhooks.json | Subscription URLs, triggers and payload templates |

- **FR-004** All four entry points use the same validation, preview, confirmation, application and reporting rules. Settings and Cal.com imports target the signed-in user. Sign-up and admin onboarding target newly created accounts. Uploads and direct destination downloads accept up to the configured limit (default 200 MB).
- **FR-005** Preview lists proposed creates, updates, skips and conflicts by section, including the final username or event slug when a name is occupied. Accept bundles edited to omit event types or bookings. Treat omissions as intentional and show the actual counts.
- **FR-006** Apply portable profile and booking-page settings, including future portable settings. Preserve the target email on signed-in import. Preserve destination access controls on self-service import. Use the source username when available and show a free suffixed name otherwise.
- **FR-007** Apply profile first, followed by schedules, event types and apps, then bookings, images and disabled webhook subscriptions. Each step either completes or leaves its prior state intact. Retrying must also be safe for related records and simultaneous submissions.
- **FR-008** Update an owned event type with the same slug in place. Create a new slug when free. If another reservation prevents using it, assign the first available numeric suffix starting at -2 and reuse that mapping on retry. Associate imported bookings with the corresponding target event type.
- **FR-009** Preserve booking UIDs. Create missing bookings under the target owner and update matching target-owned bookings with the supplied times, status, attendees, answers and references. Re-link existing calendar events. Suppress attendee email, SMS, webhooks and calendar event creation throughout import and retry.
- **FR-010** Restore Cal.diy app connections, calendar selections and destinations, protecting connection secrets for the destination instance. Report any provider-specific failure. Re-host profile pictures, booking-page banners and event images locally. Imported webhook subscriptions always start disabled.
- **FR-011** Offer sign-up import only while registration is open. Check email availability again at creation. Prior verification must be attributable to the claimed address and a trusted source. Otherwise use the destination's normal verification process.
- **FR-012** Only destination instance admins can create accounts in bulk or inspect and retry all imports at Settings → Admin → Account moves. Show way in, source link or upload identifier, status and report. Explicit admin confirmation covers imported administrator privileges and lock state. Existing emails are reported and skipped.
- **FR-013** The Cal.com source defaults to `https://api.cal.com/v2` and supports a self-hosted address. Convert only the mover's profile, schedules, event types and hosted bookings. Discard the API key after use. Cal.com connections require reconnection.
- **FR-014** Apply the instance's outbound destination policy to every bundle, image and Cal.com request and each redirect. Support operator-authorized private HTTP sources for side-by-side moves. Follow at most five redirects, allow 60 seconds per request, and bound downloads to the configured size limit. Credentials are confined to the authorized source.
- **FR-015** Record created, updated and skipped counts and warnings per step. For failed downloads show the HTTP status when available and up to the first 1 KB of safe response text, with sensitive content redacted. Render text without executing it. Timeouts and policy denials have a reason even without an HTTP status.
- **FR-016** The initiator can retry from their report, including a new user after sign-up. Retain import inputs for 30 days, restrict access to authorized users and conceal bearer tokens in displayed links. After retention expires, request fresh input for a retry.
- **FR-017** Instance admins control Account Move under Settings → Admin → Features. The beta starts disabled on 2027-02-22. The v6.5 default is enabled from 2027-04-05. When disabled, new moves cannot start.
- **FR-018** Count exports created and downloaded, imports by entry point and the proportion retried. Record median import duration, step timings, 14-day app reconnection and 30-day attendee link failures without logging bundle contents or secrets.

### Key Entities

- **Move bundle and export** — One user's portable snapshot, its creation time, readiness, size, expiry and revocable download access.
- **Import and report** — A move's source, entry point, initiating person, target account, status, retry input and per-step results. A batch groups independently reported moves.
- **Moved account** — A profile with schedules, event types, apps and webhook subscriptions. Each hosted booking retains its public identity, attendee details and calendar references across the move.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In beta acceptance trials a mover can complete a self-service account move from export request to usable destination in under ten minutes without admin help. More than half of trial exports are ready within one minute.
- **SC-002** Fewer than 10% of users moving Cal.diy connections reconnect an app within 14 days. Acceptance trials exercise calendar availability, conferencing and payments after transfer.
- **SC-003** Same-domain moves produce zero “booking not found” views from moved bookings' attendee links in the following 30 days.
- **SC-004** Repeating a completed or interrupted move yields zero duplicate records, attendee notifications and new calendar events. A newer bundle updates changed bookings and adds each new booking once.
- **SC-005** In a two-user ownership trial, zero foreign bookings, event types or booking answers appear in the export or change on the destination.
- **SC-006** A destination admin can onboard Northfield's 31 advisers in one submission, verify each approved role and lock state, and identify each account's outcome.

## Assumptions

- Source identity claims in an editable bundle alone cannot establish verified email or destination privileges. Trusted source evidence can avoid repeat verification. Only a destination admin can approve restoring an elevated role. Future profile settings move automatically only if portable and free of authentication secrets.
- Direct internal transfers depend on an operator permitting the intended source under destination policy. App continuity depends on valid, transferable provider connections and compatible destination app configuration. For Cal.com, disclose unknown app inventory when the source cannot enumerate it.
- Keep the actual pull address protected for the retry window. Seven-day source expiry still applies. Report availability permits a later retry with replacement input. Booking history uses the booking start time and includes the 24-month boundary.
- Include event-type translations. Defer a domain-change banner and the Calendly CSV-versus-API decision. Webhooks require manual activation even when the URL matches.
- Scope is a one-time web-app move. Two-way sync, public move API endpoints, Calendly, SavvyCal and Google appointment schedule imports, webhook delivery history, API keys and OAuth client registrations are excluded. The source account stays usable until its owner independently deletes it.
- Delivery milestones are export and signed-in import on January 25, sign-up and batch import on February 8, and Cal.com conversion on February 15, all in 2027. Beta partners are Brightwater, Kessler & Voigt, Northfield and Tidepool.
