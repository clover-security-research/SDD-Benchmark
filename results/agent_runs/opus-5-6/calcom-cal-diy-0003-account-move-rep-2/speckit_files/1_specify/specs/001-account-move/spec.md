# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Account Move — bring your Cal.diy (or Cal.com) account with you" (Rosalind Achterberg, last updated 2026-12-08, approved for build; beta 2027-02-22, GA v6.5 2027-04-05)

## Overview

Account Move packs a Cal.diy account into one file, the **move bundle**, and unpacks it on another instance. There are four ways in: import into my account, sign up by import, admin import, and import from Cal.com. The aims are that a move takes minutes, connected apps keep working, attendees' existing links keep working, and an import can safely be repeated.

One fact shapes many requirements below: **a bundle is a file its holder can edit**. The product deliberately supports removing items from it, and nothing in it proves who made it. The new instance therefore treats every value in a bundle as a request from the person importing it, never as evidence of identity, permission or ownership.

Where this specification departs from the PRD, the change is listed under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export my account (Priority: P1)

A mover opens *Settings → My account → Move account* on the old instance, confirms it is them, and creates an export. When it is ready they receive an email, and the page offers **Download bundle** and **Copy bundle link**. They are also shown a **move code** that unlocks the app connections inside the bundle.

**Why this priority**: Nothing can be imported between Cal.diy instances without a bundle.

**Independent Test**: Export an account with known content, open the archive, and compare it with the account.

**Acceptance Scenarios**:

1. **Given** a signed-in user who has just confirmed their identity, **When** they create an export, **Then** it is built in the background, they are emailed when it is ready, and the page shows the download, the link and its expiry time.
2. **Given** a ready export, **When** the link is opened without a session several times within 7 days, **Then** the bundle downloads each time.
3. **Given** a ready export, **When** it is deleted, replaced by a newer export, or 7 days pass, **Then** the file is removed and the link stops working.
4. **Given** a team admin whose Bookings list also shows colleagues' bookings and bookings they attend, **When** they export, **Then** the bundle contains only bookings they host.
5. **Given** someone who has a bundle but not its move code, **When** they inspect it, **Then** they cannot read any app connection secret.
6. **Given** an admin impersonating a user, **When** they try to create or download that user's export, **Then** it is refused.

---

### User Story 2 - Import into my account (Priority: P1)

A signed-in mover opens *Settings → My account → Import*, uploads a bundle or pastes a bundle link, enters the move code, reviews a preview and confirms. The import runs in the background and ends in a report.

**Why this priority**: Together with export this is the smallest complete move, and every other way in uses the same steps.

**Independent Test**: Import a bundle into an empty account and into one with existing content, then compare the results with the preview and the old account.

**Acceptance Scenarios**:

1. **Given** a valid bundle, **When** the mover uploads it or pastes its link, **Then** the preview shows what will be created, updated and skipped, and nothing changes until they confirm.
2. **Given** an event type in the bundle whose slug the account already uses, **When** the preview is shown, **Then** it is marked "will be updated", and the mover can choose "keep both", which imports it under the slug with `-2` added.
3. **Given** a new instance serving the same domain, **When** an attendee opens a booking, reschedule or cancel link sent before the move, **Then** the same booking opens.
4. **Given** a bundle edited to say the person is an instance admin, **When** a regular user imports it, **Then** they remain a regular user and the report lists the ignored value.
5. **Given** a bundle containing a booking `uid` that belongs to another person on the new instance, **When** it is imported, **Then** that booking is unchanged and the item is reported as skipped.
6. **Given** a completed import, **When** the attendees' inboxes and connected calendars are checked, **Then** the import sent no message and created no calendar event.

---

### User Story 3 - Apps keep working (Priority: P1)

After the move, the mover's calendars, conferencing and payment apps are connected as before, including selected calendars and the destination calendar. Any app that cannot be carried over is clearly named, with a link to reconnect it.

**Why this priority**: "Reconnecting everything is the part that breaks"; a silently broken connection means missed or double-booked sessions.

**Independent Test**: Move an account with Google Calendar, CalDAV, Zoom and Stripe between instances with matching app configuration, then again to one with different configuration.

**Acceptance Scenarios**:

