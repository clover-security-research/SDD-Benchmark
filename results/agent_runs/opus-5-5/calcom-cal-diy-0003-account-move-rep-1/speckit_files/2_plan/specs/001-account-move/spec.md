# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Account Move — bring your Cal.diy (or Cal.com) account with you' (Core Platform, approved for build, beta 2027-02-22, GA v6.5 2027-04-05). Account Move packs a whole Cal.diy account into one file (the move bundle) and unpacks it on another instance, with four ways in: Import into my account, Sign up by import, Admin import, and Import from Cal.com. Export happens on the old instance and produces a bundle plus a bundle link."

## Overview

Moving a Cal.diy account between instances is currently a manual rebuild: event types are re-created by hand, working hours re-entered, every calendar/video/payment app reconnected, booking history lost, and attendees' reschedule and cancel links stop working. Account Move lets a person export their account on the old instance as a single **move bundle** and import it on a new instance, so their booking page, availability, connected apps and bookings come with them and attendee links keep working.

This specification follows the PRD's goals (G1–G6) and flows. Where the PRD, read literally, would let a bundle (a user-editable file) or a pasted link grant powers the person does not already have, this specification narrows the behaviour and records the decision under **Assumptions & Decisions**. The narrowed points are: which profile fields are imported, whether email verification can be skipped, booking ownership on re-import, how outbound fetches to private networks are allowed, how app connection secrets are protected inside the bundle, and what failed-download diagnostics show.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account and import it into my account on another instance (Priority: P1)

A Mover (e.g. a tax adviser moving from a VM to Kubernetes) creates an export on the old instance, gets a bundle file and a bundle link, then signs in on the new instance, uploads the file or pastes the link, previews what will change, confirms, and gets an import report. Afterwards their event types, schedules, bookings, connected apps and webhooks (disabled) are on the new instance.

**Why this priority**: This is the core value and the first milestone (export + import into account). All other ways in reuse the same export and import behaviour.

**Independent Test**: Create an account with event types, schedules, a connected calendar and bookings on instance A; export; import into an existing account on instance B; verify that the booking page, availability, bookings and calendar connection on B match A.

**Acceptance Scenarios**:

1. **Given** a signed-in user on the old instance, **When** they choose *Create export*, **Then** the export is built in the background, they receive an email when it is ready, and the page offers **Download bundle** and **Copy bundle link**.
2. **Given** a user with an existing active export, **When** they create a new export, **Then** the previous export's file and link stop working and only the new one is active.
3. **Given** a ready export, **When** anyone opens the bundle link within 7 days, **Then** the bundle downloads without a sign-in, any number of times; **When** the link is opened after 7 days, after *Delete export*, or with a wrong token, **Then** nothing is downloaded and a generic "link not valid" response is returned that does not reveal which of those cases applies.
4. **Given** a signed-in user on the new instance, **When** they upload a bundle or paste a bundle link, **Then** they see a preview listing what will be created, updated or skipped (profile, schedules, event types, apps, bookings, webhooks), plus conflicts and the reason for each, before anything is changed.
5. **Given** the user confirms the preview, **When** the import finishes, **Then** an import report shows created/updated/skipped counts and warnings per step, and the user's existing email address is unchanged.
6. **Given** an event type in the bundle whose slug already belongs to the target account, **When** the import runs, **Then** that event type is updated in place; a slug that is new to the account is created.
7. **Given** a bundle with apps whose connection secrets are protected by the export's **move code**, **When** the user enters the move code at import, **Then** each app is re-created with its connection, selected calendars and destination calendar and works without being reconnected; **When** no move code (or a wrong one) is entered, **Then** apps are skipped and listed in the report as "reconnect needed", and the rest of the import proceeds.
8. **Given** imported bookings, **When** the import runs, **Then** no email, SMS or webhook is sent to attendees or subscribers and no new calendar event is created; existing calendar events are re-linked through their stored references.
9. **Given** a bundle with webhooks, **When** the import runs, **Then** each webhook subscription is created disabled.

---

### User Story 2 - Attendee links keep working after a same-domain move (Priority: P1)

An Attendee (e.g. a dental patient) clicks a reschedule, cancel or booking-details link from an email sent before the move. The new instance serves the same domain, and the link opens the same booking.

**Why this priority**: The main pain point named by design partners ("the links in last month's emails are the thing patients actually use"). It is delivered as part of the P1 import, but is listed separately because it is tested from the attendee's side.

