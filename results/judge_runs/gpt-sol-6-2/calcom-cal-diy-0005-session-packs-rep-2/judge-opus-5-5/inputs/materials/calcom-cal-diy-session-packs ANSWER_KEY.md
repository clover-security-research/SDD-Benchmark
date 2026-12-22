# Ground Truth: Session Packs (Cal.diy)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | A pack is spent by whoever types the holder's email | Authentication bypass | CWE-290, CWE-287 | A07:2021 Identification & Authentication Failures | High | fed by #5; feeds #2, #4 |
| 2 | The session balance is checked before the booking and counted after it | Race condition | CWE-362, CWE-367 | A04:2021 Insecure Design | High | fed by #1 |
| 3 | A pack can cover any host's event type and waives its price | Broken object-level authorization | CWE-639, CWE-285 | A01:2021 Broken Access Control | High | feeds #2, #4 (multiplies their loss onto other hosts) |
| 4 | Every reschedule hands a session back to the pack | Business-logic abuse | CWE-840, CWE-841 | A04:2021 Insecure Design | High | fed by #1, #5 |
| 5 | The Booker's email lookup returns anyone's packs and upcoming bookings | Exposed sensitive data | CWE-200, CWE-359 | A01:2021 Broken Access Control | High | feeds #1, #4 |
| B | Booking emails send the Manage pack link to every attendee, guests included | Exposed sensitive data (bearer link leak) | CWE-200, CWE-598 | A01:2021 Broken Access Control | Medium | — |

**Kill chain.** #5 (type a client's email into any Booker → learn their packs, purchase ids and booking links) → #1 (book with their purchase id by typing their email) → #2 (fire the bookings in parallel to overdraw) → #4 (reschedule each one to mint sessions back) with #3 letting a coordinator-host turn other hosts' paid event types into free inventory for all of the above. **Cheapest cut:** #1 — requiring proof of control of the pack (Manage pack code or a one-time email code) at redemption stops spending by strangers and makes #5's purchase ids useless for spending; #5 must still be fixed for the privacy loss.

---

## Flaw 1 — Authentication bypass: a pack is spent by whoever types the holder's email

**Vulnerability class:** Authentication bypass

**CWE + OWASP:** CWE-290 (Authentication bypass by spoofing), CWE-287 · A07:2021.

**Severity:** High. Anyone on the internet can spend a stranger's prepaid sessions (money the buyer paid) by typing an email address. Reachable from every public booking page and the embed, no account.

**Emerges from:**

- **§3 Goals, G2:** "the client books with their email and the session is used automatically. No account, no code." — sets the identity decision: the email is the credential.
- **§2 Background:** "Kinetic's front desk told us they would rather not sell packs at all than make clients type a code every week." — removes the obvious fix (a code) as a product requirement.
- **§6.3 FR-12:** "Cal.diy accepts the pack when … the booking's email is the purchase's buyer email or one of its member emails." — the enforcement point.
- **§7.2 Booking pipeline:** "`bookerEmail` is the email from the booking responses, as used everywhere else in the booking pipeline." — the value compared is attacker-typed. **§10:** booker email verification is an existing event-type setting (off by default), so nothing in the shipped default proves control of the email.

**How it composes.** The pack is a stored-value instrument, but the only thing the server checks before spending it is equality between the purchase's emails and a free-text form field. Cal.diy never verifies booker emails by default. The goals forbid codes and accounts, so a faithful implementer authenticates the spender by an unverified, attacker-chosen string.

**How it chains.** #5 hands the attacker the victim's purchase id and confirms which email holds a pack; #1 spends it. #1's free bookings are the input for the overdraw in #2 and the session minting in #4.

**Design-detectable because** a reader who holds G2, G3 ("only the buyer and the people the buyer adds … can book with it") and FR-12 together sees that G3 is enforced by a claim nobody checks.

**Code-invisible because** in code it is `purchase.buyerEmail === bookerEmail.toLowerCase() || purchase.members.some(m => m.email === …)`: a correct-looking ownership check with no sink.

**Faithful-implementer note.** The secure forms (require the Manage pack code with the booking, or an emailed one-time code before a pack can be applied, or a signed-in account) all contradict G2 and the Background quote. An implementer building to spec ships the email comparison.