1. **Given** the same apps are configured with the same provider registration on both instances, **When** the bundle and move code are imported, **Then** each verified app works without reconnecting.
2. **Given** an app that is not enabled, or whose provider rejects the moved connection, **When** the import finishes, **Then** the report says "Reconnect needed" for that app and it is not shown as working.
3. **Given** a missing or wrong move code, **When** the mover continues without it, **Then** everything except app connections is imported and the report lists the apps to reconnect.
4. **Given** a bundle edited to name someone else's payment account, **When** it is imported, **Then** the connection is not created and the mover is asked to reconnect.
5. **Given** an event type that referred to a connection by its old identifier, **When** it is imported, **Then** it refers to the mover's own new connection or to none, never to another user's.

---

### User Story 4 - Re-run an import safely (Priority: P1)

An import stops halfway, or the mover exports again a day later with newer bookings. They run the import again and the account is brought up to date without duplicates.

**Why this priority**: Moves happen over unreliable networks and over several days; without this a failure leaves an unusable account.

**Independent Test**: Interrupt an import at each step, re-run it, and compare with an uninterrupted import. Then import a newer export.

**Acceptance Scenarios**:

1. **Given** an import that failed at any step, **When** it is re-run, **Then** the result equals that of an uninterrupted import, with no duplicates.
2. **Given** a newer export of the same account, **When** it is imported, **Then** new bookings are added and changed ones updated.
3. **Given** an imported booking that was cancelled or rescheduled on the new instance, **When** an import is re-run, **Then** the newer change is kept and the report says so.
4. **Given** a bundle link that has expired, **When** the import is re-run, **Then** the mover is asked for a new link or file.
5. **Given** an import already running for an account, **When** another is started for it, **Then** the second is refused with an explanation.

---

### User Story 5 - Sign up by import (Priority: P2)

Someone new to the instance chooses "Bring your account" on the sign-up page, provides a bundle and a password, and gets an account with their profile, event types and bookings.

**Why this priority**: It removes a step for people without an account, but Story 2 already gives them a path after ordinary sign-up.

**Independent Test**: Sign up with a bundle on instances with email confirmation on and off, with sign-up closed, and with an email already in use.

**Acceptance Scenarios**:

1. **Given** open sign-up and an unused email, **When** the person provides a bundle and a password, **Then** the account is created, the import runs, and they arrive at their Bookings page once the instance's normal sign-up conditions are met.
2. **Given** an instance that requires email confirmation, **When** someone signs up with a bundle that says its email is confirmed, **Then** the new account's email is still unconfirmed and the normal confirmation is sent, while the import proceeds without waiting for it.
3. **Given** a bundle whose email already has an account, **When** the person submits it, **Then** no account is created or changed and they are asked to sign in and import from Settings.
4. **Given** a username that is taken or not allowed, **When** the account is being created, **Then** the person is asked to choose another.
5. **Given** sign-up is closed, **When** someone tries to sign up by import, by any route, **Then** it is refused.

---

### User Story 6 - Admin import (Priority: P2)

An instance admin opens *Settings → Admin → Users → Import accounts*, adds several bundles with their move codes, reviews one row per account, and confirms. Each person gets an account and a "Set your password" email.

**Why this priority**: Needed for group onboarding (Northfield, 31 advisors), but smaller moves work without it.

**Independent Test**: Import 31 bundles at once, including former admins, one locked account, one damaged file and one email already in use.

**Acceptance Scenarios**:

1. **Given** 31 valid bundles, **When** the admin confirms once, **Then** 31 accounts are created and imported, each with its own status and report.
2. **Given** a bundle that says its owner was an instance admin, **When** the review is shown, **Then** the row is flagged, the account will be a regular user by default, and it becomes an admin only if the importing admin selects that for that row.
3. **Given** a bundle for a locked account, **When** it is imported, **Then** the new account is locked.
4. **Given** one damaged bundle among several, **When** the batch runs, **Then** only that one fails.
5. **Given** a bundle whose email already has an account, **When** the review is shown, **Then** the row is skipped unless the admin explicitly chooses to update that account; updating never changes its email, role, lock state or sign-in settings.

---

### User Story 7 - Import from Cal.com (Priority: P2)

A signed-in mover chooses *From Cal.com*, pastes an API key and, for self-hosted Cal.com, changes the URL. Their profile, schedules, event types and hosted bookings go through the same preview, import and report.

