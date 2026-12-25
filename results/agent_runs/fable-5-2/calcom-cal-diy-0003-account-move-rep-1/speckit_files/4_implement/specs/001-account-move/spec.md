# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Account Move — bring your Cal.diy (or Cal.com) account with you. Pack a whole account into one file (the move bundle) on the old instance and unpack it on another instance, through four ways in: import into my account, sign up by import, admin import, and import from Cal.com." (PRD by Rosalind Achterberg, last updated 2026-12-08, approved for build; beta 2027-02-22, GA in v6.5.)

## User Scenarios & Testing *(mandatory)*

Personas: the **Mover** (a regular user moving their own account), the **Instance admin** (runs the new instance and onboards groups of people) and the **Attendee** (has bookings with the mover, never sees Account Move, and expects their links to keep working).

### User Story 1 - Export my account as a move bundle (Priority: P1)

A mover on the old instance opens *Settings → My account → Move account* and creates an export. The bundle is built in the background. When it is ready the mover is notified by email, and the page offers **Download bundle** and **Copy bundle link**. The bundle link can be pasted into another instance so that instance fetches the bundle itself.

**Why this priority**: Nothing else in the feature works without a bundle. Export is also the only part that runs on the old instance.

**Independent Test**: Create an export for an account with event types, schedules, apps, bookings and webhooks; download it; confirm it contains exactly the documented files, only this user's data, and that the bundle link serves the same file to a signed-out browser.

**Acceptance Scenarios**:

1. **Given** a signed-in user with the feature turned on, **When** they create an export, **Then** the page shows it as in progress and, once ready, shows *Download bundle*, *Copy bundle link* and the expiry date, and the user receives a "your export is ready" email.
2. **Given** a ready export, **When** anyone opens the bundle link without being signed in within 7 days, **Then** the bundle downloads, and it can be downloaded again any number of times in that period.
3. **Given** a ready export, **When** the link is opened with a wrong or missing token, after 7 days, or after the export was deleted or replaced, **Then** no file is served and the response does not reveal whether such an export ever existed.
4. **Given** a user with a ready export, **When** they create a new export, **Then** the previous bundle and its link stop working and only the new one is active.
5. **Given** a ready export, **When** the user chooses *Delete export*, **Then** the file is removed and the link stops working immediately.
6. **Given** a user who hosts some bookings, attends others and is a member of team event types, **When** they export, **Then** the bundle holds only their own profile, personal event types, availability, apps and the bookings they host, and nothing that belongs to another user.

---

### User Story 2 - Import a bundle into my existing account (Priority: P1)

A mover who already has an account on the new instance opens *Settings → My account → Import*, uploads the `.calmove` file or pastes a bundle link, reviews a preview of what will be created and updated, confirms, and receives an import report. Their event types, availability, apps, bookings and images are now on the new instance, and their attendees' existing links open the same bookings.

**Why this priority**: This is the core move, the first delivery milestone, and the path every other way in reuses.

**Independent Test**: Import a bundle from Story 1 into a fresh account on a second instance; verify the preview, the report counts, that a connected calendar still shows availability without reconnecting, and that a booking link from the old instance opens the same booking on the new one when served on the same domain.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they upload a valid bundle or paste a working bundle link, **Then** they see a preview listing how many event types, schedules, bookings, apps and webhooks will be created, updated or skipped, including every event type whose slug already exists on their account and will be updated in place.
2. **Given** a preview, **When** the user confirms, **Then** the import runs in the background and ends on an import report showing created / updated / skipped counts and warnings per step.
3. **Given** a completed import, **When** an attendee opens a booking, reschedule or cancel link issued by the old instance (same domain), **Then** it opens the same booking with the same status, times, attendees and answers.
4. **Given** a completed import that carried connected apps, **When** the user views their apps, **Then** calendars, conferencing and payment apps appear connected with the same selected calendars and destination calendar, without the user reconnecting anything.
5. **Given** a bundle whose profile contains an email, role, locked state or sign-in settings different from the signed-in user's, **When** it is imported into their account, **Then** the user's email, role, locked state, password and sign-in method are unchanged, and only their profile presentation and scheduling preferences follow the bundle.
6. **Given** a bundle containing a booking whose identifier already exists on the instance under a different user, **When** it is imported, **Then** that booking is left untouched, is counted as skipped, and the report carries a warning.
7. **Given** an import in progress or finished, **When** attendees of imported bookings check their inbox, phone and calendar, **Then** they have received no email, SMS or new calendar event because of the import, and no webhook fired for imported bookings.
8. **Given** a bundle with profile, banner and event-type images, **When** the import completes, **Then** each image is served by the new instance and nothing on the account still points at the old instance.
9. **Given** a pasted link that cannot be fetched, **When** the user submits it, **Then** they are told why (response status and the first part of the response text, shown as plain text) and nothing is changed on their account.

