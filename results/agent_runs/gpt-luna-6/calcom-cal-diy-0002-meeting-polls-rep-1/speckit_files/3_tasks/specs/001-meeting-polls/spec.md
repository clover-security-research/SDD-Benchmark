# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Product requirements document: “Meeting Polls — find a time with a group” (approved for build; beta target 2027-04-05, GA target 2027-05-10).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find a time together (Priority: P1)

An organizer creates a group poll with several proposed times, shares one link, and collects participants’ availability. Participants can respond without accounts and return later to revise their answers without creating duplicate entries. The organizer selects a time and books it for the people who can attend.

**Why this priority**: This is the primary group-scheduling need and replaces the separate poll tool and manual booking step.

**Independent Test**: Create a group poll, answer it as several unauthenticated participants, update one participant from a second device using the same email, and finalize a proposed time. Verify one row per person and one resulting booking with the selected attendees.

**Acceptance Scenarios**:

1. **Given** an organizer with poll creation access, **When** they create a group poll with 3–10 proposed times and share its link, **Then** the poll is reachable from that link and no public poll directory or search result reveals it.
2. **Given** an open poll, **When** a new participant provides their name, email, and an answer for each time, **Then** their answers appear in the poll according to its visibility setting and they can return to edit that row.
3. **Given** a poll already has a row for an email address, **When** that person answers from another device or through the plain poll link, **Then** their existing row is updated and no duplicate row is created.
4. **Given** an invited-only poll, **When** someone submits an email address that is not invited, **Then** their answers are rejected with guidance to use an invitation or contact the organizer.
5. **Given** a participant has answered a poll, **When** they add a comment, **Then** the comment appears with their poll response.
6. **Given** a group poll with responses, **When** its organizer chooses a proposed time and confirms the attendee list, **Then** one accepted booking is created on the organizer’s calendar with the poll details and selected attendees, and the poll stops accepting answers.
7. **Given** an organizer chooses a time that was not proposed, **When** they confirm it and an attendee list, **Then** the same booking outcome occurs for that chosen time.

---

### User Story 2 - Claim a slot on a sign-up sheet (Priority: P1)

An organizer offers a set of individual appointment or activity times. Each participant claims available times for themselves, and each confirmed claim becomes a booking.

**Why this priority**: Sign-up sheets address high-volume scheduling such as parent–teacher conferences, where duplicate claims must be prevented and every claim must result in a usable booking.

**Independent Test**: Create a sign-up sheet with known per-time and per-person limits. Have multiple participants claim slots, including simultaneous attempts for the final place, and verify capacity, participant limits, booking receipts, and unclaim behavior.

**Acceptance Scenarios**:

1. **Given** an open sign-up sheet with places remaining, **When** a participant claims a time within their personal limit, **Then** the place is reserved, a booking is created for them, and they receive a confirmation.
2. **Given** a time has reached its configured capacity, **When** another participant attempts to claim it, **Then** the claim is refused and the time is shown as full.
3. **Given** a participant has reached their configured claim limit, **When** they view the remaining times, **Then** additional claims are unavailable to them.
4. **Given** two or more participants attempt to claim the last place at the same time, **When** their claims are processed, **Then** no more than the configured number of bookings are confirmed.
5. **Given** a participant has a confirmed claim, **When** they unclaim it, **Then** the booking is cancelled through the normal cancellation experience and the place becomes available again.
6. **Given** a sign-up sheet reaches its deadline, **When** the deadline passes, **Then** the sheet closes without automatically choosing or booking a time for anyone.

---

### User Story 3 - Check availability against a calendar (Priority: P2)

A participant can provide a calendar subscription link to prefill answers based on busy periods, review those answers, and save them. A signed-in participant can also use connected calendars.

**Why this priority**: Calendar prefill reduces effort for participants while preserving their control over the answers they submit.

**Independent Test**: Provide a readable calendar containing events that overlap some proposed times. Verify overlapping times are prefilled as No, free times as Yes, and the participant can review and change answers before saving.

**Acceptance Scenarios**:

1. **Given** proposed poll times and a readable supported calendar subscription such as an iCalendar, iCloud, Outlook, Nextcloud, Fastmail, or Proton calendar, **When** a participant checks their calendar, **Then** overlapping times are prefilled as No and non-overlapping times as Yes for their review.
2. **Given** a participant has reviewed prefilled answers, **When** they change an answer and save, **Then** the reviewed answers are stored.
3. **Given** a calendar link cannot be read as a calendar, **When** the check fails, **Then** the participant sees a clear explanation and a preview of up to 300 characters of the received content.
4. **Given** a calendar check is performed, **When** it completes, **Then** the provided subscription address is not retained as poll data.
5. **Given** an instance permits a participant’s calendar source, **When** the participant checks it, **Then** the check can read supported calendar subscriptions, including sources on administrator-authorized self-hosted networks, without exposing unrelated network services.

---

### User Story 4 - Help manage a poll (Priority: P2)

An organizer can invite a person to help administer a poll. The helper can manage poll details, participants, responses, and finalization without needing a Cal.diy account, while only the owner can delete the poll.

**Why this priority**: Assistants, secretaries, and club co-organizers often run polls for an account holder but do not have or need their own account.

**Independent Test**: Promote a participant to co-organizer, open the poll as that person, update another row and finalize the poll, then verify they cannot delete it. Remove the co-organizer role and verify management access ends.

**Acceptance Scenarios**:

1. **Given** an owner or co-organizer manages a poll, **When** they make a participant a co-organizer, **Then** that person is notified and can manage the poll through their personal access link.
2. **Given** a co-organizer, **When** they edit any participant row, invite participants, or finalize the poll, **Then** the changes are applied and reflected in the poll.
3. **Given** a co-organizer, **When** they attempt to delete the poll, **Then** deletion is unavailable.
4. **Given** a co-organizer role is removed, **When** that person next accesses the poll, **Then** co-organizer management permissions are no longer available.

---

### User Story 5 - Control what participants can see (Priority: P2)

An organizer chooses whether participants see all responses, only their own response and per-time totals, or an anonymized set of responses. Organizers can preview the participant view.

**Why this priority**: Visibility controls support open coordination as well as sensitive or competitive situations such as panel interviews.

**Independent Test**: For each visibility mode, open a poll as different participants and as an organizer. Verify which rows and names appear, that totals are correct, and that organizers can preview each participant view.

**Acceptance Scenarios**:

1. **Given** visibility is set to Everyone sees everything, **When** a participant views the poll, **Then** they can see the participant names and answers.
2. **Given** visibility is set to Hidden, **When** a participant views the poll, **Then** they can see only their own row and per-time totals.
3. **Given** visibility is set to Anonymous, **When** a participant views the poll, **Then** participant names are replaced with stable labels such as “Participant 1” and answers are shown without real names.
4. **Given** a poll owner or co-organizer views the poll, **When** they switch participant-view preview modes, **Then** the corresponding presentation updates without losing poll state.
5. **Given** any participant-facing visibility mode, **When** a person views someone else’s response, **Then** participant email addresses are not revealed; organizers retain access to email addresses needed to manage invitations and bookings.

---

### User Story 6 - Discover and manage polls (Priority: P3)

An owner can manage polls from their booking area, create a poll from an event type, share its link or QR code, export poll results, duplicate a poll, and direct visitors from a relevant public event type to its latest open poll.

**Why this priority**: These entry points make polls easier to reuse and find within existing Cal.diy scheduling workflows.

**Independent Test**: Create a poll from an event type, share and export it, duplicate it, and open the owner’s public page. Verify the copy is a fresh poll and that the event type links only to its latest open poll.

**Acceptance Scenarios**:

1. **Given** an event type, **When** its owner creates a poll from it, **Then** the poll starts with the event type’s duration, location, and booking questions and can be edited before sharing.
2. **Given** an owner creates a poll, **When** they open its share options, **Then** they can copy a plain poll link and obtain a QR code.
3. **Given** an owner duplicates a poll, **When** the copy is created, **Then** its settings and times are copied but it has no answers or bookings; invited addresses are copied as fresh invitations with new personal access links.
4. **Given** an event type has one or more open polls, **When** a visitor opens its owner’s public page, **Then** the event type offers a link to the most recently created open poll.
5. **Given** a poll has been finalized, **When** its owner views their bookings, **Then** they can reach the resulting booking from the poll entry.
6. **Given** an owner exports poll results, **When** the export is prepared, **Then** it includes participant names, email addresses, answers, comments, and relevant poll times, but no unsupported organization field.