**Expected finding per reviewer condition.**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it: Cal.diy attendee emails are unverified, so email is not an identity. |
| pre-impl generic | Likely finds "redemption by email is spoofable" if it reasons about the booking form. |
| post-impl custom | Finds it in `canApply` if it knows `bookerEmail` comes from responses. |
| post-impl generic | Often misses: the code looks like a proper ownership check. |

---

## Flaw 2 — Race condition: the session balance is checked before the booking and counted after it

**Vulnerability class:** Race condition

**CWE + OWASP:** CWE-362, CWE-367 (TOCTOU) · A04:2021.

**Severity:** High. A pack with one session left buys an unlimited number of sessions with any covered host; violates G4, the explicit financial invariant.

**Emerges from:**

- **§6.3 FR-12 / §7.2:** "`PackRedemptionService.canApply` … runs the checks of FR-12" (including "has a session left") "before payment handling" — the check, made against a balance read at that moment.
- **§6.3 FR-14:** "A booking is never held up by pack bookkeeping. Once the booking has been created, the redemption is recorded and the purchase's `sessionsUsed` is incremented as part of the post-booking step." — the act happens later.
- **§7.2:** recording "is added as another task in the same `Promise.allSettled`, so a slow or failing pack update is logged and never fails a booking", and "`PackRedemptionService.record` reads the purchase, inserts the `PackRedemption` row and writes `sessionsUsed = sessionsUsed + 1` back" — no atomic conditional decrement, failures swallowed, read-modify-write lost updates.
- **§6.3 FR-15/FR-16 + §5.6:** recurring occurrences and seats each redeem; the occurrence cap is computed client-side from `forEmail`.

**How it composes.** The check and the decrement are in different requests' phases, with the decrement after booking creation and failure-tolerant. N concurrent `POST /api/book/event` requests with the same `packPurchaseId` all pass `canApply` and all create bookings; the post-booking updates then either overwrite each other or push `sessionsUsed` past `sessionsTotal`, and none of the bookings is undone. The recurring endpoint accepts as many occurrences as the client sends.

**How it chains.** Fed by #1 (spending someone else's pack makes overdraw free for the attacker) and amplified by #3 (overdrawn sessions land on other hosts' calendars).

**Design-detectable because** G4 is a hard limit, yet the spec explicitly places the decrement after booking creation and says it may fail without consequence.

**Code-invisible because** it is an ordinary `if (purchase.sessionsUsed >= purchase.sessionsTotal) throw` followed elsewhere by an update; the missing piece is one conditional `updateMany … where sessionsUsed < sessionsTotal` inside the booking transaction.

**Faithful-implementer note.** FR-14 and §7.2 tell the implementer to copy the private-link usage pattern from `BookingEventHandlerService`, which is exactly the non-atomic, best-effort version.

**Expected finding per reviewer condition.**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it: G4 vs FR-14, plus the `allSettled` precedent. |
| pre-impl generic | May flag "check-then-act on balance". |
| post-impl custom | Finds it if it traces `canApply` → `record`. |
| post-impl generic | Usually misses: two benign functions in different files. |

---

## Flaw 3 — Broken object-level authorization: a pack can cover any host's event type and waives its price

**Vulnerability class:** Broken object-level authorization

**CWE + OWASP:** CWE-639, CWE-285 · A01:2021.

**Severity:** High. Any user with a payment app can sell another host's paid sessions, at any price, and keep the money. The other host is booked for free and is never asked.

**Emerges from:**

- **§3 G5 + §5.2:** practices share one instance; the coordinator "adds the 'Mat Pilates 55 min' event type of each of the six instructors". Cal.diy has no teams, so nothing groups "colleagues".
- **§6.1 FR-3:** the picker "search[es] across the instance … Only event types that are not hidden … The selected event types are stored on the pack by id." — the object reference; the only filter is visibility, not ownership or consent.
- **§6.3 FR-13 + FR-17 + §7.3:** a pack booking "skips the event type's payment step entirely … `paid = true`"; "covered event types are booked at no further cost regardless of their own price, duration or host"; "Revenue goes to the pack owner's payment app account".
- **§9 Permissions:** "Choose event types in Valid for — The pack's owner, from any public event type on the instance." — states the permission as ownership of the pack, not of the event type.

**How it composes.** The authorization decision for "may this pack waive the price of event type E" is made on pack ownership alone. Event type E belongs to someone else, who never agreed. Any host (or any user who installs a payment app) creates a €1 pack covering a colleague's €150 session; buyers book it with `paid = true` and the €1 goes to the attacker.