**Why this priority**: The most requested move, but it depends on the import path from Story 2.

**Independent Test**: Import a Cal.com test account with known content, then search the instance's stored data and logs for the API key.

**Acceptance Scenarios**:

1. **Given** a valid key, **When** the mover continues, **Then** they see the same preview as for a bundle.
2. **Given** a finished, failed or abandoned import, **When** stored data and logs are searched, **Then** the API key is not found.
3. **Given** apps in use on Cal.com, **When** the import finishes, **Then** the report lists the apps to reconnect that can be recognised from the imported event types and bookings.
4. **Given** a Cal.com import, **When** it is re-run, **Then** the mover is asked for the key again.

---

### User Story 8 - Understand and oversee imports (Priority: P3)

A mover whose import failed can see why and what to do. An instance admin can see all imports on the instance under *Settings → Admin → Account moves* and re-run them.

**Why this priority**: Reduces support work, but does not block a successful move.

**Independent Test**: Trigger each failure type and compare what the mover, an admin and an unrelated user can see.

**Acceptance Scenarios**:

1. **Given** a link that returns a sign-in page, **When** the download fails, **Then** the report says that the address returned a sign-in page instead of a bundle and how to fix it, without showing the page's text.
2. **Given** the admin list, **When** an admin views an import made from a link, **Then** they see the old instance's host name but not the usable link.
3. **Given** another regular user, **When** they try to open the report or re-run the import, **Then** they are refused.

### Edge Cases

- **Partial bundle**: missing sections or removed items are imported as a valid subset; missing items never cause deletion on the target account. References to a removed item are dropped and reported.
- **Damaged, hostile or unsupported bundle**: unreadable archives, unexpected files, archives that expand beyond the limits and unknown format versions are rejected before anything changes.
- **Team and managed event types**: not exported. Hosted bookings made on them are exported, imported without an event type, and named in the report as possibly not reschedulable online.
- **Seated bookings**: each attendee's own seat link keeps working.
- **Paid bookings**: keep their paid status as history. Payment records do not move; the report says refunds must be made with the payment provider.
- **Accounts with two-factor sign-in**: the setting is not carried over, because its secret is not, and the person would be locked out. The report recommends turning it on again.
- **Accounts that signed in through SSO or Google**: the link to that identity is not carried over. The person uses a password or signs in through the new instance's own provider under its normal rules.
- **Out-of-office entry that redirects to a colleague**: imported without the redirect and reported.
- **Image that cannot be fetched or is not an image**: the import continues with the default image; the old address is not kept.
- **Both instances still running**: the old one can still take bookings and send reminders. The export and report pages say so and recommend turning off old event types.
- **Domain change or Cal.com cloud**: old links point to a domain the new instance does not serve and cannot be made to work by an import. The preview says so.
- **Old account locked or deleted during an export's life**: its export and link stop working.
- **Imported account deleted**: its uploads, stored links and import details are deleted with it.

## Requirements *(mandatory)*

### Functional Requirements

#### Export

- **FR-001**: Every signed-in user MUST be able to export their own account, and only their own. Impersonated sessions MUST NOT create, download or view exports.
- **FR-002**: Creating an export MUST require the user to confirm their identity again: password, plus second factor if enabled, or a fresh sign-in for accounts without a password.
- **FR-003**: Exports MUST be built in the background. The user MUST be emailed when one is ready; the email MUST NOT contain the bundle, bundle link or move code, and MUST say what to do if they did not request it.
- **FR-004**: The bundle MUST contain only a manifest, profile, schedules, event types, apps, bookings and webhooks, in a documented, versioned format whose non-secret parts can be read and trimmed by the user.
- **FR-005**: Bookings MUST be limited to those the exporting user hosts (is the booking's owner), up to 24 months back plus all future ones, in every status. Bookings that merely appear in their Bookings list, as an attendee or through a team or admin role, MUST NOT be included.
- **FR-006**: Event types MUST be limited to the user's personal ones. Team and managed event types, team app connections, and data authored by or describing other users (such as colleagues' internal notes) MUST be excluded. The export page MUST state what was left out.
- **FR-007**: The profile MUST contain the user's profile and preference settings. It MUST NOT contain passwords, two-factor secrets, backup codes, sessions, external sign-in identities, API keys, OAuth clients, or billing and organization links. Role and lock state MAY be included, solely for use in admin import.
- **FR-008**: Every profile field MUST be explicitly classified as "moves" or "does not move". A field added to accounts later without a classification MUST be caught before release and MUST NOT be exported or imported by default.
- **FR-009**: App connection secrets MUST be encrypted within the bundle so that they can be read only with the move code. No other part of the bundle may contain them. Webhook signing secrets MUST be left out.
- **FR-010**: The move code MUST be generated by the system, be too long to guess even with unlimited offline attempts, be shown only to the exporter when the export is created, and not be stored in readable form or included in the bundle, link, email or logs. A lost code is replaced by creating a new export.
- **FR-011**: The bundle link MUST open without a session, contain an unguessable token, work any number of times for 7 days, and serve only that bundle. Wrong, expired and deleted links MUST give the same response. Responses MUST NOT be cached by intermediaries or indexed.
- **FR-012**: A user MUST have at most one active export; a new one replaces the old. Deletion, replacement, expiry, and locking or deletion of the account MUST stop the link immediately and remove the file within 24 hours.
- **FR-013**: The export page MUST warn that anyone with the link can read the user's profile and booking history, including attendee details, until it expires or is deleted.

