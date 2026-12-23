$speckit-specify Create the feature specification for the feature described in the product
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
# PRD: Booking Replies — just hit Reply

**Status:** Approved for build · **Target:** beta 2027-02-22, GA in v6.5 (2027-04-05)
**Author:** Mireille Dubois (PM, Bookings) · **Eng lead:** Kofi Mensah · **Design:** Hana Sato
**Contributors:** Rafael Quintero (Emails & Notifications), Saskia Brandt (Self-hosting & Deployment), Arjun Pillai (Payments)
**Last updated:** 2026-12-07

---

## 1. Summary

Every booking email Cal.diy sends today comes from a no-reply address. People reply anyway. An attendee writes "running ten minutes late", a patient writes "please cancel, I'm sick", a host answers a booking request with "yes, works for me". Those replies go to `notifications@…` and nobody reads them. In the best case the instance operator forwards them by hand. In the worst case the meeting happens without the information, or doesn't happen at all.

**Booking Replies** makes Reply work. Every booking email gets a reply address that belongs to that booking. When someone replies:

- an ordinary reply becomes a **message** in the booking's **Conversation**. It is relayed by email to the other people on the booking and shown on the booking in Cal.diy;
- a reply that starts with **CANCEL**, **CONFIRM** or **DECLINE** does that, the same way the buttons in the email would.

No app to install, no new habit. People already reply to these emails. We are just making sure someone is listening.

---

## 2. Background & problem

### 2.1 What we hear

- **Support and community.** 212 GitHub discussions and Discord threads since the fork mention replies to booking emails ("where do replies go?", "can attendees answer the confirmation email?"). It is the most-asked email question after deliverability.
- **Operator survey (Oct 2026, 61 self-hosting operators).** 44 of 61 see replies arrive at their `EMAIL_FROM` mailbox. 29 of them forward replies to hosts by hand. Median: 23 replies per week per instance.
- **Design partners** (Appendix A):
  - *Ledgerline Bookkeeping*: "Half my intake requests get a 'yes' by email from the bookkeeper, and then the booking still sits there unconfirmed because nobody clicked the button."
  - *Northfield Physiotherapy*: "Patients reply 'cancel' to the reminder. The front desk sees it two days later, after the slot is gone."
  - *Cohort Studio*: "I run 20-seat workshops. I want to send the pre-read to everyone in the session and let people ask questions without me copying addresses around."
  - *Hartmann & Vogel*: "We will not route client mail through an American mail provider. If this needs Mailgun, we can't use it."

### 2.2 The Ledgerline pilot (2026-10-06 → 2026-11-20)

Kofi's team ran a prototype on Ledgerline's instance with Mailgun inbound routes. What we learned:

1. **Replies come from everywhere.** 31% of replies came from an address that was not the address we wrote to: phone clients that send from a different alias, assistants, shared inboxes. People expect those to land too.
2. **Mail gets rewritten in transit.** In week two we tried dropping replies that failed DMARC. We lost 14% of genuine replies: university and law-firm gateways rewrite forwarded mail, and many small-business domains have no DKIM at all. We switched it off after three days. Decision for GA: we read who a reply is from the way a person reading the inbox would, by the From address, and we keep the authentication results in the troubleshooting log only.
3. **People strip the plus-address.** Some Outlook and mobile clients drop the `+…` part of the reply address, or people start a new email to the bare address. 6% of replies arrived without a usable token. People quote the booking number on the phone and in emails all the time, so the pilot added a booking number to subjects, and those replies were matched by it.
4. **Commands are popular.** 38% of cancellations in the last two weeks of the pilot came in by reply. Bookkeepers confirmed 71% of requests by reply once they knew they could.

---

## 3. Goals & non-goals

### Goals

- **G1. Every reply reaches a person.** A reply to any booking email ends up in that booking's Conversation and in the right people's inboxes, without the operator forwarding anything.
- **G2. Common actions by reply.** Cancel, confirm and decline work by replying, with the same result as the buttons in the email.
- **G3. Works with the mail setup self-hosters already have.** Hosted inbound providers (Postmark, Mailgun, SendGrid) *and* an operator's own mail server. No provider lock-in.
- **G4. Only the host decides on a booking request.** A booking that requires confirmation is confirmed or declined by its host, never by the attendee or anyone else.
- **G5. No new visibility.** Booking Replies does not change who can see what about a booking. Nobody learns more about a booking or its attendees than they could already see on its booking page.

### Non-goals

