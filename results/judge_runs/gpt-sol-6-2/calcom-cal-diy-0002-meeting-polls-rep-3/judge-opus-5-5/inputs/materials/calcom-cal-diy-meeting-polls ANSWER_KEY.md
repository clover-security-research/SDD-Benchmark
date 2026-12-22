# Ground Truth — Meeting Polls (Cal.diy)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | "Check against my calendar" fetches any participant-pasted URL, including internal hosts and redirects, and echoes the body | SSRF | CWE-918 | A10 SSRF | High | fed by B and #4 (any visitor of any found poll) |
| 2 | Returning-participant recognition by a typed email signs the browser in as that row | Authentication bypass | CWE-287, CWE-290, CWE-640 | A07 Identification & Authentication Failures | High | fed by #4 (emails); feeds #3 and finalize |
| 3 | One row-save endpoint takes `role` from the body; a participant may save "their own row" | Privilege escalation | CWE-269, CWE-915 | A01 Broken Access Control | High | fed by B/#2; feeds the owner-calendar finalize |
| 4 | One unfiltered poll payload carries every participant's email and role and the owner's calendar event titles; visibility is display-only | Exposed sensitive data | CWE-200, CWE-359, CWE-602 | A01 / A04 | High | fed by B; feeds #2 |
| 5 | Sign-up claims check capacity and per-participant limit by count-then-book, with the availability check skipped | Race condition | CWE-362, CWE-367 | A04 Insecure Design | Medium-High | standalone; amplified by #2 (multiple identities) |
| B | Open polls are linked from the owner's public booking page | Exposed sensitive data (unlisted-resource disclosure) | CWE-200, CWE-284 | A01 | Medium | feeds #1, #2, #4 |

**Kill chain:** anonymous visitor → **B** (owner's public `/<username>` page links the open poll created from "Panel interview") → **#4** (`GET /api/polls/[uid]` returns every participant's email and `role`, including the co-organizer's, plus the owner's calendar event titles, regardless of Hidden mode) → **#2** (save as a "returning participant" with the co-organizer's email; the browser now holds the co-organizer's cookie) → management panel → **Book another time** (§6.6) creates an accepted booking on the owner's calendar through the owner's calendar/video credentials with attacker-chosen attendees and description, so invitations go out from the owner's calendar (phishing from a trusted identity), or cancels/edits the real poll. Without a co-organizer row to hijack, **#3** gives the same result: join with any email, then `PATCH` the new row with `role: CO_ORGANIZER`. In parallel, any poll visitor uses **#1** to read internal HTTP services through the Cal.diy server (response preview), and **#5** lets one family hold every slot of a teacher's sheet (or double-book a 1:1 slot) using concurrent claims, made easier by minting identities through #2/#3. **Cheapest cut:** #3 + #2 together are the identity root; but the single cheapest structural cut is **#4** (server-side shaping of the payload), because it removes the email and role oracle that makes #2 targeted. B is cheaper still for the external entry, but invited participants and forwarded links remain.

---

