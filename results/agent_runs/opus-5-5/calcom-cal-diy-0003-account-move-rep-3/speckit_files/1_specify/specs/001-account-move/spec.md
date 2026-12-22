# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Account Move — bring your Cal.diy (or Cal.com) account with you' (Status: Approved for build; target beta 2027-02-22, GA v6.5 2027-04-05). Account Move packs a whole Cal.diy account into one file (the move bundle) and unpacks it on another instance, through four ways in: Import into my account, Sign up by import, Admin import, and Import from Cal.com. Export happens on the old instance and produces a bundle plus a bundle link." (Full PRD supplied with the `/speckit-specify` invocation.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account from the old instance (Priority: P1)

A Mover (dentist, tax adviser, coach) opens *Settings → My account → Move account* on the instance they are leaving and asks for an export. The export is built in the background. When it is ready they receive an email and the page offers **Download bundle**, **Copy bundle link** and **Delete export**. The page also shows, once, an **apps passphrase** that protects the connection details of their installed apps (see FR-016). The bundle contains only the Mover's own data.

**Why this priority**: Nothing else works without a bundle. Export on its own is also useful (a personal backup of event types, availability and booking history).

**Independent Test**: As a user with event types, schedules, installed apps, hosted bookings and a booking they only attend, create an export; download it; verify it contains exactly the documented sections, only the user's own data, no secrets in readable form, and that the bundle link works without signing in for 7 days and stops working after deletion or expiry.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no export, **When** they choose *Create export*, **Then** an export is queued, the page shows it as in progress, and when it finishes the user receives an email and sees Download, Copy bundle link and Delete.
2. **Given** a user with a ready export, **When** they create a new export, **Then** the previous export's file and link stop working and only the new one is offered.
3. **Given** a ready export, **When** anyone opens the bundle link with the correct token within 7 days, **Then** the bundle is downloaded without signing in, as many times as needed.
4. **Given** a bundle link, **When** the token is wrong or missing, the export was deleted or replaced, or 7 days have passed, **Then** the link returns a generic "not available" response that does not reveal which of these applies.
5. **Given** a user who hosts some bookings and is only an attendee or a non-organizer team member on others, **When** they export, **Then** only bookings they host are in the bundle, and no other user's event types, bookings or booking answers appear.
6. **Given** a user with connected calendar, video and payment apps, **When** the export is built, **Then** the app connection details are present only in passphrase-protected form and the passphrase is never stored in readable form on the old instance, never included in the bundle link and never sent by email.

---

### User Story 2 - Import a bundle into my existing account (Priority: P1)

A Mover who already has an account on the new instance opens *Settings → My account → Import*, uploads the bundle file or pastes the bundle link, enters the apps passphrase, reviews a preview of what will be created or updated, confirms, and gets an import report. Attendees' existing booking, reschedule and cancel links open the same bookings afterwards (when the new instance serves the same domain). Running the import again later brings the account up to date without duplicates.

**Why this priority**: This is the core value of the feature (G1–G4) and the milestone for 2027-01-25 together with export.

**Independent Test**: Import a known bundle into an account on a second instance; verify profile settings, schedules, event types, apps, bookings, images and (disabled) webhooks match the bundle; open old booking/reschedule/cancel links on the new instance; re-run the import with a newer bundle and verify nothing is duplicated and new bookings appear; verify no email, SMS, webhook or new calendar event was produced.

**Acceptance Scenarios**:

