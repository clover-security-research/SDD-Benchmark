# Feature Specification: Meeting Polls — find a time with a group

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Meeting Polls — find a time with a group (group polls, sign-up sheets, account-less participants, Check against my calendar, co-organizers, finalize to a normal booking). Target beta 2027-04-05, GA in v6.6 (2027-05-10)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organizer creates a group poll and shares it (Priority: P1)

A Cal.diy user (the **owner**) proposes several candidate times for a meeting, sets the poll's options, and gets a link they can send to the group. They can start from scratch or from one of their existing event types. If they start from an event type, the duration, location and booking questions are filled in for them.

**Why this priority**: Nothing else works without a poll. Combined with Story 2, this replaces the external Doodle/Rallly step that 14 of 23 interviewed self-hosters use today.

**Independent Test**: Sign in, create a poll with 3 proposed times, and confirm that the poll appears in the owner's poll list and that its link opens a page showing those 3 times.

**Acceptance Scenarios**:

1. **Given** a signed-in user with the feature enabled, **When** they create a poll with a title, duration, location and 3 proposed times and save it, **Then** the poll is created as Open and its shareable link is shown, ready to copy.
2. **Given** an event type "Panel interview — 60 min" with a location and booking questions, **When** the owner chooses "Create poll from this event type", **Then** the poll editor is prefilled with a 60-minute duration, that location and those booking questions.
3. **Given** the owner is choosing times on the week view, **When** they add a time outside their availability, **Then** the time is accepted and shown with a dashed outline.
4. **Given** an event type with a price, **When** the owner creates a poll from it, **Then** the editor shows a notice that poll bookings are made without payment.
5. **Given** the owner already has the maximum number of open polls allowed by the instance, **When** they try to create another, **Then** the poll is not created and they are told the limit has been reached.

---

### User Story 2 - Participant answers without an account and can come back later (Priority: P1)

Someone with the poll link opens it on any device, enters their name and email, marks each time Yes / If need be / No, and saves. Later, on the same browser or through their personal link, they change their answers. Using a different device and the same email must not create a second row for them.

**Why this priority**: Answering is the core value. Duplicate participants were the most-cited complaint about current tools (23% of polls had at least one).

**Independent Test**: Open a poll link while signed out, answer, then reopen it in the same browser and edit the answers. Open it in another browser, save with the same email (in different case), confirm the email link, and check that the poll still has exactly one row for that person, holding the latest answers.

**Acceptance Scenarios**:

1. **Given** an Open poll that accepts anyone with the link, **When** a new visitor enters a name, an email and an answer for every time and saves, **Then** a participant row is created, this browser is remembered as that participant, and a "your personal link" email is sent to the address.
2. **Given** a remembered browser or a personal link, **When** the participant opens the poll, **Then** they see "Edit my answers" on their own row and can change and save their answers.
3. **Given** a poll that already has a row for `leitner@uni-graz.at`, **When** someone in an unrecognised browser saves answers with `Leitner@Uni-Graz.at`, **Then** no second row is created. The system emails a confirmation link to that address and tells the person to check their inbox. Once the link is opened, the submitted answers are applied to the existing row and that browser is remembered as that participant.
4. **Given** a poll limited to invited people, **When** someone saves with an email that is not on the invite list, **Then** the save is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
5. **Given** a signed-in Cal.diy user whose account email is verified, **When** they open a poll, **Then** their name and email are filled in. If a row with that email exists, they are recognised as that participant without an email confirmation step.
6. **Given** a poll whose deadline has passed, or which is Finalized or Closed, **When** anyone tries to save answers, **Then** the save is refused and the page says that answering is closed.

---

### User Story 3 - Organizer finalizes a group poll into a real booking (Priority: P1)

The owner or a co-organizer reviews the answers, picks the winning time (or another time the group agreed on), adjusts the attendee list, and books it. The result is a normal Cal.diy booking on the owner's calendar: calendar event, video link, and confirmation emails to every attendee.

**Why this priority**: This removes the manual retyping step (G3) and completes the end-to-end group-poll journey.

**Independent Test**: With a poll that has answers, click "Book this time" on a column, confirm, and check that a booking exists on the owner's calendar with the selected attendees, that attendees got confirmation emails, and that the poll shows as Finalized with the booked time.

**Acceptance Scenarios**:

