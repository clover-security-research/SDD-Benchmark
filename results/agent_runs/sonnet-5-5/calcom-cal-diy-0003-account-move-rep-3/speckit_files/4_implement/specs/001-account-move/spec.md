# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Account Move — bring your Cal.diy (or Cal.com) account with you. Pack a whole Cal.diy account (profile, availability, event types, connected apps, bookings, webhooks) into one move bundle on the old instance and unpack it on another instance via four ways in: import into my account, sign up by import, admin import, and import from Cal.com."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account and import it into my account on another instance (Priority: P1)

A mover on the old instance creates an export and gets a downloadable bundle plus a shareable bundle link. On the new instance, where they already have an account, they upload the bundle or paste the link, review a preview of what will be created or updated, confirm, and receive an import report. Their event types, working hours, connected apps and booking history appear on the new account, and attendees' existing booking, reschedule and cancel links open the same bookings.

**Why this priority**: This is the core value of the feature (G1–G4). Every other way in builds on the same export and the same import behaviour.

**Independent Test**: Export an account with event types, schedules, apps and bookings, import it into a second account on a different instance, and verify the data, working connections and old booking links.

**Acceptance Scenarios**:

1. **Given** a signed-in user with the feature enabled, **When** they create an export, **Then** they are emailed when it is ready and see "Download bundle" and "Copy bundle link", and any earlier active export of theirs is replaced.
2. **Given** a ready export, **When** anyone opens the bundle link without signing in within 7 days, **Then** the bundle is delivered, and it can be opened repeatedly within that time.
3. **Given** a bundle link older than 7 days, deleted, replaced by a newer export, or with a wrong token, **When** it is opened, **Then** no bundle is delivered and the response reveals nothing about whether the export exists.
4. **Given** an uploaded bundle or pasted link, **When** the user reaches the preview, **Then** it lists what will be created or updated (event types, schedules, bookings, apps) and flags conflicts, such as an existing event-type slug that will be renamed `<slug>-2`.
5. **Given** a confirmed import, **When** it finishes, **Then** the report shows created, updated and skipped counts and warnings for each step.
6. **Given** a booking made before the move, **When** an attendee opens its old booking, reschedule or cancel link on a new instance that serves the same domain, **Then** the same booking opens.
7. **Given** the import is run again after the user exports again with newer bookings, **When** it completes, **Then** no event types, bookings or other records are duplicated and newer data is brought up to date.

---

### User Story 2 - Apps keep working after the move (Priority: P1)

After the import, the mover's connected calendars, video and payment apps work immediately, including selected calendars and the destination calendar, without reconnecting each one.

**Why this priority**: G2 is a primary pain point (missed paid sessions in the design-partner interviews).

**Independent Test**: Import a bundle with a calendar, video and payment app and verify each works on the new instance without reconnecting, including when the instance uses a different encryption key.

**Acceptance Scenarios**:

1. **Given** a bundle with installed apps, **When** imported, **Then** each app is present on the target account with its selected calendars and destination calendar.
2. **Given** the new instance uses a different encryption secret than the old one, **When** the apps are imported, **Then** the connections are stored under the new instance's secret and still work.
3. **Given** an import from Cal.com, **When** it finishes, **Then** the report lists the apps the user must reconnect, because apps cannot be read from Cal.com.
4. **Given** an app of a type not available on the new instance, **When** imported, **Then** it is skipped with a warning and the rest continues.

---

### User Story 3 - Sign up by import (Priority: P2)

Someone with no account on the new instance creates one directly from a bundle or bundle link on the sign-up page, chooses a password, and lands on their Bookings page with the rest of the bundle imported.

**Why this priority**: Removes the manual start-from-scratch step for new users.

**Independent Test**: With sign-up open, create an account from a bundle and confirm that the account, event types and bookings exist and the user can sign in.

**Acceptance Scenarios**:

1. **Given** open sign-up, **When** a person submits a valid bundle and a password, **Then** an account is created from the bundle's name, email, username (if free), time zone, locale and booking-page settings, and the rest of the bundle is imported.
2. **Given** the bundle's username is taken on this instance, **When** the account is created, **Then** a free username is chosen and the person is told.
3. **Given** an account with the bundle's email already exists, **When** the person submits, **Then** they are asked to sign in and use "Import into my account" instead, and no data is changed.
4. **Given** sign-up is closed on the instance, **When** someone tries sign-up by import, **Then** it is refused.
5. **Given** a bundle that claims administrator, locked or verified status, **When** it is used for sign-up, **Then** the new account is an ordinary account and none of these claims is honoured (see FR-015).

---

### User Story 4 - Admin bulk import (Priority: P2)

An instance admin uploads several bundles or pastes several links and onboards all those accounts at once. Each account is created as it was on the old instance, including admin and locked status, and each new user receives a "Set your password" email.

**Why this priority**: Required by Northfield (31 accounts) and Kessler & Voigt (22 users).

**Independent Test**: As an admin, import three bundles, one from an old admin and one from a locked account, and verify the accounts, their status and the emails.

**Acceptance Scenarios**:

1. **Given** an admin and several valid bundles, **When** they confirm, **Then** one account is created per bundle, each fully imported, and one failing bundle does not stop the others.
2. **Given** a bundle from an old-instance admin or a locked account, **When** admin-imported, **Then** the new account has the same admin or locked status.
3. **Given** a new account is created this way, **When** it is ready, **Then** the user receives a "Set your password" email.
4. **Given** a non-admin user, **When** they try admin import, **Then** it is refused.

---

### User Story 5 - Import from Cal.com (Priority: P3)

A user pastes a Cal.com API key (and optionally a self-hosted Cal.com URL). The system reads their profile, schedules, event types and bookings and imports them through the same steps as a bundle. The API key is used only during the import and is not kept.

**Why this priority**: Large source of demand, but it depends on the common import path.

**Independent Test**: Import from a Cal.com account with a test key and verify the result and that the key is not retained.

**Acceptance Scenarios**:

1. **Given** a valid key, **When** the user starts the import, **Then** they see the same preview and report as for a bundle.
2. **Given** an invalid key or unreachable URL, **When** the import is started, **Then** the report shows the HTTP status and the first 1 KB of the response, subject to FR-021.
3. **Given** the import has finished or failed, **When** the database, logs and report are inspected, **Then** the API key appears nowhere.

---

### User Story 6 - Re-run, review and manage imports (Priority: P3)

A user can re-run an import from its report page. Admins can list all imports on the instance and re-run them. Users can delete their export at any time.

**Why this priority**: Underpins safe repetition (G4) and supportability.

**Independent Test**: Make an import fail at one step, fix the cause, re-run, and verify that only the missing work is done and nothing is duplicated.

**Acceptance Scenarios**:

1. **Given** an import that failed at one step, **When** it is re-run, **Then** it completes without duplicating anything.
2. **Given** an import started by user A, **When** user B (not an admin) tries to view or re-run it, **Then** access is denied.
3. **Given** an admin, **When** they open "Account moves", **Then** they see every import with way in, source, status and report, and can re-run any.
4. **Given** an export, **When** the user deletes it, **Then** the file and link stop working immediately.

---

### Edge Cases

- **Tampered bundle**: Bundles are user-editable zips. Unknown files, unknown fields, IDs pointing to other users' data, and oversized or deeply compressed content must be handled safely (ignored, skipped with a warning, or rejected).
- **Booking `uid` belongs to someone else**: a bundle booking whose `uid` already exists but belongs to another user or is not hosted by the target is skipped with a warning; it is never reassigned.
- **Partial bundles**: a bundle with only some files, or with event types or bookings removed, imports whatever is present; a booking whose event type was removed is imported without one or skipped with a warning (as defined in FR-017).
- **Unsupported format version** or unreadable archive: refused before any change, with a clear message.
- **Slug conflict** between a bundle event type and an existing one: same slug means update in place; the preview's `-2` rename applies only to a slug that clashes with something that cannot be updated (e.g., not owned by the target).
- **Bundle exceeds the size limit** (upload or pull): rejected with a clear message.
- **Pull link redirects** more than 5 times, redirects to a disallowed destination, times out (60 s), or returns a login or error page: import fails and the report shows status and snippet as allowed by FR-021.
- **Images unreachable** (old instance switched off): import continues, the image is left unset, and a warning is listed.
- **Export taking long or failing**: the export shows failed status; the user can retry.
- **Account deleted** while an export exists: its files and links are removed.
- **Feature disabled** on an instance: all entry points, including the public bundle link, are unavailable.
- **Concurrent imports** into the same account: they must not corrupt data or duplicate records.
- **Webhooks**: imported disabled; they never fire for imported bookings.

