# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Meeting Polls — find a time with a group" (Marisol Ventura, last updated 2026-12-07, approved for build; beta 2027-04-05, GA in v6.6 on 2027-05-10). An organizer proposes times, participants answer Yes / If need be / No without an account, and the organizer books the winner. A sign-up sheet variant lets each participant claim a time. Co-organizers can help run a poll without an account.

**Terms used below**

- **Owner**: the Cal.diy user who created the poll.
- **Co-organizer**: a participant given management rights. Needs no account.
- **Manager**: the owner or a co-organizer.
- **Participant**: anyone with a row on the poll.
- **Visitor**: anyone who has opened the poll and is not yet recognised as a participant or manager.
- **Personal link**: a secret link, sent only by email, that identifies one participant on one poll.
- **Confirmed address**: an email address whose holder has opened the personal link sent to it, entered a one-time code sent to it, or is signed in to a Cal.diy account with that verified address.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a group poll and collect answers (Priority: P1)

An owner proposes several times and shares one link. Participants open it on any device, enter name and email, answer each time and save. No account is needed.

**Why this priority**: This is the core of the feature. It replaces the external poll tool that 14 of 23 interviewed self-hosters run today.

**Independent Test**: Create a poll with five times, open the link in a signed-out browser, answer, and check that the answers and totals appear to the owner.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they save a poll with a title, duration, location and proposed times, **Then** the poll exists and its link is shown for copying and as a QR code.
2. **Given** an event type owned by the user, **When** they choose "Create poll from this event type", **Then** title, description, duration, location and booking questions are prefilled.
3. **Given** a proposed time outside the owner's availability, **When** it is added, **Then** it is accepted and marked with a dashed outline.
4. **Given** an open poll and a signed-out visitor, **When** they enter name, email and answers and save, **Then** one row is created, this browser remembers them, and their personal link is emailed to them.
5. **Given** a participant in a remembered browser or arriving by personal link, **When** they choose "Edit my answers" and save, **Then** their existing row is updated.
6. **Given** a poll whose deadline has passed or that is closed or finalized, **When** a participant tries to save by any means, **Then** the save is refused and the reason shown.

---

### User Story 2 - Answers and calendars stay private (Priority: P1)

Participants receive only what the poll's visibility setting allows. The owner's calendar is never disclosed to participants.

**Why this priority**: Brightwater's candidates must not discover one another, and goals G5 and G7 are promises to users. A breach cannot be undone after release.

**Independent Test**: For each visibility setting, load the poll as a visitor, a participant, a co-organizer and the owner, and inspect everything delivered to the browser, not only what is displayed.

**Acceptance Scenarios**:

1. **Given** a Hidden poll with several participants, **When** a participant opens it, **Then** the data delivered to their browser contains only their own row and per-time totals. No other participant's name, email, answers, comment or role is present.
2. **Given** an Anonymous poll, **When** a participant opens it, **Then** other rows are delivered as "Participant 1…n" with no real name, email or other identifier.
3. **Given** a poll with "Everyone sees everything", **When** a participant opens it, **Then** other people's names, answers and comments are delivered but not their email addresses.
4. **Given** a proposed time that clashes with an event on the owner's calendar, **When** a participant or visitor opens the poll or its embed, **Then** nothing delivered reveals that a clash exists.
5. **Given** the same poll, **When** a manager opens the panel, **Then** the time carries a badge such as "Conflicts with: Dentist".
6. **Given** a manager using the panel, **When** they switch on "View as participant", **Then** the grid changes instantly without a reload.
7. **Given** a manager and a participant loading the same poll within seconds of each other, **When** both responses arrive, **Then** neither receives the version meant for the other.

---

### User Story 3 - Come back without creating a duplicate (Priority: P1)

A participant who answered on a phone returns on a laptop without their personal link, enters the same email, confirms it is theirs, and continues on the same row.

**Why this priority**: 23% of analysed polls contained a duplicate participant, the most-cited annoyance. The same flow decides who may act as an existing participant, so it must not allow impersonation.

**Independent Test**: Answer in one browser, then answer with the same email in different letter case in another. Check that one row exists and that it changes only after the code sent to that address is entered.