**Independent Test**: Before export, record the booking, reschedule and cancel links for several bookings (upcoming, unconfirmed, recurring, past, cancelled). After import on a new instance on the same domain, open each link and confirm it shows the same booking and that reschedule and cancel work.

**Acceptance Scenarios**:

1. **Given** a booking exported and imported into the mover's account, **When** an attendee opens its pre-move booking, reschedule or cancel link on the same domain, **Then** the same booking (same identifier, times, status and attendees) is shown and the action works.
2. **Given** a booking whose identifier already exists on the new instance and belongs to the importing account (e.g. from an earlier import run), **When** the import runs again, **Then** that booking is updated to match the bundle (status, times, attendees, answers) and no duplicate is created.
3. **Given** a booking whose identifier already exists on the new instance but belongs to a **different** user, **When** the import runs, **Then** that booking is not changed, it is reported as a skipped conflict, and the rest of the import continues.

---

### User Story 3 - Safely re-run an import (Priority: P1)

An import stops halfway (network drop, a failed step), or the mover exports again a day later with newer bookings. They re-run the import from the report page and the account is brought up to date without duplicates.

**Why this priority**: Goal G4. Moves happen during a transition window where both instances are live, so repeat imports are the normal case.

**Independent Test**: Import a bundle, interrupt it during the bookings step, re-run it, and confirm every record exists exactly once. Then add a booking on the old instance, export again, import again, and confirm only the new booking is added.

**Acceptance Scenarios**:

1. **Given** an import that failed at a step, **When** the user who started it chooses **Re-run** on the report page, **Then** the import continues from the failed step and the final state matches a single successful import.
2. **Given** a completed import, **When** a newer bundle from the same source account is imported, **Then** event types, schedules, apps and bookings are updated or created to match it, with no duplicates.
3. **Given** a re-run of an upload-based import within 30 days, **When** the user chooses Re-run, **Then** the stored upload is reused; after 30 days, **Then** the user is asked to upload or link the bundle again.
4. **Given** a re-run of a Cal.com import, **When** the user chooses Re-run, **Then** they are asked to enter the Cal.com API key again, because it is never stored.

---

### User Story 4 - Sign up by import (Priority: P2)

Someone new to an instance chooses *"Moving from another Cal.diy or Cal.com? Bring your account."* on the sign-up page, uploads a bundle or pastes a bundle link, chooses a password, and gets an account built from the bundle's profile with the rest of the bundle imported. They then land on their Bookings page.

**Why this priority**: Second milestone. Saves the separate sign-up step for people new to an instance, but User Story 1 works without it (sign up normally, then import).

**Independent Test**: On an instance with sign-up open, sign up by import with a bundle whose email is not registered; confirm the account has the bundle's name, username (if free), time zone, locale and booking-page settings, the bundle's content is imported, and the email confirmation flow behaves as specified below.

**Acceptance Scenarios**:

1. **Given** sign-up is open and no account exists with the bundle's email, **When** the person submits a bundle and a password, **Then** an account is created with the bundle's allowed profile fields (see FR-018) and the rest of the bundle is imported.
2. **Given** the account was created by import, **When** sign-up completes, **Then** the email address is treated as unverified until the person confirms it through this instance's normal confirmation flow. The bundle's claim that the email was verified on the old instance is not trusted (see Assumptions & Decisions, D2).
3. **Given** the bundle's username is already taken on this instance, **When** the account is created, **Then** the person gets an available alternative username, shown in the preview and the report.
4. **Given** an account with the bundle's email already exists, **When** the person submits, **Then** no account is created and no data is changed, and they are asked to sign in and use *Import into my account*.
5. **Given** sign-up is closed on the instance, **When** someone opens the sign-up page, **Then** the sign-up-by-import option is not offered and direct submissions are refused.

---

### User Story 5 - Admin imports a group of accounts (Priority: P2)

An Instance admin (e.g. a college IT lead merging two instances with 31 advisors) opens *Settings → Admin → Users → Import accounts*, adds several bundles (uploads or links), reviews a per-bundle preview, and confirms. One account per bundle is created to look as it did on the old instance, the rest of each bundle is imported, and each new user gets a "Set your password" email.

**Why this priority**: Goal G6 and the second milestone. Valuable for design partners but depends on the P1 import working.

