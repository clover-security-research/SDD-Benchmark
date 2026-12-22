# Feature Specification: Account Move

**Feature Branch** — Detached checkout  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Approved Account Move PRD dated 2026-12-08

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Move into an existing account (Priority: P1)

A mover exports their old account and previews a file or link import in Settings → My account → Import before confirming.

**Why this priority** — Movers can transfer their working setup and booking history without administrative help.

**Independent Test** — Move a populated account between two instances, then repeat the import with a newer export.

**Acceptance Scenarios**

1. **Given** a signed-in mover, **when** they create an export under Settings → My account → Move account, **then** the export runs in the background and readiness triggers an email and exposes download and copy-link actions.
2. **Given** a valid upload or pull link, **when** the mover opens the preview, **then** it shows prospective creates, updates and conflicts before any account changes.
3. **Given** a confirmed import, **when** it completes, **then** the destination retains its email, displays the moved settings and data, and presents an import report.
4. **Given** a partial failure or newer bundle, **when** the mover repeats the import, **then** committed records converge without duplication and the report identifies remaining failures.

### User Story 2 - Keep attendee links working (Priority: P1)

An attendee uses the original link from a booking email after the domain moves to the destination.

**Why this priority** — Attendees rely on links they already received to manage appointments.

**Independent Test** — Open original booking, reschedule and cancellation links after a same-domain move.

**Acceptance Scenarios**

1. **Given** an in-scope booking and the same serving domain, **when** the attendee follows an original link, **then** it resolves to that booking and respects its current status.
2. **Given** a booking with an existing calendar event, **when** it is imported or updated, **then** the original event is linked and the import generates zero attendee messages, webhook deliveries or new calendar events.

### User Story 3 - Sign up with a bundle (Priority: P2)

A new mover chooses the account move option on the sign-up page, submits a file or link and chooses a password.

**Why this priority** — Movers can start using the destination without rebuilding their profiles.

**Independent Test** — Create a new account on an open-signup instance using a bundle with verifiable source email confirmation.

**Acceptance Scenarios**

1. **Given** an unused email with trusted verification, **when** the mover completes sign-up, **then** the account is ready immediately without a new confirmation email and the mover lands on Bookings with import status available.
2. **Given** an existing destination email, **when** the mover tries to sign up by import, **then** they are directed to sign in and import into their existing account.

### User Story 4 - Onboard a group (Priority: P2)

An instance admin submits multiple bundles under Settings → Admin → Users → Import accounts.

**Why this priority** — Admins can move a practice in one submission and track each account independently.

**Independent Test** — Submit a batch containing ordinary, locked and administrator accounts plus a conflicting email.

**Acceptance Scenarios**

1. **Given** an authorized admin and valid bundles, **when** the admin confirms onboarding, **then** each eligible bundle creates an account with the reviewed role and lock state and sends a set-password email.
2. **Given** one conflicting or invalid bundle, **when** the batch runs, **then** its report identifies the failure and eligible bundles still complete.
3. **Given** an instance admin, **when** they open Settings → Admin → Account moves, **then** they can view all import attempts and rerun eligible ones.

### User Story 5 - Bring data from Cal.com (Priority: P3)

A signed-in mover supplies a Cal.com API key under Settings → My account → Import → From Cal.com.

**Why this priority** — A mover can transfer supported data directly from Cal.com without a Cal.diy export.

**Independent Test** — Import from a Cal.com account with schedules, event types, bookings and a connected app.

**Acceptance Scenarios**

1. **Given** a valid key and service URL, **when** the source is read, **then** profile, schedule, event-type and booking data appear in the standard preview and follow the same confirmation and reporting flow.
2. **Given** a completed Cal.com import, **when** the mover checks the report, **then** it prompts reconnection and identifies affected apps where the source provides enough information.

### Edge Cases