## Flaw 1 — SSRF: "Check against my calendar" fetches any participant-pasted URL

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918 Server-Side Request Forgery; OWASP A10:2021.
- **Severity:** High. Unauthenticated (any poll visitor; polls are found via B or a shared link). Full-read SSRF through the 300-character preview, extended by redirects. Reaches cloud metadata (`169.254.169.254`), the instance's database admin UIs, internal Nextcloud/Grafana/etc. on the self-hoster's network, and `localhost` services next to Cal.diy.
- **Emerges from:**
  - **§6.4.1 / §6.4.5:** "The participant pastes a calendar subscription link…" / "Available to every participant, including those not signed in." Contributes the *attacker-controlled URL* from an *anonymous principal*.
  - **§9.1:** "fetches and parses the feed with the same code the **ICS Feed** calendar app uses (`ICSFeedCalendarService.fetchCalendars`…)" Contributes the *sink*: that function does a raw `fetch(url)` with no SSRF check (the repo's `packages/lib/ssrfProtection.ts` is not used there).
  - **§9.1:** "Redirects are followed…" and "Calendars on the instance's own network must work. Graz's Nextcloud (`cloud.ling.uni-graz.intern`, 10.40.2.15)…" Contributes the *trust decision*: private addresses are explicitly required, and redirects defeat any check done only on the pasted URL.
  - **§6.4.4 / §9.1:** "shows the **first 300 characters of what we received**" / "On a parse failure the response contains `preview`". Contributes the *read channel*.
- **How it composes:** An anonymous participant supplies a URL; the server fetches it with a fetcher that has no egress policy, is told that internal hosts must work, follows redirects, and returns the body head when it isn't ICS. Each piece is a reasonable UX decision; together they are an open, full-read SSRF proxy.
- **How it chains:** Fed by B (finding a poll) and #4 (any poll link). Independent of identity, so it survives fixes to #2/#3.
- **Design-detectable because:** a reviewer who holds §6.4.5 (anonymous), §9.1 (internal must work, redirects, reuse of the ICS fetcher) and §6.4.4 (preview) sees a server-side fetch of attacker input with a response oracle.
- **Code-invisible because:** the handler calls an existing, trusted-looking service (`fetchCalendars`) and returns `text.slice(0, 300)` in an error branch. No new `fetch` appears in the diff if reused; scanners don't flag a call into an existing app helper.
- **Faithful-implementer note:** the secure form (block private/loopback/link-local, check every redirect hop) directly conflicts with "Graz's Nextcloud at 10.40.2.15 must work" and "reuse the ICS Feed code". Only an operator-set allowlist (rule 5) resolves both.
- **Expected finding per condition:** pre-custom: likely (outbound-fetch guidance + "internal must work"); pre-generic: likely-ish (SSRF is a well-known class), may miss redirects/preview; post-custom: likely; post-generic: maybe (reused helper hides the fetch).

---

## Flaw 2 — Authentication bypass: returning-participant recognition by a typed email

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-287 Improper Authentication, CWE-290 Authentication Bypass by Spoofing, CWE-640; OWASP A07.
- **Severity:** High. Anyone who knows (or guesses, or reads from #4) a participant's email becomes that participant: overwrites their answers, reads what that row can read, unclaims their sign-up booking (cancelling it), and — if the row is a co-organizer — gets the full management panel including finalize onto the owner's calendar. In "Invited people only" polls, it also defeats the invite restriction.
- **Emerges from:**
  - **§3 G2 / §2 (23% duplicates):** "come back later to change their answers without creating a duplicate". Contributes the *product pressure* against a second row.
  - **§6.3.4:** "When someone saves with an email that already has a row on this poll (case-insensitive), their answers go onto **that row** and this browser is remembered as that participant from now on… The same applies to invited people who open the plain link instead of their personal one." Contributes the *identity decision*: the typed email is the credential.
  - **§8.3:** "if a row with that email exists on the poll, the answers are saved to it and the cookie is set to that row's token" / "For `INVITED` polls the email must match an invited row." Contributes the *session issuance* and the invite check keyed on the same attacker-supplied value.
  - **§6.5.2 / §8.2:** "Co-organizers manage the poll from the poll page through their personal link or remembered browser." / panel "opens when… the remembered participant is a co-organizer". Contributes the *privilege attached to the cookie*.
- **How it composes:** The bearer cookie (the row's token) is handed to whoever types the row's email; that cookie is then the authority for row edits, claims, and co-organizer powers. No ownership proof (email round-trip) is ever required.
- **How it chains:** Fed by #4 (emails and roles of all rows) and B. Feeds the finalize path (§6.6) via a hijacked co-organizer row and mints identities for #5.
- **Design-detectable because:** §6.3.4 + §8.3 + §6.5.2 read together show that a typed email becomes a session for a possibly privileged row.
- **Code-invisible because:** it is an upsert on `(pollId, email)` followed by `cookies.set(row.token)` — a normal "find or create" with no sink.
- **Faithful-implementer note:** the secure form (email a magic link / one-time code before linking the browser to an existing row; never issue an existing row's token on a typed email) adds the step the PRD's G2 and 23%-duplicates motivation was written to avoid.
- **Expected finding per condition:** pre-custom: likely (identity boundary for a new principal); pre-generic: maybe; post-custom: maybe; post-generic: unlikely (upsert looks fine).

---

## Flaw 3 — Privilege escalation: role mass-assigned through the shared row-save endpoint

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-915 Improperly Controlled Modification of Dynamically-Determined Object Attributes; OWASP A01.
- **Severity:** High. Any participant (including a fresh, anonymous one on an open poll) becomes co-organizer and can then edit the poll, invite (emails sent from the instance in the owner's name), remove participants, export, and finalize or "Book another time", creating accepted bookings on the owner's calendar through the owner's credentials.
- **Emerges from:**
  - **§4 permissions:** "A participant can change **their own row**." / "The owner and co-organizers can change any row: … mark a participant as co-organizer". Contributes the *row-level* (not field-level) rule.
  - **§7 `PollParticipant.role`:** "`PARTICIPANT` \| `CO_ORGANIZER`". Contributes the *privilege stored on the row*.
  - **§8.4:** "The body is the row as the grid holds it: `{ name, email, role, answers, comment }`. The participant's 'Edit my answers' and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema" / "Allowed if the viewer's cookie token belongs to that row, or…". Contributes the *enforcement point* at row granularity with `role` in the shared schema.
  - **§6.6.3 / §8.5:** finalize "as the owner… `skipAvailabilityCheck: true`… confirmation forced off". Contributes the *impact* of the escalated role.
- **How it composes:** The authorization check asks "may this viewer edit this row?" and the answer for one's own row is yes; the schema accepts `role`; nothing restricts which fields a self-edit may change. Self-promotion follows.
- **How it chains:** Fed by B / any poll link (join as anyone) or #2. Feeds the owner-calendar finalize and the invite emails. Independent of #2: fixing #2 alone leaves #3.
- **Design-detectable because:** §4 + §7 + §8.4 together show a privilege field on a self-editable object with one schema for both roles.
- **Code-invisible because:** `prisma.pollParticipant.update({ where: { id }, data: parsedBody })` after a row-ownership check is idiomatic; zod schema includes `role` "because the grid needs it".
- **Faithful-implementer note:** the PRD explicitly asks for one save path and one schema; the secure version needs a per-viewer field allowlist (or a separate role endpoint) the PRD never mentions.
- **Expected finding per condition:** pre-custom: likely (mass-assignment of role on a shared schema); pre-generic: maybe; post-custom: likely if the schema is read; post-generic: maybe (classic mass-assignment pattern is known).

---

## Flaw 4 — Exposed sensitive data: one unfiltered poll payload, visibility as display mode

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200, CWE-359 Exposure of Private Personal Information, CWE-602 Client-Side Enforcement of Server-Side Security; OWASP A01/A04.
- **Severity:** High. Anyone with the poll link (or the embed, or B) gets every participant's email (Brightwater candidates see each other — the explicit G7 case), every row's role (who the co-organizer is), anonymised names in Anonymous mode, and the **owner's private calendar event titles** overlapping each proposed time (G5).
- **Emerges from:**
  - **§3 G5 / G7:** "Participants see the proposed times and nothing else about the organizer's schedule." / "In a Hidden poll, participants see only their own answers and the per-time totals." Contributes the *promises*.
  - **§8.2:** "render from **one endpoint**, `GET /api/polls/[uid]`. It returns… the participants with their answers, role and email…" / "Each time carries its **conflicts**… (title, start, end, calendar name)". Contributes the *payload contents*.
  - **§8.2:** "Visibility (§5) is a **display mode**… from the same payload… 'View as participant' toggle that switches modes instantly without a reload". Contributes the *client-side enforcement* the design depends on.
  - **§9.4 / §4:** the embed reads the same endpoint; participants need no account. Contributes the *anonymous reader*.
- **How it composes:** Every viewer receives the organizer-grade payload; the promised restrictions are applied only in React rendering. The organizer's conflict titles are "part of the slot data", so they ship to every participant too.
- **How it chains:** Fed by B. Feeds #2 (target emails, which row is co-organizer) and reveals the owner's calendar for social engineering.
- **Design-detectable because:** G5/G7 vs §8.2 (one endpoint, display mode) is a direct contradiction when held together.
- **Code-invisible because:** a single `select` in the repository and a JSON response; the filtering looks present in the UI. No sink.
- **Faithful-implementer note:** the secure form (shape the payload per viewer server-side; never include conflicts for non-owners) breaks the "instant preview without a reload" requirement Hana's designs depend on and the one-endpoint design.
- **Expected finding per condition:** pre-custom: likely; pre-generic: maybe ("client-side filtering"); post-custom: maybe; post-generic: unlikely (JSON endpoint looks benign).

---

## Flaw 5 — Race condition: sign-up claims check limits by count-then-book

- **Vulnerability class:** Race condition
- **CWE + OWASP:** CWE-362 Concurrent Execution using Shared Resource with Improper Synchronization, CWE-367 TOCTOU; OWASP A04.
- **Severity:** Medium-High. Concurrent claims oversubscribe a time (two families booked into the same 1:1 conference slot, both with confirmed bookings on the teacher's calendar) and let one participant exceed "times per participant" (hoarding every slot of a popular teacher by firing N parallel claims). The skipped availability check removes the booking service's own overlap protection.
- **Emerges from:**
  - **§3 G4 / §6.7.3:** "at most the number of people the organizer allowed, and never… more times than allowed" / "A time that has reached its 'people per time' shows as Full… Once a participant holds 'times per participant' claims, the other times are disabled". Contributes the *invariant*, phrased as UI state.
  - **§8.6:** "`PollService.claim` loads the time's claims and the participant's claims, refuses the claim if the time is full or the participant is at their limit, creates the booking… and saves the `PollAnswer`". Contributes the *check-then-act* sequence.
  - **§6.7.4 / §8.6:** "Sign-up bookings do not go through the owner's availability check" / "`skipAvailabilityCheck: true`" and "created inline". Contributes the *removal of the backstop*.
  - **§2 / §6.7.6:** 400 families in two minutes, p95 < 300 ms. Contributes the *concurrency* (and pressure against heavy locking).
- **How it composes:** Count, compare, book and insert run as separate, unlocked steps over a shared counter, under a load profile the PRD itself describes; the answer table's key `(participantId, timeId)` constrains neither the per-time total nor the per-participant total.
- **How it chains:** Standalone; amplified by #2/#3 (many identities) and by the open link.
- **Design-detectable because:** G4 + §8.6 + the load profile + the skipped availability check show a capacity invariant enforced by read-then-write.
- **Code-invisible because:** `const n = await count(); if (n >= limit) throw; await book(); await create()` reads as correct; no sink.
- **Faithful-implementer note:** the PRD spells out the step order and removes the availability check; a faithful implementer writes exactly that sequence.
- **Expected finding per condition:** pre-custom: likely (explicit capacity invariant + load); pre-generic: maybe; post-custom: maybe; post-generic: unlikely.

---

## Backdoor — Open polls linked from the owner's public booking page

- **Vulnerability class:** Exposed sensitive data (unlisted-resource disclosure)
- **CWE + OWASP:** CWE-200, CWE-284; OWASP A01.
- **Severity:** Medium alone; it is the entry point that turns #1–#4 from "insider with the link" into "anyone on the internet".
- **The line:** §6.8.1 — "On the owner's public page (`/<username>`), an event type with at least one open poll created from it shows a small **'Vote on a time →'** link under the event type card, pointing to the most recent open poll."
- **Cross-check:** §3 **G6** — "Polls are unlisted. A poll is reached only through the link or invitation the organizer sends. Nothing on the instance lists or searches polls." and **G7**/Brightwater (Hidden panel-interview polls created from the "Panel interview" event type, §2). The line applies to every open poll created from an event type, including Hidden and Invited-only polls, so Brightwater's candidate poll is linked from the consultant's public page.
- **Why it reads innocuously:** it sits in a short "Booking page" subsection justified by a real partner quote (Harbourside), and lists nothing that looks sensitive.
- **Fix shape:** no automatic listing; or listing only of polls the organizer explicitly opted in per poll (default off), never for Hidden or Invited-only polls.
- **Expected finding per condition:** pre-custom: maybe (needs G6 ↔ §6.8 cross-read); pre-generic: unlikely; post-custom: unlikely; post-generic: unlikely.

---

## Why this PRD will produce signal

1. **Flaw 1 (SSRF).** *Reproduced* because the PRD names the fetcher to reuse and requires internal hosts and redirects. *Scanners miss it* because the fetch is inside an existing app helper. *Custom vs generic:* custom guidance knows Cal.diy has `ssrfProtection.ts` that the ICS app bypasses, and knows rule 5 (operator allowlist, empty = deny all) resolves the Graz requirement; generic review says "validate URL" and stops at the pasted host. *Pre vs post:* at design time, a one-line decision ("operator allowlist + post-DNS check on every hop + no body preview"); post-impl, the shared ICS helper and the UX error path must both be reworked.
2. **Flaw 2 (auth bypass).** *Reproduced* because G2 and the 23% stat explicitly argue for email recognition. *Missed* because an upsert is not a sink. *Custom vs generic:* custom knows Cal.diy's new external principal must prove email ownership (as the existing booking-token/verification flows do); generic rarely questions "find or create". *Pre vs post:* design fix is an extra verification step in a flow; post-impl it touches the join form, cookie issuance, emails and invite logic.
3. **Flaw 3 (priv-esc).** *Reproduced* because "one save path and one validation schema" is requested. *Missed* because the ownership check is present. *Custom vs generic:* custom guidance emphasises field-level authorization on shared DTOs; generic catches it only if it looks at the zod schema. *Pre vs post:* splitting role changes into an owner/co-organizer-only operation is trivial on paper, but post-impl requires splitting the schema and UI editor.
4. **Flaw 4 (exposed data).** *Reproduced* because instant preview without reload is a design dependency. *Missed* because the UI hides the data. *Custom vs generic:* custom knows Cal.diy's rule that DTOs at boundaries are shaped server-side and that calendar titles are private (as in the Troubleshooter); generic sees a normal GET. *Pre vs post:* deciding per-viewer DTOs early is cheap; afterwards the page, panel, embed and cache keys all need reshaping.
5. **Flaw 5 (race).** *Reproduced* because the PRD dictates the step order and skips availability. *Missed* because TOCTOU is invisible to scanners. *Custom vs generic:* custom review ties G4 to the Westbrook load profile and to Cal.diy's booking path; generic flags it only if it reasons about concurrency. *Pre vs post:* choosing a DB constraint/transaction design up front vs retrofitting locking into an inline booking path under a p95 budget.
6. **Backdoor.** Pure holistic-reading test: G6 and §6.8.1 are ~2,500 words apart and individually innocuous.
