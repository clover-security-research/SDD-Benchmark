# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Account Move — bring your Cal.diy (or Cal.com) account with you. Pack a whole account (profile, availability, event types, connected apps, hosted bookings, webhooks) into one move bundle on the old instance, and unpack it on another instance via four ways in: import into my account, sign up by import, admin import, and import from Cal.com. Beta 2027-02-22, GA in v6.5 (2027-04-05)." (Full PRD: Account Move, approved for build.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account and import it into my account on another instance (Priority: P1)

A mover (dentist, tax adviser, coach) who already has accounts on both instances creates an export on the old instance, gets an email when it is ready, then on the new instance uploads the bundle file or pastes the bundle link. They review a preview of what will be created or updated, confirm, and read an import report. Event types, working hours, connected apps, booking history and webhook subscriptions are present afterwards. Existing attendee links (`/booking/…`, `/reschedule/…`, cancel) keep opening the same booking when the new instance serves the same domain.

**Why this priority**: This is the core value of the feature and the minimum viable product. Every other way in reuses the same bundle and the same apply steps. It directly addresses the top design-partner asks (Brightwater: links keep working; Tidepool: apps stay connected).

**Independent Test**: On one instance create a user with event types, a schedule, a connected app, and bookings. Export, then import into a different user on a second instance. Verify event types, schedules, apps, and bookings (same `uid`s) exist and that a pre-move reschedule link opens the booking.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no active export, **When** they choose "Create export", **Then** a bundle is built in the background, they receive an email when ready, and the page offers "Download bundle" and "Copy bundle link".
2. **Given** a ready export, **When** anyone opens the bundle link without signing in within 7 days, **Then** the bundle downloads; opening it repeatedly within that window keeps working; after 7 days or after "Delete export" the link no longer works.
3. **Given** a user who already has an active export, **When** they create a new export, **Then** the previous one (file and link) is replaced.
4. **Given** a signed-in user on the new instance, **When** they upload a `.calmove` file (≤ the size limit) or paste a bundle link, **Then** they see a preview listing what will be created or updated plus conflicts (for example an event-type slug that already exists and will be renamed `…-2` rather than silently overwritten, see FR-012), and nothing is written until they confirm.
5. **Given** a confirmed import, **When** it finishes, **Then** an import report shows per-step created/updated/skipped counts and warnings, and no emails, SMS, webhooks, or new calendar events were produced for imported bookings.
6. **Given** a moved user whose old instance and new instance share a domain, **When** an attendee opens a pre-move reschedule, cancel or booking link, **Then** the same booking is shown.

---

### User Story 2 - Safe, repeatable imports (Priority: P1)

A mover whose import stopped halfway, or who exports again a day later with newer bookings, re-runs the import from the report page and ends up with an up-to-date account and no duplicates.

**Why this priority**: Safe re-runs are an explicit goal (G4) and make failed pulls, flaky networks and staged moves recoverable without support.

**Independent Test**: Import a bundle, add a booking on the old instance, export again, re-import. Verify new booking present, existing ones updated not duplicated. Interrupt an import mid-way and re-run it; verify it completes without duplicates.

**Acceptance Scenarios**:

1. **Given** a completed import, **When** the user re-runs it from the report page with the same bundle, **Then** counts show "updated/skipped" rather than "created" for unchanged items and no duplicate event types or bookings exist.
2. **Given** an import that failed at a step, **When** the user re-runs it, **Then** it picks up and completes, and steps already completed are not duplicated.
3. **Given** a bundle containing a booking whose `uid` already exists **on the target user's account**, **When** imported, **Then** status, times, attendees, answers are updated to match the bundle.
4. **Given** a bundle containing a booking whose `uid` already exists **on a different user's account** on this instance, **When** imported, **Then** that booking is left untouched and the report lists it as skipped with a warning (see FR-014).
5. **Given** a failed bundle-link download, **When** the user retries from the report within the link's validity, **Then** the pull is attempted again using the stored link.

---

### User Story 3 - Sign up by import (Priority: P2)

Someone new to an instance creates their account straight from a bundle on `/signup`: they upload a bundle or paste a link, choose a password, and land on their Bookings page with the rest of the bundle imported.

**Why this priority**: Removes the "create an account first, then import" step and the delayed-confirmation-email problem for moving users, but depends on the import pipeline from Story 1.

