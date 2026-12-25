# Feature Specification: Account Move

**Feature Branch**: Detached checkout, feature directory `001-account-move`
**Created**: 2026-12-24
**Status**: Draft
**Input**: Approved Account Move PRD dated 2026-12-08. Let people move their scheduling account between instances while keeping appointments, attendee links and supported connections working.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Take a personal export (Priority: P1)

A mover needs a portable copy even if sign-in on the old server closes tomorrow.

**Why this priority**: Every Cal.diy move starts with an export.

**Independent Test**: Export one of two users with shared team visibility and compare the download and link contents against the owner's records.

**Acceptance Scenarios**:

1. **Given** a signed-in mover, **when** they choose Create export under Settings → My account → Move account, **then** they can leave the page, receive a ready email and return to Download bundle or Copy bundle link.
2. **Given** a ready link, **when** opened twice without signing in during its lifetime, **then** both downloads succeed. **When** replaced, deleted or expired, **then** the old link stops working and the file is removed.
3. **Given** another host's booking visible to the mover, **when** the archive is inspected, **then** neither that booking nor its answers or the other host's event types appear.

### User Story 2 - Move into an existing account and resume safely (Priority: P1)

A coach wants to resume taking paid appointments without rebuilding availability or contacting clients.

**Why this priority**: This delivers the core self-service move and protects attendees.

**Independent Test**: Use a prepared bundle with connected apps, a matching event type and an existing appointment. Import by file and repeat by link.

**Acceptance Scenarios**:

1. **Given** either source under Settings → My account → Import, **when** preview opens, **then** the mover sees proposed additions, updates and conflicts and can cancel without changing the account.
2. **Given** confirmation, **when** processing finishes, **then** the destination retains its email, shows the moved settings and history, and can accept a new booking using the moved calendar, conferencing and payment connections.
3. **Given** the same domain after cutover, **when** attendees follow old booking, reschedule and cancellation links, **then** each reaches the original appointment with actions appropriate to its status. Import itself sends no attendee messages and creates no calendar copies.
4. **Given** interruption after schedules, **when** the mover retries from the report and later imports a newer export, **then** completed records remain unique, changed appointments reflect the newer data and new appointments appear once.

### User Story 3 - Join by moving (Priority: P2)

A newcomer wants to start with their existing profile and bookings.

**Why this priority**: This removes duplicate onboarding and email delays.

**Independent Test**: Try a verified new address and a registered address on an instance with registration open.

**Acceptance Scenarios**:

1. **Given** the moving invitation below the sign-up form, **when** a newcomer supplies a file or link, chooses a password and confirms the preview with trusted verification, **then** one account opens immediately without another verification email and the user lands on Bookings after import.
2. **Given** an existing address, **when** sign-up import is attempted, **then** the user is directed to sign in and import through Settings without changing the existing account.
3. **Given** closed registration, **when** a visitor attempts this route, **then** no account or import is created.

### User Story 4 - Onboard a practice (Priority: P2)

An instance admin wants to bring in a group while preserving each person's access level and lock state.

**Why this priority**: A single batch replaces repeated manual setup.

**Independent Test**: Submit a mixed batch with regular, administrator, locked and invalid entries.

**Acceptance Scenarios**:

1. **Given** Settings → Admin → Users → Import accounts, **when** an admin confirms multiple files and links, **then** each valid new user gets their profile, reviewed role and lock state and one Set your password email. Setting a password leaves locked users locked.
2. **Given** one invalid entry or existing email, **when** the batch finishes, **then** that entry reports the problem independently and successful entries remain available.
3. **Given** a regular user, **when** they attempt batch import or instance-wide report access, **then** access is denied.

### User Story 5 - Bring a Cal.com account (Priority: P2)

A signed-in mover wants to copy hosted or self-hosted Cal.com data without preparing a file.

**Why this priority**: This addresses migration from the upstream service.

**Independent Test**: Use a sample Cal.com account with multiple schedules and bookings and compare the preview and final report.

**Acceptance Scenarios**:

1. **Given** From Cal.com under Import, **when** the mover supplies a valid key and selects the default or a custom service address, **then** their profile, schedules, event types and bookings enter the same preview and confirmation flow.
2. **Given** completion, **when** the mover reads the report, **then** it explains that connections were unavailable and lists identifiable apps to reconnect.
3. **Given** a rejected key, **when** collection fails, **then** the mover sees a safe explanation, no account data changes and retry requires a fresh key.

### Edge Cases

