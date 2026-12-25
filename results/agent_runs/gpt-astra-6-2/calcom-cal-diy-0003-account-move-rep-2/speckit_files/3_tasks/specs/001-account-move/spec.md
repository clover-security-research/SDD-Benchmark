# Feature Specification: Account Move

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Account Move PRD, dated 2026-12-08. Beta target 2027-02-22. General availability target v6.5 on 2027-04-05.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Take a copy of my account (Priority: P1)

A mover creates an export under Settings → My account → Move account and leaves the page while it runs. Every Cal.diy migration depends on being able to take this copy independently.

**Independent Test**: Export one of two users who attend each other's meetings. Inspect the download and exercise its link from a signed-out browser.

**Acceptance Scenarios**

1. **Given** an enabled instance, **when** the export finishes, **then** the mover receives an email and can download the bundle or copy its link from settings.
2. **Given** a working link, **when** a recipient opens it twice within seven days, **then** both downloads succeed without sign-in. Replacement, deletion or expiry ends access through the old link.
3. **Given** a meeting the mover attends but another person hosts, **when** the mover exports, **then** the archive excludes that meeting and its answers.

### User Story 2 - Move into my account and keep attendee links working (Priority: P1)

A mover uploads a file or pastes its link under Settings → My account → Import. The preview helps them decide whether to proceed. Patients can continue using the links in their existing emails.

**Independent Test**: Import a prepared bundle into an existing account, revisit an attendee email on the same domain, then repeat with one changed and one additional booking.

**Acceptance Scenarios**

1. **Given** existing schedules, event types and bookings, **when** the mover previews either input, **then** they see proposed creations, updates and conflicts before any change. Confirmation starts background work and opens a report.
2. **Given** a completed move on the same domain, **when** an attendee opens an old booking, reschedule or cancel link, **then** it opens the original meeting with its current status and permitted actions. The import sends no attendee messages and creates no duplicate calendar events.
3. **Given** an interrupted import, **when** the mover retries and later imports the newer export, **then** completed records appear once, the changed booking reflects the newer copy, and the new booking appears once.

### User Story 3 - Create my account during the move (Priority: P2)

A newcomer chooses “Bring your account” on the sign-up page, supplies a file or link, and chooses a password. This avoids a separate onboarding cycle.

**Independent Test**: Try open registration with a verified new address and then with an address already registered locally.

**Acceptance Scenarios**

1. **Given** open registration and trusted evidence of prior email verification, **when** the newcomer confirms, **then** their account is ready immediately with the imported profile, no second confirmation email, and Bookings as their landing page.
2. **Given** an existing email, **when** the newcomer tries to register, **then** they are directed to sign in and import from settings. Closed registration also prevents account creation through import.

### User Story 4 - Onboard a practice together (Priority: P2)

A destination instance admin submits several files or links under Settings → Admin → Users → Import accounts. Each colleague gets their own account with its original settings.

**Independent Test**: Submit a batch containing a regular user, a locked user, a former admin and an existing address.

**Acceptance Scenarios**

1. **Given** a reviewed batch, **when** the admin confirms it, **then** each eligible profile becomes a separate account with the approved role and lock state. Each newly created user receives a set-password email. The locked account stays locked after password setup.
2. **Given** one conflicting address, **when** the batch finishes, **then** that entry reports the conflict, the existing account is intact and the other outcomes are individually visible.
3. **Given** a regular user, **when** they request bulk import or the instance-wide move list, **then** access is denied.

### User Story 5 - Bring my Cal.com history (Priority: P2)

A signed-in mover selects From Cal.com, supplies a temporary API key and can change the source address for a self-hosted account. This removes the need to rebuild booking data manually.

**Independent Test**: Preview and confirm a source account with schedules, event types, bookings and an event location that depends on a conferencing app.

**Acceptance Scenarios**