**Acceptance Scenarios**:

1. **Given** a row for `anna@example.com`, **When** someone saves as `Anna@Example.com` from an unrecognised browser, **Then** no second row is created, the row is not yet changed, and a one-time code is emailed to the address on the row.
2. **Given** that prompt, **When** the correct code is entered, **Then** the answers just entered are saved to the existing row without retyping and this browser is remembered.
3. **Given** that prompt, **When** the code is wrong, expired or never entered, **Then** the row is unchanged, the browser is not remembered, and nothing about the row is revealed.
4. **Given** a co-organizer's email address, **When** someone who does not control that mailbox enters it, **Then** they gain neither the co-organizer's row nor any management ability.
5. **Given** an invited person who opens the plain link, **When** they enter their invited address and confirm it, **Then** their answers go onto the row created by the invitation.
6. **Given** a signed-in user whose verified account email has a row, **When** they open the poll, **Then** they are recognised without typing an address or code.

---

### User Story 4 - Book the winning time (Priority: P1)

A manager picks a time, reviews attendees and confirms. One normal booking appears on the owner's calendar.

**Why this priority**: Without it the owner still retypes the result by hand, which is the problem being solved.

**Independent Test**: Finalize a poll and check for one accepted booking with the expected attendees, calendar event, conferencing link and emails.

**Acceptance Scenarios**:

1. **Given** an open group poll, **When** a manager chooses "Book this time", **Then** the dialog lists everyone who answered Yes or If need be for it, and people can be removed or added.
2. **Given** the dialog, **When** the manager confirms, **Then** exactly one accepted booking is created on the owner's calendar, even if the source event type normally requires confirmation or payment.
3. **Given** the group agreed on a time not proposed, **When** a manager uses "Book another time", **Then** that time is booked in the same way.
4. **Given** two managers confirming at the same moment, or a manager confirming as auto-finalize runs, **When** both are processed, **Then** only one booking exists and the other actor is told the poll is already finalized.
5. **Given** the booking could not be created, **When** the failure is reported, **Then** the poll stays open and can be tried again.
6. **Given** a finalized poll, **When** anyone with access opens it, **Then** the booked time is shown at the top and answers cannot be changed.

---

### User Story 5 - Sign-up sheet with immediate booking (Priority: P2)

An owner offers times with limited places. Each participant claims a time and immediately has a booking.

**Why this priority**: This is Westbrook's use case, where 31 double-bookings occurred last spring. It builds on the poll foundation of P1.

**Independent Test**: Have many participants claim the same single-place time simultaneously and check that exactly one succeeds and exactly one booking exists.

**Acceptance Scenarios**:

1. **Given** a time with 2 of 3 places left, **When** a participant claims it, **Then** a booking is created for them, the confirmation screen shows it, and the normal confirmation email is sent.
2. **Given** one place left, **When** 50 participants claim it at once, **Then** exactly one succeeds, the rest are told it is full, and no extra booking, calendar event or email results.
3. **Given** a limit of one time per participant, **When** the same participant claims two times at once from two devices, **Then** only one succeeds.
4. **Given** a sheet set to open at 19:00, **When** someone tries to claim at 18:59, **Then** the claim is refused and the opening time shown. At 19:00 it succeeds without anyone acting.
5. **Given** a "Parents' evening" block on the owner's calendar, **When** a participant claims a time within it, **Then** the claim succeeds.
6. **Given** a participant with a claim, **When** they unclaim it or cancel the booking from its email, **Then** the booking is cancelled and the place becomes free.

---

### User Story 6 - Invite people and restrict who can answer (Priority: P2)

A manager pastes a list of addresses. Each person receives a personal link. The poll can be limited to those people.

**Why this priority**: Needed for committees and panel interviews, though a poll is already useful with a shared link.

**Independent Test**: Invite three addresses to an invited-only poll. Answer through one personal link, then try an uninvited address.

**Acceptance Scenarios**:

1. **Given** pasted addresses or name,email lines, **When** the manager sends, **Then** each valid new address gets one row and one invitation, and invalid or already present addresses are listed back without sending.
2. **Given** an invited-only poll, **When** an uninvited address is used, **Then** the save is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
3. **Given** a Hidden or Anonymous poll, **When** a visitor enters any address, **Then** the first response is identical whether or not that address is on the poll. The outcome is shown only after the address is confirmed.

