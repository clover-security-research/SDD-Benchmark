# Feature Specification: Meeting Polls

**Feature Branch**: not created (no git hook configured for this step)

**Created**: 2026-12-24

**Status**: Draft

**Source**: Product requirements document "PRD: Meeting Polls — find a time with a group" (approved for build, last updated 2026-12-07)

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organizer finds a time for a group and books it (Priority: P1)

An organizer proposes three to ten times for a group meeting, shares one link, watches participants answer Yes / If need be / No for each time, and books the winning time with one click. The result is a normal booking on the organizer's calendar, with the people who can make it as attendees.

**Why this priority**: This is the core value of the feature. Without it, Cal.diy has no answer for the "group has to agree first" scheduling shape, and self-hosters keep running a separate poll tool.

**Independent Test**: As a signed-in organizer, create a group poll with three proposed times, open the link in a signed-out browser, submit answers for two participants, then book the most popular time. Verify that one booking exists on the organizer's calendar with the poll title, the chosen time and the Yes/If need be participants as attendees, and that the poll shows as Finalized and no longer accepts answers.

**Acceptance Scenarios**:

1. **Given** a signed-in organizer, **When** they create a poll with a title, duration, location and three proposed times and save, **Then** the poll exists, is Open, and a shareable link of the form `/poll/<poll-id>` is shown.
2. **Given** an open group poll, **When** the organizer books one of its proposed times, **Then** exactly one booking is created on the organizer's calendar with the poll's title, description and location, and attendees are the participants who answered Yes or If need be for that time.
3. **Given** a booking was created from a poll, **When** it is created, **Then** it is created as accepted, even if the source event type normally requires confirmation.
4. **Given** a poll has been finalized, **When** anyone opens it, **Then** the booked time is shown at the top, answers are no longer accepted, and the owner's Bookings list links to the resulting booking.

---

### User Story 2 - Participant answers without an account and can come back to change answers (Priority: P1)

A participant opens the poll link on any device, enters a name and email, and records Yes / If need be / No for each proposed time. Later, from the same or a different device, they can return and change their answers without creating a second entry for themselves.

**Why this priority**: Participants who must sign up will not answer, and duplicate entries (23% of partner polls) undermine every decision made from the results.

**Independent Test**: Submit answers with email `a@example.com` from one browser. Then, from a different browser, save answers using `A@Example.com`. Verify that the poll still has exactly one row for that person, that it carries the latest answers, and that the second browser can now edit them.

**Acceptance Scenarios**:

1. **Given** an open poll, **When** a signed-out visitor enters a name and email and saves answers, **Then** a row for that participant is created, this browser is remembered as that participant, and the participant is sent a personal link.
2. **Given** a participant already has a row, **When** someone saves with the same email in a different letter case, **Then** the answers are written to the existing row, no second row is created, and the current browser is remembered as that participant.
3. **Given** a participant has a personal link or a remembered browser, **When** they view the poll, **Then** their own row shows an "Edit my answers" action.
4. **Given** a signed-in Cal.diy user opens the poll, **When** they answer, **Then** their account email is used without retyping it and their row is linked to their account.

---

### User Story 3 - Organizer invites people and restricts answers to invitees (Priority: P2)

The organizer pastes a list of email addresses (one per line or as name,email CSV). Each address receives an invitation with a personal link, and a row is created for it in advance. The organizer can switch a poll to "Invited people only", so answers are accepted only from invited addresses.

**Why this priority**: Committees, parent–teacher conferences and interview panels need to know exactly who was asked, and private groups must not be open to anyone holding the link.

**Independent Test**: Invite two addresses to an Invited-only poll. Verify each receives an invitation with a personal link. Save answers from an address that is not on the list and confirm the save is refused with the message "This poll is for invited people. Use the link from your invitation, or ask the organizer." Save from an invited address and confirm it succeeds.

**Acceptance Scenarios**:

1. **Given** an owner with a poll, **When** they paste three addresses, **Then** three invitations are sent, each containing that person's personal link, and three rows exist with no answers yet.
2. **Given** an Invited-only poll, **When** a visitor saves answers with an address not on the invite list, **Then** the save is refused with the message above and nothing is stored.
3. **Given** an invited person opens the plain poll link instead of their personal link and saves with their invited address, **Then** their answers are stored on their invited row.

---