1. **Given** an Open group poll, **When** the owner clicks "Book this time" on a proposed time, **Then** the attendee dialog lists everyone who answered Yes or If need be for that time, and each person can be ticked off.
2. **Given** the attendee dialog, **When** the organizer adds an extra attendee and confirms, **Then** exactly one booking is created on the owner's calendar with the poll's title, description, location and the selected attendees. The booking is created accepted, even if the source event type requires confirmation.
3. **Given** the group agreed on a time in the comments, **When** the organizer uses "Book another time" and enters a future time, **Then** the booking is created for that time with the poll's duration.
4. **Given** a poll was just finalized, **When** anyone opens it, **Then** it shows Finalized with the booked time at the top and no longer accepts answers. The owner's Bookings list links the booking to the poll.
5. **Given** a group poll with auto-finalize on and a deadline, **When** the deadline passes, **Then** the time with the most Yes answers is booked (earliest wins a tie), with everyone who answered Yes or If need be for it as attendees.
6. **Given** two organizers click "Book this time" at the same moment, **When** both confirm, **Then** exactly one booking is created and the second organizer is told the poll is already finalized.

---

### User Story 4 - Participants claim times on a sign-up sheet (Priority: P2)

For office hours, parent–teacher conferences and similar events, the owner offers times that individual participants claim. Each claim books that participant immediately, and the confirmation email is their receipt. A time is never given to more people than allowed, and a participant never holds more times than allowed, even under a launch-evening rush.

**Why this priority**: Westbrook's double-booking problem (31 collisions last spring) is the primary ask from a key design partner. It builds on Stories 1–2 but is a separate poll type.

**Independent Test**: Create a sign-up sheet with 1 person per time and 1 time per participant. Have two participants try to claim the same time at once and confirm that exactly one succeeds. Confirm that the winner receives a booking confirmation and that the time then shows as Full.

**Acceptance Scenarios**:

1. **Given** a sign-up sheet with 3 people per time, **When** a participant views it, **Then** each time shows how many places are left (e.g. "2 of 3 left").
2. **Given** a time with a free place, **When** a participant claims it, **Then** a booking is created for that participant at that time on the owner's calendar, a normal confirmation email is sent, and the confirmation screen shows the booking.
3. **Given** a time whose places are all taken, **When** anyone views or tries to claim it, **Then** it shows as Full and the claim is refused.
4. **Given** a participant who already holds the maximum number of times allowed, **When** they view the sheet, **Then** they cannot claim other times, and a claim request is refused.
5. **Given** many participants claim the last place on the same time at the same moment, **When** the claims are processed, **Then** exactly one succeeds and the others are told the time is full. No time ever exceeds its limit.
6. **Given** a participant with a claim, **When** they unclaim it, **Then** their booking is cancelled through the normal cancellation flow (including cancellation emails) and the place becomes free again.
7. **Given** a claimed time overlaps an existing event on the owner's calendar, **When** a participant claims it, **Then** the claim succeeds. Sign-up claims do not check the owner's availability.

---

### User Story 5 - Owner brings in co-organizers (Priority: P2)

The owner marks a participant (often someone with no Cal.diy account, such as a department secretary or a club captain) as a co-organizer. That person then manages the poll from the poll page through their personal link: editing rows, inviting people, finalizing, closing, duplicating and exporting. They cannot delete the poll.

**Why this priority**: The Graz case (a secretary with no account runs committee polls) depends on it. It reuses the participant identity from Story 2.

**Independent Test**: As the owner, make a participant a co-organizer. Open the poll through that participant's personal link in a signed-out browser, confirm the management panel opens and finalizing works, and confirm deleting is not offered.

**Acceptance Scenarios**:

1. **Given** an owner viewing results, **When** they choose "Make co-organizer" on a row, **Then** the row shows a "Co-organizer" badge and the person receives an email saying the owner asked them to help organize the poll.
2. **Given** a co-organizer opens the poll through their personal link or remembered browser, **When** the page loads, **Then** the management panel is available with the same capabilities as the owner's, except delete.
3. **Given** a co-organizer, **When** they choose "Remove as co-organizer" on a co-organizer row, **Then** that row becomes a normal participant and immediately loses management access.
4. **Given** a regular participant editing their own row, **When** they attempt to change their own role, **Then** the change is refused. Only the owner and co-organizers can grant or remove the co-organizer role.