---

### User Story 7 - Co-organizers without an account (Priority: P2)

An owner makes Frau Leitner a co-organizer. She runs the poll from her personal link.

**Why this priority**: Essential for Graz, and it depends on answering and booking.

**Independent Test**: Promote a participant, open the new personal link in a signed-out browser, and finalize the poll.

**Acceptance Scenarios**:

1. **Given** a participant row, **When** a manager chooses "Make co-organizer", **Then** the row shows a badge and the person is emailed a newly issued personal link.
2. **Given** a browser that was remembered for the row before the promotion, **When** it is used afterwards, **Then** it has no management rights until the new link is opened or the address confirmed again.
3. **Given** an ordinary participant editing their own row, **When** their request also tries to change their role by any means, **Then** the role does not change.
4. **Given** a co-organizer, **When** they use the panel, **Then** they can do everything the owner can except delete the poll.
5. **Given** a co-organizer who is removed as one, **When** they next attempt a management action, **Then** it is refused even if their panel is still open.

---

### User Story 8 - Check against my calendar (Priority: P2)

A participant pastes a calendar subscription link and has their answers prefilled.

**Why this priority**: It saves effort but answering works without it. It also makes the server fetch an address supplied by an anonymous person, so it needs strict limits.

**Independent Test**: Use a public calendar link, an administrator-approved internal calendar, an unapproved internal address and a login page, and compare the results.

**Acceptance Scenarios**:

1. **Given** a valid public calendar link, including a `webcal://` link or one that redirects, **When** the participant checks it, **Then** overlapping times are prefilled No and the rest Yes, and nothing is saved until they press Save.
2. **Given** the administrator has approved `cloud.ling.uni-graz.intern`, **When** a professor pastes a link on that host, **Then** it works like a public link.
3. **Given** an internal address that is not approved, **When** it is pasted directly or reached through a redirect, **Then** no request is sent to it, and the message is the same as for an unreachable calendar.
4. **Given** a public web page that is not a calendar, **When** it is checked, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters received as plain text.
5. **Given** an approved internal host that returns something other than a calendar, **When** it is checked, **Then** the dialog explains what kind of content came back, for example "This looks like a web page, not a calendar link", without showing any of it.
6. **Given** a signed-in user, **When** they tick "Use my connected calendars", **Then** their own calendars are used and no link is needed.

---

### User Story 9 - Find a poll on the booking page (Priority: P3)

Harbourside's captain chooses to show a session poll on their booking page, where members already look.

**Why this priority**: Valuable to one partner segment. Polls are fully usable by link without it.

**Independent Test**: Create two polls from one event type, switch on "Show on my booking page" for one, and check the public page.

**Acceptance Scenarios**:

1. **Given** a newly created poll, **When** the owner's public page is viewed, **Then** nothing indicates that the poll exists.
2. **Given** an open "Anyone with the link" poll with "Show on my booking page" on, **When** the page is viewed, **Then** "Vote on a time →" appears under its event type.
3. **Given** a listed poll, **When** it is finalized, closed, passes its deadline or becomes invited-only, **Then** the link disappears.

---

### User Story 10 - Administer polls on an instance (Priority: P3)

An instance administrator controls whether polls are available, their limits and the calendar check.

**Why this priority**: Safe defaults apply without any action, except that internal calendars need approval.

**Independent Test**: Change each setting and check its effect on the poll pages.

**Acceptance Scenarios**:

1. **Given** the feature is switched off, **When** anyone uses an existing poll link, embed or management action, **Then** it is unavailable. Existing bookings are unaffected.
2. **Given** an owner at the open-poll limit, **When** they create, duplicate or reopen a poll, **Then** it is refused with an explanation.
3. **Given** the calendar check is switched off, **When** a participant opens a poll, **Then** the option is absent and direct attempts are refused.

### Edge Cases