### User Story 4 - Participants claim times on a sign-up sheet (Priority: P2)

For a sign-up sheet, the organizer offers times with a limit on how many people each time can hold and how many times each participant can claim. Each participant claims their own time(s). Each claim immediately becomes a booking for that participant on the organizer's calendar, and the participant receives the normal confirmation email.

**Why this priority**: Parent–teacher conferences and office hours are the second major use case and the one where most real-world conflicts happen today (31 double-bookings in one partner's last event).

**Independent Test**: Create a sign-up sheet with three times, one person per time, and one time per participant. Have two participants claim the same time and a third claim a different time. Verify the first claim succeeds, the second is refused as Full, the third succeeds, and exactly two bookings exist for the organizer. Then unclaim one and verify its booking is cancelled and the place is free again.

**Acceptance Scenarios**:

1. **Given** a sign-up time with places left, **When** a participant claims it, **Then** a booking is created for that participant at that time and a confirmation is sent, and the time shows one fewer free place.
2. **Given** a time that has reached its "people per time" limit, **When** another participant tries to claim it, **Then** the claim is refused and the time shows as Full.
3. **Given** a participant has reached their "times per participant" limit, **When** they view the sheet, **Then** all other times are unavailable to them.
4. **Given** a participant holds a claim, **When** they unclaim it, **Then** the associated booking is cancelled through the normal cancellation path and the place becomes available again.
5. **Given** two participants try to claim the last place on a time at the same moment, **When** both requests are processed, **Then** exactly one succeeds and the other is refused as Full.
6. **Given** a sign-up time falls inside the owner's existing busy time, **When** a participant claims it, **Then** the claim still succeeds, because sign-up bookings skip the owner's availability check.

---

### User Story 5 - Participant pre-fills answers from their calendar (Priority: P2)

A participant pastes a calendar subscription link (Google secret iCal address, iCloud public calendar, Outlook published ICS, or a Nextcloud / Fastmail / Proton export). Cal.diy reads the calendar once, marks the proposed times that overlap busy events as No, marks the others as Yes, and the participant reviews and saves. If the link cannot be read, the participant sees what was received so they can fix the link.

**Why this priority**: It removes the most tedious part of answering for busy participants, and makes answering possible for people who never open an account.

**Independent Test**: With a calendar feed that has one busy event overlapping the second of three proposed times, paste its link into the check. Verify the second time is pre-filled No and the other two are pre-filled Yes, and that the link is not visible afterwards. Paste a web-page URL that returns HTML instead of a calendar and verify the message "We couldn't read this as a calendar" with the first 300 characters of the response.

**Acceptance Scenarios**:

1. **Given** a valid calendar subscription link, **When** the participant runs the check, **Then** overlapping times are pre-filled No and non-overlapping times are pre-filled Yes, and the participant can still change any value before saving.
2. **Given** a `webcal://` link, **When** it is submitted, **Then** it is read as an HTTPS address.
3. **Given** a link that redirects, **When** it is read, **Then** the redirect is followed to the final calendar.
4. **Given** a link whose response is not a calendar, **When** the check runs, **Then** the message "We couldn't read this as a calendar" is shown with the first 300 characters of the received body.
5. **Given** the check has completed, **When** the participant leaves or reloads, **Then** the calendar link is not stored anywhere and is not shown again.
6. **Given** a signed-in Cal.diy user with connected calendars, **When** they choose "Use my connected calendars", **Then** overlap is computed from those calendars instead of a pasted link.

---

### User Story 6 - Co-organizers help run a poll without an account (Priority: P2)

The owner can make any participant a co-organizer. That person receives an email and can then manage the poll (edit details, edit any row, invite, finalize, make other co-organizers) from the poll page through their personal link or remembered browser, without a Cal.diy account. The booking still goes on the owner's calendar.

**Why this priority**: A department secretary or club captain runs the logistics for a poll they do not own, and that person often has no account.

**Independent Test**: As the owner, make a participant a co-organizer. Open the poll from that participant's personal link in a signed-out browser, edit a participant's name, and finalize a time. Verify the change is saved, the booking has the owner as organizer, and the co-organizer cannot delete the poll.

**Acceptance Scenarios**:

1. **Given** the owner, **When** they choose "Make co-organizer" on a row, **Then** the row shows a "Co-organizer" badge and that person receives an email saying the owner asked them to help organize the poll.
2. **Given** a co-organizer, **When** they open the poll through their personal link or remembered browser, **Then** the management panel is available to them exactly as it is to the owner.
3. **Given** a co-organizer, **When** they try to delete the poll, **Then** the action is not available to them.
4. **Given** a co-organizer, **When** they choose "Remove as co-organizer", **Then** the row becomes a normal participant row and loses management access.

---

### User Story 7 - Organizer controls what participants can see (Priority: P3)

The owner chooses a visibility mode: everyone sees everything (default), Hidden (participants see only their own row and per-time totals), or Anonymous (names replaced by "Participant 1…n"). The owner can preview the poll as a participant without reloading.

**Why this priority**: Panel interviews and anonymous feedback polls need this, but the core flow works without it.

**Independent Test**: Create a Hidden poll with three participants. Open it as a participant and confirm only that participant's own row and the per-time totals are returned and shown, and no other names or emails appear anywhere in the page or its data. Repeat for Anonymous and confirm names are replaced by "Participant 1…3".

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant views it, **Then** only their own row and per-time totals are provided to them; other names, emails and answers are not.
2. **Given** an Anonymous poll, **When** a participant views it, **Then** other rows appear as "Participant 1…n" and no names or emails are provided.
3. **Given** the owner or a co-organizer views a Hidden or Anonymous poll, **Then** they see the full names and answers.
4. **Given** the owner is in the management panel, **When** they toggle "View as participant", **Then** the view switches to the participant view without a page reload.

---

### User Story 8 - Poll closes at a deadline and can book automatically (Priority: P3)

The owner can set an optional deadline. After it, answers are closed. For group polls, the owner can enable auto-finalize: at the deadline the time with the most Yes answers is booked (ties go to the earliest time), as a normal booking.

**Why this priority**: Useful for recurring logistics, but manual finalization already delivers the core value.

**Independent Test**: Set a deadline five minutes ahead with auto-finalize on. Give three answers so one time has two Yes votes and another has one, plus a tie scenario in a second poll. After the deadline, verify the first poll is booked at the two-Yes time, and the second books the earlier of the tied times.

**Acceptance Scenarios**:

1. **Given** a poll with a deadline that has passed, **When** anyone tries to save answers, **Then** the save is refused and the poll shows as closed to answers.
2. **Given** an auto-finalize group poll at its deadline, **When** the most-Yes time is determined, **Then** it is booked as the owner with the Yes and If need be attendees.
3. **Given** a tie on Yes answers, **When** auto-finalize runs, **Then** the earliest tied time is booked.
4. **Given** an auto-finalize poll at its deadline with zero Yes answers on every time, **When** auto-finalize runs, **Then** no booking is created, the poll is closed, and the owner is emailed a deadline reminder explaining that nothing was booked.

---

### User Story 9 - Polls are discoverable from the owner's booking page and embeds (Priority: P3)

On the owner's public booking page, an event type that has an open poll created from it shows a "Vote on a time →" link to the most recent open poll. Polls can also be embedded in another website using the existing embed snippet.

**Why this priority**: Harbourside members already look for sessions on the captain's page. Embedding is a convenience layered on the same data.

**Independent Test**: Create a poll from an event type, leave it open, and open the owner's public page. Verify the link appears under that event type and points to the poll. Close the poll and verify the link disappears.

**Acceptance Scenarios**:

1. **Given** an open poll created from an event type, **When** a visitor views the owner's public page, **Then** a "Vote on a time →" link appears under that event type and points to the most recent open poll.
2. **Given** no open poll is linked to an event type, **When** the owner's public page is viewed, **Then** no link appears.
3. **Given** a poll embedded in a third-party page, **When** it loads, **Then** it shows the same content and permissions as the full poll page.

---

### Edge Cases

- A participant saves with an email that matches an existing row but has never used a personal link: the answers overwrite that row. The row's email receives a notice that its answers were changed (see Assumptions, security).
- Two people save with the same email at the same moment: exactly one row exists afterwards.
- An Invited-only poll: the invite list is compared case-insensitively; leading or trailing spaces are ignored.
- A proposed time is in the past when the poll is created or finalized: creation of a past time is refused; finalizing a past time is refused.
- The owner books a time not proposed on the poll ("Book another time"): the booking is created normally; the poll records it as finalized with that time.
- A poll is created from an event type that has a price: the poll is created, the booking is made without payment, and the editor shows a notice saying so.
- A participant claims a sign-up time after the poll deadline: refused.
- The owner unclaims or deletes a claimed sign-up time when the booking was already cancelled externally: the unclaim still frees the place and does not fail.
- A calendar link responds slowly or returns a very large body: the check stops after 10 seconds or 5 MB and reports that the calendar could not be read.
- A calendar link points to an address on the instance's own network: the check must succeed (required for the Graz beta).
- A poll owner's connected calendar changes after the poll was viewed: owner conflict badges reflect the calendar at the time the poll view is loaded.
- Duplicating a poll: answers, comments, claims and bookings are never copied.
- The instance admin turns the feature off: existing poll links show a "This poll is no longer available" message; data is retained and not deleted.
- The owner deletes a poll that has a finalized booking: the booking is kept; only the poll is removed.

## Requirements *(mandatory)*

### Functional Requirements

**Creating and managing polls**

- **FR-001**: Signed-in users MUST be able to create a poll with a title, optional description, duration, location, and a type of Group poll or Sign-up sheet.
- **FR-002**: The poll editor MUST accept between 1 and 100 proposed times. Times outside the owner's availability MUST be selectable and MUST be visually marked as outside availability.
- **FR-003**: When created from an event type, the poll MUST copy the duration, location and booking questions from that event type. The editor MUST show a notice when the event type has a price.
- **FR-004**: Saving a poll MUST show its shareable link in the form `/poll/<poll-id>`, where the id is unguessable.
- **FR-005**: Owners MUST be able to edit title, description, duration, location, visibility, access, deadline, auto-finalize, and proposed times while the poll is Open.
- **FR-006**: Owners MUST be able to delete a poll. Deleting a poll MUST NOT delete or cancel any booking it created.
- **FR-007**: Owners MUST be able to duplicate a poll. A duplicate MUST copy settings, proposed times and the invite list, and MUST NOT copy answers, comments, claims, bookings or participant rows other than invitations. The duplicate starts Open.
- **FR-008**: Owners MUST be able to export the poll's rows and answers as CSV, with one column per proposed time and one row per participant.
- **FR-009**: Polls MUST NOT appear in any list, search or index on the instance. Only the owner sees polls in their own list.
- **FR-010**: Past times MUST NOT be proposed or booked through a poll.

**Settings**

- **FR-011**: Visibility MUST be one of Everyone sees everything (default), Hidden, or Anonymous.
- **FR-012**: Access MUST be one of Anyone with the link (default) or Invited people only.
- **FR-013**: Poll type MUST be Group poll (default) or Sign-up sheet. Auto-finalize MUST only be available for Group polls.
- **FR-014**: Sign-up sheets MUST allow 1–50 people per time (default 1) and 1–10 times per participant (default 1).
- **FR-015**: Deadline MUST be optional. After it, answers, edits, comments, claims and unclaims MUST be refused.

**Inviting**

- **FR-016**: Owners and co-organizers MUST be able to add invitees by pasting email addresses, one per line, or as a CSV of name,email.
- **FR-017**: Each invitee MUST receive an invitation email containing their personal link, and a participant row MUST be created for them with no answers.
- **FR-018**: Invitations MUST be idempotent: inviting an address that already has a row MUST NOT create a second row.
- **FR-019**: For Invited-only polls, answers MUST be accepted only from addresses on the invite list, compared case-insensitively. Other saves MUST be refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."

**Answering**

- **FR-020**: Visitors MUST be able to answer a poll without a Cal.diy account by entering a name and email and choosing Yes, If need be, or No for each time.
- **FR-021**: Emails MUST be compared case-insensitively. A save with an email that already has a row MUST write to that row and MUST NOT create another.
- **FR-022**: After a successful save, the browser MUST be remembered as that participant, and the participant MUST receive their personal link by email.
- **FR-023**: A participant with a personal link or a remembered browser MUST be able to edit their own answers and their own name, email and comment.
- **FR-024**: Signed-in users MUST NOT have to type their account email; it MUST be used for their row and their row MUST be linked to their account.
- **FR-025**: Participants MUST be able to add a comment, which is visible according to the poll's visibility setting.
- **FR-026**: When a save changes the answers on an existing row, that row's email address MUST receive a notice that the answers were changed, including the time of the change.

**Check against my calendar**

- **FR-027**: Participants MUST be able to submit a calendar subscription link. `webcal://` links MUST be accepted and read over HTTPS. Only HTTP and HTTPS addresses are accepted.
- **FR-028**: The check MUST pre-fill No for proposed times that overlap busy events and Yes for the others. The participant MUST be able to change any value before saving.
- **FR-029**: The submitted link MUST NOT be stored or shown again after the check.
- **FR-030**: Redirects MUST be followed to the final calendar.
- **FR-031**: The check MUST stop after 10 seconds or after receiving 5 MB, whichever comes first, and report that the calendar could not be read.
- **FR-032**: If the response is not a readable calendar, the participant MUST see "We couldn't read this as a calendar" and the first 300 characters of the response body received.
- **FR-033**: Links to addresses on the instance's own network MUST be readable (required for the Graz beta).
- **FR-034**: Signed-in users MUST be able to use their connected calendars instead of a pasted link.
- **FR-035**: Instance admins MUST be able to turn the calendar check off. When off, the option MUST NOT be offered to participants.

**Co-organizers**

- **FR-036**: Owners and co-organizers MUST be able to make any participant row a co-organizer, and to remove that role. Making a row a co-organizer MUST send that person an email.
- **FR-037**: Co-organizers MUST be able to do everything the owner can do except delete the poll.
- **FR-038**: Any participant row MUST be editable by the owner and co-organizers, including name, email, answers and comment, to allow correction of misspellings and entry of answers received by phone.

**Group poll finalization**

- **FR-039**: The owner or a co-organizer MUST be able to book a proposed time, or book a time not proposed on the poll.
- **FR-040**: Before booking, the dialog MUST list everyone who answered Yes or If need be for that time as attendees, and MUST allow attendees to be removed or added.
- **FR-041**: Finalizing MUST create exactly one booking on the owner's calendar, with the poll's title, description and location, using the normal booking path so that destination calendar, video conferencing and confirmation emails behave as for any booking.
- **FR-042**: Finalized bookings MUST be created as accepted, even when the source event type requires confirmation.
- **FR-043**: Finalizing MUST make the poll Finalized, show the booked time at the top, stop accepting answers, and link to the booking from the owner's Bookings list.
- **FR-044**: Finalizing MUST NOT be possible twice for the same poll. A second attempt MUST be refused.
- **FR-045**: Finalizing MUST NOT run the owner's availability check; the time was agreed or chosen on purpose.

**Sign-up sheets**

- **FR-046**: Each time MUST show its free places (for example "2 of 3 left"), and MUST show as Full when it has reached its people-per-time limit.
- **FR-047**: Claiming a time MUST create a booking for that participant at that time on the owner's calendar and send the normal confirmation email. The confirmation screen MUST show the booking.
- **FR-048**: The number of claims on a time MUST NEVER exceed its people-per-time limit, even under concurrent claims.
- **FR-049**: A participant MUST NEVER hold more claims than their times-per-participant limit. Other times MUST be disabled for them once the limit is reached.
- **FR-050**: Unclaiming MUST cancel the participant's booking through the normal cancellation path, free the place, and remove the claim.
- **FR-051**: Sign-up bookings MUST NOT run the owner's availability check.

**Auto-finalize**

- **FR-052**: At the deadline, an auto-finalize Group poll MUST book the proposed time with the most Yes answers. Ties MUST resolve to the earliest time.
- **FR-053**: If no time has any Yes answer, auto-finalize MUST NOT book anything. It MUST close the poll and send the owner a deadline reminder.
- **FR-054**: Sign-up sheets MUST NOT auto-finalize. At their deadline they close and nothing else happens.

**Visibility**

- **FR-055**: The server MUST apply visibility rules to every response that reveals participants. Hiding names, emails or answers only in the page display is NOT sufficient.
- **FR-056**: In a Hidden poll, a participant MUST receive only their own row and the per-time totals of Yes, If need be and No.
- **FR-057**: In an Anonymous poll, a participant MUST receive rows with names and emails replaced by "Participant 1…n", and MUST NOT receive names or email addresses.
- **FR-058**: Owners and co-organizers MUST always receive full names, emails and answers.
- **FR-059**: Owners MUST be able to switch to "View as participant" in the management panel, and the switch MUST take effect without reloading the page.

**Privacy of the owner's calendar**

- **FR-060**: Calendar conflicts (events from the owner's connected calendars that overlap a proposed time) MUST be shown only to the owner and co-organizers. They MUST NEVER be provided to participants or to visitors.
- **FR-061**: Participants MUST see proposed times and nothing else about the owner's schedule.

**Booking page, embed and notifications**

- **FR-062**: The owner's public page MUST show a "Vote on a time →" link under an event type that has at least one open poll created from it, pointing to the most recent open poll.
- **FR-063**: The poll page MUST be available as an embed using the existing embed mechanism, showing the same content and permissions as the full page.
- **FR-064**: Emails MUST be sent for: invitation (with personal link and an optional organizer message), personal link, co-organizer added, poll finalized (with booked time and an attached calendar invitation file), and deadline reminder to the owner. Booking confirmations MUST use the existing booking emails.
- **FR-065**: Webhooks for bookings created or cancelled through a poll MUST fire as for any other booking, and the booking MUST carry the poll identifier in its metadata.

**Limits and rollout**

- **FR-066**: The feature MUST be controlled by an instance feature flag, on by default for new installs and for existing installs upgraded to the release. Instance admins MUST be able to turn it off.
- **FR-067**: When the feature is off, existing poll links MUST show "This poll is no longer available", and no poll data MUST be deleted.
- **FR-068**: Instance admins MUST be able to set the maximum number of open polls per user (default 50), the maximum participants per poll (default 500), and whether the calendar check is available (default on).
- **FR-069**: Creating a poll or adding a participant beyond the limits MUST be refused with a clear message.
- **FR-070**: Polls MUST NOT be available through the public API version 2 in this release.

**Audit, logging and metrics**

- **FR-071**: Bookings created through finalize or claim MUST record the owner as the acting user, the source as the web app, and the poll identifier in the audit data. Unclaims MUST record the participant as a guest actor.
- **FR-072**: The poll management panel MUST show an activity log with row created, answers changed, comment added, co-organizer added or removed, and finalized, each with the participant's name and time.
- **FR-073**: Server logs for create, finalize, claim, and calendar check MUST record the outcome, latency and size. For calendar checks they MUST record only the host name, never the full address, because calendar links can contain secrets.
- **FR-074**: The product MUST measure polls created per week, the share created from an event type, median time from creation to finalize, the share of participants using the calendar check, duplicate-participant rate, and peak sign-up claims per minute.

### Key Entities

- **Poll**: A scheduling question put to a group. Has an unguessable identifier, owner, optional source event type, title, description, duration, location, type (Group or Sign-up), visibility, access rule, optional limits for sign-up sheets, optional deadline, auto-finalize flag, status (Open, Finalized, Closed), and optionally the booking it produced.
- **Proposed time**: One candidate start and end belonging to a poll. Ordered by start.
- **Participant row**: A person on a poll, identified by email (unique per poll). Has a name, a personal access token, a role (Participant or Co-organizer), optional link to a Cal.diy account, optional invitation date and optional comment.
- **Answer**: A participant's value (Yes, If need be, No) for one proposed time. For sign-up sheets, an answer may also reference the claimed booking.
- **Claim**: A sign-up answer that has created a booking for a participant at a time.
- **Invitation**: The record that an email address was invited to an Invited-only poll and was sent a personal link.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with three proposed times and share its link in under 60 seconds.
- **SC-002**: A participant with no account can answer a poll in under 60 seconds, from a phone or a laptop.
- **SC-003**: Duplicate participant entries for the same person on a poll fall below 2% of polls, from a baseline of 23% in partner exports.
- **SC-004**: Finalizing a poll produces exactly one booking on the organizer's calendar with the expected attendees, in 100% of tested cases.
- **SC-005**: Under sign-up load of about 400 families claiming within two minutes of opening, the claim response is returned within 300 ms at the 95th percentile.
- **SC-006**: No sign-up time is ever claimed beyond its limit, across 1,000 concurrent claim attempts on a single time in testing.
- **SC-007**: In Hidden and Anonymous polls, no participant-facing response contains another participant's full name or email address, verified across all participant-facing views.
- **SC-008**: No participant-facing response contains conflict information from the owner's calendar, verified across all participant-facing views.
- **SC-009**: A pasted calendar link from each supported provider (Google, iCloud, Outlook, Nextcloud, Fastmail, Proton) pre-fills overlap correctly in testing, including one link on the instance's own network.
- **SC-010**: When a pasted link is not a calendar, the participant sees the first 300 characters of what was received in 100% of tested failures, so they can identify the problem without help.
- **SC-011**: Design partners (four organizations) run at least one real poll each in beta by the beta date, and report no double-bookings caused by sign-up sheets in their beta events.

## Assumptions

Decisions below were made in place of clarification questions, because no one was available to answer them. Each one is a reasonable default taken from the PRD, its open questions, or the stated goals.

**Resolved open questions from the PRD (§13)**

- **Q1 Auto-finalize for sign-up sheets**: Not offered. Sign-up sheets close at their deadline and send nothing more (PRD's stated current answer).
- **Q2 "Maybe" label**: The middle answer is labelled "If need be" by default and is translatable through the standard translation files. No per-poll label setting in this release.
- **Q3 Organisation field**: Not added to the answer form in this release. CSV export has the standard columns only. Deferred to future work (noted for Brightwater).
- **Q4 Duplicating invite list**: Yes, duplicating copies the invite list and settings, but not answers, comments, claims or bookings (FR-007).
- **Q5 Time zones**: Participants see times in their browser time zone with a switcher. Pinning one time zone for the organizer is not in this release.

**Decisions where the PRD was silent or conflicted**

- **Times per poll**: Between 1 and 100 proposed times. The PRD's typical range is 3–10, but Westbrook's conference sheets need more slots than that, so 100 is the upper limit (FR-002).
- **Conflicts are owner-only**: PRD §8.2 places owner calendar conflicts in the same payload that participants read. That contradicts goal G5, so conflicts are shown only to owners and co-organizers (FR-060, SC-008).
- **Visibility is enforced on the server**: PRD §8.2 treats visibility as a display mode over a shared payload. That would expose hidden names to anyone reading the data, so filtering happens before data leaves the server (FR-055).
- **Calendar check and private networks**: Required by the PRD for the Graz beta, so internal addresses are readable (FR-033). Only HTTP and HTTPS are accepted, redirects are followed, the response is limited to 10 seconds and 5 MB, and the full address is never logged. Admins can switch the check off (FR-035).
- **Email matching on save**: Saving with an email that already has a row overwrites that row's answers, as the PRD requires. To make this visible, the row's email is notified of every change (FR-026).
- **Finalize with zero Yes answers**: Auto-finalize books nothing and closes the poll (FR-053). The PRD did not cover this case.
- **Past times**: Refused when proposed or finalized (FR-010).
- **Paid event types**: The poll books without payment and the editor shows a notice (PRD non-goal).
- **Feature off**: Existing data is kept and links show an unavailable message (FR-067).
- **Booking deadline for sign-ups**: Claims close at the poll deadline in the same way as answers.
- **Cache freshness**: Owner conflict badges reflect the calendar at the time the poll view is loaded. Participant-facing data may be cached briefly (10 seconds per the PRD), but cached data is never served to a viewer with different permissions.
- **Feature flag and naming**: The rollout flag is named `meeting-polls`, on by default for new installs and upgrades to the release.

**Security risks to review before beta (not resolved here)**

- **Calendar check is an outbound fetch on behalf of anonymous visitors.** Because the response preview returns up to 300 characters, an anonymous visitor could read the start of any response the server can reach, including internal services. A security review should decide whether an allowlist, a block on link-local and cloud metadata addresses, or per-instance configuration is needed. This must be decided before the calendar check ships.
- **Answers can be overwritten by anyone who knows a participant's email** (FR-021, FR-026). Notification mitigates this; stronger verification (for example, a one-time code sent to the email) is a candidate for a later release.
- **Invitation tokens in URLs** can leak through browser history, referrers and forwarded emails. Personal links are long random values, and the poll page should not load third-party resources that would send them as referrers.

**Scope and context**

- Users of the feature are Cal.diy account holders (owners and co-organizers) and people without accounts (participants).
- Calendar integrations, email delivery, booking creation, cancellation, webhooks and the embed mechanism already exist and are reused without change in behaviour.
- Recurring polls, ranked-choice voting, automatic time-finding across participants' calendars, collective or round-robin team events, paid polls and public API version 2 endpoints are out of scope.
- Participants reach a poll only through a link or invitation; there is no public listing (FR-009).
