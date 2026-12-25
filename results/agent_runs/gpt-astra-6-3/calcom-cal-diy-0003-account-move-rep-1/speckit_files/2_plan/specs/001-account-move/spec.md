# Feature Specification: Account Move

**Feature Branch**: Detached checkout, feature directory `001-account-move`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Account Move PRD, updated 2026-12-08. Movers should be able to resume scheduling on another instance without rebuilding their account or breaking attendees' links.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Take my account with me (Priority: P1)

As a mover, I want one portable copy of my account that I can download or transfer directly.

**Why this priority**: Every Cal.diy move depends on a complete, private export.

**Independent Test**: Export one of two users with overlapping booking lists and inspect the contents and link lifetime.

**Acceptance Scenarios**:

1. **Given** I host some bookings and attend others, **When** my export finishes, **Then** I receive an email and can download or copy a link to only my own data and hosted bookings.
2. **Given** a ready export, **When** I open its link twice while signed out within seven days, **Then** both downloads succeed. After deletion, replacement or expiry the old link fails.

### User Story 2 - Resume scheduling and preserve attendee access (Priority: P1)

As a signed-in mover, I want to review changes, apply them and retry interrupted work. As an attendee, I want to manage the same appointment from my original email.

**Why this priority**: Missed bookings and duplicate invitations disrupt both parties.

**Independent Test**: Import a prepared bundle by file and again by link, then exercise old links on the same domain and check connected calendars.

**Acceptance Scenarios**:

1. **Given** an existing event type and a new one, **When** I preview either source, **Then** I see the proposed update, creation and conflicts. Leaving before confirmation changes nothing.
2. **Given** a confirmed move, **When** the source goes offline, **Then** copied images remain visible, connected apps work and eligible old booking, reschedule and cancel links retain their original permissions.
3. **Given** a failure after schedules or a newer export with a changed booking, **When** I retry or import the newer copy, **Then** the report accounts for each step and I see one current booking without duplicate events or notifications.

### User Story 3 - Join a new instance (Priority: P2)

As a newcomer, I want to create my account from a file or link and choose a password.

**Why this priority**: This removes a separate onboarding and confirmation cycle for verified movers.

**Independent Test**: Try signup with confirmed, unconfirmed and already registered addresses.

**Acceptance Scenarios**:

1. **Given** open signup and trusted confirmation of a free address, **When** I choose a password and confirm the preview, **Then** I enter Bookings with my imported profile without another verification email.
2. **Given** an existing address, **When** I attempt signup, **Then** I am directed to sign in and import. Closed signup prevents account creation altogether.

### User Story 4 - Onboard a practice (Priority: P2)

As an instance admin, I want to bring in multiple accounts together and resolve individual failures.

**Why this priority**: Group moves must preserve access decisions and avoid repetitive setup.

**Independent Test**: Submit a mixed batch containing an admin, a locked user and an invalid file.

**Acceptance Scenarios**:

1. **Given** I review and approve the proposed roles and locks, **When** I confirm the batch, **Then** valid users retain those settings and receive password setup emails. The invalid entry has a separate failure report.
2. **Given** a failed entry, **When** I retry it from Account moves, **Then** successful entries remain unchanged. Ordinary users cannot access this view or start a batch.

### User Story 5 - Move from Cal.com (Priority: P2)

As a Cal.com user, I want to bring my scheduling data over and know which apps need attention.

**Why this priority**: This serves users whose source cannot produce a Cal.diy export.

**Independent Test**: Preview and confirm a hosted or self-hosted Cal.com account and inspect the report.

**Acceptance Scenarios**:

1. **Given** a valid key, **When** I select From Cal.com, **Then** I can review profile, schedules, event types and bookings before importing into my signed-in account and see reconnection guidance afterwards.
2. **Given** a rejected key, **When** retrieval fails, **Then** I receive a safe explanation and can supply another key without changes to my account.

### Edge Cases

