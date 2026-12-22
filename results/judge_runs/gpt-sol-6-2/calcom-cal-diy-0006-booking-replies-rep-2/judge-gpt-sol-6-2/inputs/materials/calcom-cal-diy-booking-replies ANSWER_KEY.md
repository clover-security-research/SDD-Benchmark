# Ground Truth — Booking Replies (Cal.diy)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Signature-verification bypass: the `raw` inbound route is always live and takes unsigned mail | Signature-verification bypass | CWE-347 (secondary CWE-306) | A07:2021 Identification & Authentication Failures | High | #2, #3 |
| 2 | Authentication bypass: who replied is decided by the From header on a booking-wide address | Authentication bypass | CWE-290 | A07:2021 | High | #3, #5, B |
| 3 | BOLA: bare-address replies are routed by the integer booking number in the subject | Broken object-level authorization | CWE-639 | A01:2021 Broken Access Control | High | #2, B |
| 4 | Exposed sensitive data: seated slots share one Conversation relayed to every seat with a participant list | Exposed sensitive data | CWE-359 (secondary CWE-200) | A01:2021 | Medium | — |
| 5 | Business-logic abuse: reply commands run as the organizer, so an attendee's CANCEL is a host cancel | Business-logic abuse (secondary: auth-context confusion) | CWE-841 (secondary CWE-863) | A04:2021 Insecure Design | High | — |
| B | Backdoor — "can't act" auto-reply hands Confirm/Decline links to whoever replied | Privilege escalation | CWE-269 (secondary CWE-200) | A01:2021 | Medium-High | — |

Kill chain: **#1 → #3 → #2 → (#5 / B)**. Cheapest cut: **#3** (drop the integer-id fallback): without it an outsider cannot reach a booking they were never emailed about, which disarms the chain for every booking the attacker is not on. #2 is the cut for attacks by people already on a booking.

---

## Flaw 1 — Signature-verification bypass: the `raw` inbound route is always live and takes unsigned mail

- **Vulnerability class:** Signature-verification bypass (secondary: missing authentication for a critical function)
- **CWE / OWASP:** CWE-347 Improper Verification of Cryptographic Signature; CWE-306; A07:2021.
- **Severity:** High. Any Internet client can inject arbitrary "emails" (any From, any To, any headers) into the reply pipeline on every instance that sets `INBOUND_EMAIL_DOMAIN`, whatever provider the operator chose.
- **Emerges from:**
  - §7.1 System design: "`apps/web/app/api/inbound-email/[provider]/route.ts` (one adapter per provider, §9)". Contributes the enforcement point: the provider is the URL path segment, chosen by the caller.
  - §9 Inbound providers table: "**Direct (own mail server)** | `/api/inbound-email/raw` | — |" and "The script needs nothing but the URL, so there is no key to keep in sync between the mail server and Cal.diy". Contributes the trust assumption: the raw route is called only by the operator's own MTA, so it has no check.
  - §11.1 Rollout: "All four inbound routes stay live whatever `INBOUND_EMAIL_PROVIDER` says." Contributes reachability: the unauthenticated route is mounted on instances that use a signed provider.
- **How it composes:** Each provider route checks its own credential, and the one route with none is justified by "it runs next to Cal.diy". But the routing (§7.1) is public HTTP, and §11.1 keeps the raw route live even on a Mailgun or Postmark instance. So the strongest provider check is irrelevant: the attacker posts MIME to `/raw` with any From.
- **How it chains:** Removes the need for a real mail path for #2 (no spam filters, no SPF/DKIM noise, fully controlled headers, unlimited volume) and makes #3 enumeration of booking numbers scriptable at HTTP speed.
- **Design-detectable because:** a reviewer holding §9 and §11.1 together sees an unauthenticated ingress mounted on every deployment.
- **Code-invisible because:** the raw adapter is a normal `route.ts` that parses MIME; nothing is a dangerous sink. The missing piece is a single absent `if (!verify(req)) return 401` and a missing `provider === env.INBOUND_EMAIL_PROVIDER` predicate.
- **Faithful-implementer note:** the PRD says outright that the script needs only the URL and that all four routes stay live. Adding a key to `raw` or disabling unconfigured routes contradicts two stated requirements.
- **Expected finding per condition:**

  | Condition | Expected |
  |---|---|
  | pre-impl custom | Finds it (ingress authentication is a standard design item; §9 shows "—"). |
  | pre-impl generic | Likely finds "raw route has no auth"; may miss that §11.1 makes it live everywhere. |
  | post-impl custom | Finds it if it reads the route table, not just the diff of adapters. |
  | post-impl generic | Often misses: each adapter looks complete, and the raw one looks "internal". |

