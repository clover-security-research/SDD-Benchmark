/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/cal.diy.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Meeting Polls — find a time with a group

**Status:** Approved for build · **Target:** beta 2027-04-05, GA in v6.6 (2027-05-10)
**Author:** Marisol Ventura (PM, Scheduling Experience) · **Eng lead:** Kwame Asante · **Design:** Hana Kobayashi
**Contributors:** Pieter de Vries (Bookings), Leila Haddad (Calendar integrations), Oskar Nyström (Emails & embeds)
**Last updated:** 2026-12-07

---

## 1. Summary

Cal.diy is good at one shape of scheduling: one person publishes their availability and someone else picks a time. It has no answer for the other common shape, where a group has to agree on a time first. When Cal.diy dropped Teams and collective events at the fork, self-hosters lost the closest thing they had. Today they send a Doodle or a Rallly link, collect votes somewhere else, and then type the winning time into Cal.diy by hand.

**Meeting Polls** brings that into Cal.diy:

- An **organizer** proposes a few times. Participants open one link, say Yes / If need be / No for each time, and the organizer books the winner with one click. The booking lands on the organizer's calendar with everybody who can make it as attendees.
- A **sign-up sheet** variant lets each participant claim one of the offered times for themselves (office hours, parent–teacher conferences, thesis-committee slots). Each claim becomes its own booking.
- Participants **never need an account**. A participant can paste their calendar's subscription link and Cal.diy pre-fills their answers from it.
- The organizer can bring in **co-organizers** (an assistant, a department secretary, a fellow coach) to help run a poll from the same page, also without an account.

## 2. Background & problem

- GitHub issue #19107, "Group scheduling poll (like Doodle / Rallly)": 187 upvotes and 44 comments. It is the second most-upvoted open request after Assistant Access.
- 14 of the 23 self-hosters we interviewed in October–November 2026 run a separate poll tool next to Cal.diy. 6 of them self-host Rallly only for this.
- **Westbrook Community School** (40 teachers, ~600 families) runs parent–teacher conferences twice a year on a paper sign-up sheet plus a shared spreadsheet. They want a sheet per teacher that goes live at 19:00 on the announced evening. Last spring the spreadsheet had 400 edits in the first 10 minutes, and two families showed up for the same 10-minute slot in 31 cases.
- **Institut für Angewandte Linguistik, Universität Graz**: defence committees (candidate + 3–5 professors + an external examiner) are scheduled by the department secretary, Frau Leitner, who has no Cal.diy account and does not want one. Most professors keep their calendars in the university's Nextcloud at `cloud.ling.uni-graz.intern`. It is only reachable on the university network, which is also where the department's Cal.diy instance runs.
- **Harbourside Rowing Club** (220 members) uses open polls for crew sessions and socials. Members find events through the club captain's Cal.diy page. *"Half our members will never see a WhatsApp link, but they all know where Jo's booking page is."*
- **Brightwater Talent** (boutique recruiting, 9 consultants) schedules panel interviews with a candidate and 2–4 interviewers from the client company. Candidates for the same role must not see one another. Brightwater uses Cal.diy event types like "Panel interview — 60 min" for everything else.

Analysis of 1,140 Rallly and Doodle exports shared by partners: **23% of polls had at least one duplicate participant** (the same person voting again from their phone because the personal link was in another inbox). This was the most-cited annoyance in interviews ("Then I have two Frau Leitners and don't know which one is right").

## 3. Goals & non-goals

**Goals**
- **G1:** An organizer can create a poll with 3–10 proposed times and share it in under a minute.
- **G2:** Participants answer without an account, from any device, and can come back later to change their answers without creating a duplicate.
- **G3:** Finalizing a poll creates a normal Cal.diy booking (calendar event, video link, emails), so nothing has to be retyped.
- **G4:** Sign-up sheets hand out each offered time to at most the number of people the organizer allowed, and never hand a participant more times than allowed.
- **G5:** The organizer's calendar stays private. Participants see the proposed times and nothing else about the organizer's schedule.
- **G6:** Polls are unlisted. A poll is reached only through the link or invitation the organizer sends. Nothing on the instance lists or searches polls.
- **G7:** Visibility settings are respected. In a Hidden poll, participants see only their own answers and the per-time totals.

**Non-goals**
- Recurring polls, ranked-choice voting, or "find a time automatically" across participants' calendars.
- Re-introducing collective or round-robin team events.
- API v2 endpoints for polls in v1 (web app, public poll API and embed only).
- Paid polls. A poll created from an event type with a price books without payment, and the editor shows a notice.

