# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Account Move — bring your Cal.diy (or Cal.com) account with you. Pack a whole account into one file (the move bundle) on the old instance and unpack it on another instance through four ways in: Import into my account, Sign up by import, Admin import, and Import from Cal.com." (Full PRD dated 2026-12-08, author: PM Core Platform; target beta 2027-02-22, GA v6.5 2027-04-05.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account from the old instance (Priority: P1)

A Mover signed in on their old instance opens *Settings → My account → Move account* and creates an export. A background job builds the move bundle. When it is ready, the Mover is notified and can download the bundle file or copy a bundle link. The bundle link can be pasted into the new instance so the new instance downloads the bundle itself, even when the old instance's sign-in is SSO-only or turned off.

**Why this priority**: Nothing can be imported without a bundle. Export on its own already gives users a portable, complete copy of their account.

**Independent Test**: Create an export for a user who has event types, schedules, connected apps, webhooks and bookings (including bookings where they are only an attendee and bookings of other users). Download the bundle and check that it contains exactly the documented sections, only the exporting user's own data, and no passwords, second-factor secrets or readable app secrets.

**Acceptance Scenarios**:

1. **Given** a signed-in user with the feature enabled, **When** they create an export, **Then** the export appears as "in progress", and when finished they receive a notification and the page shows **Download bundle** and **Copy bundle link**.
2. **Given** a ready export, **When** anyone opens the bundle link with the correct token within 7 days, **Then** the bundle is returned without a sign-in, and this works any number of times.
3. **Given** a ready export, **When** the bundle link is opened with a wrong or missing token, after 7 days, or after the user deleted the export, **Then** no bundle is returned and the response does not reveal whether the export exists.
4. **Given** a user with an existing ready export, **When** they create a new export, **Then** the previous export's file and link stop working.
5. **Given** a user who is an attendee on another user's booking, or a member of a team with team event types, **When** they export, **Then** the bundle contains neither that booking nor the team's event types.
6. **Given** the user creates an export, **Then** they are shown a one-time **move code** that protects app connection secrets in the bundle; the move code is not part of the bundle link and is not sent by email.

---

### User Story 2 - Import a bundle into my existing account (Priority: P1)

A Mover who already has an account on the new instance opens *Settings → My account → Import*, uploads the bundle file or pastes a bundle link, enters the move code, reviews a preview of what will be created and updated, and confirms. A background job applies the bundle and produces an import report. Afterwards their event types, availability, connected apps and booking history are present, and attendees' existing booking, reschedule and cancel links open the same bookings (when the new instance serves the same domain).

**Why this priority**: This is the core value (G1–G4) and the path every other way in reuses.

**Independent Test**: Export from one instance, import into a fresh account on a second instance, then open a pre-move booking link, check event types and schedules match, check a calendar app reports busy times without reconnecting, and re-run the import to confirm no duplicates.

**Acceptance Scenarios**:

1. **Given** a valid bundle, **When** the Mover uploads it or pastes its link, **Then** a preview lists counts of event types, schedules, bookings, apps and webhooks to be created or updated, plus any conflicts and items that will be skipped.
2. **Given** the Mover confirms the preview, **When** the import finishes, **Then** the account's profile settings, schedules, event types, apps and bookings match the bundle, the account's email address is unchanged, and the report shows per-step created/updated/skipped counts and warnings.
3. **Given** a booking in the bundle whose identifier already exists on this instance and belongs to the Mover's account, **When** the import runs, **Then** that booking is updated to match the bundle rather than duplicated.
4. **Given** a booking in the bundle whose identifier already exists on this instance and belongs to a different user, **When** the import runs, **Then** that booking is left untouched, it is not imported, and the report lists it as a conflict.
5. **Given** an event type in the bundle with a slug the Mover already uses, **When** the import runs, **Then** that event type is updated in place, and the preview showed it as "will be updated".
6. **Given** an import is running, **Then** no emails, SMS, webhooks or new calendar events are sent or created for imported bookings.
7. **Given** a completed or failed import, **When** the Mover presses **Re-run** on the report page, **Then** the import runs again from the stored bundle and finishes without creating duplicates.
8. **Given** a bundle the Mover edited by hand to remove some event types or bookings, **When** it is imported, **Then** the import accepts the subset and imports what is present.
9. **Given** a bundle whose profile section claims elevated privileges, a different identity provider, a verified email, a locked state or second-factor settings, **When** it is imported into the Mover's account, **Then** none of those attributes change on the Mover's account.
10. **Given** the Mover does not enter the move code (or enters a wrong one), **When** the import runs, **Then** everything else is imported and apps are listed in the report as "reconnect needed".

