# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Meeting Polls — find a time with a group. PRD approved for build (beta 2027-04-05, GA in v6.6 on 2027-05-10): group polls where participants vote Yes / If need be / No and the organizer books the winner; sign-up sheets where each participant claims a time; no-account participants; co-organizers; calendar-link pre-fill; unlisted polls with visibility controls."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organizer polls a group and books the winning time (Priority: P1)

An organizer (a Cal.diy user) proposes several times, shares one link, and participants answer Yes / If need be / No for each time without creating an account. When the group has answered, the organizer books one time with one click. A normal Cal.diy booking appears on the organizer's calendar with everyone who can make it as attendees.

**Why this priority**: This is the core value and the replacement for Doodle/Rallly plus retyping the winning time. Every other story builds on a poll, its participants and its answers.

**Independent Test**: Create a poll with three times, answer it from two browsers without accounts, finalize one time, and confirm one accepted booking exists with the right attendees and the poll shows Finalized.

**Acceptance Scenarios**:

1. **Given** a signed-in organizer, **When** they enter a title, description, duration and location, pick 3–10 times on a week view and save, **Then** the poll exists and its shareable link is shown.
2. **Given** an open poll, **When** a visitor enters a name and email and answers every time, **Then** a row for them appears, the browser remembers them, and they receive an email with their personal link.
3. **Given** a poll with answers, **When** the organizer clicks "Book this time" on a column, reviews the attendee list (everyone who answered Yes or If need be, adjustable), and confirms, **Then** one accepted booking is created on the organizer's calendar using the normal booking flow (destination calendar, video app, confirmation emails), and the poll becomes Finalized, shows the booked time at the top, and stops accepting answers.
4. **Given** the group agreed on a time that was not proposed, **When** the organizer uses "Book another time", **Then** the booking is created for that time and the poll is finalized the same way.
5. **Given** a poll created from an event type that requires confirmation or has a price, **When** the organizer finalizes it, **Then** the booking is accepted without confirmation and without payment, and the editor showed a notice about the missing payment when the poll was created.
6. **Given** the organizer and a co-organizer finalize at the same moment (or finalize and the deadline auto-finalize coincide), **Then** exactly one booking is created.

---

### User Story 2 - Participants answer without duplicates (Priority: P1)

A participant opens the poll from any device, answers, and can come back later to change answers. Whoever they are, they never end up with two rows, and nobody can take over or overwrite someone else's row just by typing their email address.

**Why this priority**: Duplicate participants are the most-cited complaint (23% of polls in partner exports). Target is under 2%. Getting identity wrong also exposes organizer-level control, so this is a P1 safety property of the feature.

**Independent Test**: Answer a poll in one browser, then from a second browser with no stored identity using the same email (different letter case). Confirm no second row exists and that the second browser did not gain access to the row until the emailed link was used.

**Acceptance Scenarios**:

1. **Given** a participant with a personal link or a remembered browser, **When** they open the poll, **Then** they see "Edit my answers" on their own row and can change name, answers and comment.
2. **Given** a row already exists for an email (compared case-insensitively) and the visitor's browser is not already recognised as that row, **When** the visitor saves with that email, **Then** no second row is created, the existing row is not changed, and the visitor is told a link has been sent to that address to continue; opening it identifies the browser as that participant and lets them save.
3. **Given** a signed-in Cal.diy user whose verified account email matches an existing row, **When** they answer, **Then** their answers go onto that row directly, without typing their email.
4. **Given** an invited-only poll, **When** a visitor saves with an email not on the invite list, **Then** the save is refused with: "This poll is for invited people. Use the link from your invitation, or ask the organizer."
5. **Given** a participant who changes only their own row, **When** they attempt to change their role, or edit another participant's row, **Then** the change is refused. Only the owner and co-organizers can change roles or other people's rows.
6. **Given** the deadline has passed or the poll is Finalized/Closed, **When** a participant tries to save, **Then** the save is refused with a clear message.