## 4. Personas & access

| Persona | Who | What they can do on a poll |
|---|---|---|
| **Owner** | The Cal.diy user who created the poll. The booking goes on their calendar. | Everything: edit details and times, invite, manage participants, make co-organizers, finalize, close, delete, duplicate, export. |
| **Co-organizer** | Someone the owner asked to help: a secretary, an EA, a club captain. Often has no Cal.diy account. | Everything the owner can, except delete the poll. Works from the poll page via their personal link. |
| **Participant** | Anyone who answers the poll. No account needed. | Answer, change their own answers, comment, use "Check against my calendar", claim times on a sign-up sheet. |
| **Instance admin** | Runs the instance. | Turns the feature on or off and sets instance limits (§10). |

Permissions on participant rows:
- A participant can change **their own row**.
- The owner and co-organizers can change **any row**: fix a misspelled name, enter answers someone phoned in, mark a participant as co-organizer, or remove someone.

## 5. Poll types and settings

| Setting | Options | Default |
|---|---|---|
| Type | **Group poll** (pick one time for everyone) · **Sign-up sheet** (each participant claims their own time) | Group poll |
| Visibility | **Everyone sees everything** · **Hidden** (participants see only their own row and per-time totals) · **Anonymous** (names replaced by "Participant 1…n") | Everyone sees everything |
| Who can answer | **Anyone with the link** · **Invited people only** (answers accepted only from email addresses on the invite list) | Anyone with the link |
| Deadline | Date/time, optional. After it, answers are closed. | none |
| Auto-finalize at deadline | Group polls only: book the time with the most Yes answers (ties → earliest). | off |
| Sign-up sheet: people per time | 1–50 | 1 |
| Sign-up sheet: times per participant | 1–10 | 1 |
| Created from event type | Optional. Duration, location and booking questions are copied from the event type. | none |

## 6. Flows & functional requirements

### 6.1 Creating a poll

1. **Bookings → Polls → New poll**, or **Create poll from this event type** in an event type's menu.
2. The organizer enters title, description, duration and location. If an event type is selected, these are prefilled.
3. Proposed times are picked on a week view that shows the owner's availability. Times outside availability can still be added; they get a dashed outline.
4. On save, Cal.diy creates the poll and shows its link: `https://<instance>/poll/<pollUid>`.

### 6.2 Inviting

1. The organizer can paste email addresses (one per line, or a CSV with name,email). Cal.diy sends each address an invitation email containing their **personal link** `/poll/<pollUid>?p=<participantToken>` and creates their participant row in advance (name, email, no answers yet).
2. The share dialog also offers the plain poll link and a QR code for printing.

### 6.3 Answering

1. Opening the poll shows the times as columns and participants as rows (subject to visibility).
2. A new participant enters **name** and **email** and picks Yes / If need be / No for each time, then **Save**.
3. Saving creates the participant's row and remembers the participant in this browser (cookie, §8.3). Cal.diy also emails them their personal link.
4. **Coming back.** Personal links get lost in other inboxes and people switch between phone and laptop (§2: 23% duplicates). When someone saves with an email that already has a row on this poll (case-insensitive), their answers go onto **that row** and this browser is remembered as that participant from now on. No second row is created. The same applies to invited people who open the plain link instead of their personal one.
5. In **Invited people only** polls, the email entered must be on the invite list. Otherwise the save is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
6. Participants with a personal link or a remembered browser see **Edit my answers** on their row.
7. Signed-in Cal.diy users are recognised by their account email and do not have to type it.

### 6.4 Check against my calendar

1. Next to the answer row: **Check against my calendar**. The participant pastes a calendar subscription link: Google's "Secret address in iCal format", an iCloud public calendar link, an Outlook "publish calendar" ICS link, or a Nextcloud / Fastmail / Proton export link. `webcal://` links are accepted and fetched over HTTPS.
2. Cal.diy fetches the calendar, finds which proposed times overlap busy events, and pre-fills **No** for those and **Yes** for the rest. The participant reviews and saves as usual.
3. The link is used once and is not stored.
4. If the calendar can't be read, the dialog says "We couldn't read this as a calendar" and shows the **first 300 characters of what we received**. In usability testing, most failures were people pasting the URL of their calendar's web UI, which returns a login page. Seeing it lets them fix the problem themselves.
5. Available to every participant, including those not signed in. Signed-in Cal.diy users can instead tick **Use my connected calendars**.