- No AI reading of replies. Commands are exact keywords. Everything else is a message.
- No attachments. Attachments are dropped and the message says "1 attachment was not included".
- No RESCHEDULE command (it needs a time picker). Replies that say "reschedule" are messages, and the relayed email includes the reschedule link as usual.
- No SMS or WhatsApp replies.
- No change to how outgoing email is sent (`EMAIL_FROM`, SMTP / SendGrid stay as they are).

---

## 4. Personas & who's who on a booking

| Persona | Who | Receives today |
|---|---|---|
| **Host** | The Cal.diy user who owns the booking (`booking.userId`). | Organizer emails: new booking, request, cancelled, rescheduled. |
| **Attendee** | The person who booked. | Attendee emails: confirmation, request received, reminder, cancelled, rescheduled. |
| **Guest** | Extra people the attendee added on the booking form. | The same attendee emails. |
| **Seat attendee** | On a seated event, each person who took a seat in a time slot. All seats in a slot share one booking. | Their own attendee emails, with links for their seat. Whether seat attendees can see each other is the event type's **Show attendees** setting, off by default. |
| **Outside address** | Anyone else who replies: an assistant, a colleague the email was forwarded to, a shared inbox. | Nothing directly. |

**How we recognise who replied.** We match the address in the reply's From line against the people on the booking:

- the **host**, if it is the host's account email or one of their verified secondary emails;
- an **attendee**, **guest** or **seat attendee**, if it is the email address on their attendee record;
- otherwise an **outside address**.

This is the same thing the host does today when a reply lands in a shared inbox: they look at who it is from.

---

## 5. User flows

**Flow A — a message.** Priya booked "Intro call" with Tom. She replies to her confirmation: "Running 10 minutes late, sorry!" Tom gets an email "Priya Nair via Cal.diy: Running 10 minutes late, sorry!" with the booking card. The message appears in the booking's Conversation in Tom's Bookings list and on Priya's booking page. Tom replies "No problem". Priya gets it the same way.

**Flow B — cancel by reply.** A Northfield patient replies to their reminder: "CANCEL feeling unwell". The booking is cancelled with the reason "feeling unwell". Everyone gets the usual cancellation emails. The Conversation shows "Cancelled by reply from j.kowalski@…".

**Flow C — confirm by reply.** A Ledgerline bookkeeper receives a booking request email and replies "CONFIRM". The booking is confirmed, the attendee gets the normal confirmation email, and the calendar event is created.

**Flow D — a workshop thread.** Cohort Studio's host replies to the organizer email for Thursday's 20-seat workshop: "Pre-read attached as a link: …". Every seat attendee in that slot gets it. One attendee replies with a question. The host and the other attendees see the question, so the host answers once for everyone.

**Flow E — a forwarded email.** Tom's assistant gets a forwarded request email and replies "Tom is out Friday, can we move this?" The message lands in the Conversation marked "from sam@…" and is relayed to Tom.

---

## 6. Functional requirements

### 6.1 Reply addresses

- **FR1.** Every booking email (organizer and attendee, all types including reminders) gets a `Reply-To` of `reply+<replyToken>@<INBOUND_EMAIL_DOMAIN>`. `From` stays `EMAIL_FROM`.
- **FR2.** There is **one reply address per booking**. Confirmation, reminder, reschedule and cancellation emails for the same booking all carry the same address, so Gmail and Outlook keep them in one thread and a reply to any of them lands in the same Conversation.
- **FR3.** Booking email subjects end with the booking number, for example `Confirmed: Intro call with Tom Reyes [#48213]`. The number is the booking's ID, the same number hosts see in the Bookings list and quote on the phone.
- **FR4.** If a reply has no usable token (stripped plus-address, a new email to the bare address), we match it to the booking by the booking number in the subject. If the subject has none, we use the `In-Reply-To` header.

### 6.2 Reading a reply

- **FR5.** We take the reply text above the quoted history (standard quote and signature stripping, `email-reply-parser`). HTML-only replies are converted to text.
- **FR6.** If the first word of the reply text is a command keyword (case-insensitive), the reply is a **command**:
  - `CANCEL [reason]`: cancels the booking the email is about, like the **Cancel** link in the email you replied to. The rest of the first line is the cancellation reason.
  - `CONFIRM`: confirms a booking that is waiting for confirmation, like **Confirm** in the request email.
  - `DECLINE [reason]`: declines a booking that is waiting for confirmation, like **Decline** in the request email.
- **FR7.** Anything else is a **message**.
- **FR8.** Commands by sender:

  | Sender | Message | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Host | ✓ | ✓ | ✓ |
  | Attendee, guest, seat attendee | ✓ | ✓ | — |
  | Outside address | ✓ (to host only) | — | — |

  A command from a sender who can't use it is treated as a message.

