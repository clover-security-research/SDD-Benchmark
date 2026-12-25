# Feature Specification: Account Move

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-24  
**Status**: Draft specification for an approved feature  
**Input**: Account Move PRD, updated 2026-12-08

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Take my account with me (Priority: P1)

A mover opens **Settings → My account → Move account** on the old instance and creates an export while continuing to use the account.

**Why this priority**: One portable file replaces a manual inventory of settings and bookings.

**Independent Test**: Export one of two users on the same instance and compare the archive against both users' records.

**Acceptance Scenarios**:

1. **Given** a signed-in mover, **when** the export finishes, **then** they receive an email and can download the bundle or copy its link.
2. **Given** a ready export, **when** the mover creates a replacement or deletes the export, **then** the old link stops working, and the source account and its bookings remain available.

### User Story 2 - Restore my practice and keep attendee links working (Priority: P1)

A signed-in mover opens **Settings → My account → Import**, uploads the file or pastes the link, reviews changes, and confirms. An attendee can still manage a booking from the original email after the domain moves.

**Why this priority**: Keeping appointments, calendars and links working lets the mover resume taking bookings immediately.

**Independent Test**: Import a prepared bundle twice, switch the original domain to the destination, and open an attendee's original links.

**Acceptance Scenarios**:

1. **Given** a link and an existing event type with a matching slug, **when** the mover previews the import, **then** the destination retrieves the file and shows the proposed update without changing the account.
2. **Given** a confirmed import, **when** the mover opens the report, **then** it accounts for each section, the existing sign-in email still works, and the imported schedules, event types and app selections are available.
3. **Given** a hosted booking, **when** the attendee opens its original view, reschedule or cancel link on the same domain, **then** each opens the correct booking with the same permitted actions.
4. **Given** an interrupted import followed by a newer export, **when** the mover retries and then imports the newer bundle, **then** changed bookings reflect their latest details, each appointment appears once, and attendees receive no import notifications.

### User Story 3 - Sign up with my bundle (Priority: P2)

A newcomer selects “Bring your account” on the sign-up page, supplies a file or link, and chooses a password.

**Why this priority**: A verified mover can start work without rebuilding a profile or waiting for a second confirmation email.

**Independent Test**: Try the same verified identity first on an empty destination and then on one with a matching email.

**Acceptance Scenarios**:

1. **Given** open registration and trustworthy evidence of prior email verification, **when** the newcomer confirms, **then** the destination creates their account, restores its contents and opens Bookings without a confirmation email.
2. **Given** an existing email, **when** the newcomer previews that identity, **then** the destination directs them to sign in and import into their account. Closed registration prevents sign-up by import.

### User Story 4 - Onboard a practice together (Priority: P2)

An instance admin selects **Settings → Admin → Users → Import accounts** and submits files and links in one batch.

**Why this priority**: A practice can move together while preserving each adviser's settings and access.

**Independent Test**: Submit a batch containing a regular user, a locked user, an administrator and a conflicting email.

**Acceptance Scenarios**:

1. **Given** a destination admin reviewing proposed accounts, **when** they confirm the batch including the displayed roles and locks, **then** each eligible bundle creates one account with those settings and each new user receives a set-password email. Setting a password preserves the lock.
2. **Given** one conflicting email, **when** the batch completes, **then** that account remains untouched and the admin sees its conflict alongside the other accounts' results. Regular users cannot start or inspect admin batches.

### User Story 5 - Bring my Cal.com account (Priority: P2)

A signed-in user chooses **From Cal.com**, enters a temporary-use API key and optionally changes the Cal.com source address.

**Why this priority**: Movers leaving Cal.com can use the same preview and restore process without a native export.

**Independent Test**: Preview a Cal.com account with schedules, event types, bookings and a video integration, then confirm.

**Acceptance Scenarios**:

1. **Given** a valid key for the chosen source, **when** conversion finishes, **then** the preview contains the profile, schedules, event types and hosted bookings. The report identifies app reconnections.
2. **Given** an expired key, **when** conversion fails, **then** the mover sees the failed step and can supply a fresh key without changing the destination account.

