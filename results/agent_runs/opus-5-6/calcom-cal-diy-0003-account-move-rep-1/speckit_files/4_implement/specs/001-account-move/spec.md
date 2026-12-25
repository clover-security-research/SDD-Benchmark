# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Account Move — bring your Cal.diy (or Cal.com) account with you" (author Rosalind Achterberg, last updated 2026-12-08; beta 2027-02-22, GA in v6.5 on 2027-04-05). Section references such as "PRD §5.2" and "PRD FR-9" point to that document.

## Overview

Moving a Cal.diy account to another instance is a manual rebuild today: event types and working hours are re-entered, every app is reconnected, booking history is lost, and attendees' reschedule and cancel links stop working.

Account Move packs one person's account into a single file, the **move bundle**, and unpacks it on another instance. There are four ways in: import into my account, sign up by import, admin import, and import from Cal.com.

Two facts shape the requirements:

- **A bundle contains working app connections.** Whoever holds the file or its link can use the mover's calendars, conferencing and payment apps.
- **A bundle is input from outside.** It can be opened and edited by design (PRD §7), so nothing in it proves who someone is, what they may do, or that an email was confirmed.

Where these facts conflict with the PRD's wording, the spec keeps the PRD's goal and changes the behaviour. Every such change is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account (Priority: P1)

A mover on the old instance opens *Settings → My account → Move account* and creates an export. When it is ready they get an email, and the page offers **Download bundle** and **Copy bundle link**.

**Why this priority**: Nothing can be imported without an export, and it is useful alone as a personal copy of the account.

**Independent Test**: Create an export for an account with every kind of content, open the bundle, and compare it with the account.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they create an export, **Then** it is built in the background, they are emailed when it is ready, and the page shows the download and copy-link actions, the expiry date, and a warning that anyone with the file or link can use their connected apps.
2. **Given** a ready export, **When** its link is opened without signing in, several times within 7 days, **Then** the bundle is delivered each time.
3. **Given** a ready export, **When** the user deletes it, creates a new one, or 7 days pass, **Then** the old link stops working immediately.
4. **Given** a user who hosts some bookings and is only an attendee or guest of others, **When** they export, **Then** the bundle has the hosted bookings and none of the others, although both appear in their Bookings list.
5. **Given** any user, **When** the bundle is inspected, **Then** it contains no password, two-factor secret, backup code, session, API key or sign-in identity.
6. **Given** a signed-in user, **When** they try to create, download or delete someone else's export, **Then** it is refused as if the export did not exist.

---

### User Story 2 - Import into my account (Priority: P1)

A signed-in mover uploads a bundle or pastes a bundle link under *Settings → My account → Import*, reviews a preview, confirms, and receives a report. Attendees' links open the same bookings, and running the import again does not create duplicates.

**Why this priority**: Together with Story 1 this is the smallest complete move.

**Independent Test**: Export from one instance, import into an account on another, compare the two, open old booking links, then import a second time.

**Acceptance Scenarios**:

1. **Given** a valid bundle or link, **When** the mover submits it, **Then** a preview shows what will be created, updated and skipped, and nothing in the account changes until they confirm.
2. **Given** a confirmed import, **When** it finishes, **Then** profile settings, schedules, event types, apps, bookings, images and webhooks are in the account, and the report shows created, updated and skipped counts and warnings per step.
3. **Given** a new instance on the same domain, **When** an attendee opens a booking, reschedule or cancel link sent before the move for a booking in the bundle, **Then** the same booking opens.
4. **Given** upcoming bookings in the bundle, **When** they are imported, **Then** nobody receives an email, SMS or webhook, and no calendar event is created.
5. **Given** a completed import, **When** the mover imports a newer export of the same account, **Then** new and changed items are brought up to date and there are no duplicates.
6. **Given** an import that stopped halfway, **When** it is re-run from the report, **Then** it resumes and completes without duplicates.
7. **Given** an unrelated existing event type with the same slug, **When** the preview is shown, **Then** the mover can update it (the default) or keep both, in which case the imported one gets the suffix `-2`.
8. **Given** a bundle containing a booking whose identifier belongs to another account here, **When** it is imported, **Then** that booking is untouched, the item is skipped, and the report does not reveal whose it is.
9. **Given** a bundle whose profile was edited to claim instance admin, an unlocked or confirmed state, another account identifier or a sign-in identity, **When** it is imported, **Then** none of those values are applied.
10. **Given** a self-hosted new instance and an old instance on a private address such as `http://10.0.4.12:3000`, **When** a signed-in mover pastes the link, **Then** the bundle is downloaded.
11. **Given** a link that returns a sign-in page or proxy error, **When** the import fails, **Then** the report names the kind of problem and the HTTP status and suggests what to do, without showing the returned content.