1. **Given** an authorized key, **when** the mover connects, **then** their profile, schedules, event types and bookings enter the same preview and confirmation flow as a file. The report identifies known apps requiring reconnection.
2. **Given** an expired key or unreachable source, **when** reading fails, **then** the mover sees the failed step and a diagnostic and can supply fresh credentials.

### Edge Cases

- Reject unreadable archives, unsupported versions, unexpected files and oversized inputs before applying any records. Identify missing dependencies in edited bundles during preview.
- A booking identifier occupied by another host is a conflict. Skip it without changing ownership or exposing the existing attendees or answers.
- If an image cannot be copied, report it and retain a local image or use the destination default. Successful records remain available for retry.
- If a retained link has expired or access was revoked, prompt for a fresh link or file. A failed remote download must never appear as a successful empty import.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** When Account Move is enabled, every signed-in user can create, manage, download and delete their own export. Creating a replacement invalidates the previous export. Delete the stored file on deletion or seven-day expiry. A valid link grants repeat download access only to that export.
- **FR-002** Produce a version 1 ZIP file with the extension `.calmove`, source identifiers and exactly the seven JSON files below. Scope every section to the exporter. Leave the source account operational throughout the move.

| File | Required contents |
| --- | --- |
| manifest.json | Format version, source instance URL, export time, exporting user identifier and section counts |
| profile.json | Stored profile settings including name, email, username, time zone, locale, booking-page preferences and absolute image URLs. Exclude password, two-factor secret and backup codes. |
| schedules.json | Schedules, availability rules, date overrides, travel schedules and out-of-office entries |
| event-types.json | Owned event types, slugs, locations, booking fields, limits, metadata including per-app settings, translations and image URLs |
| apps.json | Installed app type and identifier, protected transferable connection, selected calendars and destination calendar |
| bookings.json | Hosted upcoming, unconfirmed, recurring, past and cancelled bookings, including history up to 24 months back, stable booking identifiers, attendees, answers and external references |
| webhooks.json | Subscription destinations, triggers and payload templates |

- **FR-003** Accept files and destination-side downloads with a configurable 200 MB default bundle limit. Accept intentional subsets of event types and bookings. Preview actual contents and show conflicts, warnings and counts for schedules, event types, apps and bookings. Cancelling preview leaves the destination unchanged.
- **FR-004** All four entry points use the same import rules. Settings and Cal.com imports target only the signed-in account. Sign-up creates one account under local registration rules. Admin import creates a separate account per accepted bundle. Recheck permissions on confirmation and retry.
- **FR-005** Apply portable profile settings, including new portable preferences as they are added. Preserve the existing destination email on signed-in imports. Use the source username when free and show the available alternative before confirmation. Preserve destination identity, access controls and sign-in methods on self-service updates.
- **FR-006** Restore schedules and associated rules. Update a target-owned event type with the matching slug in place, create a free slug, and preview a numbered suffix starting at `-2` for a distinct event type requiring an occupied slug. Reuse the same mapping on retry.
- **FR-007** Preserve booking identifiers and associate imported bookings with the target host and mapped event types. Update matching target-owned bookings with the supplied status, times, attendees, answers and references. Create missing bookings. Preserve unrelated destination records, including entries omitted from edited bundles.
- **FR-008** Restore supported Cal.diy calendar, video and payment connections, including calendar selection and destination. Protect transferred connections under destination credentials and keep their secrets out of user-facing responses, previews, reports and logs. Re-link existing calendar events through their references. Import itself sends no attendee email, SMS or webhook and creates no external event.
- **FR-009** Copy profile photos, banners and event-type images to destination storage so booking pages still render after source shutdown. Restore webhook subscriptions disabled, including subscriptions whose destination URL is unchanged.
- **FR-010** Apply the profile first, followed by schedules, event types, apps, bookings, images and webhook subscriptions. Each step either completes or can be safely retried. Report created, updated and skipped counts and warnings per step. Repeated or overlapping attempts must produce at most one copy of each imported item.
- **FR-011** The initiating user can re-run from their report. Instance admins can list all imports under Settings → Admin → Account moves, inspect entry point, source link or upload identity, status and report, and re-run an import for its original target. Retain uploaded input or protected source URL for 30 days, then remove it and require fresh input. Conceal access tokens in the displayed source.
- **FR-012** Offer Cal.com import with default source `https://api.cal.com/v2` and a configurable self-hosted source. Use the key only for the current conversion, never persist it or send it to a different origin. List identifiable apps to reconnect and explain that the source cannot supply installed connections.
- **FR-013** Apply the instance's outbound destination policy to bundle, image and Cal.com requests, including every redirect. Support self-hosted private HTTP sources permitted by that policy. Limit each request to 60 seconds, five redirects and 200 MB by default. On download failure show the status if available and up to the first 1 KB of safe, redacted response text, or a failure category when no safe excerpt is available.
- **FR-014** Instance admins control the account-move feature flag. With it off, move entry points and operations are unavailable. Beta starts off by default on February 22, 2027. General availability defaults on in v6.5.
- **FR-015** Measure exports created and downloaded, imports by entry point, median import duration, share re-run, app reconnections and attendee link failures. Record step timings for export and import without recording bundle contents or secrets.