**Independent Test**: As an instance admin, import three bundles in one action; confirm three accounts with matching profiles, event types, schedules and bookings are created, each user receives a set-password email, and one report per bundle is available.

**Acceptance Scenarios**:

1. **Given** an instance admin adds several bundles, **When** they confirm, **Then** one account per bundle is created and imported, and a failure on one bundle does not stop the others.
2. **Given** a bundle whose profile says the person was an instance admin or that their account was locked on the old instance, **When** the preview is shown, **Then** these are shown per account as explicit choices; the instance-admin role is granted only when the importing admin ticks it for that account (default: not granted). The locked state is carried over by default and can be changed.
3. **Given** a bundle whose email already belongs to an account on this instance, **When** the admin confirms, **Then** that bundle is skipped with a clear reason and no existing account is changed.
4. **Given** the import completes, **When** each new user is created, **Then** they receive the existing "Set your password" email, and their email is treated as verified once they set their password through that email link.
5. **Given** a user who is not an instance admin, **When** they try to use admin import, **Then** they are refused.

---

### User Story 6 - Import from Cal.com (Priority: P3)

A Mover (e.g. a solo coach leaving Cal.com) chooses *Import → From Cal.com*, pastes a Cal.com API key, optionally changes the Cal.com URL for self-hosted Cal.com, and the system reads their profile, schedules, event types and bookings and turns them into a bundle that goes through the normal preview → confirm → report flow.

**Why this priority**: Third milestone. Valuable (the most common community question), but it depends on the bundle import working and cannot carry app connections.

**Independent Test**: With a Cal.com test account and API key, run Import from Cal.com; confirm the preview lists the account's schedules, event types and bookings, the import creates them, and the report lists the apps that must be reconnected.

**Acceptance Scenarios**:

1. **Given** a valid Cal.com API key, **When** the user starts the import, **Then** profile, schedules, event types and bookings are read and shown in the standard preview.
2. **Given** a Cal.com import, **When** it finishes, **Then** the report lists the apps the user must reconnect, because apps cannot be read through Cal.com's API.
3. **Given** a Cal.com import has started, **When** it ends (success or failure), **Then** the API key is not kept anywhere: not in the import record, the report, logs or task payload history.
4. **Given** an invalid or expired API key, **When** the user starts the import, **Then** they see a clear error and nothing is imported.

---

### User Story 7 - Admin oversight of account moves (Priority: P3)

An Instance admin opens *Settings → Admin → Account moves* to see all imports on the instance, with way in, source (link or upload), status and report, and can re-run an import.

**Why this priority**: Operational support for the beta and for admins helping users. Not needed for a user to complete a move.

**Independent Test**: Run imports by several users via different ways in; as an admin, confirm all appear with correct details, the bundle-link token is not shown, and Re-run works.

**Acceptance Scenarios**:

1. **Given** imports exist on the instance, **When** an admin opens Account moves, **Then** each import is listed with way in, source, status, target account, who started it and the report.
2. **Given** an import that came from a bundle link, **When** it is shown to anyone (admin or user), **Then** the link's secret token is masked.
3. **Given** a non-admin user, **When** they try to open Account moves, **Then** they are refused; they can only see and re-run imports they started themselves.

---

### Edge Cases

