# Feature Specification: Account Move

**Feature Branch**: none (no branch created by this step; the spec directory is independent of branch names)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Account Move — bring your Cal.diy (or Cal.com) account with you" (PRD, Approved for build, last updated 2026-12-08; beta 2027-02-22, GA in v6.5 on 2027-04-05)

## Overview

A person can pack their whole Cal.diy account into one file (a **move bundle**) and unpack it on another Cal.diy instance. The move keeps their event types, availability, connected apps and bookings, so that attendees' existing reschedule and cancel links keep working and nobody has to rebuild the account by hand. Four ways in are supported: importing into the signed-in user's own account, signing up by importing, an instance admin importing a group of accounts, and importing from a Cal.com account through its API.

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one is an independently testable slice.
-->

### User Story 1 - Move my own account to another instance (Priority: P1)

A signed-in user exports their account on the old instance, then imports the resulting bundle into their account on the new instance, either by uploading the file or by pasting a bundle link. Afterwards their schedule, event types, connected calendars, video and payment apps, and bookings are all there, and the links their attendees received before the move still open the same bookings.

**Why this priority**: This is the core value of the feature and the path used by most movers (Brightwater, Kessler & Voigt, Tidepool). Every other way in reuses this import.

**Independent Test**: Export an account with event types, availability, a connected calendar, a connected payment app and upcoming bookings. Import the bundle into a second instance under the same domain. Check that the event types, availability, apps and bookings match, that the calendar and payment apps work without reconnecting, and that an attendee's reschedule link from before the move opens the same booking.

**Acceptance Scenarios**:

1. **Given** a signed-in user with a finished export, **When** they paste the bundle link into *Import* on the new instance and confirm the preview, **Then** the import runs in the background and the import report shows created and updated counts for each step.
2. **Given** an imported account whose calendar and payment apps were connected on the old instance, **When** the import finishes, **Then** those apps are connected on the new instance and the user does not have to reconnect them.
3. **Given** a booking that an attendee received a reschedule link for before the move, **When** the attendee opens that link on the new instance (same domain), **Then** it opens the same booking with the same time, status and details.
4. **Given** an upload larger than the configured maximum bundle size, **When** the user tries to upload it, **Then** the upload is refused before any data is changed and the user sees the size limit.
5. **Given** a user who has already created an export, **When** they create another export, **Then** the previous export file and its bundle link stop working.

---

### User Story 2 - Sign up by importing a bundle (Priority: P2)

Someone who has no account on the new instance creates one directly from a bundle on the sign-up page. The account takes its name, username (if free), time zone, locale and booking-page settings from the bundle, and the rest of the account is imported as in User Story 1.

**Why this priority**: It removes the separate account-creation step for new movers, but the account can be created and moved in other ways in the meantime.

**Independent Test**: On an instance with no account for the bundle's email, sign up with a bundle and a chosen password. Check that the profile fields match the bundle, that the rest of the account is imported, and that the person lands on the Bookings page.

**Acceptance Scenarios**:

1. **Given** sign-up is open and no account uses the bundle's email, **When** the person uploads a bundle, chooses a password and submits, **Then** an account is created with the bundle's name, time zone, locale and booking-page settings, and the rest of the bundle is imported.
2. **Given** the bundle's username is already taken on the new instance, **When** the account is created, **Then** the account is created with a free username and the report states the change.
3. **Given** an account already exists on the new instance with the bundle's email, **When** the person tries to sign up with the bundle, **Then** no account is created or changed and the person is asked to sign in and use *Import into my account* instead.
4. **Given** a bundle that says its owner was an instance admin on the old instance, **When** the account is created through sign-up, **Then** the new account is not an instance admin.

---

### User Story 3 - Admin imports a group of accounts (Priority: P2)

An instance admin onboards a whole practice or college department by uploading several bundles or pasting several bundle links. Each bundle becomes one account that looks exactly as it did on the old instance, including whether that person was an instance admin and whether the account was locked. Each new user receives a set-password email.

**Why this priority**: It serves the merger case (Northfield, 31 advisors) and the self-hosted practice case, both of which must be done in one step rather than one person at a time.