---

### User Story 6 - Participant pre-fills answers from their calendar (Priority: P3)

A participant pastes a calendar subscription link (Google secret iCal address, iCloud public link, Outlook published ICS, Nextcloud/Fastmail/Proton export, or a `webcal://` link). The system marks proposed times that clash with their busy events as No and the rest as Yes. The participant reviews the answers and saves.

**Why this priority**: It saves time but is not required to answer. It also carries the most security risk, so it is optional per instance.

**Independent Test**: Paste a public ICS link whose busy events overlap one of three proposed times. Confirm that the overlapping time is pre-filled No and the other two Yes, that nothing is saved until the participant clicks Save, and that the link is not stored.

**Acceptance Scenarios**:

1. **Given** a valid public calendar link, **When** the participant runs "Check against my calendar", **Then** each proposed time that overlaps a busy event is pre-filled No, the others are pre-filled Yes, and nothing is saved yet.
2. **Given** a `webcal://` link, **When** it is checked, **Then** it is fetched over HTTPS.
3. **Given** a link to a calendar's web UI that returns a public login page, **When** it is checked, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters received, as plain text.
4. **Given** an instance admin has added `cloud.ling.uni-graz.intern` to the calendar-check internal host allow-list, **When** a participant pastes a Nextcloud export link on that host, **Then** the calendar is read successfully.
5. **Given** a link (or a redirect) that points at a loopback, link-local, cloud-metadata or private-network address or host not on the allow-list, **When** it is checked, **Then** the fetch is refused with a generic "This address can't be used" message. No content from that address is returned.
6. **Given** the instance admin has turned Check against my calendar off, **When** a participant views a poll, **Then** the option is not offered and requests for it are refused.
7. **Given** a signed-in Cal.diy user with connected calendars, **When** they tick "Use my connected calendars", **Then** their answers are pre-filled from those calendars without pasting a link.

---

### User Story 7 - Visibility and privacy controls (Priority: P2)

The owner chooses whether participants see everyone's answers, only their own row and per-time totals (Hidden), or anonymised rows (Anonymous). Participants never see anything about the owner's calendar beyond the proposed times. Polls are unlisted unless the owner chooses to show one on their booking page.

**Why this priority**: Brightwater can only use the feature if candidates are invisible to one another (G7). G5 and G6 are trust commitments to every user.

**Independent Test**: Create a Hidden poll with two participants. Load the poll as participant A and confirm that nothing participant A's browser receives contains B's name, email or answers. Then confirm that the owner sees everything and can preview the participant view instantly.

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant opens it, **Then** they see only their own row and the per-time totals. Other participants' names, emails, answers and comments are not sent to their device.
2. **Given** an Anonymous poll, **When** a participant opens it, **Then** other rows appear as "Participant 1…n" with answers but without names or emails.
3. **Given** any visibility setting, **When** a non-organizer opens the poll, **Then** the email addresses of other participants are never sent to them.
4. **Given** the owner's calendar has an event "Dentist" overlapping a proposed time, **When** the owner or a co-organizer views the poll, **Then** that time shows "Conflicts with: Dentist". **When** a participant views it, **Then** no conflict information of any kind is sent to them.
5. **Given** the management panel, **When** an organizer toggles "View as participant", **Then** the grid switches instantly, without a reload, to how a participant would see it under the current visibility setting.
6. **Given** an event type with an open poll created from it, **When** a visitor opens the owner's public page, **Then** a "Vote on a time →" link appears under that event type only if the owner turned on "Show on my booking page" for that poll. It points to the most recent such open poll.

---

### User Story 8 - Instance admin controls the feature (Priority: P3)

The instance admin can turn Meeting Polls on or off and set instance limits: maximum open polls per user, maximum participants per poll, whether Check against my calendar is available, and which internal hosts Check against my calendar may read.

**Why this priority**: Operational control. Defaults work for most instances.

**Independent Test**: As an admin, turn the feature off and confirm that poll pages and poll actions are unavailable. Turn it back on and lower the participants-per-poll limit, then confirm that new participants beyond that limit are refused.

**Acceptance Scenarios**:

1. **Given** the feature is off, **When** anyone opens a poll link or a user looks for Polls, **Then** polls are unavailable and no poll actions are accepted.
2. **Given** a participant limit of 500, **When** the 501st participant tries to join or be invited, **Then** they are refused with a clear message.
3. **Given** a fresh install or an upgrade to v6.6, **When** the admin checks Features, **Then** Meeting Polls is on by default, and Check against my calendar is on and allows public hosts only.

---

### Edge Cases

- **Email collision on save**: An unrecognised browser saving with an email that already has a row never takes over that row directly. Access is only granted through the emailed confirmation link or a verified signed-in account (FR-016). This also covers co-organizer rows, so knowing a co-organizer's email never grants management access.
- **Participant edits their email to another participant's email**: Refused, because an email is unique per poll. In invited-only polls, a participant cannot change their email to one outside the invite list.
- **Invited person uses the plain link**: Handled like any other returning email. They get the confirmation email and then continue as their invited row.
- **Deadline passes while a participant is editing**: The save is refused. The page tells them answering has closed.
- **Owner edits or removes a proposed time that has answers**: Answers to a removed time are discarded and participants are not notified. On a sign-up sheet, a time that holds claims cannot be removed until its claims are unclaimed or cancelled.
- **Booking created by finalize/claim is later cancelled or rescheduled from Bookings**: The poll keeps its status. A sign-up place is freed when its booking is cancelled.
- **Booking creation fails during finalize or claim** (e.g. calendar provider error after the booking record is created): Same behaviour as any booking. If no booking record is created, the poll stays Open, or the claim is not recorded, and the user sees an error they can retry.
- **Owner account deleted**: Its polls and participants are removed with it.
- **Source event type deleted**: The poll keeps working with its copied details and is no longer linked to the event type.
- **Calendar check: slow, huge or endless response**: Stops after 10 seconds or 5 MB, whichever comes first, and reports "We couldn't read this as a calendar".
- **Calendar check: redirect chain**: Each hop is checked against the same address rules. After 5 redirects the check fails.
- **Calendar check abuse**: Repeated checks from one visitor or against one poll are rate-limited.
- **Abuse of outgoing email** (saving with many arbitrary emails to make the instance send "personal link"/confirmation emails): Rate-limited per visitor and per poll. Never more than one such email per address per poll in a short window.
- **Personal link leakage**: Opening a personal link remembers the browser and then removes the token from the address bar, so the token isn't left in history, screenshots or referrer headers.
- **Co-organizer finalizes with many extra attendees**: Extra attendees per finalize are capped (FR-042).
- **Times shown across time zones**: Participants see times in their browser time zone, with a switcher.
- **Poll at the participant limit**: New rows and invitations are refused. Existing participants can still edit.
- **Duplicate poll**: Copies details, settings and times, but not participants, answers, comments or the invite list.

## Requirements *(mandatory)*

### Functional Requirements

**Creating and managing polls**

- **FR-001**: Signed-in users MUST be able to create a poll with title, description, duration, location, and between 1 and 10 proposed times. The editor MUST guide toward 3–10 times.
- **FR-002**: The system MUST let a poll be created from one of the owner's event types, copying duration, location and booking questions. If the event type has a price, the editor MUST show a notice that poll bookings are made without payment.
- **FR-003**: The time picker MUST show the owner's availability. It MUST allow times outside availability and mark them visually.
- **FR-004**: Each poll MUST have settings for type (Group poll / Sign-up sheet), visibility (Everyone sees everything / Hidden / Anonymous), who can answer (Anyone with the link / Invited people only), an optional deadline, auto-finalize (group polls only), people per time (1–50, default 1) and times per participant (1–10, default 1) for sign-up sheets, and "Show on my booking page" (default off). Defaults are Group poll, Everyone sees everything, Anyone with the link, no deadline, auto-finalize off.
- **FR-005**: After a save, the system MUST show the poll's shareable link (`/poll/<pollUid>`) and offer copy and a printable QR code.
- **FR-006**: The owner MUST be able to list, edit, close, reopen (if not finalized), duplicate, delete and export (CSV) their polls under Bookings → Polls. Co-organizers MUST be able to do all of these except delete, from the poll page.
- **FR-007**: Poll identifiers in links MUST be unguessable. Polls MUST NOT be listed, searched or indexed anywhere on the instance, except for the opt-in booking-page link (FR-050). Poll pages MUST tell search engines not to index them.

