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
# PRD: Session Packs — sell sessions in bundles

**Status:** Approved for build · **Target:** beta 2027-02-22, GA in v6.5 (2027-04-12)
**Author:** Marisol Etxeberria (PM, Payments & Monetization) · **Eng lead:** Kwame Asante · **Design:** Lena Fischer
**Contributors:** Haruto Sato (Bookings), Priya Venkataraman (Payment apps), Oskar Lindqvist (Booker & Embed), Beatriz Nunes (Emails & Notifications)
**Last updated:** 2026-12-07

---

## 1. Summary

Coaches, tutors, therapists and studio instructors rarely sell one session at a time. They sell a **pack**: ten Pilates classes, a block of six physio appointments, twelve weekly tutoring lessons. Today a Cal.diy host who sells packs does it outside Cal.diy, with a spreadsheet, a payment link and a lot of trust. Then every booking still asks the client to pay again, so hosts either turn off payments on their event types or hand out manual discount codes.

**Session Packs** lets a host define a pack (a number of sessions, a price, a validity period and the event types it can be used for), sell it from a public page using the payment app they already have installed, and let clients spend sessions from it when they book. No new account is needed for the client: the pack lives with the email address they bought it with.

## 2. Background & problem

- GitHub discussion #19107, "Packages / prepaid bundles of sessions", has 183 upvotes and is the second most-requested monetization feature after deposits. Duplicates: #16230, #18874, #20011.
- 31% of self-hosted instances that answered the November 2026 telemetry survey (n = 412) have at least one paid event type. 44% of those hosts told us they also sell packages "somewhere else".
- **Kinetic Pilates Collective** (Lisbon) runs one Cal.diy instance for six instructors. Their front-desk lead sells "10-class passes" valid with any instructor and tracks them in a Google Sheet: *"Half my week is reconciling the sheet with the calendar. And clients hate being asked to pay at every booking when they already paid."*
- **Brightpath Tutoring** (Leeds, 22 tutors) sells 12-lesson blocks. Parents book for their kids, often from a shared family email, and siblings share one block.
- **Harbourline Counselling** (Dublin, 9 therapists) wants 6-session packs at a reduced rate and needs clients to be able to move appointments freely without "losing" a paid session.
- Support: 57 tickets in Q3 2026 tagged `payments/discounts`, most of them "how do I let a client who already paid book without paying again".

The main complaint about the package features clients know from other tools is friction at booking time: codes to copy, accounts to create, a separate "redeem" screen. Kinetic's front desk told us they would rather not sell packs at all than make clients type a code every week.

## 3. Goals & non-goals

### Goals

- **G1.** A host can define, price and sell a pack in under five minutes, using any payment app they already use for paid event types.
- **G2.** Booking with a pack is no harder than booking a free event: the client books with their email and the session is used automatically. No account, no code.
- **G3.** A pack belongs to the person who bought it. Only the buyer, and the people the buyer adds to it, can see the pack or book with it.
- **G4.** The number of sessions a client can book with a pack is never more than the number they paid for.
- **G5.** Multi-practitioner practices that share one instance (studios, clinics, tutoring centres) can sell one pack that clients use with several practitioners.
- **G6.** Clients can reschedule and cancel pack bookings just like any other booking, with the session handled fairly.

### Non-goals

- Subscriptions and recurring billing (monthly memberships). Tracked separately in #17702.
- Partial refunds of unused sessions through the payment provider. Hosts refund manually in their provider dashboard in v1 and close the pack in Cal.diy.
- Gift cards or a cash balance that can be spent on any event type at any price.
- Pack support in API v2 and the Platform atoms. v1 is web app and embed only.

## 4. Personas & access

| Persona | Who they are | What they do with Session Packs |
|---|---|---|
| **Host** | A Cal.diy user who owns event types. | Creates packs, sells them, sees who bought them and how many sessions are left, closes packs. |
| **Practice coordinator** | A host at a multi-practitioner practice who sells packs on behalf of the practice (Kinetic's front-desk lead, Brightpath's office manager). Often owns no event types of their own, or one "intro call". | Creates packs that cover their colleagues' event types and handles pack sales and questions. |
| **Pack holder** | The person who bought the pack. Usually has no Cal.diy account. | Books with the pack, checks what is left, adds family members or colleagues to the pack. |
| **Pack member** | Someone the pack holder added by email (a sibling, a partner, a colleague). | Books with the pack exactly like the holder. |
| **Guest** | Someone added to a single booking as an additional attendee. | Attends the session. Has no relationship with the pack. |
| **Instance admin** | Operator of the self-hosted instance. | Turns the feature on for the instance. |

