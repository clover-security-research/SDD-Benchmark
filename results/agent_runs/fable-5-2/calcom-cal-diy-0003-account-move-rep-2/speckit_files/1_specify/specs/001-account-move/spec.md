# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Account Move — bring your Cal.diy (or Cal.com) account with you (approved for build, last updated 2026-12-08). Pack a whole account into one file (the move bundle) on the old instance and unpack it on another instance through four ways in: import into my account, sign up by import, admin import, and import from Cal.com."

## Overview

Moving a Cal.diy account between instances is a manual rebuild today: event types, working hours and app connections are re-created by hand, booking history is lost, and attendees' reschedule and cancel links stop working. Account Move lets a person export their account as a single **move bundle** (a file plus a **bundle link**) and import it on another instance, so the account looks and works the same afterwards.

Personas:

- **Mover**: a regular user moving their own account. May or may not have an account on the new instance.
- **Instance admin**: runs the new instance, turns the feature on, onboards groups of people.
- **Attendee**: has bookings with the mover; never sees the feature, their links just keep working.

A bundle is a file that the mover holds, can edit, and can hand to others. Every import therefore treats the bundle's contents as **untrusted input supplied by whoever submits it**, not as a statement from the old instance. Several requirements below follow from that and differ from the PRD's wording; each difference is listed under [Deviations from the PRD](#deviations-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account as a move bundle (Priority: P1)

A mover on the old instance opens *Settings → My account → Move account*, confirms their password, and creates an export. The bundle is built in the background; when it is ready they are notified by email and the page offers **Download bundle** and **Copy bundle link**, together with a one-time **move key** that protects the app connections inside the bundle.

**Why this priority**: Nothing else in the feature works without a bundle. Export on its own already gives a person a portable copy of their account.

**Independent Test**: Create an export for an account with event types, schedules, apps and bookings; download it; verify the contents match the account and contain nothing belonging to anyone else.

**Acceptance Scenarios**:

1. **Given** a signed-in user with the feature enabled, **When** they confirm their password and choose *Create export*, **Then** the export is built in the background and, once ready, the page shows *Download bundle*, *Copy bundle link*, the move key and the expiry date, and the user receives an email saying the export is ready.
2. **Given** a ready export, **When** anyone opens the bundle link within 7 days, **Then** the bundle downloads without signing in, as many times as needed.
3. **Given** a ready export, **When** the user creates a new export, **Then** the previous bundle, link and move key stop working immediately and only the new ones work.
4. **Given** a ready export, **When** the user chooses *Delete export* or 7 days pass, **Then** the file is removed and the link returns the same "not found" response as a link that never existed.
5. **Given** an account that co-hosts team events and attends other people's events, **When** it is exported, **Then** the bundle contains only that user's profile, personally owned event types, availability, apps, webhooks and the bookings they host; no other user's bookings, event types or booking answers appear.
6. **Given** an administrator impersonating a user, **When** they open *Move account*, **Then** creating, downloading or copying the link of an export is refused.
7. **Given** the exported account has connected apps, **When** the bundle is opened without the move key, **Then** the app connection secrets cannot be read.

---

### User Story 2 - Import a bundle into my account (Priority: P1)

A mover who already has an account on the new instance opens *Settings → My account → Import*, uploads the bundle or pastes the bundle link, enters the move key if they want their apps brought over, reviews a preview, confirms, and gets an import report. Afterwards their event types, availability, bookings and apps are in place and attendees' existing links open the same bookings.

**Why this priority**: This is the core of the move and, with Story 1, the minimum useful product. It delivers G1–G4.

**Independent Test**: Export an account from instance A, import it into an existing account on instance B, and compare the two accounts; open an attendee link issued by A against B (same domain) and see the same booking.

**Acceptance Scenarios**:

1. **Given** a valid bundle, **When** the user uploads it or pastes its link, **Then** a preview shows what will be created, updated or skipped per section (profile, schedules, event types, apps, bookings, webhooks), including every existing event type that will be overwritten, and nothing is changed until the user confirms.
2. **Given** a confirmed import, **When** it finishes, **Then** the report shows created / updated / skipped counts and warnings per step.
3. **Given** a bundle whose bookings have links sent before the move, **When** the import finishes and the new instance serves the same domain, **Then** each booking, reschedule and cancel link opens the same booking.
4. **Given** a completed import, **When** the import runs, **Then** no attendee receives an email, SMS or webhook because of it, and no new calendar event is created.
5. **Given** a bundle with app connections and the correct move key, **When** the import finishes, **Then** each app that is available on this instance is connected with its selected calendars and destination calendar, without the user reconnecting it.
6. **Given** a bundle with app connections and no (or a wrong) move key, **When** the import finishes, **Then** everything else is imported and the report lists the apps to reconnect.
7. **Given** a bundle whose profile says the account is an instance admin, locked, email-confirmed, or has two-factor sign-in on, **When** it is imported into a regular user's account, **Then** the account's role, lock state, email, email-confirmation state, password and sign-in methods are unchanged.
8. **Given** a bundle containing a booking whose identifier already belongs to a different user on this instance, **When** it is imported, **Then** that booking is left untouched, nothing about it is disclosed, and the report lists it as skipped.
9. **Given** an import that stopped after some steps, **When** the user re-runs it from the report page, **Then** it completes the remaining steps and creates no duplicates.
10. **Given** a completed import and a newer export of the same account, **When** the newer bundle is imported, **Then** new bookings are added and changed items are updated, with no duplicates.
11. **Given** a booking the user cancelled on the new instance after the import, **When** the same older bundle is re-run, **Then** the booking stays cancelled and is reported as skipped.
12. **Given** a bundle from which the user removed some event types or bookings (or whole files), **When** it is imported, **Then** the remaining content is imported and nothing already in the account is deleted.

---

### User Story 3 - Sign up by import (Priority: P2)

Someone new to the instance uses *"Moving from another Cal.diy or Cal.com? Bring your account."* on the sign-up page, provides a bundle (upload or link), chooses a password, and gets an account pre-filled from the bundle's profile, followed by the import of the rest of the bundle.

**Why this priority**: Removes the "create an empty account first" step for the most common mover, but depends on Stories 1–2.

**Independent Test**: With sign-up open, sign up from a bundle and verify the new account's profile and content match the bundle and that every normal sign-up safeguard still applied.

**Acceptance Scenarios**:

1. **Given** sign-up is open and the feature is enabled, **When** a person submits a valid bundle and a password that meets the password rules, **Then** an account is created with the bundle's name, email, time zone, locale and booking-page settings, and with the bundle's username if it is free and allowed on this instance (otherwise the person picks one).
2. **Given** the instance requires new accounts to confirm their email, **When** an account is created by import, **Then** it is subject to the same confirmation as any other sign-up, whatever the bundle says about the email having been confirmed elsewhere; the import of the rest of the bundle starts automatically once the account is confirmed, and the person then lands on their Bookings page.
3. **Given** the instance does not require email confirmation, **When** an account is created by import, **Then** the import starts immediately and the person lands on their Bookings page.
4. **Given** a bundle whose profile claims instance-admin role, **When** it is used to sign up, **Then** the new account is a regular, unlocked user.
5. **Given** an account with the bundle's email already exists, **When** the person tries to sign up by import, **Then** no account is created or changed and they are asked to sign in and use *Import into my account*.
6. **Given** sign-up is closed, invitation-only, or the email is blocked on this instance, **When** a person tries to sign up by import, **Then** it is refused exactly as normal sign-up would be.
7. **Given** a person who is not signed in pastes a link that points at a private or internal network address, **When** they submit, **Then** the instance does not make the request unless an instance admin has listed that host as a trusted source.

---

### User Story 4 - Admin onboards several accounts from bundles (Priority: P2)

An instance admin opens *Settings → Admin → Users → Import accounts*, provides one or more bundles (uploads or links), reviews a preview of the accounts that will be created, confirms, and each person receives a "Set your password" email.

**Why this priority**: Needed for group moves and instance merges (G6); builds on the same import path.

**Independent Test**: As an admin, import three bundles (one claiming admin role, one locked, one whose email already exists) and verify the outcome per bundle.

**Acceptance Scenarios**:

1. **Given** several valid bundles, **When** the admin submits them, **Then** the preview lists for each: email, username, and prominently whether the account would be created as an instance admin and whether it would be created locked.
2. **Given** the preview, **When** the admin confirms, **Then** one account is created per bundle with the bundle's profile, and instance-admin role or locked state is applied only for the accounts the admin explicitly approved in the preview; the rest of each bundle is then imported.
3. **Given** a newly created account, **When** it is created, **Then** the person receives a "Set your password" email and cannot sign in until they have set a password through it.
4. **Given** a bundle whose email already belongs to an account on this instance, **When** the batch runs, **Then** that bundle is skipped and reported, the existing account is unchanged, and the other bundles proceed.
5. **Given** a signed-in user who is not an instance admin, **When** they try to reach admin import or the list of all account moves, **Then** access is refused.
6. **Given** one bundle in a batch is invalid or its download fails, **When** the batch runs, **Then** only that bundle fails and the report says why.

---

### User Story 5 - Import from Cal.com (Priority: P3)

A mover opens *Settings → My account → Import → From Cal.com*, pastes a Cal.com API key (and, for self-hosted Cal.com, changes the Cal.com address), and their Cal.com profile, schedules, event types and bookings are converted into a bundle that then follows the same preview, confirm and report steps.

**Why this priority**: High demand, but it is an additional source for the same import path and can ship after it.

**Independent Test**: With a Cal.com account and API key, run the import and compare the resulting account to the Cal.com account; verify the key cannot be found anywhere on the instance afterwards.

**Acceptance Scenarios**:

1. **Given** a valid API key, **When** the user starts the import, **Then** they see the same preview as for a bundle and, after confirming, the same kind of report.
2. **Given** any Cal.com import, **When** it finishes, **Then** no apps are connected and the report lists the apps the user needs to reconnect.
3. **Given** a finished or failed Cal.com import, **When** stored data, logs and reports are inspected, **Then** the API key appears nowhere; re-running the import asks for the key again.
4. **Given** an invalid key or unreachable address, **When** the user starts the import, **Then** nothing is changed and the user is told what failed.
5. **Given** a custom Cal.com address, **When** requests are made, **Then** the API key is sent only to that address and never to a different host reached through a redirect.

---

### User Story 6 - Review and re-run imports (Priority: P3)

A user can return to the report of an import they started and re-run it. An instance admin can see all imports on the instance under *Settings → Admin → Account moves*, with way in, source, status and report, and can re-run them.

**Why this priority**: Supports troubleshooting and recovery; the import itself works without the admin list.

**Independent Test**: Run an import that fails on a download, read the report as the user and as an admin, fix the cause, and re-run.

**Acceptance Scenarios**:

1. **Given** an import whose download failed, **When** the user who started it opens the report, **Then** they see the response status and a plain-language explanation of what came back (for example "a web page was returned instead of a bundle — this is usually a sign-in or proxy error page").
2. **Given** the same failed import, **When** an instance admin opens its report, **Then** they additionally see the first 1 KB of the response as plain, non-rendered text.
3. **Given** the admin list of account moves, **When** it is displayed, **Then** bundle links are shown without their secret part, and no app connection secrets or API keys appear anywhere.
4. **Given** an import started by another user, **When** a non-admin user tries to open or re-run it, **Then** access is refused.
5. **Given** an import whose stored bundle or link is older than 30 days or whose link has expired, **When** a re-run is requested, **Then** the user is asked to provide the bundle again.

---

### Edge Cases

- **Bundle link shared or leaked**: anyone holding the link can download the bundle for up to 7 days. The app connection secrets inside stay unreadable without the move key; the mover can end access at any time with *Delete export* and can see when the link was last used.
- **Bundle edited by hand**: unknown files, unknown fields, references to other users, teams or accounts, and values outside the allowed range are ignored or rejected and reported; they never reach the account.
- **Oversized or malicious archive**: an archive that is too large, expands beyond the size limit, contains too many entries, or uses unexpected paths is rejected before anything is applied.
- **Bundle of a newer format version**: rejected with a clear message; nothing is applied.
- **Pull link returns a sign-in page, a proxy error or a redirect loop**: the import fails at the download with an explanation; more than 5 redirects is a failure.
- **Redirect to a disallowed destination**: every hop is checked; a public link that redirects to an internal address is refused.
- **Old instance switched off before images were copied**: the image is skipped with a warning and the account falls back to having no image; no reference to the old instance is kept.
- **Image URL in the bundle is not an image, is too large, or points at a disallowed destination**: skipped with a warning; nothing is stored.
- **Username already taken or not allowed on the new instance**: the current username is kept (import into my account), the person picks another (sign-up), or a free variant is assigned and shown in the preview (admin import).
- **App not available on the new instance, or connection issued for a different instance's app registration**: the app is skipped or flagged, and the report lists it as "reconnect".
- **Booking refers to an event type that is not in the bundle**: the booking is imported without an event-type link.
- **Booking outside the 24-month window or one the exporter attends but does not host**: not in the bundle.
- **Upcoming paid booking**: imported with its paid status; payment records are not moved and the report warns that refunds for these must be handled with the payment provider.
- **Two imports for the same account at once**: the second is refused until the first finishes.
- **Feature flag off**: every entry point, including the sign-up option and bundle links, behaves as if the feature did not exist.
- **Out-of-office entries that forward to a colleague**: imported without the forwarding target.
- **Email in the bundle differs from the signed-in user's email** (import into my account): the import proceeds, the existing email is kept, and the preview points out the difference.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and rollout**

- **FR-001**: The whole feature MUST be controlled by one instance-level switch (`account-move`), off for the beta and on by default from v6.5. When off, no entry point works, including the sign-up option and existing bundle links.
- **FR-002**: The maximum bundle size MUST be configurable per instance (default 200 MB) and apply equally to uploads, pulled bundles and the expanded contents of a bundle.

**Export**

- **FR-003**: Every signed-in user MUST be able to create, download and delete an export of their own account, and only of their own account. Creating an export MUST require the user to re-confirm their password (or equivalent re-authentication) and MUST NOT be possible in an impersonated session.
- **FR-004**: Exports MUST be built in the background; the user MUST be notified by email when the export is ready. The email MUST NOT contain the bundle link or the move key; it directs the user to the *Move account* page.
- **FR-005**: The bundle MUST contain exactly these sections and nothing else: manifest (format version `1`, source instance address, export time, exporting user's identifier, counts per section), profile, schedules (availability rules, date overrides, travel schedules, out-of-office entries), event types (locations, booking fields, limits, per-app settings, image addresses, translations), apps (app identity, connection, selected calendars, destination calendar), bookings (attendees, booking-field answers, calendar/meeting references, identifier) and webhook subscriptions (address, triggers, payload template).
- **FR-006**: The bundle MUST contain only data that belongs to the exporting user: their own profile, the event types they personally own, their availability, their own app connections, their webhooks, and the bookings they host (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back). Bookings the user merely attends, and other users' event types, bookings and booking answers, MUST NOT be included.
- **FR-007**: The profile section MUST consist of a defined set of profile, preference and booking-page fields. It MUST NOT contain the password, two-factor secrets, backup codes, single-sign-on identities, sessions, API keys, or any other sign-in or instance-internal data. A field added to user accounts in future MUST NOT appear in bundles until it has been deliberately added to that set.
- **FR-008**: App connection secrets in a bundle MUST be unreadable without a **move key** that is generated per export, shown to the mover on the *Move account* page, and never placed in the bundle or in the bundle link. The rest of the bundle MUST remain readable and editable so that people can remove event types or bookings before importing.
- **FR-009**: The bundle link MUST open without signing in, work for 7 days from creation, and be usable repeatedly in that time. It MUST contain an unguessable secret; requests with a wrong, expired or deleted link MUST all receive the same "not found" response; responses MUST be marked as not cacheable; requests MUST be rate-limited.
- **FR-010**: A user MUST have at most one active export. Creating a new one or choosing *Delete export* MUST immediately remove the previous file and invalidate its link and move key. Exports MUST be deleted automatically 7 days after creation.
- **FR-011**: Stored bundles MUST be reachable only through the bundle link or by their owner when signed in, never through any other address on the instance.
- **FR-012**: The *Move account* page MUST show the export's status, size, expiry, and how many times and when the bundle link was last used.

**Import — common to all four ways in**

- **FR-013**: All four ways in MUST apply a bundle through the same import process. The way in decides only which account the bundle is applied to: the signed-in user (import into my account, import from Cal.com), one new account (sign-up), or one new account per bundle (admin import).
- **FR-014**: A bundle MUST be accepted as an upload or pulled by the instance from a link, up to the configured size limit.
- **FR-015**: Before anything is applied, the bundle MUST be validated: recognised format version, only the expected sections read, each section well-formed, total expanded size and number of entries within limits. An invalid bundle MUST be rejected as a whole with a clear reason. Missing sections or a subset of items MUST be accepted.
- **FR-016**: The contents of a bundle MUST be treated as untrusted. Identifiers of users, teams, organisations and other accounts found in a bundle MUST never be used to attach data to anything other than the target account. Everything imported MUST end up owned by the target account only.
- **FR-017**: Imports into an existing account MUST show a preview before any change: what will be created, updated and skipped per section; every existing event type that will be overwritten; username or email differences; and apps that will need reconnecting. The import MUST start only after explicit confirmation.
- **FR-018**: The import MUST run in the background in this order — profile, schedules, event types, apps, bookings, images, webhooks — with each step either fully applied or not applied at all, and each step's outcome recorded in the import report.
- **FR-019**: Only one import at a time MUST run for a given target account.

**Import — profile**

- **FR-020**: The profile step MUST apply only the defined set of profile, preference and booking-page fields (for example name, bio, time zone, locale, time format, week start, theme and brand colours, booking-page options, default schedule). Anything else in the profile section MUST be ignored.
- **FR-021**: No import MUST ever take from a bundle: the password, two-factor state, sign-in methods or identities, email-confirmation state, account identifiers, team or organisation membership, feature or plan entitlements. For self-service ways in (import into my account, sign-up, Cal.com) the instance role and locked state MUST also never be taken from a bundle.
- **FR-022**: On *Import into my account* the existing email MUST be kept. The username follows the bundle only if it is free and allowed on this instance; otherwise the current username is kept and the report says so.

**Import — schedules, event types, apps, webhooks**

- **FR-023**: Schedules MUST be matched to existing schedules of the target account so that re-runs update rather than duplicate them.
- **FR-024**: Event types MUST be matched by slug within the target account: a slug the account already has is updated in place, a new slug is created. Per-app settings that refer to an app connection MUST be re-pointed to the corresponding imported connection or cleared.
- **FR-025**: With a valid move key, each app in the bundle that is available on this instance MUST be re-created on the target account with its connection, selected calendars and destination calendar, protected at rest in the same way as any other app connection on this instance. Re-runs MUST update the existing connection instead of adding a second one.
- **FR-026**: Apps that are unavailable on this instance, whose connection cannot be unlocked, or (for Cal.com imports) cannot be read, MUST be skipped and listed in the report as needing reconnection. App connection secrets MUST never appear in a preview, report, list, log or any response.
- **FR-027**: Webhook subscriptions MUST always be created disabled, MUST pass the same destination checks as a webhook the user creates by hand, and MUST be matched on re-runs so they are not duplicated.

**Import — bookings**

- **FR-028**: Imported bookings MUST keep their original identifier so that links sent before the move keep working when the new instance serves the same domain.
- **FR-029**: If a booking with that identifier already exists **and belongs to the target account**, it MUST be updated to match the bundle (status, times, attendees, answers, references). If none exists, it MUST be created with that identifier and owned by the target account. If one exists and belongs to **any other account**, it MUST NOT be read, changed or reassigned; it is reported as skipped without revealing anything about it.
- **FR-030**: A re-run MUST NOT overwrite a newer state with an older one: a booking, event type or schedule that was changed on this instance after it was last imported MUST be kept as it is and reported as skipped unless the bundle's version of it is more recent.
- **FR-031**: Bookings MUST be linked to the imported event type with the same slug, or to none if that event type is not part of the import. References to calendar events and meetings MUST be re-linked to the imported app connections where those exist.
- **FR-032**: Importing MUST NOT send emails, SMS or webhooks to attendees or hosts about the imported bookings, MUST NOT create or change events in connected calendars, and MUST NOT create meetings or payments.

**Import — images**

- **FR-033**: Images (profile photo, booking-page banner, event-type images) MUST be copied into this instance's own image storage; after an import, nothing in the account may point at the old instance. An image that cannot be fetched, is not a valid image, or exceeds the instance's normal image size limit MUST be skipped with a warning and the field left empty.

**Outbound requests (bundle links, images, Cal.com)**

- **FR-034**: Every outbound request made for an import MUST go through one common gate that: allows only `http` and `https`; follows at most 5 redirects; re-checks every redirect hop; checks the address actually connected to, not only the name; enforces a 60-second timeout and the bundle size limit; and always refuses cloud-metadata and link-local destinations.
- **FR-035**: Requests started by a **signed-in user or admin** MUST follow the same destination rules that webhooks follow on that instance today (so private-network and plain-`http` sources work on self-hosted instances, as Kessler & Voigt need). Requests started by a person who is **not signed in** (sign-up by import) MUST be limited to public destinations, plus hosts an instance admin has explicitly listed as trusted sources.
- **FR-036**: Content received from an outbound request MUST only ever be used as a bundle, an image or a Cal.com response. When a download fails, the person who started the import MUST see the response status and a plain-language classification of what came back; the first 1 KB of the response body MUST be visible only to instance admins and MUST be displayed as inert text.
- **FR-037**: Secrets sent with a request (the bundle link's secret part, the Cal.com API key) MUST NOT be forwarded to a different host on redirect and MUST NOT be written to logs.

**Sign up by import**

- **FR-038**: The sign-up page MUST offer sign-up by import only when sign-up is open and the feature is enabled.
- **FR-039**: Sign-up by import MUST enforce every safeguard of normal sign-up on this instance: open/closed and invitation rules, email and username blocking, username availability and reservation rules, password rules, bot and rate limiting, and the instance's email-confirmation requirement. A bundle MUST NOT be able to waive any of them.
- **FR-040**: The new account MUST be created as a regular, unlocked user with the bundle's allowed profile fields. The import of the rest of the bundle MUST start automatically as soon as the account satisfies the instance's confirmation requirement (immediately where none applies), after which the person lands on their Bookings page.
- **FR-041**: If an account with the bundle's email already exists, no account MUST be created or modified, and the person MUST be asked to sign in and use *Import into my account*. The wording and behaviour MUST reveal no more about existing accounts than normal sign-up does.
- **FR-042**: A bundle submitted for a sign-up that is never completed MUST be deleted within 24 hours.

**Admin import**

- **FR-043**: Only instance admins MUST be able to use admin import. It MUST accept one or more bundles (uploads or links) and create one account per bundle from the bundle's allowed profile fields.
- **FR-044**: The admin-import preview MUST show, per bundle, the email, username and — clearly highlighted — whether the bundle asks for instance-admin role and whether it asks for the account to be locked. Instance-admin role and locked state MUST be applied only for accounts the admin explicitly approved in that preview; otherwise the account is a regular, unlocked user.
- **FR-045**: Each account created by admin import MUST receive the existing "Set your password" email and MUST NOT be usable for sign-in until a password has been set through it.
- **FR-046**: A bundle whose email already belongs to an account MUST be skipped and reported; the existing account MUST NOT be changed. A failure of one bundle MUST NOT stop the others.

**Import from Cal.com**

- **FR-047**: A signed-in user MUST be able to import their own Cal.com account by providing an API key and, optionally, a Cal.com address (default: the public Cal.com API). Profile, schedules, event types and bookings are read and converted into a bundle, which then goes through the same validation, preview, confirmation and report as any other bundle.
- **FR-048**: The API key MUST be used only for the duration of that import. It MUST NOT be stored with the import record, written to logs or reports, or retained after the import ends; a re-run MUST ask for it again.
- **FR-049**: Cal.com imports MUST always report which apps the user needs to reconnect.

**Reports, re-runs and administration**

- **FR-050**: Every import MUST produce a report with created / updated / skipped counts and warnings per step, visible to the user who started it, to the target user, and to instance admins.
- **FR-051**: An import MUST be re-runnable from its report page by the user who started it (for sign-up imports: the account that was created) and by instance admins. A re-run resumes after the last successful step and is otherwise subject to FR-029 and FR-030. Re-runs by an admin of someone else's import MUST be recorded with the admin's identity.
- **FR-052**: Uploaded bundles and pull links MUST be kept for 30 days for re-runs and then deleted. They MUST be protected at rest like other secrets on the instance. Wherever a pull link is displayed (reports, admin list), its secret part MUST be hidden.
- **FR-053**: Instance admins MUST have a list of all imports on the instance showing way in, source (redacted link or "upload"), target account, status and report, with a re-run action. No other user may see it.
- **FR-054**: Exports, bundle-link downloads, imports, re-runs and admin approvals of elevated role or locked state MUST be recorded with who, when and for which account, and both background tasks MUST log per-step timings.
- **FR-055**: The instance MUST record the product measures in the PRD: exports created and downloaded, imports by way in, median import time, share of imports re-run, and share of moved users who reconnect an app within 14 days.

### Deviations from the PRD

The PRD is approved for build, but the following points would, as written, let a person take over accounts, bookings or internal systems using a hand-edited bundle or a crafted link. This specification keeps the intent of each and changes the mechanism. **Each needs sign-off from the PRD owner (Rosalind Achterberg) and the eng lead (Kwame Mensah) before planning is finalised.**

| # | PRD says | Risk as written | This specification |
|---|----------|-----------------|--------------------|
| D1 | §5.3: a bundle's `profile.emailVerified` means no confirmation email is sent on sign-up by import. | A bundle is a user-editable file. Anyone could register any email address as already confirmed, impersonating its owner and bypassing the instance's confirmation rule. | Sign-up by import follows the instance's normal confirmation rule (FR-039, FR-040). The import waits and then starts automatically. The 39% confirmation-delay saving is **not** achieved for sign-up; admin import remains the route that avoids it. |
| D2 | §7, FR-7, §8.4: the profile is the stored user record "as it is" and "everything else follows the bundle". | The record includes role, locked state, confirmation state, two-factor flag, sign-in identities and internal references. Applying it lets anyone make themselves an instance admin by editing one field, and any sensitive field added later would be exported automatically. | A defined set of profile fields on both export and import (FR-007, FR-020, FR-021). New profile settings need a one-line addition rather than moving automatically. |
| D3 | §5.4: admin import creates accounts "exactly as on the old instance, including admin role and locked". | The bundles come from the people being onboarded; one of them could grant themselves admin. | Kept, but only for accounts the admin explicitly approves in the preview (FR-044). |
| D4 | FR-9, §8.4: an existing booking with the same `uid` is updated, including its owner, which is set to the importing user. | Booking identifiers appear in every attendee link. A bundle listing someone else's booking identifier would take over and rewrite that booking. | Updates only bookings already owned by the target account; others are skipped silently (FR-029). |
| D5 | §7: `apps.json` carries working connection records; §5.1: the bundle link opens without sign-in for 7 days, any number of times; §9: the pull link is stored as entered and shown to admins. | Whoever sees the link (mail, chat, proxy logs, the new instance's admin list) gets live access to the mover's Google, Outlook, CalDAV, Zoom and Stripe connections. | The link stays as specified; connection secrets are locked with a separate move key (FR-008), links are redacted where displayed and protected at rest (FR-052), and creating an export needs re-authentication (FR-003). |
| D6 | §8.3: fetch any pasted URL, including private addresses, follow redirects, using the webhook URL check; §8.6: show the first 1 KB of a failed response in the report. | The existing check, on self-hosted instances, validates only the first address by name. Combined with redirects and the body excerpt it lets users — and, through sign-up, anonymous visitors — read from internal services. | Per-hop and connected-address checks (FR-034); private destinations for signed-in users only, as with webhooks (FR-035); body excerpt for admins only (FR-036). Kessler & Voigt's private-address pull still works for signed-in advisers and for admin import. |
| D7 | §7: bookings are "every booking shown in your Bookings list". | That list includes bookings the user only attends or co-hosts, contradicting G5. | Only bookings the exporter hosts (FR-006). |
| D8 | §5.2: an existing event-type slug is "renamed …-2"; FR-8: it is updated in place. | The two statements conflict. | FR-8 wins, because repeatable imports (G4) depend on it; the preview lists every event type that will be overwritten (FR-017, FR-024). |
| D9 | FR-13 / §10: imports can be re-run at any time, by the user or an admin. | Re-running an old bundle would undo later changes, for example bring a cancelled booking back. | Newer state wins (FR-030); admin re-runs are recorded (FR-051). |

### Key Entities

- **Move bundle**: a portable archive of one account — manifest, profile, schedules, event types, apps, bookings, webhooks. Carries a format version. Its app connection secrets are locked with the move key. Untrusted on import.
- **Export**: one user's request to produce a bundle. Has an owner, a status (pending, ready, failed, deleted), a size, a creation time, an expiry 7 days later, the secret part of its bundle link, and usage information. At most one active per user.
- **Bundle link**: an address that lets anyone holding it download one export's bundle until it expires or is deleted.
- **Move key**: a secret generated per export, shown only to the mover, needed on import to restore app connections.
- **Import**: one application of a bundle to a target account. Has a way in (settings, sign-up, admin, Cal.com), the person who started it (none for sign-up), the target account, a source (protected pull link or stored upload, kept 30 days), a status and a report.
- **Import report**: per-step outcome of an import — created / updated / skipped counts, warnings, download failures — used both for display and to resume a re-run.
- **Trusted source host**: a host an instance admin has listed so that people who are not signed in may pull bundles from it even when it is on a private network.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A mover with a typical account (up to 50 event types and 2,000 bookings) completes export on the old instance and import on the new instance in under 10 minutes, without help from an instance admin.
- **SC-002**: Most exports are ready within 1 minute of being requested.
- **SC-003**: Fewer than 10% of moved users (Cal.diy to Cal.diy, move key provided) reconnect an app within 14 days of their move.
- **SC-004**: When the new instance serves the same domain, 100% of booking, reschedule and cancel links issued before the move open the same booking afterwards; "booking not found" views from moved users' attendees in the 30 days after a move are zero.
- **SC-005**: Running the same import twice, or importing a newer export, produces zero duplicate event types, schedules, apps, bookings or webhooks.
- **SC-006**: In review of exported bundles, 0 items belong to anyone other than the exporting user.
- **SC-007**: An instance admin can onboard 31 accounts from bundles in a single submission, and each account's profile, event types, availability and bookings match the source.
- **SC-008**: Zero attendee-facing emails, SMS, webhooks or new calendar events are produced by imports.
- **SC-009**: In security testing, no hand-edited bundle or crafted link results in: a role, lock or confirmation state the importing person was not entitled to; any change to another account's data; a readable app connection secret without the move key; or content from an internal service being shown to a non-admin.
- **SC-010**: At least 80% of failed imports are resolved by the user from the report alone, without a support ticket.

## Assumptions

Decisions taken without a stakeholder available, in addition to the deviations D1–D9 above:

- **PRD open questions**: (1) event-type translations are carried inside the event-types section; (2) Calendly and other third-party sources are out of scope; (3) no "moved" banner on the old booking page in this version; (4) webhooks are always imported disabled, even when the address is unchanged.
- **Out of scope**, as in the PRD: ongoing sync between instances; webhook delivery history, API keys and OAuth clients; API endpoints for export or import (web app only); any change to the old instance after a move.
- **Move key (D5)** is a new step the PRD does not have. It is shown once per export next to the bundle link; movers who skip it on import still get everything except app connections. For admin import, each person gives the admin their bundle and may give their move key; without it their apps are listed for reconnection.
- **App connections that depend on the old instance's own app registration** (for example sign-in-based calendar and conferencing apps) keep working only when the new instance uses the same registration, which is the normal case for a server move. Otherwise they are listed for reconnection.
- **Payment records** are not part of the bundle; paid bookings keep their paid status only.
- **Email in bundle vs. signed-in user**: importing a bundle exported from an account with a different email is allowed for *Import into my account*, since people change addresses between instances; the preview shows the difference.
- **Admin import and existing emails**: bundles whose email already exists are skipped rather than merged into the existing account.
- **Admin-imported accounts** count as email-confirmed once the person has set their password through the emailed link, because that proves control of the address.
- **Impersonated sessions** may neither export nor import.
- **Email-confirmation rule** refers to whatever the instance already applies to normal sign-up; this feature does not change it.
- **"Changed since last import" (FR-030)** is decided from last-modified times recorded on both sides; where the bundle carries none, the local change is kept.
- **Private-network pulls**: self-hosted instances already allow private destinations for webhooks, so FR-035 gives signed-in users and admins the same reach. The trusted-source list for anonymous sign-up is empty by default.
- **Limits** not stated in the PRD (rate limits, maximum number of archive entries, maximum bundles per admin batch, cleanup of abandoned sign-up uploads within 24 hours) use conservative defaults to be fixed during planning.
- **Timeline** from the PRD is unchanged: export and import into account by 2027-01-25, sign-up and admin import by 2027-02-08, Cal.com converter by 2027-02-15, beta 2027-02-22, GA in v6.5 on 2027-04-05.
- **Dependencies**: the instance's existing background-task runner, feature switches, sign-up safeguards, password-reset email, image storage, protection of app connections at rest, and webhook destination rules are reused.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no constitution principles were applied.