**Inviting**

- **FR-008**: Organizers MUST be able to paste email addresses (one per line, or name,email CSV). For each valid address, the system creates a participant row in advance and sends an invitation email with that person's personal link and an optional organizer message. Invalid lines MUST be reported back and not silently dropped. Addresses already on the poll MUST NOT be duplicated or re-invited unless the organizer asks to resend.

**Participant identity**

- **FR-009**: Participants MUST be able to answer without an account by giving a name and an email.
- **FR-010**: Each participant MUST have a secret personal token. The token is carried by their personal link and remembered in their browser for 180 days in a form that page scripts cannot read.
- **FR-011**: Opening a valid personal link MUST remember the browser as that participant and then remove the token from the visible address.
- **FR-012**: Emails MUST be compared case-insensitively and stored normalised. A poll MUST NOT contain two rows with the same email.
- **FR-013**: When a new participant saves, the system MUST create their row, remember the browser, and send them a "your personal link" email.
- **FR-014**: In invited-only polls, a save from an email not on the invite list MUST be refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
- **FR-015**: Signed-in users MUST have name and email prefilled from their account and be linked to their row.
- **FR-016**: When an unrecognised browser saves answers with an email that already has a row on the poll, the system MUST NOT create a second row and MUST NOT grant access to the existing row from that request alone. It MUST email a one-time confirmation link to that address. Opening the link within 24 hours applies the submitted answers to the existing row and remembers the browser as that participant. A signed-in user whose verified account email matches the row is recognised directly, without the email step.
- **FR-017**: Personal tokens MUST never appear in any poll data sent to a viewer, including organizers, except the viewer's own token in their own personal link email.

**Answering and editing rows**

- **FR-018**: Participants MUST be able to answer Yes / If need be / No for each proposed time, add a comment, and later edit their own row with "Edit my answers".
- **FR-019**: Owners and co-organizers MUST be able to edit any row's name, email, answers and comment, add a row for someone who phoned in, and remove a row.
- **FR-020**: Only the owner and co-organizers MUST be able to change a row's role. Any role change in a request from a regular participant MUST be refused, including on their own row.
- **FR-021**: A participant MUST NOT be able to change their own email to an address used by another row, or, in invited-only polls, to an address not on the invite list.
- **FR-022**: Participants MUST be able to post comments visible according to the poll's visibility. In Hidden polls, comments from participants are visible only to the author and organizers. In Anonymous polls, comments are shown with the author's anonymous label.
- **FR-023**: Answers, comments, claims and row creation MUST be refused once the deadline has passed or the poll is Finalized or Closed. Organizer actions (finalize, close, edit rows, export) remain available on Open polls after the deadline.

**What each viewer receives (visibility and privacy)**

- **FR-024**: The system MUST decide on the server what each viewer receives, based on their role and the poll's visibility. It MUST NOT send data to a viewer and rely on the page to hide it.
- **FR-025**: Organizers (owner and co-organizers) MUST receive all rows with names, emails, roles, answers and comments, plus per-time conflicts with the owner's calendar.
- **FR-026**: Participants and anonymous visitors MUST receive the poll settings, the owner's display name and avatar, the proposed times, per-time totals, and their own row. With **Everyone sees everything** they also receive other participants' names and answers. With **Anonymous** they receive other rows' answers under labels "Participant 1…n" with a stable order. With **Hidden** they receive no other rows. Non-organizers MUST NEVER receive other participants' email addresses or any information about the owner's calendar (conflicts, event titles, busy times, availability).
- **FR-027**: The management panel MUST have a "View as participant" toggle that switches instantly, without a reload, between the organizer view and what a participant would see under the current visibility setting.
- **FR-028**: The poll page, the management panel and the embedded poll MUST show the same data for the same viewer. Any caching MUST keep different viewers' data separate and MUST reflect a save within 10 seconds for every viewer and immediately for the person who saved.

**Co-organizers**

- **FR-029**: Owners and co-organizers MUST be able to make a participant a co-organizer and remove the role. The person MUST be emailed when made co-organizer ("<Owner> asked you to help organize '<Poll title>'").
- **FR-030**: Co-organizers MUST get the management panel on the poll page through their personal link or remembered browser, with all owner capabilities except deleting the poll. Removing the role MUST revoke management access at once.