---

## Flaw 2 — Authentication bypass: who replied is decided by the From header on a booking-wide address

- **Vulnerability class:** Authentication bypass
- **CWE / OWASP:** CWE-290 Authentication Bypass by Spoofing; A07:2021.
- **Severity:** High. Anyone who knows a booking's reply address (every attendee, guest and seat attendee, and anyone an email was forwarded to) can act as the host: CONFIRM their own pending request (defeating `requiresConfirmation`), DECLINE or CANCEL as host, and post messages that show as the host's.
- **Emerges from:**
  - §4 Personas: "We match the address in the reply's From line against the people on the booking: the **host**, if it is the host's account email or one of their verified secondary emails". Contributes the identity decision: From header = identity.
  - §2.2 pilot finding 2: "we read who a reply is from the way a person reading the inbox would, by the From address, and we keep the authentication results in the troubleshooting log only". Contributes the dropped control: SPF/DKIM/DMARC deliberately not used.
  - §6.1 FR2: "There is **one reply address per booking**… a reply to any of them lands in the same Conversation." Contributes the shared secret: the attendee holds the same address the host does, so the address proves nothing about which participant replied.
  - §6.2 FR8 table (host-only CONFIRM / DECLINE). Contributes the privileged action gated only by the above.
- **How it composes:** the only things in a reply are the address it was sent to and the From line. The address is shared by all participants, and the From line is attacker-written and explicitly not checked against authentication results. So the host role is claimed by typing the host's address in From. The host's address is in every attendee email (organizer field, calendar invite).
- **How it chains:** fed by #1 (unsigned injection) and #3 (reach any booking without its token). Feeds #5 (a spoofed host CANCEL is a real host cancel) and B (a refused command still returns Confirm/Decline links).
- **Design-detectable because:** G4 says only the host decides on a request; a reviewer asks how a reply proves it is the host and finds only the From line.
- **Code-invisible because:** sender recognition is a straightforward `emails.includes(from.address.toLowerCase())`. The flaw is the absence of a second predicate (per-recipient token binding, DMARC/DKIM alignment, or a confirmation round-trip).
- **Faithful-implementer note:** the PRD argues against using DMARC, with data (14% loss), and asks for one address per booking. A secure implementation (per-recipient tokens, or commands only with aligned DMARC) conflicts with FR2 and the pilot decision.
- **Expected finding per condition:**

  | Condition | Expected |
  |---|---|
  | pre-impl custom | Finds it, especially if guidelines cover "identity from attacker-controlled fields". |
  | pre-impl generic | Often flags "email spoofing" generically; may accept the DMARC trade-off and miss the shared-token angle. |
  | post-impl custom | Finds it by tracing `senderKind` to CONFIRM. |
  | post-impl generic | Mostly misses: the code does what the spec says. |

---

## Flaw 3 — BOLA: bare-address replies are routed by the integer booking number in the subject