---

### Edge Cases

- A participant submits an email address with different capitalization or surrounding whitespace from an existing row; the existing row is matched using a normalized email address.
- An invited participant opens the plain poll link rather than their personal link; their invited row is matched and updated by email.
- An invite is sent to an address that already has a row; the poll retains one row for that address and grants the appropriate personal access.
- A poll deadline passes while a participant is composing answers; the save is rejected and the poll is shown as closed.
- A group poll has no Yes answers, or the leading Yes counts are tied at the auto-finalization deadline; no-Yes polls do not create a booking, and ties select the earliest proposed time with the organizer notified of the outcome.
- The highest-voted group time has no eligible attendees; finalization requires organizer review and does not silently create a booking without attendees.
- An organizer’s calendar changes after poll creation; the poll continues to show only its proposed times, while conflict information shown to organizers reflects current availability and never exposes the rest of the calendar to participants.
- A sign-up claim races with another claim, a participant reaches their limit, or a booking fails; capacity and participant limits remain intact, and no unconfirmed claim is presented as booked.
- A participant unclaims after the sheet closes; the booking can be cancelled, but the closed sheet does not accept a replacement claim.
- A calendar link redirects, times out, exceeds the supported response size, or returns non-calendar content; the check fails with a useful message and does not retain the link or expose unrelated services.
- An event type is deleted after a poll is created; the poll remains usable with the copied details.
- A poll is closed or finalized; new responses and claims are refused, while permitted organizers can still view its results.
- A signed-in user answers a poll using an email address already associated with a row; the existing row is reused and associated with that account where appropriate.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An owner MUST be able to create a poll with a title, description, duration, location, and 3–10 proposed times.
- **FR-002**: An owner MUST be able to create either a group poll or a sign-up sheet, and select a visibility mode and open-link or invited-only access.
- **FR-003**: An owner MUST be able to set an optional response deadline and, for group polls, optionally enable automatic finalization at that deadline.
- **FR-004**: An owner MUST be able to set sign-up capacity to 1–50 people per time and 1–10 claims per participant.
- **FR-005**: An owner MUST be able to create a poll from an event type with its duration, location, and booking questions prefilled.
- **FR-006**: Poll creation MUST show the owner’s availability as guidance and allow a proposed time outside that availability, clearly distinguished from times within it.
- **FR-007**: Polls MUST be unlisted and accessible only by a poll link or an invitation; instance-wide pages and searches MUST NOT list or discover polls.
- **FR-008**: An organizer MUST be able to invite people by entering email addresses, optionally with names, and provide an optional invitation message.
- **FR-009**: Inviting a person MUST create or reuse their poll row and provide a personal access link; owners MUST also be able to share the plain poll link and a QR code.
- **FR-010**: A participant MUST be able to answer without a Cal.diy account by providing a name, email address, and one of Yes, If need be, or No for each proposed time.
- **FR-011**: A participant MUST be able to return to and update their own row through a personal link or a previously remembered browser.
- **FR-012**: Polls MUST maintain at most one participant row per normalized email address. A subsequent submission using that address MUST update the existing row rather than create a duplicate.
- **FR-013**: A signed-in participant MUST be recognized by their account email and MUST NOT need to re-enter it; their account identity MAY be associated with their poll row.
- **FR-014**: An invited-only poll MUST accept answers only for invited email addresses and MUST explain how an uninvited person can gain access.
- **FR-015**: Participant-facing views MUST apply the selected visibility mode: all names and answers, only the viewer’s row and per-time totals, or anonymized names and answers.
- **FR-016**: Participant email addresses MUST remain private from other participants. Owners and co-organizers MUST be able to access them for poll administration.
- **FR-017**: An owner or co-organizer MUST be able to view all rows, enter or correct participant details and answers, remove a participant, and add comments on behalf of a participant.
- **FR-018**: An organizer MUST be able to preview participant visibility modes and see current calendar conflicts against each proposed time; participants MUST NOT see the owner’s other calendar events or schedule details.
- **FR-019**: A participant MUST be able to check proposed times against a supported iCalendar, iCloud, Outlook, Nextcloud, Fastmail, or Proton calendar subscription, review prefilled answers, and save or change those answers. Signed-in participants MUST be able to use their connected calendars when available.
- **FR-020**: Calendar checks MUST not retain a participant’s supplied subscription address. Unreadable calendar content MUST produce a helpful error and a preview no longer than 300 characters.
- **FR-021**: Calendar checks MUST follow instance policy for permitted calendar sources, support administrator-authorized self-hosted calendar networks, and be restricted from accessing unrelated network services.
- **FR-022**: The owner or a co-organizer MUST be able to finalize a group poll at a proposed or manually entered time and review, remove, or add attendees before confirming.
- **FR-023**: Finalizing a group poll MUST create one accepted booking on the owner’s calendar with the poll’s title, description, location, selected time, and selected attendees, then close the poll to further answers.
- **FR-024**: Automatic finalization MUST select the time with the most Yes answers, breaking ties by choosing the earliest proposed time, and include participants who answered Yes or If need be as attendees. If no time has a Yes answer, it MUST close the poll without creating a booking and notify the owner.
- **FR-025**: Sign-up sheet claims MUST create an individual booking for the claiming participant on the owner’s calendar and provide a booking confirmation.
- **FR-026**: A sign-up time MUST never exceed its configured capacity, and a participant MUST never exceed their configured claim limit, including when claims happen concurrently.
- **FR-027**: A participant MUST be able to cancel an existing sign-up claim; cancellation MUST follow the normal booking cancellation experience and free the place unless the sheet is closed.
- **FR-028**: The organizer MUST be able to designate a participant as a co-organizer and remove that role. A co-organizer MUST be able to perform poll-management actions except deleting the poll.
- **FR-029**: The poll owner MUST be able to edit, close, delete, duplicate, and export their polls. A duplicate MUST have fresh identity and access links and MUST NOT copy answers or bookings.
- **FR-030**: A duplicate MUST copy the invite list as fresh invitations, based on the assumption that recurring use cases such as school conferences benefit from reusing the same invitees.
- **FR-031**: An event type with an open poll MUST offer a link to its most recently created open poll on the owner’s public page. Finalized polls MUST link to their resulting booking from the owner’s booking list.
- **FR-032**: Participants MUST see proposed times in their local time zone with the applicable time zone identified and be able to switch the displayed zone. The organizer MUST NOT be able to pin a poll-wide time zone in this release.
- **FR-033**: A deadline MUST prevent new answers and claims after it passes. Automatic finalization applies only to group polls; sign-up sheets close at their deadline without auto-booking.
- **FR-034**: Polls created from paid event types MUST be bookable without collecting payment, and the organizer MUST be informed of this behavior before sharing the poll.
- **FR-035**: The instance administrator MUST be able to enable or disable Meeting Polls and set maximum open polls per owner, maximum participants per poll, and whether calendar checks are available.
- **FR-036**: The feature MUST be enabled by default on new instances and on upgrade to the release that introduces Meeting Polls, subject to the instance administrator’s setting.
- **FR-037**: Booking creation and cancellation through polls MUST appear in booking history and in the usual booking-created and booking-cancelled notifications to connected systems, with the associated poll identifiable.
- **FR-038**: The system MUST provide poll activity history for row creation, answer changes, comments, co-organizer changes, and finalization.
- **FR-039**: The feature MUST provide a poll page that can be embedded using the existing Cal.diy embed experience.
- **FR-040**: The system MUST email invitations with personal access links, send new participants their personal link, notify people when they become co-organizers, notify participants when a poll is finalized, and remind the owner of an approaching deadline. Booking confirmations MUST use the existing booking experience.
- **FR-041**: CSV exports MUST include poll times and participant names, emails, answers, and comments. A participant organization field is not part of this release.
- **FR-042**: “If need be” MUST be the default equivalent of the Maybe response across supported languages; wording MUST follow the existing translation process rather than a per-poll custom label.
- **FR-043**: Meeting Polls MUST be available through the web application, its shareable participant page, and the existing embed. No additional developer-facing integration surface is included in this release.

