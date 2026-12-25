# Feature Specification: Account Move

**Feature Branch**: `001-account-move` (no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Account Move — bring your Cal.diy (or Cal.com) account with you" (product requirements document, approved for build, last updated 2026-12-08)

Moving an account between Cal.diy instances, or from Cal.com, is today a manual rebuild. Account Move packs one person's account into a single **move bundle** and unpacks it on another instance, so event types, working hours, connected apps and bookings arrive intact, and attendees' existing reschedule and cancel links keep working.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account as a move bundle (Priority: P1)

A signed-in user creates an export of their own account. When it is ready, they can download a single bundle file and copy a bundle link that another instance can use to fetch the same bundle.

**Why this priority**: Every way in needs a bundle. Nothing can be moved until a bundle exists.

**Independent Test**: Sign in as a user who has event types, availability, a connected calendar and bookings. Create an export, wait for it to be ready, download the bundle, and open the bundle link in a browser with no session. Confirm the bundle contains only that user's data.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they choose to create an export, **Then** the export is built in the background, they receive an email when it is ready, and the page offers "Download bundle" and "Copy bundle link".
2. **Given** a ready export, **When** its bundle link is opened without signing in, **Then** the bundle downloads.
3. **Given** a user with an existing export, **When** they create a new export, **Then** the previous export and its link stop working.
4. **Given** an export that is more than 7 days old, **When** anyone opens its link, **Then** the link no longer returns the bundle and the file is removed.
5. **Given** a ready export, **When** the user deletes it, **Then** the file and the link are removed immediately.
6. **Given** a bundle link with a wrong or missing token, **When** it is opened, **Then** the response is the same as for an export that does not exist, so the link does not reveal whether an export exists.

---

### User Story 2 - Import my account into another instance (Priority: P1)

A signed-in user on a new instance imports their account from a bundle they uploaded or from a bundle link they pasted. They see a preview of what will change, confirm, and get an import report. They can run the same import again at any time without creating duplicates.

**Why this priority**: This is the core outcome of the feature: the user's account works on the new instance without a manual rebuild.

**Independent Test**: On a fresh instance, sign in as a new user and import a bundle from an existing account. Compare event types, working hours, apps and bookings with the source account. Run the import a second time and confirm nothing is duplicated.

**Acceptance Scenarios**:

1. **Given** a bundle link pasted into the import page, **When** the user starts the import, **Then** the instance downloads the bundle itself, and the user does not have to download and re-upload it.
2. **Given** a fetched bundle, **When** the user opens the preview, **Then** it lists what will be created or updated (event types, schedules, bookings, apps) and each conflict, such as an event-type slug already in use.
3. **Given** a confirmed import, **When** it finishes, **Then** the user's event types, schedules, bookings, connected apps, images and webhook subscriptions are on the account, and an import report shows created, updated and skipped counts with warnings per step.
4. **Given** an import into an existing account, **When** the user's email is compared, **Then** the existing email is kept, and every other profile setting follows the bundle.
5. **Given** a bundle that was already imported, **When** the same bundle is imported again, **Then** no event type or booking is duplicated, and records changed in the newer bundle are updated to match it.
6. **Given** an import that stopped partway, **When** the user re-runs it from the report page, **Then** the import completes the remaining steps without repeating completed ones in a way that creates duplicates.
7. **Given** a completed import, **When** the user connects nothing new, **Then** their connected calendars, conferencing and payment apps keep working without reconnecting.

---

### User Story 3 - Attendees' links keep working after a move (Priority: P1)

After a move to an instance serving the same domain, every reschedule, cancel and booking link that was sent before the move opens the same booking on the new instance.

**Why this priority**: Patients and clients act on links in old emails. Broken links are the most visible failure of a move.

**Independent Test**: Create a booking on a source instance, record its reschedule and cancel links, move the account to an instance serving the same domain, and open the recorded links on the new instance.

**Acceptance Scenarios**:

1. **Given** a booking with links sent before the move, **When** the account is imported to an instance serving the same domain, **Then** each recorded link opens the same booking with the same status and times.
2. **Given** an import that brings in bookings, **When** it runs, **Then** no confirmation, reminder, SMS or webhook is sent to attendees, and no new calendar event is created.
3. **Given** a booking already in a connected calendar, **When** it is imported, **Then** it is linked to the existing calendar event, not duplicated.

---

### User Story 4 - Create an account by importing (Priority: P2)

Someone who has no account on the instance creates one straight from a bundle on the sign-up page, then lands on their Bookings page with everything in place.

**Why this priority**: It removes the separate "create account, then import" step for people moving in from another instance, but a signed-in import already covers the core need.

**Independent Test**: On a fresh instance, open the sign-up page, choose the bundle option, supply a bundle link, choose a password, and check that the account exists with the bundle's data and no confirmation email is required.

**Acceptance Scenarios**:

1. **Given** the sign-up page, **When** the person chooses "bring your account" and supplies a bundle, **Then** they can choose a password and the account is created from the bundle's profile: name, email, username, time zone, locale and booking-page settings.
2. **Given** a bundle fetched from a bundle link, **When** the account is created, **Then** no confirmation email is sent, and the account is ready immediately.
3. **Given** an uploaded bundle file, **When** the account is created, **Then** a normal email confirmation is required before the account is fully active.
4. **Given** the account is created, **When** the rest of the bundle is imported, **Then** the person lands on their Bookings page.
5. **Given** an account with the bundle's email already exists on this instance, **When** the person tries to sign up by import, **Then** they are asked to sign in and use the regular import instead, and nothing is changed.
6. **Given** the bundle's username is already taken on this instance, **When** the person is creating the account, **Then** they are asked to pick another username before the account is created.

---

### User Story 5 - Onboard a group of people from bundles (Priority: P2)

An instance admin creates accounts for a whole group from several bundles in one step. Each account looks as it did on the old instance, including whether that person was an instance admin there and whether the account was locked. Each new user receives a "Set your password" email.

**Why this priority**: Required for the merge-two-instances case (31 advisors), but only for admins and only after the single-account flows work.

**Independent Test**: As an instance admin, upload three bundles at once, one of them an admin account and one locked. Confirm three accounts exist with matching profiles, admin and locked status, data, and that each received a password email.

**Acceptance Scenarios**:

1. **Given** an instance admin on the user administration page, **When** they upload several bundles or paste several bundle links, **Then** one account is created per bundle, with its data imported.
2. **Given** a bundle from an account that was an instance admin on its old instance, **When** it is imported this way, **Then** the new account is an instance admin.
3. **Given** a bundle from a locked account, **When** it is imported this way, **Then** the new account is locked.
4. **Given** the accounts are created, **When** the import completes, **Then** each new user receives a password-setup email.
5. **Given** a bundle whose username or email already exists on this instance, **When** the admin import runs, **Then** that bundle is skipped and reported, and the other bundles still import.

---

### User Story 6 - Import from Cal.com (Priority: P3)

A user enters a Cal.com API key, and the instance reads their Cal.com profile, schedules, event types and bookings, then carries on as a regular import. Connected apps are not available from Cal.com, so the user is told which apps to reconnect.

**Why this priority**: Answers the most common migration question in the community, but depends on the bundle and import flows and can be delivered after them.

**Independent Test**: With a Cal.com test account that has schedules, event types and bookings, enter its API key, run the import, and compare the result with the Cal.com account. Confirm the key is not stored afterwards.

**Acceptance Scenarios**:

1. **Given** the import page, **When** the user chooses "From Cal.com" and enters an API key, **Then** the Cal.com URL defaults to the hosted Cal.com API address and can be changed for a self-hosted Cal.com.
2. **Given** a valid key, **When** the import runs, **Then** profile, schedules, event types and bookings are read and the import then follows the same preview and confirm steps as User Story 2.
3. **Given** a Cal.com import, **When** it completes, **Then** the report lists every app that must be reconnected.
4. **Given** the import has finished or failed, **When** the stored data is checked, **Then** the API key does not appear anywhere on the instance.
5. **Given** an invalid or revoked key, **When** the import starts, **Then** it fails at once with a clear message, and nothing is created.

---

### Edge Cases

- **Bundle link returns a web page instead of a bundle** (a single sign-on login page or a proxy error page): the import fails and the report shows the HTTP status and the first 1 KB of the response body, so the user can see the cause without contacting support.
- **Bundle link cannot be reached** (old instance switched off, timeout after 60 seconds, too many redirects): the import fails with the reason. It can be re-run later while the link is still valid.
- **Bundle exceeds 200 MB**: the upload or fetch is refused before any data is created.
- **Bundle format version unknown**: the import is refused with a clear message.
- **Bundle is missing some files or items** (the user removed test event types or bookings before importing): the import accepts any subset. A booking whose event type is not in the bundle or on the account is still imported, without an event-type link, and the report warns about it.
- **A booking's identifier already belongs to a different account on this instance**: that booking is never overwritten. It is skipped and reported.
- **Event-type slug already in use by an unrelated event type on the account**: the imported event type is renamed with a `-2` suffix (or the next free number) and the rename is shown in the preview.
- **An image URL in the bundle cannot be downloaded**: the import continues, the image is left empty, and the report carries a warning. Images never keep pointing at the old instance.
- **Re-run after the source export has expired**: a pasted bundle link that no longer works cannot be re-run. An uploaded bundle is kept for 30 days and can still be re-run.
- **Two imports for the same account at the same time**: only one runs; the second is refused with a message saying an import is already in progress.
- **Replacing an export while the user is on another device**: the old bundle link stops working when the new export is created, and the page shows the new link.
- **Sign-up import with an email that already belongs to an account**: nothing is created or changed; the person is asked to sign in.
- **Uploaded bundle claims a confirmed email**: the uploaded file is not trusted for skipping email confirmation (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Export**

- **FR-001**: Every signed-in user MUST be able to create an export of their own account, and only their own account.
- **FR-002**: An export MUST contain only the exporting user's profile, schedules, event types, connected apps, the bookings they host or are shown in their Bookings list (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back), and their webhook subscriptions. It MUST NOT contain other users' bookings, event types, booking answers or attendee data beyond what is attached to the exporter's own bookings.
- **FR-003**: An export MUST NOT contain the account password, two-factor secret or backup codes.
- **FR-004**: The profile section MUST carry the account's stored settings as they are, so settings added later move without changes to the export logic.
- **FR-005**: The exporter MUST receive an email when an export is ready. The page MUST show "Download bundle" and "Copy bundle link".
- **FR-006**: A bundle link MUST have the form `https://<instance>/api/account-move/bundle/{exportId}?t={token}`, open without a session, remain valid for 7 days, and allow any number of downloads within that time.
- **FR-007**: A user MUST have at most one active export. Creating a new export MUST invalidate the previous export's link.
- **FR-008**: Exports MUST be deleted automatically 7 days after creation. "Delete export" MUST remove the file and its link immediately.
- **FR-009**: A link with a wrong or missing token MUST get the same response as a non-existent export.

**Bundle format**

- **FR-010**: A bundle MUST be a single archive containing these items: a manifest (format version, source instance address, export time, exporting user's identifier, and a count per item), the profile, schedules (availability rules, date overrides, travel schedules and out-of-office entries), event types (locations, booking fields, limits, per-app settings, images, and event-type translations), connected apps, bookings (with attendees, booking-field answers, references and identifier), and webhook subscriptions.
- **FR-011**: Every item in the bundle MUST keep the identifiers it had on the source instance, so references between items can be resolved on import.
- **FR-012**: The importer MUST accept any subset of the items in a bundle.
- **FR-013**: The importer MUST refuse a bundle with an unknown format version.

**Import: common rules, all four ways in**

- **FR-014**: All four ways in (import into my account, sign-up by import, admin import, Cal.com import) MUST use one import process. The way in only decides which account or accounts the bundle is applied to.
- **FR-015**: A bundle MUST be accepted by upload (up to 200 MB, configurable by the instance) or by pasting a bundle link, in which case the instance downloads it.
- **FR-016**: The preview MUST list what will be created or updated, per item type, and each conflict, before anything changes.
- **FR-017**: Event types MUST be matched by slug against event types that came from the same source account. A matching event type is updated in place. A new slug is created. A slug already used by an unrelated event type is renamed with a `-2` suffix (or the next free number).
- **FR-018**: Bookings MUST keep their identifier. A booking whose identifier already exists on this account is updated to match the bundle (status, times, attendees, answers and owner). A booking with a new identifier is created with that identifier. A booking whose identifier belongs to a different account MUST NOT be changed; it is skipped and reported.
- **FR-019**: Apps MUST be re-created on the target account with their connection, selected calendars and destination calendar, so they keep working without reconnecting.
- **FR-020**: Connection credentials from the bundle MUST be stored on the target instance under that instance's own protection. They MUST NEVER be shown in the preview, report, logs or any API response.
- **FR-021**: Images (profile photo, booking-page banner, event-type images) MUST be downloaded from the bundle's URLs and stored on the target instance. A failed image MUST NOT fail the import; it is left empty and reported as a warning.
- **FR-022**: Imported bookings MUST NOT send emails, SMS or webhook calls to attendees or hosts, and MUST NOT create new calendar events. Existing calendar events MUST be linked through their stored references.
- **FR-023**: Webhook subscriptions MUST be created disabled, in every way in.
- **FR-024**: Each import step MUST record its outcome (created, updated, skipped, warnings) in an import report. The report MUST show, for each failed download, the HTTP status and the first 1 KB of the response body.
- **FR-025**: Re-running an import MUST be possible from the report page at any time while its source is still available, and MUST NOT create duplicates (see FR-017 and FR-018).
- **FR-026**: Only one import MAY run for a target account at a time.

**Import into my account**

- **FR-027**: The signed-in user MUST be able to import into their own account from the import page, by upload or by pasted link.
- **FR-028**: On this path, the account's existing email MUST be kept. All other profile settings MUST follow the bundle.
- **FR-029**: On this path, the account's instance-admin status and locked status MUST NOT change from the bundle.

**Sign up by import**

- **FR-030**: The sign-up page MUST offer "Moving from another Cal.diy or Cal.com? Bring your account." below the form, with an upload and a bundle link option.
- **FR-031**: The account MUST be created from the bundle's profile: name, email, username, time zone, locale and booking-page settings. The person chooses a password.
- **FR-032**: A sign-up account created from a bundle fetched through a bundle link MUST be active immediately, without a confirmation email. A sign-up account created from an uploaded bundle MUST require normal email confirmation.
- **FR-033**: A sign-up account MUST NOT take instance-admin or locked status from the bundle.
- **FR-034**: If the bundle's email already has an account, nothing MUST be created or changed, and the person MUST be asked to sign in and use the regular import.
- **FR-035**: If the bundle's username is taken on this instance, the person MUST be asked to choose another before the account is created.

**Admin import**

- **FR-036**: Only instance admins MUST be able to run an admin import, from the user administration page.
- **FR-037**: An admin import MUST create one account per bundle from its profile, including instance-admin status and locked status as they were on the source instance.
- **FR-038**: An admin import MUST send each new user a password-setup email using the existing password-reset message.
- **FR-039**: If one bundle in an admin import fails or is skipped (duplicate email or username), the other bundles MUST still import, and the failure MUST be shown in the report.

**Cal.com import**

- **FR-040**: The Cal.com import MUST take an API key and a Cal.com API address. The address defaults to the hosted Cal.com API and can be changed.
- **FR-041**: The Cal.com API key MUST be used only for the duration of the import and MUST NOT be stored.
- **FR-042**: The Cal.com import MUST create a bundle from the Cal.com account and then follow the same preview and confirm steps as the other imports.
- **FR-043**: The report of a Cal.com import MUST list every app the user must reconnect, because apps cannot be read through the Cal.com API.

**Fetching from other instances**

- **FR-044**: Every outbound request during an import (bundle link, images, Cal.com calls) MUST pass the same address check that webhooks use on the instance. On a self-hosted instance, plain `http://` links and private-network addresses are allowed, because a move often runs the old and new instance side by side. On a hosted instance, only `https://` links to public addresses are allowed, as for webhooks.
- **FR-045**: Cloud metadata addresses MUST be refused on every instance.
- **FR-046**: Each request MUST time out after 60 seconds and follow at most 5 redirects.

**Administration and permissions**

- **FR-047**: Instance admins MUST see a list of all imports on the instance, showing the way in, the source (bundle link or upload), status and report, with a "Re-run" action.
- **FR-048**: A user MUST be able to re-run their own imports. Instance admins MAY re-run any import.
- **FR-049**: Uploaded bundles and source links MUST be kept for 30 days so that imports can be re-run. A pasted bundle link is stored as entered.
- **FR-050**: The feature MUST be controlled by an instance feature flag named `account-move`. It is off by default for the beta and on by default from the v6.5 release.

**Out of scope (this feature)**

- Ongoing two-way sync between instances.
- Moving webhook delivery history, API keys or OAuth clients.
- Importing from Calendly, SavvyCal or Google appointment schedules.
- Export or import through the public API. The feature is web-app only.
- A "moved" banner on the old instance's booking pages.

### Key Entities

- **Account Export**: One export of one user's account. Has an identifier, a secret token, a status (pending, ready, failed, deleted), a size, a creation time and an expiry time 7 days after creation. A user has at most one active export.
- **Move Bundle**: The archive file produced by an export, with the manifest and the item groups listed in FR-010. Items keep their source identifiers.
- **Bundle Link**: The address that gives access to one export's bundle for 7 days. Contains the export identifier and the token.
- **Account Import**: One run of the import process. Records the way in (settings, sign-up, admin, Cal.com), the target account, who started it, the source (bundle link, Cal.com address or uploaded file), its status and its report. Kept for re-runs.
- **Import Report**: Per step, the counts of created, updated and skipped items, the warnings, and for failed downloads the HTTP status and the start of the response body.
- **Connected App**: An app installed on an account with its connection, selected calendars and destination calendar. Connection credentials are secrets.
- **Event Type, Schedule, Booking, Attendee, Webhook Subscription**: Existing entities on the account, carried by the bundle. Bookings keep their identifiers so existing links continue to resolve.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with a typical account (up to 50 event types and 24 months of bookings) can complete export and import in under 10 minutes, excluding the time spent waiting for the export to finish, without help from an instance admin.
- **SC-002**: After a move to an instance serving the same domain, 100% of reschedule and cancel links sent before the move open the same booking, checked against every booking in a moved test account.
- **SC-003**: Running the same import twice produces zero duplicate event types and zero duplicate bookings.
- **SC-004**: After a move, fewer than 10% of moved users reconnect a calendar, conferencing or payment app within 14 days.
- **SC-005**: An attendee receives zero confirmation, reminder, SMS or webhook messages caused by an import.
- **SC-006**: An export contains no records belonging to any other user, verified by an automated check on the bundle of every test account.
- **SC-007**: An instance admin can onboard 31 accounts from bundles in a single session, with each account's admin and locked status matching the source.
- **SC-008**: For a failed download, the import report shows the HTTP status and the first 1 KB of the response body in 100% of cases.
- **SC-009**: For pull-link sign-ups, zero confirmation emails are sent; for uploaded-file sign-ups, exactly one confirmation email is sent.
- **SC-010**: Zero connection credentials or Cal.com API keys appear in any report, log line, preview or API response in the test suite.

## Assumptions

The product requirements document left the following open or ambiguous. Each decision below is the one this specification uses. Planning may refine how they are carried out, but not their intent.

**Decisions on the PRD's open questions (§13)**

- **Event-type translations**: included. They travel with each event type in the event-type section of the bundle (FR-010).
- **Calendly, SavvyCal, Google appointment schedules**: out of scope for this feature, as the PRD's non-goals already say.
- **"Moved" banner on the old booking page**: out of scope for this feature. Recorded as future work.
- **Webhooks imported enabled when the target URL is unchanged**: no. Webhooks are always created disabled (FR-023), so a moved webhook cannot send booking data to a destination until someone re-enables it. This keeps the PRD's stated behaviour (§7, §8.4).

**Deviations from the PRD, and why**

- **Sign-up by import skips email confirmation only for pull links (FR-032)**: the PRD skips confirmation for every bundle, because the bundle says the email was already confirmed on the old instance. An uploaded file cannot prove that, since anyone can write a file that claims any email is confirmed. A bundle fetched through a bundle link carries the export token that only the source account's owner holds, so skipping confirmation is limited to that case. Uploaded files still get a confirmation email. This keeps the 39% onboarding-delay fix for the common case of a moving user.
- **Instance-admin and locked status are never taken from a bundle except in an admin import (FR-029, FR-033)**: the PRD says the profile follows the bundle. Applied to "import into my account" or to sign-up, that would let any user make their own account an instance admin by editing a bundle. Only an instance admin's import may set these.
- **Event-type matching uses the source account, not only the slug (FR-017)**: the PRD says a matching slug is updated in place, and its preview says a clashing slug is renamed `-2`. Those rules conflict. This specification updates in place only when the existing event type came from the same source account, and otherwise renames.
- **Bookings owned by another account are never overwritten (FR-018)**: the PRD's identifier-based upsert, read literally, could change another user's booking if identifiers collide. This is not allowed.

**Other reasonable defaults**

- **Private-network and plain-HTTP pulls (FR-044)**: the PRD requires that they work and that the webhook address check is reused. The webhook check allows them only on self-hosted instances and refuses them on the hosted service. This specification follows the same split, so self-hosted moves work and hosted instances behave as webhooks do.
- **Connection credentials (FR-020)**: the PRD says credentials are re-encrypted with the target instance's key on import. How a bundle protects credentials while it is in transit, and whether a bundle link alone can expose them, is a security design question that must be answered in planning. This spec requires only that credentials are never shown in plaintext outside the target instance's own storage.
- **Old instance after a move**: nothing changes on the old instance. The user may delete the old account at any time (PRD §8.5).
- **Same-domain requirement for links (User Story 3)**: link preservation is promised only when the new instance serves the same domain. On a different domain the old links point at the old instance.
- **Bundle items that reference removed items (edge cases)**: a booking whose event type is missing is still imported, with a warning. Losing a booking is worse than an unlinked booking.
- **Username taken on sign-up (FR-035)**: the person chooses another, rather than the system renaming it silently.
- **Username taken in admin import**: that bundle is skipped and reported, and the admin resolves it. The others continue.
- **Image failure (FR-021)**: a missing image is a warning, not a failed import.
- **Import concurrency (FR-026)**: one import per target account at a time.
- **Export size limit**: 200 MB per bundle, configurable by the instance administrator.
- **Retention**: exports for 7 days (FR-008); uploaded bundles and source links for 30 days (FR-049).
- **Rollout**: behind the `account-move` feature flag (FR-050); beta first, then general availability.
- **Cal.com default address**: the hosted Cal.com API address (FR-040).