---

### User Story 3 - Sign up on a new instance from a bundle (Priority: P2)

Someone without an account on the new instance follows *"Moving from another Cal.diy or Cal.com? Bring your account."* on the sign-up page, uploads a bundle or pastes a bundle link, chooses a password, and gets an account created from the bundle's profile (name, email, username if available, time zone, locale and booking-page settings). The rest of the bundle is imported as in User Story 2.

**Why this priority**: Removes the need to create an empty account first; valuable but depends on User Story 2.

**Independent Test**: On an instance with open sign-up, sign up from a bundle and check the account and imported data; repeat with an email that already exists and with sign-up disabled.

**Acceptance Scenarios**:

1. **Given** sign-up is open and no account uses the bundle's email, **When** the person signs up from a bundle, **Then** an account is created from the bundle's profile and the rest of the bundle is imported.
2. **Given** the new account's email has not been verified on this instance, **Then** the instance's normal email-verification policy applies exactly as for a regular sign-up; an "email verified" value inside the bundle is never trusted.
3. **Given** an account with the bundle's email already exists, **When** the person tries to sign up from that bundle, **Then** no account is created or changed and they are asked to sign in and use *Import into my account*.
4. **Given** the bundle's username is already taken on this instance, **Then** the person is asked to pick a username, with an available suggestion pre-filled.
5. **Given** sign-up is disabled on the instance, **Then** the sign-up-by-import option is not offered and requests to it are refused.

---

### User Story 4 - Admin onboards a group from bundles (Priority: P2)

An Instance admin opens *Settings → Admin → Users → Import accounts*, uploads several bundles or pastes several bundle links, reviews a per-bundle preview, and confirms. For each bundle a new account is created from the bundle's profile, the rest of the bundle is imported, and each new user receives a "Set your password" email. Admins can see all imports on the instance under *Settings → Admin → Account moves* and re-run them.

**Why this priority**: Required by design partners merging instances (G6), but builds on User Stories 2 and 3.

**Independent Test**: As an admin, import three bundles (one from a former instance admin, one from a locked account, one whose email already exists) and check the outcome for each.

**Acceptance Scenarios**:

1. **Given** an admin uploads several bundles, **When** they confirm, **Then** one account per bundle is created and imported, and each new user gets a "Set your password" email.
2. **Given** a bundle whose profile says the person was an instance admin on the old instance, **Then** the preview shows this, and the new account is only made an admin if the importing admin explicitly ticks that option for that account; by default it is a regular user.
3. **Given** a bundle whose profile says the account was locked, **Then** the new account is created locked.
4. **Given** a bundle whose email already belongs to an account on this instance, **Then** that bundle is skipped with a clear reason and the other bundles still import.
5. **Given** a non-admin user, **When** they try to use admin import or the Account moves list, **Then** access is refused.
6. **Given** the Account moves list, **Then** each import shows way in, source (upload or link with its secret token hidden), status, report and a **Re-run** button.

---

### User Story 5 - Import from Cal.com (Priority: P3)

A Mover opens *Settings → My account → Import → From Cal.com*, pastes a Cal.com API key and optionally changes the Cal.com API address for self-hosted Cal.com. The system reads their profile, schedules, event types and bookings from Cal.com, turns them into a bundle, and continues with the preview of User Story 2. Apps cannot be read from Cal.com, so the report lists the apps to reconnect.

**Why this priority**: Large demand (most common community question) but independent of the Cal.diy-to-Cal.diy path and latest milestone.

**Independent Test**: Import from a Cal.com account with event types and bookings; check the preview, the imported data, the "reconnect these apps" list, and that the API key is not stored anywhere afterwards.

**Acceptance Scenarios**:

1. **Given** a valid Cal.com API key, **When** the Mover starts the import, **Then** a preview is shown built from their Cal.com data.
2. **Given** an invalid key or unreachable Cal.com address, **Then** the Mover sees the error with the HTTP status and a short excerpt of the response.
3. **Given** the import has finished or failed, **Then** the API key is not retained anywhere on the instance (data, logs or report).
4. **Given** a completed Cal.com import, **When** the Mover re-runs it, **Then** the stored converted bundle is re-applied; fetching newer Cal.com data requires starting a new Cal.com import with the key.

---

### Edge Cases