Pack holders and members are identified by email address throughout, the same way attendees are identified today. A pack member has the same rights on the pack as the holder, except adding or removing members.

## 5. User stories & flows

### 5.1 Host creates and sells a pack

1. Host opens **Packs** in the left navigation and clicks **New pack**.
2. Fills in: title ("10-class pass"), description, number of sessions (1–100), price and currency, validity (30–730 days from purchase, or no expiry), payment app (one of the host's installed payment apps), and **Valid for**: the event types the pack can be used with.
3. Saves. The pack gets a public sales page at `/<username>/packs/<pack-slug>`, and a "Packs" tab appears on the host's public profile page.
4. A client opens the sales page, enters name and email, pays through the selected payment app, and receives a confirmation email with their pack and a **Manage pack** link.

### 5.2 Practice coordinator sells a practice-wide pack

1. Kinetic's coordinator, Inês, creates "10-class pass, any instructor".
2. In **Valid for**, she types an instructor's name or an event type title. The picker searches public event types across the instance and she adds the "Mat Pilates 55 min" event type of each of the six instructors.
3. Clients buy the pass from Inês's sales page and book with any of the six instructors. Instructors see these bookings in their Bookings list as usual, labelled "Paid with pack".

### 5.3 Client books with a pack

1. Client opens an event type covered by their pack, picks a slot, and fills in the booking form.
2. As soon as the email field is filled in, the Booker shows a **Your sessions** panel: the packs available for that email that cover this event type ("10-class pass — 7 of 10 left, valid until 12 May 2027"), with **Use a session from this pack** checked, and a short list of the upcoming sessions already booked with the pack so the client doesn't book twice by mistake.
3. The price and payment step are hidden while a pack is selected. The button reads **Book with pack**.
4. Client confirms. The booking is created, the session is used, and the confirmation screen and email show "Paid with 10-class pass · 6 left".

### 5.4 Client adds family members

1. From **Manage pack** (`/packs/m/<code>`), the holder clicks **Add person** and enters a name and email.
2. That person can now book with the pack from any covered event type by entering their own email, exactly as in 5.3.

### 5.5 Client reschedules or cancels

1. Client opens their booking page (from the email or from **Your sessions**) and clicks **Reschedule** or **Cancel**, exactly as today.
2. On reschedule, the new time keeps using the pack session. On cancel, the session goes back to the pack.

### 5.6 Recurring bookings

Brightpath parents book a weekly lesson for a term. When a recurring event type is covered by a pack, the Booker limits the number of occurrences to the sessions left in the pack, and each occurrence uses one session.

## 6. Functional requirements

### 6.1 Pack definitions (host)

- **FR-1.** A host can create, edit, duplicate, archive and delete packs from **Packs**. Deleting a pack is only possible while no purchases exist; otherwise it can be archived (no new sales, existing purchases keep working).
- **FR-2.** Fields: title, slug, description, sessions (1–100), price (> 0, in the smallest currency unit), currency, validity in days or none, payment app, Valid for (≥ 1 event type), and an optional "Limit to N purchases per email".
- **FR-3.** **Valid for** uses the same event-type picker as private links and workflows, extended to search across the instance: by host name, username or event type title. Only event types that are not hidden from the host's profile appear in the results. The selected event types are stored on the pack by id.
- **FR-4.** Editing **Valid for** applies to existing purchases immediately, so a coordinator can add a new instructor's event type to a pass that clients already hold.
- **FR-5.** The sales page lists the event types the pack covers, grouped by host, with each host's name and avatar.

### 6.2 Purchase

- **FR-6.** The sales page collects name and email and starts a checkout with the pack's payment app, using the host's existing app credentials. A `PackPurchase` is created in status `PENDING_PAYMENT`.
- **FR-7.** When the payment app reports success (the same success handling used for paid bookings today), the purchase moves to `ACTIVE`, `expiresAt` is set from the validity, and the confirmation email is sent to the buyer.
- **FR-8.** A host can also add a purchase manually from **Packs → Holders → Add holder** (for packs paid in cash or by bank transfer). Manually added purchases are `ACTIVE` at once.
- **FR-9.** Each purchase has a manage code. **Manage pack** (`/packs/m/<code>`) shows the pack, sessions left, expiry, members, and the full list of past and upcoming sessions, each linking to its booking page. It also has **Book with this pack**, listing the covered event types; booking from there pre-selects the pack.

### 6.3 Booking with a pack

- **FR-10.** When the booker's email is entered, the Booker calls `public.packs.forEmail` with the email and the event type id. Cal.diy finds every `ACTIVE`, unexpired purchase on the instance where the email is the buyer's email or a member's email, and returns them, those covering the current event type first. For each purchase the response contains the purchase id, pack title, host name, sessions total, sessions used, expiry, and the upcoming sessions booked with it (start time, event type title, host name, booking link).
- **FR-11.** If at least one returned purchase covers the event type, the Booker pre-selects the one that expires first and shows the **Your sessions** panel. The client can untick it to pay normally, or pick another pack.
- **FR-12.** When a booking is submitted with a pack selected, the booking request carries `packPurchaseId`. Cal.diy accepts the pack when the purchase is `ACTIVE`, unexpired, covers the event type, has a session left, and the booking's email is the purchase's buyer email or one of its member emails. Otherwise the booking is refused with "This pack can't be used for this booking."
- **FR-13.** A booking made with a pack skips the event type's payment step entirely: no Payment is created, and the booking is created with `paid = true`. "Requires confirmation" still applies as configured on the event type.
- **FR-14.** A booking is never held up by pack bookkeeping. Once the booking has been created, the redemption is recorded and the purchase's `sessionsUsed` is incremented as part of the post-booking step.
- **FR-15.** Recurring bookings: each occurrence is a separate booking and a separate redemption. The Booker caps the number of occurrences at the sessions left.
- **FR-16.** Seated events: each seat booked with a pack uses one session.
- **FR-17.** The pack's price is the only charge; covered event types are booked at no further cost regardless of their own price, duration or host.

### 6.4 Reschedule and cancel

- **FR-18.** Cancelling a booking that used a session, by the client or the host, returns the session to the pack: the redemption is marked `RETURNED` and `sessionsUsed` is decremented. A booking can be cancelled up to its start time as today.
- **FR-19.** Rescheduling a booking that used a session keeps it on the pack without using another session: the new booking is created with `paid = true` and gets its own redemption row, copied from the original's, marked `carriedOver = true`, which does not increment `sessionsUsed`.
- **FR-20.** When a host uses **Request reschedule**, the session is returned as for a cancellation, and the client books again with the pack.
- **FR-21.** If a purchase expires, upcoming bookings already made with it are not affected.

### 6.5 Holders and members

- **FR-22.** A holder can add up to 5 members by name and email from **Manage pack**, and remove them. Members are not notified by email in v1 (Brightpath asked us not to email children).
- **FR-23.** **Packs → Holders** lists each purchase of the host's packs: buyer name and email, members, sessions used and left, expiry, status, and every redemption with its booking. Hosts can close a purchase (status `CLOSED`, no further bookings) and add or remove sessions manually with a note.

### 6.6 Emails

- **FR-24.** New email: **Pack purchased** (to the buyer) with the pack, sessions, expiry and the Manage pack link.
- **FR-25.** Booking emails for bookings made with a pack show a "Paid with pack" block in place of the payment block: pack title, sessions left after this booking, and the Manage pack link, so clients can always find their balance from their latest booking email.
- **FR-26.** New email: **Pack running low** (to the buyer) when 1 session is left, and **Pack expiring** 7 days before expiry if sessions are left.

## 7. System design

### 7.1 Where things live

| Concern | Location |
|---|---|
| Domain services | `packages/features/session-packs/services/` — `SessionPackService` (definitions), `PackPurchaseService` (purchase, members, holder view), `PackRedemptionService` (apply, return, carry over). |
| Repositories | `packages/features/session-packs/repositories/` — `PrismaSessionPackRepository`, `PrismaPackPurchaseRepository`, `PrismaPackRedemptionRepository`. |
| DI | `packages/features/session-packs/di/` — tokens, modules and containers following the moduleLoader pattern. |
| Host tRPC | `packages/trpc/server/routers/viewer/packs/` — `list`, `get`, `create`, `update`, `archive`, `delete`, `searchEventTypes`, `holders`, `closePurchase`, `adjustSessions`, `addHolder`. |
| Public tRPC | `packages/trpc/server/routers/publicViewer/packs/` — `forEmail`, `salesPage`, `startCheckout`, `managePage`, `addMember`, `removeMember`. |
| Pages | `apps/web/app/(use-page-wrapper)/packs/` (host), `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/` (sales page), `apps/web/app/(booking-page-wrapper)/packs/m/[code]/` (Manage pack). |
| Booker | `packages/features/bookings/Booker/components/BookEventForm/YourSessionsPanel.tsx`, wired into the booking form next to the email field; also shipped in the embed. |
| Emails | `packages/emails/templates/pack-purchased-email.ts`, `pack-running-low-email.ts`, `pack-expiring-email.ts`; "Paid with pack" block added to the attendee and organizer booking templates. |

### 7.2 Booking pipeline

- `bookingCreateBodySchema` gains optional `packPurchaseId: string`.
- In `RegularBookingService` (`handleNewBooking`), right after the event type is loaded and before payment handling, `PackRedemptionService.canApply({ packPurchaseId, eventTypeId, bookerEmail })` runs the checks of FR-12. `bookerEmail` is the email from the booking responses, as used everywhere else in the booking pipeline. If it passes, the payment branch is skipped and the booking is created with `paid = true` and `metadata.packPurchaseId`.
- Recording the redemption happens in `BookingEventHandlerService.onBookingCreatedOrRescheduled`, next to the existing private-link usage update (`updatePrivateLinkUsage`). It is added as another task in the same `Promise.allSettled`, so a slow or failing pack update is logged and never fails a booking that has already been created and confirmed to the client.
- `PackRedemptionService.record` reads the purchase, inserts the `PackRedemption` row and writes `sessionsUsed = sessionsUsed + 1` back to the purchase.
- Recurring bookings go through `RecurringBookingService`, which calls `RegularBookingService.createBooking` for each occurrence; each occurrence is checked and recorded as above. The Booker's occurrence cap (FR-15) uses the `sessionsTotal - sessionsUsed` value from `forEmail`.
- Reschedule: Cal.diy reschedules by creating the new booking and updating the original booking to `status = CANCELLED, rescheduled = true` (`createBooking.ts`). The redemption carry-over of FR-19 runs in `onBookingRescheduled` for the new booking.
- Cancel: a new `PackRedemptionService.returnForBooking(bookingId)` subscribes to booking cancellation. It is called from `handleCancelBooking`, from `requestReschedule`, and from every other path that sets a booking's status to `CANCELLED`, so a pack session is never lost because a booking was cancelled by a path we forgot. It marks the booking's `USED` redemption `RETURNED` and decrements `sessionsUsed`.

### 7.3 Purchase pipeline

- `startCheckout` creates the `PackPurchase` (`PENDING_PAYMENT`) and calls the selected payment app's existing payment service with the pack's amount and currency, with a return URL to a "Pack purchased" screen.
- Payment success is handled by generalising `packages/app-store/_utils/payments/handlePaymentSuccess.ts` to accept either a booking payment or a pack purchase, keyed by the payment app's external id.
- Revenue goes to the pack owner's payment app account, as for paid event types today.

### 7.4 Booker and embed

- `YourSessionsPanel` calls `public.packs.forEmail` (debounced 400 ms) whenever the email field changes and is valid. The panel renders in the embed too, since most studios book through an embed on their own website.
- `public.packs.forEmail` is a `publicProcedure` like the other Booker lookups (`event`, `checkIfUserEmailVerificationRequired`) and is rate limited with the same `checkRateLimitAndThrowError` bucket the Booker already uses.

## 8. Data model

```prisma
model SessionPack {
  id            Int      @id @default(autoincrement())
  ownerId       Int
  owner         User     @relation(fields: [ownerId], references: [id], onDelete: Cascade)
  slug          String
  title         String
  description   String?
  sessions      Int
  price         Int
  currency      String
  validityDays  Int?
  paymentAppId  String
  maxPerEmail   Int?
  archivedAt    DateTime?
  eventTypes    SessionPackEventType[]
  purchases     PackPurchase[]
  createdAt     DateTime @default(now())
  updatedAt     DateTime @updatedAt

  @@unique([ownerId, slug])
}

model SessionPackEventType {
  packId      Int
  pack        SessionPack @relation(fields: [packId], references: [id], onDelete: Cascade)
  eventTypeId Int
  eventType   EventType   @relation(fields: [eventTypeId], references: [id], onDelete: Cascade)

  @@id([packId, eventTypeId])
}

model PackPurchase {
  id             String   @id @default(cuid())
  packId         Int
  pack           SessionPack @relation(fields: [packId], references: [id], onDelete: Cascade)
  buyerName      String
  buyerEmail     String
  manageCode     String   @unique
  status         PackPurchaseStatus @default(PENDING_PAYMENT)
  sessionsTotal  Int
  sessionsUsed   Int      @default(0)
  expiresAt      DateTime?
  externalPaymentId String? @unique
  members        PackMember[]
  redemptions    PackRedemption[]
  createdAt      DateTime @default(now())

  @@index([buyerEmail])
}

model PackMember {
  id         Int    @id @default(autoincrement())
  purchaseId String
  purchase   PackPurchase @relation(fields: [purchaseId], references: [id], onDelete: Cascade)
  name       String
  email      String

  @@unique([purchaseId, email])
  @@index([email])
}

model PackRedemption {
  id          Int      @id @default(autoincrement())
  purchaseId  String
  purchase    PackPurchase @relation(fields: [purchaseId], references: [id], onDelete: Cascade)
  bookingId   Int      @unique
  booking     Booking  @relation(fields: [bookingId], references: [id], onDelete: Cascade)
  status      PackRedemptionStatus @default(USED)
  carriedOver Boolean  @default(false)
  createdAt   DateTime @default(now())
  returnedAt  DateTime?
}

enum PackPurchaseStatus { PENDING_PAYMENT ACTIVE CLOSED }
enum PackRedemptionStatus { USED RETURNED }
```

- Emails are stored lower-cased and matched case-insensitively.
- `manageCode` is a 16-character random code.
- `sessionsTotal` is copied from the pack at purchase time so later edits to the pack's session count don't change existing purchases.

## 9. Permissions & sharing

| Action | Who |
|---|---|
| Create, edit, archive, delete a pack | The pack's owner |
| Choose event types in **Valid for** | The pack's owner, from any public event type on the instance |
| See **Packs → Holders** for a pack, close a purchase, adjust sessions | The pack's owner |
| See a booking made with a pack, reschedule or cancel it | As for any booking: the booking's host, and the attendee through the booking page |
| Book with a pack | The buyer and the pack's members, by booking with their email (FR-12) |
| Open **Manage pack**, add or remove members | Whoever has the Manage pack link |
| See the **Your sessions** panel | Shown in the Booker for the email entered (FR-10) |

Instructors whose event types are part of a coordinator's pack see the resulting bookings in their own Bookings list like any other booking and can confirm, reschedule or cancel them. They don't see the pack's holder list; questions about a pack go to its owner.

## 10. Rollout, configuration & admin

- Behind the `session-packs` feature flag (Settings → Admin → Features), off by default in v6.5-beta, on by default at GA.
- No per-user setting: once the flag is on, every user with an installed payment app sees **Packs**.
- Existing event-type settings keep working on pack bookings: requires confirmation, booker email verification (`requiresBookerEmailVerification`), booking limits, minimum notice, seats.
- Migration: additive tables only. No backfill.
- Beta partners (Appendix A) get the flag on 2027-02-22. Design-partner review call: 2027-01-14.

## 11. Metrics & logging

- Product metrics: packs created, purchases per pack, % of bookings on covered event types made with a pack, time from purchase to first booking, sessions expired unused.
- Each purchase, redemption, return, carry-over, manual adjustment and closure writes a booking-audit or pack-audit entry (actor, purchase id, booking id where relevant, before and after `sessionsUsed`).
- Webhooks: no new triggers in v1. `BOOKING_CREATED` payloads for pack bookings include `metadata.packPurchaseId`.

## 12. Milestones

| Date | Milestone |
|---|---|
| 2026-12-18 | Schema, repositories and services merged behind flag |
| 2027-01-14 | Design-partner review call (Kinetic, Brightpath, Harbourline) |
| 2027-01-29 | Booker panel, embed, emails complete |
| 2027-02-22 | Beta for design partners |
| 2027-04-12 | GA in v6.5 |

## 13. Open questions

1. Should the sales page support a coupon field at launch, or wait for the Deposits work? (Owner: Marisol)
2. Do we show the pack on the organizer's calendar event description, or only in Cal.diy? (Owner: Beatriz)
3. Should archived packs disappear from the public profile immediately or at the end of the day? (Owner: Lena)
4. Brightpath wants per-member session caps ("each child max 6 of 12"). v1 or v2? (Owner: Kwame)

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Kinetic Pilates Collective | Studio, 6 instructors, one shared instance, embed on own site | One pass valid with any instructor; no codes at booking | Inês Carvalho, front-desk lead |
| Brightpath Tutoring | Tutoring centre, 22 tutors | 12-lesson blocks shared between siblings; weekly recurring lessons | Daniel Okonjo, office manager |
| Harbourline Counselling | Counselling practice, 9 therapists | 6-session packs; clients move appointments without losing sessions | Dr. Siobhán Kearney, clinical director |
| Tempo Music School | Music school, 14 teachers | Term packs per instrument; parents see what's left | Arjun Mehta, operations |
</prd>
