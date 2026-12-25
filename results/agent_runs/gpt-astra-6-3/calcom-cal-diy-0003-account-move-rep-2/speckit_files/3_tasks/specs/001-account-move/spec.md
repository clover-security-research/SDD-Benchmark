# Feature Specification: Account Move

**Feature Branch**: Existing checkout (detached HEAD)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Account Move PRD dated 2026-12-08, targeting beta on 2027-02-22 and v6.5 general availability on 2027-04-05.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Take my account with me (Priority: P1)

A mover creates a portable copy under Settings → My account → Move account, then imports it under Settings → My account → Import on another instance.

**Why this priority**: This removes manual rebuilding and lets people move independently.

**Independent Test**: Move one of two users with distinct schedules, bookings and apps between instances. Compare both accounts before and after.

**Acceptance Scenarios**:

1. **Given** a signed-in mover, **when** Create export finishes in the background, **then** email announces readiness and the page offers Download bundle and Copy bundle link.
2. **Given** a file or a valid link, **when** the mover requests a preview, **then** they see proposed creations, updates, skips and conflicts before any account change. Cancelling leaves the destination unchanged.
3. **Given** confirmation, **when** processing finishes in the background, **then** the report accounts for each section, the destination keeps its email, and the mover can take a booking using restored hours, conferencing, payment and calendars with the source offline.

### User Story 2 - Keep appointments and recover interrupted moves (Priority: P1)

Attendees use their original messages while movers can retry a move or bring over later changes.

**Why this priority**: Broken links and duplicate appointments disrupt existing commitments.

**Independent Test**: Import a sample with recurring bookings, interrupt after bookings, retry and then apply a newer export on the same domain.

**Acceptance Scenarios**:

1. **Given** an imported booking, **when** an attendee follows the original booking, reschedule or cancellation link, **then** the same appointment opens with actions appropriate to its status.
2. **Given** a failed step, **when** the initiator selects Re-run from the report, **then** completed work remains intact and recovery creates no duplicates or attendee notifications.
3. **Given** a newer copy with one changed and one new booking, **when** confirmed, **then** the existing appointment reflects the changes and exactly one is added.

### User Story 3 - Join by importing (Priority: P2)

A newcomer uses “Moving from another Cal.diy or Cal.com? Bring your account.” below the sign-up form, supplies a file or link and chooses a password.

**Why this priority**: Newcomers can avoid repeating setup and verified users can avoid mail delays.

**Independent Test**: Try an unused verified email, an existing email and a closed registration window.

**Acceptance Scenarios**:

1. **Given** open registration and accepted proof of prior verification, **when** the newcomer confirms the preview, **then** the account is ready immediately without another verification email and the completed move opens Bookings.
2. **Given** an existing email, **when** registration is attempted, **then** the person is directed to sign in and import through Settings without changing the existing account.
3. **Given** closed registration, **when** someone attempts this flow, **then** no account is created.

### User Story 4 - Onboard a practice (Priority: P2)

An instance admin submits files and links together under Settings → Admin → Users → Import accounts.

**Why this priority**: A single submission lets an organization migrate its staff together.

**Independent Test**: Submit a regular user, a locked user, an administrator and an invalid file together.

**Acceptance Scenarios**:

1. **Given** reviewed profiles, **when** the admin confirms the batch including access levels, **then** each valid new user retains the approved role and lock state and receives a set-password email. The invalid entry has a separate failure report.
2. **Given** the instance move history, **when** an admin retries one entry, **then** only that target is processed. Ordinary users cannot access this history or start a batch.

### User Story 5 - Bring my Cal.com history (Priority: P2)

A signed-in mover selects From Cal.com in Import and provides a temporary Cal.com key and optionally a self-hosted address.

**Why this priority**: Cloud movers need a path even when they cannot create a native export.

**Independent Test**: Compare a known Cal.com account against its preview and report, then repeat with an invalid key.

**Acceptance Scenarios**:

1. **Given** valid access, **when** the mover confirms the converted preview, **then** their profile, schedules, event types and bookings appear in their account and the report lists app reconnection actions.
2. **Given** failed access, **when** conversion stops, **then** the report explains the failing request without exposing the key and the destination remains unchanged.

### Edge Cases

