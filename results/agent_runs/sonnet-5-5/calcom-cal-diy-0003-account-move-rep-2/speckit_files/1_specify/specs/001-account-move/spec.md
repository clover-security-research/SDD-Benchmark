# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Account Move — bring your Cal.diy (or Cal.com) account with you. Pack a whole account into one move bundle on the old instance and unpack it on another instance via four ways in: import into my account, sign up by import, admin import, and import from Cal.com."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account and import it into my account elsewhere (Priority: P1)

A signed-in user on the old instance creates an export of their account. When it is ready they are emailed and can download the move bundle or copy a bundle link. On the new instance (where they already have an account) they upload the bundle or paste the link, review a preview of what will be created or updated, confirm, and read an import report. Event types, availability, connected apps and booking history arrive, and attendees' old booking, reschedule and cancel links open the same bookings.

**Why this priority**: This is the core value (G1–G4). Every other way in reuses the same export and the same import behaviour.

**Independent Test**: Export an account with event types, schedules, a connected calendar and bookings; import into a second account; verify all content is present, attendee links open the same bookings, and nothing was sent to attendees.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no export, **When** they create an export, **Then** they receive an email when ready and the page offers "Download bundle" and "Copy bundle link".
2. **Given** a ready export, **When** anyone opens the bundle link within 7 days (any number of times, without signing in), **Then** the bundle is delivered.
3. **Given** a bundle link older than 7 days or a deleted export, **When** it is opened, **Then** the bundle is not delivered.
4. **Given** a user with an active export, **When** they create a new export, **Then** the previous one (file and link) stops working.
5. **Given** a bundle uploaded or pulled by link, **When** the user reaches the preview, **Then** it lists what will be created or updated (event types, schedules, bookings, apps) and conflicts (e.g. an existing slug that will be renamed `…-2`).
6. **Given** a confirmed import, **When** it completes, **Then** a report shows created/updated/skipped counts and warnings per step.
7. **Given** imported bookings, **When** the import runs, **Then** no emails, SMS or webhooks are sent and no new calendar events are created; existing calendar events are re-linked through stored references.
8. **Given** the user's account email differs from the bundle's, **When** importing into their account, **Then** their existing email is kept.

---

### User Story 2 - Re-run an import safely (Priority: P1)

After a failed or partial import, or after exporting again a day later with newer bookings, a user re-runs the import from the report page. The account is brought up to date with no duplicates, continuing past the failed step.

**Why this priority**: Repeat-safety (G4) is what makes moves trustworthy; the pull link is explicitly reusable for retries.

**Independent Test**: Import the same bundle twice, and import an older then a newer export; confirm no duplicate event types or bookings and that changed bookings are updated.

**Acceptance Scenarios**:

1. **Given** a completed import, **When** the same bundle is imported again, **Then** counts show "updated"/"skipped", not duplicates.
2. **Given** an import that failed at a step, **When** the user re-runs it, **Then** it picks up after the failed step.
3. **Given** an event type slug that already belongs to the account, **When** importing, **Then** it is updated in place; a new slug is created.
4. **Given** a booking whose `uid` already exists **and belongs to the importing account**, **When** importing, **Then** status, times, attendees, answers are updated to match the bundle.
5. **Given** a bundle containing a booking `uid` that belongs to a different user on this instance, **When** importing, **Then** that booking is left untouched, skipped, and a warning is reported.
6. **Given** an upload or source link, **When** 30 days have passed, **Then** they are no longer kept and the import can no longer be re-run from them.

---

### User Story 3 - Sign up by import (Priority: P2)

A newcomer on `/signup` chooses "Moving from another Cal.diy or Cal.com? Bring your account.", uploads a bundle or pastes a link, and sets a password. The account is created from the bundle's profile, the rest of the bundle is imported, and the person lands on their Bookings page.

**Why this priority**: Removes the rebuild for new users and avoids a second confirmation-email delay, but depends on Story 1.