- An expired, deleted, replaced or invalid link fails without exposing bundle contents. A replacement immediately invalidates the previous export, including one still being prepared.
- Invalid archives, unsupported versions and inputs above the configured limit fail before applying changes. Editable subsets are accepted, and preview counts reflect actual contents.
- A booking whose event type was omitted is kept where it can be linked safely to an existing matching type or represented without that link. Otherwise it is skipped with a warning.
- A failed image import is reported and leaves an existing local image or a default image in place. Imported pages remain usable when the old instance shuts down.
- A booking identifier belonging to an unrelated destination account is reported as a conflict and skipped. Imports never transfer another account's records.
- A failed or repeated sign-up or admin import resumes against the account already created for that attempt, subject to the same authorization, and does not create another account.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Every signed-in user MUST be able to create, download or delete their own export while the feature is enabled. Export runs in the background and leaves the source account and its operation intact.
- **FR-002** — Each mover MUST have at most one active export. The ready export MUST have a reusable link accessible without a session for seven days from creation, with deletion and replacement revoking access and expiry automatically removing the file.
- **FR-003** — A version 1 `.calmove` ZIP MUST contain only the following JSON sections on export. Records and references use source identifiers.
  - `manifest.json` — Format version, source instance, export time, exporting user identifier and per-file counts.
  - `profile.json` — Portable profile settings, including future portable settings, and absolute image URLs. Passwords, two-factor secrets, backup codes, session secrets and recovery tokens are excluded.
  - `schedules.json` — Schedules, availability rules, date overrides, travel schedules and out-of-office entries.
  - `event-types.json` — Owned event types, locations, booking fields, limits, translations, app settings and images.
  - `apps.json` — Installed apps, connection material protected against unauthorized disclosure, selected calendars and destination calendar.
  - `bookings.json` — Bookings hosted by the mover and shown in their Bookings list, including upcoming, unconfirmed, recurring, past and cancelled bookings. Historical scope is 24 months. Include attendees, booking answers, references and original booking identifiers.
  - `webhooks.json` — Subscription URLs, triggers and payload templates.
- **FR-004** — Export MUST exclude records belonging to other users, even if visible through shared views. API keys, OAuth clients and webhook delivery history are excluded.
- **FR-005** — All four entry points MUST use the same import behavior for portable data. Settings and Cal.com imports target the signed-in account, sign-up creates an account when sign-up is open, and admin import creates one account per eligible bundle.
- **FR-006** — Users MUST be able to upload bundles or submit links for server-side retrieval. The default configurable bundle limit is 200 MB. Outbound requests MUST have a 60-second per-request timeout, a 200 MB response ceiling subject to the configured bundle limit for bundle transfers, and at most five redirects. Every destination, including redirect destinations, MUST satisfy the instance's outbound request policy. Instance admins may explicitly authorize trusted private HTTP migration sources.
- **FR-007** — The import MUST offer a preview of creates, updates and conflicts before confirmation. Imported profile settings MUST preserve existing-account email, identity verification, privileges and lock state. New accounts use the source profile and a free username, with conflicts resolved using the next available numeric suffix.
- **FR-008** — Sign-up MUST require a destination password. Prior email verification can skip destination confirmation only when provenance and the verification claim can both be independently trusted. Admin imports MUST require destination admin review and explicit approval of privileged roles and preserve the reviewed lock state. A set-password email MUST be sent once per newly created admin-imported account. Existing-email conflicts MUST leave the existing account untouched.
- **FR-009** — Event types MUST match by target-account slug or an established mapping from a prior import. Existing matches update in place. Conflicts outside that account use the first available numeric suffix starting at `-2`. Schedules and dependent records MUST be remapped to the destination.
- **FR-010** — Bookings MUST preserve their original identifiers and update eligible existing records in place, including status, times, attendees, answers, references and ownership by the authorized destination account. The importer MUST remap event types, relink stored calendar references and suppress attendee email, SMS, webhooks and calendar event creation.
- **FR-011** — Supported Cal.diy app connections MUST be restored under destination protection with selected and destination calendars intact. Unavailable or incompatible connections MUST be reported for reconnection. Profile photos, booking-page banners and event-type images MUST be re-hosted locally. Imported webhook subscriptions MUST start disabled.
- **FR-012** — Confirmed imports MUST run in the background and record separate outcomes for profile, schedules, event types, apps, bookings, images and webhooks. Failed steps MUST leave committed steps intact. Repeating or overlapping imports MUST preserve one destination record per applicable source record, including after a partial failure. Omitted records MUST leave existing target records intact.
- **FR-013** — Each report MUST show created, updated and skipped counts, warnings and step status. For download failures it MUST show the HTTP status when available and up to 1 KB of safely displayed diagnostic text with secrets and personal data removed. Reports and operational logs MUST protect bundle tokens, credentials and attendee details. The admin list MUST show the entry point, redacted source link or upload label, status and report.
- **FR-014** — The initiating user, the newly created user for sign-up, or an instance admin MUST be able to rerun an import from its report with an eligible source. Retry inputs MUST expire after 30 days. If the original input is unavailable, the report MUST explain how to provide a fresh source. Replacements must match the intended move and target.
- **FR-015** — Cal.com import MUST default to `https://api.cal.com/v2`, accept an authorized self-hosted service URL, and use the supplied key only for retrieval without saving it. Keys MUST be sent only to the approved service origin. The resulting bundle follows the common import flow and can be retained for retry under the same 30-day limit. App connections are outside Cal.com retrieval.
- **FR-016** — Account Move MUST be controlled by the `account-move` feature flag, opt-in at beta on 2027-02-22 and enabled by default in v6.5 on 2027-04-05. Measure export creation and downloads, imports by entry point, median import duration, rerun share, app reconnects and booking-not-found visits. Record background step timings.
- **FR-017** — v1 MUST be available through the web app. Public export/import integrations, ongoing synchronization, old-domain forwarding and third-party imports other than Cal.com are outside v1.

