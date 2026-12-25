# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Account Move — bring your Cal.diy (or Cal.com) account with you. Pack a whole account into one move bundle, export it from the old instance, and import it into a new one through four entry points: import into my account, sign up by import, admin import, and import from Cal.com. Booking links keep working, connected apps keep working, and every import is safe to repeat. Target: beta 2027-02-22, GA in v6.5 (2027-04-05)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account as a move bundle (Priority: P1)

A signed-in user on the old instance creates an export of their own account. The export is packed into one move bundle, and the user gets two ways to use it: download the bundle file, or copy a bundle link that the new instance can open without the user signing in on the old instance.

**Why this priority**: Every other entry point depends on a bundle. Without export, no account can move, so this is the foundation of the whole feature.

**Independent Test**: On an instance with a populated account (event types, availability, connected apps, upcoming and past bookings), create an export, wait for it to complete, download the bundle, and confirm it contains exactly the files listed in FR-002 and only data that belongs to the exporting user. Open the bundle link in a browser that is not signed in and confirm the bundle downloads.

**Acceptance Scenarios**:

1. **Given** a signed-in user with an account, **When** they choose "Create export" under their account's move settings, **Then** an export starts in the background and the page shows that it is in progress.
2. **Given** an export has finished, **When** the user opens the move settings, **Then** they see "Download bundle" and "Copy bundle link", and they receive a notification that the export is ready.
3. **Given** a ready export, **When** someone opens its bundle link without a session, **Then** the bundle downloads, as long as the link is less than 7 days old.
4. **Given** a user already has a ready export, **When** they create a new export, **Then** the previous export and its link stop working and only the new one is valid.
5. **Given** a user deletes an export, **When** the bundle link is opened afterwards, **Then** the link no longer returns the bundle.
6. **Given** an account has bookings where another person is the host, or event types owned by someone else, **When** the account is exported, **Then** none of those other people's bookings, event types or booking answers are in the bundle.

---

### User Story 2 - Import a bundle into my existing account (Priority: P1)

A signed-in user moves to a new instance where they already have an account. They upload a bundle file or paste a bundle link. The system shows a preview of what will be created or updated, the user confirms, and the account is brought up to date with the bundle. Their attendees' booking links keep working and their connected calendars, conferencing and payment apps keep working.

**Why this priority**: This is the core move for the most common case (a mover whose account is set up on the new server). It delivers the main promise: under 10 minutes, no manual rebuild, links and apps intact.

**Independent Test**: Export an account from instance A. On instance B, where the same person has an account with the same email, upload the bundle (or paste its link), review the preview, confirm, and check that event types, working hours, bookings (with their original links), and connected apps are all present and working without reconnecting anything.

**Acceptance Scenarios**:

1. **Given** a signed-in user on the new instance, **When** they upload a bundle of up to 200 MB, **Then** the system validates it and shows a preview before anything is changed.
2. **Given** a signed-in user, **When** they paste a bundle link, **Then** the new instance fetches the bundle itself and shows the same preview.
3. **Given** the preview is shown, **When** it lists an event-type slug that already exists on the account and was not created by an earlier import of this bundle, **Then** the incoming event type is created under a new slug with a "-2" suffix and the preview says so.
4. **Given** the user confirms, **When** the import finishes, **Then** an import report shows, for each step, how many items were created, updated or skipped, and any warnings.
5. **Given** a booking in the bundle has an identifier that is already on the account, **When** the import runs, **Then** that booking is updated to match the bundle and no duplicate is created.
6. **Given** a moved booking, **When** an attendee opens its original booking, reschedule or cancel link on the new instance (same domain), **Then** the same booking opens and can be acted on.
7. **Given** the bundle includes connected calendars, video and payment apps, **When** the import finishes, **Then** those apps are connected on the new instance with their selected calendars and destination calendar, and the user is not asked to reconnect them.
8. **Given** imported bookings exist, **When** the import finishes, **Then** no emails, SMS messages or webhook calls are sent for those bookings and no new calendar events are created.
9. **Given** the account's profile in the bundle differs from the new instance, **When** the import runs, **Then** the existing email address on the new instance is kept and every other profile setting follows the bundle.
10. **Given** an import stopped partway through, **When** the user runs it again from the report page, **Then** the account ends up in the same state as a single complete import, with no duplicates.