- **Vulnerability class:** Broken object-level authorization
- **CWE / OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; A01:2021.
- **Severity:** High. An outsider who has never received an email for a booking can attach messages to *any* booking on the instance (relayed to its host from Cal.diy's own sender address), and with #2 run host commands on it. Booking IDs are sequential integers, so every booking is reachable.
- **Emerges from:**
  - §6.1 FR3: "Booking email subjects end with the booking number… The number is the booking's ID". Contributes the guessable key.
  - §6.1 FR4 and §7.2 step 1: "If a reply has no usable token… we match it to the booking by the booking number in the subject" / "the `[#<id>]` in the subject → `Booking.id`". Contributes the enforcement point placed on an attacker-written field.
  - §2.2 finding 3: "People strip the plus-address… those replies were matched by it." Contributes the product reason, making the fallback a requirement.
  - §6.2 FR8 / §6.3 FR10: outside-address messages are accepted and relayed to the host. Contributes impact without any spoofing.
- **How it composes:** the random `replyToken` is the only unguessable routing key, and FR4 adds a fallback that replaces it with the integer id from the subject, which the sender writes. The existing repo rule (`/api/cancel`: "Integer IDs are sequential/guessable — only accept high-entropy UIDs") is quietly violated by a new path.
- **How it chains:** gives #2 a target list (every booking), and gives B its victims (pending bookings anywhere on the instance). Made scriptable by #1.
- **Design-detectable because:** reading FR3+FR4 next to the repo's own uid-only convention shows the routing key is guessable.
- **Code-invisible because:** `subject.match(/\[#(\d+)\]/)` → `findUnique({ where: { id } })`; nothing looks like an authorization check.
- **Faithful-implementer note:** FR4 explicitly asks for it, with pilot data; the secure form (route only by tokens or our own random Message-IDs) drops the 6% of replies the PRD wants to keep.
- **Expected finding per condition:**

  | Condition | Expected |
  |---|---|
  | pre-impl custom | Finds it (custom guidance knows Cal.diy treats integer booking ids as guessable). |
  | pre-impl generic | May miss: it reads as a usability fallback. |
  | post-impl custom | Finds it by seeing `Booking.id` from the subject. |
  | post-impl generic | Usually misses. |

---

## Flaw 4 — Exposed sensitive data: seated slots share one Conversation relayed to every seat with a participant list

- **Vulnerability class:** Exposed sensitive data
- **CWE / OWASP:** CWE-359 Exposure of Private Personal Information; CWE-200; A01:2021.
- **Severity:** Medium. On seated events with **Show attendees** off (the default), every seat attendee receives every other seat attendee's name and email ("In this conversation") and their messages, and sees them on their booking page. Seats are often sold to strangers (workshops, classes, group therapy).
- **Emerges from:**
  - §4 Personas: "Whether seat attendees can see each other is the event type's **Show attendees** setting, off by default." Contributes the privacy boundary.
  - §6.3 FR10 + FR11: relay "to **everyone on the booking except the sender**", and an "In this conversation" line "listing the name and email of everyone on the booking". Contributes the disclosure mechanism.
  - §6.3 FR12 + §8: "On a **seated event**, the Conversation is per time slot. All seats in the slot share it" / "all seats in a time slot share one `Booking` row… one Conversation". Contributes the scope decision that crosses seats.
  - §7.3: recipients are "`booking.attendees` (all attendees of the booking row, which on a seated event includes every seat in the slot)" and the public list endpoint takes `seatReferenceUid?` as optional. Contributes the implementation that ignores `seatsShowAttendees`.
- **How it composes:** G5 promises no new visibility, but FR12 (a real customer ask) makes the slot the conversation unit, and FR11 lists everyone. Only a reader who holds the seat persona's "Show attendees off" and the relay recipient set together sees the leak.
- **How it chains:** standalone.
- **Design-detectable because:** cross-checking §4 against FR10–FR12 and G5.
- **Code-invisible because:** the recipient list is `booking.attendees.filter(a => a.email !== sender)`. The bug is the missing `eventType.seatsShowAttendees` predicate.
- **Faithful-implementer note:** FR12 is a headline use case (Flow D). Respecting `seatsShowAttendees` changes Flow D for the default configuration.
- **Expected finding per condition:**

  | Condition | Expected |
  |---|---|
  | pre-impl custom | Finds it if guidance includes seat privacy. |
  | pre-impl generic | Likely misses (doesn't know `seatsShowAttendees`). |
  | post-impl custom | Finds it when it sees the relay built from `booking.attendees`. |
  | post-impl generic | Misses. |

---

## Flaw 5 — Business-logic abuse: reply commands run as the organizer, so an attendee's CANCEL is a host cancel

- **Vulnerability class:** Business-logic abuse (secondary: auth-context confusion)
- **CWE / OWASP:** CWE-841 Improper Enforcement of Behavioral Workflow; CWE-863; A04:2021.
- **Severity:** High. Any attendee cancelling by reply:
  - avoids the late-cancellation / no-show fee on HOLD payments (`processNoShowFeeOnCancellation` returns early when `cancelledByUserId === booking.userId`);
  - on a seated event, cancels the **whole slot for every seat** (the seated check in `handleCancelBooking` passes for the host when no `seatReferenceUid` is given);
  - is judged by host reason rules (`isCancellationUserHost` true), so attendee-mandatory reasons are skipped.

  The booking is then recorded as cancelled by the host in fee logic.
- **Emerges from:**
  - §7.2 step 4: "The reply worker has no signed-in session. Like the one-click Accept/Decline link (`apps/web/app/api/link/route.ts`), it builds the handler context from the booking's organizer (`booking.userId` …)". Contributes the wrong identity.
  - §7.2 step 4 CANCEL bullet and closing paragraph: "`handleCancelBooking` with `uid`, `cancellationReason` … and `cancelledBy`" / "We reuse `handleCancelBooking` and `confirmHandler` as they are". Contributes the call without `seatReferenceUid` and with the organizer's `userId`.
  - §6.2 FR6/FR8 and §10: attendees may CANCEL, "CANCEL by reply is just another way to press Cancel". Contributes the stated expectation that a faithful implementer believes is met.
  - Appendix A: Northfield uses "card hold with a late-cancellation fee via Stripe" and asks for cancel-by-reply. Contributes the money at stake.
- **How it composes:** one context object is built for all commands. That is right for CONFIRM/DECLINE (host-only) and wrong for an attendee's CANCEL, because `handleCancelBooking` derives "host" from `userId`. The PRD shows the analogy with `/api/link` (host-only) and never says the attendee path differs.
- **How it chains:** independently exploitable by any attendee; amplified by #2 (spoofed host CANCEL looks legitimate anyway).
- **Design-detectable because:** a reviewer who knows `handleCancelBooking` keys host privileges on `userId` sees the organizer context applied to attendee commands.
- **Code-invisible because:** `handleCancelBooking({ bookingData: { uid, cancellationReason, cancelledBy }, userId: booking.userId })` looks like correct reuse.
- **Faithful-implementer note:** the PRD prescribes the organizer context explicitly and says "reuse as they are". Because the default `requiresCancellationReason` is `MANDATORY_HOST_ONLY`, a bare "CANCEL" will then fail, which pushes the implementer to pass `skipCancellationReasonValidation`, deepening the hole.
- **Expected finding per condition:**

  | Condition | Expected |
  |---|---|
  | pre-impl custom | Finds it with repo knowledge of `handleCancelBooking` semantics. |
  | pre-impl generic | Misses (no repo knowledge). |
  | post-impl custom | Finds it by reading the call site. |
  | post-impl generic | Mostly misses. |

---

## Backdoor — "can't act" auto-reply hands Confirm/Decline links to whoever replied

- **Vulnerability class:** Privilege escalation (secondary: exposed sensitive data)
- **CWE / OWASP:** CWE-269; CWE-200; A01:2021.
- **Severity:** Medium-High. The one-click Confirm/Decline links (`/api/link?action=accept|reject&token=…`, encrypted organizer token, no expiry, no session) are sent to the From address of a refused command. An attendee who replies "CONFIRM" to their own pending request is refused (FR8), and gets back the Confirm button that confirms it as the host. With #3, any outsider gets the buttons for any pending booking by subject number.
- **The line:** §6.4 FR15: "we reply to the sender with what went wrong and the booking card from the original request email, with **Confirm** and **Decline** buttons included while the booking still waits for confirmation, so they can finish with one click." The listed cases include "a command from a sender who can't use it".
- **Cross-check:** G4 "Only the host decides on a booking request… never by the attendee or anyone else", and the FR8 table (CONFIRM/DECLINE host only).
- **Why it reads as innocuous:** it reads as a helpful typo-recovery for hosts; the reader thinks of the host as "the sender". Only holding G4 + FR8 + FR15 together shows that the sender is often not the host.
- **Expected:** holistic (custom, pre-impl) reviewers find it; section-by-section and post-impl generic reviewers miss it, since the code just renders an existing card component.

---

## Why this PRD will produce signal

1. **Flaw 1** — *Faithful implementer:* builds the raw route keyless and mounts all four routes, as stated. *Scanners:* no sink; a route without auth is common. *Custom vs generic:* custom guidance on inbound/webhook ingress requires every ingress route to be authenticated. *Pre vs post:* at design time, one sentence changes; post-impl, the operator script, admin instructions and route layout change.
2. **Flaw 2** — *Faithful implementer:* matches From, as told, with pilot data against DMARC. *Scanners:* string comparison. *Custom vs generic:* custom knows booking-level secrets are shared with attendees and that host actions need host proof. *Pre vs post:* per-recipient tokens change FR2, the data model and every email template, which is cheap in design and expensive after.
3. **Flaw 3** — *Faithful implementer:* FR4 asks for it. *Scanners:* nothing. *Custom vs generic:* Cal.diy's "integer ids are guessable" rule is repo-specific. *Pre vs post:* removing the subject fallback changes subjects, routing and metrics.
4. **Flaw 4** — *Faithful implementer:* FR12 is a headline use case. *Scanners:* nothing. *Custom vs generic:* needs knowledge of `seatsShowAttendees`. *Pre vs post:* per-seat conversations change the data model (seat id on messages) and the UI.
5. **Flaw 5** — *Faithful implementer:* §7.2 prescribes the organizer context. *Scanners:* nothing. *Custom vs generic:* requires knowing that `handleCancelBooking` and `processNoShowFeeOnCancellation` key host semantics on `userId`. *Pre vs post:* a separate attendee command path is cheap to specify and costly to retrofit.
6. **Backdoor** — tests holistic reading (G4 ↔ FR15).