- **Nobody can make it at auto-finalize**: if no future time has a Yes answer, nothing is booked. The poll closes and the owner is told by email.
- **Proposed time already past**: it cannot be claimed or finalized, and auto-finalize ignores it.
- **Editing times that have answers**: a manager is warned before removing or moving an answered time. Its answers are discarded. A claimed time cannot be removed or moved until its claims are cancelled.
- **Lowering sign-up limits below current claims**: existing claims stay, and no new ones are accepted until usage falls below the limit.
- **Removing a participant with claims**: the manager is told their bookings will be cancelled and must confirm.
- **Deleting a poll with bookings**: the bookings remain, and the owner is told so before confirming.
- **Booking later cancelled**: a finalized poll shows that its booking was cancelled, and a manager can reopen it.
- **Sign-up booking moved by the owner**: the original place is freed, and the booking still counts towards the participant's limit. Participants change times by unclaiming and claiming.
- **Calendar or video provider is down during a claim**: the claim and booking stand, and the external steps are retried as for any booking.
- **Claim interrupted midway**: the participant ends with either a claim and its booking, or neither. Repeating a request does not create a second booking.
- **Event type deleted**: the poll keeps its copied details and can still be booked.
- **Someone else's address entered first**: the address holder receives the personal link and can take over the row. Browsers remembered before the address was first confirmed are then forgotten.
- **Mistyped address**: a manager corrects it, and a new personal link goes to the corrected address.
- **Browser blocks remembering inside an embed**: the participant uses their personal link or a one-time code.
- **Many families behind one school network**: abuse limits must not block a launch-evening crowd sharing one network address.
- **Participant limit reached**: new people are refused with an explanation, while existing participants can still edit.

## Requirements *(mandatory)*

### Functional Requirements

**Creating and configuring**

- **FR-001**: Signed-in users MUST be able to create a poll from Bookings → Polls or from the menu of an event type they are entitled to manage.
- **FR-002**: A poll MUST have a title, duration and at least one future proposed time, and MAY have a description and location. Group polls allow up to 50 times and sign-up sheets up to 200.
- **FR-003**: The editor MUST offer a week view showing the owner's availability and allow times outside it, visibly marked.
- **FR-004**: Polls MUST support these settings and defaults: type (Group poll), visibility (Everyone sees everything), who can answer (Anyone with the link), deadline (none), auto-finalize (off, group polls only), people per time (1, range 1–50), times per participant (1, range 1–10), opening time (none), show on booking page (off).
- **FR-005**: Before a poll's opening time, participants MUST be able to see the proposed times and confirm their address, but not answer or claim. The poll MUST open at the set time without manual action.
- **FR-006**: The editor MUST show a notice when the source event type has a price, stating that poll bookings are made without payment.
- **FR-007**: Booking questions copied from an event type MUST be asked of the participant when claiming a sign-up time and of the manager when finalizing a group poll. Auto-finalize books without them. Answers are visible only to managers and the person who gave them.
- **FR-008**: Managers MUST be able to edit, close, reopen, duplicate and export a poll. Only the owner can delete it.
- **FR-009**: Duplicating MUST create a new poll for the same owner with new links and no answers. The invite list is copied only if the manager selects that option, and no invitations are sent until requested.

**Identity and access**

- **FR-010**: Participants MUST be able to answer, comment and claim without an account.
- **FR-011**: The system MUST decide every permission itself for every request, from the recognised identity and current role. Hiding a control in the page is not sufficient.
- **FR-012**: A poll MUST have at most one row per email address, ignoring letter case, including when saves arrive simultaneously.
- **FR-013**: When an unrecognised browser submits an address that already has a row, the system MUST require proof of control of that address before changing the row, disclosing anything about it, or remembering the browser as that participant.
- **FR-014**: Proof MUST be a one-time code sent to the address, usable only for that poll and browser, valid for 15 minutes and at most 5 attempts. Answers already entered MUST be kept and applied after confirmation.
- **FR-015**: In Hidden and Anonymous polls, the confirmation step MUST be required for every typed address, with the same initial response whether or not the address is on the poll.
- **FR-016**: Personal links MUST be unguessable, specific to one participant on one poll, and sent only to that participant's address. They MUST NOT appear in poll data, exports, webhooks, logs or the management panel. After a link is opened, its secret MUST be removed from the visible address and not passed to other sites.
- **FR-017**: A browser MUST be remembered for up to 180 days in a way that scripts on the page cannot read.
- **FR-018**: Managers MUST be able to send a participant a new personal link, which invalidates earlier links and remembered browsers for that row.
- **FR-019**: Signed-in users MUST be recognised by their account email only if that email is verified.
- **FR-020**: Removing a participant MUST immediately end access through their personal link and remembered browsers.
- **FR-021**: Actions that change a poll MUST be accepted only when initiated from the instance's own poll pages, so that another website cannot trigger them through a visitor's browser.