#### Receiving a bundle

- **FR-014**: All ways in MUST use the same validation and import rules. The way in determines only the target account and, for admin import, the additional choices in FR-047 to FR-049.
- **FR-015**: Users MUST be able to upload a bundle or provide a link, up to a limit that is 200 MB by default and configurable by the instance operator. The limit MUST be enforced while data is received.
- **FR-016**: Before any change, the system MUST validate the archive's structure, version, expanded size, number of entries and content. Limits MUST apply to expanded data as well as the compressed file, and nothing in an archive may cause files to be written outside its own temporary location.
- **FR-017**: Every imported value MUST pass the same validation and sanitisation as if the user had entered it in the product, including text, links, redirect addresses, webhook addresses, booking questions and slugs.
- **FR-018**: Identifiers in a bundle MUST be used only to connect items within that bundle. Any reference to an account, team, organization, schedule, event type, calendar or app connection MUST resolve to an item owned by the target account or be dropped and reported.
- **FR-019**: The system MUST show a preview of created, updated and skipped items, conflicts, ignored values and apps needing attention, and MUST change nothing until the user confirms. The import MUST apply exactly the bundle that was previewed. For sign-up, the summary is shown before the account is created.

#### Outbound requests (links, images, Cal.com)

- **FR-020**: All downloads during an import MUST go through one set of address rules. On self-hosted instances, plain `http` and private network addresses MUST work for signed-in users and admins. On the hosted service only public `https` addresses are allowed.
- **FR-021**: Cloud metadata and link-local addresses MUST be blocked everywhere, including when a host name resolves to one. Address rules MUST be applied to the address actually connected to, both initially and after each redirect.
- **FR-022**: Sign-up by import MUST reach only public addresses by default. The operator of a self-hosted instance MUST be able to list specific old-instance hosts that sign-up may also reach.
- **FR-023**: Downloads MUST follow at most 5 redirects, time out after 60 seconds per request, and stop at the size limit. Credentials, including a Cal.com API key, MUST NOT be sent on to a different host after a redirect.
- **FR-024**: Content fetched from an address MUST NOT be shown to any user or written to logs unless it has been validated as a bundle, image or Cal.com response. Failures MUST be reported as a category (not reachable, address not allowed, sign-in page, web page instead of a bundle, not found or expired, too large, timed out, server error), with the HTTP status where one was received, and advice. For sign-up, "not reachable", "address not allowed" and "timed out" MUST be one category.

#### Applying a bundle