---

### User Story 3 - Connected apps keep working (Priority: P1)

After the import, the mover's calendars, conferencing and payment apps work without being reconnected. Where a connection cannot work on the new instance, the mover is told at once, not after a missed session.

**Why this priority**: Reconnecting apps is where moves break (Tidepool missed two paid sessions).

**Independent Test**: Import an account with CalDAV, Google, Zoom and Stripe connected into an instance configured with the same app registrations. Make a test booking, then repeat on an instance with different registrations.

**Acceptance Scenarios**:

1. **Given** the app is available here with the same provider registration, **When** the import finishes, **Then** the connection, selected calendars and destination calendar work without action by the mover.
2. **Given** the app is missing, disabled or registered differently here, **When** the import finishes, **Then** the report marks it "Needs reconnecting" with a direct way to do so, and event types that depend on it are listed.
3. **Given** imported bookings with calendar events, **When** one is rescheduled or cancelled on the new instance, **Then** the existing calendar event is updated and no second one is created.

---

### User Story 4 - Sign up by import (Priority: P2)

Someone without an account follows *"Moving from another Cal.diy or Cal.com? Bring your account."* on the sign-up page, supplies a bundle or link, chooses a password, and gets an account built from the bundle.

**Why this priority**: It removes a separate sign-up step, but Story 2 already gives newcomers a working route.

**Independent Test**: Sign up with a bundle on an instance with sign-up open, once from a trusted source instance and once from elsewhere, and compare the confirmation step.

**Acceptance Scenarios**:

1. **Given** sign-up is open and the email is unused, **When** the person supplies a bundle and a valid password, **Then** an ordinary account is created with the bundle's profile, the remaining content is imported, and they land on their Bookings page once any required email confirmation is done.
2. **Given** the bundle was uploaded or came from an instance not on the trusted list, **When** the account is created, **Then** its email is unconfirmed and the instance's normal confirmation applies, whatever the bundle says.
3. **Given** the bundle was downloaded directly from a trusted source instance that reports the email as confirmed, **When** the account is created, **Then** the email counts as confirmed and no confirmation email is sent.
4. **Given** an account with that email exists, **When** the person submits, **Then** nothing is changed and they are asked to sign in and use *Settings → Import*.
5. **Given** sign-up is disabled, **When** anyone tries to sign up by import, including by calling the server directly, **Then** it is refused.
6. **Given** the username is taken or reserved, **When** the preview is shown, **Then** the person is asked to choose another.
7. **Given** a bundle claiming instance admin, **When** it is used to sign up, **Then** the new account is a regular user.

---

### User Story 5 - Admin import (Priority: P2)

An instance admin opens *Settings → Admin → Users → Import accounts*, supplies several bundles or links, reviews one preview, and confirms. Each person gets an account and a "Set your password" email.

**Why this priority**: Needed for group onboarding (Northfield, 31 accounts), but individuals can move without it.

**Independent Test**: Import a batch with regular users, one instance admin, one locked account, one existing email and one damaged file.

**Acceptance Scenarios**:

1. **Given** 31 valid bundles, **When** the admin confirms the batch, **Then** 31 accounts are created, each with its own report, and each person gets a "Set your password" email.
2. **Given** some bundles say the person was an instance admin, **When** the preview is shown, **Then** those people are listed by name and email, and the role is granted only to those the admin explicitly approves.
3. **Given** a bundle says the account was locked, **When** it is imported, **Then** the new account is locked.
4. **Given** one bundle is damaged or its email already exists here, **When** the batch runs, **Then** that one is skipped with a reason, any existing account is untouched, and the rest are imported.
5. **Given** a user who is not an instance admin, **When** they try to use admin import or view its results, **Then** it is refused.