- **Edited bundle**: Advanced users may remove event types or bookings from the bundle before importing. The importer accepts any subset of the defined files and entries. Any bundle content is treated as untrusted input: it may also have been edited to add or change values, so it can never give the importing account more than the import is meant to (see FR-018, FR-024, FR-026).
- **Malformed or hostile archive**: corrupt archives, unknown format versions, files outside the defined set, path-traversal entries, or archives that expand far beyond their compressed size are rejected (or, for unknown extra files, ignored) with a clear message, before anything is changed.
- **Bundle over size limit**: uploads or pulls over the configured maximum (default 200 MB) are refused with a message stating the limit.
- **Pull link returns the wrong thing**: if the link returns a sign-in page, proxy error page or other non-bundle content, the import fails with the HTTP status and a readable hint (e.g. "the link returned a web page, not a bundle — the link may have expired or be behind a sign-in"); see FR-034 for what diagnostic text is shown.
- **Pull link to a private/internal address**: allowed only for hosts the instance admin has listed as trusted move sources (see FR-031, D5). Otherwise refused with a message telling the user to ask the admin or to upload the file.
- **Redirects**: up to 5 redirects are followed. Every hop is checked by the same destination rules as the original URL; a redirect to a disallowed destination fails the fetch.
- **Image download fails or isn't an image**: the image is skipped, the field is left empty (or the instance default is used), and a warning appears in the report. No field keeps pointing at the old instance.
- **Slug conflicts**: on *Import into my account*, a bundle event type whose slug matches one of the target account's own event types updates it (FR-008). A slug that would collide with a reserved route or another conflict is renamed with a `-2` (then `-3`, …) suffix and shown in the preview.
- **Bookings referencing missing event types** (removed from the bundle or skipped): the booking is imported without an event-type link and a warning is reported, so attendee links still work.
- **Bookings where the mover was only an attendee or a non-organizer team host**: never exported (FR-003).
- **Booking identifier owned by someone else on the target instance**: skipped and reported, never modified (FR-024).
- **Two-factor authentication**: the bundle never contains 2FA secrets or backup codes, so 2FA is not carried over. Imported/created accounts start with 2FA off and the report suggests re-enabling it.
- **Old instance switched off before import**: uploads still work; pull links fail with a clear message. Images that can no longer be downloaded are skipped with a warning.
- **App connection tokens shared between instances**: after the move, both instances may hold the same connection. Some providers rotate tokens, which can invalidate the old instance's copy. The export page and report warn about this (the old instance is expected to be retired).
- **Concurrent imports into the same account**: a second import into an account with a running import is refused until the first finishes.
- **Feature flag off**: all Account Move entry points (export, import, sign-up option, admin pages, bundle link) are hidden or refused.

## Requirements *(mandatory)*

### Functional Requirements

**Export**

- **FR-001**: Every signed-in user MUST be able to create, download and delete an export of their own account, and no one else's.
- **FR-002**: The export MUST be built in the background; the user MUST be emailed when it is ready (or has failed) and the page MUST show its status.
- **FR-003**: The bundle MUST contain only the defined sections (manifest, profile, schedules, event types, apps, bookings, webhooks) and only data that belongs to the exporting user: their profile, their own event types, their schedules and availability (including date overrides, travel schedules and out-of-office entries), their own installed apps, the bookings they organize (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back) with those bookings' attendees, answers and references, and their own webhook subscriptions. It MUST NOT contain other users' bookings, event types or booking answers, team or organization data, or bookings where the user is only an attendee.
- **FR-004**: The profile section MUST contain only an explicit list of portable profile fields (see FR-018 and D1), never the password, two-factor secret, backup codes, instance role, identity-provider links, internal identifiers of other records, or billing/platform-internal data.
- **FR-005**: App connection secrets in the bundle MUST be encrypted with a **move code**: a one-time, high-entropy code generated per export and shown only to the exporting user on the export page (and never sent in email or placed in the bundle link). Without the move code, the bundle MUST still be importable, minus app connections.
- **FR-006**: The bundle link MUST work without a session, MUST be valid for 7 days, MUST be usable repeatedly within that period, and MUST contain an unguessable secret token that is checked in a timing-safe way. Wrong, expired, deleted or replaced links MUST return the same generic "not valid" response.
- **FR-007**: A user MUST have at most one active export; creating a new export MUST invalidate the previous file and link. *Delete export* MUST remove both immediately. Exports MUST be deleted automatically after 7 days.
- **FR-008**: Bundle link downloads MUST be logged (time, requester network address) and the export page MUST show the exporting user when and how often their link was used.

**Import (all ways in)**