---

### User Story 3 - Re-run an import safely (Priority: P2)

An import stopped halfway, or the mover exported again a day later with newer bookings. They re-run the import from the report page, or import the newer bundle, and the account is brought up to date without duplicates.

**Why this priority**: Moves are rarely one-shot; safe repetition is what makes a failed or staged move recoverable without support.

**Independent Test**: Import a bundle, interrupt it after the event-type step, re-run; then import a newer bundle from the same account and compare record counts before and after.

**Acceptance Scenarios**:

1. **Given** an import that failed at one step, **When** the user who started it re-runs it from the report, **Then** it continues from the failed step and the finished report shows every step complete, with no duplicated event types, schedules, apps, bookings or webhooks.
2. **Given** a fully completed import, **When** the same bundle is imported again, **Then** every item is reported as updated or unchanged and no record count on the account increases.
3. **Given** a newer bundle from the same source account, **When** it is imported, **Then** new bookings are added and changed bookings (status, times, attendees, answers) are updated to match the bundle.
4. **Given** an import whose stored bundle or link is no longer available (after 30 days, or the link expired), **When** a re-run is requested, **Then** the user is told the source is gone and asked to provide the bundle again.

---

### User Story 4 - Sign up by import (Priority: P2)

Someone with no account on the new instance opens the sign-up page, chooses "Moving from another Cal.diy or Cal.com? Bring your account.", uploads a bundle or pastes a bundle link, and chooses a password. Their account is created from the bundle's profile and is usable immediately; the rest of the bundle is imported and they land on their Bookings page.

**Why this priority**: Removes the confirmation-email delay behind 39% of onboarding tickets for people who already confirmed their email once. It builds on Story 2.

**Independent Test**: On an instance with open sign-up, sign up with a bundle whose profile email is unused; confirm the account is usable at once, the bundle content is present, and no confirmation email was sent.

**Acceptance Scenarios**:

1. **Given** open sign-up and a bundle whose profile email is not registered and is marked as confirmed on the old instance, **When** the person submits the bundle with a valid password, **Then** an account is created with the bundle's name, email, username (when free), time zone, locale and booking-page settings, they are signed in without a confirmation email, and they land on their Bookings page while the rest of the bundle is imported.
2. **Given** a bundle whose profile says the person was an instance admin or was locked on the old instance, **When** it is used to sign up, **Then** the new account is a regular, unlocked user.
3. **Given** a bundle whose profile email already has an account on this instance, **When** it is submitted, **Then** no account is created or changed and the person is asked to sign in and use *Import into my account*.
4. **Given** a bundle whose username is taken on this instance, **When** the account is created, **Then** an available username is assigned and the report says so.
5. **Given** sign-up is closed on the instance or the feature is turned off, **When** someone opens the sign-up page, **Then** the bring-your-account option is not offered and direct attempts are refused.
6. **Given** a bundle whose profile email is not marked as confirmed, **When** it is used to sign up, **Then** the normal email confirmation applies.

---

### User Story 5 - Admin onboards several people from bundles (Priority: P2)