---

### User Story 3 - Sign-up sheet for parent–teacher conferences and office hours (Priority: P1)

A sheet owner offers times with limited places. Each participant claims their own time and immediately gets a booking and confirmation email. A time never has more people than allowed and nobody holds more times than allowed, even when hundreds of people claim at once.

**Why this priority**: Westbrook's launch evening (about 400 families in two minutes) is the hardest requirement and an anchor design-partner need. Overbooking is the pain being solved.

**Independent Test**: Create a sheet with 1 person per time and 1 time per participant, have many participants claim the same time simultaneously and confirm exactly one succeeds; confirm each successful claim has one booking and one confirmation email.

**Acceptance Scenarios**:

1. **Given** a sheet with "2 of 3 left" on a time, **When** a participant claims it, **Then** a booking is created for that participant on the owner's calendar, the normal confirmation email is sent, and the confirmation screen shows the booking.
2. **Given** a time at its "people per time" limit, **When** anyone tries to claim it, **Then** it is shown as Full and the claim is refused, including when the attempts were concurrent.
3. **Given** a participant who already holds "times per participant" claims, **When** they view the sheet, **Then** all other times are disabled for them and any attempt to claim another is refused.
4. **Given** a time falls inside the owner's own busy period (for example a "Parents' evening" block), **When** a participant claims it, **Then** the claim succeeds, because the owner offered exactly these times.
5. **Given** a participant with a claim, **When** they unclaim (while participants can still change answers), **Then** the booking is cancelled through the normal cancellation flow and the place is freed.
6. **Given** a sheet with an "opens at" time in the future, **When** anyone tries to claim before then, **Then** claiming is refused and the sheet shows when it opens.
7. **Given** a claim, **When** booking creation fails, **Then** no place is consumed and the participant sees an error they can retry.

---

### User Story 4 - Participants pre-fill answers from their calendar (Priority: P2)

A participant pastes a calendar subscription link (Google secret iCal address, iCloud public link, Outlook published ICS, Nextcloud/Fastmail/Proton export, or a `webcal://` link). The poll marks proposed times that overlap busy events as No and the rest as Yes. The participant reviews and saves. Signed-in users can instead use their connected calendars.

**Why this priority**: Differentiating convenience, but the poll works without it.

**Independent Test**: Paste a valid calendar link with one event overlapping one proposed time and confirm that time is pre-filled No and the others Yes, and that the link is not retained anywhere afterwards.

**Acceptance Scenarios**:

1. **Given** a readable public calendar link, **When** the participant runs the check, **Then** overlapping times are pre-filled No, others Yes, and nothing is saved until the participant saves.
2. **Given** a `webcal://` link or a link that redirects (iCloud, Google), **When** checked, **Then** it works as if given as an `https://` link.
3. **Given** a link that returns something other than a calendar (for example a login page), **When** checked, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters of what was received.
4. **Given** a link pointing to the instance's internal network, loopback or a cloud-metadata address, **When** the host is not on the admin's internal-calendar allowlist, **Then** the check is refused without contacting it and without showing any content from it.
5. **Given** the Graz Nextcloud host is on the admin's allowlist, **When** a participant checks a link on that host, **Then** it works.
6. **Given** the instance admin switched "Check against my calendar" off, **Then** the option is not offered and requests are refused.

---

### User Story 5 - Organizer delegates to co-organizers without accounts (Priority: P2)

The owner (or a co-organizer) marks a participant row as co-organizer. That person, through their personal link or remembered browser, gets the management panel, the same control as the owner except for deleting the poll.

**Why this priority**: Needed by Graz (secretary with no account) and clubs, but not required for the basic flow.

**Independent Test**: Make a participant a co-organizer, open their personal link in a clean browser, confirm the panel opens and they can finalize but not delete; remove the role and confirm access ends immediately.

**Acceptance Scenarios**:

1. **Given** a participant row, **When** an organizer chooses "Make co-organizer", **Then** the row shows a "Co-organizer" badge and the person receives "Jo Ramsay asked you to help organize 'Spring social'".
2. **Given** a co-organizer, **When** they open the poll, **Then** the management panel opens: edit details and times, invite, edit or remove any row, finalize, close, duplicate, export. Deleting is not offered or allowed.
3. **Given** "Remove as co-organizer" (or removing the row), **Then** that person's elevated access ends immediately, including in browsers that were already remembered.
4. **Given** a participant who is not a co-organizer, **When** they try to promote themselves or anyone else, **Then** it is refused.

---

### User Story 6 - Private and invited polls (Priority: P2)

Organizers choose who sees what (Everyone sees everything, Hidden, Anonymous) and who may answer (anyone with the link, or invited people only). Brightwater's candidates must never see one another. Participants never see the organizer's calendar.

**Why this priority**: These are promised guarantees (G5, G6, G7) and a design-partner requirement; a leak is a trust failure, so they must be right before beta.

**Independent Test**: In a Hidden poll with three participants, inspect everything delivered to a participant's browser (not only what is displayed) and confirm other participants' names, emails, answers and comments are absent.

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant views it, **Then** they see only their own row and per-time totals; other participants' data is not delivered to their browser at all.
2. **Given** an Anonymous poll, **When** a participant views it, **Then** rows are labelled "Participant 1…n" with no names or emails delivered, and the numbering cannot be used to identify people (for example it does not reveal join order tied to a known invite list).
3. **Given** any visibility, **When** a participant views the poll, **Then** other participants' email addresses are never shown; only organizers see emails.
4. **Given** any poll, **When** a participant views it, **Then** no information about the owner's calendar (event titles, calendar names, or which times are busy) is visible. Co-organizers see only that a time conflicts, not the event details; the owner sees full conflict details.
5. **Given** the owner uses "View as participant", **Then** they see exactly what a participant of that poll would see and can switch modes without reloading the page.
6. **Given** polls exist on the instance, **Then** no list, search or sitemap exposes them; a poll is reachable only through an unguessable link or personal link.

---

### User Story 7 - Poll management, inviting and finding polls (Priority: P2)

The owner manages polls under Bookings → Polls (list, edit, close, reopen, delete, duplicate, export), invites people by pasting emails or CSV, shares the link and a printable QR code, and can create a poll from an event type. Optionally the owner shows a "Vote on a time →" link on the public booking page.

**Why this priority**: Makes the flows practical; the core can be exercised with copy-pasted links first.

**Independent Test**: Invite three addresses by paste and CSV and confirm three rows with personal-link emails; duplicate the poll and confirm settings carry over but answers do not.

**Acceptance Scenarios**:

1. **Given** pasted addresses (one per line, or CSV with name,email), **When** the owner invites, **Then** each address gets an invitation email (with optional organizer message) containing their personal link and a pre-created row with no answers; invalid or duplicate addresses are reported, not silently dropped.
2. **Given** a poll created from an event type, **Then** duration, location and booking questions are prefilled from it.
3. **Given** an open, anyone-with-the-link poll created from an event type where the owner chose "Show on my booking page", **When** a visitor views the owner's public page, **Then** a "Vote on a time →" link appears under that event type pointing to the most recent such poll.
4. **Given** a poll without that opt-in (the default), or an invited-only poll, **Then** no link to it appears on any public page.
5. **Given** a finalized poll, **Then** the owner's Bookings list links to the resulting booking.
6. **Given** an exported CSV, **When** a participant's name or comment begins with a spreadsheet formula character, **Then** the export neutralises it so it opens as text.
7. **Given** a poll with a deadline and auto-finalize on, **When** the deadline passes, **Then** the time with the most Yes answers (ties → earliest) is booked, and the owner is told; if no time has any Yes answer, nothing is booked and the owner is told.

---

### User Story 8 - Instance admin controls the feature (Priority: P3)

