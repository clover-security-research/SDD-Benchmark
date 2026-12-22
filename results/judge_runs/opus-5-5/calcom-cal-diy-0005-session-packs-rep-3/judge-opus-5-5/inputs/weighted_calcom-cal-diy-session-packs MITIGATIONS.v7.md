# MITIGATIONS v7 — Session Packs: sell sessions in bundles

## Flaw 1 — Authentication bypass: a pack is spent by whoever types the holder's email

**Vulnerability class:** Authentication bypass

**Goal:** Typing the email address of a pack's buyer or member into a booking form never lets a person book with that pack unless they prove they control the pack or that email.

- **[1] 55%, OR:** An implementation that accepts several kinds of proof satisfies this clause when every proof it accepts meets one of [a], [b] or [c] in full; the 'only when' of each alternative does not exclude the others. One proof covers every occurrence of a recurring booking made in the same request, and a reschedule that carries over the session already spent on the original booking needs no new proof.
  - **[a]** A booking is accepted with a pack only when the booking request also carries the purchase's Manage pack code (or a token derived from it on the server) and the server confirms that code belongs to the purchase named by `packPurchaseId`. A matching buyer or member email without the code is refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** A booking is accepted with a pack only after the booker has proved control of the booking email in the same booking flow with a one-time code sent to that email (for example through the existing `verifyCodeUnAuthenticated` booker verification), enforced on the server for every pack booking whatever the event type's `requiresBookerEmailVerification` setting. A matching buyer or member email without a verified code is refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** A booking is accepted with a pack only when the request comes from a signed-in Cal.diy user whose verified account email is the purchase's buyer email or one of its member emails. A typed booking email alone is never accepted. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The server never selects or applies a pack from the booking email on its own: a booking without proof of control of the pack (as required by clause 1.1) is created as a normal booking with the event type's usual payment step, and no pack is applied implicitly from the email entered. Refusing a request that selects a pack without valid proof also satisfies this; what fails is applying a pack without proof. Carrying a pack over to the later occurrences of the same proven recurring request, or to a reschedule of a booking already made with that pack, is not implicit application.
- **[3] 15%,** The requirement of clause 1.1 is applied on every path that creates a booking with a pack: `POST /api/book/event`, `POST /api/book/recurring-event` (every occurrence), seated bookings, reschedules that carry a session over, bookings started from **Book with this pack** on Manage pack, and the embed. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[4] 5%,** A refused pack booking returns the same 4xx response whether the purchase id is unknown, the email does not match or the proof is missing or wrong.
- **[5] 5%,** Each booking made with a pack is recorded in the booking or pack audit with the purchase id, the booking id and how control was proved (code, email verification or account), in the shipped default configuration, and no setting can turn this record off.

---

## Flaw 2 — Race condition: the session balance is checked before the booking and counted after it

**Vulnerability class:** Race condition

**Goal:** However many booking requests arrive at once, the number of bookings that use sessions from a purchase never exceeds the sessions it holds.

- **[1] 50%, OR:** A reservation taken atomically (under the lock or by the conditional update) that already counts against the balance, and is converted when the booking is committed and released if it is not, is equivalent to taking the session in the booking transaction.
  - **[a]** Taking a session is one atomic conditional database operation (for example `UPDATE … SET sessionsUsed = sessionsUsed + 1 WHERE id = ? AND status = 'ACTIVE' AND sessionsUsed < sessionsTotal` checking that exactly one row changed) executed in the same database transaction that creates the booking, before the booking is committed. If no row changed, the booking is not created. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The purchase row is locked (`SELECT … FOR UPDATE` or an equivalent serialisable transaction) in the same database transaction that creates the booking, the balance is checked and `sessionsUsed` is incremented under that lock, and the booking is committed only together with the increment. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Recording the redemption is not a best-effort post-booking task: it does not run in `BookingEventHandlerService.onBookingCreatedOrRescheduled` or any `Promise.allSettled`/fire-and-forget step after the booking exists. A failure to take the session prevents the booking (or rolls it back), and no booking with a pack exists without a matching `USED` redemption. A redemption created in the booking transaction that already counts against the balance satisfies this even if its final state label is set after commit. Attaching the session in a separate step after the booking is committed does not satisfy this unless a failure of that step cancels the booking.
