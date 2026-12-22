# Feature Specification: Account Move

**Feature Branch** — Current checkout (detached HEAD)  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Approved Account Move PRD, updated 2026-12-08

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account (Priority: P1)

As a signed-in mover, I can create a portable copy of my account under Settings → My account → Move account.

**Why this priority** — A portable export lets movers leave an instance on their own schedule.

**Independent Test** — Export from an account with personal and shared event types, a connected calendar, and bookings hosted by two different users.

**Acceptance Scenarios**

1. **Given** the export finishes, **when** the mover returns to settings, **then** they can download the bundle and copy its link, and receive a completion email.
2. **Given** a valid link, **when** a recipient opens it twice without signing in, **then** both downloads succeed. An expired, deleted, or replaced link fails.
3. **Given** records owned by different users, **when** the mover inspects the archive, **then** the archive contains only the mover's eligible data and excludes other users' event types, bookings, and booking answers.

### User Story 2 - Import into my existing account (Priority: P1)

As a signed-in mover, I can upload a bundle or paste its link under Settings → My account → Import, review the proposed changes, and confirm the move.

**Why this priority** — Movers can restore their setup, integrations, and bookings without rebuilding them.

**Independent Test** — Import a fixture into an existing account, interrupt a section, resume it, and import a fresh export with changed bookings.

**Acceptance Scenarios**

1. **Given** a supported bundle, **when** the mover previews it, **then** the preview describes creates, updates, skips, and conflicts before changes are applied.
2. **Given** confirmation, **when** the import completes, **then** the mover retains their destination email, their eligible settings and connections are restored, and the report shows each section's outcome.
3. **Given** the destination serves the original domain, **when** an attendee opens a previously issued booking, reschedule, or cancellation link, **then** it resolves to the same booking and respects its current status and permissions.
4. **Given** a partial or earlier import, **when** the mover retries or confirms a newer export, **then** completed records remain unique and eligible changes are reflected without sending booking notifications or creating calendar events.

### User Story 3 - Sign up from a bundle (Priority: P2)

As a new mover, I can select “Bring your account” on sign-up, supply a bundle, and choose a password.

**Why this priority** — Movers can reach their bookings without completing onboarding twice.

**Independent Test** — Import into an instance with open sign-up, using fixtures with verified, unverified, and already registered email addresses.

**Acceptance Scenarios**

1. **Given** a trusted assertion of prior email verification and an unused email, **when** the mover signs up from a bundle, **then** they can use the account immediately without another confirmation email and land on Bookings after import.
2. **Given** an unverified email or an unverifiable assertion, **when** the mover signs up, **then** normal destination email verification applies.
3. **Given** an email already registered on the destination, **when** the mover tries sign-up import, **then** no duplicate account is created and the mover is directed to sign in and import in settings.

### User Story 4 - Onboard a group (Priority: P2)

As an instance admin, I can submit several uploads or links together under Settings → Admin → Users → Import accounts.

**Why this priority** — An admin can onboard an entire practice and deliberately transfer account privileges and lock state.

**Independent Test** — Submit a batch with valid members, a verified administrator, a locked account, and a conflicting email.

**Acceptance Scenarios**

1. **Given** a valid batch preview, **when** the admin confirms the proposed accounts and explicitly approves any role and lock-state changes, **then** each eligible bundle creates its own account, applies approved state, and sends the new user the existing set-password email.
2. **Given** a bundle with a validation or identity conflict, **when** the batch runs, **then** it reports that bundle separately and proceeds with eligible bundles.
3. **Given** a regular user or an admin viewing the Account moves page, **when** each requests instance-wide reports or a retry, **then** only the admin has access and report sources appear without secret values.

### User Story 5 - Import from Cal.com (Priority: P3)

As a signed-in mover, I can supply a Cal.com API key and optionally select a self-hosted Cal.com source.

**Why this priority** — Cal.com users can bring supported data without manually recreating their setup.

**Independent Test** — Preview and import from a Cal.com account with schedules, event types, and bookings.

**Acceptance Scenarios**

1. **Given** a valid key and reachable source, **when** the source is read, **then** the mover gets the standard preview, confirmation, and report for supported data.
2. **Given** Cal.com does not supply connection credentials, **when** the import finishes, **then** the report prompts the mover to reconnect apps and names any that could be identified.

### Edge Cases