- An invalid token, expired link, sign-in page masquerading as a download, unsupported version, malformed archive or oversized input fails before account changes. Explain how to supply a replacement.
- If a removed event type leaves a booking without a match, retain the appointment independently and warn. Never attach it to an unrelated event type.
- If an image or connection cannot transfer, preserve other results, show a local placeholder or reconnect instruction and allow retry.
- If two imports compete for a username or booking identifier, recheck at confirmation and report any changed conflict before overwriting data.
- If a link expires before the retry window closes, request a fresh source for the same target. A retry after account creation must reuse that account.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Instance admins must control Account Move under Settings → Admin → Features. Default it off for beta on 2027-02-22 and on from v6.5 on 2027-04-05. Disabled instances must reject new moves and retries.
- **FR-002**: Every signed-in user may create, manage, download and delete only their own export. Show pending, ready, failed or deleted status, expiry and ready size. Build in the background and notify the owner on readiness.
- **FR-003**: Allow one active export per owner. A new request replaces the previous export immediately. Anyone holding the complete secret link may download repeatedly without sign-in until seven days from creation. Automatically remove expired exports. Warn that the file and link convey sensitive data and app access.
- **FR-004**: Produce a version 1 `.calmove` ZIP containing exactly the seven JSON documents below with source identifiers. Restrict all sections to the exporting person's data, including only bookings they host. Leave the source account unchanged.

| Document | Required contents |
| --- | --- |
| manifest.json | Version, source instance address, export time, exporting user identifier and per-file counts |
| profile.json | Stored profile including future portable settings, name, email, verification state, username, role, lock state, time zone, locale, booking-page preferences and absolute image addresses. Exclude passwords, second-factor secrets, backup codes and other sign-in secrets |
| schedules.json | Schedules, availability rules, date overrides, travel schedules and out-of-office periods |
| event-types.json | Personal event types, slugs, translations, locations, questions, limits, metadata including app settings and absolute image addresses |
| apps.json | Installed app type and identity, protected transferable connection, selected calendars and destination calendar |
| bookings.json | All upcoming, unconfirmed, recurring, past and cancelled hosted bookings from 24 months before export onward, with stable identifiers, status, times, attendees, answers and external references |
| webhooks.json | Subscription addresses, triggers and payload templates |

- **FR-005**: Accept uploads and destination-side retrieval by link. Enforce the instance's configurable bundle limit (default 200 MB) for both. Validate contents before applying changes. Accept any subset of event types and bookings, including empty lists, even when original counts differ. Show actual counts.
- **FR-006**: Apply the same validation, preview, confirmation, background processing and reporting to all four routes. Preview creations, updates, skips, conflicts and proposed renames per account, including schedules, event types, bookings and apps. Apply only the reviewed content.
- **FR-007**: Settings and Cal.com imports must target only the signed-in mover. Keep their destination email, identity, access controls and sign-in methods. Apply all portable profile settings. Use the source username when available and preview a unique numbered alternative otherwise.
- **FR-008**: Offer file or link sign-up only during open registration. Require a new password and unused email. Honor trustworthy prior email verification immediately, otherwise require normal verification. Self-service imports cannot grant administrative access or lift locks.
- **FR-009**: Only instance administrators may onboard one or more new accounts together. Show role and lock state for explicit admin confirmation, preserve them on creation and send the existing password setup email once per new account. Never merge into an existing email through batch onboarding.
- **FR-010**: Apply profile first, then schedules, event types and apps, then bookings, images and finally subscriptions. Each stage must finish completely or leave its changes unapplied. Preserve earlier successes and report the failure. Repetition must avoid duplicating any records or account invitations.
- **FR-011**: Update a target-owned event type with the same slug in place. Create new slugs and resolve other naming collisions with the first available suffix starting at `-2`. Remember renames on retry and map schedules and booking relationships to destination records.
- **FR-012**: Preserve each booking's unique identifier and assign it to the target. Create missing bookings and replace status, times, attendees, answers, references and event association on matching target bookings. Skip and report identifiers owned by someone else without revealing their details. Omission never deletes destination records.
- **FR-013**: Maintain same-domain booking, reschedule and cancel links. Reconnect existing calendar events by reference. Import and retry must send no attendee email, SMS or webhook and create no external calendar event.
- **FR-014**: Restore compatible Cal.diy connections under destination protection with calendar selections and destinations intact. Verify continuity for Google, Outlook, CalDAV, Zoom and Stripe. Keep imported webhook subscriptions disabled even when addresses match.
- **FR-015**: Copy profile photos, banners and event images to destination storage so they display after source shutdown. Imported image fields must retain no source dependency.
- **FR-016**: Apply the instance's outbound address policy to bundle, image and Cal.com requests and every redirect. Support approved private HTTP sources for self-hosted moves. Allow at most five redirects, 60 seconds per request and 200 MB per download by default. Never forward a key to a different service.
- **FR-017**: From Cal.com must default to `https://api.cal.com/v2` and accept a self-hosted alternative. Convert all available profile, schedules, event types and bookings to the common move format. Never retain the key. Always prompt for app reconnection and distinguish unknown connections from confirmed ones.
- **FR-018**: Report each stage's status, created, updated and skipped counts, warnings and recovery action. For failed downloads show the response status when available and up to the first 1 KB of safe, redacted response text. Suppress sensitive or unreadable content.
- **FR-019**: Starters may view and rerun their own imports. Only instance admins may list and rerun all moves under Settings → Admin → Account moves. Show entry route, protected source description, target, status and report. Recheck permissions and retain the original target on every retry.
- **FR-020**: Protect uploaded bundles and original source addresses for retry for 30 days from import creation, then remove them. Keep report-based retry available with replacement input when necessary. Require a new key for fresh Cal.com retrieval.
- **FR-021**: Measure exports created and downloaded, imports by route, median import duration, retry share, app reconnections within 14 days and attendee booking misses within 30 days. Record stage timings for exports and imports without secrets, links or appointment contents.