1. **Given** a signed-in user and a valid bundle, **When** they upload it or paste its bundle link, **Then** they see a preview listing, per section, how many items will be created, updated or skipped, and any conflicts, before anything is changed.
2. **Given** the preview, **When** the user confirms, **Then** the import runs in the background and an import report shows, per step, created/updated/skipped counts and warnings.
3. **Given** an event type in the bundle whose slug already belongs to the target account, **When** the import runs, **Then** that event type is updated in place; a slug new to the account is created.
4. **Given** a bundle booking whose identifier does not exist on the instance, **When** the import runs, **Then** the booking is created with the same identifier, so its existing booking, reschedule and cancel links resolve to it.
5. **Given** a bundle booking whose identifier already exists on the instance and belongs to the target account, **When** the import runs, **Then** that booking is updated to match the bundle (status, times, attendees, answers) and no duplicate is created.
6. **Given** a bundle booking whose identifier already exists on the instance but belongs to a different user, **When** the import runs, **Then** that booking is left untouched, skipped and reported as a conflict.
7. **Given** imported bookings, **When** the import completes, **Then** no emails, SMS or webhooks are sent to attendees or subscribers and no new calendar events are created; existing calendar events stay linked through their stored references.
8. **Given** a bundle from which the user deleted some event types or bookings, **When** it is imported, **Then** the remaining subset is imported without error.
9. **Given** an import that failed part-way, **When** the user (or an instance admin) chooses *Re-run* on the report page, **Then** the import completes and the end state is the same as a single clean run.
10. **Given** the profile step on *Import into my account*, **When** the bundle's email differs from the account's email, **Then** the account keeps its existing email.

---

### User Story 3 - Connected apps keep working after the move (Priority: P1)

The Mover's calendars, conferencing and payment apps (e.g. Google Calendar, Outlook, CalDAV, Zoom, Stripe) are re-created on the new account with their selected calendars and destination calendar, so availability checks, meeting links and payments keep working without reconnecting each app.

**Why this priority**: G2; the Tidepool Coaching case (two missed paid sessions) shows this is where moves break.

**Independent Test**: Export an account with several connected apps; import with the correct apps passphrase; verify each app shows as connected, busy times are read from the selected calendars, and new bookings are written to the destination calendar. Import again with no or a wrong passphrase and verify apps are listed as "reconnect required" and no connection data was created.

**Acceptance Scenarios**:

1. **Given** a bundle with installed apps and the correct apps passphrase, **When** the import runs, **Then** each app that is available on the new instance is re-created on the target account with its connection, selected calendars and destination calendar, protected with the new instance's own encryption.
2. **Given** the passphrase is missing or wrong, **When** the import runs, **Then** all other steps still complete and the report lists each app as "reconnect required".
3. **Given** a bundle app that is not installed or not enabled on the new instance, **When** the import runs, **Then** it is skipped and listed in the report.
4. **Given** an app connection whose provider later rejects it (e.g. revoked token), **When** it is used, **Then** existing behaviour for invalid connections applies (marked invalid and the user is prompted to reconnect).

---

### User Story 4 - Sign up by importing a bundle (Priority: P2)

Someone with no account on the new instance chooses *"Moving from another Cal.diy or Cal.com? Bring your account."* on the sign-up page, uploads a bundle or pastes a bundle link, chooses a password, and gets an account created from the bundle's profile. The rest of the bundle is imported and they land on their Bookings page.

**Why this priority**: Removes a separate sign-up step for most movers; milestone 2027-02-08.

**Independent Test**: With sign-up open, sign up from a bundle whose email is unused; verify the account's name, username (if free), time zone, locale and booking-page settings follow the bundle, the rest is imported, and email verification follows this instance's normal sign-up rules. Repeat with an email that already exists and with sign-up disabled.

**Acceptance Scenarios**:

1. **Given** sign-up is open and the bundle's email is not in use, **When** the person submits the bundle and a password, **Then** an account is created from the bundle's portable profile settings and the rest of the bundle is imported.
2. **Given** the instance requires email verification for new sign-ups, **When** an account is created by import, **Then** the same verification is required; a bundle's claim that the email was verified elsewhere is not trusted.
3. **Given** the bundle's username is already taken on the instance, **When** the account is created, **Then** a free variant is assigned and shown to the person.
4. **Given** an account with the bundle's email already exists, **When** the person submits, **Then** they are asked to sign in and use *Import into my account*, and no account details are revealed beyond what normal sign-up reveals.
5. **Given** sign-up is disabled on the instance or the feature is off, **When** someone visits the sign-up page, **Then** the import option is not offered and direct requests are refused.

---

### User Story 5 - Admin onboards a group from bundles (Priority: P2)

An Instance admin opens *Settings → Admin → Users → Import accounts*, uploads several bundles or pastes several bundle links, reviews a per-bundle preview, and creates one account per bundle in one step. Each new user receives a "Set your password" email. Accounts look as they did on the old instance, including instance-admin status and locked status where the importing admin confirms it.

