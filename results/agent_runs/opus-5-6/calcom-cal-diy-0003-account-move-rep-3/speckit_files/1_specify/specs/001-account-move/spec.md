# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Account Move — bring your Cal.diy (or Cal.com) account with you" (approved for build, last updated 2026-12-08; beta 2027-02-22, GA in v6.5 on 2027-04-05). A user packs their whole account into one file, the *move bundle*, on the old instance and unpacks it on a new one, by importing into an existing account, signing up from the bundle, being onboarded by an instance admin, or converting a Cal.com account.

**Terms**

- **Move bundle**: the `.calmove` file holding one person's account.
- **Bundle link**: a web address from which the bundle can be downloaded without signing in.
- **Move code**: a secret shown to the mover when they create an export; it unlocks the app connections inside the bundle (see D-1).
- **Mover**, **instance admin**, **attendee**: the personas from the PRD.

Decisions that change or narrow something the PRD says are numbered **D-1 … D-12** and collected under [Assumptions](#assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account (Priority: P1)

A mover opens *Settings → My account → Move account* on the old instance and creates an export. When it is ready they get an email, and the page offers **Download bundle**, **Copy bundle link** and **Delete export**.

**Why this priority**: Every Cal.diy-to-Cal.diy move starts with an export. It also has standalone value as a personal copy of the account.

**Independent Test**: Create an export for an account that has event types, schedules, apps and bookings, plus bookings it merely attends and bookings of its teammates. Open the bundle and compare its contents with the account.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they confirm their identity and create an export, **Then** the bundle is built in the background, the move code is shown to them, and they are emailed when it is ready.
2. **Given** a ready export, **When** anyone opens the full bundle link without signing in within 7 days, **Then** the bundle downloads, as many times as needed.
3. **Given** a user who hosts some bookings, attends others, and belongs to a team, **When** they export, **Then** the bundle contains only the bookings they host.
4. **Given** a ready export, **When** the user deletes it, creates another, or 7 days pass, **Then** the old file is removed and its link stops working.
5. **Given** a bundle opened without the move code, **When** its contents are inspected, **Then** no app password, access token or other connection secret can be read.

---

### User Story 2 - Import into my account (Priority: P1)

A signed-in mover opens *Settings → My account → Import* on the new instance, uploads the bundle or pastes a bundle link, enters the move code, reviews a preview, and confirms. The import runs in the background and ends in a report.

**Why this priority**: Together with Story 1 this is the minimum useful product, and every other way in uses the same import.

**Independent Test**: Import a bundle into an empty account on a second instance on the same domain. Check event types, availability, apps and bookings, and open links from old booking emails.

**Acceptance Scenarios**:

1. **Given** a valid bundle, **When** the mover provides it, **Then** a preview shows what will be created, updated, skipped or needs attention, and nothing changes until they confirm.
2. **Given** a completed import on an instance serving the same domain, **When** an attendee opens a booking, reschedule or cancel link sent before the move, **Then** the same booking opens and the action works.
3. **Given** upcoming bookings in the bundle, **When** they are imported, **Then** no attendee is contacted, no webhook fires and no calendar event is created.
4. **Given** a self-hosted new instance and an old instance on a private address over plain `http`, **When** a signed-in mover pastes its bundle link, **Then** the bundle is fetched.
5. **Given** a bundle edited to say its owner is an instance admin, **When** a regular user imports it, **Then** their role and every other account-control setting stay as they were.
6. **Given** a bundle containing the identifier of a booking hosted by a different user on this instance, **When** it is imported, **Then** that booking is unchanged and the report lists the entry as skipped.
7. **Given** an app connection that does not work on the new instance, **When** the import finishes, **Then** the report names the app and offers to reconnect it.

---

### User Story 3 - Safely repeat an import (Priority: P1)

A mover whose import stopped halfway, or who exported again a day later, runs the import again and ends up with an up-to-date account and no duplicates.

**Why this priority**: Moves involve flaky networks and overlapping days on both instances. Without safe repetition a failed import leaves a broken account.

**Independent Test**: Interrupt an import at each step and re-run it; then import a newer bundle of the same account. Compare the result with a single clean import.

**Acceptance Scenarios**:

1. **Given** an import that failed at one step, **When** the mover presses **Re-run**, **Then** the remaining work completes and nothing is duplicated.
2. **Given** a second bundle with newer bookings, **When** it is imported into the same account, **Then** new bookings are added and previously imported ones are updated.
3. **Given** an imported booking that was then cancelled or rescheduled on the new instance, **When** an import is repeated, **Then** the change made on the new instance is kept and the booking is reported as skipped.
4. **Given** a re-run whose bundle link has expired, **When** it starts, **Then** the mover is told so and can provide a new link or file.

---

### User Story 4 - Sign up by import (Priority: P2)

Someone without an account on the new instance follows *"Moving from another Cal.diy or Cal.com? Bring your account."* on the sign-up page, provides a bundle and the move code, chooses a password, and gets an account set up like the old one.

**Why this priority**: It removes a separate sign-up step for most movers, but Stories 1–3 already make a move possible.

**Independent Test**: On an instance with open sign-up, sign up from a bundle and compare the resulting account with both the old account and an ordinary sign-up.

**Acceptance Scenarios**:

1. **Given** open sign-up and an unused email, **When** a person signs up with a bundle, **Then** the account is created with the bundle's name, email, username (if free), time zone, language and booking-page settings, and the rest is imported.
2. **Given** an instance that requires email confirmation, **When** a person signs up with a bundle, **Then** they must confirm the address on this instance before they can use the account, whatever the bundle says, while the import continues in the background.
3. **Given** an email that already has an account here, **When** sign-up by import is attempted, **Then** no account is changed and the person is asked to sign in and import from settings.
4. **Given** sign-up is disabled, **When** someone attempts sign-up by import, **Then** it is refused.
5. **Given** a taken or reserved username, **When** the person signs up, **Then** they choose another before the account is created.
6. **Given** a completed import and a usable account, **When** the person continues, **Then** they land on their Bookings page.

---

### User Story 5 - Onboard a group as an instance admin (Priority: P2)

An instance admin opens *Settings → Admin → Users → Import accounts*, provides several bundles or links, reviews the accounts to be created, and starts them all at once.

**Why this priority**: Required for merges and practice-wide moves (Northfield, 31 accounts), but reaches fewer people than self-service.

**Independent Test**: Import 31 bundles in one go, including former admins, a locked account, a duplicate email and a damaged file.

**Acceptance Scenarios**:

1. **Given** several bundles, **When** the admin provides them, **Then** a list shows each account's name, email, username, conflicts, and whether it was an admin or locked on the old instance.
2. **Given** bundles that say the person was an instance admin, **When** the admin explicitly confirms admin access for selected people, **Then** only those people become admins; everyone else gets a regular account.
3. **Given** an account that was locked on the old instance, **When** it is imported, **Then** it is locked here too.
4. **Given** one bundle that is damaged or whose email already exists here, **When** the group import runs, **Then** that one is reported and the others complete.
5. **Given** a newly created, unlocked account, **When** it is ready, **Then** the person receives the existing "Set your password" email.
6. **Given** a user who is not an instance admin, **When** they attempt an admin import or open the list of account moves, **Then** access is refused.

---

### User Story 6 - Import from Cal.com (Priority: P3)

A signed-in mover chooses *Import → From Cal.com*, pastes an API key, and optionally changes the Cal.com address. Their Cal.com account is converted to a bundle and goes through the same preview, import and report.

**Why this priority**: The most requested source, but it builds on the finished import and is the last build milestone.

**Independent Test**: Convert a Cal.com test account with known event types, schedules and bookings and compare the imported result.

**Acceptance Scenarios**:

1. **Given** a valid key, **When** the mover continues, **Then** the preview shows their profile, schedules, event types and hosted bookings.
2. **Given** a completed Cal.com import, **When** the report opens, **Then** it lists the apps that need reconnecting, as far as they can be recognised from the event types and bookings.
3. **Given** an import that has ended in any way, **When** stored data, reports and logs are inspected, **Then** the API key is not there.
4. **Given** a Cal.com import, **When** the mover re-runs it, **Then** they are asked for the key again.

---

### User Story 7 - Oversee account moves (Priority: P3)

An instance admin opens *Settings → Admin → Account moves* to see all imports, with way in, source, status and report, and can re-run one.

**Why this priority**: Supports troubleshooting; moves work without it.

**Independent Test**: Run successful and failed imports through each way in and review them as an admin.

**Acceptance Scenarios**:

1. **Given** imports of every kind, **When** the admin opens the list, **Then** each shows way in, source, status, target account and report.
2. **Given** an import made from a bundle link, **When** the admin views it, **Then** the source is shown without the secret part of the link.
3. **Given** a failed import, **When** the admin re-runs it, **Then** it applies to the same target account and grants no additional access.

### Edge Cases

- **Wrong or missing move code**: everything except app connections can still be imported; the report lists the apps to reconnect, and the code can be supplied on a re-run.
- **Link returns a sign-in or proxy error page**: the report says so in plain words, with the HTTP status, and suggests what to do.
- **Link redirects**: up to 5 redirects are followed. Each destination must pass the same address checks as the original.
- **Damaged, oversized, unsupported-version, or maliciously constructed file** (for example one that expands enormously when unpacked): rejected before anything is changed.
- **Bundle with parts removed**: whatever remains is imported. Missing entries never delete anything in the target account.
- **Booking whose event type was removed from the bundle or belonged to a team**: imported without an event type, and reported, because rescheduling may be limited.
- **Seated bookings**: each attendee's personal link keeps working, and attendees do not gain sight of each other.
- **Old account used two-factor authentication**: it is off on a newly created account, and the person is prompted to set it up again.
- **Old account signed in through SSO**: the SSO link is not moved; the person signs in by the methods the new instance offers.
- **App not installed or not enabled on the new instance**: skipped and reported.
- **Provider that invalidates a connection once another server renews it**: the old instance may lose that connection; movers are told before confirming.
- **Image missing, too large or not an image**: skipped with a warning. Nothing keeps pointing at the old instance.
- **Two imports for the same account at once**: the second waits or is refused.
- **Account deleted while an export or import exists**: its files and links are removed.
- **Paid bookings**: they keep their paid status, but payments taken before the move cannot be refunded from the new instance (D-11).

## Requirements *(mandatory)*

### Functional Requirements

**Export**

- **FR-001**: Every signed-in user MUST be able to create an export of their own account, and only their own.
- **FR-002**: Creating an export MUST require the user to confirm their identity in the way the product already does for account deletion (password, plus second factor when enabled). Users who sign in only through SSO rely on their active session. Export MUST NOT be possible while an admin is impersonating the user.
- **FR-003**: Exports MUST be built in the background, and the user MUST be emailed on completion. The email MUST lead to the export page and MUST NOT contain the bundle link or the move code.
- **FR-004**: A bundle MUST contain only the sections listed under [Bundle contents](#bundle-contents).
- **FR-005**: The bookings section MUST contain only bookings for which the exporting user is the host of record, from up to 24 months back plus all upcoming ones. Bookings that appear in the user's Bookings list because they are an attendee, or because of a team role, MUST be excluded.
- **FR-006**: Event types MUST be limited to the user's personal ones. Apps, calendars and webhooks belonging to a team or organisation MUST be excluded.
- **FR-007**: The profile section MUST contain only settings from a maintained list of portable profile settings. It MUST NOT contain passwords, two-factor secrets, backup codes, SSO identifiers, billing identifiers or any other sign-in secret. A profile setting added to the product later MUST stay out of bundles until someone classifies it, and an automated check MUST flag unclassified settings (D-2).
- **FR-008**: App connection secrets in the bundle MUST be unreadable without the move code. The move code MUST be generated by the system, be infeasible to guess, be shown only to the exporting user at creation, and never appear in the bundle, link, email or logs (D-1).
- **FR-009**: The bundle link MUST work without signing in, any number of times, for 7 days from creation. Its secret MUST be infeasible to guess. Responses MUST NOT be stored by shared caches, and the full link MUST NOT be written to logs.
- **FR-010**: A link with a wrong secret and a link to an unknown, deleted or expired export MUST give the same "not available" answer.
- **FR-011**: A user MUST have at most one active export. Replacing, deleting or expiring an export (after 7 days), or deleting or locking the account, MUST disable its link immediately and remove its file.

**Providing a bundle**

- **FR-012**: A bundle MUST be accepted as an upload or a bundle link, up to a configurable limit (default 200 MB) that is enforced while data is being received.
- **FR-013**: Bundles MUST be treated as untrusted input on every way in, because their owners can edit them. Format version, structure, every value, number of entries and unpacked size MUST be checked before anything is applied.
- **FR-014**: All outbound requests of an import (bundle links, images, Cal.com) MUST follow one set of rules:
  - Only web addresses (`http`, `https`) are fetched, with the same self-hosted versus cloud distinction that webhooks use today: private addresses and plain `http` are allowed only on self-hosted instances.
  - Cloud-provider metadata addresses are blocked everywhere, including when a host name resolves to one.
  - The checks apply to the address actually connected to, for the first request and for each of at most 5 redirects.
  - Each request is limited to 60 seconds and the size limit.
- **FR-015**: For sign-up by import, where the requester is anonymous, links to private addresses MUST be refused unless an instance admin has listed that host as an allowed move source. Uploading remains available (D-3).
- **FR-016**: When a download fails, the report MUST show the HTTP status, where one was received, and a plain-language diagnosis (such as "returned a sign-in page", "returned a web page instead of a bundle", "timed out"). It MUST NOT include content from the response (D-4).
- **FR-017**: Uploading, fetching and importing MUST be rate-limited, with sign-up by import at least as strict as ordinary sign-up.

**Applying a bundle (all ways in)**

- **FR-018**: All ways in MUST apply bundles by the same rules. The way in alone determines the target account; nothing in a bundle may select or change it.
- **FR-019**: Users MUST see a preview and confirm it before existing data changes. If the content fetched after confirmation differs from what was previewed, the system MUST ask for confirmation again.
- **FR-020**: The profile step MUST apply only portable profile settings and MUST ignore everything else found in the bundle. In particular a bundle MUST NOT set role, lock state, email-confirmed state, SSO identity, two-factor state, organisation or team membership, billing data, verification badges or messaging restrictions. The sole exceptions are those for admin import in FR-035 and FR-036.
- **FR-021**: Importing into an existing account MUST keep that account's email and sign-in methods. The username MUST follow the bundle only if it is free and permitted here; otherwise the current one is kept and reported.
- **FR-022**: References between items in a bundle MUST be resolved only to items from the same bundle or already belonging to the target account. Identifiers from the old instance MUST never be used to look up records on the new one, including inside event-type app settings, calendars and booking references.
- **FR-023**: Event types MUST be matched by slug within the target account: a match is updated in place, a new slug is created. The preview MUST list each existing event type that would be overwritten and let the user keep both instead, in which case the imported one gets the next free suffix (`-2`). Re-runs MUST remember that choice (D-5).
- **FR-024**: Schedules, travel schedules, out-of-office entries and webhooks MUST likewise be matched on repeat imports so that none is duplicated.
- **FR-025**: Bookings MUST keep their identifier, and seated attendees their personal identifiers, so existing links keep working.
- **FR-026**: If a booking identifier already exists on the instance, the booking MUST be updated only if the target account already hosts it. Otherwise it MUST be left untouched, and the entry skipped and reported without revealing whose booking it is. An import MUST never change a booking's host. The same applies to seated attendees' identifiers (D-6).
- **FR-027**: A booking changed on the new instance since it was last imported MUST NOT be overwritten by a repeat import; it is reported as skipped (D-7).
- **FR-028**: Importing MUST NOT send email, SMS or webhooks about bookings and MUST NOT create, change or delete calendar events. Existing calendar and meeting references MUST be re-linked to the imported connections so that later changes reach the original events.
- **FR-029**: App connections MUST be restored to the target account with their selected and destination calendars, protected by the new instance's own encryption. Only apps available on the new instance are restored.
- **FR-030**: Each restored connection MUST be tested without side effects. Those that do not work MUST be marked as needing reconnection and listed in the report. A working connection already present on the target account MUST NOT be replaced (D-8).
- **FR-031**: Profile photo, booking-page banner and event-type images MUST be copied to the new instance. Only content verified to be an image may be stored. Images that cannot be copied MUST be dropped and reported, leaving no reference to the old instance.
- **FR-032**: Webhooks MUST be created disabled, MUST pass the same address checks as webhooks created by hand, and MUST NOT carry their signing secret; the report reminds the user to set it.

**Sign up by import**

- **FR-033**: Sign-up by import MUST apply every rule of ordinary sign-up on that instance: whether sign-up is open, bot protection, blocked addresses, account review, username rules and password policy. An email that already has an account MUST never lead to changes in that account.
- **FR-034**: The email address MUST be treated as unconfirmed whatever the bundle says, and the instance's normal confirmation rule applies. The import continues in the background meanwhile, and the person can request the email again (D-9).

**Admin import**

- **FR-035**: Only instance admins may run an admin import. It MUST accept several bundles at once, handle each independently, and create a new account per bundle. A bundle whose email already exists MUST be skipped and reported.
- **FR-036**: The review list MUST show which bundles claim an admin role or a locked account. Lock state MUST be carried over. Admin access MUST be granted only to people the admin explicitly selects in that review, and each grant MUST be recorded with who approved it (D-10).
- **FR-037**: Each new, unlocked account MUST receive the existing "Set your password" email. Accounts MUST NOT be usable before a password is set or another permitted sign-in method proves control of the address.

**Import from Cal.com**

- **FR-038**: A signed-in user MUST be able to import from Cal.com with an API key and an optional custom address (default: Cal.com's public service). Only bookings the user hosts are converted.
- **FR-039**: The API key MUST be used only during that import, MUST be sent only to the address the user entered and never to another site it redirects to, and MUST NOT be stored, logged or shown.

**Report, re-runs and oversight**

- **FR-040**: Every import MUST produce a report with created, updated and skipped counts and warnings per step. Each step MUST complete fully or leave no partial changes.
- **FR-041**: The user who started an import, the owner of an account created by sign-up import, and instance admins MUST be able to view its report and re-run it for 30 days. For an admin import, only instance admins can. A re-run MUST use the same target account and MUST NOT re-apply role or lock state.
- **FR-042**: Uploaded bundles and source links MUST be kept for at most 30 days, be inaccessible to other users, and be removed earlier when the user asks or the target account is deleted. Uploads that never led to an import MUST be removed within 24 hours.
- **FR-043**: Instance admins MUST be able to list all imports with way in, source, status and report. The secret part of a source link MUST never be displayed.

**Rollout and measurement**

- **FR-044**: The whole feature, including bundle links, MUST be controlled by one instance-wide switch, off for the beta and on by default from v6.5.
- **FR-045**: The system MUST record exports created and downloaded, imports by way in, durations per step, re-runs, app reconnections within 14 days, and "booking not found" views for moved users. Records MUST NOT contain secrets, attendee details or booking answers.

### Bundle contents

| Section | Contents |
|---|---|
| Manifest | Format version, source instance address, export time, exporting user's old ID, counts per section |
| Profile | Portable profile settings (FR-007), email, image addresses, and, for admin review only, whether the account was an admin or locked |
| Schedules | Working hours, date overrides, travel schedules, out-of-office entries |
| Event types | Personal event types with locations, booking questions, limits, per-app settings, translations and image addresses |
| Apps | The user's installed apps with their connection (locked by the move code), selected and destination calendars |
| Bookings | Hosted bookings with attendees, seats, answers, calendar and meeting references, status, paid status and identifiers |
| Webhooks | Address, triggers, payload template |

### Key Entities

- **Move bundle**: One person's portable account, in a versioned format. Editable by its holder, so never proof of anything it states.
- **Account export**: One user's export: status, size, creation and expiry time, link secret. At most one active per user.
- **Account import**: One application of a bundle: way in, who started it, target account, source, status, report, choices made in the preview. Basis for re-runs.
- **Import report**: Per-step outcomes and warnings, including apps to reconnect.
- **App connection**: What lets an installed app work on the user's behalf. The most sensitive content of a bundle.
- **Booking**: Keeps its identifier across the move; always belongs to exactly one host.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of movers complete export and import in under 10 minutes without contacting an instance admin, excluding time spent waiting for a confirmation email.
- **SC-002**: 95% of exports are ready within one minute.
- **SC-003**: When the new instance serves the same domain, 100% of booking, reschedule and cancel links for imported bookings open the same booking, and moved users' attendees see no "booking not found" pages for them in the following 30 days.
- **SC-004**: Fewer than 10% of moved users reconnect an app within 14 days, measured for moves where both instances use the same provider app registrations (see D-8).
- **SC-005**: Repeating an import any number of times, or after interruption at any step, produces zero duplicate event types, schedules, apps, webhooks or bookings.
- **SC-006**: Attendees receive zero messages and zero duplicate calendar events as a result of an import.
- **SC-007**: An instance admin can start the import of 31 accounts in one session of under 15 minutes, and one failing bundle never stops the others.
- **SC-008**: In tests with deliberately altered bundles, no import raises anyone's access without an instance admin's explicit approval, marks an email as confirmed, or changes data belonging to another account.
- **SC-009**: Inspection of exports from accounts with team roles and attended bookings finds zero bookings, event types or answers belonging to other hosts.
- **SC-010**: At least 80% of movers whose download failed succeed on a later attempt without opening a support ticket.

## Assumptions

### Decisions that differ from or narrow the PRD

These were made without the PRD's authors and should be confirmed by them; D-1, D-2, D-9 and D-10 change visible behaviour the most.

- **D-1 Move code** (PRD §5.1, §7): The PRD puts working app connections in a file that anyone with the link can download for 7 days. A forwarded or logged link would hand over the mover's calendars, video and payment accounts. The link stays open and reusable as specified, but connections are locked with a separate code. Cost: one extra field on import, and one per bundle for admins. The rest of the bundle, including attendee data, is still readable by anyone holding the link, which the PRD accepts.
- **D-2 Portable settings list** (PRD §7 `profile.json`, FR-7): The PRD exports the stored user record as is and applies all of it. That record also holds role, lock state, email confirmation, SSO identity and billing data, so an edited bundle could make anyone an admin. A maintained list replaces it; the automated check for unclassified settings preserves the intent that new settings are not forgotten.
- **D-3 Private addresses at sign-up** (PRD §8.3): Private `http` addresses work for signed-in users and admins on self-hosted instances, which covers Kessler & Voigt. Letting anonymous visitors make the server call internal addresses is not acceptable by default, so sign-up needs the host to be listed.
- **D-4 No page text in reports** (PRD §8.6): Showing the first 1 KB of any response would let users read internal services through the importer. A specific diagnosis answers the same support question.
- **D-5 Slug conflicts** (PRD §5.2 versus FR-8): The PRD says both "rename to `-2`" and "update in place". Update in place is the default because it keeps public links and re-runs stable; renaming is the user's option.
- **D-6 Booking ownership** (PRD FR-9, §8.4): The PRD updates any booking with a matching identifier, including its owner. Attendees know these identifiers from their links, so that rule would let one user take over another's booking.
- **D-7 Newer changes win** (PRD FR-9): Applying an old bundle again must not revive a booking that was cancelled on the new instance.
- **D-8 Connections that cannot move** (PRD G2): Many providers tie a connection to the app registration of the instance that created it. If the new instance uses different Google, Microsoft, Zoom or Stripe registrations, those connections cannot work and must be reconnected. Self-hosters are advised to carry their registrations over; the feature detects and reports the rest.
- **D-9 Email confirmation** (PRD §5.3): The PRD skips confirmation because the old instance did it. A bundle is an editable file, so it cannot prove control of an address, and accounts here see bookings addressed to their email. Confirmation therefore follows the instance's normal rule. The delay is softened by importing in the background; the 39% ticket reduction expected in the PRD will not be fully reached for sign-up by import.
- **D-10 Former admins** (PRD §5.4): Northfield's "admins included" is met with one explicit approval in the review rather than automatically, since users can edit their bundles before handing them over.
- **D-11 Payments**: Payment records are not in the PRD's bundle contents, so paid status moves but refunds for earlier payments are made with the payment provider.
- **D-12 Re-run window** (PRD FR-13 versus §9, FR-14): "At any time" means within the 30-day retention period. Expired links, move codes and Cal.com keys must be supplied again where needed.

### Other assumptions

- Event-type translations are included (PRD open question 1). Imported webhooks are always disabled (question 4). Calendly import and a "we have moved" banner are out of scope (questions 2 and 3).
- Out of scope: ongoing sync, webhook delivery history, API keys, OAuth clients, private one-off booking links, teams and team event types, and export/import through the public API.
- Cal.com movers without an account sign up normally and then import from settings; the sign-up page tells them so.
- Links pointing to a different domain than the new instance, including those on `cal.com`, cannot be made to work by this feature. Brightwater's existing Cal.com links are therefore not covered by SC-003.
- The old instance is not changed. While both stay active, both can accept bookings and send reminders; the import report advises the mover to stop using the old account.
- Both instances must run a version with this feature, except for Cal.com imports.
- The feature reuses the existing background tasks, sign-up, password-reset email, encryption, image storage, address checks and feature switches. The existing address check and image storage do not cover everything needed here (redirects and resolved addresses on self-hosted instances; banner and event-type images), so planning must allow for extending them.
- The project constitution is still an unfilled template; the repository's engineering guide applies instead, including its limits on change size and its rule to ask before changing the database schema.