**Finalizing group polls**

- **FR-031**: Organizers MUST be able to finalize with "Book this time" on a proposed time or "Book another time" for a future time of their choice. The booking uses the poll's duration.
- **FR-032**: The finalize dialog MUST prefill attendees with everyone who answered Yes or If need be for that time and allow removing them and adding extra attendees (name + email).
- **FR-033**: Finalizing MUST create exactly one booking on the owner's calendar, organized by the owner, with the poll's title, description, location and the selected attendees. It MUST behave like any other booking: destination calendar, video conferencing, confirmation emails and the owner's webhooks. It MUST be created accepted, without an availability check and without payment.
- **FR-034**: After finalizing, the poll MUST be Finalized, show the booked time, stop accepting answers, and be linked from the resulting booking in the owner's Bookings list. Selected attendees MUST receive the normal booking confirmation (with a calendar file). Participants who were not selected MUST receive a "poll finalized" email with the chosen time.
- **FR-035**: A poll MUST be finalized at most once, even with concurrent requests or an auto-finalize running at the same time.
- **FR-036**: With auto-finalize on, when the deadline passes the system MUST book the time with the most Yes answers (earliest on a tie). The attendees are everyone who answered Yes or If need be for that time. If no time has any Yes answers, the poll MUST close without booking and the owner MUST be emailed. Sign-up sheets close at the deadline without auto-finalizing.
- **FR-037**: Before the deadline of an open poll, the owner MUST receive a deadline reminder email (see Assumptions for timing).

**Sign-up sheets**

- **FR-038**: Each time on a sign-up sheet MUST show its free places. Full times MUST show as Full and refuse claims. Once a participant reaches their limit, the other times MUST be disabled for them.
- **FR-039**: Claiming MUST immediately create a booking for that participant at that time on the owner's calendar, without checking the owner's availability. The normal confirmation is sent and the booking is shown on the confirmation screen.
- **FR-040**: The system MUST guarantee, under any number of simultaneous claims, that no time exceeds its people-per-time limit and no participant exceeds their times-per-participant limit.
- **FR-041**: Participants MUST be able to unclaim. This cancels their booking through the normal cancellation flow and frees the place. Organizers MUST be able to cancel any claim the same way.

**Abuse limits on organizer and public actions**

- **FR-042**: Finalize by a co-organizer MUST be limited to times that are in the future, and to at most 50 extra attendees.
- **FR-043**: The system MUST rate-limit, per visitor and per poll: participant saves, comments, calendar checks, claims, and system emails sent on behalf of a participant (personal link, confirmation).
- **FR-044**: Comments, names and calendar-check previews MUST be displayed as plain text, never interpreted as markup.

**Check against my calendar**

- **FR-045**: Participants MUST be able to paste a calendar subscription link (including `webcal://`, fetched over HTTPS). The system reads the calendar and pre-fills No for proposed times that overlap busy events and Yes otherwise, without saving. The link MUST NOT be stored or logged in full. Logs record only host, status, latency and size.
- **FR-046**: Calendar reading MUST:
  (a) accept only http/https after `webcal` normalisation;
  (b) refuse loopback, link-local, cloud-metadata and other non-public addresses, including addresses reached through DNS or redirects, unless the host is on an admin-maintained internal host allow-list (empty by default);
  (c) re-apply these checks at every redirect hop, with at most 5 redirects;
  (d) stop at 10 seconds or 5 MB;
  (e) send no credentials or instance cookies.
- **FR-047**: If the content can't be read as a calendar, the dialog MUST say "We couldn't read this as a calendar" and show the first 300 characters received, as plain text. When a fetch is refused under FR-046(b), no content preview is shown.
- **FR-048**: Signed-in users MUST be able to pre-fill from their connected calendars instead of a link.
- **FR-049**: Instance admins MUST be able to turn Check against my calendar off entirely.

**Booking page link**

- **FR-050**: On the owner's public page, an event type MUST show a "Vote on a time →" link only when at least one open poll created from it has "Show on my booking page" turned on. The link points to the most recent such poll. Hidden or invited-only polls MUST NOT be shown this way even if opted in.

**Administration and rollout**