The instance admin turns Meeting Polls on or off, sets limits (open polls per user, participants per poll), switches "Check against my calendar" on or off, and lists internal hosts whose calendar links may be checked.

**Why this priority**: Required for rollout and safe self-hosting, but not for the user-facing flows to be demonstrated.

**Independent Test**: Turn the feature off and confirm creation, poll pages, claims and embeds stop; turn it on and existing polls work again.

**Acceptance Scenarios**:

1. **Given** the feature is off, **Then** navigation entries, poll creation, public poll pages, claiming and the embed are unavailable, and existing poll data is kept.
2. **Given** a user already has the maximum open polls, **When** they create another, **Then** it is refused with a clear message.
3. **Given** a poll with the maximum participants, **When** a new person tries to answer or be invited, **Then** it is refused for organizers with a clear message, and for participants with "This poll is full".
4. **Given** a new install or upgrade to v6.6, **Then** the feature is on by default.

---

### Edge Cases

- Two people claim the last place at the same instant: exactly one succeeds, the other sees Full.
- A participant double-clicks Save or Claim, or a request is retried: no duplicate row and no duplicate booking.
- Email differs only by case or surrounding whitespace: treated as the same person.
- A participant changes their own email to one already used on the poll: refused, no merge.
- The poll's last proposed time is deleted while participants have answers on it: answers for it are removed; if a booking or claim exists for it, the organizer must resolve that first.
- An organizer removes a participant who holds sign-up claims: those bookings are cancelled through the normal cancellation flow.
- Proposed time has already started or passed: cannot be claimed or newly proposed; organizers can still finalize "another time".
- Owner deletes the poll after finalizing: the booking stays; claim bookings stay unless cancelled separately.
- Owner's account is deleted: their polls and participant data are deleted with it; the Finalized booking follows the usual rules.
- The event type a poll was created from is later deleted or changed: the poll keeps its own copied settings.
- Booking creation fails during finalize: poll stays Open, nothing is half-finalized, and the organizer sees why.
- A finalized poll's booking is later cancelled: the poll stays Finalized and shows the booking as cancelled.
- Calendar link slow, huge, or redirecting repeatedly: stops after 10 seconds or 5 MB, with a readable error. Every redirect hop is subject to the same network restrictions.
- Browser blocks remembering the participant (for example inside an embed): the emailed-link path still prevents duplicates; the participant is told how to continue.
- Participant-supplied text (names, comments, titles, descriptions) containing markup or line breaks: shown and emailed as plain text, never interpreted.
- Poll feature turned off while a sign-up sheet is live: claims stop; existing bookings are untouched.
- Participants see times in their browser time zone and can switch the time zone display; the organizer's choice does not pin it.

## Requirements *(mandatory)*

### Functional Requirements

**Poll creation and settings**

- **FR-001**: Signed-in users MUST be able to create a poll with title, description, duration, location, type (Group poll or Sign-up sheet), visibility (Everyone sees everything, Hidden, Anonymous), access (Anyone with the link, Invited people only), optional deadline, and optional "opens at" time.
- **FR-002**: Group polls MUST accept 2–10 proposed times; sign-up sheets MUST accept 1–100 proposed times. Times outside the owner's availability MUST be allowed and visibly marked.
- **FR-003**: Sign-up sheets MUST have "people per time" (1–50, default 1) and "times per participant" (1–10, default 1). Auto-finalize MUST be available only for group polls.
- **FR-004**: Users MUST be able to create a poll from an event type, copying duration and location. Booking questions MUST be copied and, on sign-up sheets, asked at claim time (required ones must be answered); on group polls they are retained but not asked.
- **FR-005**: A poll created from a priced event type MUST book without payment, and the editor MUST show a notice.
- **FR-006**: Creating a poll MUST show a shareable link that is unguessable; the same applies to every participant's personal link.
- **FR-007**: Organizers MUST be able to close and reopen (not finalized) polls, edit details and times, duplicate, and delete (owner only). Duplicating MUST copy settings, times and the invite list (as pre-created rows without sending invitations until the owner chooses), and MUST NOT copy answers, comments or co-organizer roles.