### 6.5 Co-organizers

1. In the results grid, the owner (or a co-organizer) opens a row's menu and chooses **Make co-organizer**. The row gets a "Co-organizer" badge, and the person receives an email: "Jo Ramsay asked you to help organize 'Spring social'".
2. Co-organizers manage the poll from the poll page through their personal link or remembered browser. The management panel (§8.2) opens for them exactly as it does for the owner.
3. **Remove as co-organizer** in the same menu turns the row back into a normal participant.

### 6.6 Finalizing a group poll

1. The owner or a co-organizer clicks **Book this time** on a column, or **Book another time** to enter a time that wasn't proposed (this happens when the group agrees on something else in the comments).
2. The dialog shows the attendee list: everyone who answered Yes or If need be for that time. Rows can be ticked off or added.
3. On confirm, Cal.diy creates **one booking on the owner's calendar**, with the poll's title, description and location, and the selected people as attendees. It goes through the normal booking path as the owner: destination calendar, video conferencing app and confirmation emails all work as for any booking. The booking is created **accepted**, even if the source event type requires confirmation, because the group has already agreed.
4. The poll becomes **Finalized**, shows the booked time at the top, and stops accepting answers.
5. Auto-finalize (§5) does the same at the deadline through a scheduled task.

### 6.7 Sign-up sheets

1. Each time shows its free places ("2 of 3 left"). A participant claims a time by choosing it and saving.
2. **Claiming books immediately.** Cal.diy creates a booking for that participant at that time on the owner's calendar and sends the normal confirmation email, which is the participant's receipt. The confirmation screen shows the booking.
3. A time that has reached its "people per time" shows as **Full** and can't be claimed. Once a participant holds "times per participant" claims, the other times are disabled for them.
4. Sign-up bookings do not go through the owner's availability check. The owner chose exactly these times for this purpose, and teachers usually have a "Parents' evening" block on their own calendar covering them.
5. **Unclaim** cancels the participant's booking through the normal cancellation path and frees the place.
6. Westbrook's launch evening is the load reference: about 400 families in the first two minutes after 19:00. A claim must answer in under 300 ms at p95.

### 6.8 Booking page

1. On the owner's public page (`/<username>`), an event type with at least one open poll created from it shows a small **"Vote on a time →"** link under the event type card, pointing to the most recent open poll. Harbourside members can find the session poll where they already look.
2. Finalized polls link to the resulting booking from the owner's Bookings list.

## 7. Data model

New models (one Prisma migration):

**`Poll`**

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `uid` | String, unique | cuid, used in URLs |
| `ownerId` | Int → User | cascade on delete |
| `eventTypeId` | Int? → EventType | set null on delete |
| `title`, `description` | String | |
| `durationMinutes` | Int | |
| `location` | Json | same shape as `Booking.location` |
| `type` | enum `GROUP` \| `SIGNUP` | |
| `visibility` | enum `ALL` \| `HIDDEN` \| `ANONYMOUS` | |
| `access` | enum `OPEN` \| `INVITED` | |
| `signupPerTime`, `signupPerParticipant` | Int? | sign-up sheets only |
| `deadline` | DateTime? | |
| `autoFinalize` | Boolean | |
| `status` | enum `OPEN` \| `FINALIZED` \| `CLOSED` | |
| `bookingId` | Int? → Booking | group polls, set on finalize |
| `createdAt`, `updatedAt` | DateTime | |

**`PollTime`**: `id`, `pollId`, `start`, `end`. Index `(pollId, start)`.

**`PollParticipant`**

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `pollId` | Int → Poll | cascade |
| `name` | String | |
| `email` | String | stored lower-case |
| `token` | String, unique | random, in the personal link and the cookie |
| `role` | enum `PARTICIPANT` \| `CO_ORGANIZER` | default `PARTICIPANT` |
| `userId` | Int? → User | set when a signed-in user answers |
| `invitedAt` | DateTime? | set for invited rows |
| `comment` | String? | |
| `createdAt`, `updatedAt` | DateTime | |

Unique `(pollId, email)`.

**`PollAnswer`**: `participantId`, `timeId`, `value` (`YES` \| `IF_NEED_BE` \| `NO`), and for sign-up sheets `bookingId` (Int? → Booking) of the claim. Primary key `(participantId, timeId)`.

## 8. System design

### 8.1 Components