- **Import stops halfway** (server restart, failed step): the report shows which steps finished; re-run continues and produces no duplicates.
- **Newer export a day later**: re-importing updates existing bookings and event types and adds new ones; nothing is duplicated. Items deleted from the newer bundle are not deleted on the new instance.
- **Bundle link returns an SSO login page or proxy error**: the import fails with the HTTP status and a short excerpt (at most 1 KB) of the response so the Mover can see what happened.
- **Bundle link points at a private/internal address** (e.g. old VM on the internal network): allowed only on self-hosted instances under the same outbound URL rules used for webhooks; cloud-metadata addresses are always refused. Each redirect target (up to 5) is checked by the same rules as the original address.
- **Bundle too large**: files or downloads above the configured maximum (default 200 MB), or whose unpacked contents exceed the maximum, are refused before any data is applied.
- **Malformed, unknown-version or tampered bundle**: refused with a clear message, or the individual invalid items are skipped and listed in the report; unknown extra files in the bundle are ignored.
- **Image URL unreachable** (old instance already switched off): the image is skipped with a warning; the rest of the import succeeds. Non-image responses are refused.
- **Event type in the bundle references a team, other hosts or other owners**: those references are dropped; the event type is imported as a personal event type of the target account.
- **Booking whose event type was removed from the bundle**: the booking is imported without an event type link.
- **App type not installed/enabled on the new instance**: the app is skipped and listed as "not available on this instance".
- **Two imports for the same account started at once**: only one runs at a time; the second is refused or queued.
- **Expired bundle link on re-run**: the stored copy of the bundle from the first download is used if it is still within its retention period; otherwise the Mover is asked for a new link.
- **Feature flag turned off**: all entry points are hidden and requests to them are refused; existing bundle links stop working.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and configuration**

- **FR-001**: The whole feature MUST be controlled by an instance-wide feature flag (`account-move`), off by default for the beta and on by default from GA.
- **FR-002**: The maximum bundle size MUST be configurable by the instance operator, with a default of 200 MB.

**Export**

- **FR-003**: Every signed-in user MUST be able to create, download and delete an export of their own account, and of no other account.
- **FR-004**: The bundle MUST contain only these sections: manifest, profile, schedules, event types, apps, bookings and webhooks (as described in Key Entities), and nothing else.
- **FR-005**: The bundle MUST contain only data that belongs to the exporting user: their profile, their personal event types, their schedules and out-of-office entries, their personal app connections, their webhook subscriptions, and bookings they organize. It MUST NOT contain bookings where they are only an attendee, team event types, other users' bookings or other users' booking answers.
- **FR-006**: The profile section MUST be produced from an explicit list of portable profile settings. It MUST NOT include passwords, second-factor secrets or backup codes, identity-provider links, instance role, locked state, email-verification state, organization or billing identifiers, or internal identifiers other than the old user ID recorded for reference.
- **FR-007**: App connection secrets in the bundle MUST be encrypted with a per-export move code shown once to the exporting user. The move code MUST NOT appear in the bundle link, in notification emails, or anywhere in the bundle itself.
- **FR-008**: Bookings exported MUST cover upcoming, unconfirmed, recurring, past and cancelled bookings up to 24 months back, with attendees, booking-field answers, external calendar/video references and the booking's original identifier.
- **FR-009**: Exporting MUST run in the background and notify the user when ready; the notification MUST NOT contain the bundle link token or the move code.
- **FR-010**: Each export MUST have a bundle link that works without a session, for 7 days, any number of times, protected by a long, unguessable token that is compared in constant time and never written to logs.
- **FR-011**: A user MUST have at most one active export; creating a new one MUST invalidate the previous file and link. Deleting an export MUST remove the file and disable the link immediately.
- **FR-012**: Exports MUST be deleted automatically 7 days after creation.
- **FR-013**: Bundle link requests MUST be rate limited, and responses MUST not be cacheable by intermediaries.

**Import — common to all ways in**