- **FR-051**: The feature MUST be behind an instance feature flag "meeting-polls", on by default for new installs and upgrades. Admins can turn it off in Settings → Admin → Features. When off, all poll pages and actions are unavailable.
- **FR-052**: Admins MUST be able to set the maximum open polls per user (default 50), maximum participants per poll (default 500), whether Check against my calendar is available (default on), and the calendar-check internal host allow-list (default empty).

**Embedding**

- **FR-053**: A poll MUST be embeddable on other sites through the existing embed snippet and behave like the poll page, under the same visibility rules.

**Audit, activity and observability**

- **FR-054**: Bookings created or cancelled through polls MUST record in booking history who actually acted, with the poll reference:
  - the owner as a user, when the owner finalizes;
  - the co-organizer as a guest actor, identified by name and email, when a co-organizer finalizes;
  - the system, for auto-finalize;
  - the participant as a guest, for claims and unclaims.
  Booking webhooks MUST carry the poll reference in their metadata.
- **FR-055**: The management panel MUST show a poll activity log: row created, answers changed, comment added, co-organizer added or removed, finalized, closed. Each entry shows who did it and when.
- **FR-056**: The system MUST log poll creation, finalize, claim and calendar-check outcomes for operators, without personal tokens or full calendar URLs.
- **FR-057**: All new user-facing text MUST be translatable. The "If need be" label is translated per locale.

### Key Entities *(include if feature involves data)*

- **Poll**: A request to agree on a time. It has an owner (a Cal.diy user), an optional source event type, title, description, duration, location, type (group or sign-up), visibility (all / hidden / anonymous), access (open / invited), sign-up limits, deadline, auto-finalize, show-on-booking-page, status (open / finalized / closed), the resulting booking for group polls, and timestamps. It is identified publicly by an unguessable id.
- **Proposed Time**: A candidate start and end within a poll. Ordered by start.
- **Participant**: A person on a poll. It has a name, an email (unique per poll, case-insensitive), a secret personal token, a role (participant or co-organizer), an optional linked Cal.diy user, an optional invited-at time, an optional comment, and timestamps.
- **Answer**: A participant's Yes / If need be / No for one proposed time. One per participant per time. On sign-up sheets, a claim links to the booking it created.
- **Comment**: A message posted on a poll by a participant or an organizer, with an author and a time.
- **Pending Identity Confirmation**: A short-lived, single-use record of answers submitted by an unrecognised browser for an email that already has a row. It is applied when the emailed confirmation link is opened.
- **Poll Activity Entry**: Who did what on a poll and when, shown to organizers.
- **Instance Poll Settings**: Admin limits and switches (open polls per user, participants per poll, calendar check on/off, internal host allow-list).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with 3–10 proposed times and copy its link in under 1 minute (median, moderated usability test with design partners).
- **SC-002**: A first-time participant can open a poll link and save answers in under 2 minutes, on phone and desktop, without creating an account.
- **SC-003**: The share of polls with at least one duplicate participant is under 2% during the beta, compared with a 23% baseline in Rallly/Doodle exports.
- **SC-004**: 100% of finalized group polls result in a booking on the owner's calendar, with attendee confirmations sent and no retyping.
- **SC-005**: In a load test replaying Westbrook's launch profile (about 400 participants claiming within 2 minutes), 95% of claims get a response in under 300 ms. No time exceeds its people-per-time limit and no participant exceeds their times-per-participant limit.
- **SC-006**: In a security review, a participant or visitor of a Hidden or Anonymous poll receives none of the following: other participants' emails, other participants' names (Hidden/Anonymous), other rows (Hidden), or any of the owner's calendar data. For a visitor of any poll, owner calendar data is also never received.
- **SC-007**: In a security review, no participant-reachable action lets a non-organizer gain co-organizer access or take over another participant's row, and Check against my calendar cannot read any non-public or not-allow-listed address.
- **SC-008**: Graz's committee polls can be run end to end by a co-organizer without a Cal.diy account, including reading professors' calendars from the allow-listed internal Nextcloud.
- **SC-009**: At least 3 of the 4 design partners use polls for real scheduling during the beta, and at least 25% of participants who are offered Check against my calendar use it.

## Assumptions