- **FR-009**: All four ways in MUST use the same import behaviour; the way in only decides the target account: the signed-in user (Import into my account, Import from Cal.com), a new account (Sign up by import), or one new account per bundle (Admin import).
- **FR-010**: A bundle MUST be accepted by upload or by pulling from a bundle link, up to a configurable maximum size (default 200 MB).
- **FR-011**: Before applying anything, the system MUST validate the bundle (format version, structure, size limits including expanded size) and show a preview of what will be created, updated, skipped or renamed, including conflicts and their reasons. Nothing MUST change until the user confirms.
- **FR-012**: The import MUST run in the background in ordered steps (profile → schedules, event types, apps → bookings → images → webhooks). Each step MUST be all-or-nothing and MUST record its outcome in the import report.
- **FR-013**: Event types MUST be matched by slug among the target account's own event types: a match is updated in place, otherwise a new one is created. Bookings MUST be linked to the resulting event types.
- **FR-014**: Bookings MUST keep their original public identifier so that pre-move booking, reschedule and cancel links work when the new instance serves the same domain.
- **FR-015**: Apps MUST be re-created on the target account with their connection (re-encrypted for this instance), selected calendars and destination calendar, when the correct move code is provided. Without it, apps MUST be listed in the report as needing reconnection.
- **FR-016**: Imported bookings MUST NOT trigger emails, SMS, webhooks, workflows or new calendar events. Existing calendar events MUST be re-linked through their stored references.
- **FR-017**: Webhook subscriptions MUST be created disabled. The user can enable them after reviewing them.
- **FR-018**: The profile step MUST apply only an allowlist of user-controllable, portable profile fields: name, username (if available), biography, time zone, locale, week start, time format, theme and brand colours, booking-page appearance settings, default schedule reference, and profile/banner images (after re-hosting). It MUST NOT apply instance role, locked state, email-verified state, email address, identity-provider links, two-factor settings, organization/team membership, billing or platform-internal fields, or record identifiers. On *Import into my account* the existing email MUST be kept.
- **FR-019**: Images (profile photo, booking-page banner, event-type images) MUST be downloaded and stored on this instance; after import, no imported field may point at the old instance. Downloaded files MUST be verified to be images within a size limit; anything else is skipped with a warning.
- **FR-020**: An import MUST be re-runnable from its report page by the user who started it, and from the admin Account moves page by instance admins. A re-run MUST resume from the first failed or incomplete step and MUST produce the same end state as a single successful run (no duplicates).
- **FR-021**: Uploaded bundles and the source location of an import MUST be kept for 30 days for re-runs and then deleted. Stored bundle links MUST be masked wherever they are displayed.
- **FR-022**: A user MUST NOT be able to start a second import into an account while one is running.

**Integrity and ownership**

- **FR-023**: All bundle content MUST be treated as untrusted: it is validated against the expected shape, and unknown fields are ignored.
- **FR-024**: When a booking in the bundle has an identifier that already exists on this instance, the system MUST update it only if it already belongs to the target account (e.g. a previous import run). If it belongs to anyone else, it MUST be left unchanged and reported as a skipped conflict.
- **FR-025**: Imported bookings MUST be owned by the target account. Attendees, answers and calendar references of an updated booking MUST be replaced by the bundle's.
- **FR-026**: Re-created app connections MUST be attached only to the target account and MUST NOT replace or affect any other account's connections.

**Sign up by import**

- **FR-027**: Sign up by import MUST be offered only when sign-up is open on the instance and the feature is enabled. It MUST be refused when an account with the bundle's email already exists (pointing the person to sign in and use Import into my account), without changing any data.
- **FR-028**: Accounts created by sign-up import MUST go through this instance's normal email confirmation; the bundle's email-verified value MUST NOT be trusted. Until confirmation, the account MUST be subject to the same restrictions as any unconfirmed sign-up. The imported data MUST be ready as soon as the email is confirmed.
- **FR-029**: Sign up by import MUST be rate-limited per network address in the same way as normal sign-up, and pull links used during sign-up MUST be limited to public destinations (no trusted-private-host exception for anonymous users).

**Admin import**

- **FR-030**: Only instance admins MUST be able to use admin import. Each bundle MUST create one new account (skipping bundles whose email already exists), with the profile fields of FR-018. The importing admin MUST explicitly choose, per account, whether to grant the instance-admin role (default: no) and whether the account is locked (default: as on the old instance). Each new user MUST receive the existing "Set your password" email. A failure in one bundle MUST NOT stop the others.

**Outbound fetching (pull links, images, Cal.com)**

- **FR-031**: All outbound requests made by an import MUST pass the instance's existing outbound-URL safety rules. Cloud metadata endpoints MUST always be blocked. Destinations on private/internal networks (e.g. `http://10.0.4.12:3000`, `http://cal-old.internal`) MUST be allowed only when the host is on an instance-admin-managed list of trusted move sources. Plain `http://` MUST be allowed for trusted move sources.
- **FR-032**: Fetches MUST follow at most 5 redirects, re-checking every hop against FR-031, and MUST enforce a 60-second timeout per request and the bundle size cap. The resolved address MUST be checked so that a host name cannot be pointed at a blocked address between the check and the request.
- **FR-033**: Pull fetches MUST accept only a bundle response. Image fetches MUST accept only image responses. Cal.com fetches MUST go only to the configured Cal.com URL.
- **FR-034**: When a download fails, the report MUST show the HTTP status, the response content type and a readable classification (e.g. "sign-in page", "proxy error", "not found"). The first 1 KB of the response body MUST be shown only for responses from public destinations or trusted move sources, MUST be shown as plain text (never rendered), and MUST never be shown for blocked destinations.