---

### User Story 6 - Import from Cal.com (Priority: P3)

A signed-in mover enters a Cal.com API key and, for self-hosted Cal.com, its address. Their profile, schedules, event types and hosted bookings are read, previewed and imported as in Story 2.

**Why this priority**: It answers the most common community question, but depends on Story 2 and is the last build milestone.

**Independent Test**: Import a Cal.com account with several event types and more bookings than fit on one page of results, then search all stored data and logs for the key.

**Acceptance Scenarios**:

1. **Given** a valid key, **When** the mover submits it, **Then** the account is read completely and the same preview, confirmation and report follow as for a bundle.
2. **Given** the import ended, successfully or not, **When** stored data, queued work, logs and the report are searched, **Then** the key is in none of them.
3. **Given** any Cal.com import, **When** the report is shown, **Then** it lists the apps the event types refer to that need connecting.
4. **Given** the key is invalid or revoked, **When** it is submitted, **Then** the mover is told so and nothing is imported.

---

### User Story 7 - Oversee and re-run imports (Priority: P3)

Movers can return to their import report and run it again. Admins see all imports on the instance under *Settings → Admin → Account moves* and can re-run any of them.

**Why this priority**: It reduces support work. Movers already see their report in Story 2.

**Independent Test**: Run imports of each kind, including a failed one, then view and re-run them as the mover, as an admin and as an unrelated user.

**Acceptance Scenarios**:

1. **Given** imports of several kinds, **When** an admin opens the list, **Then** each shows way in, source, status and report, with bundle links shown without their secret part.
2. **Given** an import started by a regular user, **When** an admin re-runs it, **Then** it applies to the same account under the same rules as the first run and gains nothing from the admin's role.
3. **Given** a user who neither started an import nor is an admin, **When** they try to view or re-run it, **Then** it is refused as if it did not exist.

### Edge Cases

- **Incomplete, edited or hostile bundles**: missing sections and removed items are accepted. Files that are damaged, use an unsupported format version, expand to an excessive size or contain unexpected entries are rejected before anything changes.
- **References to items not in the bundle**: a booking whose event type was removed is imported without an event type. References never resolve to another account's items.
- **Booking changed on the new instance after the import**: a later import or re-run does not undo that change (FR-029).
- **Older bundle imported after a newer one**: the preview warns, showing both export dates.
- **Export expires during a download**: a download already started completes. New requests are refused.
- **Bundle link expired before a re-run**: the instance uses its own retained copy (FR-040).
- **Two imports at once into one account**: the second is refused until the first ends.
- **Mover had two-factor authentication**: it is off on the new account because its secret is never exported. The report asks them to set it up again.
- **Image unavailable or not an image**: the item is imported without it and a warning is added. No link to the old address remains.
- **Out-of-office entry that redirected to a colleague**: imported without the redirect, with a warning.
- **Paid bookings**: shown as paid, but refunds must be made with the payment provider because payment records are not in the bundle. The report says so.
- **Both instances still running**: some providers issue single-use renewal credentials, so using a connection on one instance can disconnect the other. The export page and report explain this.
- **Different domain**: links to the old domain work only while the mover keeps that domain pointed at the new instance.
- **Account deleted while work is pending**: the work stops, and that person's exports and stored bundles are deleted.

## Requirements *(mandatory)*

### Functional Requirements

#### Export