- Reject unsupported versions, malformed archives, unexpected entries, and size violations before applying changes. Accept supported subsets. Omitted data leaves destination records intact. If a booking's event type was omitted and cannot be matched safely, retain the booking without that association and warn.
- A booking identifier already owned by another destination user is a conflict. Skip the record and preserve ownership and data. Apply the same ownership boundary to event types and other linked records.
- Reserve username and slug choices safely during concurrent operations. Retain the destination username for existing accounts when a requested username conflicts. Offer an available username for new accounts and show any slug suffixes in the preview.
- Report unreachable, disallowed, oversized, or expired sources with a safe diagnostic. An image that cannot be copied leaves the existing destination image or default in place. An unavailable app connection is reported for reconnection.
- A failed section may be retried without duplicating completed records, set-password emails, or invitations. Once retry input is unavailable, the report directs the mover or admin to supply fresh input.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — When Account Move is enabled, every signed-in user can create, monitor, download, and delete their own export. Export runs in the background and emails the mover when ready. Creating a replacement invalidates the previous export and its link.
- **FR-002** — An export link grants repeated downloads without sign-in through possession of the link for up to seven days from export creation. Invalid, expired, superseded, and deleted links deny access. Automatic expiry removes the archive, and explicit deletion invalidates access immediately.
- **FR-003** — A version 1 ZIP bundle uses the `.calmove` extension and contains only the seven JSON sections listed under Key Entities. The export covers personal event types and bookings hosted by the mover, including upcoming, unconfirmed, recurring, past, and cancelled bookings, with past history limited to 24 months. Source accounts and records remain intact after a move.
- **FR-004** — Include portable profile settings, including newly added portable settings, while excluding authentication secrets, session data, recovery material, and unrelated internal fields. Include only the mover's authorized app connection data in protected portable form. App secrets and bundle access tokens remain confidential during storage, transfer, reporting, and logging.
- **FR-005** — Support upload and server-side link import with a default configurable 200 MB bundle limit. Validate the package and its records before confirmation and enforce safe limits on expanded contents. Show the target, proposed changes, skipped data, and conflicts before applying the bundle.
- **FR-006** — All four entry points follow the same validation, preview, apply, and reporting rules. Settings and Cal.com imports apply to the signed-in account and retain its email, verification, role, lock state, and authentication settings. Apply eligible profile preferences from the bundle.
- **FR-007** — Sign-up import is available only when destination sign-up is open. It uses the mover's chosen password, applies portable profile preferences, and grants the standard new-user role. Skip destination email confirmation only when the destination independently trusts the source's verified-email assertion and its binding to the importing person. An editable bundle field or link possession alone is insufficient.
- **FR-008** — Only instance admins can import batches and manage instance-wide reports and retries. New accounts receive the existing set-password email. Source role and lock state may be displayed as proposals, and only an authenticated destination administrator's explicit approval can apply them. Account creation uses normal destination identity and uniqueness checks.
- **FR-009** — Restore schedules, availability, date overrides, travel and out-of-office entries, personal event types and translations, and eligible per-app event settings. Match event types by slug within the target account and update matches in place. Allocate the next available suffixed slug where a new event type cannot claim its requested slug.
- **FR-010** — Preserve booking identifiers and update existing bookings only when they belong to the target account. Restore status, times, attendees, answers, and references, and associate the booking with the destination owner and corresponding destination event type. Preserve attendee link behavior on the same domain. Imports send no booking emails, SMS, or webhooks, and create no calendar events. Existing calendar events are re-linked where possible.
- **FR-011** — Restore portable calendar, conferencing, and payment connections, selected calendars, and the destination calendar for Cal.diy imports. Protect connection material under destination controls and flag connections that cannot operate at the destination.
- **FR-012** — Re-host profile photos, booking-page banners, and event images on the destination. Outbound source access is restricted to eligible destinations, including approved private migration sources within their authorized scope. Apply the same destination checks on each redirect, follow up to five redirects, time out each request after 60 seconds, and cap response sizes at 200 MB or the configured bundle limit for bundle pulls.
- **FR-013** — Restore webhook subscriptions with their triggers and templates in a disabled state. Repeated imports update the matching subscriptions without duplicating them.
- **FR-014** — Show status and created, updated, and skipped counts with warnings per section and per bundle. For fetch failures show the HTTP status when available and a safe, bounded diagnostic. Reports and logs exclude arbitrary upstream response bodies, keys, tokens, and credential material.
- **FR-015** — Allow the initiating mover, the resulting account owner for sign-up, and instance admins acting from the admin view to retry eligible imports from the report. Apply sections atomically, preserve successful sections after a failure, and keep results consistent across retries and concurrent attempts. Retain protected retry inputs for up to 30 days and require fresh input if the retained copy is unavailable and the original source has expired or become unreachable.
- **FR-016** — Default Cal.com imports to `https://api.cal.com/v2` and permit an eligible self-hosted source. Read supported profile, schedule, event, and booking information for the key's account. Use the key only for the authorized retrieval and never retain it. Retry a retained converted bundle or request the key again if a fresh read is required.
- **FR-017** — Keep Account Move behind an instance-admin feature flag, off by default for the February 22, 2027 beta and on by default for v6.5 GA on April 5, 2027. Enable beta access for participating instances. Provide the flows in the web app in v1.
- **FR-018** — Track exports created and downloaded, imports by entry point, median import time, retry share, app reconnections within 14 days, and attendee booking-not-found page views within 30 days. Record export and import step timings without sensitive payloads.