---

### User Story 3 - Sign up on a new instance by importing my account (Priority: P2)

A person who has no account on the new instance creates one straight from a bundle, so they do not need to confirm their email again or re-enter their setup.

**Why this priority**: It removes the most common onboarding friction for people moving from elsewhere (39% of beta onboarding tickets were delayed confirmation emails), but it serves a narrower set of people than US2 and can ship after it.

**Independent Test**: With sign-up open on the new instance, start sign-up from the sign-up page, upload a bundle from an account that is not present on the new instance, choose a password, and confirm that the account is ready immediately and that the person lands on their Bookings page with the imported data.

**Acceptance Scenarios**:

1. **Given** the sign-up page, **When** the visitor reads it, **Then** a "Moving from another Cal.diy or Cal.com? Bring your account." option is shown below the form.
2. **Given** a visitor uploads a bundle or pastes a bundle link and chooses a password, **When** the account is created, **Then** name, email, time zone, locale and booking-page settings come from the bundle and the account is usable immediately.
3. **Given** the bundle's account had a confirmed email on the old instance, **When** the account is created, **Then** no confirmation email is sent.
4. **Given** the bundle's username is already taken on the new instance, **When** the account is created, **Then** a free username is assigned and the report states the change.
5. **Given** an account with the bundle's email already exists on the new instance, **When** the visitor tries to sign up by import, **Then** they are asked to sign in and use the import in US2 instead, and nothing is created or changed.

---

### User Story 4 - Admin imports a group of accounts from bundles (Priority: P2)

An instance administrator onboards a whole group of people at once (for example, a merged advising centre) by uploading several bundles or pasting several bundle links. Each person's account is created to look as it did on the old instance, including whether they were an instance administrator there and whether the account was locked.

**Why this priority**: Required for merging instances and for practices with many users, but used by a smaller audience than the self-service flows.

**Independent Test**: As an instance admin, import 3 or more bundles in one action (one bundle is a previously exported account with an instance-administrator flag). Confirm one account is created per bundle, each with its original data, that the admin flag and locked state match the bundle, and that each new user receives one "Set your password" email.

**Acceptance Scenarios**:

1. **Given** an instance admin on the import-accounts page, **When** they upload or paste several bundles, **Then** the system previews one new account per bundle, plus the data each will bring.
2. **Given** a bundle whose person was an instance administrator on the old instance, **When** the admin import runs, **Then** the new account has the instance-administrator role on the new instance.
3. **Given** a bundle whose account was locked on the old instance, **When** the admin import runs, **Then** the new account is locked.
4. **Given** the admin import completes, **When** each new user is created, **Then** that user receives one "Set your password" email, and no other emails.
5. **Given** one bundle in a batch fails, **When** the batch completes, **Then** the other bundles are still imported and the failed one shows its own report with the reason.
6. **Given** a user who is not an instance administrator, **When** they try to open the admin import, **Then** they cannot.

---

### User Story 5 - Import my account from Cal.com (Priority: P3)

A user of Cal.com (cloud or self-hosted) pastes a Cal.com API key. The system reads their profile, schedules, event types and bookings, converts them into a move bundle, and then runs the same preview and confirm steps as US2. Connected apps cannot be read through the Cal.com API, so the user is asked to reconnect them, and the report lists which ones.