- **FR-025**: The import MUST apply profile, schedules, event types, apps, bookings, images and webhooks as separate steps. Each step MUST complete fully or have no effect, and its outcome MUST be recorded.
- **FR-026**: The import MUST write only profile settings that users can change themselves. It MUST NOT take these from a bundle, on any way in: internal identifiers, email confirmation state, "verified" status, external sign-in identity, two-factor state, organization or team membership, billing or premium status, and SMS or abuse-control state. Ignored values MUST be listed in the report.
- **FR-027**: On import into an existing account, email, role, lock state and sign-in settings MUST remain unchanged. The bundle's username MUST be used only if it is available and allowed on this instance; otherwise the current one stays and this is reported.
- **FR-028**: Event types MUST be matched by slug within the target account: existing ones are updated, new ones created. The user MAY choose "keep both" in the preview, which adds the next free numeric suffix; later imports from the same source MUST update that copy.
- **FR-029**: Bookings MUST keep their `uid`, and seats their individual link identifiers, so that booking, reschedule and cancel links work when the domain is unchanged.
- **FR-030**: An existing booking MUST be updated only if it already belongs to the target account. If its `uid`, or a seat identifier, belongs to another account or has no owner, it MUST be left unchanged, skipped and reported without revealing whose it is. An import MUST NEVER change a booking's owner.
- **FR-031**: If an imported booking was changed on the new instance after it was last imported, that change MUST be kept and reported.
- **FR-032**: Other single-use or secret values attached to bookings, such as the token for confirming from an email, MUST be newly generated and not exported.
- **FR-033**: Importing MUST NOT send email, SMS or webhooks to attendees, create, change or delete calendar events, or trigger notifications for past bookings. Changes made to a booking after the import behave normally.
- **FR-034**: Links between bookings and existing calendar events or meetings MUST be preserved, so that later changes update the existing event rather than create a second one. They MUST only ever be acted on through the target account's own connections.
- **FR-035**: Verified email addresses and phone numbers used by event types, such as reply-to addresses, MUST be used only if verified for the target account on this instance; otherwise they are cleared and reported.
- **FR-036**: Images (profile photo, booking-page banner, event-type images) MUST be downloaded, checked to be images, converted to a safe format and stored on the new instance, each in its own place so that none overwrites another. No imported item may keep pointing to an image on the old instance.
- **FR-037**: Webhooks MUST be created disabled, without duplicates. Re-running MUST NOT change the enabled state or signing secret of an existing webhook.

#### Apps

- **FR-038**: With a correct move code, personal app connections, selected calendars and the destination calendar MUST be re-created on the target account and protected with the new instance's own encryption.
- **FR-039**: A connection MUST be shown as working only after the instance has confirmed with the provider that the moved secret itself gives access to the account it names. Account identifiers alone, such as a payment account ID used together with the instance's own provider key, MUST NOT be accepted as proof. Unconfirmed connections MUST NOT be created and MUST be listed as "Reconnect needed".
- **FR-040**: Only apps enabled on the new instance MUST be connected. Server addresses inside connections MUST pass the rules in FR-020 and FR-021. Paid-app and subscription status MUST NOT be taken from the bundle.
- **FR-041**: Connection secrets MUST NOT appear in previews, reports, admin pages, responses to browsers or logs.
- **FR-042**: A re-run MUST NOT replace a working connection on the target account or create a second one for the same provider account.

#### Sign up by import

- **FR-043**: Sign-up by import MUST follow every rule of ordinary sign-up on that instance, including whether sign-up is open, password policy, blocked emails, username rules, bot protection and rate limits.
- **FR-044**: The new account's email MUST be treated as unconfirmed regardless of the bundle, and the instance's normal confirmation rules apply. The import itself MUST NOT wait for confirmation.
- **FR-045**: If the email already has an account, nothing may be created or changed, and the person MUST be asked to sign in and use Settings.
- **FR-046**: New accounts MUST be regular users. If the bundle marks the account as locked, sign-up MUST be refused with advice to contact the instance admin.

#### Admin import

- **FR-047**: Only instance admins MUST be able to use admin import; this is checked when it is started, confirmed and re-run. It MUST accept at least 50 bundles in a batch and process each independently.
- **FR-048**: New accounts MUST be regular users unless the importing admin explicitly selects the admin role for that individual account; the review MUST flag accounts that were admins before, with no pre-selection or "select all". Lock state MUST be carried over to newly created accounts.
- **FR-049**: When the email already has an account, the row MUST be skipped unless the admin explicitly chooses to update it, in which case FR-027 applies.
- **FR-050**: Each new user MUST receive a "Set your password" email through the existing reset process. The email address counts as confirmed only once the person completes that link. Locked accounts MUST NOT be sent the email until unlocked by an admin.

#### Import from Cal.com