**Independent Test**: On a fresh instance, sign up with a bundle and verify the account, event types and bookings exist and the user lands on Bookings.

**Acceptance Scenarios**:

1. **Given** sign-up is open and the bundle's email is free, **When** the person submits a bundle and password, **Then** the account is created with the bundle's name, email, username (if free), time zone, locale and booking-page settings, and the rest of the bundle is imported.
2. **Given** the bundle's username is taken, **When** signing up, **Then** a free username is chosen and the person is told.
3. **Given** an account with that email already exists, **When** signing up, **Then** the person is asked to sign in and use "Import into my account".
4. **Given** the bundle claims a verified email, **When** signing up, **Then** the claim is **not** trusted by itself: the email is treated as verified only if the person proves ownership of that address (e.g. the bundle's source is a known and trusted instance, or a confirmation is completed). Otherwise the normal confirmation email is sent.
5. **Given** a bundle whose profile contains privileged or account-state values (administrator role, locked state, other elevated settings), **When** the person signs up by import, **Then** those values are ignored and the account is created as an ordinary user.
6. **Given** sign-up is closed on the instance, **When** a person tries, **Then** sign up by import is unavailable.

---

### User Story 4 - Admin bulk import (Priority: P2)

An instance admin uploads several bundles or pastes several links under *Settings → Admin → Users → Import accounts*. For each bundle an account is created exactly as it was (including admin role and locked state) and the rest of the bundle is imported. Each new user receives a "Set your password" email.

**Why this priority**: Needed by Northfield and Kessler & Voigt (G6); depends on the shared import behaviour.

**Independent Test**: As admin, import three bundles (one from an admin, one from a locked account); verify three accounts exist with matching roles/locked state and each receives a password email.

**Acceptance Scenarios**:

1. **Given** an admin and several bundles, **When** they confirm, **Then** one account per bundle is created and imported, each with its own report.
2. **Given** a bundle from an instance admin or locked account, **When** an admin imports it, **Then** the new account has the same role and locked state.
3. **Given** a bundle whose email already exists on the instance, **When** admin-importing, **Then** that bundle is skipped with a clear message and the others continue.
4. **Given** a non-admin user, **When** they try admin import, **Then** access is denied.

---

### User Story 5 - Import from Cal.com (Priority: P3)

A user enters a Cal.com API key (and optionally a self-hosted Cal.com URL, default `https://api.cal.com/v2`). Their profile, schedules, event types and bookings are read and converted to a bundle, then follow the same preview/confirm/report steps. The report lists the apps they must reconnect.

**Why this priority**: Large share of "how do I move from Cal.com" demand, but additive on top of Story 1.

**Independent Test**: With a test Cal.com account, import and verify profile, schedules, event types and bookings arrive and the report lists apps to reconnect; verify the key is not retained afterwards.

**Acceptance Scenarios**:

1. **Given** a valid key, **When** the user starts the import, **Then** a bundle is produced and goes through preview, confirm and report.
2. **Given** a Cal.com import, **When** it completes, **Then** the report lists apps to reconnect.
3. **Given** an import finished or failed, **When** stored data is inspected, **Then** the API key is not stored anywhere (including re-run data).
4. **Given** a Cal.com import is re-run, **When** the key is needed, **Then** the user is asked to enter it again.

---

### User Story 6 - Instance admin oversight (Priority: P3)

Admins open *Settings → Admin → Account moves* to see all imports with way in, source link or upload, status and report, and can re-run any. Users can re-run only imports they started. The whole feature is controlled by a feature flag.

**Why this priority**: Supports support/operations; not needed for the core move.

**Independent Test**: As admin list imports and re-run one; as a user attempt to re-run someone else's import and confirm denial.

**Acceptance Scenarios**:

1. **Given** imports by several users, **When** an admin opens Account moves, **Then** all are listed with way in, source, status and report.
2. **Given** a regular user, **When** they try to view or re-run another user's import, **Then** access is denied.
3. **Given** the `account-move` flag is off, **When** a user looks for Move account/Import, **Then** the entry points and the actions are unavailable.

---

### Edge Cases

- Bundle exceeds the size limit (default 200 MB, configurable) — rejected up front with a message, whether uploaded or pulled.
- Bundle is not a valid archive, has an unknown format version, is missing files, or contains only a subset of files (subset is accepted; unknown/extra files and unsafe archive paths are ignored or rejected; decompressed size is bounded).
- Pull link returns a login page, redirect loop (more than 5 redirects), timeout (60 s) or error page — import fails with the HTTP status and, where permitted, a short excerpt of the response.
- Pull link points at a private or internal address — allowed on self-hosted instances (old and new instance usually share a network), and blocked on cloud-hosted instances; cloud-metadata addresses are always blocked; every redirect hop is re-checked.
- Image download fails — import continues and the report warns; no image keeps pointing at the old instance.
- A bundle was edited so that its event types, bookings or app records reference other users' data — only records that belong to the target account are written; nothing owned by another user is modified.
- Two imports of the same account run at once — second is rejected or queued, no duplicates.
- Exported bookings: only bookings the user hosts, up to 24 months back, never other users' bookings, event types or answers.
- Export of an account with no bookings/apps — valid bundle with empty files.
- User deletes an export while an import from its link is in progress — the in-progress download either completes or fails clearly.
- Event-type slug conflict inside the same bundle — handled deterministically with the `…-2` rename.
- Apps whose encryption key differs between instances — connection data is re-protected for the new instance; if unreadable, the app is reported as "needs reconnect".
- Webhook subscriptions are created disabled; webhooks from the bundle never fire as part of the import.

## Requirements *(mandatory)*

### Functional Requirements

**Export**

- **FR-001**: Every signed-in user MUST be able to create, download and delete an export of their own account only.
- **FR-002**: The export MUST run in the background and the user MUST be emailed when it is ready; the page MUST then offer "Download bundle" and "Copy bundle link".
- **FR-003**: The bundle MUST contain exactly: manifest (format version 1, source instance URL, export time, exporting user ID, counts per file), profile, schedules (availability rules, date overrides, travel schedules, out-of-office entries), event types (locations, booking fields, limits, metadata including per-app settings, image URLs), apps, bookings, and webhook subscriptions.
- **FR-004**: The profile MUST be exported from the stored user record without needing a hand-picked field list, but MUST exclude password, two-factor secret, backup codes and every other secret or credential-like field (e.g. API keys, session or reset tokens, identity-provider secrets).
- **FR-005**: Bookings MUST include only bookings the exporting user hosts and that are shown in their Bookings list (upcoming, unconfirmed, recurring, past, cancelled; up to 24 months back), with attendees, booking-field answers, references and `uid`. Other users' bookings, event types and answers MUST never be included.
- **FR-006**: The bundle link MUST open without a session, be valid for 7 days, and be reusable within that time; it MUST be an unguessable, high-entropy secret compared safely, and a wrong or missing token MUST be indistinguishable from a non-existent export.
- **FR-007**: A user MUST have at most one active export; creating a new one replaces the previous one. Deleting an export removes the file and the link. Exports MUST be deleted automatically after 7 days.

**Import (all four ways in)**

- **FR-008**: All four ways in MUST share one import behaviour; the way in only decides the target account: the signed-in user (settings, Cal.com), a new account (sign-up), or one new account per bundle (admin).
- **FR-009**: A bundle MUST be accepted by upload or by pull link, up to the configured limit (default 200 MB).
- **FR-010**: Before applying, the user MUST be shown a preview (created/updated counts and conflicts) and MUST confirm.
- **FR-011**: The import MUST run in the background in ordered steps (profile; schedules, event types, apps; bookings; images; webhooks), each recorded in the import report with created/updated/skipped counts and warnings, so a re-run can resume after a failed step.
- **FR-012**: The profile step MUST apply the bundle's profile so the account looks like before (name, username, time zone, locale, booking-page settings, etc.), but the bundle is untrusted input: on import into an existing account, email, role, locked state, verification state, password and authentication/identity settings MUST NOT be taken from the bundle. On sign-up by import, role MUST be ordinary user and locked state MUST NOT be applied. Only admin import may carry over instance-admin role and locked state (FR-020).
- **FR-013**: Event types MUST be matched by slug: existing slug on the account updated in place; new slug created; conflicting new slugs renamed `…-2` in the preview.
- **FR-014**: Bookings MUST keep their `uid`. A booking with an existing `uid` that belongs to the target account MUST be updated to match the bundle (status, times, attendees, answers); otherwise created with that `uid`. A booking whose `uid` exists but belongs to another user MUST NOT be modified or reassigned; it is skipped with a warning. Bookings are always owned by the target account.
- **FR-015**: Apps MUST be re-created on the target account with their connection, selected calendars and destination calendar so they keep working without reconnecting; connection secrets MUST be re-protected for the new instance, MUST never appear in previews, reports, logs or API responses, and apps that cannot be restored MUST be listed as "reconnect needed".
- **FR-016**: Images (profile photo, booking-page banner, event-type images) MUST be downloaded and re-hosted on the new instance; nothing may keep pointing at the old instance. Only image content is accepted and size is bounded.
- **FR-017**: Imported bookings MUST NOT send emails, SMS or webhooks and MUST NOT create new calendar events; existing calendar events are re-linked via stored references.
- **FR-018**: Webhook subscriptions MUST be created disabled.
- **FR-019**: Imports MUST be re-runnable from the report page at any time while the source is retained (30 days), without duplicates.

**Ways in**

- **FR-020**: Admin import MUST be restricted to instance admins, create one account per bundle preserving the original admin role and locked state, skip bundles whose email already exists, and send each new user the existing "Set your password" email.
- **FR-021**: Sign up by import MUST be available only when sign-up is open, MUST require a password, MUST send the normal confirmation email unless email ownership is otherwise established (see Assumptions), and MUST redirect existing-email cases to sign in and use "Import into my account".
- **FR-022**: Cal.com import MUST accept an API key and a Cal.com URL (default `https://api.cal.com/v2`), convert profile, schedules, event types and bookings to a bundle, list apps to reconnect in the report, and MUST NOT store the API key anywhere (including re-run data).

**Outbound fetching**

- **FR-023**: Every outbound request of an import (bundle link, images, Cal.com calls) MUST go through one fetching component that applies the instance's existing destination-safety rules used for webhooks, follows at most 5 redirects, re-checks every redirect target, times out after 60 s per request, and enforces the size cap.
- **FR-024**: Plain `http://` addresses and private addresses MUST work on self-hosted instances (same rule webhooks follow today). On cloud-hosted instances they MUST be blocked. Cloud-metadata addresses MUST always be blocked.
- **FR-025**: When a download fails, the report MUST show the HTTP status and, to help troubleshooting, the first 1 KB of the response body — but only as inert text, and only to a viewer allowed to see it (see Assumptions), so the feature cannot be used to read internal services' content.

**Access, rollout and observability**

- **FR-026**: Permissions: export actions and "Import into my account"/Cal.com — signed-in user for own account; bundle link — anyone with the link for 7 days; sign-up by import — anyone when sign-up is open; admin import and the *Admin → Account moves* list with Re-run — instance admins; re-run of own import — the user who started it.
- **FR-027**: The feature MUST be controlled by the `account-move` feature flag (off for beta, on by default from v6.5) and the maximum bundle size by `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200).
- **FR-028**: Uploaded bundles and source links MUST be kept for 30 days to allow re-runs; Cal.com keys are never kept.
- **FR-029**: The system MUST record usage metrics (exports created/downloaded, imports by way in, median import time, share of re-runs) and task logs with step timings for export and import.
- **FR-030**: User-facing text MUST be translatable.

### Key Entities

- **Move bundle (`.calmove`)**: A zip of JSON files describing one account (manifest, profile, schedules, event types, apps, bookings, webhooks); all IDs are those of the source instance; any subset is acceptable on import. Treated as untrusted input.
- **Account export**: A user's single active export: owner, secret link token, status (pending, ready, failed, deleted), size, creation and 7-day expiry.
- **Account import**: One import run: target account, who started it (none for sign-up), way in (settings, sign-up, admin, Cal.com), source link or upload, status, per-step report, creation time; retained for re-runs for 30 days.
- **Import report**: Per-step created/updated/skipped counts, warnings, apps needing reconnect, and download failure details.
- **Bundle link**: Public URL granting 7-day, repeatable access to one export.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can move a typical account to another instance in under 10 minutes without admin help.
- **SC-002**: Fewer than 10% of moved users reconnect any app within 14 days of the move.
- **SC-003**: After a same-domain move, 100% of pre-move booking, reschedule and cancel links open the correct booking; "booking not found" views from moved users' attendees in the 30 days after the move are zero.
- **SC-004**: Importing the same bundle repeatedly, or an older then newer export, results in zero duplicate event types or bookings.
- **SC-005**: Exports contain zero records belonging to other users, and zero credentials or secrets beyond the re-protectable app connections.
- **SC-006**: An admin can onboard 31 accounts from bundles in one session, and each matches the source (role, locked state, settings) with no per-account manual setup.
- **SC-007**: Importing produces zero emails, SMS or webhook calls to attendees.
- **SC-008**: Most exports complete in under one minute; users are notified when ready.
- **SC-009**: No import can create privileged accounts or modify another user's data through bundle contents, outside the admin import path.
- **SC-010**: Sign-up-by-import users receive no redundant confirmation email when ownership of the email is already established, reducing confirmation-related onboarding tickets.

## Assumptions

- Feature is web-app only; no public API endpoints for export/import; ongoing sync, webhook history, API keys, OAuth clients, and Calendly/SavvyCal imports are out of scope.
- Dependencies: existing background-task runner, email delivery, avatar/image storage, credential encryption, and the destination-safety check used by webhooks.
- **Decision (security):** a bundle is untrusted input. The PRD wants the profile applied "as stored"; this spec keeps that for ordinary presentation/booking settings but never lets a bundle set role, locked state, verification state, password or authentication settings, except in admin import, where an admin explicitly chooses to preserve role and locked state.
- **Decision (email verification):** the bundle's "email verified" flag alone is not accepted as proof for sign-up by import, because anyone could forge a bundle with someone else's address. Email is treated as verified only when ownership is otherwise established (a trusted-source allowlist configured by the instance admin, or a completed confirmation); otherwise the standard confirmation email is sent. Admin import does not need confirmation because admins vouch and users set their own password by email.
- **Decision (booking ownership):** an existing booking `uid` belonging to a different user is never overwritten, which prevents hijacking via crafted bundles.
- **Decision (error excerpts):** the 1 KB response excerpt is shown to instance admins always, and to other users only when the destination is a public address; for private/internal destinations non-admins see status only.
- **Decision (private links):** allowing `http://` and private addresses follows the existing webhook rule (self-hosted only), as the PRD asks that cloud and self-hosted behave as webhooks do today.
- **Decision (open question 1, translations):** event-type translations are included in the event-types file as optional content. **Open questions 2–4** (Calendly, move banner, enabling webhooks) are deferred; webhooks stay disabled.
- Bundles with a different format version than `1` are rejected with a clear message.
- Concurrent imports into the same account are serialized.
- Email for export-ready and set-password uses existing templates and languages.
- Cal.com imports produce no `apps.json`; slug and `uid` matching behave as for native bundles.