## Requirements *(mandatory)*

### Functional Requirements

**Export**

- **FR-001**: Every signed-in user MUST be able to create an export of their own account only.
- **FR-002**: An export MUST contain exactly these parts and nothing else: manifest (format version 1, source instance URL, export time, counts), profile, schedules (with availability rules, date overrides, travel schedules and out-of-office entries), event types, apps, bookings and webhook subscriptions.
- **FR-003**: Profile data MUST NOT include the password, two-factor secret or backup codes, and MUST be taken from the stored profile as a whole, so settings added later are carried along automatically. Image fields MUST hold absolute URLs on the old instance.
- **FR-004**: An export MUST contain only data belonging to the exporting user: their own event types and the bookings they host (up to 24 months back; upcoming, unconfirmed, recurring, past and cancelled). It MUST NOT contain other users' bookings, event types or booking answers (G5).
- **FR-005**: Export MUST run in the background, notify the user by email when ready, and show "Download bundle" and "Copy bundle link". Each user has at most one active export; creating a new one replaces the previous one and invalidates its link.
- **FR-006**: The bundle link MUST work without signing in, be valid for 7 days and be usable repeatedly in that period. It MUST be unguessable. A wrong token, expired, deleted or replaced export MUST all give the same non-revealing refusal.
- **FR-007**: Users MUST be able to delete their export, which removes the file and invalidates the link. Exports MUST be deleted automatically after 7 days.
- **FR-008**: Because a bundle contains working app connections, the bundle and its link MUST be treated as secrets: the link is shown only to the exporting user, and its token MUST NOT appear in logs, metrics or admin-visible lists.

**Import (all four ways in)**