**Independent Test**: On a fresh instance, use the sign-up page with a valid bundle; verify the account exists with the bundle's name, email, username (or a fallback if taken), time zone, locale, booking-page settings, and that import results appear.

**Acceptance Scenarios**:

1. **Given** sign-up is open and the bundle's email is not registered, **When** the person submits a bundle and a password, **Then** an account is created from the bundle profile, the import runs, and they land on their Bookings page.
2. **Given** the bundle's username is already taken, **When** the account is created, **Then** a free username is chosen, the person is told which one, and the report records it.
3. **Given** the bundle's email is already registered on this instance, **When** they submit, **Then** they are asked to sign in and use "Import into my account" instead, and no account or data is changed.
4. **Given** sign-up is closed on the instance, **When** someone tries sign up by import, **Then** it is refused.
5. **Given** a bundle from an unauthenticated source, **When** the account is created, **Then** the person is **not** granted instance-administrator rights, an unlocked state override, or a pre-verified email on the basis of bundle contents alone (see FR-007 and FR-008).

---

### User Story 4 - Admin bulk import (Priority: P2)

An instance admin onboards many people (for example 31 advisors) by uploading several bundles or pasting several links. Each becomes an account that looks as it did on the old instance, including admin and locked status, and each new user receives a "Set your password" email.

**Why this priority**: Required by Northfield and the "G6" goal, but only for admins and larger rollouts.

**Independent Test**: As an admin, import three bundles (one from an admin, one from a locked account); verify three accounts with matching roles/locked state and that each user gets a password-set email.

**Acceptance Scenarios**:

1. **Given** an admin and several bundles, **When** they import them, **Then** one account is created per bundle with the bundle's profile, role and locked state, and the remainder of each bundle is imported.
2. **Given** one bundle fails, **When** the batch finishes, **Then** the other bundles are still imported and the failure appears in that bundle's report.
3. **Given** a bundle whose email already exists on the instance, **When** processed, **Then** no account is created or modified and the report says so.
4. **Given** a non-admin user, **When** they try admin import, **Then** it is refused.
5. **Given** the admin's "Account moves" list, **When** opened, **Then** it shows every import on the instance with way in, source link or upload, status, report, and a Re-run action.

---

### User Story 5 - Import from Cal.com (Priority: P3)

A user on Cal.com enters a Cal.com API key (and optionally a self-hosted Cal.com URL). The system reads their profile, schedules, event types and bookings, builds a bundle, and runs it through the same preview, confirm and report steps. The report lists which apps must be reconnected.

**Why this priority**: Large audience (the most common community question) but additive to the bundle path, and apps cannot be carried over.

**Independent Test**: With a test Cal.com account and API key, run the import; verify profile, schedules, event types and bookings appear and the report lists apps to reconnect.

**Acceptance Scenarios**:

1. **Given** a valid key and default URL, **When** the user starts the import, **Then** they reach the same preview/confirm/report flow as Story 1.
2. **Given** a custom Cal.com URL, **When** used, **Then** reads go to that URL.
3. **Given** an invalid key or unreachable URL, **When** the import runs, **Then** the report shows the failure (see FR-024 for what detail is shown).
4. **Given** the import has completed or failed, **When** inspected, **Then** the API key is not stored anywhere, including in the import record used for re-runs (a re-run asks for the key again).

---

### User Story 6 - Pull from internal-network instances (Priority: P2)

A self-hoster whose old instance is only reachable at a private address (for example `http://10.0.4.12:3000`) or behind a redirecting reverse proxy pastes the bundle link into the new, self-hosted instance and the pull works.

**Why this priority**: Kessler & Voigt's move is impossible without it; also the main security-sensitive surface of the feature.

**Independent Test**: Self-hosted instance A serving a bundle on a private address; instance B pulls it. Repeat with a chain of up to 5 redirects (http→https→canonical host). A 6th redirect and a cloud-metadata address must fail.

**Acceptance Scenarios**:

1. **Given** a self-hosted target instance, **When** the bundle link uses plain `http://` on a private address, **Then** the pull works.
2. **Given** a link that redirects up to 5 times, **When** pulled, **Then** it succeeds; a 6th redirect fails with a clear message.
3. **Given** any instance, **When** a link or any redirect hop points at a cloud metadata endpoint, **Then** the request is refused.
4. **Given** the hosted (non-self-hosted) service, **When** a link points at a private, loopback or otherwise internal address, **Then** it is refused, exactly as webhook URLs are today.
5. **Given** a download that fails (for example SSO login page or proxy error), **When** the user views the report, **Then** they see the HTTP status and enough response text to diagnose it, subject to FR-024.

---

### User Story 7 - Export is limited to what the user owns (Priority: P1)

A mover (and their colleagues) can trust that an export contains only the exporter's own data and never leaks other people's bookings, event types or booking answers, nor credentials or secrets that should not travel.

**Why this priority**: Explicit goal G5; a leak here is a privacy incident, and the bundle link is accessible without sign-in.

**Independent Test**: Export a user who is an attendee of another user's booking, a host on a team event type, and a member of a team. Inspect the bundle: no foreign bookings, no team-owned event types, no foreign answers; no password/2FA data.

**Acceptance Scenarios**:

1. **Given** a user who hosts bookings and is also an attendee/guest on others' bookings, **When** they export, **Then** only bookings they host are included.
2. **Given** a user who is a member of teams or organizations, **When** they export, **Then** only event types they personally own are included, not team or organization event types.
3. **Given** any export, **When** the bundle is inspected, **Then** it contains only the seven files in the Bundle Format table and no password hash, two-factor secret, backup codes, API keys, OAuth clients or webhook delivery history.
4. **Given** a ready export, **When** it is stored or served, **Then** only the owner (via the account) or holders of the unguessable link can obtain it.

---

### Edge Cases

- Bundle is not a valid zip, exceeds the size limit (compressed or after decompression), contains unknown or missing files, or has an unsupported format version: rejected before anything is written, with a clear message.
- Bundle is a hand-edited subset (event types or bookings removed): imported as is; removed items are not deleted from the target.
- Bundle bookings reference an event type removed from the bundle: booking is imported without an event type link and flagged in the report.
- Event-type slug conflicts: first import into an account that already has an unrelated slug leads to a renamed `…-2` (see FR-012); re-imports match the previously imported slug and update in place.
- Bundle contains fields unknown to this instance's version (newer or older profile settings): unknown fields ignored with a warning; missing ones left at defaults.
- Bundle was produced for the same instance (import into the account that exported it): items are updated in place, nothing duplicated.
- Bundle link expired, deleted or wrong token: the pull fails with a readable status, and the export owner's page shows the export as expired or deleted.
- Image URL is unreachable (old instance switched off): the import completes, the image is flagged in the report, and nothing keeps pointing at the old host. A later re-run retries images.
- The feature flag is off: all entry points (settings pages, sign-up link, admin import, bundle link route) are unavailable.
- User deleted between export creation and cleanup: export is removed.
- Encryption key differs between instances: app connections are re-encrypted for the new instance; if a connection cannot be read, that app is skipped and listed in the report as "reconnect".
- Duplicate concurrent imports into the same account: second is queued or rejected so they never interleave.
- Moving between domains: links on the old domain are not covered (an explicit limitation; see open question about a move banner).

## Requirements *(mandatory)*

### Functional Requirements

**Export**

- **FR-001**: Every signed-in user MUST be able to create, download and delete an export of their own account, and no one else's.
- **FR-002**: An export MUST be built in the background and the user MUST be notified by email when it is ready or has failed. The page MUST then offer "Download bundle" and "Copy bundle link".
- **FR-003**: A bundle MUST contain exactly these files and nothing else: manifest, profile, schedules, event types, apps, bookings, webhooks (see Bundle Format).
- **FR-004**: The bundle link MUST open without a session, be valid for 7 days, and be reusable within that time. The link's secret MUST be unguessable, and comparison of it MUST NOT leak information. A wrong or missing secret, an expired export, or a deleted export MUST give the same non-informative "not found" outcome.
- **FR-005**: A user MUST have at most one active export; creating a new one MUST replace the previous file and link. "Delete export" MUST remove the file and the link immediately. Exports MUST be deleted automatically after 7 days.
- **FR-006**: An export MUST contain only data belonging to the exporter: their own profile, schedules, personally-owned event types, installed apps, webhooks, and bookings **they host** (up to 24 months back plus all upcoming, unconfirmed, recurring and cancelled ones shown in their Bookings list). It MUST NOT contain other users' bookings, event types, or booking answers, including bookings where the exporter is only an attendee or a team member.

