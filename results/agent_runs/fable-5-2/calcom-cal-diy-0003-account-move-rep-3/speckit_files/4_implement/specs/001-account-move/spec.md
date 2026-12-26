# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Account Move — bring your Cal.diy (or Cal.com) account with you" (approved PRD by Rosalind Achterberg, last updated 2026-12-08; target beta 2027-02-22, GA v6.5 2027-04-05)

## Overview

Moving a Cal.diy account between instances is a manual rebuild today: event types, working hours and app connections are re-created by hand, booking history is lost, and attendees' reschedule and cancel links stop working.

Account Move packs one person's account into a single file, the **move bundle** (`.calmove`), on the old instance and unpacks it on a new one. A bundle can come in four ways: imported into an existing account, used to sign up, loaded in bulk by an instance admin, or produced from a Cal.com account using a Cal.com API key.

A bundle is a file that its holder can open and edit, and it carries live app connections and attendees' personal data. This specification therefore treats every bundle as **untrusted input** on the importing side and as **secret material** on the exporting side. Where the PRD's wording would let a bundle's contents decide privileges, ownership of other people's data, or where the server connects to, this specification narrows the behaviour; each such decision is listed under [Assumptions](#assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account as a move bundle (Priority: P1)

A signed-in user on the old instance opens *Settings → My account → Move account* and creates an export. The bundle is built in the background; when it is ready they get an email and the page offers **Download bundle** and **Copy bundle link**. The bundle link can be pasted into another instance so that instance downloads the bundle directly.

**Why this priority**: Nothing else in the feature works without a bundle. Export alone already gives users a portable copy of their own account.

**Independent Test**: Create an export for an account with event types, schedules, connected apps, bookings and webhooks; download it; confirm it holds exactly the defined files, only that user's data, and that the bundle link works without a session until it expires or is deleted.

**Acceptance Scenarios**:

1. **Given** a signed-in user who has just re-confirmed their identity, **When** they create an export, **Then** a bundle is built in the background, the page shows its progress, and on completion the user receives an email and sees **Download bundle** and **Copy bundle link**.
2. **Given** a ready export, **When** anyone opens the bundle link without being signed in within 7 days, **Then** the bundle is returned, and it can be fetched again any number of times in that period.
3. **Given** a ready export, **When** the user creates a new export, **Then** the previous bundle and its link stop working immediately and only the new one is active.
4. **Given** a ready export, **When** the user chooses *Delete export* or 7 days pass, **Then** the bundle file is removed and the link returns the same "not available" response as a link that never existed.
5. **Given** an account that hosts bookings and also appears as an attendee on, or can see, other people's bookings, **When** the export is built, **Then** the bundle contains only bookings the user hosts, from the last 24 months, and none of the other bookings.
6. **Given** a bundle link with a wrong or missing secret, **When** it is opened, **Then** the response is indistinguishable from that for an expired, deleted or non-existent export, and repeated attempts are throttled.
7. **Given** an admin who is impersonating a user, **When** they try to create, download or copy the link of that user's export, **Then** the action is refused.

---

### User Story 2 - Import a bundle into my existing account (Priority: P1)

A signed-in user on the new instance opens *Settings → My account → Import*, uploads a `.calmove` file or pastes a bundle link, reviews a preview of what will be created, updated or skipped, confirms, and receives an import report. Their event types, schedules, apps, bookings, images and webhooks arrive; existing attendee links for the moved bookings keep working when the new instance serves the same domain.

**Why this priority**: Together with export this is the core move and the first milestone (2027-01-25).

**Independent Test**: Export an account from instance A, import it into a fresh account on instance B, and compare event types, schedules, bookings (same `uid`s), apps and images; open a pre-move reschedule link against B.

**Acceptance Scenarios**:

1. **Given** a valid bundle uploaded or linked, **When** the preview is shown, **Then** it lists per section what will be created, updated or skipped, every conflict (for example an event-type slug already in use, which will be imported as `…-2`), and every item that will be ignored and why.
2. **Given** a confirmed import, **When** it completes, **Then** the report shows created / updated / skipped counts and warnings per step, and the account's email address, sign-in method, password, two-factor settings, role and locked state are unchanged.
3. **Given** a bundle whose profile has been edited to claim an admin role, a different email, a verified email, or a different sign-in method, **When** it is imported into my account, **Then** those values are ignored and reported as skipped.
4. **Given** a bundle containing a booking whose `uid` already belongs to a booking hosted by a different user on this instance, **When** the import runs, **Then** that booking is left completely untouched, is not reassigned, and the report lists it as skipped because of a conflict.
5. **Given** a bundle containing bookings whose `uid`s do not exist on this instance, **When** the import runs, **Then** each is created with the same `uid`, hosted by the importing user, and no email, SMS, webhook or new calendar event is produced.
6. **Given** a moved booking and a new instance on the same domain as the old one, **When** an attendee opens a booking, reschedule or cancel link sent before the move, **Then** it opens that booking.
7. **Given** a bundle with app connections for apps that are available on this instance, **When** the import runs, **Then** each app is connected on the importing user's account with its selected calendars and destination calendar, and any app that cannot be carried over is listed in the report as "reconnect needed".
8. **Given** a bundle with image addresses, **When** the import runs, **Then** each image that can be fetched under the outbound rules and is a valid image is stored on this instance and nothing in the account still points at the old instance; images that fail are reported and left unset.
9. **Given** a bundle from which the user removed some event types or bookings, or whole files, **When** it is imported, **Then** the remaining content is imported and the missing parts are simply not created.
10. **Given** a bundle link that points to a private or internal network address that the instance admin has not approved as a source, **When** the user submits it, **Then** the import is refused with an explanation and no request is made to that address.

---

### User Story 3 - Re-run an import safely (Priority: P2)

After an import stops halfway, or after the user exports again with newer bookings, they run the import again from the report page (or start a new import with the newer bundle) and the account is brought up to date without duplicates.

**Why this priority**: Moves fail in the middle and people keep taking bookings on the old instance during a move; without safe repetition the first two stories are fragile.

**Independent Test**: Import a bundle, interrupt it after the event-type step, re-run it; then import a newer bundle from the same source and confirm counts of event types, schedules, apps, bookings and webhooks equal those of the source with no duplicates.

**Acceptance Scenarios**:

1. **Given** an import that failed at one step, **When** the user who started it re-runs it from the report page, **Then** completed steps are not duplicated and the remaining steps are applied.
2. **Given** a completed import, **When** the same bundle is imported again, **Then** nothing is duplicated and the report shows items as updated or unchanged.
3. **Given** a completed import and a newer bundle from the same source account, **When** it is imported, **Then** new bookings are added and previously imported items are updated in place.
4. **Given** a previously imported booking that was since rescheduled or cancelled on the new instance, **When** an older bundle is re-applied, **Then** the newer local state is kept and the report lists the booking as skipped.
5. **Given** an import started by another user, **When** a non-admin user tries to view or re-run it, **Then** access is refused.

---

### User Story 4 - Sign up by importing a bundle (Priority: P2)

Someone with no account on the new instance uses *"Moving from another Cal.diy or Cal.com? Bring your account."* on the sign-up page, provides a bundle (upload or link) and chooses a password. Their account is created from the bundle's profile and the rest of the bundle is imported; they land on their Bookings page.

**Why this priority**: Removes the biggest onboarding obstacle for movers (delayed confirmation emails), but depends on stories 1–2 and carries the highest abuse risk, so it follows them (milestone 2027-02-08).

**Independent Test**: With sign-up open, sign up from a bundle pulled from an admin-approved source instance and confirm immediate access; repeat with an uploaded bundle and confirm that the account requires email confirmation before it can be used.

**Acceptance Scenarios**:

1. **Given** open sign-up and a bundle pulled directly through a bundle link from a source instance the admin has approved as trusted, whose profile shows a confirmed email, **When** the person completes sign-up by import, **Then** the account is created with the bundle's name, email, username (if available), time zone, locale and booking-page settings, is usable immediately without a confirmation email, and the import proceeds.
2. **Given** an uploaded bundle, or a bundle from a source that is not approved as trusted, **When** the person completes sign-up by import, **Then** the instance's normal email confirmation applies before the account can be used, and the import is applied once the email is confirmed.
3. **Given** any bundle used for sign-up, **When** the account is created, **Then** it is a regular, unlocked user account regardless of what role, locked state or verification state the bundle claims.
4. **Given** an email address that already has an account, **When** sign-up by import is attempted, **Then** no account is created or changed and the person is told to sign in and use *Import into my account*, in the same way normal sign-up responds to an email already in use.
5. **Given** sign-up is closed or restricted on the instance, or the feature is switched off, **When** someone visits the sign-up page, **Then** sign-up by import is not offered and direct requests are refused.
6. **Given** the bundle's username is taken or not permitted on this instance, **When** the account is created, **Then** an available username is assigned under the normal sign-up rules and the report says so.

---

### User Story 5 - Admin onboards several accounts from bundles (Priority: P2)

An instance admin opens *Settings → Admin → Users → Import accounts*, provides one or more bundles (uploads or links), reviews what accounts will be created, confirms, and each person receives a "Set your password" email.

**Why this priority**: Enables instance mergers and practice-wide onboarding (Northfield), after the single-account path is proven (milestone 2027-02-08).

**Independent Test**: As admin, load several bundles including one whose profile was an admin and one that was locked; confirm the preview flags both, that they are only carried over after explicit confirmation, and that each new user gets a set-password email.

**Acceptance Scenarios**:

1. **Given** several bundles, **When** the admin opens the preview, **Then** it shows, per bundle, the email, username and name of the account to be created, and prominently flags every bundle that would create an instance admin or a locked account.
2. **Given** a bundle that would create an instance admin, **When** the admin confirms the batch without explicitly approving that elevated role for that account, **Then** the account is created as a regular user and the report says the role was not carried over.
3. **Given** a bundle whose email already belongs to an account on this instance, **When** the batch runs, **Then** that bundle is skipped, the existing account is not modified, and the other bundles continue.
4. **Given** a confirmed batch, **When** each account is created, **Then** that person receives the existing "Set your password" email and cannot sign in before setting one.
5. **Given** a user who is not an instance admin, **When** they try to open or call admin import, **Then** it is refused.
6. **Given** a batch in which one bundle is invalid, **When** the batch runs, **Then** the invalid bundle fails with its own report and the remaining bundles are processed.

---

### User Story 6 - Import from Cal.com (Priority: P3)

A signed-in user opens *Settings → My account → Import → From Cal.com*, pastes a Cal.com API key (and optionally changes the Cal.com address for self-hosted Cal.com). The system reads their profile, schedules, event types and bookings, turns them into a bundle, and continues with the normal preview, confirmation and report.

**Why this priority**: Most-requested migration source, but it builds on the bundle import path and is the last milestone before beta (2027-02-15).

**Independent Test**: With a Cal.com account and API key, run the import and confirm that profile settings, schedules, event types and bookings appear, that the report lists apps to reconnect, and that the API key is not retrievable anywhere afterwards.

**Acceptance Scenarios**:

1. **Given** a valid Cal.com API key and the default Cal.com address, **When** the user starts the import, **Then** a preview equivalent to a bundle import is shown, and on confirmation the data is imported into the signed-in user's account.
2. **Given** a completed Cal.com import, **When** the report is shown, **Then** it lists the apps the user needs to reconnect, because app connections cannot be read from Cal.com.
3. **Given** a completed or failed Cal.com import, **When** stored import records, reports, logs and admin views are inspected, **Then** the API key appears in none of them.
4. **Given** a custom Cal.com address that points to a private or internal network address not approved by the admin, **When** the user starts the import, **Then** it is refused and neither a request nor the API key is sent to that address.
5. **Given** an invalid or revoked API key, **When** the import starts, **Then** the user sees a clear error and nothing is changed on their account.

---

### User Story 7 - Admin controls and oversight (Priority: P3)

An instance admin switches the feature on or off, decides which source instances are trusted, and reviews all imports on the instance under *Settings → Admin → Account moves*, with the ability to re-run one.

**Why this priority**: Needed for controlled rollout and support, but not for the core user value.

**Independent Test**: Toggle the feature and verify every entry point (including bundle links) follows; add a private-network source instance to the trusted list and verify a pull from it now works; view the list of imports and re-run one.

**Acceptance Scenarios**:

1. **Given** the feature is off, **When** any user opens the export, import, sign-up-by-import or admin import screens, or a bundle link, **Then** none of them is available.
2. **Given** an old instance reachable only at a private network address, **When** the admin adds that host to the trusted source instances, **Then** bundle links and images on that host can be pulled, while every other private or internal address stays unreachable.
3. **Given** imports exist on the instance, **When** an admin opens *Account moves*, **Then** they see for each import the way in, the source (source host for a link, or "upload"), status and report, without any bundle-link secret or API key being displayed.
4. **Given** an import in the list, **When** an admin re-runs it, **Then** it is re-applied to the same target account in the same way as originally, and the action is recorded with the admin's identity.

---

### Edge Cases

- **Malformed or hostile archive**: a file that is not a valid bundle, has an unsupported format version, contains unexpected files, entries with path components, or expands far beyond the size limit is rejected before anything is applied; nothing from it is written outside the import's own working area.
- **Bundle larger than the limit** (default 200 MB, admin-configurable): rejected for uploads, and a pull is aborted once the limit is reached.
- **Bundle link returns something that is not a bundle** (for example a login page or proxy error page): the import fails and the report shows the response status and a short plain-text excerpt (see FR-041).
- **Redirects on a pull**: up to 5 are followed; each hop must independently satisfy the outbound rules, and a hop that fails them ends the download.
- **Identifiers in the bundle**: all are the old instance's and mean nothing here. A bundle that references a team, another user, another account's calendar connection or an event type not in the bundle has that reference dropped; it never resolves to a record on this instance that the target account does not own.
- **Team and managed event types** and their bookings: not part of a bundle; reported on the export page as not included.
- **Event-type slug already used by an unrelated event type on the account**: the imported one is created as `…-2` (next free suffix); the existing one is untouched. Subsequent re-runs update the `…-2` one.
- **Booking that refers to an event type missing from the bundle**: imported as history without an event-type link; the report warns that rescheduling may not be available for it.
- **Imported future booking overlaps an existing booking on the target account**: imported as it is and flagged as a warning.
- **App not available or not enabled on the new instance**, or new instance configured with different app registration than the old one: the connection is not created (or is marked as needing reconnection) and the report lists it.
- **Username in the bundle is taken, reserved or not allowed**: on import into an existing account the current username is kept; on account creation the normal sign-up rules choose an available one.
- **Two imports for the same target account at once**: the second waits or is refused; they never interleave.
- **Export while one is in progress**: replaces it; at most one active export per user.
- **Exporting user's account is deleted or locked on the old instance**: their export and bundle link stop working.
- **Sign-up by import is abandoned** before the account exists (or before email confirmation within the confirmation window): the uploaded bundle is discarded and not retained.
- **Re-run after the 30-day retention** of the stored bundle: not available; the user starts a new import.
- **Image address that is not an image**, is too large, or points to a disallowed destination: skipped and reported; the field is left empty rather than pointing at the old instance.
- **Webhook whose address would not be accepted when created by hand**: skipped and reported.

## Requirements *(mandatory)*

### Functional Requirements

#### Export

- **FR-001**: Every signed-in user MUST be able to create, download and delete an export of their own account, and of no other account. Instance admins have no way to export another user's account, and export actions MUST be refused in impersonated sessions. *(PRD FR-1)*
- **FR-002**: Creating an export MUST require the user to have re-confirmed their identity recently (password, and second factor where enabled), because a bundle contains live app connections.
- **FR-003**: The export MUST be built in the background; the page MUST show its state (in progress, ready, failed), and the user MUST be emailed when it is ready. The email MUST NOT contain the bundle link or the bundle.
- **FR-004**: A bundle MUST contain exactly these files and nothing else: `manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`, with the contents defined in [Key Entities](#key-entities-include-if-feature-involves-data). *(PRD FR-2)*
- **FR-005**: A bundle MUST contain only data that belongs to the exporting user: their profile settings, personal event types, schedules, own app connections, webhooks, and bookings they host from the last 24 months with those bookings' attendees, answers and calendar references. It MUST NOT contain other users' bookings, event types or booking answers, bookings on which the user is only an attendee, bookings they can merely see through a team or admin role, or team-owned or instance-wide app connections. *(PRD G5)*
- **FR-006**: The profile in a bundle MUST be limited to a defined set of personal, presentation and scheduling settings. It MUST NOT contain the password, two-factor secret, backup codes, or any other sign-in secret, session, token or key; any newly introduced account attribute stays out of bundles until it is deliberately added to the defined set.
- **FR-007**: The export page MUST tell the user, before they create or share a bundle, that the bundle and its link give access to their connected apps and their attendees' details and must be handled like a password. The user MUST be able to create an export without app connections.
- **FR-008**: A ready export MUST offer a bundle link that works without a session, for 7 days from creation, any number of times. *(PRD FR-3)*
- **FR-009**: The secret in a bundle link MUST be unguessable, MUST be checked in a way that does not reveal how close a guess is, and MUST NOT be recoverable from stored data, application logs or admin screens. Responses to a wrong secret, an unknown export, an expired export and a deleted export MUST be identical. Attempts MUST be rate-limited. Bundle responses MUST be marked as not cacheable and not indexable.
- **FR-010**: A user MUST have at most one active export; creating a new one MUST invalidate the previous bundle and link immediately.
- **FR-011**: *Delete export* MUST remove the bundle file and disable the link immediately. Exports MUST be deleted automatically 7 days after creation. Exports MUST also stop working when the account is deleted or locked. *(PRD FR-3, FR-4)*
- **FR-012**: The export page MUST show the user when and how many times the active bundle has been downloaded.

#### Import — common to all four ways in

- **FR-013**: All four ways in MUST apply bundles through one shared import process. The way in determines only the target account — the signed-in user (import into my account, Cal.com), one new account (sign-up), or one new account per bundle (admin import) — and which of the rules below marked per way in apply. The target MUST never be taken from the bundle's contents. *(PRD FR-5)*
- **FR-014**: A bundle MUST be accepted either as an upload or by pulling it from a bundle link, up to an admin-configurable maximum size (default 200 MB). *(PRD FR-6)*
- **FR-015**: Every bundle MUST be treated as untrusted. Before anything is applied the system MUST verify that it is a well-formed bundle of a supported format version, MUST reject archives with unexpected entries, entries that are not plain files at the top level, or expanded content beyond defined limits, and MUST validate each file against the bundle format. An invalid file fails the import of that section with a clear message; it never causes partial, unvalidated data to be applied.
- **FR-016**: A bundle MAY omit any file except the manifest, and any items within a file; the importer MUST import what is present. *(PRD §7)*
- **FR-017**: Every imported item MUST pass the same validation, limits and sanitisation that apply when a user creates the equivalent item by hand. Apart from preserved booking `uid`s, booking history and carried-over app connections, an import MUST NOT be able to produce anything on the target account that its owner could not have created through the product themselves.
- **FR-018**: Identifiers inside a bundle MUST be used only to relate items within that bundle. Every relation written during import (event type ↔ schedule, booking ↔ event type, booking reference ↔ app connection, selected or destination calendar ↔ app connection, per-app event-type settings ↔ app connection, webhook ↔ event type) MUST resolve to a record owned by the target account that this or an earlier import created or matched; otherwise the relation is dropped and reported. Ownership, team, organisation and other-user references in a bundle MUST be ignored.
- **FR-019**: Before applying, the user MUST be shown a preview listing, per section, what will be created, updated, renamed or skipped, with the reason for each conflict or skip, and MUST confirm. Nothing is changed before confirmation.
- **FR-020**: The import MUST run in the background in this order: profile; schedules, event types and apps; bookings; images; webhooks. Each step MUST either apply fully or not at all, and MUST record its outcome in the import report.
- **FR-021**: The system MUST remember, for each imported item, the source account and source item it came from, so later imports from the same source update that item instead of duplicating it.
- **FR-022**: Only one import MAY run for a given target account at a time.
- **FR-023**: The account owner MUST be notified by email when an import has been applied to their account.

#### Import — profile

- **FR-024**: The profile step MUST apply the bundle's personal, presentation and scheduling settings (such as name, bio, time zone, locale, week start, time format, theme and brand colours, booking-page settings, default schedule) to the target account, so the account looks as it did before. *(PRD FR-7)*
- **FR-025**: The profile step MUST NEVER take the following from a bundle, in any way in, except as stated in FR-053: role, locked state, email-confirmed state, sign-in method or identity provider, password or two-factor state, organisation or team membership, entitlement, billing or trial attributes, feature flags, moderation state, creation and activity dates, or internal identifiers. Values present for these are ignored and reported as skipped.
- **FR-026**: On *Import into my account* and *Import from Cal.com*, the account's existing email MUST be kept. The username changes to the bundle's only if it is available and allowed under the normal username-change rules; otherwise the existing username is kept and the report says so.

#### Import — schedules, event types, apps

- **FR-027**: Schedules MUST be imported with their availability rules, date overrides, travel schedules and out-of-office entries. Out-of-office redirects to another user MUST be dropped (the entry is kept without a redirect).
- **FR-028**: Event types MUST be imported as personal event types of the target account. An event type previously imported from the same source MUST be updated in place. One whose slug is already used by an event type on the account that did not come from that source MUST be created under the next free `-2`, `-3`… suffix, leaving the existing event type unchanged; the preview and report MUST show the rename. *(PRD FR-8, §5.2)*
- **FR-029**: App connections MUST be re-created on the target account only, with their selected calendars and destination calendar, and stored with the same protection as connections made by hand. Only apps that are available and enabled on the importing instance are imported, and each connection MUST satisfy the checks that apply when that app is connected by hand. A connection that cannot be carried over or does not work MUST be listed in the report as needing reconnection. *(PRD FR-10)*
- **FR-030**: Importing the same app connection again MUST update the existing one, not add a duplicate.
- **FR-031**: App connection secrets MUST NOT appear in previews, reports, logs, notifications or admin screens.

#### Import — bookings

- **FR-032**: A booking whose `uid` does not exist on the instance MUST be created with that `uid`, hosted by the target account, with its status, times, attendees, answers and calendar references from the bundle. *(PRD FR-9)*
- **FR-033**: A booking whose `uid` already exists MUST be updated to match the bundle only if it is already hosted by the target account. If it is hosted by anyone else it MUST NOT be read, changed or reassigned; it is reported as skipped with a conflict, without revealing anything about the existing booking.
- **FR-034**: An existing booking of the target account that has been changed on this instance more recently than the bundle was exported MUST be left as it is and reported as skipped.
- **FR-035**: Attendee-facing identifiers needed for existing links to keep working (booking `uid`, seat references on seated bookings, recurring-series and reschedule linkage) MUST be preserved, subject to the same ownership rule as FR-033.
- **FR-036**: Importing bookings MUST NOT send emails, SMS or webhooks, MUST NOT schedule reminders for the import itself, MUST NOT create, change or delete events in connected calendars, and MUST NOT create payments, charges or refunds. Existing calendar events are re-linked through the references in the bundle. *(PRD FR-12)*
- **FR-037**: After a move to the same domain, every booking, reschedule and cancel link issued before the move for an imported booking MUST open that booking. *(PRD G3)*

#### Import — images, webhooks

- **FR-038**: The profile photo, booking-page banner and event-type images MUST be re-hosted: fetched from the address in the bundle under the outbound rules (FR-044–FR-046), accepted only if they are valid images of the permitted types and within the normal image size limit, and stored in this instance's image storage. After import, no image field on the account points at another instance; a failed image leaves the field empty and is reported. *(PRD FR-11)*
- **FR-039**: Webhook subscriptions MUST be imported with address, triggers and payload template, always disabled, subject to the same address checks as a webhook created by hand. Re-running an import MUST NOT duplicate them and MUST NOT disable one the user has since enabled.

#### Import report and re-runs

- **FR-040**: Every import MUST produce a report with, per step, created / updated / skipped counts and warnings, visible to the user who started it, to the target account's owner, and to instance admins. *(PRD §8.6)*
- **FR-041**: When a bundle-link download or a Cal.com request fails, the report MUST show the response status and at most the first 1 KB of the response, displayed strictly as plain text. The excerpt MUST be omitted for image downloads, for requests that were refused by the outbound rules, and for sign-up imports before the account exists (a generic reason is shown instead). Secrets (bundle-link secret, API key) MUST be removed from anything shown.
- **FR-042**: An import MUST be re-runnable from its report page by the user who started it (for a sign-up import, by the account it created) and by instance admins, for as long as its bundle is retained. A re-run always applies the retained bundle to the original target account under the original way in's rules; it MUST NOT grant anything the original import did not. *(PRD FR-13)*
- **FR-043**: Bundles received for import (uploaded, pulled, or converted from Cal.com) MUST be retained for 30 days for re-runs, protected at least as well as stored app connections, inaccessible to anyone except through the re-run action, and deleted afterwards. The secret part of a pasted bundle link MUST NOT be retained in readable form or displayed; lists and reports show only the source host.

#### Outbound requests made by an import

- **FR-044**: Every outbound request of an import — bundle links, images, Cal.com — MUST obey one set of rules: web addresses only; destinations that are loopback, link-local, cloud-metadata or otherwise internal or private are refused unless the destination host is on the admin-managed list of trusted source instances; cloud-metadata and loopback destinations are refused always. The check MUST apply to the address actually connected to, not just the name typed.
- **FR-045**: Up to 5 redirects MUST be followed, each hop checked against FR-044 independently. Credentials (bundle-link secret, Cal.com API key) MUST NOT be forwarded to a different host on redirect.
- **FR-046**: Each request MUST time out after 60 seconds and stop at the size limit that applies (bundle limit for bundles, image limit for images).
- **FR-047**: Instance admins MUST be able to maintain the list of trusted source instances. Being on the list has exactly two effects: its host may be reached on a private network address (FR-044), and bundles pulled directly from its bundle-link address count as coming from an account with a confirmed email (FR-049).

#### Sign up by import

- **FR-048**: Sign-up by import MUST be available only when normal sign-up is open, and MUST apply every restriction of normal sign-up (password rules, username rules, blocked addresses, abuse and rate limits). It MUST always create a regular, unlocked user.
- **FR-049**: The new account is usable immediately, without a confirmation email, only when the bundle was pulled by this instance directly from the bundle-link address of a trusted source instance, the final response came from that instance, and the bundle's profile records a confirmed email. In every other case (uploaded bundle, untrusted source) the instance's normal email confirmation MUST be completed before the account can be used, and the import is applied after confirmation.
- **FR-050**: If the bundle's email already has an account, no account is created or changed and the response matches normal sign-up's handling of an email already in use, pointing the person to sign in and use *Import into my account*.
- **FR-051**: Bundles uploaded during sign-up MUST be subject to stricter anonymous limits (rate and concurrent uploads per origin) and MUST be discarded if no account results.

#### Admin import

- **FR-052**: Only instance admins MUST be able to use admin import, in a non-impersonated session. It accepts one or more bundles (uploads or links) and creates one new account per bundle; it MUST NOT modify an existing account. A bundle whose email is already in use is skipped and reported.
- **FR-053**: The admin preview MUST show the email, username and name of every account to be created. An account is created as an instance admin or as locked — as it was on the old instance — only when the admin explicitly approves that for that specific account in the preview; without approval it is created as a regular, unlocked user. This is the only exception to FR-025.
- **FR-054**: Each account created by admin import MUST receive the existing "Set your password" email and MUST have no usable password until it is set. Account creation by admin import, including approved elevated roles, MUST be recorded with the admin's identity.
- **FR-055**: Each bundle in a batch MUST succeed or fail on its own, with its own report.

#### Import from Cal.com

- **FR-056**: A signed-in user MUST be able to import from Cal.com by entering an API key; the Cal.com address defaults to the public Cal.com service and can be changed for self-hosted Cal.com, subject to FR-044.
- **FR-057**: The system MUST read the user's profile, schedules, event types and bookings from Cal.com, convert them into a bundle, and continue with preview, confirmation and report exactly as for any other bundle, under the rules of *Import into my account*.
- **FR-058**: The API key MUST be used only while that import reads from Cal.com, MUST be sent only to the Cal.com address entered, and MUST NOT be stored, logged, shown in reports or retained for re-runs. A re-run re-applies the retained converted bundle; fetching fresh data needs a new import and the key again. *(PRD FR-14)*
- **FR-059**: A Cal.com import MUST NOT import app connections, and its report MUST list the apps the user needs to reconnect.

#### Administration, rollout and measurement

- **FR-060**: The whole feature MUST be controlled by an instance-level switch (`account-move`), off by default during the beta and on by default from v6.5. When off, no entry point is available, including bundle links and sign-up by import.
- **FR-061**: Instance admins MUST have an *Account moves* view listing all imports on the instance with way in, source (host or "upload"), status and report, and a re-run action (FR-042).
- **FR-062**: Every import-related and export-related action MUST be authorised on the server for each request against the rules in this specification, regardless of what the screens offer.
- **FR-063**: The system MUST record: exports created and downloaded, imports by way in, import duration with per-step timings, and re-runs. These records MUST NOT contain bundle contents, link secrets, API keys or app connection secrets.

### Key Entities *(include if feature involves data)*

- **Move bundle (`.calmove`)**: A single archive describing one account. Contains a manifest (format version `1`, source instance address, export time, exporting user's identifier on the source, item counts per file) and six data files: profile, schedules, event types, apps, bookings, webhooks. All identifiers inside are the source instance's.
- **Profile (in bundle)**: The defined set of the user's personal, presentation and scheduling settings, plus informational account facts (email, email-confirmed state, role, locked state) that are honoured only as described in FR-049 and FR-053. Image fields are absolute addresses on the source instance.
- **Schedules (in bundle)**: The user's schedules with availability rules, date overrides, travel schedules and out-of-office entries.
- **Event types (in bundle)**: The user's personal event types with locations, booking fields, limits, per-app settings and image addresses.
- **Apps (in bundle)**: The user's own installed apps, each with the connection that makes it work, its selected calendars and the destination calendar. The most sensitive part of a bundle.
- **Bookings (in bundle)**: Bookings the user hosts, up to 24 months back (upcoming, unconfirmed, recurring, past, cancelled), each with `uid`, attendees, booking-field answers and calendar references.
- **Webhooks (in bundle)**: The user's webhook subscriptions: address, triggers, payload template.
- **Account export**: One user's request for a bundle on the source instance: owner, state (pending, ready, failed, deleted), size, creation and expiry time (creation + 7 days), the link secret (not readable back), and download count.
- **Account import**: One application of a bundle on the target instance: target account, who started it (none for sign-up), way in (settings, sign-up, admin, Cal.com), source (host of the link, Cal.com address, or upload), state, the retained bundle (30 days), and the report.
- **Import report**: Per-step outcome of an import: created / updated / skipped counts, warnings, conflicts, apps to reconnect, failed downloads.
- **Import provenance**: The remembered link between an item on the target account and the source account and item it was imported from; what makes repeat imports update instead of duplicate.
- **Trusted source instance**: An admin-approved host of another instance, from which bundles may be pulled over a private network and are accepted as evidence of a confirmed email.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can move a typical account (up to 50 event types and 24 months of bookings) from export to finished import in under 10 minutes, without involving the instance admin when the old instance is publicly reachable. Most exports are ready in under 1 minute.
- **SC-002**: Fewer than 10% of moved users between instances that share the same app configuration reconnect an app within 14 days of their move.
- **SC-003**: After a move to the same domain, 100% of booking, reschedule and cancel links issued before the move for imported bookings open the right booking; "booking not found" views from moved users' attendees in the 30 days after a move are 0.
- **SC-004**: Importing the same bundle twice, or a newer bundle from the same source, produces zero duplicate event types, schedules, app connections, bookings or webhooks.
- **SC-005**: 100% of exported bundles contain only the exporting user's data, verified by review against accounts that share bookings and teams with other users.
- **SC-006**: An admin can onboard 31 accounts from bundles in one batch, and each account's event types, schedules and booking-page appearance match the source.
- **SC-007**: No import, however its bundle is crafted, results in: a privilege, verified status or sign-in change that the acting person was not entitled to grant; any change to another account's bookings or data; or a request to an internal destination the admin has not approved. Verified by a dedicated abuse test suite covering each of these with 0 successes.
- **SC-008**: Imports generate 0 emails, SMS or webhook deliveries to attendees and 0 new calendar events.
- **SC-009**: Onboarding tickets about delayed confirmation emails from movers who sign up from a trusted source instance drop to 0.
- **SC-010**: At least 80% of failed pull imports are understood by the user from the report alone (no support ticket raised).

## Assumptions

Decisions taken where the PRD was silent, internally inconsistent, or where following its wording literally would be unsafe. Nobody was available to confirm them; items marked **Deviation** change something the PRD states and should be reviewed by the PRD's author and engineering lead before planning.

**Security-driven decisions**

- **Deviation — profile is a defined set, not the raw user record (PRD §7, FR-7).** The PRD exports the stored user record minus three secret fields and applies "everything else" on import. A bundle is editable by whoever holds it, so applying it wholesale would let any user make themselves an instance admin, unlock a locked account, mark an email as confirmed, or change their sign-in method; and exporting "whatever is stored" would silently leak any sensitive attribute added later. The spec uses a defined set of settings on both sides (FR-006, FR-024, FR-025). Cost: a new profile setting moves only once it is added to the set.
- **Deviation — sign-up by import skips email confirmation only for trusted sources (PRD §5.3).** A bundle's "email confirmed" flag proves nothing when the bundle is uploaded or comes from an arbitrary server: anyone could register someone else's address as confirmed. Confirmation is skipped only when this instance itself pulled the bundle from a source instance the admin approved (FR-049). The PRD's benefit is kept for server moves and mergers, where the admin knows the old instance; uploaded bundles go through normal confirmation.
- **Deviation — role and locked state carry over only in admin import and only with per-account approval (PRD §5.4).** Northfield's ask is met, but an admin loading 31 files does not silently mint admins from files those users could have edited (FR-053). Sign-up and self-service import never carry them over.
- **Deviation — existing bookings are updated only when already hosted by the target account (PRD FR-9, §8.4).** Booking `uid`s are known to every attendee. "Update to match the bundle … and owner" would let anyone take over or rewrite any booking on the instance by listing its `uid` in a bundle (FR-033).
- **Deviation — private-network pulls need admin approval of the source host (PRD §8.3).** The existing URL check used for webhooks allows any private address on self-hosted instances and does not re-check redirects. Combined with showing response excerpts in the report, that would let any user — or an anonymous visitor through sign-up by import — read from internal services. Private destinations are therefore allowed only for hosts on the trusted-source list (FR-044, FR-047); cloud-metadata and loopback never. Kessler & Voigt's case works after their admin adds the old VM's host once. This slightly qualifies G1 ("without help from the instance admin") for old instances that are only privately reachable.
- **Deviation — response excerpts are narrowed (PRD §8.6).** Shown as plain text only, for bundle-link and Cal.com failures, not for images (whose addresses come from the bundle) and not to anonymous sign-up visitors (FR-041).
- **Deviation — bundle-link secrets are not stored "as entered" or shown to admins (PRD §9, §10).** A pasted link would otherwise sit readable for 30 days and give anyone who can read it the user's app connections. Re-runs use the retained bundle instead; admin lists show the source host (FR-043, FR-061).
- **Deviation — bookings in a bundle are those the user hosts (PRD §7 vs G5).** "Every booking shown in your Bookings list" includes bookings where the user is only an attendee or that they see through a team role; G5 forbids exporting those. G5 wins (FR-005).
- **Bundle link stays a session-less, reusable 7-day link**, as the PRD requires, hardened by FR-002, FR-003, FR-007, FR-009–FR-012. The residual risk — whoever obtains the link within 7 days obtains the user's app connections and attendee data — is accepted as a product decision of the PRD and should be confirmed by security review. Additional protection of the apps section with a separate passphrase was considered and left out to keep the paste-a-link flow; the user can instead export without app connections.
- **Bundles carry app connections in a form the new instance can use**, which is an intentional, narrowly scoped exception to the project rule that connection secrets never leave the server: only the owner's own connections, only inside their own bundle, never in any other response, preview, report or log.
- **Identity re-confirmation before export, no export or import under impersonation, notification emails, and audit records for admin actions** are added as standard safeguards for a feature that moves credentials and creates accounts.

**Product decisions**

- **Slug conflict (PRD §5.2 says renamed `…-2`, FR-8 says updated in place).** Reconciled: items previously imported from the same source are updated in place; an unrelated existing event type with the same slug is kept and the import is renamed (FR-028). This needs provenance tracking (FR-021).
- **Re-run does not overwrite newer local changes** to bookings (FR-034), so re-applying an older bundle cannot undo a cancellation or reschedule made on the new instance.
- **Scope is the personal account.** Team, managed and organisation event types, their bookings, team memberships and team-owned app connections are not moved in v1.
- **App connections keep working only when the new instance has the same app configuration** (the same app registrations) as the old one, as in a server move. Otherwise the report asks the user to reconnect; SC-002 is measured on moves where the configuration matches.
- **Same-domain condition for links.** FR-037 applies when the new instance serves the old domain and the mover's username is unchanged; for a domain change, old links cannot be made to work (PRD open question 3, a "moved" banner, is out of scope).
- **Open questions in the PRD**: event-type translations are not in v1 bundles (the bundle file list is closed by FR-2); webhooks are always imported disabled; Calendly import and the "moved" banner are out of scope.
- **Out of scope, per PRD non-goals**: ongoing sync between instances; webhook delivery history, API keys and OAuth clients; importing from Calendly, SavvyCal or Google appointment schedules; public API endpoints for export or import.
- **Reminders and notifications for imported upcoming bookings**: the import itself triggers nothing; later changes made on the new instance (reschedule, cancel) notify as usual.
- **Payments**: a booking's paid state is carried as history; no payment records are moved.
- **Image size and types** follow the instance's existing limits for uploaded profile images, not the 200 MB bundle limit.
- **Admin import with an existing email** skips that bundle; merging into existing accounts is done by the user through *Import into my account*.
- **Nothing changes on the old instance** after a move, other than exports expiring; the mover deletes their old account when they choose.
- **Dependencies**: existing background-task processing, email delivery, password-reset ("Set your password") email, instance feature switches, image storage, protected storage of app connections, and an instance file store that is not publicly reachable for exports and retained bundles.