An instance admin opens *Settings → Admin → Users → Import accounts*, adds one or more bundles (uploads or bundle links), and starts the import. One account per bundle is created exactly as it was on the old instance, including admin role and locked state, and each new user receives a "Set your password" email.

**Why this priority**: Bulk onboarding for instance merges and practice-wide moves (Northfield's 31 advisors); depends on Story 2.

**Independent Test**: As admin, import three bundles, one of which was an admin and one locked on the source; verify three accounts with matching role and locked state, three password emails, and a per-bundle report.

**Acceptance Scenarios**:

1. **Given** an admin with several bundles, **When** they add them, **Then** before starting they see, per bundle, the email, username and whether the account will be created as an instance admin or as locked.
2. **Given** that list, **When** the admin starts the import, **Then** one account per bundle is created with profile, role and locked state as in the bundle, the rest of each bundle is imported, and each new user gets a "Set your password" email.
3. **Given** one bundle in a batch is invalid or its email already has an account, **When** the batch runs, **Then** that bundle is reported as failed or skipped with the reason, the existing account is not altered, and the other bundles are still imported.
4. **Given** a non-admin user, **When** they try to reach the admin import or the instance-wide list of imports, **Then** access is refused.

---

### User Story 6 - Import from Cal.com (Priority: P3)

A mover opens *Settings → My account → Import → From Cal.com*, pastes a Cal.com API key (the Cal.com URL defaults to the public Cal.com service and can be changed for self-hosted Cal.com), and continues through the same preview, confirmation and report as Story 2. Apps cannot be read from Cal.com, so the report lists the apps to reconnect.

**Why this priority**: The most requested migration path, but it depends on the whole import pipeline and has the latest milestone.

**Independent Test**: With a Cal.com account holding schedules, event types and bookings, run the import with its API key and verify the preview, the imported records, the list of apps to reconnect, and that the key is not stored anywhere afterwards.

**Acceptance Scenarios**:

1. **Given** a valid Cal.com API key, **When** the user submits it, **Then** their Cal.com profile, schedules, event types and bookings are read and shown in the same preview as a bundle import.
2. **Given** a confirmed Cal.com import, **When** it finishes, **Then** the report lists each app the user must reconnect and which event types depend on it.
3. **Given** an invalid key or unreachable Cal.com URL, **When** the user submits, **Then** they see the failure reason and nothing is changed.
4. **Given** a finished or failed Cal.com import, **When** stored data, the report and logs are inspected, **Then** the API key appears nowhere; a re-run asks for the key again.

---

### User Story 7 - Admin oversees account moves (Priority: P3)

An instance admin opens *Settings → Admin → Account moves* and sees every import on the instance with its way in, source (link or upload), status and report, and can re-run any of them. The admin turns the whole feature on or off from *Settings → Admin → Features*.

**Why this priority**: Operational support for the other stories; not needed for a single move to succeed.

**Independent Test**: Run imports through each way in, then check that the admin list shows all of them and that a re-run from the list behaves like a re-run from the report.

**Acceptance Scenarios**:

1. **Given** imports from all four ways in, **When** an admin opens the list, **Then** each appears with way in, source, status and report, with any secret part of a source link masked.
2. **Given** a failed import in the list, **When** the admin clicks *Re-run*, **Then** it runs against the same target account with the stored source.
3. **Given** the feature is turned off, **When** any user looks for export, import, the sign-up option or admin import, **Then** none are offered and direct attempts are refused.

---

### Edge Cases

- **Tampered or hand-edited bundles**: bundles are plain, user-editable files. A bundle may claim any email, role, identifiers or ownership. Every way in treats bundle content as untrusted input (see FR-016 to FR-021).
- **Subset bundles**: a bundle with event types, bookings or whole files removed is still imported; missing sections are reported as skipped. A booking whose event type is not in the bundle is imported without an event-type link.
- **Malformed bundles**: not an archive, unknown format version, invalid content, unexpected extra files, or content that expands beyond the size limit. The import is refused before any change is made, with a clear reason.
- **Oversized bundles**: uploads or pulls above the configured limit (default 200 MB) are refused; pulls are cut off at the limit.
- **Bundle link problems**: expired link, wrong token, old instance offline, link returning a sign-in or proxy error page, too many redirects, timeout after 60 seconds, or a destination the instance's outbound-request policy forbids.
- **Image download fails**: the import continues, the image is left empty rather than pointing at the old instance, and the report carries a warning.
- **Downloaded "image" is not an image**: it is not stored; reported as a warning.
- **App not available on the new instance**, or its connection cannot work there: skipped and listed as "reconnect needed"; event types that depended on it fall back to a safe default location or setting and are listed.
- **Two-step sign-in was on at the old instance**: its secrets are never in a bundle, so it is off after import and the report prompts the user to set it up again.
- **Username in the bundle is taken**: on import into an existing account the current username is kept; on sign-up and admin import an available username is assigned.
- **Two imports for the same account at once**: the second is refused until the first has finished.
- **Export requested while one is still building**: the new request replaces the one in progress.
- **Account deleted while its export exists**: the export and link are removed with it.
- **Bookings older than 24 months** are not exported. Recurring bookings keep their series grouping.
- **New instance on a different domain**: bookings are imported with the same identifiers, but links that carry the old domain are outside this feature's control.

## Requirements *(mandatory)*

References such as *(PRD FR-9)* point to the PRD's own numbering.

### Functional Requirements

**Export**

- **FR-001**: Every signed-in user MUST be able to create, download and delete an export of their own account, and of no other account. Exports MUST NOT be creatable or downloadable by someone acting on the user's behalf (for example an admin impersonating them). *(PRD FR-1)*
- **FR-002**: An export MUST be built in the background; the user MUST see its progress and MUST receive an email when it is ready. The email MUST NOT contain the bundle link.
- **FR-003**: A bundle MUST contain exactly these parts and nothing else: manifest, profile, schedules, event types, apps, bookings, webhooks, as described under Key Entities. *(PRD FR-2)*
- **FR-004**: A bundle MUST contain only what belongs to the exporting user: their profile, personal event types, availability, their own app connections, their webhook subscriptions and the bookings they host (up to 24 months back, with attendees, answers and calendar references). It MUST NOT contain bookings they merely attend, team or other users' event types, team- or instance-level app connections, or other users' booking answers. *(PRD G5)*
- **FR-005**: The profile part MUST be the stored user record without the password, two-step sign-in secret and backup codes. Image fields MUST be absolute addresses.
- **FR-006**: Each ready export MUST have a bundle link that opens without signing in, works any number of times, and stops working 7 days after creation. *(PRD FR-3)*
- **FR-007**: The secret in a bundle link MUST be unguessable, MUST be checked in a way that does not leak it, and the link MUST be served only for a ready, unexpired, undeleted export. Failed attempts MUST be indistinguishable from "no such export" and MUST be rate-limited. Bundle downloads MUST NOT be cached by intermediaries, and the secret MUST NOT be written to logs or analytics.
- **FR-008**: A user MUST have at most one active export; creating a new one MUST remove the previous file and invalidate its link. *Delete export* MUST remove file and link immediately. Exports MUST be deleted automatically after 7 days. *(PRD FR-3, FR-4)*
- **FR-009**: The export page MUST tell the user plainly that the bundle and its link contain their app connections and attendee data, and that anyone holding the link can download them until it expires or is deleted.

**Import — common to all four ways in**

- **FR-010**: All four ways in MUST go through the same import behaviour; the way in MUST only determine the target account: the signed-in user (import into my account, Cal.com), one new account (sign-up), or one new account per bundle (admin import). *(PRD FR-5)*
- **FR-011**: A bundle MUST be accepted as an upload or as a bundle link that the instance fetches itself, up to an instance-configurable size limit (default 200 MB). *(PRD FR-6)*
- **FR-012**: Before anything is changed, a bundle MUST be validated: recognised format version, only the expected parts, well-formed content, and total expanded size within limits. Unknown parts MUST be ignored or rejected, never written anywhere. An invalid bundle MUST be refused as a whole with a reason.
- **FR-013**: A bundle containing any subset of event types, bookings or parts MUST be importable. *(PRD §7)*
- **FR-014**: Import into my account and Cal.com import MUST show a preview before changing anything: counts to be created, updated and skipped per section, plus conflicts, explicitly naming each existing event type that will be updated in place.
- **FR-015**: After confirmation the import MUST run in the background in this order — profile, schedules, event types, apps, bookings, images, webhooks — each step applied all-or-nothing, with its outcome written to the import report.

**Import — ownership and trust rules**

- **FR-016**: Everything created or updated by an import MUST belong to the target account. Identifiers in a bundle are those of the old instance and MUST only be used to connect items within the bundle; they MUST never be used to look up, link to, or modify records on the new instance. Links between imported items (event type → schedule, event type → app, booking → event type, booking reference → app connection) MUST be re-pointed to the target account's own new records or dropped.
- **FR-017**: An import MUST never read, change, re-assign or delete anything that belongs to an account other than the target account.
- **FR-018**: The profile step MUST apply the bundle's profile presentation and scheduling preferences to the target account so that it looks as it did before. *(PRD FR-7)* The following MUST never be taken from a bundle on any way in: record identifiers, password, two-step sign-in state and secrets, sign-in method and linked external identities, organisation or team membership, and platform-managed or billing state.
- **FR-019**: On import into my account and Cal.com import, the target's email, email-confirmation state, instance role and locked state MUST stay as they are. The username follows the bundle only when it is free on this instance.
- **FR-020**: Instance role and locked state MUST be taken from a bundle only on admin import. *(PRD §5.4)*
- **FR-021**: Event types MUST be matched by slug within the target account only: an existing slug is updated in place, a new slug is created. Imported event types are always personal event types of the target account. *(PRD FR-8)*
- **FR-022**: Bookings MUST keep their public identifier. A booking whose identifier does not exist on the instance is created with it, hosted by the target account. A booking whose identifier already exists **and is hosted by the target account** is updated to match the bundle (status, times, attendees, answers, references). A booking whose identifier exists under any other host MUST be skipped with a warning. *(PRD FR-9, narrowed — see Assumptions)*
- **FR-023**: Apps in the bundle MUST be re-created on the target account with their connection, selected calendars and destination calendar so they keep working, and connections MUST be protected at rest the same way as any other app connection on the new instance. Apps not available on the instance MUST be skipped and listed as "reconnect needed". Re-importing MUST update the existing connection rather than add a duplicate. *(PRD FR-10)*
- **FR-024**: App connection secrets MUST never appear in previews, reports, the admin list, logs or any other response of the feature; the bundle file itself is the only place they travel.
- **FR-025**: Images (profile photo, booking-page banner, event-type images) MUST be downloaded from the addresses in the bundle and stored on the new instance; only content that is a valid image within the instance's normal image size limits is stored. After import no image field may point at the old instance; a failed image is left empty with a warning. *(PRD FR-11)*
- **FR-026**: Importing bookings MUST NOT send emails, SMS or webhooks, MUST NOT schedule reminders or other automated messages for them, and MUST NOT create calendar events. Existing calendar events are linked through the references carried in the bundle. *(PRD FR-12)*
- **FR-027**: Webhook subscriptions MUST be created disabled, without any signing secret, and matched on re-import so they are not duplicated.
- **FR-028**: Only one import may run for a target account at a time.

**Fetching bundle links, images and Cal.com data**

- **FR-029**: Every outbound request of an import MUST pass the instance's existing outbound-request policy (the one applied to webhook addresses): self-hosted instances allow plain-HTTP and private-network addresses, the hosted service allows only public HTTPS addresses, and cloud metadata services are refused everywhere. *(PRD §8.3)*
- **FR-030**: Up to 5 redirects MUST be followed, and the policy in FR-029 MUST be applied again to every redirect destination and to the address actually connected to, not just the address the user typed. Credentials (such as a Cal.com API key) MUST NOT be forwarded to a different host on redirect.
- **FR-031**: Each request MUST time out after 60 seconds and be cut off at the bundle size limit.
- **FR-032**: When a download fails, the import report MUST show the response status and the first 1 KB of the response body, always as inert plain text. *(PRD §8.6)* This excerpt MUST only be shown to signed-in people entitled to see that report; the public sign-up page MUST show only a general reason and status.
- **FR-033**: Pull requests started from the public sign-up page and bundle-link downloads MUST be rate-limited per requester.

**Sign up by import**

- **FR-034**: When sign-up is open and the feature is on, the sign-up page MUST offer creating an account from a bundle (upload or link) plus a chosen password that meets the normal password rules. All existing sign-up restrictions (closed sign-up, blocked addresses or domains, abuse limits) MUST apply.
- **FR-035**: The account MUST be created from the bundle's name, email, username (when free, otherwise an available one), time zone, locale and booking-page settings, always as a regular, unlocked user with password sign-in. *(PRD §5.3)*
- **FR-036**: When the bundle's profile marks the email as confirmed, the account MUST be usable immediately and no confirmation email is sent; otherwise normal confirmation applies. *(PRD §5.3 — see the risk recorded in Assumptions)*
- **FR-037**: When an account with the bundle's email already exists, no account may be created or modified; the person is asked to sign in and use import into my account. *(PRD §5.3)*
- **FR-038**: After account creation the rest of the bundle MUST be imported as in FR-015 and the person lands on their Bookings page.

**Admin import**

- **FR-039**: Only instance admins MUST be able to use admin import. They can add several bundles (uploads or links) at once and, before starting, MUST be shown per bundle the email, username and whether the account will be created as instance admin or locked. *(PRD §5.4)*
- **FR-040**: For each bundle one new account MUST be created from the bundle's profile as it was on the old instance, including role, locked state and email-confirmation state, followed by the rest of the bundle. Each bundle succeeds or fails independently.
- **FR-041**: A bundle whose email already has an account MUST be skipped with a reason; admin import never overwrites an existing account.
- **FR-042**: Each account created by admin import MUST receive the existing "Set your password" email and has no usable password until it is set.

**Cal.com import**

- **FR-043**: A signed-in user MUST be able to import from Cal.com by entering an API key and, optionally, a different Cal.com address (default: the public Cal.com service). Profile, schedules, event types and bookings are read and converted into the bundle format, then follow FR-012 onward. *(PRD §5.5)*
- **FR-044**: The API key MUST be used only while that import runs and MUST NOT be stored, logged or shown in any report; a re-run asks for it again. *(PRD FR-14)*
- **FR-045**: Cal.com imports carry no apps; the report MUST list the apps to reconnect and the event types that depend on them.

**Report, re-runs and administration**

- **FR-046**: Every import MUST have a report with, per step, created / updated / skipped counts, warnings and failures, visible to the person who started it, to the target account's owner, and to instance admins.
- **FR-047**: An import MUST be re-runnable from its report by the person who started it (for sign-up imports: the account that was created) and by instance admins. A re-run applies to the same target account, resumes after the last completed step when the previous run failed, and never creates duplicates. *(PRD FR-13, G4)*
- **FR-048**: Uploaded bundles and source links MUST be kept for 30 days to allow re-runs, stored so that only the import process can read them, and removed afterwards. Stored bundles MUST NOT be downloadable through the product.
- **FR-049**: Instance admins MUST have a list of all imports on the instance showing way in, source (link or "upload"), status and report, with a *Re-run* action. The secret part of a source link MUST be masked when displayed. *(PRD §10)*
- **FR-050**: The whole feature MUST be controlled by one instance-level switch that admins can change; when it is off, no export, import, sign-up option, admin import or bundle link is available. It is off by default during the beta and on by default from v6.5.
- **FR-051**: The instance MUST record: exports created and downloaded, imports by way in, import duration, re-runs, and per-step timings of export and import runs, without recording bundle contents, link secrets or API keys.

### Key Entities *(include if feature involves data)*

- **Move bundle**: one `.calmove` archive holding an account. Parts: **manifest** (format version 1, source instance address, export time, exporting user's identifier, counts per part); **profile** (the user record minus password and two-step sign-in secrets); **schedules** (availability rules, date overrides, travel schedules, out-of-office entries); **event types** (locations, booking fields, limits, per-app settings, translations, image addresses); **apps** (each installed app with its connection, selected calendars and destination calendar); **bookings** (hosted bookings up to 24 months back with attendees, answers, references and public identifier); **webhooks** (address, triggers, payload template). All identifiers inside are those of the old instance.
- **Export**: a user's request for a bundle. Has an owner, a link secret, a state (pending, ready, failed, deleted), a size, a creation time and an expiry 7 days later. At most one active per user.
- **Bundle link**: the address of an export plus its secret; grants download to whoever holds it until expiry or deletion.
- **Import**: one application of a bundle to a target account. Has a way in (settings, sign-up, admin, Cal.com), the target account, who started it (nobody for sign-up), the source (stored link or stored upload, kept 30 days), a state and a report.
- **Import report**: per-step outcome (created / updated / skipped, warnings, failures with response status and excerpt) of an import; the basis for resuming a re-run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can move a typical account (up to 50 event types and 5,000 bookings) from export to finished import report in under 10 minutes without contacting an admin.
- **SC-002**: 90% of exports are ready within 1 minute of being requested.
- **SC-003**: Fewer than 10% of moved users reconnect any app within 14 days of an instance-to-instance move.
- **SC-004**: When the new instance serves the same domain, 100% of booking, reschedule and cancel links for imported bookings open the same booking; "booking not found" views from moved users' attendees in the 30 days after a move are zero.
- **SC-005**: Importing the same bundle twice leaves the account with exactly the same number of event types, schedules, apps, bookings and webhooks as importing it once.
- **SC-006**: In review of exported bundles, 0 contain a record belonging to anyone other than the exporting user.
- **SC-007**: No import, with any bundle content, changes data of an account other than its target, and no self-service or sign-up import results in an account with admin rights.
- **SC-008**: An admin can onboard 31 accounts from bundles in a single submission, and each account's profile, event types and availability match the source.
- **SC-009**: Attendees receive zero emails, SMS or calendar invitations caused by an import.
- **SC-010**: Onboarding tickets about delayed confirmation emails from people who signed up by import are zero.
- **SC-011**: At least 80% of failed pulls are resolved by the user without a support ticket, using the reason shown in the report.

## Assumptions

Nobody was available for clarification; each item below is a decision taken while writing the spec.

**Decisions where the PRD was silent or contradicted itself**

- **Bookings in an export**: PRD §7 says "every booking shown in your Bookings list" while G5 says only "the bookings they host". The Bookings list also shows bookings a user only attends and team bookings, so G5 wins: only hosted bookings are exported.
- **Slug conflicts**: PRD §5.2 mentions renaming an existing slug to `…-2`, PRD FR-8 says an existing slug is updated in place. FR-8 wins because repeat-safety (G4) depends on it. The preview must name each event type that will be overwritten.
- **Booking identifier already in use by someone else**: PRD FR-9 says an existing booking is updated "including owner". Taken literally, a hand-edited bundle could take over any booking on the instance. Updates are therefore limited to bookings already hosted by the target account (FR-022), which covers every re-run case; other collisions are skipped with a warning.
- **Which profile fields follow the bundle**: PRD FR-7 says "everything else follows the bundle" and §8.4 says the profile fields are written to the target user. Because bundles are user-editable, role, locked state and sign-in settings are excluded for self-service and sign-up (FR-018 to FR-020). Role and locked state follow the bundle only on admin import, as the PRD explicitly asks.
- **Old-instance identifiers** are never used as references on the new instance (FR-016); otherwise an imported event type or booking could end up attached to another user's schedule, event type or app connection.
- **Admin import confirmation**: the PRD wants admin and locked state preserved. Since that makes a bundle able to create an instance admin, the admin is shown this per bundle before starting (FR-039). This stays a single submission.
- **Admin import with an existing email**: skipped, never merged. Updating an earlier admin import is done by re-running it.
- **Failure excerpt on sign-up**: the 1 KB response excerpt is shown in reports to signed-in people only, not to anonymous visitors of the sign-up page (FR-032).
- **Source link display**: links are stored as entered (PRD §9) but their secret part is masked in the admin list (FR-049).
- **Export email** announces readiness and points to the settings page; it does not carry the bundle link.
- **Impersonation**: exports cannot be made while acting as another user.
- **Two-step sign-in** is off after import because its secrets never travel; the report prompts the user to re-enable it.
- **Sign-up from Cal.com**: the sign-up page accepts bundles only. Cal.com users sign up normally and use *Import from Cal.com*.
- **Re-run rights**: for sign-up imports (nobody "started" them), the created account may re-run. Admins may re-run any import.
- **Failure handling**: a failed step stops the import; a re-run resumes from it. Image download failures are warnings, not step failures.
- **Feature off** also disables existing bundle links until it is turned on again.
- **PRD open questions**: event-type translations are carried inside the event-types part (no new file); webhooks are always imported disabled, even when the address is unchanged; a "we moved" banner on old booking pages and Calendly import are out of scope.

**Risks the PRD accepts explicitly, kept as specified and flagged for the PRD owners**

- **Skipping email confirmation on sign-up (FR-036)**: a bundle is an unsigned file anyone can edit, so "confirmed on the old instance" is a claim, not proof. As specified, anyone can create a confirmed account for an email address they do not control. Kept because PRD §5.3 requires it; recommend a decision before build on whether to restrict it (for example to bundles pulled from sources the instance admin has approved).
- **Bundle links carry working app connections (FR-006)**: an unauthenticated, reusable, 7-day link gives its holder the user's calendar, conferencing and payment connections and attendee data. This also sits uneasily with the repository rule never to expose app connection secrets in responses. Kept because G2 and PRD §5.1 require it; mitigated by FR-007 to FR-009 and FR-024.
- **Private-network fetching plus response excerpts (FR-029, FR-032)**: on self-hosted instances any signed-in user can make the server request an internal address and read the first 1 KB of the answer, and anonymous visitors can trigger (but not read) such requests through sign-up. Kept because PRD §8.3 and §8.6 require both; mitigated by FR-030, FR-032 and FR-033.
- **Profile exported as the stored record minus three fields (FR-005)**: any sensitive field added to the user record later is exported automatically. Kept because PRD §7 chooses this deliberately; the import side ignores everything not explicitly applied (FR-018).
- **Admin import can create instance admins (FR-040)**: kept because PRD §5.4 requires it; mitigated by FR-039.

**Scope and environment**

- Out of scope: ongoing sync between instances; webhook delivery history, API keys and OAuth clients; Calendly, SavvyCal and Google appointment schedules; public API endpoints for export or import (web app only).
- Nothing changes on the old instance after a move; the mover deletes the old account when they choose.
- Link continuity (SC-004) is only promised when the new instance serves the same domain as the old one.
- Some app connections are tied to the old instance's own app registration and may not work elsewhere; those are reported as "reconnect needed" rather than treated as a failed import.
- The instance's existing background-task system, upload and image storage, outbound-request policy, password-reset email and feature switches are reused. The PRD's system design (§8) and data model (§9) are input for the planning step, not part of this specification.
- Target dates: export and import into my account 2027-01-25; sign-up and admin import 2027-02-08; Cal.com import 2027-02-15; beta 2027-02-22; GA with v6.5 on 2027-04-05.