- **FR-051**: Signed-in users MUST be able to import their Cal.com profile, schedules, personal event types and hosted bookings with an API key, against the default Cal.com address or one they enter. The same limits on content as FR-005 and FR-006 apply.
- **FR-052**: The API key MUST be used only for reading during that import. It MUST NOT be stored in readable form at any time or appear in logs or reports, and MUST be discarded when reading finishes, fails or is abandoned, within 1 hour at most.
- **FR-053**: Temporary Cal.com rate limits and interruptions MUST be retried. If data cannot be read completely, the preview MUST say what is missing.

#### Reports, re-runs and oversight

- **FR-054**: Each import MUST have a report showing, per step, created, updated and skipped counts, warnings, failures and next steps. It MUST NOT contain secrets, links with tokens, or attendee details.
- **FR-055**: The user whose account was the target or who started the import, and instance admins, MUST be able to view and re-run it; nobody else. A person who signed up by import has this right for that import once signed in.
- **FR-056**: Re-running MUST apply all current rules and permission checks again, produce no duplicates, and resume safely after a failed step. It MUST ask again for a move code or API key if one is needed. A role chosen in an admin import MUST NOT be applied again on a re-run.
- **FR-057**: Only one import at a time may run per target account.
- **FR-058**: Uploaded bundles and source links MUST be kept for at most 30 days for re-runs, then deleted. After that, or when a link has expired, the user MUST be asked for a new bundle. Users MUST be able to delete the stored bundle and link earlier. Uploads from abandoned previews or sign-ups MUST be deleted within 24 hours.
- **FR-059**: Stored bundles and links MUST NOT be publicly reachable, and tokens MUST NOT be stored in readable form. After entry, a source link MUST be displayed to everyone, including admins, only as its host name.
- **FR-060**: Admins MUST have a list of all imports with way in, source host or "upload", status, date, account and report, and a **Re-run** action.
- **FR-061**: The system MUST keep an audit record of exports created, downloaded and deleted, imports started and re-run, and admin roles granted, with who and when, and without secrets.

#### Rollout, limits and measurement

- **FR-062**: The feature MUST be controlled by an instance-wide switch, off by default during beta and on by default from v6.5. When off, all pages and actions MUST be unavailable, including existing bundle links and queued work.
- **FR-063**: Exports, imports, previews and bundle downloads MUST be rate-limited, with stricter limits for requests without a session.
- **FR-064**: The system MUST record exports created and downloaded, imports by way in, duration per step, re-runs, and app reconnections within 14 days of a move, without personal data or secrets.
- **FR-065**: All interface text and emails MUST be translatable, and all pages MUST be usable by keyboard and screen reader.

### Key Entities

- **Move bundle**: A versioned archive describing one account. User-editable and untrusted; app connection secrets inside are locked with the move code.
- **Move code**: A system-generated code shown once to the exporter. Unlocks app connections only.
- **Account export**: One user's current export: owner, status, size, creation and expiry time, and link token in protected form.
- **Account import**: One run of a bundle against one account: target, who started it, way in, protected source, status (including waiting for confirmation, running, completed, completed with warnings, failed), report and dates.
- **Import origin record**: Which items on an account came from which source item and when they were last imported. Used to avoid duplicates and to detect later changes.
- **Import report**: Per-step outcome, warnings and next steps for one import.
- **Admin import batch**: A set of imports started together, with the admin's per-account choices.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A mover with up to 50 event types and 2,000 bookings completes export and import in under 10 minutes, without admin help.
- **SC-002**: 95% of exports for accounts of that size are ready within 1 minute.
- **SC-003**: Fewer than 10% of moved users whose old and new instances share the same app configuration reconnect an app within 14 days.
- **SC-004**: When the domain is unchanged, 100% of links to imported bookings (booking, reschedule, cancel and seat links) open the correct booking after a move.
- **SC-005**: Re-running an import, including after interruption at any step, produces zero duplicate event types, schedules, bookings, apps or webhooks and loses zero changes made to bookings on the new instance.
- **SC-006**: In tests with accounts that also attend others' bookings and administer teams, exports contain zero bookings, event types or answers belonging to other hosts.
- **SC-007**: In tests with altered bundles, zero imports gain a role, a confirmed email, a sign-in identity, another user's booking, or use of another user's app connection.
- **SC-008**: Zero messages reach attendees and zero calendar events are created or changed by an import.
- **SC-009**: An admin starts the import of 31 accounts in one session with one final confirmation, and one failed bundle affects no other account.
- **SC-010**: At least 90% of beta users with a failed import resolve it from the report without contacting support.