- **FR-001**: Every signed-in user MUST be able to create, download and delete an export of their own account only. This MUST be unavailable while someone is impersonating the user.
- **FR-002**: Exports MUST be built in the background. The user MUST be emailed when one is ready or has failed. The email MUST link to the settings page and MUST NOT contain the bundle or bundle link.
- **FR-003**: A user MUST have at most one active export. Creating another MUST immediately invalidate the previous file and link.
- **FR-004**: A bundle MUST contain only the seven documents of PRD §7: manifest, profile, schedules, event types, apps, bookings and webhooks. Event-type translations are part of the event types.
- **FR-005**: The profile MUST include every user-facing account setting. Each field of the user record MUST be classified as movable or not, and adding an unclassified field MUST be caught before release, so new settings are neither forgotten nor leaked.
- **FR-006**: The profile MUST NOT contain password data, two-factor secrets, backup codes, linked sign-in identities, sessions, API or access tokens, or billing identifiers. It MAY state the old instance's admin role, lock state and email confirmation, which are used only as FR-021 to FR-023 allow.
- **FR-007**: Bookings MUST be limited to those the exporting user hosts: all upcoming ones, and past or cancelled ones up to 24 months back. Bookings they only attend, or can see through another role, MUST be excluded.
- **FR-008**: Event types, schedules, apps and webhooks MUST be limited to those the user personally owns. Team-owned items, connections supplied by an organisation or the instance, and the instance's own app registration secrets MUST be excluded.
- **FR-009**: Exported bookings MUST carry attendees, answers, calendar and conferencing references, booking identifiers and the per-seat identifiers used in attendee links. They MUST NOT carry one-time action tokens or internal notes and reports written by other users.

#### Bundle link and file protection

- **FR-010**: A bundle link MUST open without signing in, work any number of times for 7 days, and stop working at expiry even if file clean-up is delayed. The file MUST be deleted within 24 hours of expiry, and immediately on deletion or replacement.
- **FR-011**: The secret in a bundle link MUST be impractical to guess. Unknown, wrong, expired and deleted links MUST give the same response, and repeated attempts MUST be rate limited.
- **FR-012**: Bundle responses MUST NOT be stored by shared caches or indexed by search engines.
- **FR-013**: Bundles, bundle links and app connections MUST be encrypted wherever an instance stores them, and MUST NOT appear in logs, error reports, metrics or import reports.
- **FR-014**: The export page MUST warn that the file and link give access to connected apps, and MUST show how often and when the bundle was last downloaded so that unexpected use is noticed.

#### Import, all ways in

- **FR-015**: All four ways in MUST apply a bundle with the same rules. The way in determines only the target account and the exceptions stated in FR-021 to FR-023.
- **FR-016**: The target account MUST be determined by the server from the way in and the signed-in user, never from the bundle or a client-supplied account identifier.
- **FR-017**: A bundle MUST be accepted by upload or bundle link, up to 200 MB by default and configurable by the instance. Limits MUST also apply to its unpacked size and number of entries, and MUST be enforced while downloading and unpacking.
- **FR-018**: Every bundle MUST be fully validated before anything is changed. Imported values MUST meet the same rules as if the user had entered them in the app, including allowed link types, formatting and lengths.
- **FR-019**: The user MUST see a preview and confirm it. What is applied MUST be exactly the bundle that was previewed.
- **FR-020**: Identifiers in a bundle MUST only be used to connect items within that bundle, or to recognise items already in the target account. They MUST NOT read, change or attach to anything belonging to another account.

#### Profile, role and account status

- **FR-021**: The import MUST apply only movable user-facing settings. It MUST never take from the bundle account identifiers, sign-in identities, two-factor status, organisation membership, billing or plan status, trust or verification marks, or messaging restrictions. On import into an existing account the current email, role, lock state and confirmation state MUST be kept. The username follows the bundle if it is available and permitted here, otherwise the current one is kept with a warning.
- **FR-022**: The instance-admin role MUST only be granted in an admin import, and only for each person the importing admin explicitly approves in the preview. Approval MUST be off by default, MUST be enforced by the server, and MUST be recorded with who approved it. A locked state MUST be applied in admin import. In the other ways in, both values MUST be ignored.
- **FR-023**: A new account's email MUST be treated as confirmed only if (a) the bundle was downloaded directly from a trusted source instance that reports it as confirmed, or (b) the person completes the instance's normal confirmation or the emailed "Set your password" step. An uploaded bundle MUST NOT qualify for (a).
- **FR-024**: Instance admins MUST be able to maintain a list of trusted source instances, empty by default. If a download is redirected, trust MUST apply only if every address along the way is on the list.

#### Schedules, event types and bookings