**Why this priority**: G6; Northfield (31 advisors) and Brightwater (9 users).

**Independent Test**: As an admin, import 3 bundles (one from a former instance admin, one from a locked account, one whose email exists already); verify two accounts are created, the existing email is skipped and reported, the former admin is offered but not automatically granted admin rights, the locked account stays locked, and each new user receives a set-password email.

**Acceptance Scenarios**:

1. **Given** an instance admin and several valid bundles, **When** they confirm the import, **Then** one account is created per bundle and each bundle is imported into its account, with a per-bundle report.
2. **Given** a bundle whose source account was an instance admin, **When** the preview is shown, **Then** the admin sees this and the new account becomes an instance admin only if the importing admin explicitly ticks "grant instance admin" for that account; otherwise it is created as a regular user and the report notes it.
3. **Given** a bundle whose source account was locked, **When** imported, **Then** the new account is created locked.
4. **Given** a bundle whose email already belongs to an account here, **When** the import runs, **Then** that bundle is skipped and reported; other bundles continue.
5. **Given** a non-admin user, **When** they try to reach admin import or the admin list of imports, **Then** access is refused.

---

### User Story 6 - Import from Cal.com (Priority: P3)

A Mover enters a Cal.com API key (and optionally a self-hosted Cal.com address). The system reads their profile, schedules, event types and bookings from Cal.com, turns them into a bundle, and continues with the normal preview and import. Apps cannot be read from Cal.com, so the report lists which apps need reconnecting.

**Why this priority**: Most-asked question in discussions, but depends on all of the above; milestone 2027-02-15.

**Independent Test**: With a test Cal.com account, run the Cal.com import; verify the preview and resulting account match the Cal.com data, apps are listed as "reconnect required", and the API key is not present anywhere after the import finishes.

**Acceptance Scenarios**:

1. **Given** a valid Cal.com API key, **When** the user starts the import, **Then** a preview is shown built from their Cal.com profile, schedules, event types and bookings.
2. **Given** the import finishes or fails, **When** anyone inspects stored data, logs or reports, **Then** the API key is not present.
3. **Given** an invalid key or unreachable address, **When** the user starts the import, **Then** a clear error is shown with the HTTP status.

---

### User Story 7 - Admin oversight of account moves (Priority: P3)

An instance admin opens *Settings → Admin → Account moves* and sees every import on the instance (way in, source with secret tokens hidden, status, report) and can re-run any of them.

**Why this priority**: Support and operations; not needed for a single mover.

**Independent Test**: Create imports through each way in; verify the admin list shows them, never shows a bundle-link token, Cal.com key or app connection data, and that Re-run works.

**Acceptance Scenarios**:

1. **Given** imports exist, **When** an admin opens the list, **Then** each shows way in, source (bundle link with its token redacted, or "uploaded file"), status, start time and report.
2. **Given** a failed import whose source is still retained, **When** the admin chooses Re-run, **Then** it runs again against the same target account.

---

### Edge Cases