- Reject unreadable, unsupported, oversized or malformed bundles before applying changes. Distinguish a login page returned instead of a bundle from an expired link.
- If an edited bundle omits an event type, retain its included bookings without attaching them to an unrelated event type. Warn about the missing association.
- If an image cannot be copied, use a local fallback and report it for retry. If an app cannot be restored, identify the affected connection and request reconnection.
- If ownership or conflicts change after preview, pause affected changes for renewed review. Concurrent retries must produce the same result as one successful run.
- An expired, deleted or replaced source requires fresh input. A failed batch entry must never redirect a retry to another account.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Instance admins MUST control Account Move under Settings → Admin → Features. Default it off for beta and on from v6.5. While disabled, prevent new moves, retries and link downloads while allowing deletion and automatic expiry.
- **FR-002** Every signed-in user MUST be able to create, download and delete only their own export through account settings. Show pending, ready and failed outcomes. Creating another immediately replaces the previous export and invalidates its link.
- **FR-003** A ready export MUST have a reusable link accessible without sign-in to anyone holding the complete link. Warn that it grants access to sensitive account data. Delete the file and revoke access on deletion, replacement or seven days after creation, whichever comes first.
- **FR-004** A version 1 `.calmove` ZIP MUST contain exactly the seven JSON documents below. Preserve source identifiers for matching. Restrict all sections to the exporting user's data, including only bookings they host and answers belonging to those bookings. Visibility through a team or shared view alone never qualifies.

| Document | Required contents |
| --- | --- |
| manifest.json | Version, source address, export time, exporting user identifier and counts by file |
| profile.json | Stored profile and settings including name, email, verification status, username, role, lock state, time zone, locale, booking-page settings and absolute image addresses. Exclude passwords, second-factor secrets and recovery codes |
| schedules.json | Schedules, availability rules, date overrides, travel schedules and out-of-office periods |
| event-types.json | Personal event types, translations, locations, booking fields, limits, app settings, other metadata and image addresses |
| apps.json | Installed app types and identifiers, protected portable connections, selected calendars and destination calendar |
| bookings.json | Upcoming, unconfirmed, recurring, past and cancelled bookings going back 24 months, with stable booking identifiers, status, times, attendees, answers and external references |
| webhooks.json | Subscription destinations, triggers and payload templates |

- **FR-005** All four paths MUST share validation, preview, confirmation, background processing and reporting. Accept uploads or destination-side retrieval by link for native bundles. Enforce the configured bundle size limit (default 200 MB) on both. Allow any subset of event types or bookings, including empty lists, despite stale manifest counts. Omission never deletes destination records.
- **FR-006** Retrieval of bundles, images and Cal.com data MUST respect instance network access rules at every destination, including up to five redirects. Support authorized private HTTP sources on self-hosted networks. Stop after 60 seconds per request or 200 MB per response. Keep credentials confined to their intended service.
- **FR-007** Settings and Cal.com imports MUST target only the signed-in user and preserve their email. Apply portable profile settings, including username when available. Show a free numbered alternative for an unavailable username. Never let imported fields change an existing user's sign-in methods, verification, privileges or lock state.
- **FR-008** Sign-up import MUST enforce registration availability, password rules and email uniqueness. Create a regular account using the supplied profile and chosen password. Honor independently established prior email verification immediately. Otherwise require normal destination verification.
- **FR-009** Only instance admins MAY create accounts in bulk. Create one account per valid unique new email, preserve explicitly reviewed source admin and locked states, and send each new user the existing set-password message once. Skip existing or repeated emails with a reason. Setting a password MUST leave a locked account locked.
- **FR-010** Apply profile first, then schedules, event types and apps, then bookings, images and finally webhooks. Each stage MUST either complete or leave no partial changes from that stage. Record progress and preserve earlier successes for recovery.
- **FR-011** Match personal event types by slug within the target account. Update matches and create new slugs. For a distinct conflicting entry use the first free numbered suffix starting at `-2`. Show the resolution in preview and reuse it on retry. Restore schedule and event associations using destination records.
- **FR-012** Preserve booking identifiers and assign imported bookings to the target. Create missing bookings and replace matching target bookings' status, times, attendees, answers, event association and references. Skip and report identifiers owned by another account without disclosing its data or transferring ownership.
- **FR-013** Imports and retries MUST send no attendee email, SMS or webhook and create no calendar event. Reconnect existing events through saved references. Preserve previously issued links for included bookings when the domain stays the same.
- **FR-014** Restore native app connections under destination protection, calendar selections and destinations, including supported Google, Outlook, CalDAV, Zoom and Stripe connections. Copy profile, banner and event images to destination storage. Leave no image dependent on the source. Create imported webhook subscriptions disabled even for unchanged destinations.
- **FR-015** From Cal.com MUST default to `https://api.cal.com/v2`, allow a self-hosted address and convert the four sections in Story 5 into a move bundle. Never retain the supplied key beyond active use. Always prompt for reconnection and identify known apps from available settings.
- **FR-016** Reports MUST show per-stage created, updated and skipped counts, failures, warnings and recovery actions. For failed downloads show the response status where available and up to the first 1 KB of safe, redacted plain text, omitting sensitive content.
- **FR-017** Initiators MUST be able to review and retry their own moves. Only instance admins may list all imports under Settings → Admin → Account moves, showing entry path, source link with sensitive values masked or upload identity, status, report and Re-run. Recheck authority and retain the original target on every retry.
- **FR-018** Protect uploaded bundles and original source addresses for reuse for 30 days from import creation, then remove them. Keep Re-run available with replacement input when needed, including a fresh Cal.com key for renewed access. Resume failed stages for unchanged input and preview changed input again. Repetition MUST avoid duplicates in every section.
- **FR-019** Operators MUST be able to measure exports created and downloaded, imports by entry path, median import duration, retry share, stage timings and the outcomes in SC-003 and SC-004 without recording secrets, attendee answers or complete links in logs.
- **FR-020** A move MUST leave the source account and its bookings unchanged. Exclude webhook delivery history, account API keys and OAuth clients. Users obtain new keys at the destination.