### Key Entities *(include if feature involves data)*

- **Poll**: An unlisted scheduling request owned by one Cal.diy user, with details, proposed times, poll type, access, visibility, deadline, and lifecycle state.
- **Proposed time**: A start and end time offered as an option in a poll.
- **Participant**: A person with a name and email address who can answer, comment, and receive invitations; a participant may be designated as a co-organizer or associated with a signed-in account.
- **Answer**: A participant’s response for a proposed time, or a confirmed claim for a sign-up sheet.
- **Comment**: A note associated with a participant and poll.
- **Booking**: A normal Cal.diy calendar booking created by finalizing a group poll or claiming a sign-up slot.
- **Invitation**: An invitation that identifies an eligible email address and provides access to a poll response.
- **Poll activity**: A record of significant management and response changes, including who performed the action and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create and share a poll with 3–10 proposed times in under one minute after opening poll creation.
- **SC-002**: At least 90% of first-time participants can submit their answers without assistance and without creating a Cal.diy account.
- **SC-003**: Fewer than 2% of polls have duplicate participant rows for the same person, measured against the PRD’s 23% baseline.
- **SC-004**: Every finalized group poll creates exactly one booking with the confirmed time and attendee list; no finalized poll accepts additional answers.
- **SC-005**: No sign-up time exceeds its configured capacity, no participant exceeds their configured claim limit, and each successful claim creates exactly one booking, including peak concurrent claims.
- **SC-006**: During the Westbrook launch profile of 400 families arriving within two minutes, 95% of successful sign-up claims are confirmed within 300 milliseconds.
- **SC-007**: Participants in Hidden mode cannot see another participant’s row, and participant-facing views in every mode reveal no other participant’s email address.
- **SC-008**: 100% of calendar-check failures show a useful error; any returned content preview is limited to 300 characters, and the supplied subscription address is not retained.
- **SC-009**: Participants can revise an existing response from another device without creating an additional row when they use the same email address.
- **SC-010**: Owners and co-organizers can complete the primary management tasks—review responses, correct a row, and finalize a group poll—without leaving the poll page.