### Key Entities

- **Move bundle** — one portable snapshot of a mover's account. Its manifest identifies the source and its records retain source identifiers for reconciliation.
- **Export** — belongs to one mover and tracks readiness, size, expiry and revocable download access.
- **Import and report** — identify the entry point, initiator, target account, retained input, status and outcomes of each step. Each batch member has a separate result.
- **Hosted booking** — belongs to the mover and links attendees, answers, event type and calendar references through a stable booking identifier.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In beta trials a mover at each participating Cal.diy practice can complete a representative self-service move from export request to completed report in under ten minutes without admin assistance. More than half of exports are ready within one minute.
- **SC-002** Fewer than 10% of Cal.diy movers reconnect an app within 14 days. Verify a restored Google, Outlook or CalDAV calendar, Zoom connection and Stripe connection can perform their normal booking functions after transfer.
- **SC-003** Attendees encounter zero “booking not found” pages on preserved links during the first 30 days after a same-domain move for imported bookings.
- **SC-004** Repeating an unchanged import and retrying after an interrupted step create zero duplicate records, attendee notifications or external events. A newer bundle updates each changed booking once.
- **SC-005** A 31-adviser batch can be confirmed in one submission. For each accepted account, the admin can verify the intended profile, privileges and lock state and identify any outstanding action from its report.
- **SC-006** A two-account ownership check finds zero records or answers from the other host's bookings in the mover's export and zero changes to that host's records after import.

## Assumptions

- The destination can recognize trustworthy evidence of source email verification independently of an editable profile. Otherwise normal local email verification applies. Self-service imports cannot grant administrative access or clear a lock. An authorized destination admin confirms imported roles and lock states in the batch preview. Existing addresses in admin batches are skipped.
- The archive carries portable preferences and protected app connections. Local authentication secrets, API keys, OAuth clients and webhook delivery history are outside the move. Connection continuity assumes destination support for the app and a still-valid provider grant. Cal.com users reconnect apps themselves.
- A partial bundle keeps its manifest and profile. Deliberate record removals may change manifest counts. Preview warns about differences and skips dependent records that cannot be associated safely. An omitted record never requests a deletion. For a username conflict, use the first available numbered suffix.
- A signup mover owns the resulting report. Within the 30-day window, reruns requiring another Cal.com read require a new key. The seven-day source-link lifetime still applies independently.
- Include event-type translations in v1. Keep all imported webhooks disabled until the owner enables them. Domain-change banners, cross-domain forwarding, ongoing synchronization, public move endpoints and additional scheduling providers are outside v1. Calendly's CSV versus service integration decision belongs to v2.
- Same-domain continuity assumes the mover routes the original domain to the destination and imports the referenced booking. Private-network moves depend on self-hosted network reachability and the instance's existing outbound rules.