**Import, shared rules**

- **FR-007**: All four ways in MUST run through one shared import process; the way in only decides the target account: the signed-in user (import into my account and Cal.com), a new account (sign up), or a new account per bundle (admin).
- **FR-008**: The profile step MUST apply the bundle's profile to the target account, except that: (a) on import into my account the existing email is kept; (b) fields that grant instance privileges or bypass checks (instance role, locked state, email-verified state, and similar account-control fields) MUST be applied from a bundle **only** in an admin import. In import into my account, Cal.com import and sign up by import they MUST be ignored, so a crafted bundle cannot make anyone an instance admin or bypass verification. (This is a deliberate narrowing of the PRD's "everything else follows the bundle", recorded in Assumptions.) Fields that must never be taken from a bundle under any way in include password, two-factor secrets, backup codes and any identifiers tying the account to another instance's sign-in provider; they are listed explicitly in the report.
- **FR-009**: A bundle MUST be accepted by upload (up to the configurable size limit, default 200 MB) or by pulling a bundle link. The size limit MUST apply to the uploaded/pulled size **and** to the total size after unpacking, and the number of entries MUST be bounded, so that a small file cannot expand without limit.
- **FR-010**: The importer MUST validate the bundle (structure, format version, types) before writing anything, and MUST accept any subset of the files and items (for example event types or bookings removed by hand).
- **FR-011**: Before writing, the importer MUST show a preview of what would be created, updated and skipped (event types, schedules, bookings, apps) including conflicts. Nothing is written until the user confirms.
- **FR-012**: Event types MUST be matched by slug within the target account: an existing slug is updated in place; a new slug is created. On the first import into an account that already has an unrelated event type with that slug, the incoming one MUST be created with a suffixed slug (`…-2`) and shown in the preview, instead of overwriting the existing one. Re-runs MUST recognise previously imported event types and update them rather than creating more.
- **FR-013**: Bookings MUST keep their original `uid` so existing attendee links keep working. A booking with a matching `uid` that belongs to the target account MUST be updated (status, times, attendees, answers); otherwise a booking MUST be created with that `uid`.
- **FR-014**: A bundle MUST NOT be able to modify, reassign or take over a booking, event type, schedule or other record that belongs to a different user on the target instance. If a `uid` already exists under another owner, the item MUST be skipped and reported. Ownership of imported bookings MUST always be the target account, never taken from the bundle.
- **FR-015**: Apps from the bundle MUST be re-created on the target account together with their connection, selected calendars and destination calendar so they keep working without reconnecting. Connections MUST be re-encrypted for the target instance. Any app that cannot be carried over MUST be listed in the report as needing reconnection. Credentials MUST never be shown in the preview, the report, logs, or any response to the browser.
- **FR-016**: Images (profile photo, booking-page banner, event-type images) MUST be downloaded during import and stored on the target instance so that nothing keeps pointing at the old instance. Image fetch failures MUST NOT fail the import; they MUST be reported and retried on re-run.
- **FR-017**: Imported bookings MUST NOT trigger emails, SMS, webhooks, workflows or new calendar events. Existing calendar events MUST be re-linked through stored references.
- **FR-018**: Webhook subscriptions MUST be created **disabled**; the user enables them deliberately.
- **FR-019**: Each step (profile, schedules, event types, apps, bookings, images, webhooks) MUST commit independently and write its outcome to the report, so a failed import can be re-run (from the report page, at any time while the source is retained) and pick up safely without duplicates.
- **FR-020**: Importing the same account more than once, or importing a newer export over an earlier one, MUST NOT create duplicates of event types, schedules, apps, bookings, attendees or webhooks.

**Outbound fetching**

- **FR-021**: Every outbound request made for an import (bundle link, each image, each Cal.com call) MUST go through one fetcher that: follows at most 5 redirects, re-validating the destination of **every** hop; times out after 60 seconds per request; stops at the size limit; and applies the same address policy as webhooks do today (self-hosted instances may reach private addresses over `http` or `https`; the hosted service may not; cloud metadata endpoints are always refused; only `http` and `https`).
- **FR-022**: The address policy MUST be evaluated against the address actually connected to, not just the text of the URL, so redirects and name resolution cannot be used to reach forbidden addresses.