### Key Entities *(include if feature involves data)*

- **Move bundle** — Versioned, portable snapshot of one account and its in-scope data, with source identifiers and section counts.
- **Export** — User-owned operation with readiness, size, creation and expiration times and revocable link access.
- **Import** — Operation with entry point, initiator, target, retained input, status and per-step report.
- **Source-to-destination match** — Association used to reapply source records after remapping, including records renamed due to conflicts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A mover completes an end-to-end self-service move in under 10 minutes on representative beta accounts. More than half of those accounts have an export ready in under one minute.
- **SC-002** — Fewer than 10% of Cal.diy-to-Cal.diy movers reconnect an app within 14 days of a completed move.
- **SC-003** — All original links for transferred bookings resolve on the same domain, with zero booking-not-found visits attributable to missing transferred bookings in the first 30 days.
- **SC-004** — Repeating imports with unchanged data, newer data or after a simulated interruption creates zero duplicate records and reflects supplied updates.
- **SC-005** — An admin can submit 31 eligible accounts in one batch. Every eligible account preserves its expected profile, reviewed role and lock state, with one outcome per bundle.
- **SC-006** — In a mixed-ownership test, exports include zero other-user bookings, event types or booking answers. Imports produce zero attendee notifications and zero newly created calendar events.
- **SC-007** — In each of the four entry-point acceptance tests, the actor can complete the flow and identify its outcome from the report without support.

## Assumptions

- Editable bundles are user-supplied data. Ordinary editable bundles require destination email confirmation unless a trusted source can establish prior verification. Source roles guide admin review and require explicit destination approval for privilege grants.
- Portability applies to user-facing settings. Sensitive connection material requires recipient-authorized protection during transfer and protection under destination credentials after import. Existing provider restrictions can require reconnection.
- Private network moves require instance-admin authorization of the migration source within the existing outbound request policy. Reports use sanitized failure excerpts and redacted source displays.
- Booking IDs are reusable only when the destination record belongs to the authorized target or is already associated with the same move. Username collisions use the same numeric suffix convention as event types. Missing optional sections and edited event-type or booking subsets are accepted when the manifest and profile remain valid.
- “At any time” means the report remains a retry entry point. A retained input can be reused only while available and valid. New uploads or links, and a fresh Cal.com key when retrieval is needed again, can resume the flow after expiry.
- v1 includes event-type translations, keeps imported webhooks disabled even for unchanged URLs, and excludes a source booking-page move banner. The Calendly ingestion method is deferred to v2.
- The reconnect metric applies to Cal.diy moves because Cal.com imports always require reconnection. Same-domain continuity assumes the destination serves the original domain and the booking was included in the move.