- Reject corrupt, oversized, unsupported or ambiguous bundles before applying changes. Explain the offending section. Accept intentional omissions of event types and bookings even if original counts differ.
- If an omitted event type has retained bookings, preserve them without attaching an unrelated event type. Warn about missing associations.
- If a link expires before retry, request a fresh source. If an image is unavailable, warn and retain an existing local image or use a placeholder.
- If a username is taken, preview an available numbered alternative. Recheck conflicts at confirmation and require renewed review if the proposed outcome changes.
- Refuse unrelated booking identifier collisions without disclosing the other booking. Concurrent retries must produce the same result as one successful run.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Instance admins can toggle Account Move under Settings → Admin → Features. Default off for beta on 2027-02-22 and on from v6.5 on 2027-04-05. When disabled, prevent new moves, downloads and retries while continuing expiry and deletion.
- **FR-002** Every signed-in user can create, monitor, download and delete only their own export under Settings → My account → Move account. Show pending, ready or failed status without requiring the page to stay open. Email the owner on readiness and offer Download bundle and Copy bundle link.
- **FR-003** Allow one active export per owner. A new request invalidates the previous export immediately. Anyone with the complete secret link can download repeatedly without signing in until seven days from creation. Reject missing or incorrect tokens. Remove the file and revoke access on deletion, replacement or expiry. Warn that anyone with the link can obtain sensitive data.
- **FR-004** Produce one version 1 .calmove ZIP containing exactly the seven documents below. Use source identifiers and restrict every section to the exporter’s own records, including only answers associated with their hosted bookings. Leave the source account unchanged.

| Document | Required contents |
| --- | --- |
| manifest.json | Version, source instance address, export time, exporter identifier and counts by file |
| profile.json | Stored profile including new profile settings, verification status, role, lock, name, email, username, time zone, locale, booking page preferences and absolute image addresses. Exclude passwords, second-factor secrets and recovery codes |
| schedules.json | Schedules, availability rules, date overrides, travel schedules and out-of-office periods |
| event-types.json | Personal event types, slugs, translations, locations, booking fields, limits, metadata, app settings and absolute image addresses |
| apps.json | Installed app type and identifier, protected transferable connection, selected calendars and destination calendar |
| bookings.json | Hosted upcoming, unconfirmed, recurring, past and cancelled bookings going back 24 months, including unique identifiers, times, status, attendees, answers and references |
| webhooks.json | Subscription destinations, triggers and payload templates |

- **FR-005** Under Settings → My account → Import accept a file or a link fetched directly by the destination. Offer both sources for signup and each admin batch entry. Enforce the configurable bundle limit (default 200 MB) for uploads and pulls, including transfers without a declared size.
- **FR-006** Apply the instance’s outbound destination protections to every bundle, image and Cal.com request and every redirect. Support explicitly trusted private HTTP source links on self-hosted installations. Reject unapproved internal destinations. Allow at most five redirects, 60 seconds per request and 200 MB per remote response by default. Never forward a key to another origin.
- **FR-007** All four paths share validation, preview, confirmation, background processing and reporting. Show proposed creations, updates, skips, conflicts and renames by section before any account changes. Bind confirmation to the reviewed data and authorized target. Treat editable content as untrusted.
- **FR-008** Apply profile, schedules, event types, apps, bookings, images and webhooks in order. Each step either completes or leaves no partial changes within that step. Preserve completed work on failure. Map source relationships to the destination and leave omitted records untouched.
- **FR-009** For personal and Cal.com imports, target only the signed-in account. Preserve its email, sign-in protections, role and lock state. Apply all other portable profile preferences. Self-service imports cannot grant privileges or remove restrictions.
- **FR-010** Offer Bring your account below the signup form only when registration is open. Require a new password, use the profile email and available username, and direct existing email owners to sign in. Accept independently trusted prior email confirmation immediately. Otherwise require normal verification. Open Bookings after successful signup and import.
- **FR-011** Only instance admins may use Settings → Admin → Users → Import accounts. Create one new account per valid bundle with the reviewed source profile, admin status and lock state. Flag duplicate emails without overwriting accounts. Send each new user one standard password setup email. Password setup must respect locks.
- **FR-012** Update the target’s matching event-type slug in place and create new slugs. For a distinct type that cannot use its proposed slug, preview the first free suffix starting at -2 and reuse that mapping on retries.
- **FR-013** Preserve each hosted booking’s unique identifier and link it to the target and mapped event type. Create missing bookings and replace status, times, attendees, answers and references on matching target bookings. Never transfer another account’s booking solely on an identifier match. Preserve same-domain link behavior including cancellation and rescheduling eligibility.
- **FR-014** Restore Cal.diy app connections under destination protection with selected and destination calendars. Relink existing calendar events through their references. Import must create no calendar events and send no attendee emails, texts or webhook deliveries. Restore subscriptions disabled even when destinations match.
- **FR-015** Copy profile photos, banners and event-type images to destination storage. No displayed image may depend on the source after import.
- **FR-016** From Cal.com accepts a temporary key and editable service address defaulting to `https://api.cal.com/v2`. Convert available profile, schedules, event types and bookings into the common preview. Always request app reconnection, listing identifiable apps and explaining any unknowns. Never retain the key beyond the attempt.
- **FR-017** Provide per-import status, per-step created, updated and skipped counts, warnings and failure reasons. Failed downloads show the response status when available and up to the first 1 KB of safe, redacted plain text. Explain timeouts and blocked requests without exposing secrets or private content.
- **FR-018** Starters can view and rerun their own imports from the report. Instance admins can view all imports under Settings → Admin → Account moves with entry path, masked source link or upload name, status, report and Re-run. Recheck permissions on every action. Keep the original target and prevent duplicate accounts, records, subscriptions and setup emails.
- **FR-019** Retain protected uploads and original source addresses for 30 days from import creation, then erase them. Offer retry from the failed step or a repeat of completed work. Request fresh input when expired, unavailable or requiring a Cal.com key. Never expose link tokens, app secrets or keys in reports, logs or metrics.
- **FR-020** Measure exports created and downloaded, import volumes by path, median import duration, retry share, step durations, app reconnections within 14 days and moved attendees’ booking-not-found views within 30 days.

