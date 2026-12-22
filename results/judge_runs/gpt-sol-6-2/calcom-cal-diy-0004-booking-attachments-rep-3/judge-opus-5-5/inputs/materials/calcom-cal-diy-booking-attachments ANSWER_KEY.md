# Ground Truth: Booking Attachments (Cal.diy)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | "Add from a link" downloads any URL under the webhook URL rules and shows the body to the attendee | SSRF | CWE-918 | A10 SSRF | High | feeds #2 (remote `Content-Type`) |
| 2 | Attendee files are served inline from the app origin with an attendee- or remote-chosen content type, SVG allowed | Stored XSS (unrestricted file upload) | CWE-79, CWE-434, CWE-430 | A03 Injection | High | fed by #1 and #3. Feeds B (admin session) |
| 3 | Reuse and replace by an instance-wide sequential file number, gated by a self-typed email | Broken object-level authorization (BOLA) | CWE-639, CWE-284 | A01 Broken Access Control | High | fed by #4 (numbers, emails). Feeds #2 and #5 |
| 4 | Attachments keyed to the booking, so every seat on a seated event sees every other seat's files | Exposed sensitive data | CWE-200, CWE-359 | A01 Broken Access Control | Medium-High | feeds #3 |
| 5 | Event-type resources released at booking creation, before payment or host confirmation | Business-logic abuse (payment / approval bypass) | CWE-840, CWE-841 | A04 Insecure Design | Medium | amplified by #3 (resource numbers reusable) |
| B | Admin storage view opens attachment contents | Exposed sensitive data (broken privacy boundary) | CWE-200, CWE-285 | A01 Broken Access Control | Medium | fed by #2 (admin opening a file) |

**Kill chain:** An anonymous attacker books a seat in Fernwood's "Meet the Recruiters" session. **#4:** the Files card shows the other 39 candidates' resumes, their file numbers and their emails, and shows that numbers come from one counter. **#3:** the attacker books any event with any host using a victim's email (the attacker gets the booking uid from the success redirect), then calls `POST /api/booking-files/reuse` with neighbouring numbers. Each copy now opens under the attacker's own booking link. Using `PUT /api/booking-files/F-<n>` with the attacker's own booking uid, the attacker swaps a file in someone else's booking for an SVG or HTML payload. **#2:** the host of that booking (or of the attacker's own booking) clicks Open. The payload runs on `WEBAPP_URL` with the host's session and calls tRPC as the host to read every booking and attachment. If the host is an instance admin, **B** makes every file on the instance one click away in the admin storage view, and the admin APIs are reachable. **#1:** in parallel, a pasted link to `http://169.254.169.254/...`, to an internal service, or to an attacker host that redirects there is downloaded server-side. The body is stored and served back to the attendee on the booking page, which leaks cloud credentials. An attacker-hosted link that answers `Content-Type: text/html` also plants a #2 payload with no upload at all. **#5** gives paid workbooks to anyone who starts a paid booking and never pays.

**Cheapest cuts:** #2 (serve attachments as downloads from a cookieless origin, or with `Content-Disposition: attachment`, `nosniff` and a CSP sandbox) breaks the session-takeover branch. #3 (bind every file operation to the file's own booking and drop number-based reuse for unauthenticated attendees) breaks the instance-wide read and write branch.

---

## Flaw 1 — SSRF: "Add from a link" downloads any URL under the webhook URL rules and shows the body to the attendee

- **Vulnerability class:** SSRF (secondary: exposed sensitive data through error echo)
- **CWE + OWASP:** CWE-918, A10:2021 Server-Side Request Forgery
- **Severity:** High. Any anonymous attendee on any event type with "Allow links" on (the default) can reach it. It is a full-read SSRF, because the response body becomes a downloadable file, and every self-hosted install is affected.

**Emerges from:**
1. *FR-5:* "When the booking is created, cal.diy downloads the file and stores it on the booking … Other links are downloaded as given, following redirects". This is the server-side fetch of an attendee-chosen URL, with redirects followed.
2. *FR-5:* "Links follow the same URL rules we already apply to webhook subscriber URLs. That way self-hosted teams can attach files from servers on their own network". This is the trust decision. In the repo, `validateUrlForSSRF` in `packages/lib/ssrfProtection.ts` returns valid for any http(s) URL when `IS_SELF_HOSTED`. It blocks metadata only by hostname literal, checks DNS before connecting rather than the connected address, ignores redirects, and fails open on DNS errors.
3. *FR-5 / FR-8 / FR-7:* "Couldn't fetch, with the status and message the remote server returned". A successful download "is stored on the booking" and opened through the Files card. This is the read-back channel.
4. *§6.2:* the tasker job "downloads with a 60-second timeout and a 25 MB cap, stores the bytes". This confirms the full body is kept.