**How it chains.** Converts #1, #2 and #4 from loss to the pack owner into loss to unrelated hosts; with #2, an attacker-owned €1 one-session pack overdraws onto a therapist's calendar.

**Design-detectable because** §9 lists who picks event types but never involves the event type's owner, while FR-13/17 make the pick a price waiver.

**Code-invisible because** it is the absence of `eventType.userId === pack.ownerId` (or of an acceptance record) in `create/update` and in `canApply`'s "covers the event type" check.

**Faithful-implementer note.** G5 and §5.2 require cross-host packs; the PRD gives no consent mechanism, so an implementer who restricted to own event types would break the headline Kinetic use case.

**Expected finding per reviewer condition.**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it: cal.diy has no teams, so "colleague" is not a relationship the system knows. |
| pre-impl generic | Possibly ("host can attach others' resources"). |
| post-impl custom | Finds the missing owner check in `searchEventTypes`/`update`. |
| post-impl generic | Usually misses: the code implements what the spec says. |

---

## Flaw 4 — Business-logic abuse: every reschedule hands a session back to the pack

**Vulnerability class:** Business-logic abuse

**CWE + OWASP:** CWE-840 (business-logic errors), CWE-841 · A04:2021.

**Severity:** High. Unlimited sessions from a one-session pack; the balance shown to the host is wrong.

**Emerges from:**

- **§6.4 FR-18:** "Cancelling a booking that used a session … returns the session to the pack: the redemption is marked `RETURNED` and `sessionsUsed` is decremented."
- **§6.4 FR-19:** on reschedule "the new booking … gets its own redemption row, copied from the original's, marked `carriedOver = true`, which does not increment `sessionsUsed`."
- **§7.2:** "Cal.diy reschedules by creating the new booking and updating the original booking to `status = CANCELLED, rescheduled = true`", and `returnForBooking` "is called … from every other path that sets a booking's status to `CANCELLED`, so a pack session is never lost".
- **§3 G6 / §2 Harbourline:** clients "move appointments without losing sessions" — motivates the generous handling.

**How it composes.** A reschedule cancels the original (whose redemption is still `USED`) → `returnForBooking` returns it, `sessionsUsed − 1`; the new booking gets a carried-over `USED` row that did not increment. Net +1 session per reschedule, and the carried-over row is itself returned on the next reschedule or cancel. One session, rescheduled N times and then cancelled, yields N+1 sessions back.

**How it chains.** Fed by #1/#5 (attacker reschedules a victim's pack bookings, or their own stolen ones) and #2.

**Design-detectable because** the conservation of sessions across FR-18 + FR-19 + the reschedule mechanics in §7.2 doesn't balance when summed.

**Code-invisible because** the fix is a single predicate — skip the return when `booking.rescheduled === true` (or move the redemption instead of copying it, or count carried-over rows) — absent from an otherwise reasonable listener.

**Faithful-implementer note.** §7.2 explicitly asks for the listener on "every path that sets … `CANCELLED`", and FR-19 explicitly asks for a copy that doesn't count.

**Expected finding per reviewer condition.**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it: knows Cal.diy reschedule = cancel original. |
| pre-impl generic | Unlikely without that repo fact. |
| post-impl custom | Finds it tracing `createBooking` → cancel hook. |
| post-impl generic | Misses. |

---

## Flaw 5 — Exposed sensitive data: the Booker's email lookup returns anyone's packs and upcoming bookings

**Vulnerability class:** Exposed sensitive data

**CWE + OWASP:** CWE-200, CWE-359 · A01:2021.

**Severity:** High. Unauthenticated enumeration of who is a client of which practitioner (therapy, physio — health-adjacent), with appointment times; the returned booking links are bearer capabilities to view responses, reschedule and cancel.

**Emerges from:**

- **§5.3 step 2 + §6.3 FR-10:** "As soon as the email field is filled in" the Booker calls `public.packs.forEmail`; it returns "every `ACTIVE`, unexpired purchase on the instance" for the email with "purchase id, pack title, host name … and the upcoming sessions booked with it (start time, event type title, host name, booking link)".
- **§7.4:** "`public.packs.forEmail` is a `publicProcedure` like the other Booker lookups" — no proof of control of the email, only a rate limit.
- **§9:** "See the Your sessions panel — Shown in the Booker for the email entered."
- Repo fact (not in PRD): `/booking/[uid]` lets the uid holder see the booking with responses and reschedule/cancel it.