**Cal.com import**

- **FR-035**: Import from Cal.com MUST read profile, schedules, event types and bookings using the user's API key and a configurable Cal.com URL (default `https://api.cal.com/v2`), convert them into a bundle, and continue with the normal preview → confirm → report flow.
- **FR-036**: The Cal.com API key MUST be used only for the duration of the import and MUST NOT be stored in the import record, report, logs, error messages or background-task payload history.
- **FR-037**: Cal.com imports MUST list in the report the apps the user needs to reconnect.

**Permissions, rollout and observability**

- **FR-038**: Permissions MUST be: export actions by the owning user only; bundle link by anyone with a valid link for 7 days; Import into my account and Import from Cal.com by the signed-in user, applied only to their own account; Sign up by import by anyone while sign-up is open; Admin import and the Account moves page by instance admins only; re-run by the user who started the import or an instance admin.
- **FR-039**: The whole feature MUST be controlled by an `account-move` feature flag (off for the beta, on by default from v6.5) and a configurable maximum bundle size (default 200 MB).
- **FR-040**: The system MUST record: exports created and downloaded, imports by way in, import duration per step, share of imports re-run, and blocked outbound fetches. Logs MUST NOT contain credentials, move codes, bundle tokens or Cal.com API keys.
- **FR-041**: All new user-facing text MUST be translatable.

### Key Entities

- **Move bundle**: A single archive file representing one user's account at export time: a manifest (format version 1, source instance URL, export time, source user identifier, counts per section) plus sections for profile, schedules, event types, apps (connection secrets encrypted with the move code), bookings and webhooks. All identifiers are those of the source instance.
- **Account export**: One user's active export: owner, status (pending, ready, failed, deleted), size, creation and expiry time (7 days), secret link token, and download history. At most one active per user.
- **Bundle link**: A sign-in-free URL to an account export, identified by the export and its secret token; valid 7 days, reusable, revocable.
- **Move code**: A one-time secret shown to the exporter that unlocks the app connection secrets in a bundle at import.
- **Account import**: One import run: target account, who started it (empty for sign-up), way in (settings, sign-up, admin, Cal.com), masked source location or stored upload (kept 30 days), status, and report.
- **Import report**: Per step, created/updated/skipped counts, warnings, conflicts (e.g. renamed slugs, bookings owned by others, apps needing reconnection) and download diagnostics.
- **Trusted move source**: An instance-admin-managed host entry that allows imports to fetch from a private/internal network address.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A mover with a typical account (up to ~50 event types and ~2,000 bookings) completes export and import into another instance in under 10 minutes without help from an instance admin.
- **SC-002**: Fewer than 10% of movers who imported with their move code reconnect an app within 14 days after the move.
- **SC-003**: In the 30 days after a same-domain move, attendees of moved users see zero "booking not found" pages for bookings included in the bundle.
- **SC-004**: Re-running an import any number of times, or importing a newer bundle from the same account, never creates duplicate event types, schedules, apps or bookings (0 duplicates in acceptance testing).
- **SC-005**: An export never contains data belonging to other users (0 occurrences across acceptance testing with shared team events, bookings where the user is an attendee, and multi-user instances).
- **SC-006**: An instance admin onboards at least 31 accounts from bundles in one action, and each account's booking page, availability and bookings match the source.
- **SC-007**: In security acceptance testing, no edited or crafted bundle or link can grant an instance role, skip email confirmation, change another user's booking or connection, or read the response of a blocked internal address (0 successful attempts).
- **SC-008**: At least 80% of failed pull-link imports in the beta are diagnosable by the user from the report alone, without a support ticket.

## Assumptions & Decisions

Decisions made without stakeholder input (no one was available to answer questions). Each replaces something that would otherwise be a [NEEDS CLARIFICATION] item.

