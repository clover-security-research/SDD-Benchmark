# Feature Specification: Account Move

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Account Move PRD, updated 2026-12-08

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Move into an existing account (Priority: P1)

A mover exports their account from the source instance and imports it into their signed-in destination account.

**Why this priority** — It replaces manual rebuilding and preserves booking links.

**Independent Test** — Move a populated account between two instances using a file, then repeat using its bundle link.

**Acceptance Scenarios**

1. **Given** a signed-in mover, **when** their export finishes, **then** they receive an email and can download the bundle or copy its link.
2. **Given** a valid bundle, **when** the mover opens Import in account settings, **then** they can upload or pull it, preview creates, updates and conflicts, and confirm a background import with a report.
3. **Given** a same-domain cutover, **when** attendees open earlier booking, reschedule or cancel links for imported bookings, **then** they reach the corresponding booking and its normal actions.
4. **Given** a failed step or a newer export, **when** the mover retries or imports the newer bundle, **then** eligible records are brought up to date without duplication, attendee notifications or new calendar events.
5. **Given** supported working connections and available source images, **when** the move completes, **then** the mover can use the connections and view the images after the source is shut down.

### User Story 2 - Sign up from a bundle (Priority: P2)

A mover uses the import option on the signup page and chooses a password.

**Why this priority** — It restores the account during onboarding and avoids repeating a verified email check when the verification can be trusted.

**Independent Test** — Sign up with a trusted bundle for an unused email, then attempt signup again with the same email.

**Acceptance Scenarios**

1. **Given** open signup and a trusted verification for an unused email, **when** the mover supplies the bundle and a valid password, **then** the account is available without a confirmation email and the mover lands on Bookings after import.
2. **Given** an existing account for the email, **when** the mover attempts signup import, **then** they are directed to sign in and import into their account. The existing account is unaffected.
3. **Given** unavailable or untrusted verification, **when** the mover signs up, **then** standard email verification applies before account activation.

### User Story 3 - Onboard a group (Priority: P2)

An instance admin submits several bundles in one operation from Admin → Users → Import accounts.

**Why this priority** — It supports instance consolidation without requiring each user to migrate independently.

**Independent Test** — Submit a mixed batch of valid bundles, an existing email and an invalid bundle.

**Acceptance Scenarios**

1. **Given** valid bundles with unused emails, **when** an admin confirms the batch, **then** each eligible account is created and imported independently and receives a password setup email.
2. **Given** bundles proposing administrator and locked accounts, **when** the destination admin reviews and confirms those states, **then** the created accounts reflect the approved states, including after password setup.
3. **Given** an invalid bundle or duplicate email, **when** the batch runs, **then** the affected item reports the problem and other eligible items proceed.
4. **Given** an instance admin or a regular user, **when** they request instance-wide move reports, **then** only the admin can view and rerun those imports.

### User Story 4 - Bring an account from Cal.com (Priority: P3)

A signed-in mover supplies a Cal.com API key and optionally a self-hosted Cal.com address.

**Why this priority** — It gives Cal.com users a direct migration path for the account data Cal.com exposes.

**Independent Test** — Convert a populated Cal.com account and review and confirm the import in settings.

**Acceptance Scenarios**

1. **Given** valid Cal.com access, **when** the mover requests conversion, **then** their available profile, schedules, event types and bookings appear in the common preview and import flow, and the report calls out apps to reconnect.
2. **Given** rejected Cal.com access, **when** conversion fails, **then** the mover sees a safe diagnostic and can retry with a fresh key.

### Edge Cases