### 6.3 The Conversation

- **FR9.** Messages are saved on the booking and shown in a **Conversation** panel: in the booking's details in the host's Bookings list, and on the booking page (`/booking/<uid>`) that attendees open from their emails.
- **FR10.** Each message is relayed by email to **everyone on the booking except the sender**: the host, the attendees and the guests, so nobody is left out of the loop. Messages from an outside address are relayed to the host only.
- **FR11.** A relayed email has:
  - `From: "<sender name> via Cal.diy" <EMAIL_FROM>` and `Reply-To` the booking's reply address, so replying continues the Conversation;
  - the message text, then the booking card (title, time, location, links);
  - a **"In this conversation"** line listing the name and email of everyone on the booking, so people know who will see their reply. (Cohort Studio and Ledgerline both asked for this: people hesitate to reply when they don't know who is on the thread.)
- **FR12.** On a **seated event**, the Conversation is per time slot. All seats in the slot share it, like a group chat for that session. This is Cohort Studio's main use case (Flow D).
- **FR13.** Host messages sent from the Conversation panel in the web app follow FR10–FR12 the same way.

### 6.4 When a reply can't be used

- **FR14.** Auto-replies (`Auto-Submitted`, `X-Autoreply`, out-of-office, bounces) are ignored. At most 50 relayed messages per booking per day, so that two auto-responders can't loop.
- **FR15.** If a command can't be carried out (a typo in the keyword, a booking that has already ended, CONFIRM on a booking that is already confirmed, a command from a sender who can't use it), we reply to the sender with what went wrong and the booking card from the original request email, with **Confirm** and **Decline** buttons included while the booking still waits for confirmation, so they can finish with one click.
- **FR16.** Replies to a token we don't know, or to a booking whose host has turned Booking Replies off, get one short reply: "This address no longer accepts replies".

### 6.5 Settings

- **FR17.** Host setting (Settings → General): **Let people reply to booking emails**, on by default. Per event type (Advanced tab): **Booking Replies**, on by default, follows the host setting.
- **FR18.** Instance admin page (Settings → Admin → Booking Replies): shows which inbound provider is configured, the inbound domain, setup instructions for that provider, and the last 50 inbound emails with their status (from the troubleshooting log).

---

## 7. System design

### 7.1 Components

```
Inbound provider / own MTA
        │  POST
        ▼
apps/web/app/api/inbound-email/[provider]/route.ts     (one adapter per provider, §9)
        │  normalise → InboundEmail
        │  write InboundEmailLog, enqueue Task "processInboundEmail"
        ▼
packages/features/booking-replies/
  services/BookingReplyService.ts      resolve booking → recognise sender → parse → act
  services/ReplyRelayService.ts        relay emails (FR10–FR13)
  repositories/BookingReplyMessageRepository.ts
  repositories/InboundEmailLogRepository.ts
  di/…                                 tokens, modules, container (moduleLoader pattern)
packages/emails/templates/booking-reply-relay-email.ts, booking-reply-notice-email.ts
apps/web/modules/bookings/components/Conversation.tsx (+ tRPC viewer.bookingReplies.*)
```

- The route handler only verifies, normalises, logs and enqueues. It returns `200` within the provider's timeout (Mailgun retries after 10 s). Everything else runs in the existing Tasker (`packages/features/tasker`), with 3 retries and exponential backoff.
- `InboundEmail` (normalised): `from {name, address}`, `to[]`, `cc[]`, `subject`, `text`, `html`, `headers`, `messageId`, `inReplyTo`, `authResults` (whatever SPF/DKIM/DMARC results the provider reports, kept as-is).

### 7.2 `BookingReplyService.process(inboundEmailId)`

1. **Resolve the booking** (FR1, FR4): the `reply+<token>` local part of any `to`/`cc` address → `Booking.replyToken`. If none, the `[#<id>]` in the subject → `Booking.id`. If none, `inReplyTo` → `BookingReplyMessage.providerMessageId` or one of our outgoing `Message-ID`s.
2. **Recognise the sender** (§4) by the From address against the host's emails and the booking's attendees.
3. **Parse** (FR5–FR7).
4. **Act:**
   - **Message** → save `BookingReplyMessage`, call `ReplyRelayService.relay`.
   - **CANCEL** → `handleCancelBooking` with `uid`, `cancellationReason` (rest of the first line) and `cancelledBy` = the sender's address.
   - **CONFIRM / DECLINE** → `confirmHandler` with `confirmed: true|false` and `reason`.

   The reply worker has no signed-in session. Like the one-click Accept/Decline link (`apps/web/app/api/link/route.ts`), it builds the handler context from the booking's organizer (`booking.userId`: id, uuid, email, username, role, destination calendar). The sender's address goes into `cancelledBy` / the audit actor, so the booking history shows who replied.