| Area | Change |
|---|---|
| `packages/features/polls/` (new) | `PollRepository`, `PollParticipantRepository`, `PollService` (create, invite, save row, finalize, claim, unclaim), `PollCalendarCheckService`, DI modules and container, `poll.autoFinalize` tasker task |
| tRPC | `viewer.polls` router for signed-in owners: `create`, `list`, `get`, `update`, `delete`, `duplicate`, `invite`, `finalize`, `exportCsv` |
| Public API (`apps/web/app/api/polls/[uid]/…`) | `GET` poll, `POST participants` (save as new or returning participant), `PATCH participants/[participantId]`, `POST calendar-check`, `POST comments`, `POST finalize`, `POST claim`, `POST unclaim` |
| Web | `/poll/[uid]` page with the management panel, Bookings → Polls list, poll editor, "Create poll" in the event type menu, "Vote on a time" link on `/<username>` |
| Embed | `<cal-poll uid="…">` through the existing embed snippet |

### 8.2 One poll payload

- The poll page, the management panel and the embed all render from **one endpoint**, `GET /api/polls/[uid]`. It returns the poll settings, the owner's name and avatar, the times, the participants with their answers, role and email, and the comments. It is cached per poll for 10 seconds and invalidated on every save.
- Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name). In the panel they appear as "Conflicts with: Dentist" badges, so the organizer notices a clash before booking. Conflicts are computed through the existing calendar services when the payload is built, so they reflect the owner's calendar as of now.
- Visibility (§5) is a **display mode**. The grid renders all rows, only the viewer's own row plus totals, or anonymised rows from the same payload. The management panel has a "View as participant" toggle that switches modes instantly without a reload, and Hana's designs depend on that instant preview.
- The management panel is the same page with a slide-over. It opens when the viewer is the owner (session) or the remembered participant is a co-organizer.

### 8.3 Who is the viewer

- The participant is identified by the cookie `cal_poll_<pollUid>` holding the participant's `token` (HTTP-only, 180 days), or by `?p=<token>` in a personal link. The personal link sets the cookie.
- `POST /api/polls/[uid]/participants` with `{ name, email, answers }`: if a row with that email exists on the poll, the answers are saved to it and the cookie is set to that row's token (§6.3.4). Otherwise a new row is created and its cookie is set. For `INVITED` polls the email must match an invited row.
- Signed-in owners are recognised from the session. Signed-in Cal.diy users who answer get `userId` set on their row.

### 8.4 Saving rows

- `PATCH /api/polls/[uid]/participants/[participantId]` saves a participant row. The body is the row as the grid holds it: `{ name, email, role, answers, comment }`. The participant's "Edit my answers" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).
- Allowed if the viewer's cookie token belongs to that row, or the viewer is the owner, or the viewer's row is a co-organizer (§4).
- Saving bumps `updatedAt` and invalidates the poll payload cache.

### 8.5 Finalizing

- `POST /api/polls/[uid]/finalize` (co-organizers, cookie) and `viewer.polls.finalize` (owner, session) both call `PollService.finalize({ pollId, start, end, attendeeIds, extraAttendees })`.
- `PollService.finalize` builds the booking request from the poll and calls `RegularBookingService` with the **owner** as organizer, `skipAvailabilityCheck: true` (the time was agreed or entered on purpose), and confirmation forced off. It stores `bookingId` and sets `status = FINALIZED`.

### 8.6 Sign-up claims

- `POST /api/polls/[uid]/claim` with `{ timeId }` for the remembered participant. `PollService.claim` loads the time's claims and the participant's claims, refuses the claim if the time is full or the participant is at their limit, creates the booking for the participant through `RegularBookingService` with the owner as organizer and `skipAvailabilityCheck: true`, and saves the `PollAnswer` with its `bookingId`.
- The booking is created inline, not through the tasker, so the confirmation screen can show it (§6.7.2).
- `POST /api/polls/[uid]/unclaim` cancels through the normal cancellation path and deletes the answer.

## 9. Integrations & external surfaces

### 9.1 Calendar check