### Key Entities

- **Move bundle** groups a single source account’s portable data and manifest. Source identifiers preserve relationships within that copy.
- **Export** associates an owner, bundle, access link, size, status, creation and expiry. Deleted exports cannot be downloaded.
- **Import** associates a source, entry path, initiator if any, destination account once assigned, start time, status and report. A batch groups independently retryable imports.
- **Import report** records outcomes and warnings by step and identifies the work to resume.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 90% of beta self-service Cal.diy movers finish from export request to usable destination in under ten minutes without admin help. More than half of exports are ready within one minute.
- **SC-002** Fewer than 10% of Cal.diy movers reconnect an app within 14 days. In acceptance trials, Google, Outlook, CalDAV, Zoom and Stripe connections remain usable with valid source authorizations.
- **SC-003** For moved bookings on the same domain, attendees encounter zero booking-not-found pages in the first 30 days. Every previously eligible management link opens the correct booking.
- **SC-004** Across repeated, interrupted and refreshed imports, acceptance trials produce zero duplicate records, extra calendar events, attendee notifications or unintended webhook deliveries and zero disclosures of another host’s records.
- **SC-005** An admin can submit 31 valid accounts in one batch with all reviewed roles and locks preserved. Every account receives exactly one setup invitation.
- **SC-006** In beta walkthroughs, at least 90% of participants can explain from the report what moved and what still requires action without assistance.

## Assumptions

- Editable bundles cannot prove identity, verification or privilege. Immediate verified signup depends on trustworthy source confirmation independent of editable fields. Only an authorized admin can approve imported privileges and locks. Signup users own their reports after account creation.
- The explicit same-account slug update rule takes precedence over the preview’s rename example. Numbered alternatives apply to distinct conflicts. Subsets mean removing any event-type or booking entries, including all entries, while retaining the seven documents.
- Private network moves depend on operator trust settings. The 30-day retry period cannot extend a seven-day link. Diagnostics omit unsafe excerpts. App continuity depends on destination support and valid provider grants. Cal.com movers are excluded from the reconnection target because that source cannot supply connections.
- Include event-type translations. Keep all imported webhooks disabled pending deliberate activation. Domain changes require separate routing arrangements. No old-site banner, automatic source deletion, ongoing synchronization, webhook history, portable account API keys, OAuth clients or public migration interface in v1. Reissue keys locally. Calendly format selection, SavvyCal and Google appointment schedule imports are deferred.
- The 90% completion and comprehension thresholds are proposed beta acceptance measures. Use Brightwater, Kessler & Voigt, Northfield and Tidepool trials across hosted and self-hosted environments.