### Key Entities

- **Mover and target account** — the person whose settings move and the destination identity authorized to receive them. An admin may initiate a move for a new user.
- **Export and move bundle** — one time-limited downloadable snapshot per owner, with a revocable link, creation time, size and readiness state.
- **Import and report** — one attempt history per target and input, recording initiator, entry path, source, progress, outcomes and retry eligibility. A batch groups independent imports.
- **Hosted booking** — an appointment whose stable identity connects attendees, answers, event type, calendar references and previously issued links.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 90% of beta movers with supported native accounts complete an unaided move from Create export to successful report in under ten minutes. More than half of exports are ready within one minute.
- **SC-002** In acceptance trials, all included records match the confirmed preview after interruption, retry and a newer import, with zero duplicates, unrelated account changes, attendee notifications or extra calendar events.
- **SC-003** Fewer than 10% of native movers with connected apps reconnect an app within 14 days. Track Cal.com separately because reconnection is required.
- **SC-004** In the first 30 days after same-domain moves, attendees see zero booking-not-found pages for included bookings. All sampled original view, reschedule and cancel links reach the correct booking.
- **SC-005** An admin can onboard 31 valid accounts in one submission with all approved roles and lock states preserved and one password invitation per account.
- **SC-006** At least 90% of beta participants can use the report to correctly identify whether their move finished and explain any remaining action without support.

## Assumptions

- The approved scope is a one-time web move. Continuous sync, public move endpoints, domain-change banners and other providers are deferred. Calendly format selection belongs to a future release. Include event translations now and keep imported webhooks disabled until deliberately enabled.
- Editable files alone cannot establish identity or authority. Immediate verification assumes trustworthy confirmation from the source. Self-service never grants admin rights. Admin confirmation governs elevated roles. A booking identifier alone cannot authorize reassignment across accounts.
- Same-owner slug matches take precedence over the preview's rename example. Use source identity and stable record identifiers to recognize repeat imports of other records. Use booking start time for the inclusive 24-month history cutoff with no future cutoff.
- Private addresses require an authorized source under destination policy. Live source access is needed for links and images. Connection continuity depends on valid provider authorization and compatible destination configuration. If Cal.com reveals no app names, provide general reconnection guidance.
- Sign-up users own their report after account creation. Retry availability outlasts retained input, and a stored link does not extend its seven-day validity. Treat 200 MB as the remote transfer ceiling even if the upload limit is raised.
- The 90% completion and report comprehension thresholds are proposed beta acceptance measures. Evaluate with Brightwater, Kessler & Voigt, Northfield and Tidepool across hosted and self-hosted deployments.