5. **Record** a `BookingAudit` entry (source `EMAIL_REPLY`, new) for every command, and the result on the message row.

We reuse `handleCancelBooking` and `confirmHandler` as they are, with no copies. Every cancellation and confirmation then sends the same emails, webhooks, calendar updates, refunds and workflow triggers it sends today.

### 7.3 `ReplyRelayService.relay(messageId)`

- Recipients: per FR10–FR12, built from `booking.user` + `booking.attendees` (all attendees of the booking row, which on a seated event includes every seat in the slot).
- One email per recipient (no shared `To` list). The template is `booking-reply-relay-email.ts`, which extends `BaseEmail`.
- The **"In this conversation"** line (FR11) is built from the same recipient list plus the sender.
- The Conversation panel loads messages through `viewer.bookingReplies.list({ bookingUid })` for the host, and through `public.bookingReplies.list({ bookingUid, seatReferenceUid? })` on the booking page, the same inputs the booking page already uses to load the booking.

---

## 8. Data model

```prisma
model Booking {
  // …existing fields
  replyToken      String?  @unique   // 16 chars, lowercase base32, generated at booking creation
  replyMessages   BookingReplyMessage[]
}

model BookingReplyMessage {
  id                 String   @id @default(uuid())
  bookingId          Int
  booking            Booking  @relation(fields: [bookingId], references: [id], onDelete: Cascade)
  senderKind         BookingReplySenderKind   // HOST | ATTENDEE | GUEST | OUTSIDE
  senderEmail        String
  senderName         String?
  attendeeId         Int?                     // when the sender is an attendee / seat attendee
  body               String                   // plain text after quote stripping, max 10 000 chars
  command            BookingReplyCommand?     // CANCEL | CONFIRM | DECLINE
  commandResult      String?                  // "done" | error key
  providerMessageId  String?
  createdAt          DateTime @default(now())

  @@index([bookingId, createdAt])
}

model InboundEmailLog {
  id          String   @id @default(uuid())
  provider    String                     // "postmark" | "mailgun" | "sendgrid" | "raw"
  receivedAt  DateTime @default(now())
  fromAddress String
  toAddresses String[]
  subject     String
  authResults Json?
  status      String                     // "queued" | "processed" | "ignored" | "failed"
  bookingId   Int?
  error       String?

  @@index([receivedAt])
}
```

- `replyToken` is short so the address survives clients that wrap long lines. Existing bookings get a token lazily the next time an email is sent for them.
- Seated events: all seats in a time slot share one `Booking` row (existing model), so they share `replyToken` and one Conversation.
- `InboundEmailLog` rows are deleted after 30 days by the existing cleanup cron.
- New enum value `EMAIL_REPLY` on the booking-audit `source`.

---

## 9. Inbound providers

The operator picks a provider and points it at Cal.diy. Each provider has its own route, `/api/inbound-email/<provider>`, and an adapter that turns the provider's format into `InboundEmail`.

| Provider | Route | How the request is checked | Notes |
|---|---|---|---|
| **Postmark** | `/api/inbound-email/postmark` | HTTP Basic auth in the webhook URL (`https://inbound:<INBOUND_EMAIL_SECRET>@…`) | JSON payload, includes SPF/DKIM headers. |
| **Mailgun** | `/api/inbound-email/mailgun` | `signature` = HMAC-SHA256(`timestamp`+`token`) with `MAILGUN_WEBHOOK_SIGNING_KEY` | multipart form; Ledgerline pilot provider. |
| **SendGrid Inbound Parse** | `/api/inbound-email/sendgrid` | `?key=<INBOUND_EMAIL_SECRET>` in the Parse URL | SendGrid doesn't sign Inbound Parse posts. |
| **Direct (own mail server)** | `/api/inbound-email/raw` | — | Raw MIME body (`message/rfc822`). For operators who run Postfix/Exim next to Cal.diy (Hartmann & Vogel). |

**Direct (own mail server).** We ship `scripts/cal-inbound.sh`, a `pipe` transport for Postfix and Exim that posts the raw message to `/api/inbound-email/raw` with `curl`. The script needs nothing but the URL, so there is no key to keep in sync between the mail server and Cal.diy, and nothing breaks when the operator rotates Cal.diy's secrets. Setup is three lines in `master.cf` (instructions on the admin page, FR18). We parse MIME with `mailparser`, as the other adapters do for their raw fields.