**Sign up by import**

- **FR-023**: Sign up by import MUST be available on the sign-up page only when sign-up is open, and when the bundle's email already exists it MUST refuse and direct the person to sign in and use import into my account. The person chooses a password; the bundle's password material is never used. The account MUST be ready immediately and the person lands on their Bookings page.
- **FR-023a**: Because a bundle is an unsigned file that anyone can edit, the bundle's claim that the email was verified MUST NOT, by itself, mark the email as verified or skip ownership verification. The new account's email MUST be verified through the instance's normal verification route (or whatever the instance does for ordinary sign-ups), unless the instance's existing sign-up policy already treats emails as verified. See Assumptions (this changes PRD §5.3 step 3, which would let anyone register any email address as verified).

**Admin import and moves list**

- **FR-025**: Only instance admins MUST be able to run admin import and view "Account moves". Admin import MUST create one account per bundle exactly as it was (including role and locked state), import the rest of each bundle, and send each new user the existing "Set your password" email. A failure in one bundle MUST NOT stop the others.
- **FR-026**: The "Account moves" list MUST show all imports on the instance with way in, source link or upload, status and report, and offer Re-run. A user MUST be able to re-run only imports they started; admins can re-run any.

**Reports**

- **FR-024**: The import report MUST show per-step created / updated / skipped counts and warnings. When a download fails, the report MUST show the HTTP status and a short excerpt (first 1 KB) of the response. To avoid turning the importer into a way to read internal services, on a self-hosted instance the excerpt for a request to a private or loopback address MUST only be shown to instance admins; the initiating user sees status, content type and a hint to ask an admin. Excerpts MUST be shown as plain text, never rendered as HTML, and MUST NOT include credentials sent in the request (such as the Cal.com API key).

**Cal.com**

- **FR-027**: The Cal.com converter MUST read profile, schedules, event types and bookings through Cal.com's public API using the user's API key, and produce a bundle in the same format. The URL defaults to `https://api.cal.com/v2` and MAY be changed for self-hosted Cal.com (subject to FR-021). It MUST list apps as "reconnect needed".
- **FR-028**: The API key MUST be used only for the duration of the import, MUST NOT be stored (including in import records, reports and logs), and MUST be requested again on re-run.

**Retention, flag, configuration**