### Edge Cases

- Reject malformed, unsupported or oversized archives before account changes. An intentionally omitted item leaves its destination counterpart intact. Report unresolved relationships without attaching records to unrelated objects.
- If a booking identifier belongs to another host, skip it and report a conflict without disclosing that host's data. Recheck ownership and conflicts at confirmation if the destination changed after preview.
- A failed image download leaves a local fallback and a warning. A retry can restore the image later. A failed step leaves no partial changes within that step.
- An expired source link cannot start a fresh download. An authorized rerun can use a retained copy. After retention ends, request fresh input.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — With Account Move enabled, every signed-in user can create, download and delete only their own export. Allow one active export per user. Anyone holding its full bundle link can download repeatedly without signing in until seven days after creation. Automatically delete expired files and invalidate deleted or replaced links immediately.
- **FR-002** — Produce a version 1 ZIP with the extension `.calmove` and exactly the seven JSON files below. Identifiers inside refer to the source instance. Ownership determines export eligibility, including when the mover also appears as an attendee of another host.

  | File | Portable contents |
  | --- | --- |
  | manifest.json | Format version, source instance URL, export time, exporting user ID and section counts |
  | profile.json | Stored profile and booking-page settings, including name, email, username, locale, time zone, verification state, role, lock state and absolute image URLs. Exclude passwords, two-factor secrets and backup codes. |
  | schedules.json | Availability schedules, rules, date overrides, travel schedules and out-of-office entries |
  | event-types.json | Owned event types, translations, locations, booking fields, limits, metadata including per-app settings, and image URLs |
  | apps.json | Installed app types and identifiers, protected connection data, selected calendars and destination calendar |
  | bookings.json | Hosted upcoming, unconfirmed, recurring, past and cancelled bookings going back 24 months, with identifiers, attendees, answers and calendar references |
  | webhooks.json | Subscription URLs, triggers and payload templates |
- **FR-003** — Accept file uploads and destination-side pulls. Enforce the configured bundle limit (default 200 MB) and bound expanded contents. Accept edited subsets of event types and bookings. Preview creations, updates, skips, conflicts and proposed names before confirmation.
- **FR-004** — Apply all four entry paths through the same import rules. In the background, apply profile, schedules, event types, apps, bookings, images and disabled webhooks in order. Record progress and commit each step as a unit. Repeated or overlapping attempts must converge without duplicate objects or repeated invitations.
- **FR-005** — Apply portable profile settings to the chosen target. Preserve the existing email on signed-in and Cal.com imports. Use an available source username or preview an available suffixed name. Self-service imports preserve destination access controls. Only a destination admin can authorize imported administrator privileges or lock state on a new account.
- **FR-006** — Match event types by slug within the target account, updating matches and creating new slugs. For distinct incoming items that would otherwise claim the same slug, preview the first available suffix starting with `-2` and reuse that mapping on retries. Restore availability and link event types to the corresponding destination schedules.
- **FR-007** — Preserve each hosted booking's original unique identifier. Create missing bookings under the target host and update that host's matches with imported times, status, answers, attendees and references. Resolve event types through their mapped slugs. Relink existing calendar events. Import must create zero external events and send zero booking emails, SMS messages or webhooks.
- **FR-008** — Restore native app connections under destination encryption with their calendar selections. Compatible Google, Outlook, CalDAV, Zoom and Stripe connections must support their original booking functions. Report unavailable or revoked connections individually. Re-host profile, banner and event-type images locally so shutting down the source cannot break restored images.
- **FR-009** — Offer signup import only during open registration. Require a new password and a unique email. Accept independently verifiable prior confirmation or use destination email verification. Admin import accepts multiple bundles, reports each result and sends the normal set-password invitation for each created account.
- **FR-010** — For Cal.com, default the source to `https://api.cal.com/v2` and accept a self-hosted Cal.com address. Use the supplied key only for that conversion. Discard it afterwards and exclude it from reports, logs and rerun inputs. List identifiable apps requiring reconnection and flag any integrations the source cannot identify.
- **FR-011** — Apply the destination's existing outbound URL protections to bundle, image and Cal.com downloads, including every redirect. Support internal HTTP bundle sources on authorized self-hosted networks. Allow at most five redirects, 60 seconds per request and 200 MB per download, subject to any smaller bundle limit. Keep the Cal.com key confined to its authorized source.
- **FR-012** — Report created, updated and skipped counts and warnings for each step. On download failure show available HTTP status and up to the first 1 KB of response text as inert, redacted diagnostics. Protect connection material, private booking answers and bearer links from disclosure in reports, telemetry and unauthorized downloads.
- **FR-013** — Let initiators rerun their imports from the report. Give the new signup user access to their report. Instance admins can inspect and rerun all imports under **Settings → Admin → Account moves**, with entry path, source or upload, status and report. Keep protected rerun inputs for 30 days, then remove them. Each rerun uses the same target and permission checks.
- **FR-014** — Offer the admin-controlled Account Move flag, off by default at beta (2027-02-22), on by default from v6.5 (2027-04-05). When disabled, prevent new moves through every entry path. Count exports created and downloaded, imports by entry path, median import time and rerun share. Record step timings and measure the outcomes below.