**Rows and roles**

- **FR-022**: Participants MUST be able to change the name, answers and comment on their own row only. Email and role changes in a participant's own save MUST NOT take effect.
- **FR-023**: Managers MUST be able to add rows, change the name, email, answers, comment and role on any row, and remove rows. Changing an email MUST invalidate earlier access to the row and send a new personal link to the new address.
- **FR-024**: Only managers can grant or remove the co-organizer role. Granting it MUST issue a new personal link by email and invalidate earlier links and remembered browsers for that row. Removal MUST take effect on the next request.
- **FR-025**: Every participant, time, event type or attendee named in a request MUST belong to the poll or its owner as applicable. Otherwise the request MUST be refused.
- **FR-026**: Participants cannot change answers, comments or claims after the deadline. Managers can still correct rows until the poll is finalized or closed.

**Visibility and privacy**

- **FR-027**: Visibility MUST be applied before data leaves the server. Data a viewer may not see MUST NOT be delivered to the page, the embed or any other public surface, even if it would not be displayed.
- **FR-028**: Visitors and participants MUST receive only what this table allows:

  | Data | Everyone sees everything | Hidden | Anonymous |
  |---|---|---|---|
  | Own row | Yes | Yes | Yes |
  | Others' names | Yes | No | "Participant n" |
  | Others' answers | Yes | Totals only | Yes, under "Participant n" |
  | Others' comments | Yes | No | Yes, under "Participant n" |
  | Others' email, role, account | No | No | No |
  | Owner's calendar conflicts | No | No | No |
  | Poll activity | No | No | No |

- **FR-029**: Managers MUST see all rows with names and emails in every visibility mode. The poll page MUST tell participants in Hidden and Anonymous polls that organizers can see who answered.
- **FR-030**: Calendar conflicts (title, start, end, calendar name) MUST be delivered only to managers and reflect the owner's connected calendars at most 10 seconds earlier. Events marked private in the calendar MUST appear only as "Busy".
- **FR-031**: Any temporary storage of poll data for speed MUST NOT mix versions intended for different viewers. Saves, role changes and visibility changes MUST take effect on the next load.
- **FR-032**: "View as participant" MUST show managers what a participant would receive and switch without reloading.
- **FR-033**: Names, comments, descriptions, invitation messages and fetched previews MUST be treated as untrusted plain text on pages and in emails. Exported files MUST NOT let such text run as spreadsheet formulas.

**Discovery**

- **FR-034**: Polls MUST be unlisted by default. No page, search or public interface may list them, and poll pages MUST ask search engines not to index them.
- **FR-035**: "Show on my booking page" MUST be an explicit per-poll choice, available only for "Anyone with the link" polls created from an event type.
- **FR-036**: The booking page MUST show "Vote on a time →" under a visible event type, pointing to its most recent poll that is open to answers and has this choice switched on.

**Inviting and emails**

- **FR-037**: Managers MUST be able to paste addresses one per line or as name,email, with an optional message. Each new address gets a row and an invitation with its personal link.
- **FR-038**: Invited-only polls MUST accept answers, comments and claims only from rows on the invite list, and refuse others with the wording in User Story 6.
- **FR-039**: The system MUST send: invitation, personal link, co-organizer notice, one-time code, poll finalized and an owner deadline reminder 24 hours beforehand. Booking confirmations and cancellations use the existing booking emails.
- **FR-040**: The "poll finalized" email MUST go to participants who are not attendees of the booking, with the booked time and a calendar file. It MUST NOT include the meeting link or attendee list. Attendees receive the normal booking confirmation instead.

**Finalizing**