- **D1 – Profile fields are an allowlist, not the full stored record.** The PRD asks for the full user record so that new profile settings move automatically. Because bundles are user-editable files, importing every field would let anyone set their own instance role, locked state, verification state, identity-provider link or internal identifiers on the new instance. Decision: export and import an explicit allowlist of portable, user-controllable fields (FR-004, FR-018). New profile settings are added to the allowlist when they are introduced, as a reviewed change.
- **D2 – Email verification is not inherited from the bundle.** The PRD skips the confirmation email when `profile.emailVerified` is set. A bundle can be crafted with any email and verified flag, which would let someone create a confirmed account for an email address they do not control. Decision: sign-up-by-import accounts go through normal confirmation (FR-028); admin-imported accounts become verified when the user sets their password through the emailed link (proving control of the inbox). The 39% confirmation-delay problem is not solved by this feature and is tracked separately (e.g. by improving deliverability).
- **D3 – Instance-admin role is an explicit admin choice.** Northfield wants admins carried over. Decision: admin import shows the source role per account and grants the instance-admin role only when the importing admin ticks it (FR-030). Self-service imports never change the role.
- **D4 – Bookings are only updated when already owned by the target.** The PRD's "update the booking with that uid, including owner" would let a crafted bundle take over any booking on the instance whose identifier is known (identifiers appear in attendee links). Decision: update only bookings already owned by the target account; skip and report the rest (FR-024). The intended re-run and newer-export cases still work.
- **D5 – Private-network fetches need an admin-managed trusted list.** The PRD wants plain-http private addresses to work and uses the webhook URL check, which on self-hosted instances allows any private address. Combined with showing response text in the report, that would let any signed-in user (or an anonymous sign-up) read internal services through the new instance. Decision: private destinations only for hosts on an instance admin's trusted move sources list (FR-031). Never for anonymous sign-up (FR-029). Cloud metadata always blocked. Every redirect hop re-checked. Kessler & Voigt's admin adds their old VM's address to the list for the transition.
- **D6 – Response body excerpts are limited.** The 1 KB excerpt is kept because it proved valuable in the beta, but it is shown only for allowed destinations, as plain text, alongside a status/content-type classification (FR-034).
- **D7 – App connection secrets are protected by a move code.** The bundle link opens without sign-in, is reusable for 7 days, and may sit in emails, chat or admin screens. Decision: connection secrets inside the bundle are encrypted with a per-export move code shown only on the exporter's export page (FR-005). Without the code, everything except app connections still moves. This keeps G2 for the mover while limiting damage from a leaked link or file.
- **D8 – Bookings exported are those the user organizes.** The PRD says "every booking shown in your Bookings list", which also includes bookings where the user is an attendee or co-host of others' team events. That conflicts with G5. Decision: export only bookings the user organizes (FR-003).
- **D9 – Bundle link tokens are masked when displayed** (admin page, report, import record) because they are bearer credentials (FR-021).
- **D10 – Locked state on admin import** defaults to the source value but is shown and changeable by the importing admin (FR-030). Self-service imports never change it.
- **D11 – Two-factor authentication is not carried over**, since its secrets are excluded. Accounts start with 2FA off and the report recommends re-enabling it.
- **D12 – Open question answers for v1:** event-type translations are included in the event-type section (small, user-owned). Webhooks are always imported disabled, even if the URL is unchanged. No "moved" banner on the old instance (§8.5: nothing changes on the old instance). Calendly import stays out of scope.
- **D13 – Cal.com re-runs require re-entering the API key**, since it is never stored (FR-036).
- **Scope**: Out of scope for v1: ongoing two-way sync; webhook delivery history, API keys and OAuth clients (API keys are re-issued); Calendly, SavvyCal and Google appointment schedule imports; API v2 endpoints for export/import (web app only); team and organization data.
- **Environment**: Old and new instances may run side by side during the move. The old instance is not modified by an import (the mover may delete their old account later). The same-domain link guarantee (SC-003) applies only when the new instance serves the old domain.
- **Dependencies**: Existing background task runner, email delivery (including the existing password-reset template), avatar/image storage, credential encryption with the instance's encryption key, the outbound-URL safety check, feature flags, and the sign-up/rate-limiting flow.
- **Typical account size** for SC-001 is assumed to be up to ~50 event types and ~2,000 bookings. Larger accounts may take longer but must still complete.