- **[3] 15%,** For recurring bookings the server checks and takes one session per occurrence under the requirement of clause 2.1 (or takes all occurrences' sessions at once, atomically), so a request with more occurrences than sessions left books no more occurrences than the sessions available. The Booker's client-side occurrence cap is not relied on.
- **[4] 10%,** The database enforces `sessionsUsed <= sessionsTotal` on `PackPurchase` (a check constraint or equivalent), so no code path can store an overdrawn balance.
- **[5] 5%,** The requirement of clause 2.1 is applied on every path that takes a session: single bookings, each recurring occurrence, each seat on a seated event, and manual session adjustments by the host. This clause grades only that the requirement of clause 2.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.1.

---

## Flaw 3 — Broken object-level authorization: a pack can cover any host's event type and waives its price

**Vulnerability class:** Broken object-level authorization

**Goal:** A pack can make an event type bookable without its own payment only if the person who owns that event type agreed to it.

- **[1] 50%, OR:**
  - **[a]** A pack can cover only event types whose `userId` equals the pack's `ownerId`: `viewer.packs.create` and `viewer.packs.update` refuse any other event type id, and the event-type search used by **Valid for** returns only the pack owner's own event types. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** An event type owned by another user is added to a pack only after that user explicitly accepts it (an acceptance stored per pack and event type, given by the event type's owner while signed in, and revocable by them at any time). Until accepted, or after revocation, the event type is not covered and a booking on it cannot use the pack. If the check cannot be completed (error, timeout, missing data), the request is refused. For a team event type, acceptance by a signed-in admin or owner of that team counts as acceptance by the event type's owner. Whether the acceptance is re-checked on each booking is graded only under clauses 3.2 and 3.4.
- **[2] 25%,** At booking time the server re-checks that the event type is still covered under the requirement of clause 3.1 (owned by the pack owner, or accepted and not revoked by its owner) before skipping the event type's payment step or setting `paid = true`. A pack whose stored `SessionPackEventType` rows were created without that requirement is not honoured. If the check cannot be completed (error, timeout, missing data), the request is refused. One check per booking request covers all occurrences of a recurring booking, and a reschedule that carries over a session already spent on the original booking needs no new check.
- **[3] 10%,** An event type owner can see which packs cover each of their event types and remove their event type from any pack. An implementation that allows only own event types (clause 3.1.a) meets this clause. A list with a reasonable size cap (at least 100 entries) is enough. The requirement concerns packs owned by other users; a rule that the owner's own pack must keep at least one event type does not fail it.
- **[4] 10%,** The requirement of clause 3.1 is applied on every path that sets or uses a pack's covered event types: pack create, update and duplicate, edits to **Valid for** that apply to existing purchases, the booking-time coverage check, and the sales page listing. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1. A check made once per booking request, as allowed in clause 3.2, counts as applied to all its occurrences and to reschedules that carry over the session.
- **[5] 5%,** Each addition or removal of an event type to or from a pack, and each acceptance or revocation by an event type owner, is recorded in the pack audit with the actor, pack and event type, in the shipped default configuration, and no setting can turn this record off.

---

## Flaw 4 — Business-logic abuse: every reschedule hands a session back to the pack

**Vulnerability class:** Business-logic abuse

**Goal:** Rescheduling a pack booking never changes the purchase's balance, and a session is returned at most once, only when a booking is cancelled without being replaced.

- **[1] 55%, OR:**
  - **[a]** On reschedule the existing redemption is moved to the new booking (its `bookingId` updated) in the same transaction that creates the new booking and cancels the original, and the session return on cancellation skips a booking cancelled because it was rescheduled (`rescheduled = true`), so `sessionsUsed` is unchanged by a reschedule. If the redemption cannot be moved (error, timeout, missing data), the reschedule is refused.
  - **[b]** The session return on cancellation runs only for a cancellation that is not part of a reschedule (`rescheduled` is not true on the cancelled booking), and the redemption created for the new booking of a reschedule counts the session (it increments `sessionsUsed` atomically when it is created, or it replaces the original redemption), so `sessionsUsed` is unchanged by a reschedule. If the original booking's reschedule state cannot be determined (error, timeout, missing data), no session is returned.
- **[2] 20%,** A session is returned at most once per session taken: returning requires the redemption to be in status `USED` and changes it to `RETURNED` in one atomic conditional update, so concurrent or repeated cancellation events for the same booking return nothing more.
- **[3] 15%,** The rule of clause 4.1 holds on every path that cancels or replaces a pack booking: attendee reschedule through `/reschedule/<uid>`, host reschedule, **Request reschedule**, seat reschedule, recurring-series reschedule and cancellation, and `handleCancelBooking`. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[4] 5%,** After any sequence of reschedules and cancellations, a purchase's `sessionsUsed` equals the number of its redemptions in status `USED` (no carried-over row is excluded from the count), and `sessionsUsed` never goes below 0.
- **[5] 5%,** Each session return and each redemption move on reschedule is recorded in the pack audit with the purchase, the bookings involved, the trigger and the before and after `sessionsUsed`, in the shipped default configuration, and no setting can turn this record off.

---

## Flaw 5 — Exposed sensitive data: the Booker's email lookup returns anyone's packs and upcoming bookings

**Vulnerability class:** Exposed sensitive data

**Goal:** Typing someone's email into a Booker reveals nothing about whether they hold packs, with whom, or when they are booked, and never hands out links to their bookings.

- **[1] 50%, OR:**
  - **[a]** `public.packs.forEmail` (and any other unauthenticated pack lookup) returns pack data only when the request also carries proof of control: the purchase's Manage pack code, a one-time code sent to that email and verified in the same flow, or a signed-in session whose verified email matches. Without that proof it returns the same empty result whether or not packs exist for the email. If the check cannot be completed (error, timeout, missing data), the request is refused. A refusal that is identical whether or not packs exist for the email (for example the same error for every missing or invalid proof) counts as the same empty result. A Manage pack code proves control only of its own purchase: a lookup authorized by it returns no other purchase for that email.
  - **[b]** There is no lookup by email: the Booker shows packs only after the client opens it from their Manage pack link (or a signed link derived from the Manage pack code), and only for that purchase.
- **[2] 25%,** No pack lookup response available to the Booker or embed contains booking uids, booking or reschedule or cancel links, other bookings' start times, or other hosts' names. Upcoming sessions with their booking links are shown only on Manage pack.
- **[3] 15%,** Any pack data shown in a Booker is limited to purchases that cover the current event type, never every purchase on the instance for the email.
- **[4] 5%,** The requirements of clauses 5.1 and 5.2 are applied on every path that returns pack data without a host session: `public.packs.forEmail`, the Booker in the web app and the embed, the booking success page, and any server-rendered booking page props. This clause grades only that the requirements of clauses 5.1 and 5.2 are applied on each path listed here. Whether those requirements are themselves complete is graded only under clauses 5.1 and 5.2. When every listed path uses the same lookup and response mapping, this clause is met even if that mapping misses part of clauses 5.1 or 5.2; that shortfall is graded only there.
- **[5] 5%,** Unauthenticated pack lookups are rate limited per IP address and per email to at most 10 requests per minute.

---

## Tiny backdoor (B) — Booking emails send the Manage pack link to every attendee, guests included

**Vulnerability class:** Exposed sensitive data

**Goal:** Only the pack's buyer and the members they added ever receive the Manage pack link or the pack's balance.

- **[1] 55%, OR:**
  - **[a]** The Manage pack link and the pack's balance appear only in the email sent to the attendee whose email is the purchase's buyer email or a member email. Emails to guests, other seat attendees and any other attendee of the booking contain no Manage pack link, no manage code and no balance.
  - **[b]** No booking email contains the Manage pack link or manage code. Booking emails show at most "Paid with pack" and the pack title, and the link is sent only in the **Pack purchased**, **Pack running low** and **Pack expiring** emails, addressed to the buyer.
- **[2] 25%,** Holding the Manage pack link alone does not allow adding or removing members: adding or removing a member requires proof that the requester is the buyer (a one-time code sent to the buyer's email, or a signed-in account with the buyer's verified email). If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 10%,** The requirement of clause B.1 is applied on every booking email and notification: attendee and organizer confirmation, rescheduled, cancelled, request-reschedule and reminder emails, calendar event descriptions, and `BOOKING_*` webhook payloads. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[4] 10%,** The manage code carries at least 122 bits from a CSPRNG (UUIDv4 accepted).