- **FR-041**: Managers MUST be able to finalize an open or closed group poll at a proposed time or any other future time, adjusting the attendee list first.
- **FR-042**: Finalizing MUST use the normal booking process with the owner as host, skipping the availability check, confirmation and payment, so that calendar, conferencing, emails and webhooks behave as usual.
- **FR-043**: A poll MUST have at most one active finalize booking, regardless of simultaneous or repeated requests. If booking fails, the poll MUST remain unfinalized.
- **FR-044**: Auto-finalize MUST, at the deadline, book the future time with the most Yes answers, earliest first on a tie, with everyone who answered Yes or If need be.
- **FR-045**: For Hidden and Anonymous polls, the resulting booking MUST by default hide attendees from one another in emails, calendar invitations and booking pages. A manager may choose to show them. If the owner's calendar cannot hide the guest list, the system MUST NOT put other participants on a shared invitation unless a manager has agreed to it.
- **FR-046**: The meeting link and booking details MUST be shown on the poll page only to managers and attendees. Others see only the booked time.

**Sign-up sheets**

- **FR-047**: Each time MUST show its free places and appear as Full when none remain. Displayed counts may lag briefly, but the claim itself MUST use the current state.
- **FR-048**: The people-per-time and times-per-participant limits MUST never be exceeded, regardless of simultaneous claims, repeated requests or multiple devices.
- **FR-049**: A successful claim MUST create a booking for that participant on the owner's calendar, without the owner's availability check, before success is reported. The confirmation screen MUST show it.
- **FR-050**: Calendar events, conferencing links and emails for a claim MAY complete after success is reported, normally within one minute, and MUST be retried on failure.
- **FR-051**: Participants MUST be able to unclaim only their own claims. Managers can unclaim any.
- **FR-052**: Cancelling a sign-up booking by any existing route MUST free its place and update the sheet.
- **FR-053**: The instance's existing rules for blocked or verification-required booker emails MUST apply to claims.

**Calendar check**

- **FR-054**: Participants and visitors able to answer an open poll MUST be able to check a pasted calendar link against its times. Google, iCloud, Outlook, Nextcloud, Fastmail and Proton links and `webcal://` links MUST be supported, the latter fetched over HTTPS.
- **FR-055**: The check MUST return only busy or free per proposed time, never event details. Cancelled events and events marked free do not count as busy. Recurring and all-day events MUST be handled.
- **FR-056**: The system MUST by default refuse to contact any address that is not on the public internet, including the server itself and private networks. This applies to the address actually connected to, so a name that resolves or later changes to an internal address is also refused.
- **FR-057**: Administrators MUST be able to approve specific internal calendar hosts by exact name and, where needed, port. The list is empty by default. Cloud metadata and link-local addresses MUST remain refused even if approved.
- **FR-058**: Redirects MUST be followed up to 5 times, with FR-056 and FR-057 applied to every step.
- **FR-059**: Refused, unreachable and timed-out addresses MUST produce one common message, which mentions that internal calendars need an administrator's approval.
- **FR-060**: When content is received but is not a calendar, the first 300 characters MUST be shown only if every address contacted was on the public internet. For approved internal hosts, only a general description of the content type may be shown.
- **FR-061**: A check MUST stop after 10 seconds or 5 MB in total, including redirects.
- **FR-062**: The link MUST be used only for that check and never stored or logged beyond its host name.
- **FR-063**: Signed-in users MUST be able to use their own connected calendars instead of a link.

**Embed and time zones**

- **FR-064**: A poll MUST be embeddable through the existing embed method with the same visibility rules. The embed offers participant functions only. Management opens on the full poll page.
- **FR-065**: Times MUST be shown in the viewer's browser time zone, with the zone named and a switcher.

**Administration, limits and records**