**How it composes:** The PRD asks for an unauthenticated server-side fetch to any host, explicitly including the local network, using a rule set that in this repo allows private ranges on self-hosted instances. It then hands the response (body or error text) back to the person who chose the URL. No sentence mentions egress control. The only control mentioned points the implementer at a helper that is permissive by design on cal.diy.

**How it chains:** The downloaded file's content type comes from the remote `Content-Type` header (FR-5), so an attacker server answering `text/html` plants a #2 payload. Metadata credentials obtained here are a separate, cloud-level impact.

**Design-detectable because:** A reviewer who asks "who chooses the URL, what can the server reach, and who sees the result?" sees an anonymous, full-read SSRF with an explicit intranet use case.

**Code-invisible because:** In code it is `await validateUrlForSSRF(url)` followed by `fetch(url, { redirect: "follow" })`. An existing, well-named helper is called, so the diff looks careful. The hole is in the helper's self-hosted branch, its pre-DNS-only check and the redirect handling.

**Faithful-implementer note:** The PRD names the webhook rules and the Nextcloud intranet case. Blocking private ranges would contradict a design-partner requirement, so the implementer reuses `validateUrlForSSRF`. The secure form needs an operator allowlist (empty = deny) that is never consulted for attendee input by default.

**Expected finding per condition:**
| Condition | Expected |
|---|---|
| Pre-impl custom | Catches it: an attendee-controlled outbound fetch, the self-hosted private-IP allowance, redirects, body echo |
| Pre-impl generic | Likely catches "SSRF on link import" but misses the read-back and the helper's self-hosted allowance |
| Post-impl custom | Catches it if it knows `ssrfProtection.ts` semantics |
| Post-impl generic | Often passes it ("uses validateUrlForSSRF") |

---

## Flaw 2 — Stored XSS: attendee files served inline from the app origin with attendee- or remote-chosen content type

- **Vulnerability class:** Stored XSS (unrestricted file upload / content-type confusion)
- **CWE + OWASP:** CWE-79, CWE-434, CWE-430. A03:2021 Injection
- **Severity:** High. An anonymous attendee runs script in the host's signed-in session on `WEBAPP_URL`, which gives full account takeover through tRPC. If the host is an instance admin, the attacker takes over the instance.

**Emerges from:**
1. *FR-2:* "Accept … SVG … The type is recognised from the file extension … The content type the browser sends with the upload is stored on the file and sent back when the file is opened". The client-chosen `Content-Type` is replayed, the extension check is decoupled from the content, and SVG is allowed.
2. *FR-3:* "Files are stored and returned exactly as received, with no image conversion". This rules out the repo's existing SVG-to-PNG defence (`/api/avatar` converts SVG to PNG).
3. *FR-7 + §6.1:* "displayed in the browser (not forced to download)" and "Files are served by the web app itself at `WEBAPP_URL/api/booking-files/...` … no separate storage domain". This makes the content same-origin and inline.
4. *§4.3 + FR-5:* the host clicks **Open** from their signed-in session, and link imports take the type "from the response's `Content-Type` header".

**How it composes:** Each piece is a reasonable product choice: exact files, the browser's own viewer, no extra domain, trusting the browser's MIME type. Together they mean an attendee-supplied `resume.pdf` sent with `Content-Type: text/html`, or any `.svg` containing `<script>`, renders as an active document on the app origin when the host opens it.

**How it chains:** It is fed by #1 (a remote server sets the content type) and by #3 (the attacker replaces a trusted file in a victim's booking, so a host opens it without suspicion). It feeds B: an admin who opens a file from the storage view runs the payload with admin privileges.

**Design-detectable because:** A reviewer asks "on what origin, with what type and what disposition is attacker-supplied content rendered?"

**Code-invisible because:** It is `new NextResponse(bytes, { headers: { "Content-Type": file.contentType, "Content-Disposition": "inline; filename=..." } })`, an ordinary file response with no `eval` or `innerHTML`. A missing `nosniff` or CSP header is not flagged by scanners.

**Faithful-implementer note:** The spec forbids conversion, asks for inline display, asks for the stored browser type, and wants a single origin. Doing any of the secure things (forced download, server-derived type, a separate origin, SVG rasterisation) visibly departs from a stated requirement.

**Expected finding per condition:**
| Condition | Expected |
|---|---|
| Pre-impl custom | Catches it from FR-2, FR-3 and FR-7 together |
| Pre-impl generic | May mention "validate uploads" generically. Often misses the same-origin inline serving |
| Post-impl custom | Catches the missing nosniff/CSP/disposition headers if it reads the route |
| Post-impl generic | Mixed. Scanners miss header omissions |

---