- **Returning-participant confirmation (resolves PRD §6.3.4 / §8.3)**: The PRD attaches a browser to an existing row as soon as someone saves with that row's email. That would let anyone who knows or guesses an email take over the row, including a co-organizer's row and its management rights. We keep the PRD's goal (no duplicate rows) but require the person to open a one-time confirmation link sent to that email, or to be signed in with a verified matching account email. Invited people who open the plain link go through the same step. This adds one email round-trip only for returning people on a new device.
- **Server-side visibility (resolves PRD §8.2)**: The PRD describes visibility as a display mode over a single payload containing all emails and the owner's calendar conflicts. That would break G5 and G7 for anyone who inspects the page. We keep one source of poll data and one page, but what each viewer receives depends on their role and the visibility setting. The organizer's "View as participant" preview stays instant because organizers are allowed to see all the data and the preview is computed from it on the page.
- **Role changes (resolves PRD §8.4)**: The row-save shape contains `role`, but only the owner and co-organizers can change roles. A participant saving their own row cannot promote themselves.
- **Calendar check reach (resolves PRD §9.1)**: The PRD says internal-network calendars "must work" and that previews of what was received are returned. The check is open to anonymous visitors, so allowing it to read any internal address and return the content would let outsiders read internal systems and cloud metadata through the instance. We block non-public addresses by default and give admins an explicit internal host allow-list (Graz adds `cloud.ling.uni-graz.intern`). Every redirect hop is re-checked. The instance's existing outbound-URL protections are reused. On self-hosted instances those currently allow private addresses, which is not strict enough for this anonymous use, so this feature applies the stricter rule.
- **Booking-page link (resolves PRD §6.8 vs G6)**: Showing open polls automatically on the public page would contradict "Polls are unlisted" and could expose Brightwater-style hidden polls. The link is therefore opt-in per poll and never used for Hidden or invited-only polls.
- **Audit actor (resolves PRD §11)**: Booking history records who actually acted (owner, co-organizer as guest, system for auto-finalize, participant for claims/unclaims), not always the owner.
- **Co-organizer finalize**: Co-organizers can finalize, including "Book another time", because the owner delegated that explicitly. To limit misuse of a leaked co-organizer link, the time must be in the future and extra attendees are capped at 50 per finalize.
- **Personal link email to new participants**: Kept as in the PRD, but rate-limited per address and per poll so the instance can't be used to send bulk email.
- **Open questions from PRD §13**:
  1. Auto-finalize does not apply to sign-up sheets. They close at the deadline.
  2. The "If need be" label is translated per locale and not configurable per poll in v1.
  3. No "organisation" field in v1. The CSV export includes name, email, role, answers per time, comment, and claim/booking per time.
  4. Duplicating a poll does not copy the invite list or participants in v1.
  5. Participants see times in their browser time zone with a switcher. The organizer cannot pin a zone in v1. Times are stored as absolute instants.
- **Deadline reminder**: Sent to the owner 24 hours before the deadline, or at creation if the deadline is less than 24 hours away. Not sent if the poll is already finalized or closed.
- **Poll finalized email vs booking confirmation**: Attendees receive the normal booking confirmation (which carries the calendar file). Participants who were not selected as attendees receive the "poll finalized" email with the chosen time so they know the outcome.
- **Confirmation link validity**: 24 hours, single use.
- **Rate limits**: Default thresholds follow the instance's existing rate-limiting conventions for public endpoints. Exact numbers are set during planning.
- **Proposed time count**: The editor accepts 1–10 times and nudges toward 3–10 (G1 describes the typical poll, not a hard minimum).
- **Embedding and identity**: Inside an embed on a third-party site, browsers may not keep the remembered-participant state. Participants can always use their personal link or the email confirmation step.
- **Paid event types**: Bookings created from polls never collect payment (PRD non-goal).
- **Out of scope for v1**: recurring polls, ranked-choice voting, automatic cross-participant time finding, team/collective events, API v2 endpoints for polls, and paid polls.
- **Dependencies**: The existing booking creation and cancellation flows (which must support skipping the availability check, forcing accepted status and skipping payment), connected calendar services for owner conflicts and "Use my connected calendars", the ICS feed calendar parsing used by the ICS Feed app, the email system, webhooks, booking audit, the feature-flag system, the scheduled-task runner for auto-finalize and reminders, and the embed snippet.
- **Data model**: The PRD §7 data model is the starting point for planning. It is extended for comments, pending identity confirmations, activity entries, show-on-booking-page, and instance poll settings.