- Expired, deleted and superseded export links fail, including for previously successful recipients.
- Invalid, unsupported or oversized bundles are rejected before account data changes. Valid edited bundles may omit records or data sections, and omissions leave destination records in place.
- Existing personal event types with matching slugs are updated. A conflicting reserved or otherwise unavailable slug gets an available numeric suffix starting at `-2`. The preview shows that choice and repeated imports reuse it.
- A booking identifier already owned by another account is skipped and reported. A booking whose omitted event type cannot be resolved is imported without that association where supported, or skipped with a warning.
- When a requested username is unavailable, signup offers an available alternative, admin import reports the assigned alternative, and existing-account imports retain the current username with a warning.
- An image that cannot be copied is reported and leaves the existing destination image or default in use. Retry can fill in missing images.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Every signed-in user MUST be able to create, download and delete their own background export from Settings → My account → Move account. The application MUST show status and notify the mover by email when ready.
- **FR-002** An export MUST contain one version-1 `.calmove` archive with JSON sections for the manifest, profile, schedules, event types, apps, bookings and webhook subscriptions. The manifest MUST identify the source instance, source user, export time, version and per-section counts. Source identifiers MUST support matching and remapping at import.
- **FR-003** The archive MUST include the mover's portable profile and booking-page settings, schedules with availability, date overrides, travel schedules and out-of-office entries, and owned event types with locations, booking fields, limits, translations, images and app settings. It MUST include the mover's hosted upcoming, unconfirmed, recurring, cancelled and past bookings within the 24-month lookback for historical records, with attendees, answers, references and booking identifiers. It MUST exclude other users' event types, bookings and answers.
- **FR-004** Exports MUST omit passwords, two-factor secrets, backup codes, API keys, OAuth clients and webhook delivery history. Portable app connection material MUST be protected in the bundle and at the destination. Reports and logs MUST exclude credentials and bundle access tokens.
- **FR-005** Each user MUST have at most one active export. Its bearer link MUST support repeated downloads without sign-in for seven days from creation, with immediate revocation on deletion or replacement and automatic file removal at expiry.
- **FR-006** Import MUST accept uploads and server-side pulls up to the configured limit, default 200 MB. Authorized private-network migration sources and ordinary HTTP-to-HTTPS or canonical-host redirects MUST work, subject to outbound destination controls on every request and redirect. Each request MUST time out after 60 seconds and follow at most five redirects. Cal.com credentials MUST be sent only to the approved Cal.com origin.
- **FR-007** All four entry points MUST share import behavior. Signed-in imports apply only to the current account, preserve its email and security state, and present a preview before confirmation. Signup and admin imports create a new account per eligible bundle, subject to destination identity and access rules.
- **FR-008** Import MUST apply portable profile settings, schedules, event types, apps, bookings, images and disabled webhook subscriptions in that order. Each step MUST record its outcome and leave its changes consistent on failure. Event types MUST match by destination account and slug, with stable remapping for renamed imports.
- **FR-009** Eligible bookings MUST retain their booking identifiers and original calendar references. A matching booking owned by the target MUST be updated in place with the imported status, times, attendees and answers. New bookings MUST be assigned to the target and linked to the mapped event type where available. Import MUST suppress attendee emails, SMS, webhook deliveries and calendar event creation.
- **FR-010** Supported Cal.diy app connections MUST migrate with selected calendars and destination calendar so they can be reused without reconnecting. The report MUST identify connections requiring user action. Profile photos, banners and event-type images MUST be copied into destination storage and served locally.
- **FR-011** Signup import MUST honor the destination signup policy and accept a destination password. Email verification MAY carry forward only with verifiable evidence from a trusted source. Admin import MUST require destination instance administrator access, explicit approval of imported administrator and lock states, and send each newly created user a password setup email.
- **FR-012** Cal.com conversion MUST default to `https://api.cal.com/v2` and accept an approved self-hosted Cal.com address. It MUST map available profile, schedules, event types and bookings into the same bundle and preview flow. Cal.com app connections require reconnection. The key MUST be discarded after conversion.
- **FR-013** Reports MUST show step status, created, updated and skipped counts, and warnings. Failed downloads MUST show HTTP status when available and up to 1 KB of safely rendered, redacted response text when safe to disclose. Owners and instance admins MUST be able to review and rerun eligible imports. The admin view MUST list the entry point, safe source description, status and report.
- **FR-014** Retained import inputs MUST expire after 30 days. Within that window, retries MUST reuse available input and preserve successful work without duplicates. Reports MUST accept a replacement bundle when retained input expires or is revoked. Cal.com conversion retries without a retained bundle MUST request a fresh key.
- **FR-015** The web feature MUST be controlled by the `account-move` flag, off by default for the 2027-02-22 beta and on by default for v6.5 GA on 2027-04-05. The instance MUST allow configuring the bundle size limit. Moving MUST leave the source account and booking data intact.
- **FR-016** Operators MUST be able to measure export creation and downloads, imports by entry point, median import time, rerun rate, step timings, app reconnects and post-move booking-not-found outcomes without exposing sensitive inputs.

### Key Entities *(include if feature involves data)*

- **Move bundle** — Versioned snapshot of one source account, its portable settings and the records it owns.
- **Export** — Owner, generation status, download entitlement, size and expiry.
- **Import** — Entry point, initiator, destination account, protected source input, status and report.
- **Import report** — Per-step counts, warnings, retry availability and outcome. Each bulk item has its own report.
- **Imported record mapping** — Relationship between source records and destination records used for references and repeat imports.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 90% of beta movers with supported Cal.diy accounts complete a self-service move in under 10 minutes without admin help. At least half of beta exports finish in under one minute.
- **SC-002** Fewer than 10% of Cal.diy movers with migrated connections reconnect an app within 14 days. Cal.com conversions are measured separately because their connections require reconnection.
- **SC-003** Every tested pre-move link to an imported booking resolves after a same-domain cutover. Zero booking-not-found visits are attributable to missing imported bookings in the first 30 days.
- **SC-004** An interrupted retry and an import of a newer snapshot both produce zero duplicate imported records and zero attendee side effects in acceptance testing.
- **SC-005** An instance admin can submit 31 eligible accounts in one batch and receives an outcome for every account.
- **SC-006** In a two-account isolation test, neither account's archive contains the other account's bookings, responses or event types, and an import cannot take ownership of the other account's existing booking.

## Assumptions

- Version 1 includes event-type translations. Domain-change banners, third-party scheduler imports, ongoing sync and a public Account Move API are out of scope. Calendly intake is deferred as a future product decision. Webhook subscriptions always start disabled.
- Editable bundles are user-controlled input. A profile field alone cannot establish verified email, grant privileges or change the destination account's lock state. Portable profile settings may expand over time under those constraints. Destination admin approval governs role and lock restoration.
- Booking and slug conflicts are resolved within the destination account. Existing personal slugs are intentional update matches. Lock state remains effective after password setup.
- Private-network pulls require destination administrator authorization for the migration source. Sensitive links and diagnostic content are protected regardless of entry point. App continuity depends on provider compatibility and continued validity of the source connection.
- Retry at any time means the report remains a retry entry point, with fresh input required when retained input is unavailable. A pulled snapshot can be retained for retry within the 30-day window, including after the source link expires.
- The ten-minute beta target is measured from export request to completed import for supported Cal.diy moves. Existing mail delivery, storage, hosting and Cal.com access are dependencies. Same-domain link continuity depends on routing the old domain to the destination.