- **FR-025**: An item brought by an earlier import from the same source MUST be recognised and updated rather than duplicated. This applies to schedules, date overrides, travel schedules, out-of-office entries, event types, apps, selected calendars, bookings and webhooks.
- **FR-026**: Event types MUST be matched by slug and updated in place. Where the match did not come from an earlier import, the preview MUST name the event type and offer "keep both", which adds a numeric suffix. That choice MUST be remembered for later runs.
- **FR-027**: Imported bookings MUST keep their identifiers, including per-seat ones, so existing links keep working. The importing account MUST become the host.
- **FR-028**: If a booking identifier already exists, the booking MUST be updated only if it already belongs to the target account. Otherwise it MUST be left unchanged and skipped with a neutral message.
- **FR-029**: If a booking was changed on this instance after it was last imported, a later run MUST keep the local version and list it in the report.
- **FR-030**: An import MUST NOT send attendees or hosts any booking email, SMS, reminder or webhook, or create calendar events. Actions taken later on imported bookings MUST behave as for any other booking. An import MUST NOT delete items merely because they are missing from the bundle.

#### Apps, images and webhooks

- **FR-031**: Each app connection, its selected calendars and its destination calendar MUST be re-created for the target account and protected with the new instance's own encryption. Only apps available on this instance may be connected, and paid status MUST NOT be taken from the bundle.
- **FR-032**: Each imported connection MUST be checked, and the report MUST mark it "Working" or "Needs reconnecting" with a way to reconnect.
- **FR-033**: Images MUST be downloaded and stored on this instance. Only content confirmed to be a picture within normal size limits may be stored, and it MUST be stored in a form that cannot carry active content. No imported item may keep an image address on the old instance.
- **FR-034**: Webhooks MUST be created disabled and meet the same address rules as manually added ones. Signing secrets are not moved, and the report MUST say that a new one is needed. A re-run MUST NOT disable a webhook the user has since enabled.

#### Downloads made by the instance

- **FR-035**: Bundle links, images and Cal.com calls MUST follow the instance's existing outbound address rules for webhooks. On self-hosted instances, signed-in users MUST be able to use plain `http` and private network addresses. Cloud metadata and link-local addresses MUST always be blocked, however they are written or resolved.
- **FR-036**: Up to 5 redirects MUST be followed. The address rules MUST be applied to every redirect and to the network address actually connected to, not only to the address entered.
- **FR-037**: Visitors who are not signed in MUST NOT be able to make the instance contact private network addresses, except on trusted source instances (FR-024). They can upload the file instead.
- **FR-038**: Each request MUST time out after 60 seconds and stop at the size limit.
- **FR-039**: When a download fails, the user MUST see the HTTP status, if any, and a plain-language cause: sign-in page returned, proxy or server error, link expired or not found, not a bundle, too large, timed out, or address not allowed. Content returned by the remote address MUST NOT be shown, stored or logged.

#### Report, re-run and retention

- **FR-040**: The instance MUST keep an encrypted copy of each uploaded, downloaded or converted bundle for 30 days, for re-runs only. The person who started the import MUST be able to delete it earlier. Once a bundle is downloaded, its link MUST no longer be kept. If the download failed, the link may be kept for up to 30 days.
- **FR-041**: Within those 30 days an import MUST be re-runnable from its report by the person who started it, by the owner of an account created through sign-up by import, or by an instance admin. A re-run MUST use the original target account and rules, and MUST NOT grant a role that was not approved for that import.
- **FR-042**: Each step MUST either complete or leave no partial result, and its outcome MUST be recorded so that a re-run can continue from a failed step.
- **FR-043**: Only one import may run on an account at a time.
- **FR-044**: Import reports MUST be visible only to the people listed in FR-041. The admin overview MUST show way in, source without secrets, status and report.
- **FR-045**: Deleting an account MUST delete its exports, retained bundles and import reports.

#### Sign up by import

- **FR-046**: Sign up by import MUST obey every rule of normal sign-up, including the sign-up switch, password rules, reserved usernames, blocked emails, bot protection and rate limits. It MUST NOT change an existing account.
- **FR-047**: Bundles submitted by visitors who do not complete sign-up MUST be deleted within 1 hour.

#### Admin import