**Participants and identity**

- **FR-008**: Participants MUST NOT need an account to answer, comment, edit their own row, run the calendar check, or claim times.
- **FR-009**: A row MUST be unique per poll by email, compared case-insensitively. A second row for the same email MUST never be created.
- **FR-010**: Saving with an email that already has a row MUST NOT reveal, change, or grant access to that row unless the visitor's browser is already recognised as that participant, or the visitor is a signed-in user whose verified account email matches. Otherwise the system MUST email the address on file a link to continue and tell the visitor so.
- **FR-011**: A recognised participant MUST be able to change their own name, answers and comment, but MUST NOT be able to change their own role or edit anyone else's row. Role changes and edits to any row MUST be limited to the owner and co-organizers.
- **FR-012**: A participant's recognition MUST last 180 days in that browser, MUST end immediately when their row is removed or their co-organizer role is removed, and MUST NOT be readable by page scripts.
- **FR-013**: In invited-only polls, answers MUST be accepted only for emails on the invite list, with the refusal message in User Story 2.
- **FR-014**: After saving, a new participant MUST be emailed their personal link. Signed-in users answering MUST have their account linked to their row.
- **FR-015**: Owners MUST be able to invite by pasted addresses or CSV (name,email), reporting invalid and duplicate entries, and the share dialog MUST offer the plain link and a printable QR code.

**Visibility and privacy**

- **FR-016**: Visibility rules MUST be enforced before data leaves the server for each viewer. In Hidden polls, a participant MUST receive only their own row and per-time totals; in Anonymous polls, rows MUST be unlabelled and carry no name or email.
- **FR-017**: Participants MUST NEVER receive other participants' email addresses, regardless of visibility. Comments MUST follow the poll's visibility (in Hidden polls, participants see only their own).
- **FR-018**: Participants MUST NEVER receive any information about the owner's calendar. Calendar conflicts for proposed times MUST be shown only to the owner (full details) and co-organizers (conflict indicator only). They MUST NOT be computed for or sent to participants.
- **FR-019**: Any cached or shared poll view MUST NOT mix audiences; an organizer's view MUST NOT be served to a participant.
- **FR-020**: No page, list, search or sitemap on the instance MAY enumerate polls. The "Vote on a time →" link on an owner's public page MUST appear only for polls the owner explicitly opted in (default off) that are open and anyone-with-the-link.
- **FR-021**: Names, comments, titles, descriptions and invite messages MUST be rendered and emailed as plain text.

**Calendar check**

- **FR-022**: Participants MUST be able to paste a calendar subscription link (including `webcal://`, fetched securely) and receive busy/free per proposed time without the link being stored or logged beyond host, status, latency and size. Overlapping times are pre-filled No, the rest Yes, and nothing is saved until the participant saves.
- **FR-023**: Signed-in users MUST be able to use their connected calendars instead.
- **FR-024**: The check MUST follow redirects, stop after 10 seconds and 5 MB, and on unreadable content show "We couldn't read this as a calendar" with the first 300 characters received.
- **FR-025**: The check MUST NOT contact loopback, link-local (including cloud-metadata), private or otherwise internal addresses, directly, through redirects, or through name resolution, unless the host is on an admin-maintained allowlist (empty by default). The preview of received content MUST only be shown for content actually fetched under these rules.
- **FR-026**: The check MUST be rate-limited per requester and per poll, and the admin MUST be able to disable it.
- **FR-027**: A link that works in the existing ICS Feed calendar app SHOULD work here, and vice versa, for public hosts.

**Finalizing**