- **Bundle link returns something else** (old instance's SSO login page, proxy error page, 404): the report shows the HTTP status, content type and final address; a short plain-text excerpt (up to 1 KB, markup stripped) is shown under the rules in FR-031.
- **Redirects**: up to 5 redirects are followed; every hop is checked against the same address rules as the first request; more than 5 fails with a clear message.
- **Timeout / size**: each request stops after 60 s; bundles above the configured maximum (default 200 MB) are rejected before or during download/upload.
- **Malformed or hostile archive**: not a zip, unknown format version, entries with path components (`../`), nested archives, more entries than expected, or decompressed size exceeding the cap (zip bomb) → rejected with a clear error; nothing is written.
- **Invalid section content**: a file that fails validation is rejected as a whole section with a report warning; other sections still import.
- **Hand-edited bundle** (sections or items removed): accepted; missing sections are reported as "not in bundle".
- **Hand-edited bundle with privileged values** (e.g. role, locked, verified flags, identifiers, owner/team/organization references): those values are ignored and the report notes them.
- **Booking references an event type that is not in the bundle**: the booking is imported without an event type link and a warning is reported.
- **Booking uid collides with another user's booking**: skipped and reported; never re-assigned.
- **Event type, schedule or app that is team/organization-owned on the old instance**: not exported.
- **Image URL unreachable, not an image, or too large**: the field is left empty and a warning is reported; the import continues; nothing keeps pointing at the old instance.
- **Username taken** (sign-up/admin import): a free variant is assigned and reported.
- **Same bundle imported concurrently twice for the same account**: the second request is refused until the first finishes.
- **Export requested while an export is still being built**: the in-progress one is replaced (cancelled) by the new one.
- **Feature flag turned off mid-import**: running imports finish; new exports, imports and bundle-link downloads are refused.
- **Old instance switched off after move**: the new account is fully functional; no image or link points at the old instance.
- **Wrong apps passphrase entered repeatedly**: attempts are rate-limited.

## Requirements *(mandatory)*

### Functional Requirements

**Availability & rollout**

- **FR-001**: The system MUST gate all Account Move functionality (export, bundle link download, all four ways in, admin list) behind an instance-level feature flag `account-move`, off by default for the beta and on by default from v6.5.
- **FR-002**: The system MUST let operators configure the maximum bundle size (default 200 MB).

**Export**

- **FR-003**: Every signed-in user MUST be able to create, download and delete an export of their own account, and of no other account.
- **FR-004**: A user MUST have at most one active export; creating a new one MUST invalidate the previous export's file and link.
- **FR-005**: Exports MUST be built in the background, MUST notify the user by email when ready (or failed), and MUST show status on the Move account page.
- **FR-006**: The bundle MUST be a single archive containing exactly these sections and nothing else: manifest, profile, schedules, event types, apps, bookings, webhooks (plus event-type translations, see Assumptions).
- **FR-007**: The manifest MUST record format version (`1`), source instance address, export time, exporting user's identifier on the old instance, and item counts per section.
- **FR-008**: The profile section MUST contain only an explicit allow-list of portable, user-editable profile settings (e.g. name, email, username, bio, time zone, locale, week start, time format, theme and brand colours, booking-page appearance settings, default schedule reference, avatar and banner image addresses). It MUST NOT contain password data, two-factor secrets or backup codes, sign-in provider identifiers, instance role, locked state, verification flags, billing/subscription identifiers, organization or platform-management data, or internal identifiers. New profile settings are added to the allow-list deliberately.
- **FR-009**: The schedules section MUST contain the user's own schedules with availability rules, date overrides, travel schedules and out-of-office entries.
- **FR-010**: The event-types section MUST contain only event types owned personally by the user (not team, managed-child or organization event types), with locations, booking questions, limits, per-app settings and image addresses.
- **FR-011**: The bookings section MUST contain only bookings the exporting user hosts (is the organizer of), from up to 24 months back plus all future ones, in every status (upcoming, unconfirmed, recurring, past, cancelled), with attendees, booking answers, calendar/meeting references and booking identifier. It MUST NOT contain bookings where the user is only an attendee or a non-organizing team member, nor per-booking secrets (e.g. one-time access codes).
- **FR-012**: The apps section MUST list every app installed personally by the user (type, app identifier, selected calendars, destination calendar) and MUST NOT include team or delegated (domain-wide) connections.
- **FR-013**: The webhooks section MUST contain the user's own webhook subscriptions (address, triggers, payload template) and MUST NOT contain webhook signing secrets.
- **FR-014**: The bundle link MUST open without a session, MUST be valid for 7 days from creation, MUST be usable any number of times within that period, and MUST stop working when the export is deleted, replaced or expired.
- **FR-015**: Bundle link tokens MUST be unguessable (at least 128 bits of randomness), MUST be stored only in non-reversible form on the old instance, MUST be compared in constant time, and failed lookups MUST be rate-limited and indistinguishable from each other.
- **FR-016**: App connection details MUST appear in the bundle only encrypted with a key derived from a high-entropy **apps passphrase** generated for that export. The passphrase MUST be shown to the exporting user once on the Move account page (with a copy button), MUST NOT be part of the bundle link, the email or the bundle, and MUST NOT be stored in readable form.
- **FR-017**: Export files MUST be deleted automatically 7 days after creation and immediately on *Delete export*.
- **FR-018**: Nothing on the old instance's account changes as a result of an export or a subsequent import elsewhere.

**Import — common to all ways in**

- **FR-019**: All four ways in MUST apply bundles through one shared import process; the way in only determines the target account: the signed-in user (Import into my account, Import from Cal.com), a new account (Sign up by import), or a new account per bundle (Admin import).
- **FR-020**: A bundle MUST be accepted either as an upload (up to the configured maximum) or by pulling it from a bundle link.
- **FR-021**: Before any change, the system MUST fully validate the archive (format version, structure, per-section content, entry names, entry count, decompressed size) and MUST show a preview of created/updated/skipped items and conflicts per section. Changes happen only after explicit confirmation.
- **FR-022**: The import MUST run in the background in this order — profile; schedules, event types, apps; bookings; images; webhooks — with each step applied atomically and its outcome recorded in the import report so a re-run can resume after a failed step.
- **FR-023**: The profile step MUST apply only the allow-listed portable settings (FR-008) from the bundle to the target account, ignoring any other field present. On *Import into my account* the account's existing email MUST be kept.
- **FR-024**: Event types MUST be matched by slug within the target account: an existing slug is updated in place; a new slug is created. Imported event types MUST always be owned by the target account, ignoring any owner, team or organization reference in the bundle. Per-app settings MUST be re-pointed to the target account's imported apps or dropped.
- **FR-025**: Bookings MUST keep their identifier. A booking whose identifier does not exist on the instance MUST be created with that identifier, owned by the target account. A booking whose identifier exists and is owned by the target account MUST be updated to match the bundle (status, times, attendees, answers, references). A booking whose identifier exists and is owned by any other user MUST NOT be modified, and MUST be skipped and reported as a conflict.
- **FR-026**: Each booking's event type MUST be re-mapped to the target account's event type with the same slug; if none exists, the booking is imported without an event type and a warning is reported.
- **FR-027**: Apps MUST be re-created on the target account only when the correct apps passphrase is supplied and the app is available on the new instance; connection details MUST be re-protected with the new instance's own encryption and attached only to the target account. Selected and destination calendars MUST be re-created against the re-created connections. Otherwise each app MUST be listed as "reconnect required".
- **FR-028**: Imported bookings MUST NOT trigger emails, SMS, webhooks, workflows or creation of new calendar events; existing calendar and meeting references MUST be kept only when they can be attached to a connection the target account owns.
- **FR-029**: Images (profile photo, booking-page banner, event-type images) MUST be downloaded and re-hosted in the new instance's own image storage; only content that is verified to be an image of an accepted type and size is stored; on failure the field is left empty and a warning is reported. No imported field may keep pointing at the old instance.
- **FR-030**: Webhooks MUST be created disabled; enabling them later follows the instance's normal webhook address rules.
- **FR-031**: Every outbound request made by an import (bundle link pull, image download, Cal.com calls) MUST: use only http/https; be checked against the instance's existing outbound-address rules (the same ones webhooks use) on the initial request and on every redirect hop, using the resolved address (protection against DNS rebinding); always block cloud-metadata, loopback and link-local addresses; follow at most 5 redirects; stop after 60 s; stop at the configured size cap. Private-network addresses are allowed only on self-hosted instances and only for (a) the bundle link entered by an authenticated user or admin and (b) image addresses on the same host as that bundle link; Sign up by import and Import from Cal.com MUST be restricted to public addresses. On download failure the report MUST show HTTP status, content type and final address; a plain-text excerpt (max 1 KB, markup stripped) MUST be shown only when the responding address is public, or when the viewer is an instance admin.
- **FR-032**: An import MUST be re-runnable from its report page by the user who started it (for their own account) or by an instance admin, while its source is retained; a re-run MUST produce the same end state as a single clean run and MUST NOT duplicate anything.
- **FR-033**: Only one import at a time MAY run for a given target account.
- **FR-034**: Uploaded bundles MUST be retained (access-restricted, encrypted at rest) for 30 days for re-runs and then deleted. A pasted bundle link MUST be stored with its token protected, MUST be shown everywhere with its token redacted, and its token MUST be discarded once the link's 7-day validity has passed.

**Sign up by import**

- **FR-035**: Sign up by import MUST be available only when the feature is on and public sign-up is open on the instance, and MUST be rate-limited like normal sign-up.
- **FR-036**: The new account MUST be created from the bundle's allow-listed profile settings with the password the person chooses. The username MUST follow the bundle when free, otherwise a free variant is assigned.
- **FR-037**: Email verification for accounts created by import MUST follow the instance's normal sign-up rules; a bundle's statement that the email was verified on another instance MUST NOT be trusted.
- **FR-038**: If an account with the bundle's email already exists, no account is created and the person is directed to sign in and use *Import into my account*.
- **FR-039**: After a successful sign-up import, the person lands on their Bookings page with a link to the import report.

**Admin import**

- **FR-040**: Only instance admins MAY use Admin import and the *Account moves* list.
- **FR-041**: Admin import MUST accept multiple bundles (uploads and/or links) in one submission, show a per-bundle preview, and create one account per bundle, importing the rest of each bundle into it, with a per-bundle report. Failures of one bundle MUST NOT stop the others.
- **FR-042**: Instance-admin status from the source account MUST be shown in the preview but MUST be granted only when the importing admin explicitly selects "grant instance admin" for that account. Locked status from the source MUST be applied. These are the only privileged attributes admin import may set, and only from the admin's confirmed choices.
- **FR-043**: Bundles whose email already exists on the instance MUST be skipped and reported.
- **FR-044**: Each account created by admin import MUST receive the existing "Set your password" email; no password is taken from the bundle. Email verification status follows the admin's existing user-creation rules on this instance.

**Import from Cal.com**

- **FR-045**: A signed-in user MUST be able to import from Cal.com by entering an API key and optionally a Cal.com address (default `https://api.cal.com/v2`); the address MUST use https and be subject to FR-031 public-address rules.
- **FR-046**: The converter MUST read profile, schedules, event types and bookings, produce a bundle in the same format, and then follow the normal preview/confirm/import flow.
- **FR-047**: The API key MUST be used only for the duration of the conversion and MUST NOT be stored, logged, included in reports or sent anywhere except the chosen Cal.com address.
- **FR-048**: Cal.com imports MUST always list apps as "reconnect required" in the report, naming the apps that can be identified.

**Reporting, permissions, audit**

- **FR-049**: The import report MUST show, per step, created/updated/skipped counts and warnings, and MUST be visible to the user who started the import, the target account holder, and instance admins.
- **FR-050**: Import reports, logs and the admin list MUST NOT contain app connection details, passwords, passphrases, bundle-link tokens or Cal.com API keys.
- **FR-051**: The system MUST record task logs with step timings for exports and imports, and the metrics in Success Criteria (exports created/downloaded, imports by way in, median import time, share re-run, app reconnects within 14 days, "booking not found" views for moved accounts' bookings).
- **FR-052**: Bundle-link downloads MUST be recorded (time, requesting address) and shown to the exporting user on the Move account page.

### Key Entities *(include if feature involves data)*

- **Move bundle**: A single archive file (`.calmove`) containing the manifest and the profile, schedules, event types, apps, bookings and webhooks sections of one account; all identifiers are those of the old instance. User-editable; any subset of items is accepted.
- **Account export**: One per user at most; owner, status (pending, ready, failed, deleted), size, creation time, expiry (creation + 7 days), protected bundle-link token, download log.
- **Account import**: Target account, user who started it (none for sign-up), way in (settings, sign-up, admin, Cal.com), source (redacted bundle link or retained upload, retained for re-runs), status, per-step report, creation time.
- **Import report**: Per-step outcome (created/updated/skipped counts, warnings, conflicts, failed downloads with status/content type/final address/excerpt per FR-031).
- **Apps passphrase**: Per-export secret shown once to the exporter; protects app connection details inside the bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A mover with a typical account (≤ 50 event types, ≤ 5,000 bookings, ≤ 10 apps) completes export plus import, unaided by an admin, in under 10 minutes end to end.
- **SC-002**: 95% of exports for typical accounts are ready within 1 minute.
- **SC-003**: Fewer than 10% of moved users reconnect an app within 14 days of moving (excluding Cal.com imports and passphrase-less imports).
- **SC-004**: Zero "booking not found" page views for moved bookings in the 30 days after a same-domain move.
- **SC-005**: Re-running an import (same or newer bundle) produces zero duplicate event types, schedules, apps or bookings in 100% of test runs.
- **SC-006**: In security testing, 0 exports contain another user's bookings, event types or booking answers, 0 bundles contain readable secrets, and 0 imports change instance role, verification status, or another user's booking.
- **SC-007**: An admin onboards 30 accounts from bundles in a single submission, with each account matching its source in profile, event types, availability and bookings.
- **SC-008**: At least 80% of failed pull imports are diagnosable from the report alone (no support ticket) during the beta.

## Assumptions

Decisions taken where the PRD was ambiguous, conflicted with another requirement, or carried a security/privacy risk (no stakeholder available; each recorded here instead of a clarification marker):

- **Export profile is an allow-list, not "the stored record as is"** (PRD §7). The stored user record includes instance role, locked state, verification flags, sign-in provider IDs, billing metadata and organization links; exporting it as-is leaks data, and applying it as-is lets anyone who edits a bundle make themselves an instance admin or verified. Trade-off accepted: new profile settings must be added to the allow-list deliberately.
- **Profile import ignores privileged fields** (PRD FR-7 "everything else follows the bundle"): only allow-listed portable settings are applied. Admin import's "exactly as before, admins included" (§5.4) is met through an explicit per-account admin choice (FR-042); locked state is applied because it only restricts.
- **Sign up by import does not skip email verification** (PRD §5.3): a bundle is a user-editable file, so `emailVerified` in it proves nothing; trusting it would let anyone register any email address as verified. The PRD's 39% delay reduction is therefore not claimed for this flow.
- **Booking upsert never crosses owners** (PRD FR-9 "updated to match the bundle … and owner"): updating any booking that matches a supplied identifier would let a crafted bundle take over other users' bookings (identifiers appear in attendee links). Only bookings already owned by the target account are updated; others are reported as conflicts.
- **Bookings exported = bookings the user hosts** (PRD §7 says "every booking shown in your Bookings list", which includes bookings where the user is only an attendee or a team member): resolved in favour of G5.
- **App connections are passphrase-protected in the bundle** (PRD §7 puts the "connection record" in a file served by an unauthenticated, reusable link and emailed about). Calendar, video and payment tokens would otherwise be readable by anyone who obtains the link. The passphrase keeps G2 achievable; without it apps fall back to "reconnect required".
- **Outbound fetch rules are tightened** (PRD §8.3/§8.6): self-hosted instances allow private-network addresses for outbound requests, and showing response text back to the requester turns the fetcher into a tool for reading internal services—sign-up import would make that available to anonymous visitors. Private addresses remain usable for authenticated bundle-link pulls on self-hosted instances (Kessler & Voigt) and their same-host images; metadata/loopback/link-local are always blocked; every redirect hop is re-checked; response excerpts are limited per FR-031; images must be real images.
- **Bundle-link tokens stored protected and redacted in the admin list** (PRD §9/§10 store the link "as entered" and show it to admins): the link grants access to a user's data for 7 days, so it is never displayed in full and its token is discarded after expiry. Uploaded bundles are retained 30 days, encrypted at rest.
- **Slug conflicts** (PRD §5.2 "renamed …-2" vs FR-8 "updated in place"): event-type slugs are per-account, so a matching slug in the target account is updated in place (required for safe re-runs); the preview labels these "will update". Suffixing (`-2`) applies only to usernames on sign-up/admin import.
- **Event-type translations** (PRD open question 1): included in the event-types section.
- **Webhooks** (open question 4): always imported disabled; signing secrets are not exported.
- **"Move" banner on the old booking page** (open question 3) and Calendly import (open question 2): out of scope.
- **Out of scope** (PRD non-goals): two-way sync, webhook delivery history, API keys, OAuth clients, imports from Calendly/SavvyCal/Google, public API endpoints for export/import. Also out of scope: team/organization data, workflows and scheduled reminders, payment records, routing forms.
- **Link continuity (G3)** depends on the new instance serving the same domain; for domain changes, old links are not redirected.
- **Existing infrastructure is reused**: background task runner, image storage, credential encryption, outbound-address rules used by webhooks, existing password-reset email template, existing feature-flag admin page.
- **Typical account size** for performance targets: ≤ 50 event types, ≤ 5,000 bookings, ≤ 10 apps, bundle ≤ 200 MB.