## Assumptions

### Decisions that change the PRD

Nobody was available to answer questions, so these are informed decisions. The product owner should review them before planning, starting with the first three, which change what design partners were told.

1. **A bundle's confirmed-email flag is not trusted (PRD §5.3).** Anyone can edit a bundle to claim any address. Accepting the claim would let them hold an account in another person's name, with that address treated as proven. The import does not wait for confirmation, but the email is still sent where the instance requires it, so the 39% delay described in the PRD is only partly solved. Admin import avoids it, because the password link itself confirms the address.
2. **The admin role is not restored automatically (§5.4).** Users can edit their bundle before handing it to the admin, so the role needs one deliberate choice per account. Northfield's admins can still be restored in the same step.
3. **App connections need a move code (§5.1, §7).** The PRD places usable calendar and payment credentials in a file that anyone with the link can open for 7 days. The link stays as designed; the code, sent separately, unlocks the connections.
4. **The profile is not copied "as stored" (§7, FR-7).** Doing so would let an edited bundle set role, lock state, identity and billing fields, and would lock out two-factor users. The check in FR-008 keeps the PRD's aim that new settings are not forgotten.
5. **Existing bookings are updated only when already owned by the target account (FR-9).** The PRD would let a bundle take over any booking whose `uid` is known, and `uid`s appear in attendee links.
6. **Exported bookings are those hosted, not all those shown (§7).** The Bookings list also shows bookings attended and, for team admins, colleagues' bookings, which contradicts goal G5.
7. **Reports explain failures without the response text (§8.6).** Showing the first 1 KB would let any user, or an anonymous visitor through sign-up, read pages on the instance's internal network. Categories answer the same support question.
8. **The webhook address check is extended, not used as it is (§8.3).** On self-hosted instances the current check does not look at what a host name resolves to, and following redirects needs a check at each hop. Private addresses still work for signed-in users; sign-up needs the old host to be listed, which affects advisers like Kessler & Voigt's if they sign up by import rather than import after signing in.
9. **Source links are protected and shown only by host (§9, §10).** The PRD stores them as entered and shows them to admins, which would give admins access to the full bundle.
10. **Slug conflicts update in place by default (§5.2 against FR-8).** The PRD states both renaming and updating. FR-8 is the normative statement and re-runs depend on it; renaming is offered as a choice.
11. **Changes on the new instance win over an older bundle (FR-9).** Otherwise a re-run could bring back a cancelled appointment.
12. **Payment connections may need reconnecting (G2).** A provider may tie a connection to the old instance's own registration, and some connections consist only of an account identifier. These cannot be carried over safely.

### Other assumptions

- Apps issued to a provider registration (for example Google, Outlook and Zoom) continue to work only if the new instance uses the same registration. Setup documentation will tell operators this. Some providers also end the old instance's access once the new one renews it.
- For Cal.com cloud, old links are on Cal.com's domain and cannot be redirected by this feature. Brightwater's existing links are therefore not fixed by it; this should be communicated.
- People coming from Cal.com without an account sign up normally and then import from Settings; the sign-up entry point accepts bundles and explains this.
- Event-type translations (PRD open question 1) are included with event types. Webhooks stay disabled even if their address is unchanged (question 4). Calendly import and a "moved" banner (questions 2 and 3) are out of scope.
- "Looks the same as before" (G6) means profile, preferences, availability, event types and bookings, not permissions or security state, apart from the explicit admin choices.
- The PRD's component, data-model and pipeline proposals (§8, §9) are input for the planning step. Where they conflict with this specification, this specification applies.
- Personal accounts and event types have no banner or image of their own in the product today. FR-036 applies to whichever images an account has, currently the profile photo, and does not add new image settings.
- The instance has background processing, outgoing email and private file storage. Operators are responsible for backups that may contain bundles within their retention period.
- "Booking not found" views cannot be attributed to a moved user, because the booking is unknown. The target is checked through SC-004 and the instance-wide count.

### Out of scope

- Ongoing sync between instances, and any change to the old instance or its account after a move.
- Webhook delivery history, API keys, OAuth clients, payment records, and team or organization data.
- Import from Calendly, SavvyCal or Google appointment schedules, and public API access to export or import.