**Why this priority**: It answers the most common question from the community (#18877 and 36 related threads), but it depends on the bundle format and import being in place first, and it carries the most external-API risk.

**Independent Test**: With a test Cal.com account containing a schedule, event types and bookings, paste its API key, run the import, and confirm the preview lists the same event types and bookings. Confirm the report lists every connected app to reconnect and that the API key is not stored after the import finishes.

**Acceptance Scenarios**:

1. **Given** a signed-in user in the import area, **When** they choose "From Cal.com" and enter an API key, **Then** the Cal.com URL defaults to the cloud service and can be changed for a self-hosted Cal.com.
2. **Given** a valid key, **When** the conversion finishes, **Then** the result is previewed and confirmed exactly like US2.
3. **Given** the import completes, **When** the user views the report, **Then** it lists every app that must be reconnected.
4. **Given** the import has finished or failed, **When** anyone inspects the stored account data, **Then** the API key is not present.
5. **Given** an invalid or revoked key, **When** the user submits it, **Then** the import stops at the first step with a clear message and no data is changed.

---

### Edge Cases

- A bundle link that returns something other than the bundle (an SSO sign-in page, a proxy error page, or an expired-link message) fails with the HTTP status and the first 1 KB of the response body shown in the report.
- A bundle is larger than the configured limit (200 MB by default) — it is rejected before processing with a clear size message.
- A bundle is not a valid move bundle, has an unsupported format version, or is missing a required file — it is rejected with the reason and nothing is changed.
- A bundle contains event types, bookings or schedules the user removed from the zip — the import accepts any subset and only creates or updates what is present.
- A booking in the bundle refers to an event type that is not in the bundle or was skipped — the booking is still imported, with the event type left unlinked, and the report warns about it.
- An image (profile photo, banner, event-type image) cannot be downloaded — the rest of the import continues, the image is left empty, and the report lists the failed image with its HTTP status.
- The old instance is switched off during an import — the failed step is shown in the report and the import can be re-run later from the bundle file or link stored for re-runs.
- A bundle link is opened after its 7-day window — it returns "expired" and the import cannot pull it; the user is asked to create a new export or upload the file.
- Two imports for the same account are started at the same time — only one runs; the second is refused until the first finishes.
- An app's stored connection can no longer be used by its provider (revoked token, changed account) — the app is imported in a disconnected state and listed in the report as needing reconnection.
- Bookings in the bundle whose identifier already belongs to a different account on the new instance — they are not changed; the report lists them as skipped with the reason.
- The person moving was an instance administrator on the old instance but is imported through US2 (their own account) — their administrator role on the new instance is not changed by the import.
- An attendee's link is used after the move on a different domain — the link is not guaranteed to work; this is outside the scope of this feature (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Export**

- **FR-001**: Any signed-in user MUST be able to export their own account, and no user MUST be able to export another user's account through this feature.
- **FR-002**: A move bundle MUST contain only the files listed in the Move Bundle section of the Key Entities below, and nothing else.
- **FR-003**: The bundle link MUST open without a session, MUST remain valid for 7 days from export, MUST be usable any number of times within that period, and MUST stop working when the export is deleted.
- **FR-004**: The bundle link MUST be treated as a secret, because it grants access to the bundle, including the connection data for connected apps. The link's access token MUST be unguessable and MUST NOT appear in logs or in import reports (see Assumptions).
- **FR-005**: Exports MUST be deleted automatically 7 days after they are created.
- **FR-006**: A user MUST have at most one active export. Creating a new export MUST replace the previous one.
- **FR-007**: The user MUST be notified by email when an export is ready.
- **FR-008**: The export MUST NOT include secrets that the account holder can re-create or that the move does not carry over: password, two-factor secret, backup codes, API keys, and OAuth clients. Webhook delivery history is not exported.

**Bundle intake (all ways in)**

- **FR-009**: A bundle MUST be accepted either as an uploaded file (up to 200 MB by default, configurable by the instance) or as a bundle link that the new instance downloads itself.
- **FR-010**: Before any change is made, the system MUST validate the bundle (format version, required files, file sizes) and show a preview of what will be created, updated or skipped. Validation failure MUST change nothing.
- **FR-011**: All four ways in (import into my account, sign up by import, admin import, import from Cal.com) MUST use the same import process. The way in MUST only decide which account the bundle is applied to: the signed-in user's account, a new account, or a new account per bundle.

**Import behavior**

- **FR-012**: The profile MUST be applied to the target account so that it looks the same as on the old instance, except that on import into an existing account the existing email address MUST be kept.
- **FR-013**: The instance-administrator role and the locked state of an account MUST only be set from the bundle during admin import. They MUST NOT be changed by any other import, so that a bundle cannot be used to grant administrator rights.
- **FR-014**: Event types MUST be matched by slug. An event type whose slug already belongs to the target account MUST be updated in place when it was created by an earlier import of the same account; a slug that belongs to an unrelated existing event type MUST be renamed with a "-2" (then "-3", …) suffix and the rename MUST be shown in the preview and report.
- **FR-015**: Schedules, availability rules, date overrides, travel schedules and out-of-office entries MUST be imported so that availability is the same as on the old instance.
- **FR-016**: Bookings MUST keep their original identifier so that existing booking, reschedule and cancel links keep working on the same domain.
- **FR-017**: If a booking with the same identifier already belongs to the target account (or was created by an earlier import of the same account), it MUST be updated to match the bundle: status, times, attendees, answers and host. If the identifier belongs to a different account, that booking MUST NOT be changed and MUST be listed as skipped in the report.
- **FR-018**: Bookings MUST be imported with their event type remapped to the matching event type created or updated in this import. A booking whose event type is not in the bundle MUST still be imported and listed as a warning.
- **FR-019**: Connected apps MUST be re-created on the target account with their connection, selected calendars and destination calendar, so that they keep working without the user reconnecting them. Connection data MUST be re-protected with the new instance's own key, and it MUST NOT be readable in the bundle or in the report.
- **FR-020**: If an app's connection is rejected by its provider, the app MUST be imported as disconnected and listed in the report as needing reconnection.
- **FR-021**: Images (profile photo, booking-page banner, event-type images) MUST be downloaded from the bundle's URLs and stored on the new instance, so that nothing depends on the old instance remaining online. A failed image MUST NOT stop the import; it MUST be listed as a warning.
- **FR-022**: Imported bookings MUST NOT send emails, SMS messages or webhook calls to attendees, and MUST NOT create new calendar events. Existing events in connected calendars MUST be linked through their stored references.
- **FR-023**: Webhook subscriptions in the bundle MUST be created in a disabled state, and the user MUST be told which ones to enable.
- **FR-024**: Each step of an import MUST record its outcome (created, updated, skipped, warnings) in the import report, so that a re-run can continue after a failed step.
- **FR-025**: An import MUST be re-runnable from the report page at any time, and re-running MUST NOT create duplicates. Re-running an import MUST bring the account up to date with the bundle (including newer bookings from a later export).
- **FR-026**: Only one import MUST run at a time for a given target account.
- **FR-027**: Uploaded bundles and bundle links MUST be kept for 30 days after the import so that the import can be re-run.

**Fetching bundles and images**

- **FR-028**: Bundle links, image URLs and Cal.com API calls MUST be fetched by the new instance with a timeout of 60 seconds per request and a maximum response size of 200 MB.
- **FR-029**: Fetching MUST follow up to 5 redirects, and every redirect target MUST pass the same address checks as the first request.
- **FR-030**: Fetching MUST accept plain `http://` links, and links to private network addresses, only when the instance administrator has enabled private-network sources for the instance. With that setting off (the default), such links MUST be refused with a clear message. Public-internet sources MUST always be checked for unsafe destinations, as webhooks are today.
- **FR-031**: When a download fails, the import report MUST show the HTTP status and the first 1 KB of the response body, with any bundle-link token removed.

**Sign up by import**

- **FR-032**: The sign-up page MUST offer "Moving from another Cal.diy or Cal.com? Bring your account." below the form, when sign-up is open on the instance.
- **FR-033**: Sign-up by import MUST create the account from the bundle's profile and MUST NOT send a confirmation email when the bundle's profile records a confirmed email (see Assumptions for the trust model).
- **FR-034**: Sign-up by import MUST NOT modify any existing account. If the email already exists on the instance, the visitor MUST be directed to sign in and use the import in US2.

**Admin import**

- **FR-035**: Admin import MUST be available only to instance administrators.
- **FR-036**: Each bundle in an admin import MUST create one account, and each new user MUST receive one "Set your password" email.
- **FR-037**: A failed bundle in an admin import MUST NOT stop the other bundles in the same batch.

**Import from Cal.com**

- **FR-038**: The Cal.com import MUST read profile, schedules, event types and bookings through the Cal.com API and convert them into a move bundle in the same format.
- **FR-039**: The Cal.com API key MUST be used only for the duration of the import and MUST NOT be stored, logged or shown again.
- **FR-040**: The Cal.com import MUST always list the apps the user must reconnect, because apps cannot be read through the Cal.com API.

**Administration and visibility**

- **FR-041**: Instance administrators MUST be able to see every account move on the instance (way in, source link or upload, status, report) and re-run any of them.
- **FR-042**: The feature MUST be controlled by an instance-level switch that is off for the beta and on by default from v6.5.

**Scope boundaries**

- **FR-043**: The feature MUST NOT provide ongoing sync between instances, and MUST NOT move webhook delivery history, API keys or OAuth clients.
- **FR-044**: The feature MUST NOT provide import from Calendly, SavvyCal or Google appointment schedules in this release.
- **FR-045**: The feature MUST NOT add API v2 endpoints for export or import; it is available in the web application only.

### Key Entities

- **Move Bundle**: A single file that packs one account. It is a zip archive of JSON files with all identifiers from the old instance. It contains the files below and nothing else.
  - *Manifest*: bundle format version (1), source instance address, export time, exporting user's identifier, and item counts per file.
  - *Profile*: the account's profile settings, without secrets. Image fields hold addresses on the old instance.
  - *Schedules*: availability rules, date overrides, travel schedules and out-of-office entries.
  - *Event types*: event types with their locations, booking fields, limits, settings (including per-app settings), images and event-type translations.
  - *Apps*: every installed app with its type, identifier, connection data, selected calendars and destination calendar.
  - *Bookings*: the bookings the account hosts, from the last 24 months and upcoming, including unconfirmed, recurring and cancelled bookings, with attendees, booking-field answers, external references and identifier.
  - *Webhooks*: webhook subscriptions (address, triggers, payload template).
- **Account Export**: One export of one account. Has an owner, a status (pending, ready, failed, deleted), a size, a creation time and an expiry time 7 days after creation. Holds the bundle and the bundle-link token.
- **Account Import**: One import run. Has a target account (or none, for sign-up), the way in (settings, sign-up, admin, Cal.com), the source (bundle link or uploaded file), a status, and an import report. Kept with its source for 30 days so it can be re-run.
- **Import Report**: The per-step outcome of an import: created, updated and skipped counts, warnings and errors, and for failed downloads the HTTP status and the first 1 KB of the response.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with a typical account (up to 50 event types, 1 year of bookings, 3 connected apps) completes a move on their own, from export to a finished import, in under 10 minutes of their own time.
- **SC-002**: Within 14 days of a move, fewer than 10% of moved users reconnect at least one calendar, video or payment app.
- **SC-003**: In the 30 days after a move, zero attendees of moved bookings reach a "booking not found" page when they open a link sent before the move, on a same-domain move.
- **SC-004**: Running the same import twice on the same account produces zero new duplicate event types, bookings or attendees.
- **SC-005**: In a test with an export containing other users' bookings and event types, 0 items belonging to other users appear in the bundle.
- **SC-006**: An instance administrator can onboard 31 accounts from bundles in a single session, and each account matches the source's event types, schedules and admin/locked status.
- **SC-007**: For sign-up by import, 100% of accounts whose bundle records a confirmed email are usable without a confirmation email being sent.
- **SC-008**: When a bundle link fails, the report shows the reason (HTTP status and response text) on the same screen, so that the user can resolve the failure without contacting support in at least 80% of cases.
- **SC-009**: An import that is interrupted at any step can be completed by re-running it from the report page, with no manual cleanup.
- **SC-010**: A user without the instance-administrator role cannot change their own administrator role or locked state through any import, verified in 100% of tested import paths.

## Assumptions

The product requirements left the following open. Each decision below was made so the feature is safe by default and can be changed in planning. Where a decision differs from a product statement, it is noted.

- **Trust in bundles**: Bundles are not signed. Any data in a bundle, including the claim that an email is confirmed, is only as trustworthy as the source it came from. This is the main residual risk for sign-up by import (FR-033): a forged bundle could claim someone else's confirmed email. The product requirement (skip the confirmation email) is kept, and the planning phase must decide whether bundles should be signed by the source instance or whether the confirmation step should be kept for uploaded files. This is recorded as an open risk, not resolved here.
- **Role and locked state**: Only admin import sets the instance-administrator role and locked state from a bundle (FR-013). The product statement for settings import ("everything else follows the bundle") is narrowed so that a bundle cannot promote its importer to instance administrator.
- **Bookings exported**: The export includes bookings the account hosts, not bookings where the user is only an attendee or only a team member viewing the booking. The product statement "every booking shown in your Bookings list" is narrowed to hosted bookings to meet the rule that no other user's bookings are exported (G5).
- **Slug conflicts**: A slug that matches an event type created by an earlier import of the same account is updated in place (re-run). A slug that matches an unrelated event type is renamed with "-2". This resolves the product statement that appears both as "updated in place" and "renamed" (FR-014).
- **Booking identifiers across accounts**: A booking identifier that belongs to a different account is never overwritten (FR-017). This prevents a crafted bundle from replacing other users' bookings.
- **Private-network sources**: The product asks for private-network `http://` links to work while also reusing the webhook address check. These cannot both hold by default. The decision is that they are allowed only when the instance administrator enables private-network sources (FR-030). Self-hosted instances that need them turn the setting on; cloud instances keep it off. Redirect targets are checked the same way (FR-029).
- **Bundle-link secrecy**: The bundle link is equivalent to a credential, because it grants the bundle and its connection data (FR-004). Links are not written to logs, and reports redact the token.
- **Cross-domain links**: Attendee links are guaranteed only when the new instance serves the same domain (G3). A move to a different domain is supported for the account data, but existing attendee links on the old domain are out of scope; the product's open question about a "moved" banner on the old instance is deferred.
- **Event-type translations**: Included in the bundle (product open question 1 answered "yes"; the item is small).
- **Webhooks**: Always created disabled in this release (FR-023). The product open question about importing them enabled is deferred to a later release.
- **Calendly, SavvyCal and Google appointment schedules**: Out of scope for this release (product open question 2 is deferred to v2).
- **Cal.com access**: The Cal.com URL field accepts a self-hosted Cal.com; it is subject to the same address checks as bundle links (FR-028 to FR-030).
- **Image failures**: A failed image download does not stop the import (FR-021). This is a reasonable default for the product's re-hosting requirement.
- **Username conflicts on sign-up**: If the bundle's username is taken, a free username is assigned and reported (US3). The product did not specify this.
- **Import on profile email**: When importing into an existing account, the existing email is kept (FR-012); the email in the bundle is not applied.
- **Retention**: Exports are kept 7 days (FR-005); uploaded bundles and bundle-link sources are kept 30 days for re-runs (FR-027).
- **Rate and abuse limits on sign-up by import**: Sign-up by import uses the instance's existing sign-up protections. Dedicated rate limits are a planning decision.
- **Users and environment**: Each mover has a working account on the old instance and access to the old instance's sign-in or bundle link while it is available. The new instance has sign-up or admin accounts as described in the personas.
- **Personas**: Mover (regular user), instance administrator (runs the new instance), and attendee (never sees Account Move; their links keep working).
- **Rollout**: Feature switch off on 2027-02-22 for the beta (Brightwater Family Dental, Kessler & Voigt Steuerberatung, Northfield Community College Advising Center, Tidepool Coaching); on by default from v6.5 (2027-04-05).
- **Dependencies**: Existing account, sign-up, sign-in, booking, event-type, availability, connected-app, email, and image-storage features of the product are reused; this feature does not replace them.