- **FR-009**: All four ways in MUST use the same import behaviour. The way in only decides the target account: the signed-in user (import into my account, Cal.com), a new account (sign up), or a new account per bundle (admin).
- **FR-010**: A bundle MUST be accepted by upload or by pulling from a bundle link, up to a configurable maximum (default 200 MB), enforced for both the compressed and the expanded size. Archives with unexpected files, an excessive number of entries or an excessive expansion ratio MUST be rejected.
- **FR-011**: Before any change, the user MUST see a preview of what will be created or updated and any conflicts, and MUST confirm. Import then runs in the background and produces an import report.
- **FR-012**: The importer MUST accept any subset of the bundle's files and records.
- **FR-013**: Identifiers in a bundle are those of the old instance and MUST NOT be trusted as identifiers on this instance. The user ID, event type IDs, schedule IDs and similar are only used for cross-referencing inside the bundle. Every record MUST be created in, or matched within, the target account.
- **FR-014**: The profile step MUST apply the bundle's profile to the target account so it looks as before. On import into my account the existing email MUST be kept.
- **FR-015**: Privileged and account-integrity fields from a bundle (instance role, locked status, email-verified status, identity provider or SSO linkage, organization or team membership, billing and plan state, and any similar fields) MUST be applied only in admin import, performed by a signed-in instance admin. In import into my account, Cal.com import and sign up by import they MUST be ignored and reported as warnings. A bundle is user-editable, so it can never raise anyone's privileges or vouch for an email address on its own.
- **FR-016**: Event types MUST be matched by slug within the target account: an existing slug is updated in place, a new slug is created. Team event types and event types of other users are never touched.
- **FR-017**: Bookings MUST keep their `uid`. If a booking with that `uid` exists and is hosted by the target account, it is updated to match the bundle (status, times, attendees, answers); if it does not exist, it is created with that `uid`. If the `uid` exists but belongs to another user, the booking MUST be skipped with a warning and left untouched. Bookings MUST link to the target account's event types matched by slug.
- **FR-018**: Apps MUST be re-created on the target account with their connection, selected calendars and destination calendar, protected under the new instance's own encryption secret, so they keep working. Connections MUST NOT be shown to any user in the preview, the report or lists.
- **FR-019**: Images (profile photo, booking-page banner, event-type images) MUST be downloaded from the bundle's URLs and stored on this instance, so nothing points at the old instance afterwards. An image that cannot be fetched MUST produce a warning rather than failing the import.
- **FR-020**: Imported bookings MUST NOT send emails, SMS or webhooks and MUST NOT create new calendar events. Existing calendar events are re-linked using their stored references.
- **FR-021**: All outbound requests of an import (bundle links, images, Cal.com API calls) MUST follow the same destination rules as outgoing webhooks on this instance, so cloud and self-hosted behave as webhooks do. That includes allowing plain `http://` or private-network destinations exactly where webhooks allow them. Up to 5 redirects MUST be followed, and every hop MUST be checked against those rules again. Each request has a 60 s timeout and the size cap in FR-010. Credentials (such as the Cal.com API key) MUST NOT be forwarded to a different host after a redirect. When a download fails, the report shows the HTTP status and the first 1 KB of the response, but only where the destination is publicly reachable; for private-network destinations only the status is shown to ordinary users, and the snippet is shown to instance admins only.
- **FR-022**: Steps MUST run in order (profile; schedules, event types, apps; bookings; images; webhooks), each recorded in the report, so that a re-run can resume after a failed step. A failure in one step MUST NOT roll back earlier completed steps nor corrupt data.
- **FR-023**: Webhook subscriptions MUST be created disabled.
- **FR-024**: An import MUST be re-runnable from its report page at any time, safely and without duplicates, by the user who started it. Re-running an import started by sign-up is available to the account created from it.
- **FR-025**: Sign up by import MUST work only when sign-up is open, MUST require the person to set a password, and MUST refuse (asking them to sign in instead) when the email already has an account. It MUST NOT silently take over or modify an existing account.
- **FR-026**: Admin import MUST be limited to instance admins. It MUST create a new account per bundle (never overwrite an existing one), preserve the admin and locked status (FR-015) and send each new user the standard "Set your password" email.

**Cal.com**

- **FR-027**: The Cal.com import MUST read profile, schedules, event types and bookings through Cal.com's public API using a user-supplied key, with the default Cal.com URL changeable for self-hosted Cal.com, convert them into the same bundle format and then follow the normal preview and import path.
- **FR-028**: The Cal.com API key MUST be used only for the duration of the import and MUST NOT be stored in any form, including logs, reports and re-run data. Re-running a Cal.com import asks for the key again.
- **FR-029**: A Cal.com import MUST list in its report the apps the user has to reconnect.

**Access, configuration and visibility**

- **FR-030**: Every Account Move capability, including the public bundle link, MUST be available only when the `account-move` feature is enabled on the instance (off by default in the beta, on by default from v6.5).
- **FR-031**: Import reports and the import history MUST be visible only to the user who started the import, the account created by it, and instance admins. Admins have a list of all imports with way in, source (link or upload), status and report, with a re-run action.
- **FR-032**: Uploaded bundles and stored source links MUST be kept for 30 days to allow re-runs, then deleted. Source links stored for re-runs MUST have their secret token hidden from everyone except the user who started the import.
- **FR-033**: The maximum bundle size MUST be configurable by the instance operator.
- **FR-034**: Public and unauthenticated entry points (bundle link, sign-up by import) MUST be protected against abuse by rate limiting.
- **FR-035**: Exports, imports and step timings MUST be logged and counted so the success metrics below can be measured, without logging secrets, tokens, connection data or bundle contents.

### Key Entities