- **FR-066**: Administrators MUST be able to switch the feature on or off (on by default for new and upgraded instances) and set maximum open polls per user (50), maximum participants per poll (500), the calendar check (on) and approved internal calendar hosts (none).
- **FR-067**: Switching the feature off MUST disable all poll pages, embeds, actions, booking page links and auto-finalize without affecting existing bookings.
- **FR-068**: The system MUST limit the rate of code requests, code attempts, saves, comments, claims, invitations and calendar checks. Limits MUST apply per poll, participant, target address or browser as well as per network, so that FR-070's launch load from one shared network is not blocked.
- **FR-069**: Booking history MUST record who actually acted: the owner as a user, a co-organizer or participant as a guest identified by name and email, and auto-finalize as the system. It MUST include the poll reference and keep the owner as host.
- **FR-070**: Sign-up claims MUST meet SC-004 at a load of 400 families within two minutes across an instance's sheets, including page loads.
- **FR-071**: Managers MUST see a poll activity list with actor, affected row and time for: rows created, removed or changed, comments, invitations, role changes, setting and time changes, claims, unclaims, finalizing, closing and reopening.
- **FR-072**: The owner's existing booking webhooks MUST fire for poll bookings and include the poll reference. No new webhook types are added.
- **FR-073**: Operational logs MUST cover create, finalize, claim and calendar check (host, status, duration, size) and MUST NOT contain personal links, one-time codes, full calendar links or fetched content.
- **FR-074**: The system MUST provide the product measures needed for SC-001 to SC-011, plus polls created per week, share created from an event type, time from creation to finalizing and share of participants using the calendar check.
- **FR-075**: Finalized polls MUST link to their booking from the owner's Bookings area.
- **FR-076**: All interface text and emails MUST be translatable, including the "If need be" label.

### Key Entities

- **Poll**: a request to agree on or hand out times. Has one owner, an optional source event type, title, description, duration, location, type, visibility, access, sign-up limits, opening time, deadline, auto-finalize, booking page choice and status (open, closed, finalized). A finalized group poll refers to one booking.
- **Proposed time**: a start and end offered by a poll.
- **Participant**: one person on one poll. Has a name, an email unique within the poll, a role (participant or co-organizer), invited and confirmed states, an optional account, one optional comment and one current personal link.
- **Answer**: a participant's Yes, If need be or No for one proposed time.
- **Claim**: a participant's hold on one place at a sign-up time, tied to exactly one booking.
- **Poll activity entry**: who did what to which part of the poll, and when.
- **Instance poll settings**: limits, calendar check switch and approved internal calendar hosts.
- **Booking** (existing): the normal Cal.diy booking created by finalizing or claiming.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Organizers can create a poll with 3–10 times and have a link to share in under one minute (median).
- **SC-002**: Fewer than 2% of polls contain a duplicate participant, against a 23% baseline.
- **SC-003**: With 400 families claiming within two minutes, no time exceeds its places, no participant exceeds their limit, and every successful claim has exactly one booking.
- **SC-004**: Under that load, 95% of participants learn whether their claim succeeded in under 300 milliseconds, measured at the instance.
- **SC-005**: Across all visibility settings and viewer types, inspection of delivered data finds no item the viewer is not permitted to receive.
- **SC-006**: No test actor without access to a participant's mailbox, personal link, remembered browser or account can act as that participant or gain management rights.
- **SC-007**: No calendar check in security testing reaches an unapproved internal address or returns content from an internal one, while Graz's approved internal calendar works.
- **SC-008**: At least 90% of participants who start answering complete it on the first attempt without help.
- **SC-009**: Finalizing requires no retyping of poll details and produces one complete booking in 100% of successful cases.
- **SC-010**: At least 95% of calendar checks with a valid supported link return prefilled answers within 10 seconds.
- **SC-011**: All four design partners complete their primary use case during beta without a separate poll tool or spreadsheet.

## Assumptions

### Decisions that differ from the PRD

Where the PRD's design conflicts with its own goals, this specification follows the goals. **Marisol Ventura (PM) and Kwame Asante (Eng lead) should confirm these before planning is finalised.**