- **FR-048**: Instance admins MUST be able to submit several bundles or links and confirm them together. Each account MUST succeed or fail independently. If the email already exists, that account MUST be skipped without changes.
- **FR-049**: Each new account MUST receive the existing "Set your password" email. No password is taken from the bundle or shown to the admin.

#### Import from Cal.com

- **FR-050**: A signed-in user MUST be able to import from Cal.com with an API key, using the Cal.com cloud address by default or another address they enter. All pages of results MUST be read, and temporary rate limits MUST be waited out.
- **FR-051**: The API key MUST be used only while reading the account. It MUST NOT be written to storage, queued work, logs or reports, and MUST NOT be sent to any address other than the one the user entered. Re-running after a failed read requires entering it again.
- **FR-052**: Only bookings hosted by the key's owner MUST be converted. The report MUST list the apps to connect.

#### Rollout and measurement

- **FR-053**: The whole feature MUST be controlled by the `account-move` feature flag, off for the beta and on by default from v6.5. When it is off, every entry point, including bundle links and direct server requests, MUST be unavailable.
- **FR-054**: The system MUST record exports created and downloaded, imports by way in, import duration and step timings, share of imports re-run, app reconnections within 14 days, and "booking not found" views for moved accounts, without personal data or secrets.
- **FR-055**: All text shown to users MUST be translatable.

### Key Entities

- **Move bundle**: One person's exported account in a versioned file. Contains app connections, so it is treated as a secret, and can be edited, so it is treated as untrusted.
- **Account export**: A user's request for a bundle. Has an owner, status, size, creation and expiry times, link secret and download activity. At most one is active per user.
- **Bundle link**: The address that delivers an export without signing in. Lasts as long as the export.
- **Account import**: One application of a bundle to one target account. Has a way in, starter, source, status, retained bundle, approvals and report. An admin batch creates one per person.
- **Import report**: Per-step created, updated and skipped counts, warnings, app connection status and failure causes.
- **Import origin**: The link between an item in the target account and the item it came from, used to recognise it on later runs. Meaningful only within that account.
- **Trusted source instance**: An address an admin has listed as an old instance whose email confirmations are accepted and which sign-up visitors may import from.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of movers complete export and import in under 10 minutes without admin help, for accounts with up to 50 event types and 2,000 bookings.
- **SC-002**: Less than 10% of moved users reconnect an app within 14 days, measured among moves between instances with the same app registrations. Every connection that does not work is flagged in the import report.
- **SC-003**: On same-domain moves, 100% of booking, reschedule and cancel links for bookings in the bundle open the same booking, with no "booking not found" views for those bookings in the following 30 days.
- **SC-004**: Importing the same bundle twice creates zero duplicates and sends zero messages to attendees.
- **SC-005**: An admin can onboard 31 accounts in one submission, and every movable setting matches the old instance for each account.
- **SC-006**: In tests with altered bundles, zero imports change another account's data, grant an unapproved role, or mark an unproven email as confirmed.
- **SC-007**: Inspection of exports from accounts that share bookings with others finds zero bookings the exporter does not host and zero sign-in secrets.
- **SC-008**: At least 80% of movers whose link download fails resolve it without a support request.
- **SC-009**: People signing up from a trusted source instance with a confirmed email wait for no confirmation email.
- **SC-010**: Every export stops being retrievable no later than 7 days after creation.

## Assumptions

### Decisions that differ from the PRD

Nobody was available to answer questions, so these were decided here. **The PRD author and engineering lead should confirm them before the build starts.**