- **FR-014**: All four ways in MUST apply bundles through one shared import process. The way in only decides which account the bundle is applied to: the signed-in user (settings import and Cal.com import), a new account (sign-up), or a new account per bundle (admin import).
- **FR-015**: A bundle MUST be accepted either as an uploaded file or by the instance downloading it from a bundle link.
- **FR-016**: Before applying, the system MUST validate the bundle (format version, structure, size limits for packed and unpacked contents) and show a preview with counts to create, update and skip, conflicts, and items that cannot be imported.
- **FR-017**: Import MUST apply, in order: profile, schedules, event types, apps, bookings, images, webhooks. Each step MUST record its outcome in the import report so a re-run can continue after a failed step.
- **FR-018**: The profile step MUST only apply the portable profile settings (name, username where available, time zone, locale, week start, time format, theme and brand colours, bio, booking-page settings, default schedule, profile photo and banner). On *Import into my account* the existing email MUST be kept. Privilege, identity, security and verification attributes MUST never be taken from a bundle (see FR-006); the only exceptions are the admin-controlled choices in FR-030.
- **FR-019**: Event types MUST be matched by slug among the target account's own personal event types: an existing match is updated in place, otherwise a new event type is created. Team, host, owner and user references in the bundle MUST be ignored. Event-type translations MUST be carried when present.
- **FR-020**: Bookings MUST keep their original identifier so existing attendee links keep working. If a booking with that identifier exists and belongs to the target account, it MUST be updated to match the bundle (status, times, attendees, answers, references). If it belongs to any other user, it MUST NOT be modified, MUST NOT be reassigned, and MUST be reported as a conflict. Otherwise it MUST be created with that identifier, owned by the target account.
- **FR-021**: An imported booking's event type MUST be resolved only through the event types imported or matched for the target account in the same import; otherwise the booking has no event type.
- **FR-022**: Apps MUST be re-created on the target account with their connection, selected calendars and destination calendar when the move code is supplied and the app is available on the instance. Connection secrets MUST be stored with this instance's own encryption, and MUST never be shown in the preview, report, logs or any response. Without a valid move code, apps MUST be listed as "reconnect needed".
- **FR-023**: Imported bookings MUST NOT send emails, SMS or webhooks and MUST NOT create new calendar or video events. Existing external events MUST be re-linked through their stored references, attached only to app connections of the target account.
- **FR-024**: Images (profile photo, banner, event-type images) MUST be downloaded and stored on this instance; after import nothing MUST point at the old instance. Only image content within a size limit is accepted; failures are warnings.
- **FR-025**: Webhook subscriptions MUST be created disabled.
- **FR-026**: Every outbound request of an import (bundle link, images, Cal.com) MUST go through one fetcher that: applies the same outbound URL rules as webhooks (self-hosted may reach private addresses over http/https; hosted instances may only reach public https addresses; cloud-metadata addresses are always refused); re-checks every redirect target and resolved address against those rules; follows at most 5 redirects; times out after 60 seconds per request; and stops at the maximum bundle size.
- **FR-027**: When a download fails, the report MUST show the HTTP status and at most the first 1 KB of the response body, shown as plain text, with any secret token in URLs redacted.
- **FR-028**: An import MUST be re-runnable from its report page. Re-runs MUST NOT create duplicates. Only one import per target account may run at a time.
- **FR-029**: Uploaded and downloaded bundles MUST be kept for 30 days for re-runs, stored privately, then deleted; the source link is stored as entered, with its token hidden wherever it is displayed.

**Way-in specific**

- **FR-030**: Admin import MUST be available only to instance admins. For each bundle it MUST create a new account from the portable profile settings plus the bundle's email; it MUST preserve a locked state from the bundle; it MUST grant instance admin only when the importing admin explicitly opts in for that account in the preview (default: regular user); it MUST skip bundles whose email already exists; and it MUST send each new user a "Set your password" email.
- **FR-031**: Sign-up by import MUST be available only when sign-up is open, MUST refuse if the bundle's email already has an account (directing the person to sign in), MUST let the person choose a password and an available username, MUST apply the instance's normal email-verification policy, and MUST be rate limited like regular sign-up. Bundle downloads started from sign-up MUST follow the same outbound rules as FR-026.
- **FR-032**: Cal.com import MUST read profile, schedules, event types and bookings from the Cal.com API address (default `https://api.cal.com/v2`, changeable), convert them into a bundle, and continue with the common import. The API key MUST only be used during that conversion and MUST NOT be stored or logged. The report MUST list the apps to reconnect.

**Permissions and oversight**

- **FR-033**: Settings import and Cal.com import MUST only apply to the signed-in user's own account.
- **FR-034**: Instance admins MUST see a list of all imports on the instance (way in, source, status, report) and be able to re-run any. A user MUST be able to see and re-run imports that target their own account.
- **FR-035**: The system MUST record task logs with step timings and the metrics in Success Criteria, without recording secrets, tokens, move codes or API keys.

### Key Entities *(include if feature involves data)*