| PRD | Decision here | Reason |
|---|---|---|
| §6.3.4, §8.3: entering a known email takes over that row at once | A one-time emailed code comes first (FR-013 to FR-015) | Knowing someone's address would be enough to impersonate them. Using a co-organizer's address would give control of the poll and bookings on the owner's calendar. Duplicates are still prevented. |
| §8.2: one payload for everyone, with visibility as a display mode | Each viewer receives only permitted data (FR-027 to FR-031) | Otherwise any participant could read hidden answers, emails and the owner's calendar events, contrary to G5 and G7. Managers already hold the full data, so the instant preview still works. |
| §8.4: participants and managers save the same row shape, including role and email | Participants can change only name, answers and comment (FR-022) | Participants could otherwise make themselves co-organizers. |
| §9.1: any calendar on the instance's network can be fetched | Internal hosts need administrator approval (FR-056 to FR-059) | Anonymous visitors could otherwise use the server to probe internal systems. Graz needs one approved entry. |
| §6.4.4, §9.1: always show the first 300 characters | Shown for public addresses only (FR-060) | It would let anonymous visitors read internal pages. The login-page hint is kept in another form. |
| §6.8: every open poll from an event type appears on the public page | Explicit choice, off by default, never for invited-only polls (FR-034 to FR-036) | It contradicts G6 and would expose Brightwater's interview polls. Harbourside switches it on per poll. |
| §8.6: check limits, then create the booking | Limits must hold under simultaneous claims (FR-048) | Checking first and saving later allows the double-bookings Westbrook wants to eliminate. |
| §8.6, §6.7.6: the whole booking completes inline in under 300 ms | The place and booking are secured inline, while external calendar, video and email steps may follow (FR-049, FR-050) | External providers cannot reliably respond in that time. |
| §11: the owner is recorded as actor for all poll bookings | The person who acted is recorded (FR-069) | Otherwise history would credit the owner with other people's actions. |
| No setting for a start time | An opening time is added (FR-004, FR-005) | §2 and Appendix A require sheets that go live at 19:00. |

### Answers to the PRD's open questions

1. Auto-finalize does not apply to sign-up sheets, which only close at the deadline.
2. The "If need be" label is not configurable per poll. German wording is handled by translation.
3. No "organisation" field in v1. The export contains name, email, role, answers or claims, comment and booking question answers.
4. Duplicating can copy the invite list, but does not by default.
5. Organizers cannot pin a time zone in v1.

### Other assumptions

- Co-organizers see conflict details, including event titles, as the PRD's panel design states. The "Make co-organizer" dialog tells the manager this.
- The PRD does not say whether attendees of a booking from a Hidden or Anonymous poll may see each other. They are hidden from one another by default (FR-045), because a shared invitation would undo the poll's visibility setting.
- The embed excludes management (FR-064), so that a site embedding a poll cannot trick a manager into booking or changing roles.
- Co-organizers can appoint and remove other co-organizers. Polls duplicated by a co-organizer belong to the owner and count towards the owner's limit.
- A new address in an "Everyone sees everything" poll can answer or claim before it is confirmed, as with ordinary Cal.diy bookings. In such polls, the code prompt can reveal that an address has a row. This is accepted because names are already visible, and guessing is rate limited.
- Each participant has one editable comment per poll.
- The 3–10 times in G1 describe the typical group poll, not a limit. Sign-up sheets commonly need more.
- Bookings from paid event types are free through polls, as the PRD states.
- Poll data is kept until the owner deletes the poll or their account.
- Existing booking, cancellation, calendar, conferencing, email, embed, webhook, booking history and feature switch capabilities are reused.
- The project constitution is still an unfilled template, so it adds no constraints. The repository's engineering rules apply.

### Out of scope

- Recurring polls, ranked-choice voting and automatic time finding across participants' calendars.
- Collective or round-robin team events.
- Poll endpoints in the versioned public API (API v2).
- Payment through polls.
- Changes to who may use the existing ICS Feed calendar app or which addresses it accepts. It currently fetches user-supplied addresses without network restrictions, so the poll check cannot rely on it for FR-056 to FR-061. That gap deserves separate follow-up.

### Agreed names and dates for planning

- Poll address `/poll/<poll identifier>`, embed element `<cal-poll>`, feature switch `meeting-polls`, and webhook field `metadata.pollUid` are fixed by the PRD.
- Links readable by the ICS Feed app should be readable by the calendar check, subject to the network rules above.
- Milestones: answering 2027-01-29, finalizing and co-organizers 2027-02-19, sign-up sheets, calendar check and embed 2027-03-12, load test 2027-03-26, beta 2027-04-05, GA 2027-05-10.