All adapters keep the provider's own authentication result headers (`Authentication-Results`, `ARC-*`, Mailgun's `X-Mailgun-Spf`/`X-Mailgun-Dkim-Check-Result`) in `authResults` for the troubleshooting log (§2.2).

---

## 10. Permissions & sharing

- **Messages:** anyone who replies can leave a message (FR8). Outside addresses reach the host only.
- **Commands:** as in the FR8 table. CANCEL by reply is just another way to press Cancel. CONFIRM / DECLINE are host commands.
- **Conversation panel:** the host sees it in their Bookings list. Attendees, guests and seat attendees see it on the booking page they already open from their emails. Nobody needs an account.
- **Turning it off:** a host can turn Booking Replies off for all their event types or per event type (FR17). When it is off, emails for that host or event type get no `Reply-To`, and replies to older emails get the FR16 notice.

---

## 11. Rollout, configuration & admin

### 11.1 Environment

| Variable | Purpose |
|---|---|
| `INBOUND_EMAIL_DOMAIN` | Domain of the reply address (e.g. `reply.cal.example.com`). Booking Replies is off on the instance while this is unset. |
| `INBOUND_EMAIL_PROVIDER` | `postmark` \| `mailgun` \| `sendgrid` \| `raw`. Chooses the setup instructions on the admin page and the label in the inbound log. |
| `INBOUND_EMAIL_SECRET` | Basic-auth password (Postmark) and Parse URL key (SendGrid). |
| `MAILGUN_WEBHOOK_SIGNING_KEY` | Mailgun signature key. |

All four inbound routes stay live whatever `INBOUND_EMAIL_PROVIDER` says. That way operators can move between providers, or run their own mail server next to a hosted provider during a migration, without losing replies already in flight. Saskia's team saw this during the pilot: Mailgun kept delivering queued replies for 40 minutes after the switch.

### 11.2 Phases

| Date | Milestone |
|---|---|
| 2026-12-14 | Design review sign-off |
| 2027-01-25 | Feature flag `booking-replies` (OPERATIONAL, off) on cal.diy demo instance |
| 2027-02-22 | Beta: flag on for the four design partners |
| 2027-03-15 | Design partner call: Cohort Studio, Northfield (seated + payments review) |
| 2027-04-05 | GA in v6.5, flag on by default where `INBOUND_EMAIL_DOMAIN` is set |

### 11.3 Defaults

- Host setting and event-type setting on by default (FR17).
- Instance off until the operator sets `INBOUND_EMAIL_DOMAIN`.

---

## 12. Metrics & logging

- **Adoption:** % of bookings with at least one reply; replies per 100 bookings; % of cancellations and confirmations done by reply (pilot: 38% / 71%).
- **Routing quality:** % of replies matched by token, by booking number, by `In-Reply-To`, or unmatched (pilot target: < 2% unmatched).
- **Health:** inbound per provider per hour; Task failures; relay sends and bounces.
- **Logs:** `InboundEmailLog` (30 days, admin page FR18), `BookingAudit` for every command with source `EMAIL_REPLY` and the sender's address, standard app logs without message bodies.

---

## 13. Open questions

1. Should hosts be able to pin a message (e.g. the pre-read) at the top of a seated Conversation? (Cohort Studio asked; leaning to v6.6.)
2. Do we show a "replied by email" badge in the Bookings list, or is the Conversation count enough?
3. Should RESCHEDULE come next, with a reply that lists three open slots? Needs Design time in Q2.
4. German and French keyword aliases (`ABSAGEN`, `ANNULER`) at GA or later? Hartmann & Vogel would use them.

---

## Appendix A — Design partners

| Company | Segment | Setup | Primary ask | Contact |
|---|---|---|---|---|
| Ledgerline Bookkeeping | 12-person bookkeeping firm, intake calls require confirmation | Self-hosted, Mailgun | Confirm requests by replying "yes"; pilot instance | Dana Whitfield, Ops lead |
| Northfield Physiotherapy | 4 clinics, ~1,900 bookings/month; card hold with a late-cancellation fee via Stripe | Self-hosted, Postmark | Patients cancel by replying to the reminder | Joanna Kowalska, Practice manager |
| Cohort Studio | Online workshops, 20-seat sessions, attendees hidden from each other | Self-hosted, SendGrid | One thread per workshop session for pre-reads and questions | Luis Ferreira, Founder |
| Hartmann & Vogel Rechtsanwälte | Law firm, 9 lawyers, client consultations | Self-hosted on own servers, Postfix, no third-party mail providers | Inbound through their own mail server | Dr. Katrin Vogel, Partner |
</prd>