**Independent Test**: Create three bundles, one of which is an admin with a locked account. Admin-import all three in one operation. Check that three accounts exist, that each account's profile, event types, bookings and apps match its bundle, that the admin role and locked state carry over, and that each new user got one set-password email.

**Acceptance Scenarios**:

1. **Given** an instance admin and three bundles, **When** the admin uploads all three in one operation, **Then** three accounts are created and each one shows the import report for its bundle.
2. **Given** a bundle whose owner was an instance admin and whose account was locked on the old instance, **When** it is admin-imported, **Then** the new account is an instance admin and is locked.
3. **Given** a bundle from which the admin deletes two test event types before upload, **When** it is imported, **Then** those event types are not created and no other event type is affected.
4. **Given** a bundle whose email already belongs to an account on the new instance, **When** the admin imports it, **Then** that bundle creates nothing, is reported as skipped with the reason, and the other bundles still import.

---

### User Story 4 - Safe to repeat and to re-run (Priority: P2)

If an import stops halfway, or the person exports again a day later with newer bookings, running the same import again brings the account up to date without duplicates. Re-runs can be started from the import report, by the person who started the import or by an instance admin.

**Why this priority**: Pull links fail for network reasons often (the old instance's sign-in page, a proxy error), and the beta showed that people need to retry without support.

**Independent Test**: Import a bundle, interrupt the import after the event types step, run it again from the report page, and then import a newer export of the same account. Check that there are no duplicate event types or bookings, and that the newer bookings appear and the changed ones are updated.

**Acceptance Scenarios**:

1. **Given** an import that stopped after the event-types step, **When** the user re-runs it from the report page, **Then** the completed steps are not duplicated and the remaining steps complete.
2. **Given** a booking already imported, **When** a newer bundle of the same account changes its status or time, **Then** the existing booking is updated and no second booking is created.
3. **Given** a bundle whose booking identifier already belongs to a different account on the new instance, **When** it is imported, **Then** that other account's booking is left unchanged and the report shows a warning.

---

### User Story 5 - Import from Cal.com (Priority: P3)

A user who has a Cal.com account enters a Cal.com API key. The system reads the account's profile, schedules, event types and bookings and turns them into a bundle, which then goes through the same preview and import as User Story 1. Because Cal.com does not expose connected apps, the user is asked to reconnect them, and the report lists which ones.

**Why this priority**: It answers the most common question in the project's discussions, but it depends on the import pipeline from Stories 1 to 4 and has a lower volume of expected use.

**Independent Test**: Use a Cal.com test account with event types, schedules and bookings. Import it with its API key. Check that the bundle matches the Cal.com data, that the key is not stored after the import, and that the report lists the apps to reconnect.

**Acceptance Scenarios**:

1. **Given** a valid Cal.com API key, **When** the user starts the import, **Then** the import preview shows the event types, schedules and bookings read from Cal.com.
2. **Given** a completed Cal.com import, **When** the report is opened, **Then** it lists every app the user must reconnect.
3. **Given** a completed or failed Cal.com import, **When** the stored import data is checked, **Then** the API key is not present in any stored record, log or report.

---

### Edge Cases

- A bundle link is opened after its 7-day window: the link returns the same "not found" response as a link that never existed, and the import report tells the user the link has expired and that a new export is needed.
- A bundle link returns an HTML page instead of a bundle (for example an SSO sign-in page or a proxy error page): the import fails, and the report shows the HTTP status and the first 1 KB of the response body.
- A bundle link redirects to another host or to a private address: each redirect target is checked again against the same rules as the first address, and redirects beyond 5 fail the import.
- A plain `http://` or private-network link on the hosted service (not self-hosted): refused with a clear message; the same link works on a self-hosted instance.
- An image URL in the bundle is unreachable or returns an error: the rest of the import continues, the image is left empty, and the report shows the warning with the HTTP status.
- A bundle file is corrupt, is not a zip archive, contains paths that point outside the archive, or expands far beyond the size limit: refused before any data changes.
- A bundle is missing one of its files: the steps that need that file are skipped with a warning; steps whose files are present still run.
- A bundle contains fields the new instance does not know: they are ignored and listed in the report.
- The import of an app fails because that app is not enabled on the new instance: the app is skipped with a warning naming it.
- An event type in the bundle has a slug the account already uses: it is updated in place, not renamed.
- A booking's owner is a different account than the importing user's target on the new instance: the booking is not changed.
- An export is created while an import of the previous one is still running: the import continues using the bundle it started with.
- Two imports for the same target account are started at the same time: the second one waits or is refused with a message; the account is never half-written by two imports at once.
- A person who was removed from a team on the old instance: team-only bookings they could see but do not organize are not included in their bundle.
- The bundle contains webhooks that point at the old instance: they are imported disabled and are not called until the user re-enables them.
- Bookings in the past or cancelled older than 24 months: not included in the bundle.

## Requirements *(mandatory)*

### Functional Requirements

**Export**

- **FR-001**: Every signed-in user MUST be able to create, download and delete an export of their own account. A user MUST NOT be able to export another user's account.
- **FR-002**: The bundle MUST contain the following and nothing else: the user's profile; schedules, with availability rules, date overrides, travel schedules and out-of-office entries; event types, with locations, booking fields, limits, per-app settings and images; installed apps, with their connection, selected calendars and destination calendar; bookings the user organizes that appear in their Bookings list (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back), with attendees, booking-field answers and booking references; and webhook subscriptions.
- **FR-003**: The bundle MUST NOT contain the account's password, two-factor secret or backup codes, and the import MUST ignore those fields if a bundle contains them.
- **FR-004**: Creating a new export MUST replace the user's previous export, and the previous bundle file and bundle link MUST stop working.
- **FR-005**: An export MUST be built in the background. When it is ready, the user MUST receive an email and the export page MUST offer a download and a copy-able bundle link.
- **FR-006**: A bundle link MUST open without a sign-in, MUST stay valid for 7 days from creation, and MUST work any number of times in that window. The link MUST be unguessable. A wrong or expired link MUST return the same response as a link that never existed.
- **FR-007**: Export files and their links MUST be deleted automatically 7 days after creation. Deleting an export by hand MUST remove the file and the link at once.
- **FR-008**: The export page MUST tell the user that the bundle link gives full access to the bundle to anyone who has it, and that it expires after 7 days.

**Import, common rules for all four ways in**

- **FR-009**: All four ways in (import into my account, sign up by import, admin import, import from Cal.com) MUST use the same import behaviour. The way in MUST only decide which account the bundle is applied to: the signed-in user's account, a new account created from the sign-up page, or a new account per bundle created by an admin.
- **FR-010**: A bundle MUST be accepted either as an uploaded file of at most the configured maximum size (default 200 MB) or as a bundle link, in which case the instance fetches the bundle itself.
- **FR-011**: Before anything changes, the user MUST see a preview listing what will be created and what will be updated, per category (event types, schedules, bookings, apps, webhooks), and any conflicts. The user MUST confirm the preview before the import starts.
- **FR-012**: The import MUST validate the bundle before changing data: each file must match its expected structure, no file path may point outside the bundle, and the decompressed size must stay within a fixed limit. A bundle that fails validation MUST be refused with a message that names the problem.
- **FR-013**: The import MUST run in the background in this order: profile, schedules, event types, apps, bookings, images, webhooks. Each step's outcome MUST be recorded in the import report as it finishes.
- **FR-014**: Unknown fields in a bundle MUST be ignored and listed in the report, so that bundles from newer or older instances still import.
- **FR-015**: Two imports MUST NOT run at the same time for the same target account.

**Profile**

- **FR-016**: On *Import into my account*, the account's current email MUST be kept. All other profile fields MUST follow the bundle, so that the account looks as it did on the old instance.
- **FR-017**: The new instance MUST keep its own internal identifiers for accounts, event types, bookings and apps. The old instance's identifiers MUST be used only to match records within the bundle.
- **FR-018**: On sign-up and admin import, the account MUST be created from the bundle's profile fields: name, email, username (if free on the instance), time zone, locale and booking-page settings.

**Event types, schedules and webhooks**

- **FR-019**: Event types MUST be matched by slug within the target account. A slug the account already uses MUST be updated in place. A new slug MUST create a new event type.
- **FR-020**: Schedules MUST be created or updated so that the target account's availability matches the bundle.
- **FR-021**: Webhook subscriptions MUST be created in the disabled state, whatever state they had on the old instance.

**Bookings**

- **FR-022**: Each booking MUST keep the identifier (`uid`) it had on the old instance. If a booking with that identifier already belongs to the target account, it MUST be updated to match the bundle: status, times, attendees, answers, references and owner. Otherwise it MUST be created with that identifier.
- **FR-023**: If a booking with the bundle's identifier belongs to a different account on the target instance, that booking MUST NOT be changed, and the report MUST show a warning.
- **FR-024**: Imported bookings MUST NOT send emails, SMS messages or webhook calls to attendees, and MUST NOT create new events in connected calendars. Existing events in connected calendars MUST be re-linked through their stored references.
- **FR-025**: When the target instance serves the same domain as the old instance, every reschedule, booking and cancel link sent before the move for an imported booking MUST open that same booking afterwards.

**Apps and credentials**

- **FR-026**: Apps from the bundle MUST be re-created on the target account with their connection, selected calendars and destination calendar, so that they keep working without the user reconnecting them.
- **FR-027**: Connection credentials MUST be stored on the target instance under that instance's own encryption, and MUST NOT appear in the report, in logs, or in any response other than the owner's own account settings.
- **FR-028**: An app that cannot be restored on the target instance (for example because it is not enabled there) MUST be skipped and named in the report.

**Images**

- **FR-029**: Images referenced by the bundle (profile photo, booking-page banner, event-type images) MUST be downloaded and stored on the target instance. Nothing in the imported account may keep pointing at the old instance.
- **FR-030**: A failed image download MUST NOT stop the import. The image MUST be left empty and the report MUST show the warning with the HTTP status.

**Fetching from URLs (bundle links, images, Cal.com)**

- **FR-031**: Every outbound request made during an import (bundle link, images, Cal.com API calls) MUST pass the same URL safety rules that webhooks use on the same instance. On a self-hosted instance, plain `http://` addresses and private-network addresses are allowed, because self-hosters often run the old and new instance side by side. On the hosted service, only `https://` addresses on public networks are allowed.
- **FR-032**: Every redirect MUST be checked against the rules in FR-031 before it is followed. No more than 5 redirects may be followed.
- **FR-033**: Each request MUST time out after 60 seconds. A downloaded bundle MUST NOT exceed the configured maximum size.
- **FR-034**: When a download fails (bundle link, image or Cal.com call), the import report MUST show the HTTP status and the first 1 KB of the response body, so that the user can see whether they received a sign-in page or a proxy error.

**Sign up by import**

- **FR-035**: Sign-up by import MUST be shown on the sign-up page, below the form, with the wording "Moving from another Cal.diy or Cal.com? Bring your account."
- **FR-036**: Sign-up by import MUST NOT trust any email-verified claim in the bundle. The new account MUST go through the instance's normal email confirmation before it is used.
- **FR-037**: Sign-up by import MUST NOT grant the instance admin role, and MUST NOT lock or unlock the account, based on the bundle.
- **FR-038**: If an account with the bundle's email already exists on the instance, sign-up by import MUST create nothing and MUST tell the person to sign in and use *Import into my account*.

**Admin import**

- **FR-039**: Only instance admins MUST be able to use admin import. Admin import MUST accept one or more bundles, uploaded or as bundle links.
- **FR-040**: For each bundle, admin import MUST create one account from the bundle's profile, including whether the person was an instance admin and whether the account was locked on the old instance, and then import the rest of the bundle.
- **FR-041**: Admin import MUST skip, without changing anything, any bundle whose email already belongs to an account on the instance, and MUST report the reason. Other bundles in the same operation MUST still import.
- **FR-042**: Each account created by admin import MUST receive a set-password email, using the instance's existing password-reset email.

**Import from Cal.com**

- **FR-043**: The user MUST enter a Cal.com API key. The Cal.com address MUST default to the Cal.com cloud API and MUST be changeable for self-hosted Cal.com.
- **FR-044**: The converter MUST read the profile, schedules, event types and bookings, and turn them into a bundle that then goes through FR-011 onward.
- **FR-045**: The Cal.com API key MUST be used only while the import runs and MUST NOT be stored in any record, log or report.
- **FR-046**: Cal.com imports MUST list every app that the user must reconnect, because connected apps cannot be read through the Cal.com API.

**Re-runs and reports**

- **FR-047**: Any import MUST be re-runnable from the import report. Re-running MUST NOT duplicate event types, bookings or other records, and MUST resume at the step after the last completed one when that is possible.
- **FR-048**: The import report MUST show, for each step, the created, updated and skipped counts and any warnings.
- **FR-049**: Uploaded bundles and bundle links that were used for an import MUST be kept for 30 days so the import can be re-run. A bundle link MUST be kept exactly as entered.
- **FR-050**: The user who started an import MUST be able to re-run it. Instance admins MUST be able to re-run any import on their instance.

**Permissions and administration**

- **FR-051**: Instance admins MUST have an *Account moves* page that lists every import on the instance with its entry point, source (bundle link or upload), status and report, and a re-run action.
- **FR-052**: A user MUST NOT see another user's imports or exports.

**Rollout, configuration and logging**

- **FR-053**: All four entry points MUST be controlled by a feature flag named `account-move`. The flag MUST be off by default on instances during the beta and on by default from the v6.5 release.
- **FR-054**: The maximum bundle size MUST be configurable on the instance, with a default of 200 MB.
- **FR-055**: Bundle links, Cal.com API keys and credential values MUST NOT appear in logs. Background task logs MUST include the timing of each import step.
- **FR-056**: The feature MUST NOT change anything on the old instance. Export MUST be read-only with respect to the account being exported.
- **FR-057**: Nothing in this feature is exposed through the public API. Export and import are available in the web app only.

### Key Entities

- **Move bundle**: A single file that holds one account's data. It contains a manifest (format version, source instance, export time, exporting user and counts per file) and the data files listed in FR-002. Its identifiers are those of the old instance.
- **Export**: One request to build a move bundle for one user. Has an owner, a status (pending, ready, failed or deleted), a size, a creation time and an expiry time 7 days after creation. A user has at most one active export.
- **Bundle link**: A link to one export's bundle. It carries an access token, works for 7 days, and stops working when the export is replaced or deleted.
- **Import**: One run of an import. Records the entry point (into my account, sign-up, admin or Cal.com), the target account, who started it, the source (bundle link or upload), its status and its report. Re-runs reuse the same source.
- **Import report**: The per-step record of created, updated and skipped counts, warnings and download failure details for one import.
- **Account**: The target user of an import. Holds the profile, schedules, event types, apps, bookings and webhooks that the bundle restores.
- **Booking**: A meeting between the account's owner and attendees, identified by an identifier that is kept across the move so that existing links keep working.
- **Connected app**: An installed integration (calendar, video, payment and others) with its connection and calendar selections.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A signed-in user with up to 50 event types and two years of bookings completes the export and the import into a second instance with less than 10 minutes of their own active time, without help from an instance admin.
- **SC-002**: In acceptance testing, 100% of reschedule and cancel links sent for imported bookings open the same booking after the move, when the new instance serves the same domain.
- **SC-003**: Running the same import twice produces zero duplicate event types or bookings in every test run.
- **SC-004**: In every exported bundle tested, 0 bookings, event types or booking answers belong to another user.
- **SC-005**: Apps connected before the move keep working after the move for at least 90% of moved users within 14 days, so that fewer than 10% of moved users need to reconnect an app (measured through the reconnect rate).
- **SC-006**: An instance admin can onboard 31 accounts from bundles in a single operation, and each account's profile, event types, bookings and apps match its bundle in acceptance testing.
- **SC-007**: Every failed download shows its HTTP status and the first 1 KB of the response body in the import report, so that support does not need to ask the user for those details.
- **SC-008**: 0 accounts are created by sign-up by import without the instance's normal email confirmation.
- **SC-009**: Every redirect hop and every outbound request made during an import is checked against the URL rules in FR-031 and FR-032, with no bypass found in security testing.

## Assumptions

The PRD left these points open or implied them. Each one was decided without stakeholder input, so each one should be reviewed by the PM and the eng lead before beta.

- **Sign-up verification overrides the PRD (FR-036).** The PRD (§5.3) skips the confirmation email for sign-up imports because the bundle's account was verified on the old instance. Bundles are not signed, so any person can write a bundle that claims any email is verified. The spec therefore keeps normal email confirmation for sign-up import. This removes the speed-up the PRD wanted; it can be revisited only with a way to prove a bundle is genuine.
- **Sign-up and bundles cannot grant admin rights (FR-037).** Only admin import (FR-040) carries the instance-admin role and the locked state from the bundle, and only because an instance admin is doing the import.
- **Bookings in the bundle are the ones the user organizes (FR-002).** The PRD's G5 says the bundle holds only the bookings the person hosts, while §7 says "every booking shown in your Bookings list". The spec takes the narrower reading: bookings where the user is the organizer. Team bookings that the user can see but does not organize are excluded.
- **Booking identifiers are protected across accounts (FR-023).** The PRD says an existing booking with the same identifier is updated to match the bundle, including its owner. Doing that across accounts would let one bundle overwrite another person's booking. The spec only updates bookings already owned by the target account.
- **Private-network and `http` links follow the webhook rule (FR-031).** The PRD says plain `http` and private addresses "must work", and also says to reuse the webhook URL check. That check allows them only on self-hosted instances and blocks them on the hosted service. The spec follows the webhook rule. The hosted service therefore refuses those links, and the PRD's requirement is met for self-hosted instances only.
- **Slug matching never renames (FR-019).** The PRD's preview wording ("renamed `…-2`") is applied only when a slug collides within the same team. Within one personal account, a matching slug is updated in place, as FR-8 of the PRD says.
- **Event-type translations are included.** PRD §13.1 leaned towards yes and the data is small. They are part of the bundle's event-type data.
- **Webhooks are always imported disabled (FR-021).** PRD §13.4 is left open. The conservative default avoids sending real traffic to the old instance's endpoints until the user re-enables them.
- **No "move" banner in this feature.** PRD §13.3 is out of scope for this spec and can be a follow-up.
- **Calendly, SavvyCal and Google appointment schedules are out of scope**, as the PRD says (§3, §13.2).
- **Credentials in the bundle are the highest-risk data.** The PRD requires the connection records to move, so the bundle carries app credentials and a bundle link is a bearer credential for seven days. The spec treats them as secrets (FR-006, FR-008, FR-027, FR-055) and requires a security review of the bundle's credential handling before beta. That review is not done by this specification.
- **Admin import skips existing emails (FR-041).** The PRD does not say what happens when a bundle's email already exists. Skipping is the safer choice, and the report explains it.
- **One import per account at a time (FR-015)** and **uploaded bundles are kept for 30 days** (FR-049, as the PRD says) are reasonable defaults.
- **Bundle links expire after 7 days (FR-006).** A pull link made after that cannot be re-run. The user has to export again. Bundles already uploaded can still be re-run for 30 days.
- **Implementation detail is left to the plan.** The PRD's component list, data model, task names and file locations (its §8 and §9) belong in the plan step, not in this specification.
- **Feature flag scope (FR-053).** The PRD says the flag is "off on 2027-02-22 for the beta, on by default from v6.5"; the spec reads this as off by default during beta and on by default at GA.
- **Metrics and logs (PRD §12).** Counts of exports, imports by entry point, durations and re-run share are tracked as the PRD lists; they are not separate functional requirements here.

## Out of Scope

- Ongoing two-way sync between instances.
- Moving webhook delivery history, API keys or OAuth clients. API keys are re-issued on the new instance.
- Calendly, SavvyCal and Google appointment schedule imports.
- API v2 endpoints for export and import. Web app only.