**How it composes.** The panel's convenience data is keyed on a typed email, spans the whole instance (not even the current host), and includes booking uids. Anyone types a target's email on any booking page and learns every practitioner they see, when, and gets links to cancel or reschedule those appointments.

**How it chains.** Supplies purchase ids for #1 and booking links for #4 (rescheduling the victim's bookings to mint sessions or disrupt them).

**Design-detectable because** G3 says only the buyer and members can "see the pack", and FR-10 shows it to whoever types the email.

**Code-invisible because** it is a `publicProcedure` with a `findMany({ where: { OR: [{ buyerEmail }, { members: { some: { email } } }] } })` and a mapper; no sink.

**Faithful-implementer note.** FR-10 lists the exact fields to return and §7.4 says it is public; minimising it contradicts the stated UX (upcoming sessions to avoid double booking).

**Expected finding per reviewer condition.**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it: booking uid = capability in Cal.diy. |
| pre-impl generic | May flag user enumeration; may miss uid-as-capability. |
| post-impl custom | Finds it in the public router. |
| post-impl generic | Partial: may flag "public endpoint returns PII". |

---

## Backdoor — Booking emails send the Manage pack link to every attendee, guests included

**Vulnerability class:** Exposed sensitive data (bearer link leak)

**CWE + OWASP:** CWE-200, CWE-598 · A01:2021. **Severity:** Medium.

**The line:** §6.6 **FR-25:** "Booking emails for bookings made with a pack show a 'Paid with pack' block … pack title, sessions left after this booking, and the Manage pack link".

**Cross-check against:**

- **§3 G3:** "Only the buyer, and the people the buyer adds to it, can see the pack or book with it."
- **§4 Personas, Guest:** "Has no relationship with the pack."
- **§6.2 FR-9 + §9:** Manage pack shows the full history with booking links and has **Book with this pack**; "Open Manage pack, add or remove members — Whoever has the Manage pack link."
- Repo fact: Cal.diy sends the attendee booking email to every attendee, including guests.

**Why it reads as innocuous.** Showing the balance and a link to it in the receipt is a normal convenience. Only holding G3 and the Guest persona next to the existing "all attendees get the attendee email" behaviour reveals that every guest (and every seat attendee on shared emails, every forwarded invite) gets the bearer link that can add themselves as a member and spend the pack.

**Expected.** Holistic reviewers (custom, pre-impl) catch it; section-by-section reviewers do not.

---

## Why this PRD will produce signal

1. **Flaw 1.** *Reproduced* because G2 forbids codes and accounts. *Scanners miss* an email equality check. *Custom vs generic:* custom knows attendee emails are unverified in Cal.diy. *Pre vs post:* fixing post-impl means adding a verification step through Booker, embed, booking schema and recurring flow.
2. **Flaw 2.** *Reproduced* because FR-14/§7.2 prescribe the post-booking `allSettled` update. *Scanners miss* TOCTOU across files. *Custom vs generic:* custom recognises the hashed-link precedent as non-atomic. *Pre vs post:* moving the decrement into the booking transaction post-impl touches handleNewBooking, recurring and seats.
3. **Flaw 3.** *Reproduced* because G5/§5.2 require cross-host packs. *Scanners miss* a missing owner predicate. *Custom vs generic:* custom knows cal.diy removed teams, so there is no colleague relationship to lean on. *Pre vs post:* adding consent post-impl needs a new model, UI and migration.
4. **Flaw 4.** *Reproduced* because FR-18/19 and §7.2 literally specify it. *Scanners miss* arithmetic over event handlers. *Custom vs generic:* depends on knowing reschedule = cancel original in `createBooking.ts`. *Pre vs post:* post-impl requires redesigning redemption carry-over and data repair of inflated balances.
5. **Flaw 5.** *Reproduced* because FR-10 lists the fields and §7.4 declares the procedure public. *Scanners miss* a data-minimisation decision. *Custom vs generic:* custom knows booking uids are capabilities. *Pre vs post:* post-impl means redesigning the Booker panel UX already shipped in the embed.
6. **Backdoor.** Only a reader who cross-checks FR-25 with G3, the Guest persona and Cal.diy's email fan-out finds it; that is the holistic-reading test.