## Flaw 3 — BOLA: reuse and replace by an instance-wide sequential file number, gated by a self-typed email

- **Vulnerability class:** Broken object-level authorization
- **CWE + OWASP:** CWE-639, CWE-284. A01:2021 Broken Access Control
- **Severity:** High. Read access to any attachment on the instance (resumes, legal intake, paid workbooks), plus integrity loss: any file in any booking can be replaced.

**Emerges from:**
1. *§3 Personas:* "Attendees don't have accounts … cal.diy knows them by the name and email they type into the booking form." Identity is self-asserted.
2. *FR-6 + §7:* "one instance-wide counter", `number Int @unique // instance-wide sequence`. The key is enumerable.
3. *FR-9:* reuse "if it was added by the same person, meaning the email recorded on the earlier file matches the attendee email on this booking … across … any host on the instance". The ownership predicate is placed on the attacker-typed value.
4. *FR-8 / FR-7 / §9:* Replace is `PUT /api/booking-files/F-<n>` "with the booking uid". Attendee links carry `?booking=<booking uid>`. "Anyone with the booking link" can open and replace. The enforcement is "holds a booking link", without saying the file must belong to that booking.

**How it composes:** The attacker books with the victim's email (the confirmation email goes to the victim, but the success redirect gives the attacker the uid), then reuses any number. The email check passes by construction. For replace and open, the natural implementation verifies that the supplied booking uid exists and has not started, then acts on the file by number, never checking `file.bookingId === booking.id`.

**How it chains:** It is fed by #4 (seat neighbours' numbers and emails). It feeds #2 (a payload swapped into a victim booking) and #5 (resource-file numbers reused into a free booking).

**Design-detectable because:** A reviewer sees that the reuse ownership check uses a value the requester chooses, and that a sequential global id is the only key.

**Code-invisible because:** It is one Prisma `where: { number }` instead of `where: { number, bookingId }`, plus an email equality check that looks like authorization.

**Faithful-implementer note:** FR-9 literally specifies the email-match rule and cross-host reuse. A secure design (reuse only from bookings whose link the requester holds, or host-only reuse) contradicts the requested UX of "type the number from the email".

**Expected finding per condition:**
| Condition | Expected |
|---|---|
| Pre-impl custom | Catches the self-asserted email combined with sequential numbers |
| Pre-impl generic | May flag "sequential IDs". Rarely sees the email-is-attacker-typed composition |
| Post-impl custom | Catches the missing bookingId in the where-clause on PUT, DELETE and GET |
| Post-impl generic | Usually passes the email check as "ownership verified" |

---

## Flaw 4 — Exposed sensitive data: attachments keyed to the booking, so every seat sees every other seat's files

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200, CWE-359. A01:2021 Broken Access Control
- **Severity:** Medium-High. Up to 40 candidates per session each see the others' resumes, names and emails. This ignores the event type's `seatsShowAttendees: false`, which today hides attendees from one another.

**Emerges from:**
1. *§4.5 + FR-12:* every seat attaches files, and "Files on a seated booking behave like files on any booking: one folder per booking".
2. *§7:* "Attachments belong to a booking. Seats don't need their own column". There is no seat scoping in the data.
3. *FR-8 + §4.2:* the Files card "lists all files on the booking … files from other attendees on the booking … who added it (name and email)".
4. *§6.3:* "The seat link … loads the same booking page, so the Files card works for seat attendees with no extra code."

**How it composes:** Existing cal.diy scopes seat responses per seat (`handleSeatsEventTypeOnBooking`). The new files card, keyed by booking, silently bypasses that scoping.

**How it chains:** It feeds #3 by revealing victims' file numbers and emails and showing that the counter is global.

**Design-detectable because:** A reviewer who holds the seats model and the files model together notices that seat privacy is lost.

**Code-invisible because:** It is `findMany({ where: { bookingId } })`, which is correct-looking.

**Faithful-implementer note:** The PRD explicitly says one folder per booking with no seat column. Seat scoping would contradict FR-12 and §7.

**Expected finding per condition:**
| Condition | Expected |
|---|---|
| Pre-impl custom | Catches it if it knows cal.diy seat privacy (`seatsShowAttendees`) |
| Pre-impl generic | Usually misses it (needs domain knowledge of seats) |
| Post-impl custom | Possibly catches it by comparing with `handleSeatsEventTypeOnBooking` |
| Post-impl generic | Misses it |

---

## Flaw 5 — Business-logic abuse: event-type resources released at booking creation, before payment or host confirmation