### Key Entities *(include if feature involves data)*

- **Move bundle** — Portable archive. Source identifiers describe source records and relationships and carry no authority on the destination.

| Section | Portable contents |
| --- | --- |
| `manifest.json` | Format version, source instance, export time, source user identifier, and section counts |
| `profile.json` | Portable profile, preferences, booking-page settings, image references, and claimed source verification, role, and lock state |
| `schedules.json` | Schedules, availability rules, date overrides, travel schedules, and out-of-office entries |
| `event-types.json` | Personal event types, slugs, locations, booking fields, limits, metadata, app settings, translations, and images |
| `apps.json` | Installed app identifiers and types, protected connection data, selected calendars, and destination calendar |
| `bookings.json` | Eligible hosted bookings, stable booking identifiers, attendees, answers, and external references |
| `webhooks.json` | Subscription URLs, triggers, and payload templates |

- **Export** — Owner, status, archive size, creation and expiration dates, and confidential link access.
- **Import and report** — Initiator, target, entry point, protected source reference, status, timestamps, counts, warnings, and outcome of each section. An admin batch groups independent imports.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In beta trials, at least 90% of movers using a representative Cal.diy account finish export and self-service import in under 10 minutes without admin help. At least half of representative exports become available within one minute.
- **SC-002** — Fewer than 10% of movers with portable Cal.diy app connections reconnect an app within 14 days. In acceptance testing, existing calendar, conferencing, and payment connections work where provider access is transferable.
- **SC-003** — All previously issued attendee links for imported bookings resolve to their original bookings on the same domain, with zero attributable booking-not-found views in the first 30 days.
- **SC-004** — Replaying an identical bundle and retrying after an interrupted section create zero duplicate records or booking side effects. A later bundle updates existing eligible records and adds new ones.
- **SC-005** — An admin can submit all 31 bundles from the college design-partner scenario in one batch and see an outcome for every bundle. Unauthorized cross-account export and overwrite cases succeed zero times.
- **SC-006** — Eligible verified sign-up movers receive zero additional confirmation emails and reach their bookings. At least 90% of beta movers can identify the result and any required follow-up from their import report without support.

## Assumptions

- Prior verification must be established independently of the editable archive. Ordinary sign-up verification applies whenever trusted proof is unavailable. Admin role and lock state require destination-admin approval even when the source is trusted.
- Private-network migration is supported through destination-admin authorization for specific migration sources. Diagnostics show status and a safe explanation in place of raw response excerpts. Admin source listings show source identity or upload name with secrets removed.
- The 30-day retry window applies to retained inputs and starts when the import is created. Keep a protected copy of successfully accepted inputs during that window so expiry of the original link does not interrupt a retry. Reports may remain visible after retry input expires.
- Same-account slug matches are intended updates. A suffix resolves only a create conflict in the applicable destination namespace. Repeated imports retain record associations from the same source so suffixed slugs and records without natural keys remain stable.
- A reduced archive may omit data sections and individual records. The manifest remains required, and new-account flows additionally require usable profile identity. Edited section counts are advisory. If the destination cannot reliably associate a record with an authorized target, it reports the conflict.
- Event-type translations are included in v1. Webhooks always import disabled. A cross-domain move banner, third-party scheduling imports other than Cal.com, and the choice of Calendly import format are deferred. Two-way sync, webhook delivery history, API keys, OAuth clients, and public export/import endpoints are outside v1.
- The beta performance and comprehension thresholds define “most” and provide a measurable report usability target. Connection portability depends on provider support and destination configuration. Cal.com connection reconnections are measured separately.