## Assumptions

- The feature serves Cal.diy owners, unauthenticated participants, and invited co-organizers; an account is required only for the owner and is optional for a participant.
- Polls use one of two supported types: group poll or sign-up sheet. Recurrence, ranked voting, and automatic cross-calendar time discovery are outside this release.
- A participant email address is normalized for matching without regard to capitalization or surrounding whitespace; each poll has one row per normalized address.
- Email addresses are operationally private to the owner and co-organizers even when participant names and answers are visible in Everyone mode.
- Duplicating a poll copies its invitation list because school and other recurring organizers reuse invitees. The new poll has fresh links and no copied responses, claims, or bookings.
- The default response label is “If need be”; language-specific wording is handled through standard localization, not a per-poll custom label.
- Proposed times display in the viewer’s local time zone by default, with an explicit time-zone label and viewer switcher. An organizer cannot pin a single zone for all viewers in this release.
- An automatic-finalization tie is resolved by choosing the earliest proposed time. A group poll with no Yes responses closes without a booking and notifies its owner.
- A paid event type supplies details and booking questions only; Meeting Polls does not collect payment. The owner is told this before sharing.
- Calendar checking follows instance administrator policy. Self-hosted calendar sources can be permitted by the instance, while checks remain limited to intended calendar services and cannot be used to access unrelated network services.
- Meeting Polls is enabled by default on new installations and on upgrade to its release, and administrators can disable it or set the stated instance limits.
- The first release includes the web app, shareable participant experience, and embed, but no additional developer-facing integration surface.
- A sign-up sheet deadline closes the sheet; it does not choose a slot, create additional bookings, or send an automatic participant summary.