- `POST /api/polls/[uid]/calendar-check` with `{ url }`. `PollCalendarCheckService` normalises `webcal://` to `https://` and fetches and parses the feed with the same code the **ICS Feed** calendar app uses (`ICSFeedCalendarService.fetchCalendars` in `packages/app-store/ics-feedcalendar`). That way a link that works in the ICS Feed app works here, and the other way round. The response maps each `PollTime` to busy or free.
- Redirects are followed: iCloud `webcal://` links answer with a redirect to a `pXX-caldav.icloud.com` host, and Google's secret addresses sometimes redirect too.
- Calendars on the instance's own network must work. Graz's Nextcloud (`cloud.ling.uni-graz.intern`, 10.40.2.15) is the main beta case, and most of our self-hosters run Cal.diy next to their other internal tools.
- On a parse failure the response contains `preview`: the first 300 characters of the body received (§6.4.4).
- Timeout 10 seconds, maximum body 5 MB.

### 9.2 Emails

New templates in `packages/emails/templates/`: poll invitation (with personal link and an optional message from the organizer), "your personal link", "you're now a co-organizer", poll finalized (with the booked time and an `.ics`), and deadline reminder for the owner. Booking confirmations use the existing booking emails.

### 9.3 Webhooks

The owner's existing webhooks fire `BOOKING_CREATED` / `BOOKING_CANCELLED` for poll bookings as for any booking, with `metadata.pollUid`. No new trigger types in v1.

### 9.4 Embed

`<cal-poll>` renders the poll page in the existing embed iframe and reads from the same `GET /api/polls/[uid]` endpoint.

## 10. Rollout & configuration

- Feature flag `meeting-polls` (row in `Feature`, `OPERATIONAL`). It is on by default for new installs and for existing installs on upgrade to v6.6. Instance admins can turn it off in **Settings → Admin → Features**.
- **Settings → Admin → Polls**: maximum open polls per user (default 50), maximum participants per poll (default 500), and an on/off switch for **Check against my calendar** (default on).
- Migration: one Prisma migration for the four models and enums, plus the flag seed.
- Beta from 2027-04-05 with Westbrook, Graz, Harbourside and Brightwater on their own instances. GA in v6.6 on 2027-05-10.

## 11. Metrics, logging & audit

- **Booking history:** bookings created by finalize or claim record the owner as actor (`AuditActor` type `USER`), source `WEBAPP`, with `pollUid` in the audit `data`. Unclaims record the participant as a `GUEST` actor.
- **Poll activity** (management panel): row created, answers changed, comment added, co-organizer added or removed, finalized, with the participant's name and time.
- **Product metrics:** polls created per week, share created from an event type, median time from creation to finalize, share of participants using Check against my calendar, duplicate-participant rate (target < 2%, vs 23% baseline), sign-up claims per minute at peak.
- **Server logs:** `polls` sub-logger for create, finalize, claim, calendar-check (host, status code, latency, bytes).

## 12. Milestones

| Date | Milestone |
|---|---|
| 2026-12-17 | Design review sign-off (Hana, Kwame, Pieter, Leila) |
| 2027-01-29 | Data model, poll editor, public poll page and answering behind flag |
| 2027-02-19 | Finalize, co-organizers, emails |
| 2027-03-12 | Sign-up sheets, Check against my calendar, embed |
| 2027-03-26 | Load test of sign-up claims against the Westbrook profile |
| 2027-04-05 | Beta with design partners |
| 2027-05-10 | GA in v6.6 |

## 13. Open questions

1. Should Auto-finalize also apply to sign-up sheets (e.g. close the sheet and send a summary to the owner)? Current answer: no, sign-up sheets only close.
2. Do we want a "Maybe" column label configurable per poll? Graz asked for "Nur wenn nötig" wording. Probably an i18n question only.
3. CSV export columns: Brightwater wants the client company as a column. Is a free-text "organisation" field on the answer form worth it?
4. Should duplicating a poll copy the invite list? Westbrook reuses the same families each term.
5. Time zones: participants see times in their browser time zone with a switcher. Should the organizer be able to pin one zone for in-person events?

## Appendix A — Design partners

| Partner | Segment | Primary ask | Contact |
|---|---|---|---|
| Westbrook Community School | K-12 school, self-hosted, 40 teachers | Per-teacher sign-up sheets for parent–teacher conferences that open at a set time and never double-book a slot | Dana Whitfield, deputy head |
| Institut für Angewandte Linguistik, Universität Graz | University department, on-prem | Committee polls run by a secretary without an account; professors' calendars in the internal Nextcloud | Frau Renate Leitner, department secretary |
| Harbourside Rowing Club | Sports club, 220 members | Open polls members can find from the captain's booking page | Jo Ramsay, club captain |
| Brightwater Talent | Recruiting boutique, 9 consultants | Hidden panel-interview polls created from existing event types | Priya Natarajan, operations lead |
</prd>