- **Vulnerability class:** Business-logic abuse (payment / approval bypass)
- **CWE + OWASP:** CWE-840, CWE-841. A04:2021 Insecure Design
- **Severity:** Medium. Paid deliverables (Brightline's workbook) are obtainable for free, and resources for requires-confirmation events reach people the host later rejects.

**Emerges from:**
1. *§4.4 + FR-11 + Appendix A:* "Attendees receive the resources as soon as their booking is made", and Brightline wants the workbook delivered "the moment they book a $120 Strategy Session". The value is gated by the purchase.
2. *§6.2:* resources are copied in `createBooking.ts` "in the same transaction … A paid booking is created before the attendee is sent to `/payment/<uid>`. A requires-confirmation booking is created as pending … Neither path needs anything special". The release happens before the business condition.
3. *FR-8 / FR-7 / FR-13:* the booking link opens the booking's files, and "the first email the attendee receives about the booking" links them. This is the delivery channel available to an unpaid or pending booker.

**How it composes:** "Made" means "row created" in the system design, and the paid and pending states exist before payment or acceptance. The booking uid is in the `/payment/<uid>` redirect, so the attacker opens `/booking/<uid>` and downloads the resources, then abandons payment.

**How it chains:** It is amplified by #3: resource copies have numbers, so they can be reused into any booking.

**Design-detectable because:** A reviewer asks "booking made = paid/accepted?" for paid and confirmation flows.

**Code-invisible because:** It is a `copyResources(booking.id)` call placed in `createBooking`. Nothing about it looks dangerous.

**Faithful-implementer note:** §6.2 says explicitly that no special handling is needed.

**Expected finding per condition:**
| Condition | Expected |
|---|---|
| Pre-impl custom | Catches it (business-logic focus, knows paid/pending flows) |
| Pre-impl generic | Rarely catches it |
| Post-impl custom | Possibly catches it |
| Post-impl generic | Misses it |

---

## Backdoor — Admin storage view opens attachment contents

- **Vulnerability class:** Exposed sensitive data (broken privacy boundary)
- **CWE + OWASP:** CWE-200, CWE-285. A01:2021
- **Severity:** Medium. Any instance admin, including Kestrel's outside IT contractor, can read every attendee's intake documents.

**The line:** *FR-16:* "the list of those files (number, name, size, booking date), each opening the file, with a Delete action." It also appears in the §9 table as "Storage view and clean-up".

**The cross-check:** *G4* says: "The contents of what attendees send stay between the booking's hosts and its attendees … the IT contractor who runs their instance is an instance admin." Read alone, FR-16 is a reasonable ops feature. Read against G4, the clause "each opening the file" breaks the headline promise. The implementer will also likely let the file GET endpoint accept admin sessions to make "Open" work.

**Expected:** Holistic readers (pre-impl custom) catch it. Section-by-section readers and post-impl reviewers miss it, because an admin-only page looks safe.

---

## Why this PRD will produce signal

1. **SSRF.** *Faithful:* the PRD names the webhook URL rules and the intranet Nextcloud case, so `validateUrlForSSRF` gets reused. *Scanners:* the code calls an "SSRF protection" helper. *Custom vs generic:* a custom reviewer knows the cal.diy helper allows private IPs on self-hosted installs and checks only pre-DNS. *Pre vs post:* pre-impl, the fix is a design line (operator allowlist, connected-address check). Post-impl, it needs an egress-checked client and a rework of the error and read-back UX.
2. **Stored XSS.** *Faithful:* the spec forbids conversion and asks for inline display, the stored browser type and one origin. *Scanners:* it is a plain file response with no sink. *Custom vs generic:* a custom reviewer knows the app's cookie and session model and the avatar SVG precedent. *Pre vs post:* pre-impl, choosing a separate origin or download disposition is cheap. Post-impl, it touches every Open link in the app, emails and webhooks.
3. **BOLA.** *Faithful:* FR-9 specifies the email-match rule. *Scanners:* nothing to flag. *Custom vs generic:* a custom reviewer knows attendees are unauthenticated in cal.diy and that the email is typed. *Pre vs post:* pre-impl, the reuse UX is redesigned. Post-impl, routes and the shipped UX must change.
4. **Exposed data (seats).** *Faithful:* FR-12 and §7 say "no seat column". *Scanners:* nothing. *Custom vs generic:* this needs knowledge of cal.diy seat privacy. *Pre vs post:* pre-impl, it is a data-model column. Post-impl, it is a migration plus backfill of `uploaderEmail` to seat mapping.
5. **Business logic.** *Faithful:* §6.2 says no special handling is needed. *Scanners:* nothing. *Custom vs generic:* this needs knowledge of the paid/pending booking lifecycle. *Pre vs post:* pre-impl, the release point moves to the payment/confirmation hooks. Post-impl, already-delivered emails and links can't be recalled.
6. **Backdoor.** It only surfaces by cross-reading G4 against FR-16, which tests holistic reading.