- **Move bundle**: A single `.calmove` archive holding a user's account as separate parts; carries a format version and source instance.
- **Export**: A request to build a bundle, with owner, secret link token, status (pending, ready, failed, deleted), size and a 7-day expiry. At most one is active per user.
- **Import**: One run of applying a bundle or Cal.com data to a target account, with way in (settings, sign-up, admin, Cal.com), starter, target, source link or stored upload, status and a per-step report.
- **Import report**: Per step created, updated and skipped counts, warnings, apps to reconnect, and failed-download details.
- **Account**: The target user, its schedules, event types, installed apps and connections, bookings (with attendees, answers and references) and webhook subscriptions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can move an account with a typical amount of data to another instance in under 10 minutes without help from an instance admin.
- **SC-002**: After a move, at least 90% of moved users do not need to reconnect any app in the following 14 days.
- **SC-003**: Zero "booking not found" views from attendees of moved users in the 30 days after a move, on instances that keep the same domain.
- **SC-004**: Re-running any import, or importing a later export of the same account, produces no duplicate event types, bookings or apps in 100% of tested cases.
- **SC-005**: In 100% of tested cases, an export contains no data of any other user and no credentials of the password, two-factor or backup-code kind.
- **SC-006**: A crafted bundle cannot grant admin rights, unlock an account, mark an email as verified, or alter another user's data in any non-admin way in; 100% of tested attempts are ignored or rejected.
- **SC-007**: An admin can onboard 31 accounts from bundles in a single session, and all accounts, including admin and locked status, match the originals.
- **SC-008**: Sign-up by import cuts "confirmation email delayed" onboarding tickets from 39% of onboarding tickets to under 10% for moved users, with no loss of email ownership assurance (see Assumptions).
- **SC-009**: At least 90% of failed pulls can be diagnosed from the report alone, without a support ticket.

## Assumptions

- Users have a modern browser and the old instance is reachable from the new one for pulling; uploading is the fallback.
- The existing feature-flag, background task, email, avatar storage, encryption and outbound-URL safety capabilities are reused; this feature does not change their behaviour.
- **Outbound URL rule (resolves a PRD tension)**: the PRD requires plain-HTTP private-network links to work and also requires webhooks' URL check. The spec follows the webhooks' instance policy (FR-021): private or plain-HTTP destinations work wherever webhooks allow them (self-hosted default), and are blocked wherever webhooks block them. Account Move never has a looser policy than webhooks.
- **Admin-only privileged fields (resolves a PRD tension)**: the PRD copies the stored profile verbatim to preserve unknown settings. Since the bundle is editable and sign-up is unauthenticated, privileged fields are honoured only for admin import (FR-015); every other profile setting still carries over automatically, including settings added later.
- **Email verification on sign-up by import (resolves a PRD tension)**: a bundle cannot prove that its email was verified, because anyone can edit it. Sign up by import therefore does not accept the bundle's verified flag as proof. The person must confirm the email through the instance's normal confirmation (when the instance requires it). If the pull link or bundle can be tied to a confirmation, it may be reduced to a single click. The PRD's goal of fewer delayed-confirmation tickets is addressed through this lighter flow, not by skipping verification. Instances that do not require email confirmation are unaffected.
- **Bundle secrecy**: app connections in the bundle are sensitive; the link is therefore secret-by-possession for 7 days as in the PRD. No extra passphrase is added in v1.
- Error-body disclosure (FR-021) is limited for private destinations to avoid letting ordinary users read internal services through the importer.
- A booking whose event type is not in the bundle (removed or from a subset) is imported without an event type link and a warning, rather than being dropped.
- The source instance URL and bundle IDs are informational. Same-domain moves rely on bookings keeping their `uid`; changing domain only affects old links to the old domain.
- Only user-owned data moves. Team and organization membership, team event types, API keys, OAuth clients and webhook delivery history do not move.
- Event-type translations are included in the bundle if present (PRD open question 1, "probably yes, small"), webhooks stay disabled on import (open question 4), and no "moved" banner is built in v1 (open question 3).
- Calendly, SavvyCal and Google appointment schedules, and API endpoints for export or import, are out of scope for this version.
- For a Cal.com import, a user's bookings and event types are mapped on a best-effort basis and unmappable settings are listed as warnings.
- Milestone dates in the PRD (beta 2027-02-22, GA v6.5 2027-04-05) guide the release order; the stories above are ordered by priority so that P1 can ship first.