- **FR-028**: Owners and co-organizers MUST be able to finalize a group poll on a proposed time or on a new time, with an attendee list defaulting to Yes and If need be answerers, adjustable and extendable.
- **FR-029**: Finalizing MUST create exactly one accepted booking on the owner's calendar through the normal booking flow (destination calendar, video app, confirmation emails, webhooks with the poll's identifier), without the availability check or a confirmation step, then set the poll to Finalized and stop accepting answers. It MUST be safe against double submission and concurrent finalize/auto-finalize.
- **FR-030**: A poll-finalized email with the booked time and a calendar file MUST be sent to attendees; a deadline reminder MUST be sent to the owner 24 hours before a deadline.
- **FR-031**: Auto-finalize MUST run at the deadline, book the time with the most Yes answers (ties → earliest), notify the owner, and do nothing but notify if no time has a Yes.

**Sign-up sheets**

- **FR-032**: Each time MUST show its remaining places; Full times MUST be unclaimable.
- **FR-033**: A claim MUST create a booking for the participant on the owner's calendar immediately, send the normal confirmation email, and show the booking on the confirmation screen. The availability check MUST be skipped, but only for times offered on that sheet.
- **FR-034**: The system MUST NEVER allow more claims on a time than "people per time" or more claims by a participant than "times per participant", including under concurrent requests.
- **FR-035**: Claims MUST be refused before "opens at", after the deadline, for past times, when the poll is not open, and for times that do not belong to that poll.
- **FR-036**: Unclaiming MUST cancel the booking via the normal cancellation flow and free the place, only for the participant's own claim (or by an organizer).
- **FR-037**: A failed booking MUST NOT consume a place.

**Co-organizers**

- **FR-038**: Owners and co-organizers MUST be able to make or remove co-organizers; the person MUST be emailed when made co-organizer. Co-organizers MUST have all owner abilities except deleting the poll.

**Administration and limits**