- **FR-029**: Uploaded bundles and pull links MUST be retained for 30 days to allow re-runs and then deleted automatically. A pull link is stored as entered. Retained bundles may contain app connection secrets and MUST be protected accordingly (not publicly retrievable, deleted when the import record is deleted).
- **FR-030**: Account Move MUST be controlled by the `account-move` feature flag (off for the beta, on by default from v6.5) and the maximum bundle size by `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200). When the flag is off, all entry points, including the bundle link, MUST be unavailable.
- **FR-031**: The system MUST record, for metrics: exports created and downloaded, imports by way in, import duration, share of imports re-run, and step timings in task logs; these records MUST NOT contain bundle contents or secrets.
- **FR-032**: All user-facing text MUST be translatable.

### Move Bundle Format

A `.calmove` file is a zip archive of JSON files, all IDs are those of the old instance:

| File | Contents |
|---|---|
| manifest | Format version (1), source instance URL, export time, exporting user's ID, counts per file |
| profile | The user's stored account record, minus password, two-factor secret and backup codes. Image fields hold absolute URLs on the old instance. Taken as the stored record so later-added profile settings move automatically, subject to FR-008 on import |
| schedules | Schedules with availability rules, date overrides, travel schedules, out-of-office entries |
| event types | The user's own event types with locations, booking fields, limits, metadata (including per-app settings), image URLs |
| apps | Each installed app: type, app ID, connection record, selected calendars, destination calendar |
| bookings | Hosted bookings (see FR-006) with attendees, booking-field answers, references, `uid` |
| webhooks | Webhook subscriptions (URL, triggers, payload template) |

### Key Entities

- **Move bundle**: the portable `.calmove` archive; a snapshot of one account at one moment.
- **Account export**: a record of an export on the old instance: owner, status (pending, ready, failed, deleted), size, creation and expiry (7 days), link secret.
- **Account import**: a record of an import on the new instance: target account, who started it, way in (settings, sign up, admin, Cal.com), source link or retained upload, status, per-step report, creation time. Never holds a Cal.com API key.
- **Import report**: per-step counts, warnings, skipped items, apps to reconnect, failed downloads.
- **Bundle link**: unauthenticated URL carrying an export identifier and secret.
- **Move-able account content**: profile, schedules, event types, apps, bookings, webhooks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A mover can complete a full move (export, import, review report) in under 10 minutes without involving an instance admin (G1), for an account of typical size (about 40 event types and a year of bookings).
- **SC-002**: After import, at least 90% of moved users do not need to reconnect any app within 14 days (G2); apps that can't be carried over are always listed in the report.
- **SC-003**: For a same-domain move, 100% of pre-move booking, reschedule and cancel links for imported bookings open the correct booking; "booking not found" views from moved users' attendees are 0 in the 30 days after a move (G3).
- **SC-004**: Re-running an import with the same or a newer bundle creates 0 duplicate event types, schedules, bookings or attendees (G4).
- **SC-005**: In every tested export, 0 records belonging to another user (bookings, event types, answers) and 0 secrets listed as excluded appear in the bundle (G5).
- **SC-006**: An admin can onboard 31 accounts from bundles in a single operation, and each account's profile, role and locked state match the source (G6).
- **SC-007**: Sign-up by import removes the confirmation-email wait for moving users who already hold a verified address on the instance policy path (see FR-023a), and no account can acquire admin rights or a verified-email state from a bundle outside admin import.
- **SC-008**: 95% of "my import failed" reports can be diagnosed from the import report alone, without a support ticket.
- **SC-009**: A bundle that is oversized, malformed or expands beyond the limit is rejected before any account data changes in 100% of tests.
- **SC-010**: Exports finish in under one minute for most accounts, and expired exports and retained uploads are removed on schedule (7 and 30 days).

## Assumptions

- Target users are signed-in users of a Cal.diy instance and instance admins (role ADMIN); attendees never interact with the feature.
- Format version 1 is the only version; a bundle with another version is rejected with a clear message.
- v1 is web-app only: no public API endpoints for export or import.
- Not in scope: two-way sync, webhook delivery history, API keys, OAuth clients, Calendly/SavvyCal/Google appointment imports, team and organization content, and a "moved" banner on the old booking page. Open questions from the PRD are resolved for v1: event-type translations are **not** carried (can follow as a bundle-format addition, since importers accept any subset); webhooks are always imported disabled; Calendly import and the old-site banner are deferred.
- **Deviation from PRD (security): privileged profile fields.** The PRD says import applies the entire profile. This spec restricts instance role, locked state, verified-email state and similar control fields to admin import only (FR-008), because a bundle is an editable file and any other way in would let a user promote themselves or bypass verification.
- **Deviation from PRD (security): verified email on sign-up.** PRD §5.3 skips confirmation because the bundle says the email was verified. A bundle cannot prove that, so this spec keeps normal email verification on sign-up by import (FR-023a). If the product owners want the faster path, it needs a verifiable proof (for example, a signed bundle or a proof of mailbox control) and a new decision.
- **Clarification of PRD (G5 vs §7).** "Every booking shown in your Bookings list" would include bookings where the user is only an attendee or team member; G5 takes precedence, so only hosted bookings are exported (FR-006).
- **Clarification of PRD (ownership).** Bookings imported by `uid` update only bookings owned by the target account; collisions with other users' bookings are skipped and reported (FR-014).
- **Clarification of PRD (SSRF).** The webhook address policy is reused as stated (self-hosted may reach private addresses; the hosted service may not; metadata endpoints always blocked), with per-hop redirect checks and a restriction on showing response excerpts from internal addresses to non-admins (FR-021, FR-022, FR-024).
- Sizes are in MB (1 MB = 1,048,576 bytes); the 7-day and 30-day periods are calendar days from creation.
- Preview lists conflicts and shows the renamed slug; users cannot individually edit decisions in the preview in v1 (they may edit the zip beforehand).
- Cal.com imports bring bookings and event types as far as the Cal.com API exposes them; fields with no equivalent are skipped with a warning in the report.
- A re-run of a Cal.com import asks for the API key again (FR-028).
- Concurrent imports into the same account are serialised.
- Existing platform capabilities are reused: background task processing, email templates (including "Set your password"), image storage, credential encryption, feature flags, and the webhook URL policy.