### Key Entities

- **Move bundle** — A portable snapshot belonging to one source account. Its manifest describes the export, while section records carry relationships to remap at the destination.
- **Export** — The owner's current downloadable snapshot, with preparation status, size, expiry and revocable link.
- **Import and report** — One attempt associates its initiator, target, entry path and retained input with a status and per-step outcomes. An admin batch groups individually recoverable account imports.
- **Hosted booking** — An appointment whose host owns its history and answers. Its public identifier connects attendee links to the restored appointment.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In beta, a majority of self-service native movers complete export through import in under ten minutes without admin help. A majority of exports are ready in under one minute.
- **SC-002** — Fewer than 10% of native movers reconnect an app within 14 days. In acceptance testing, each supported, still-authorized connection completes its calendar, conference or payment function after the move.
- **SC-003** — On a retained domain, all tested original attendee links open the correct booking. Moved attendees record zero “booking not found” views for imported appointments in the first 30 days.
- **SC-004** — Replaying an identical snapshot, retrying after interruption and applying a newer snapshot all produce zero duplicate appointments and zero attendee notifications. Cross-account fixtures expose zero unrelated bookings, answers or event types.
- **SC-005** — A destination admin onboards a 31-adviser practice in one submission. Each eligible account matches its approved role, lock and booking-page settings and receives exactly one password invitation.
- **SC-006** — Each beta partner can complete its primary journey and identify any remaining action from the report without support interpreting it.

## Assumptions

- The editable archive is evidence of desired content. Identity, verified email, ownership and permissions require independent destination authorization. Future ordinary profile settings travel automatically. Authentication secrets and instance-specific security fields stay under local control.
- Compatible source and destination app configurations and valid provider grants are prerequisites for continuity. Connection material needs a protected portable representation separate from editable settings. The repository's restriction on querying or exposing credential keys remains binding. Cal.com lacks portable connections and is excluded from the native reconnection target.
- Matching owned slugs update in place. Renaming resolves distinct-item collisions. Removed items are omissions, and manifest export counts can exceed the edited contents. Required identity and format information must remain present.
- Private-source support assumes the destination operator trusts that source. Diagnostics can omit sensitive response text. Retaining a protected input copy reconciles seven-day link expiry with 30-day reruns. Fresh Cal.com conversion requires a new key.
- Include event-type translations. Import all webhook subscriptions disabled, even for unchanged URLs. Moving domains carries no redirect or old-page banner. Source accounts remain available until their owners act.
- This release covers one-time web moves. Two-way sync, public move endpoints, webhook delivery history, API keys, OAuth clients, Calendly, SavvyCal and Google appointment schedules are outside scope. The choice of a future Calendly import format is deferred.
- Beta evaluation covers Brightwater, Kessler & Voigt, Northfield and Tidepool. Delivery targets are January 25 for native export and signed-in import, February 8 for signup and bulk import, and February 15 for Cal.com conversion, all in 2027.