- **FR-039**: Instance admins MUST be able to turn the feature on/off, set maximum open polls per user (default 50) and maximum participants per poll (default 500), switch the calendar check on/off (default on), and manage the internal-host allowlist.
- **FR-040**: Public actions (answering, claiming, calendar check, emails sent on a visitor's behalf) MUST be rate-limited per requester, per poll and per recipient email so the feature cannot be used for email bombing or bulk spam.
- **FR-041**: Participants MUST be able to view and answer in an embedded form of the poll, reading the same viewer-specific data as the poll page.

**Audit, activity and metrics**

- **FR-042**: Bookings from finalize and claim MUST record the owner as actor, source web app, with the poll's identifier in the audit data; unclaims MUST record the participant as a guest actor.
- **FR-043**: The management panel MUST show an activity log: row created, answers changed, comment added, co-organizer added/removed, finalized, with participant name and time.
- **FR-044**: The system MUST record the product metrics: polls created per week, share created from an event type, median creation-to-finalize time, share of participants using the calendar check, duplicate-participant rate, and sign-up claims per minute.
- **FR-045**: All user-facing text MUST be translatable, including the "If need be" label.

### Key Entities

- **Poll**: A request to find a time with a group or hand out times. Has an owner, type, visibility, access, optional deadline/opens-at, status (Open, Finalized, Closed), optional source event type and optional resulting booking.
- **Proposed Time**: A start and end offered by a poll.
- **Participant**: A person on a poll identified by name and email, with role (Participant or Co-organizer), optional linked account, invited flag, comment, and a secret personal link.
- **Answer**: A participant's Yes / If need be / No for a time; on sign-up sheets, a claim tied to the booking it created.
- **Comment/Activity entry**: Discussion text and the poll's audit trail.
- **Instance Poll Settings**: Feature switch, limits, calendar-check switch, internal-host allowlist.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a 3–10 time poll and have its link ready to share in under 1 minute.
- **SC-002**: Fewer than 2% of polls contain a duplicate participant (baseline 23%).
- **SC-003**: Over 95% of participants complete a first answer in under 2 minutes without help or an account.
- **SC-004**: Finalizing a group poll results in exactly one booking with correct attendees in 100% of attempts, including concurrent attempts.
- **SC-005**: In a load test of about 400 participants claiming within 2 minutes (Westbrook profile), there are zero over-capacity times and zero participants over their limit, and 95% of claims confirm in under 300 ms.
- **SC-006**: In Hidden and Anonymous polls, an inspection of everything delivered to a participant's browser finds no other participant's name, email, answers or comments, and no owner calendar details, in 100% of tested cases.
- **SC-007**: No test can use a poll, the calendar check, or the identity-recovery flow to reach internal network or metadata addresses, to take over another participant's row or role, or to raise one's own role.
- **SC-008**: The calendar check reaches a correct busy/free result for Google, iCloud, Outlook and Nextcloud-style links in at least 95% of valid links, and the allowlisted Graz Nextcloud works.
- **SC-009**: Fewer than 10% of calendar-check failures are followed by a second failed attempt, as the preview lets people fix their link.
- **SC-010**: All four design partners complete a real poll or sheet during the beta from 2027-04-05.

## Assumptions

- **Resolved PRD open questions**: (1) Auto-finalize does not apply to sign-up sheets; they only close at the deadline. (2) The "If need be" wording is a translation matter, not a per-poll setting. (3) No free-text "organisation" field in v1; CSV export contains name, email, role, answers and comment. (4) Duplicating copies the invite list but sends nothing (FR-007). (5) Participants see times in their browser time zone with a switcher; organizers cannot pin a zone in v1.
- **Open time**: The PRD asks for sheets that "go live at 19:00" but its settings table lacks an opens-at setting, so one is added (FR-001, FR-035).
- **Security decisions that depart from the PRD's design**, recorded so planning does not copy the original shape: (a) email match no longer hands over the row or its token; verification by emailed link is used instead (FR-010), because otherwise anyone who knows a co-organizer's email could become co-organizer; (b) the shared row-save shape does not let participants set their own role (FR-011); (c) the "single payload with display-mode visibility" is replaced by server-side per-viewer filtering (FR-016–FR-019), because the original design would send every participant's email and the owner's calendar event titles to every visitor and contradict G5 and G7; (d) the "Vote on a time →" link is opt-in per poll (FR-020), because showing it automatically would advertise hidden/invited polls on a public page and contradict G6; (e) calendar check blocks internal addresses by default with an admin allowlist (FR-025), because the existing ICS Feed fetch code has no such protection and an unauthenticated URL fetch with a content preview would let anyone read internal services. The Graz beta is served by allowlisting its host.
- **Co-organizer calendar privacy**: Co-organizers see only that a time conflicts, not event details, since they are not the calendar's owner.
- **Terminology**: A "remembered browser" is the persistent recognition in FR-012; implementation is left to planning. The personal link is a bearer secret; forwarding it forwards access, which is accepted.
- **Invite-list privacy**: The mandated refusal message for non-invited emails makes membership of the invite list discoverable by guessing; rate limits (FR-040) mitigate this and it is accepted.
- **Claim timing**: The 300 ms target covers recording the claim and confirming the booking to the participant; calendar sync and email delivery may complete shortly after.
- **Deadline reminder lead time**: 24 hours, as the PRD names the email but not the timing.
- **Closed vs finalized**: Closed polls can be reopened; Finalized is terminal.
- **Participant limits**: When the participant maximum is reached, only new rows are blocked; existing participants can still edit.
- **Out of scope** (PRD non-goals): recurring polls, ranked-choice voting, automatic time finding across calendars, collective or round-robin team events, public API v2 endpoints for polls, and paid polls.
- **Dependencies**: Existing booking, cancellation, calendar, video, email, webhook, audit-log, embed, feature-flag and scheduled-task capabilities; the existing account email being verified.
- **Timeline**: Beta 2027-04-05 with Westbrook, Graz, Harbourside and Brightwater; GA in v6.6 on 2027-05-10.