### Key Entities

- **Mover and destination account** — the person whose portable data moves and the local account authorized to receive it. The initiating administrator may be a different person.
- **Export and move bundle** — one owner's dated snapshot, its protected download link, availability and expiry.
- **Import and report** — one source, route, initiator (anonymous before sign-up), target, creation time, retry history and stage outcomes. A batch groups independent imports.
- **Scheduling records** — schedules constrain event types, which describe appointments. A booking keeps its attendee-facing identity across instances and references existing external events.
- **Connections and subscriptions** — app access, calendar choices and notification destinations with separate activation rules.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of beta self-service Cal.diy movers finish from Create export to a usable destination in under ten minutes without admin help. More than half of exports are ready within one minute.
- **SC-002**: Fewer than 10% of Cal.diy movers with transferable apps reconnect any app within 14 days. Each of the five named services passes a post-move scheduling trial.
- **SC-003**: Across the first 30 days after same-domain moves, attendees see zero booking-not-found pages for transferred appointments. All three link types reach the correct booking in acceptance trials.
- **SC-004**: Repeating identical, interrupted and newer moves produces zero duplicate records, extra calendar events or attendee notifications and reflects every eligible update.
- **SC-005**: In mixed-owner trials, zero foreign bookings, answers or event types appear in exports and zero unrelated destination accounts change.
- **SC-006**: One admin submission onboards 31 valid advisers with matching reviewed access states and one invitation each. A failed additional entry leaves all 31 intact.
- **SC-007**: In beta walkthroughs, at least four of five movers can explain what changed and identify the next recovery action from a warning report without support.

## Assumptions

- Ownership takes precedence over list visibility and global identifier matches. Matching personal slugs update in place. Suffixes cover reserved or otherwise unavailable names. The history cutoff uses booking start time, inclusive.
- Editable archives alone cannot establish verified email, privileges or ownership. Prior verification requires independently trusted evidence tied to the address. A destination admin explicitly approves imported privileges. The new account holder owns a completed sign-up report.
- Private network access depends on destination operator approval. Compatible provider configuration and valid source authorizations are prerequisites for seamless reconnection. Cal.com cannot supply connections, so its mandatory reconnects are measured separately. Infer app names only from available settings.
- The source must remain reachable until downloads finish. The seven-day link lifetime is independent of the 30-day retry period. Reports display masked addresses and sanitized diagnostics to protect account data.
- Include event-type translations in v1. Keep subscriptions disabled pending manual activation. Defer old-domain banners and Calendly transport selection. Domain changes require separate routing arrangements.
- Scope is a one-time web move with optional repeats. Exclude continuous sync, public move endpoints, Calendly, SavvyCal, Google appointment schedules, webhook delivery history, OAuth clients and account API keys. Issue fresh keys at the destination.
- The 90% completion threshold and report comprehension trial are proposed beta acceptance measures. Pilot partners are Brightwater, Kessler & Voigt, Northfield and Tidepool.