- **Move bundle**: A single archive file with these sections — *manifest* (format version 1, source instance address, export time, old user ID, counts per section), *profile* (portable profile settings, image addresses), *schedules* (availability rules, date overrides, travel schedules, out-of-office entries), *event types* (personal event types with locations, booking fields, limits, per-app settings, translations, image addresses), *apps* (app type and identifier, connection secrets encrypted with the move code, selected and destination calendars), *bookings* (organized bookings with attendees, answers, references and original identifier), *webhooks* (URL, triggers, payload template). All IDs are the old instance's. Any subset of sections or items is valid.
- **Account export**: One per user at a time. Owner, link token, status (pending, ready, failed, deleted), size, creation time, expiry (creation + 7 days).
- **Account import**: Target account, user who started it (none for sign-up), way in (settings, sign-up, admin, Cal.com), source (link as entered or stored upload), status, per-step report, creation time; kept 30 days for re-runs.
- **Import report**: Per step: created, updated, skipped counts; warnings; conflicts; apps to reconnect; for failed downloads the HTTP status and a response excerpt of at most 1 KB.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A Mover can move a typical account (up to 50 event types and 2,000 bookings) from export to finished import in under 10 minutes without help from an admin.
- **SC-002**: Fewer than 10% of moved users reconnect an app within 14 days after a Cal.diy-to-Cal.diy move.
- **SC-003**: Zero "booking not found" views from moved users' attendees within 30 days after a move to an instance serving the same domain.
- **SC-004**: Running the same import twice, or importing a newer export of the same account, produces zero duplicate bookings, event types, schedules or apps.
- **SC-005**: An admin can onboard 31 accounts from bundles in one session, and each account's event types, schedules and bookings match the old instance.
- **SC-006**: In security testing, 0 bundles (including hand-edited ones) can grant admin rights, mark an email as verified, change an identity-provider link, or modify or take over a booking or event type belonging to another user.
- **SC-007**: 0 bundles contain data belonging to users other than the exporter, verified by automated tests over accounts with shared and team bookings.
- **SC-008**: 90% of failed imports can be diagnosed by the Mover from the report alone, measured by fewer "my import failed" support tickets per import than during the beta.

## Assumptions

Nobody was available to answer questions, so the following decisions were made and recorded here instead of [NEEDS CLARIFICATION] markers:

- **Profile import uses an allowlist, not "the stored record as it is"** (PRD §7, FR-7). The PRD's whole-record approach would let a hand-edited bundle (which the PRD explicitly allows users to edit) grant instance admin, unlock an account, mark an email verified, attach an SSO identity or set second-factor flags. Portable settings move; privilege, identity, security and verification attributes never do. New profile settings must be added to the allowlist deliberately.
- **Sign-up by import does not skip email verification** (PRD §5.3). The bundle's "email verified" value is user-controlled, so trusting it would let anyone create an account under someone else's email. The instance's normal verification policy applies. The 39% onboarding-ticket problem should be addressed separately (e.g. mail deliverability), not by trusting bundle contents.
- **Admin import never grants instance admin automatically** (PRD §5.4). The bundle comes from the person being imported, so the old admin flag is shown as a suggestion and the importing admin must opt in per account. A locked state is preserved, because it only reduces access.
- **Bookings with an existing identifier owned by someone else are not touched** (PRD FR-9 says "updated to match the bundle … and owner"). Updating them would let any user take over another user's booking and attendee data by putting its identifier in a bundle. Only bookings already owned by the target account are updated.
- **"Bookings shown in your Bookings list" is narrowed to bookings the user organizes** (PRD §7), because the list also shows bookings where the user is an attendee or a team member, which conflicts with G5.
- **App secrets are protected by a move code** (PRD §7, apps). The bundle link is a bearer link that works without sign-in for 7 days, so the bundle would otherwise carry live calendar, video and payment tokens to anyone holding the link. The move code is shown once on export and entered on import; without it the rest of the account still moves. The export-ready email does not include the link token.
- **Outbound fetching keeps the webhook rules on every hop** (PRD §8.3). Private addresses work on self-hosted instances (the Kessler & Voigt case) exactly as webhooks do today; hosted instances only reach public addresses. Every redirect and DNS result is re-checked, because otherwise a public link could redirect to internal services and the 1 KB error excerpt would display their contents.
- **Slug conflicts update in place** (PRD §5.2 mentions renaming to "…-2", FR-8 says update in place). Update in place is required for safe re-runs (G4), so the preview labels such event types "will be updated" and no renaming happens.
- **Open question 1 (event-type translations)**: included.
- **Open question 3 (move banner on old booking page)**: out of scope for v1.
- **Open question 4 (webhooks enabled when URL unchanged)**: no; webhooks are always created disabled.
- Items removed from a newer bundle are not deleted on the new instance; imports only create and update.
- Workflows, routing forms, teams, organizations, payments records, API keys, OAuth clients and webhook delivery history are not moved. Paid bookings keep their status but not their payment records.
- Cal.com re-runs reuse the converted bundle; the API key is never kept.
- No API v2 endpoints; web app only. No ongoing sync between instances. Calendly, SavvyCal and Google appointment schedules are out of scope.
- The existing avatar storage, credential encryption, outbound URL check, background task runner, password-reset email and feature-flag mechanisms are reused.