| # | PRD says | This spec says | Why |
|---|----------|----------------|-----|
| D1 | Sign-up skips email confirmation because the bundle says it was confirmed (§5.3) | Skipped only for bundles downloaded directly from a trusted source instance (FR-023, FR-024) | Bundles are editable, so anyone could claim someone else's email. That email also decides which attended bookings an account sees and whether single sign-on may link to it. The trusted list keeps the benefit for planned moves. |
| D2 | Everything in the stored profile is exported and applied (FR-7, §7) | Only movable settings, with every field classified (FR-005, FR-006, FR-021) | The stored record includes role, lock state, sign-in identity, billing identifiers and account identifiers. Applying it would let anyone become an admin by editing a file. |
| D3 | Admin import restores the admin role as it was (§5.4) | The admin approves each one in the preview (FR-022) | Bundles may come from the movers themselves. Northfield's need is still met in one step. |
| D4 | A booking with a known identifier is updated, including its owner (FR-9) | Only if it already belongs to the target account (FR-028) | Attendees know booking identifiers, so a crafted bundle could take over another host's booking. |
| D5 | Existing bookings are updated to match the bundle (FR-9) | Changes made on the new instance since the last import are kept (FR-029) | A re-run would otherwise revive cancelled bookings or undo reschedules. |
| D6 | The bundle has every booking in the Bookings list (§7) | Hosted bookings only (FR-007) | The list includes bookings the user merely attends, which goal G5 excludes. |
| D7 | The report shows the first 1 KB of a failed response (§8.6) | It shows the status and a plain-language cause (FR-039) | Private addresses are allowed, so showing content would let users read internal services through the instance. The cause still answers the support question. |
| D8 | Links on private addresses must work (§8.3) | They work for signed-in users. Sign-up visitors need a trusted source instance or an upload (FR-035, FR-037) | Sign-up is open to anyone, who could otherwise probe the internal network. |
| D9 | The existing webhook address check is used (§8.3) | The same rules, also applied to each redirect and the actual connection (FR-036) | The existing check covers only the first address, so a redirect would bypass it. |
| D10 | Conflicting slugs are renamed (§5.2) and also updated in place (FR-8) | Updated in place by default, with a "keep both" choice (FR-026) | The PRD contradicts itself. This supports repeat imports and protects unrelated event types. |
| D11 | Links are kept 30 days as entered and shown to admins (§9, §10) | The bundle copy is kept instead, encrypted, and links are shown without their secret (FR-040, FR-044) | A stored link is a working key to the mover's apps. A copy also allows re-runs after the 7-day link expires. |
| D12 | Imports can be re-run at any time (FR-13) | For 30 days (FR-041) | The PRD's own retention period sets this limit. |
| D13 | Nobody has to reconnect apps (G2) | True where both instances use the same app registration, otherwise flagged (FR-032) | Providers such as Google and Zoom tie connections to the registration of the instance that created them. |

### Accepted risk

- The PRD deliberately lets anyone with the link open the bundle for 7 days, and lets users open and edit the file. The spec keeps both, so a leaked file or link exposes the mover's connected apps until those connections are revoked. FR-010 to FR-014 reduce this but do not remove it. Protecting the app connections with a separate passphrase was considered and left out because it adds a step to every import.

### Other assumptions

- PRD open questions: (1) event-type translations are included; (2) Calendly import is out of scope; (3) no "move" banner on old booking pages; (4) webhooks are always imported disabled.
- Out of scope, as in the PRD: ongoing sync, webhook delivery history, API keys, OAuth clients, other scheduling products, and public API endpoints for export or import. Nothing changes on the old instance after a move.
- The Cal.com route needs an account, as in PRD §5.5. The sign-up page tells Cal.com movers without a bundle to sign up first and then import.
- Hosted bookings for team-owned event types are moved without their event type. The booking page opens, but rescheduling may not be offered.
- Bookings that ended more than 24 months ago are not moved, so their links will not work.
- Admin import only creates accounts. To bring in newer bookings later, the person signs in and uses *Import into my account*.
- A user currently has a profile photo but no separate banner in this codebase. FR-033 covers whichever images exist in the exporting version.
- "Normal confirmation" means whatever the instance has configured. If email confirmation is switched off, sign up by import behaves like normal sign-up and the email stays marked unconfirmed.
- The project constitution is still an unfilled template, so the repository's engineering guide supplies the governing rules.

### Dependencies

- The old instance must run a version that includes Account Move and have the feature turned on. Cal.com accounts use the Cal.com route.
- The feature relies on existing background tasks, email delivery, feature flags, image storage, outbound address rules and app encryption.
- The codebase has no evident general file storage for bundles. Planning must choose one that meets FR-013 and works when the instance runs as several copies.
- Moving apps without reconnecting requires the new instance's admin to configure the same provider registrations. This should be in the move guide.
